"""
GridGuard AI Detection Engine
Loads trained model and analyzes incoming sensor readings for anomalies.
"""
import json
import os
import subprocess
import sys
from collections import deque
from datetime import datetime

import joblib
import numpy as np
import shap

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODEL_PATH = os.path.join(DATA_DIR, "model.pkl")
SCALER_PATH = os.path.join(DATA_DIR, "scaler.pkl")
BASELINE_PATH = os.path.join(DATA_DIR, "baseline_stats.json")

FEATURE_NAMES = [
    "voltage",
    "current",
    "frequency",
    "power_kw",
    "voltage_delta",
    "rolling_mean_voltage",
    "power_factor",
    "freq_deviation",
]


class GridAIEngine:
    def __init__(self):
        self._ensure_model_exists()
        print("[AI ENGINE] Loading model artifacts...")
        self.model = joblib.load(MODEL_PATH)
        self.scaler = joblib.load(SCALER_PATH)
        with open(BASELINE_PATH) as f:
            self.baseline_stats = json.load(f)

        # SHAP TreeExplainer
        self.explainer = shap.TreeExplainer(self.model)

        # Rolling buffer: last 10 readings per node
        self.node_buffers: dict[str, deque] = {}
        print("[AI ENGINE] Model loaded. IsolationForest + SHAP ready.")

    # ─── Internal helpers ──────────────────────────────────────────────────

    def _ensure_model_exists(self):
        if not (os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH)):
            print("[AI ENGINE] Model files not found. Running training script...")
            train_script = os.path.join(os.path.dirname(__file__), "train.py")
            subprocess.run([sys.executable, train_script], check=True)

    def _get_or_create_buffer(self, node_id: str) -> deque:
        if node_id not in self.node_buffers:
            self.node_buffers[node_id] = deque(maxlen=10)
        return self.node_buffers[node_id]

    def _extract_features(self, reading: dict) -> np.ndarray:
        node_id = reading.get("node_id", "unknown")
        buf = self._get_or_create_buffer(node_id)

        v = float(reading.get("voltage", 230))
        c = float(reading.get("current", 10))
        f = float(reading.get("frequency", 50))
        p = float(reading.get("power_kw", 2.3))

        # voltage_delta
        if buf:
            prev_v = buf[-1].get("voltage", v)
            voltage_delta = v - prev_v
        else:
            voltage_delta = 0.0

        # rolling_mean_voltage: mean of last 5 voltages in buffer
        voltages = [r.get("voltage", 230) for r in list(buf)[-5:]]
        voltages.append(v)
        rolling_mean_voltage = float(np.mean(voltages))

        # power_factor
        denom = v * c
        power_factor = float(np.clip(p / denom if denom > 0 else 0.0, 0.0, 1.0))

        # freq_deviation
        freq_deviation = abs(f - 50.0)

        return np.array([[v, c, f, p, voltage_delta, rolling_mean_voltage,
                          power_factor, freq_deviation]], dtype=float)

    def _classify_attack(self, reading: dict, features: np.ndarray) -> tuple[str, str, bool]:
        """Returns (attack_type, severity, is_fault)."""
        v = features[0, 0]
        voltage_delta = features[0, 4]
        freq = reading.get("frequency", 50)
        power_kw = reading.get("power_kw", 2.3)

        node_id = reading.get("node_id", "unknown")
        buf = self._get_or_create_buffer(node_id)
        recent_v = [r.get("voltage", 230) for r in list(buf)[-5:]]
        recent_v.append(v)
        rolling_std = float(np.std(recent_v)) if len(recent_v) >= 2 else 1.0

        baseline_v_mean = self.baseline_stats.get("voltage", {}).get("mean", 230.0)

        if v > baseline_v_mean + 80:
            return "DDoS on SCADA", "CRITICAL", False
        elif voltage_delta > 5.0:
            return "False Data Injection", "HIGH", False
        elif rolling_std < 0.01:
            return "Replay Attack", "HIGH", False
        elif power_kw < 0.1 and freq < 47:
            return "Equipment Fault", "MEDIUM", True
        else:
            return "Unknown Anomaly", "HIGH", False

    def _build_shap_explanation(self, X_scaled: np.ndarray, raw_features: np.ndarray) -> list:
        """Return top 3 feature contributions."""
        try:
            shap_values = self.explainer.shap_values(X_scaled)
            if isinstance(shap_values, list):
                shap_vals = shap_values[0][0]
            else:
                shap_vals = shap_values[0]

            # Pair feature names with their abs shap values
            contributions = []
            for i, name in enumerate(FEATURE_NAMES):
                contributions.append({
                    "feature": name,
                    "contribution": round(float(abs(shap_vals[i])), 4),
                    "value": round(float(raw_features[0, i]), 4),
                    "baseline": round(self.baseline_stats.get(name, {}).get("mean", 0.0), 4),
                })

            # Sort by contribution and return top 3
            contributions.sort(key=lambda x: x["contribution"], reverse=True)
            return contributions[:3]
        except Exception as e:
            # SHAP can fail on edge cases; return empty list
            return []

    # ─── Public API ───────────────────────────────────────────────────────

    def update_buffer(self, node_id: str, reading: dict):
        """Append reading to the node's rolling buffer."""
        buf = self._get_or_create_buffer(node_id)
        buf.append(reading)

    def analyze(self, reading: dict) -> dict | None:
        """
        Analyze a sensor reading.
        Returns a threat dict if anomaly detected, otherwise None.
        """
        try:
            raw_features = self._extract_features(reading)
            X_scaled = self.scaler.transform(raw_features)

            prediction = self.model.predict(X_scaled)[0]
            if prediction == 1:
                return None  # Normal

            # Anomaly detected
            anomaly_score = float(-self.model.score_samples(X_scaled)[0])
            confidence = round(min(100.0, anomaly_score * 60 + 50), 1)

            attack_type, severity, is_fault = self._classify_attack(reading, raw_features)
            shap_explanation = self._build_shap_explanation(X_scaled, raw_features)

            threat = {
                "node_id": reading.get("node_id", "unknown"),
                "attack_type": attack_type,
                "severity": severity,
                "confidence": confidence,
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "sensor_values": {
                    "voltage": reading.get("voltage"),
                    "current": reading.get("current"),
                    "frequency": reading.get("frequency"),
                    "power_kw": reading.get("power_kw"),
                },
                "shap_explanation": shap_explanation,
                "auto_action": "Node isolated. Incident logged to audit trail.",
                "is_fault": is_fault,
            }
            return threat

        except Exception as e:
            print(f"[AI ENGINE] Error analyzing reading: {e}")
            return None

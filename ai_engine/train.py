"""
GridGuard AI Training Script
Generates synthetic normal grid data and trains an IsolationForest anomaly detector.
"""
import json
import math
import os
import random

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
MODEL_PATH = os.path.join(DATA_DIR, "model.pkl")
SCALER_PATH = os.path.join(DATA_DIR, "scaler.pkl")
BASELINE_PATH = os.path.join(DATA_DIR, "baseline_stats.json")

N_SAMPLES = 5000
RANDOM_STATE = 42
random.seed(RANDOM_STATE)
np.random.seed(RANDOM_STATE)


# ── Feature names expected everywhere ─────────────────────────────────────────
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


def _time_mult(hour: int) -> float:
    if 7 <= hour < 9:
        return 1.3
    elif 18 <= hour < 21:
        return 1.45
    elif 0 <= hour < 5:
        return 0.6
    return 1.0


def generate_normal_sample(hour: int = None) -> dict:
    if hour is None:
        hour = random.randint(0, 23)
    tm = _time_mult(hour)
    lm = random.uniform(0.85, 1.15)
    combined_mult = tm * lm

    day_phase = math.sin(2 * math.pi * random.random())
    base_power = 2.3 * combined_mult * (1 + 0.12 * day_phase)
    power_kw = max(0.1, base_power + np.random.normal(0, 0.08))
    voltage = 230.0 + np.random.normal(0, 1.5)
    base_current = (power_kw * 1000) / voltage
    current = base_current + np.random.normal(0, 0.5)
    frequency = 50.0 + np.random.normal(0, 0.05)
    return {"voltage": voltage, "current": current, "frequency": frequency, "power_kw": power_kw}


def build_feature_matrix(samples: list) -> pd.DataFrame:
    """Given a list of raw sensor dicts, compute engineered features as a DataFrame."""
    rows = []
    prev_voltage = None
    voltage_window = []

    for s in samples:
        v = s["voltage"]
        c = s["current"]
        f = s["frequency"]
        p = s["power_kw"]

        voltage_delta = v - prev_voltage if prev_voltage is not None else 0.0
        prev_voltage = v

        voltage_window.append(v)
        if len(voltage_window) > 5:
            voltage_window.pop(0)
        rolling_mean_voltage = np.mean(voltage_window)

        denom = v * c
        power_factor = np.clip(p / denom if denom > 0 else 0.0, 0.0, 1.0)
        freq_deviation = abs(f - 50.0)

        rows.append({
            "voltage": v,
            "current": c,
            "frequency": f,
            "power_kw": p,
            "voltage_delta": voltage_delta,
            "rolling_mean_voltage": rolling_mean_voltage,
            "power_factor": power_factor,
            "freq_deviation": freq_deviation,
        })

    return pd.DataFrame(rows, columns=FEATURE_NAMES)


def train():
    os.makedirs(DATA_DIR, exist_ok=True)

    print("[TRAIN] Generating synthetic normal grid data...")
    hours = [i % 24 for i in range(N_SAMPLES)]
    random.shuffle(hours)
    raw_samples = [generate_normal_sample(h) for h in hours]

    df = build_feature_matrix(raw_samples)
    print(f"[TRAIN] Generated {len(df)} samples with features: {list(df.columns)}")

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df.values)

    # Train IsolationForest
    print("[TRAIN] Training IsolationForest...")
    model = IsolationForest(
        contamination=0.05,
        n_estimators=200,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    model.fit(X_scaled)

    # Evaluate on training data
    preds = model.predict(X_scaled)
    normal_count = (preds == 1).sum()
    anomaly_count = (preds == -1).sum()
    print(f"[TRAIN] Training results: {normal_count} normal, {anomaly_count} anomalies "
          f"({100*anomaly_count/len(preds):.1f}% contamination)")

    # Save model and scaler
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print(f"[TRAIN] Model saved to {MODEL_PATH}")
    print(f"[TRAIN] Scaler saved to {SCALER_PATH}")

    # Save baseline stats
    baseline_stats = {}
    for col in df.columns:
        baseline_stats[col] = {
            "mean": float(df[col].mean()),
            "std": float(df[col].std()),
            "min": float(df[col].min()),
            "max": float(df[col].max()),
        }

    with open(BASELINE_PATH, "w") as f:
        json.dump(baseline_stats, f, indent=2)
    print(f"[TRAIN] Baseline stats saved to {BASELINE_PATH}")

    return model, scaler, baseline_stats


if __name__ == "__main__":
    train()
    print("[TRAIN] Training complete.")

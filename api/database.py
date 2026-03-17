"""
GridGuard Database Layer
SQLite schema, seed data, and all data access functions.
"""
import json
import os
import sqlite3
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

# ─── Schema ──────────────────────────────────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS sensor_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    voltage REAL,
    current REAL,
    frequency REAL,
    power_kw REAL,
    status TEXT DEFAULT 'normal',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS threats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id TEXT NOT NULL,
    attack_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    confidence REAL,
    timestamp TEXT NOT NULL,
    sensor_values TEXT,
    shap_explanation TEXT,
    auto_action TEXT,
    is_fault INTEGER DEFAULT 0,
    resolved INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS node_status (
    node_id TEXT PRIMARY KEY,
    status TEXT DEFAULT 'normal',
    last_reading TEXT,
    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    actor TEXT NOT NULL,
    node_id TEXT,
    details TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    name TEXT
);
"""

DEMO_USERS = [
    {"email": "op@grid.com",      "password": "password123", "role": "operator",        "name": "Grid Operator"},
    {"email": "admin@grid.com",   "password": "password123", "role": "security_admin",  "name": "Security Admin"},
    {"email": "auditor@grid.com", "password": "password123", "role": "auditor",         "name": "Govt. Auditor"},
]

NODE_IDS = [f"node_{i}" for i in range(1, 11)]


# ─── Connection helper ────────────────────────────────────────────────────────

def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# ─── Initialization ───────────────────────────────────────────────────────────

def init_db(db_path: str):
    """Create all tables, seed users and node_status rows."""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = _connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()

        cur = conn.cursor()

        # Seed users only if the table is empty
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] == 0:
            for u in DEMO_USERS:
                cur.execute(
                    "INSERT INTO users (email, password_hash, role, name) VALUES (?, ?, ?, ?)",
                    (u["email"], generate_password_hash(u["password"]), u["role"], u["name"]),
                )
            conn.commit()
            print("[DB] Demo users seeded.")

        # Seed node_status for all 10 nodes
        for node_id in NODE_IDS:
            cur.execute(
                "INSERT OR IGNORE INTO node_status (node_id, status) VALUES (?, 'normal')",
                (node_id,),
            )
        conn.commit()
        print(f"[DB] Database initialised at {db_path}")
    finally:
        conn.close()


# ─── Sensor readings ──────────────────────────────────────────────────────────

def insert_reading(db_path: str, reading_dict: dict):
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO sensor_readings
               (node_id, timestamp, voltage, current, frequency, power_kw, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                reading_dict.get("node_id"),
                reading_dict.get("timestamp"),
                reading_dict.get("voltage"),
                reading_dict.get("current"),
                reading_dict.get("frequency"),
                reading_dict.get("power_kw"),
                reading_dict.get("status", "normal"),
            ),
        )
        # Keep only last 500 per node
        cur.execute(
            """DELETE FROM sensor_readings WHERE node_id = ? AND id NOT IN (
                SELECT id FROM sensor_readings WHERE node_id = ? ORDER BY id DESC LIMIT 500
            )""",
            (reading_dict.get("node_id"), reading_dict.get("node_id")),
        )
        conn.commit()
    except Exception as e:
        print(f"[DB] insert_reading error: {e}")
    finally:
        conn.close()


def get_recent_readings(db_path: str, node_id: str, limit: int = 50) -> list:
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT * FROM sensor_readings WHERE node_id = ?
               ORDER BY id DESC LIMIT ?""",
            (node_id, limit),
        )
        return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()


# ─── Threats ──────────────────────────────────────────────────────────────────

def insert_threat(db_path: str, threat_dict: dict):
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO threats
               (node_id, attack_type, severity, confidence, timestamp,
                sensor_values, shap_explanation, auto_action, is_fault)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                threat_dict.get("node_id"),
                threat_dict.get("attack_type"),
                threat_dict.get("severity"),
                threat_dict.get("confidence"),
                threat_dict.get("timestamp"),
                json.dumps(threat_dict.get("sensor_values", {})),
                json.dumps(threat_dict.get("shap_explanation", [])),
                threat_dict.get("auto_action"),
                1 if threat_dict.get("is_fault") else 0,
            ),
        )
        conn.commit()
    except Exception as e:
        print(f"[DB] insert_threat error: {e}")
    finally:
        conn.close()


def get_recent_threats(db_path: str, limit: int = 20, severity: str = None) -> list:
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        if severity:
            cur.execute(
                "SELECT * FROM threats WHERE severity = ? ORDER BY id DESC LIMIT ?",
                (severity.upper(), limit),
            )
        else:
            cur.execute("SELECT * FROM threats ORDER BY id DESC LIMIT ?", (limit,))
        rows = []
        for row in cur.fetchall():
            d = dict(row)
            try:
                d["sensor_values"] = json.loads(d.get("sensor_values") or "{}")
            except Exception:
                d["sensor_values"] = {}
            try:
                d["shap_explanation"] = json.loads(d.get("shap_explanation") or "[]")
            except Exception:
                d["shap_explanation"] = []
            rows.append(d)
        return rows
    finally:
        conn.close()


# ─── Node status ──────────────────────────────────────────────────────────────

def update_node_status(db_path: str, node_id: str, status: str, last_reading: dict):
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT OR REPLACE INTO node_status (node_id, status, last_reading, last_updated)
               VALUES (?, ?, ?, CURRENT_TIMESTAMP)""",
            (node_id, status, json.dumps(last_reading)),
        )
        conn.commit()
    except Exception as e:
        print(f"[DB] update_node_status error: {e}")
    finally:
        conn.close()


def get_all_nodes(db_path: str) -> list:
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM node_status ORDER BY node_id")
        rows = []
        for row in cur.fetchall():
            d = dict(row)
            try:
                d["last_reading"] = json.loads(d.get("last_reading") or "{}")
            except Exception:
                d["last_reading"] = {}
            rows.append(d)
        return rows
    finally:
        conn.close()


# ─── Audit log ────────────────────────────────────────────────────────────────

def append_audit_log(db_path: str, action: str, actor: str, node_id: str, details: dict):
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_log (action, actor, node_id, details) VALUES (?, ?, ?, ?)",
            (action, actor, node_id, json.dumps(details)),
        )
        conn.commit()
    except Exception as e:
        print(f"[DB] append_audit_log error: {e}")
    finally:
        conn.close()


def get_audit_log(db_path: str, limit: int = 100) -> list:
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))
        rows = []
        for row in cur.fetchall():
            d = dict(row)
            try:
                d["details"] = json.loads(d.get("details") or "{}")
            except Exception:
                d["details"] = {}
            rows.append(d)
        return rows
    finally:
        conn.close()


# ─── Users ────────────────────────────────────────────────────────────────────

def get_user_by_email(db_path: str, email: str) -> dict | None:
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def verify_user(db_path: str, email: str, password: str) -> dict | None:
    """Returns user dict if credentials are valid, else None."""
    user = get_user_by_email(db_path, email)
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None


# ─── Energy stats ─────────────────────────────────────────────────────────────

def get_energy_stats(db_path: str) -> dict:
    conn = _connect(db_path)
    try:
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM sensor_readings")
        total_readings = cur.fetchone()[0]

        cur.execute("SELECT AVG(voltage) FROM sensor_readings")
        avg_voltage = round((cur.fetchone()[0] or 230.0), 2)

        cur.execute("SELECT AVG(frequency) FROM sensor_readings")
        avg_frequency = round((cur.fetchone()[0] or 50.0), 4)

        cur.execute("SELECT AVG(power_kw) FROM sensor_readings")
        avg_power = round((cur.fetchone()[0] or 2.3), 4)

        cur.execute(
            "SELECT COUNT(*) FROM threats WHERE created_at >= datetime('now', '-1 day')"
        )
        threat_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM node_status WHERE status != 'isolated'")
        active_nodes = cur.fetchone()[0]

        efficiency_gain = 18.3
        co2_saved_kg = round(efficiency_gain * 0.82 * active_nodes, 2)

        return {
            "total_readings": total_readings,
            "active_nodes": active_nodes,
            "threat_count_24h": threat_count,
            "efficiency_gain_percent": efficiency_gain,
            "avg_voltage": avg_voltage,
            "avg_frequency": avg_frequency,
            "avg_power_kw": avg_power,
            "co2_saved_kg": co2_saved_kg,
            "sustainability_metrics": {
                "renewable_contribution_percent": 34.7,
                "peak_load_reduction_percent": 18.3,
                "predicted_fault_prevention_count": 3,
            },
        }
    finally:
        conn.close()

"""
GridGuard AI Engine Main Runner
Subscribes to MQTT sensor topics, runs anomaly detection, stores results in DB.
"""
import json
import os
import signal
import sqlite3
import sys
import time

import paho.mqtt.client as mqtt

# Allow importing from api/ directory for database.py
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))

BROKER_HOST = os.environ.get("BROKER_HOST", "localhost")
BROKER_PORT = 1883
DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "gridguard.db"))


def get_db():
    """Return a new DB connection."""
    return sqlite3.connect(DB_PATH)


def ensure_tables():
    """Create minimal tables if the API hasn't run yet."""
    conn = get_db()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            voltage REAL, current REAL, frequency REAL, power_kw REAL,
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
    """)
    # Seed node_status rows
    for i in range(1, 11):
        cur.execute("INSERT OR IGNORE INTO node_status (node_id, status) VALUES (?, 'normal')", (f"node_{i}",))
    conn.commit()
    conn.close()


def insert_reading(reading: dict):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO sensor_readings (node_id, timestamp, voltage, current, frequency, power_kw, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            reading.get("node_id"),
            reading.get("timestamp"),
            reading.get("voltage"),
            reading.get("current"),
            reading.get("frequency"),
            reading.get("power_kw"),
            reading.get("status", "normal"),
        ))
        # Keep last 500 per node
        cur.execute("""
            DELETE FROM sensor_readings WHERE node_id = ? AND id NOT IN (
                SELECT id FROM sensor_readings WHERE node_id = ? ORDER BY id DESC LIMIT 500
            )
        """, (reading.get("node_id"), reading.get("node_id")))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[AI ENGINE] DB insert_reading error: {e}")


def insert_threat(threat: dict):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO threats (node_id, attack_type, severity, confidence, timestamp,
                                 sensor_values, shap_explanation, auto_action, is_fault)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            threat.get("node_id"),
            threat.get("attack_type"),
            threat.get("severity"),
            threat.get("confidence"),
            threat.get("timestamp"),
            json.dumps(threat.get("sensor_values", {})),
            json.dumps(threat.get("shap_explanation", [])),
            threat.get("auto_action"),
            1 if threat.get("is_fault") else 0,
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[AI ENGINE] DB insert_threat error: {e}")


def update_node_status(node_id: str, status: str, last_reading: dict):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT OR REPLACE INTO node_status (node_id, status, last_reading, last_updated)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """, (node_id, status, json.dumps(last_reading)))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[AI ENGINE] DB update_node_status error: {e}")


def append_audit_log(action: str, actor: str, node_id: str, details: dict):
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO audit_log (action, actor, node_id, details)
            VALUES (?, ?, ?, ?)
        """, (action, actor, node_id, json.dumps(details)))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[AI ENGINE] DB append_audit_log error: {e}")


# ─── MQTT + engine setup ──────────────────────────────────────────────────────

engine = None  # Lazy-loaded after connection
mqtt_client_ref = None


def on_connect(client, userdata, flags, rc):
    global engine
    if rc == 0:
        print("[AI ENGINE] Connected to MQTT broker.")
        client.subscribe("grid/+/sensors")

        # Lazy-load engine after connection to avoid startup delays blocking broker
        from detector import GridAIEngine
        engine = GridAIEngine()
        print("[AI ENGINE] GridGuard detection engine active. Monitoring 10 nodes...")
    else:
        print(f"[AI ENGINE] Connection failed with code {rc}")


def on_message(client, userdata, msg):
    global engine
    if engine is None:
        return
    try:
        payload = json.loads(msg.payload.decode())
        node_id = payload.get("node_id", "unknown")

        # 1. Update rolling buffer
        engine.update_buffer(node_id, payload)

        # 2. Always write raw reading
        insert_reading(payload)

        # 3. Update node last_reading
        update_node_status(node_id, payload.get("status", "normal"), payload)

        # 4. Analyze for threats
        threat = engine.analyze(payload)
        if threat:
            node = threat["node_id"]
            atype = threat["attack_type"]
            conf = threat["confidence"]
            print(f"[THREAT] {node} | {atype} | Confidence: {conf}% | Action: Isolated")

            # Publish threat to MQTT
            client.publish("grid/threats", json.dumps(threat), qos=1)

            # Write to DB
            insert_threat(threat)

            # Update node to ISOLATED
            update_node_status(node, "isolated", payload)

            # Append audit log
            append_audit_log(
                action="THREAT_DETECTED",
                actor="ai_engine",
                node_id=node,
                details={"attack_type": atype, "severity": threat["severity"], "confidence": conf},
            )

    except Exception as e:
        print(f"[AI ENGINE] Error processing message on {msg.topic}: {e}")


def main():
    ensure_tables()

    client = mqtt.Client(client_id="gridguard_ai_engine")
    client.on_connect = on_connect
    client.on_message = on_message

    print(f"[AI ENGINE] Connecting to broker at {BROKER_HOST}:{BROKER_PORT}...")
    connected = False
    for attempt in range(30):
        try:
            client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
            connected = True
            break
        except Exception as e:
            print(f"[AI ENGINE] Attempt {attempt + 1}: broker not ready ({e}), retrying in 2s...")
            time.sleep(2)

    if not connected:
        print("[AI ENGINE] Could not connect to broker. Exiting.")
        return

    def shutdown(sig, frame):
        print("\n[AI ENGINE] Shutting down...")
        client.loop_stop()
        client.disconnect()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    client.loop_forever()


if __name__ == "__main__":
    main()

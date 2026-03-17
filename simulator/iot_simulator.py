"""
GridGuard IoT Simulator
Simulates 10 smart grid nodes with realistic sensor data and attack injection.
"""
import json
import math
import os
import random
import signal
import threading
import time
from collections import defaultdict
from datetime import datetime

import paho.mqtt.client as mqtt

BROKER_HOST = os.environ.get("BROKER_HOST", "localhost")
BROKER_PORT = 1883

NODE_IDS = [f"node_{i}" for i in range(1, 11)]

# Attack state per node
attack_state = defaultdict(lambda: {"active": False, "type": None, "end_time": 0})
# Load variation multiplier per node (updated every 60s)
load_multipliers = {n: 1.0 for n in NODE_IDS}
# Rolling voltage history per node for replay attack
voltage_history = defaultdict(list)

# ─── Time-based load multipliers ────────────────────────────────────────────

def time_multiplier():
    """Return a load multiplier based on current hour (peak periods)."""
    hour = datetime.now().hour
    if 7 <= hour < 9:
        return 1.3   # morning peak
    elif 18 <= hour < 21:
        return 1.45  # evening peak
    elif 0 <= hour < 5:
        return 0.6   # overnight low
    return 1.0


# ─── Normal reading generation ───────────────────────────────────────────────

def generate_normal_reading(node_id: str) -> dict:
    now = datetime.utcnow()
    t = now.timestamp()

    tm = time_multiplier()
    lm = load_multipliers[node_id]
    combined_mult = tm * lm

    # Sinusoidal daily variation for power
    day_phase = math.sin(2 * math.pi * (t % 86400) / 86400)  # -1 to 1
    base_power = 2.3 * combined_mult * (1 + 0.12 * day_phase)

    power_kw = max(0.1, base_power + random.gauss(0, 0.08))
    voltage = 230.0 + random.gauss(0, 1.5)
    # Current proportional to power: I = P / V
    base_current = (power_kw * 1000) / voltage
    current = base_current + random.gauss(0, 0.5)
    frequency = 50.0 + random.gauss(0, 0.05)

    return {
        "node_id": node_id,
        "timestamp": now.isoformat() + "Z",
        "voltage": round(voltage, 3),
        "current": round(current, 3),
        "frequency": round(frequency, 4),
        "power_kw": round(power_kw, 4),
        "status": "normal",
    }


# ─── Attack reading generation ───────────────────────────────────────────────

def generate_attacked_reading(node_id: str, attack_type: str, base: dict) -> dict:
    reading = base.copy()
    reading["status"] = attack_type

    if attack_type == "ddos":
        reading["voltage"] = round(random.uniform(340, 360), 3)
        reading["current"] = round(random.uniform(40, 50), 3)
        reading["power_kw"] = round(reading["voltage"] * reading["current"] / 1000, 4)

    elif attack_type == "false_injection":
        # Drift: accumulate +1.2V per reading above node's previous voltage
        prev_voltages = voltage_history[node_id]
        if prev_voltages:
            drift = len(prev_voltages) * 1.2
            reading["voltage"] = round(base["voltage"] + drift, 3)
        else:
            reading["voltage"] = round(base["voltage"] + 1.2, 3)

    elif attack_type == "replay":
        # Static values — suspiciously flat
        reading["voltage"] = 229.998
        reading["current"] = 10.001
        reading["frequency"] = 50.000
        reading["power_kw"] = 2.299

    elif attack_type == "equipment_fault":
        reading["power_kw"] = 0.0
        reading["frequency"] = round(random.uniform(43.5, 44.9), 4)
        reading["voltage"] = round(210.0 + random.gauss(0, 2), 3)
        reading["current"] = round(0.1 + random.gauss(0, 0.05), 3)

    return reading


# ─── MQTT callbacks ──────────────────────────────────────────────────────────

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[SIMULATOR] Connected to MQTT broker.")
        client.subscribe("grid/control/attack")
    else:
        print(f"[SIMULATOR] Connection failed with code {rc}")


def on_message(client, userdata, msg):
    """Handle remote attack injection commands."""
    try:
        payload = json.loads(msg.payload.decode())
        node = payload.get("node")
        attack = payload.get("attack")
        duration = int(payload.get("duration", 15))

        if node not in NODE_IDS:
            print(f"[SIMULATOR] Unknown node in attack command: {node}")
            return
        if attack not in ("ddos", "false_injection", "replay", "equipment_fault"):
            print(f"[SIMULATOR] Unknown attack type: {attack}")
            return

        end_time = time.time() + duration
        attack_state[node] = {"active": True, "type": attack, "end_time": end_time}
        print(f"[ATTACK] {node}: {attack} started (duration={duration}s)")

        # Schedule attack end
        def end_attack():
            time.sleep(duration)
            attack_state[node] = {"active": False, "type": None, "end_time": 0}
            voltage_history[node].clear()
            print(f"[ATTACK] {node}: {attack} ended")

        t = threading.Thread(target=end_attack, daemon=True)
        t.start()

    except Exception as e:
        print(f"[SIMULATOR] Error processing attack command: {e}")


# ─── Load variation updater ──────────────────────────────────────────────────

def update_load_multipliers():
    """Every 60 seconds, randomly vary load ±15%."""
    while True:
        time.sleep(60)
        for node in NODE_IDS:
            load_multipliers[node] = round(random.uniform(0.85, 1.15), 3)


# ─── Main publish loop ───────────────────────────────────────────────────────

def publish_loop(client):
    print("[SIMULATOR] GridGuard IoT Simulator started. Publishing 10 nodes...")
    while True:
        for node_id in NODE_IDS:
            base = generate_normal_reading(node_id)
            state = attack_state[node_id]

            if state["active"] and time.time() < state["end_time"]:
                reading = generate_attacked_reading(node_id, state["type"], base)
            else:
                # Clear stale attack state
                if state["active"]:
                    attack_state[node_id] = {"active": False, "type": None, "end_time": 0}
                reading = base

            # Track voltage history for replay detection
            voltage_history[node_id].append(reading["voltage"])
            if len(voltage_history[node_id]) > 20:
                voltage_history[node_id].pop(0)

            topic = f"grid/{node_id}/sensors"
            client.publish(topic, json.dumps(reading), qos=0)

        time.sleep(0.5)


# ─── Entry point ─────────────────────────────────────────────────────────────

def main():
    client = mqtt.Client(client_id="gridguard_simulator")
    client.on_connect = on_connect
    client.on_message = on_message

    print(f"[SIMULATOR] Connecting to broker at {BROKER_HOST}:{BROKER_PORT}...")
    connected = False
    for attempt in range(30):
        try:
            client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
            connected = True
            break
        except Exception as e:
            print(f"[SIMULATOR] Attempt {attempt + 1}: broker not ready ({e}), retrying in 2s...")
            time.sleep(2)

    if not connected:
        print("[SIMULATOR] Could not connect to broker. Exiting.")
        return

    client.loop_start()

    # Background load variation thread
    t = threading.Thread(target=update_load_multipliers, daemon=True)
    t.start()

    def shutdown(sig, frame):
        print("\n[SIMULATOR] Shutting down gracefully...")
        client.loop_stop()
        client.disconnect()
        exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    publish_loop(client)


if __name__ == "__main__":
    main()

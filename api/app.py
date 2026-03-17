"""
GridGuard Flask REST API + WebSocket Server
JWT authentication, RBAC, real-time SocketIO, MQTT bridge.
"""
import json
import os
import threading
import time
from datetime import timedelta
from functools import wraps

import eventlet
eventlet.monkey_patch()

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from flask_socketio import SocketIO, emit

import database

# ─── Configuration ─────────────────────────────────────────────────────────────

JWT_SECRET = os.environ.get("JWT_SECRET", "gridguard-jwt-secret-2024")
DB_PATH = os.environ.get(
    "DB_PATH",
    os.path.join(os.path.dirname(__file__), "..", "data", "gridguard.db"),
)
BROKER_HOST = os.environ.get("BROKER_HOST", "localhost")
BROKER_PORT = 1883

# ─── App factory ──────────────────────────────────────────────────────────────

app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = JWT_SECRET
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=8)

CORS(app, resources={r"/*": {"origins": "*"}})
jwt = JWTManager(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet", logger=False)

# Initialise database
database.init_db(DB_PATH)

# ─── Throttle state for sensor_update WebSocket events ───────────────────────
_sensor_last_emit: dict[str, float] = {}
_THROTTLE_SECONDS = 1.0


# ─── RBAC decorator ──────────────────────────────────────────────────────────

def require_roles(*roles):
    """Decorator: requires JWT and checks role membership."""
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            user_role = claims.get("role", "")
            if user_role not in roles:
                return jsonify({"error": "Insufficient permissions", "code": 403}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def all_roles(fn):
    """Decorator: requires valid JWT but any role is acceptable."""
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    return wrapper


# ─── Background MQTT listener ─────────────────────────────────────────────────

def build_mqtt_listener():
    client = mqtt.Client(client_id="gridguard_api_listener")

    def on_connect(c, userdata, flags, rc):
        if rc == 0:
            c.subscribe("grid/threats")
            c.subscribe("grid/+/sensors")

    def on_message(c, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
            topic = msg.topic

            if topic == "grid/threats":
                socketio.emit("new_threat", payload)

            elif topic.startswith("grid/") and topic.endswith("/sensors"):
                node_id = topic.split("/")[1]
                now = time.time()
                last = _sensor_last_emit.get(node_id, 0)
                if now - last >= _THROTTLE_SECONDS:
                    _sensor_last_emit[node_id] = now
                    socketio.emit("sensor_update", {"node_id": node_id, "data": payload})
        except Exception as e:
            pass  # Silent — high frequency topic

    client.on_connect = on_connect
    client.on_message = on_message
    return client


def start_mqtt_background():
    client = build_mqtt_listener()
    for attempt in range(20):
        try:
            client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
            break
        except Exception:
            time.sleep(2)
    client.loop_start()
    return client


# Start MQTT listener in background thread
_mqtt_thread = threading.Thread(target=start_mqtt_background, daemon=True)
_mqtt_thread.start()

# Shared MQTT publish client for attack simulation
_pub_client = mqtt.Client(client_id="gridguard_api_publisher")
for _attempt in range(20):
    try:
        _pub_client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        _pub_client.loop_start()
        break
    except Exception:
        time.sleep(2)


# ─── Auth endpoints ──────────────────────────────────────────────────────────

@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password required", "code": 400}), 400

    user = database.verify_user(DB_PATH, email, password)
    if not user:
        return jsonify({"error": "Invalid credentials", "code": 401}), 401

    additional_claims = {
        "email": user["email"],
        "role": user["role"],
        "name": user["name"],
    }
    token = create_access_token(identity=str(user["id"]), additional_claims=additional_claims)

    database.append_audit_log(
        DB_PATH,
        action="LOGIN",
        actor=user["email"],
        node_id=None,
        details={"role": user["role"]},
    )

    return jsonify({
        "token": token,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "role": user["role"],
            "name": user["name"],
        }
    }), 200


@app.route("/api/auth/me", methods=["GET"])
@jwt_required()
def me():
    claims = get_jwt()
    return jsonify({
        "email": claims.get("email"),
        "role": claims.get("role"),
        "name": claims.get("name"),
    }), 200


# ─── Grid endpoints ───────────────────────────────────────────────────────────

@app.route("/api/grid/nodes", methods=["GET"])
@all_roles
def get_nodes():
    nodes = database.get_all_nodes(DB_PATH)
    return jsonify(nodes), 200


@app.route("/api/grid/nodes/<node_id>/readings", methods=["GET"])
@require_roles("operator", "security_admin")
def get_node_readings(node_id):
    limit = int(request.args.get("limit", 50))
    readings = database.get_recent_readings(DB_PATH, node_id, limit)
    return jsonify(readings), 200


@app.route("/api/grid/nodes/<node_id>/isolate", methods=["POST"])
@require_roles("security_admin")
def isolate_node(node_id):
    claims = get_jwt()
    actor = claims.get("email", "unknown")

    database.update_node_status(DB_PATH, node_id, "isolated", {})
    database.append_audit_log(
        DB_PATH,
        action="NODE_ISOLATED",
        actor=actor,
        node_id=node_id,
        details={"reason": "Manual isolation by security admin"},
    )
    socketio.emit("node_status_change", {"node_id": node_id, "new_status": "isolated"})
    return jsonify({"success": True, "node_id": node_id, "new_status": "isolated"}), 200


@app.route("/api/grid/nodes/<node_id>/restore", methods=["POST"])
@require_roles("security_admin")
def restore_node(node_id):
    claims = get_jwt()
    actor = claims.get("email", "unknown")

    database.update_node_status(DB_PATH, node_id, "normal", {})
    database.append_audit_log(
        DB_PATH,
        action="NODE_RESTORED",
        actor=actor,
        node_id=node_id,
        details={"reason": "Manual restoration by security admin"},
    )
    socketio.emit("node_status_change", {"node_id": node_id, "new_status": "normal"})
    return jsonify({"success": True, "node_id": node_id, "new_status": "normal"}), 200


# ─── Threat endpoints ─────────────────────────────────────────────────────────

@app.route("/api/threats", methods=["GET"])
@require_roles("security_admin")
def get_threats():
    limit = int(request.args.get("limit", 20))
    severity = request.args.get("severity", None)
    threats = database.get_recent_threats(DB_PATH, limit=limit, severity=severity)
    return jsonify(threats), 200


@app.route("/api/threats/simulate", methods=["POST"])
@require_roles("security_admin")
def simulate_attack():
    claims = get_jwt()
    actor = claims.get("email", "unknown")
    data = request.get_json(silent=True) or {}

    node_id = data.get("node_id", "node_7")
    attack_type = data.get("attack_type", "ddos")
    duration = int(data.get("duration", 15))

    valid_attacks = ("ddos", "false_injection", "replay", "equipment_fault")
    if attack_type not in valid_attacks:
        return jsonify({"error": f"Invalid attack_type. Choose from: {valid_attacks}", "code": 400}), 400

    command = json.dumps({"node": node_id, "attack": attack_type, "duration": duration})
    _pub_client.publish("grid/control/attack", command, qos=1)

    database.append_audit_log(
        DB_PATH,
        action="ATTACK_SIMULATION",
        actor=actor,
        node_id=node_id,
        details={"attack_type": attack_type, "duration": duration, "note": "Manual attack simulation triggered"},
    )

    return jsonify({
        "success": True,
        "message": f"Attack simulation triggered on {node_id}",
        "node_id": node_id,
        "attack_type": attack_type,
        "duration": duration,
    }), 200


# ─── Audit endpoint ───────────────────────────────────────────────────────────

@app.route("/api/audit", methods=["GET"])
@require_roles("security_admin", "auditor")
def get_audit():
    limit = int(request.args.get("limit", 100))
    entries = database.get_audit_log(DB_PATH, limit=limit)
    return jsonify(entries), 200


# ─── Energy / stats endpoint ──────────────────────────────────────────────────

@app.route("/api/stats/energy", methods=["GET"])
@all_roles
def energy_stats():
    stats = database.get_energy_stats(DB_PATH)
    return jsonify(stats), 200


# ─── WebSocket events ─────────────────────────────────────────────────────────

@socketio.on("connect")
def handle_connect():
    print(f"[SOCKET] Client connected: {request.sid}")
    emit("connection_ack", {"server_time": time.time(), "message": "Connected to GridGuard"})


@socketio.on("disconnect")
def handle_disconnect():
    print(f"[SOCKET] Client disconnected: {request.sid}")


@socketio.on("request_full_state")
def handle_full_state():
    nodes = database.get_all_nodes(DB_PATH)
    threats = database.get_recent_threats(DB_PATH, limit=5)
    emit("full_state", {"nodes": nodes, "recent_threats": threats})


# ─── Error handlers ──────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found", "code": 404}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error", "code": 500}), 500


@jwt.unauthorized_loader
def missing_token_callback(reason):
    return jsonify({"error": "Missing or invalid token", "code": 401}), 401


@jwt.invalid_token_loader
def invalid_token_callback(reason):
    return jsonify({"error": "Invalid token", "code": 401}), 401


@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_data):
    return jsonify({"error": "Token expired", "code": 401}), 401


# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("[API] GridGuard API server starting on port 5000...")
    socketio.run(app, host="0.0.0.0", port=5000, debug=False)

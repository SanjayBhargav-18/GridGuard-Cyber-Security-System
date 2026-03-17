```
  ██████╗ ██████╗ ██╗██████╗  ██████╗ ██╗   ██╗ █████╗ ██████╗ ██████╗
 ██╔════╝ ██╔══██╗██║██╔══██╗██╔════╝ ██║   ██║██╔══██╗██╔══██╗██╔══██╗
 ██║  ███╗██████╔╝██║██║  ██║██║  ███╗██║   ██║███████║██████╔╝██║  ██║
 ██║   ██║██╔══██╗██║██║  ██║██║   ██║██║   ██║██╔══██║██╔══██╗██║  ██║
 ╚██████╔╝██║  ██║██║██████╔╝╚██████╔╝╚██████╔╝██║  ██║██║  ██║██████╔╝
  ╚═════╝ ╚═╝  ╚═╝╚═╝╚═════╝  ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝
```

# GridGuard — AI-Powered Cyber Resilience for Smart Energy Infrastructure

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![React](https://img.shields.io/badge/React-18-61DAFB)](https://reactjs.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## Problem Statement

Smart energy grids are increasingly connected to the internet and digital control systems (SCADA/ICS), creating critical attack surfaces for nation-state adversaries and cybercriminals. A successful cyberattack on power infrastructure can knock out electricity for millions, disable hospitals, and cause cascading economic collapse. Existing grid security relies on perimeter defenses that cannot detect sophisticated in-band attacks like false data injection or replay attacks that mimic legitimate traffic.

GridGuard addresses this gap with AI-powered anomaly detection that operates at the edge, providing real-time threat classification, automated response, and an immutable audit trail — all without requiring changes to existing grid hardware.

---

## Solution Overview

GridGuard is a 5-layer cyber-resilient platform for smart energy infrastructure:

- **Layer 1 — IoT Edge Simulation**: 10 smart grid substations publishing live telemetry over MQTT
- **Layer 2 — AI Detection Engine**: IsolationForest + SHAP explainability detecting 4 attack classes in real-time
- **Layer 3 — Secure API Gateway**: Flask REST API with JWT authentication and role-based access control
- **Layer 4 — Operational Dashboard**: React dashboard with live maps, threat feeds, and sustainability metrics
- **Layer 5 — Data & Persistence**: SQLite with immutable audit log, 500-reading rolling sensor archive

---

## Key Features

- 🤖 **AI Anomaly Detection** — IsolationForest with 200 estimators trained on 5,000 synthetic grid samples
- 🔍 **SHAP Explainability** — Every alert shows the top 3 contributing features with baseline comparisons
- 🛡️ **Role-Based Access Control** — Three roles: Operator (read-only), Security Admin (full control), Auditor (logs only)
- 📡 **Real-Time MQTT Pipeline** — Sub-second sensor telemetry stream from 10 simulated substations
- 🎭 **4 Attack Simulation Modes** — DDoS, False Data Injection, Replay Attack, Equipment Fault
- 📋 **Immutable Audit Trail** — Append-only SQLite log with all user actions and detections
- 🐳 **Full Docker Deployment** — Single `docker-compose up --build` starts all 5 services
- 🌿 **Sustainability Metrics** — CO₂ savings, renewable contribution, efficiency gains tracked live

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                      GRIDGUARD ARCHITECTURE                          │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  LAYER 1: IoT EDGE — 10 Smart Grid Substations              │     │
│  │  [node_1] [node_2] ... [node_10]  ──► MQTT grid/{id}/sensors│     │
│  └────────────────────────┬────────────────────────────────────┘     │
│                           │ MQTT (port 1883)                         │
│  ┌────────────────────────▼────────────────────────────────────┐     │
│  │  LAYER 2: AI DETECTION ENGINE                                │     │
│  │  IsolationForest + SHAP ──► Classify ──► Publish grid/threats│     │
│  └───────────┬─────────────────────────┬───────────────────────┘     │
│              │ SQLite writes            │ MQTT threats                │
│  ┌───────────▼──────────────────────────▼──────────────────────┐     │
│  │  LAYER 3: SECURE API GATEWAY (Flask + JWT + SocketIO)        │     │
│  │  REST /api/* ──► RBAC ──► DB read/write                     │     │
│  │  WebSocket ──► real-time push to browser                    │     │
│  └────────────────────────┬────────────────────────────────────┘     │
│                           │ HTTP + WebSocket                         │
│  ┌────────────────────────▼────────────────────────────────────┐     │
│  │  LAYER 4: REACT DASHBOARD (Vite + Recharts + Socket.io)     │     │
│  │  Grid Map | Threat Feed | Energy Charts | Audit Log         │     │
│  └─────────────────────────────────────────────────────────────┘     │
│                                                                       │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  LAYER 5: DATA PERSISTENCE (SQLite)                          │     │
│  │  sensor_readings | threats | node_status | audit_log | users │     │
│  └─────────────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

```bash
git clone https://github.com/yourusername/gridguard.git
cd gridguard
docker-compose up --build
```

Open http://localhost:3000 in your browser.

---

## Demo Accounts

| Email | Password | Role | Access Level |
|---|---|---|---|
| `op@grid.com` | `password123` | operator | Read-only grid view |
| `admin@grid.com` | `password123` | security_admin | Full control + attack simulation |
| `auditor@grid.com` | `password123` | auditor | Audit log read-only |

---

## Attack Scenarios

| Attack | How to Trigger | Expected Dashboard Response |
|---|---|---|
| **DDoS on SCADA** | Admin → Simulate Attack → ddos | Red CRITICAL alert, node isolated, voltage spike to 340-360V |
| **False Data Injection** | Admin → Simulate Attack → false_injection | HIGH alert, voltage drift +1.2V/reading shown in SHAP |
| **Replay Attack** | Admin → Simulate Attack → replay | HIGH alert, "static values" anomaly, rolling std → 0 |
| **Equipment Fault** | Admin → Simulate Attack → equipment_fault | MEDIUM alert, power=0kW, frequency < 45Hz |

---

## Tech Stack

| Component | Technology | Purpose |
|---|---|---|
| IoT Simulator | Python 3.11 + paho-mqtt | 10-node substation telemetry |
| Message Broker | Eclipse Mosquitto 2 | MQTT pub/sub backbone |
| AI Engine | scikit-learn IsolationForest | Real-time anomaly detection |
| Explainability | SHAP TreeExplainer | Feature importance per alert |
| API Server | Flask 3.0 + Flask-SocketIO | REST API + real-time WebSocket |
| Authentication | JWT (Flask-JWT-Extended) | Stateless token auth |
| Database | SQLite | Sensor archive + audit trail |
| Dashboard | React 18 + Vite + Recharts | Live monitoring UI |
| Containerization | Docker + Docker Compose | One-command deployment |
| Reverse Proxy | nginx (Alpine) | SPA routing + API proxy |

---

## Evaluation Criteria Coverage

| Hackathon Criterion | GridGuard Feature |
|---|---|
| **Cybersecurity** | IsolationForest detection, JWT RBAC, immutable audit trail, 4 attack type classifiers |
| **AI/ML Innovation** | SHAP explainability, feature engineering, IsolationForest with rolling buffers |
| **Sustainability** | CO₂ savings tracker, efficiency gain metrics, renewable % dashboard |
| **Real-time Operation** | MQTT pipeline, WebSocket push, live sensor visualization |
| **Scalability** | Docker Compose, stateless API, edge-deployable on Raspberry Pi |
| **Completeness** | End-to-end: simulator → AI → API → dashboard, fully functional |

---

## License

MIT License — see [LICENSE](LICENSE) for details.

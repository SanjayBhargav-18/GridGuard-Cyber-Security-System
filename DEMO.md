# GridGuard Demo Guide

## Step 1 — Start the System

```bash
cd gridguard
docker-compose up --build
```

Wait ~90 seconds for all services to start. You will see:
- `[SIMULATOR] GridGuard IoT Simulator started. Publishing 10 nodes...`
- `[AI ENGINE] GridGuard detection engine active. Monitoring 10 nodes...`
- `[API] GridGuard API server starting on port 5000...`

Open **http://localhost:3000** in your browser.

---

## Step 2 — Log In as Each User

### Grid Operator (read-only)
1. Click **"Login as Operator"** on the login page
2. You will see the Grid Map with live node data
3. You can view Energy metrics and no threat simulation controls appear
4. The role badge shows: **OPERATOR**

### Security Admin (full control)
1. Click **"Login as Security Admin"**
2. The **"Simulate Attack"** button appears in the top navbar
3. You can view Threats, isolate and restore nodes, and trigger attacks
4. The role badge shows: **SECURITY ADMIN**

### Government Auditor (audit read-only)
1. Click **"Login as Auditor"**
2. You can switch to the **Audit Log** tab and view all entries
3. No modification controls appear
4. The role badge shows: **AUDITOR**

---

## Step 3 — Trigger Each Attack Type

All attack simulations require the Security Admin account.

### DDoS on SCADA
1. Click **"Simulate Attack"** in the navbar
2. Select target node: **node_7** (or any node)
3. Select attack type: **ddos**
4. Click **"Launch Simulation"**
5. Duration: 15 seconds

### False Data Injection
1. Follow the same steps, select **false_injection**
2. Voltage values will drift +1.2V per reading for the duration

### Replay Attack
1. Select **replay** in the modal
2. All sensor values become suspiciously static (near-zero variance)

### Equipment Fault
1. Select **equipment_fault**
2. Power drops to 0 kW, frequency falls below 45 Hz

---

## Step 4 — What to Expect in the Dashboard

After triggering an attack:

1. **System Status bar** changes from green "SECURE" to red "⚠ THREAT DETECTED" with pulsing animation
2. **Threats tab** shows the new threat card sliding in from top with:
   - Severity badge (CRITICAL / HIGH / MEDIUM) 
   - Confidence percentage bar
   - SHAP top-2 feature contributions (e.g., "voltage: +48.2% above baseline")
   - Auto-action note: "Node isolated • Audit logged"
3. **Grid Map** — the targeted node's border turns red and pulses
4. If admin, the node status badge shows **"isolated"**
5. An alert sound beep plays in the browser

---

## Step 5 — Isolate and Restore a Node Manually

### Isolate
1. Log in as Security Admin
2. Go to **Grid Map** tab
3. Click on any node card
4. A popup appears with **"Isolate Node"** button
5. Click it — the node border turns red and pulses

### Restore
1. Click the same node (now showing isolated)
2. The popup shows **"Restore Node"**
3. Click it — the node returns to normal status
4. The Audit Log records: `NODE_ISOLATED` and `NODE_RESTORED` actions

---

## Step 6 — Reading the Audit Log

1. Log in as Security Admin or Auditor
2. Go to **Audit Log** tab
3. The immutable trail banner appears at top
4. Table shows: Timestamp | Action | Actor | Node | Details
5. Color-coded actions: blue=login, red=isolation, green=restoration, amber=simulation
6. Use **← →** pagination buttons to navigate pages
7. Click **Export CSV** to download the visible page as a CSV file

---

## Troubleshooting

### MQTT broker won't connect
- Check if port 1883 is free: `netstat -an | grep 1883`
- Ensure Docker is running: `docker-compose ps`
- View broker logs: `docker-compose logs mqtt_broker`

### AI engine crashes on startup
- The engine auto-trains if model files are missing; this can take 30-60 seconds
- View logs: `docker-compose logs ai_engine`
- If it fails, run training manually inside the container:
  ```bash
  docker exec -it gridguard_ai python train.py
  ```

### Dashboard shows no data / blank nodes
- Wait 30 seconds for the simulator to connect and publish
- Check API is running: `curl http://localhost:5000/api/grid/nodes`
- Check browser console for WebSocket errors
- Try refreshing the page after login

### Login returns 401
- Ensure the API container started correctly: `docker-compose logs api_server`
- The database is seeded on first startup; if it failed, restart: `docker-compose restart api_server`

### Slow threat detection
- The AI engine processes messages asynchronously — detection typically appears within 1-3 seconds of an anomaly
- If no threats appear after 20 seconds, check: `docker-compose logs ai_engine`

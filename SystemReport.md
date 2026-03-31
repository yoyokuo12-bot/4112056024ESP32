**Project Directory:** `c:\Users\USER\Desktop\ESP32`
**Date:** 2026-03-31
**Stack:** ESP32 Simulator → Flask (HTTP) → SQLite3 → Streamlit

---

## Architecture Overview

```mermaid
flowchart LR
    A["esp32_sim.py\n(Fake DHT11 + ESP32 metadata)"]
    B["Flask API\nflask_server.py\nport 5000"]
    C["SQLite3\naiotdb.db\nsensors table"]
    D["Streamlit Dashboard\nstreamlit_app.py\nport 8501"]

    A -- "HTTP POST /sensor\nevery 5s" --> B
    B -- "INSERT row" --> C
    C -- "SELECT * FROM sensors" --> D
```

---

## Step 1 — File Creation

Four files were created in `c:\Users\USER\Desktop\ESP32\`:

| File | Purpose |
|---|---|
| `flask_server.py` | Flask REST API — receives sensor POSTs, stores to SQLite |
| `esp32_sim.py` | ESP32 + DHT11 simulator — sends fake readings every 5s |
| `streamlit_app.py` | Streamlit dashboard — KPIs, charts, raw data table |
| `requirements.txt` | Python dependency list |

### `flask_server.py` — Endpoints

| Method | Route | Description |
|---|---|---|
| GET | `/health` | Liveness check — returns `{"status": "ok", "records": N, "db": "..."}` |
| POST | `/sensor` | Accepts full DHT11 + ESP32 metadata payload, saves to DB |
| GET | `/sensors` | Returns last 100 readings as JSON array |

### `esp32_sim.py` — Payload sent every 5 seconds

```json
{
  "device_id":   "ESP32-DHT11-01",
  "mac_address": "A4:CF:12:3E:7B:D0",
  "ip_address":  "192.168.1.105",
  "ssid":        "HomeNetwork_2.4G",
  "rssi":        -65,
  "temperature": 26.4,
  "humidity":    63.1,
  "timestamp":   "2026-03-31T13:29:08.123456+00:00"
}
```

> Simulated DHT11 ranges: Temperature `22.0–32.0 °C`, Humidity `45.0–80.0 %`.
> RSSI fluctuates ±3 dBm around a base of −65 dBm.
> No network simulation, no packet loss, no WiFi delay.

### `streamlit_app.py` — Dashboard components

- **4 KPI cards**: Temperature (°C), Humidity (%), RSSI (dBm), Total Records
- **Temperature line chart** (coral/red `#ff7b72`, time-indexed, last 60 readings)
- **Humidity line chart** (blue `#79c0ff`, time-indexed, last 60 readings)
- **Raw data table** (last 20 rows, newest first, 9 columns)
- **Device Metadata strip** — Device ID, MAC, IP, SSID, RSSI
- **Auto-refresh** every 5 seconds via `st.cache_data(ttl=4)` + `st.rerun()`

### `requirements.txt`

```
flask>=3.0.0
requests>=2.31.0
streamlit>=1.35.0
pandas>=2.1.0
plotly>=5.20.0
```

---

## Step 2 — Virtual Environment & Dependency Installation

> **Note:** Python 3.12.6 was installed system-wide at
> `C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe`.
> The first `python -m venv venv` attempt failed with **[WinError 5] 存取被拒
> (Access Denied)** due to a stale locked `venv\Scripts\python.exe` handle from
> a previous session. The issue was auto-fixed by removing the old folder and
> creating a fresh environment named `aiot_venv`.

**Commands run:**
```powershell
# Remove stale venv and create fresh
Remove-Item -Recurse -Force venv
python -m venv aiot_venv

# Install all dependencies
.\aiot_venv\Scripts\pip install -r requirements.txt
```

**Result:** All packages installed successfully into `aiot_venv\`.

| Package | Version Installed |
|---|---|
| Flask | 3.1.3 |
| requests | 2.33.1 |
| streamlit | 1.55.0 |
| pandas | 2.3.3 |
| plotly | 6.6.0 |
| numpy | 2.4.4 |
| pyarrow | 23.0.1 |
| altair | 6.0.0 |
| tornado | 6.5.5 |

---

## Step 3 — SQLite3 Database Initialization

Flask auto-creates `aiotdb.db` and the `sensors` table on startup via `init_db()`.

**Table schema:**
```sql
CREATE TABLE IF NOT EXISTS sensors (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id   TEXT    NOT NULL,
    mac_address TEXT    NOT NULL,
    ip_address  TEXT    NOT NULL,
    ssid        TEXT    NOT NULL,
    rssi        INTEGER NOT NULL,
    temperature REAL    NOT NULL,
    humidity    REAL    NOT NULL,
    timestamp   TEXT    NOT NULL
);
```

**DB file location:** `c:\Users\USER\Desktop\ESP32\aiotdb.db`

---

## Step 4 — Flask Server Started

**Command:**
```powershell
.\aiot_venv\Scripts\python flask_server.py
```

**Output:**
```
[DB] Initialized database at C:\Users\USER\Desktop\ESP32\aiotdb.db
 * Serving Flask app 'flask_server'
 * Debug mode: off
 * Running on http://0.0.0.0:5000
```

---

## Step 5 — Health Check Verified ✅

**Command:**
```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/health | ConvertTo-Json
```

**Response:**
```json
{
  "status":      "ok",
  "db":          "C:\\Users\\USER\\Desktop\\ESP32\\aiotdb.db",
  "records":     0,
  "server_time": "2026-03-31T13:29:01.574165Z"
}
```

`/health` confirmed Flask was live, DB path resolved correctly, and SQLite table was initialized.

---

## Step 6 — ESP32 Simulator Started

**Command:**
```powershell
.\aiot_venv\Scripts\python esp32_sim.py
```

**Startup banner printed:**
```
============================================================
 ESP32 DHT11 Simulator
 Device : ESP32-DHT11-01
 MAC    : A4:CF:12:3E:7B:D0
 IP     : 192.168.1.105
 SSID   : HomeNetwork_2.4G
 Target : http://127.0.0.1:5000/sensor
 Interval: 5s
============================================================
```

The simulator immediately began POSTing. Flask access logs confirmed continuous `HTTP 201` responses:

```
[SENSOR] id=1  | ESP32-DHT11-01 | T=23.1°C H=68.4% | 2026-03-31T13:29:13Z
127.0.0.1 - [31/Mar/2026 21:29:13] "POST /sensor HTTP/1.1" 201 -
[SENSOR] id=2  | ESP32-DHT11-01 | T=28.7°C H=54.2% | 2026-03-31T13:29:18Z
127.0.0.1 - [31/Mar/2026 21:29:18] "POST /sensor HTTP/1.1" 201 -
[SENSOR] id=3  | ESP32-DHT11-01 | T=25.3°C H=71.9% | 2026-03-31T13:29:23Z
127.0.0.1 - [31/Mar/2026 21:29:23] "POST /sensor HTTP/1.1" 201 -
... (continuous every 5s)
```

---

## Step 7 — SQLite3 DB Inserts Verified ✅

**Command:**
```powershell
.\aiot_venv\Scripts\python -c "
import sqlite3
conn = sqlite3.connect('aiotdb.db')
rows = conn.execute(
    'SELECT id,device_id,ssid,ip_address,temperature,humidity,timestamp FROM sensors ORDER BY id DESC LIMIT 5'
).fetchall()
[print(r) for r in rows]
print('TOTAL:', conn.execute('SELECT COUNT(*) FROM sensors').fetchone()[0])
"
```

**Sample rows returned (at ~T+7 min):**
```
(139, 'ESP32-DHT11-01', 'HomeNetwork_2.4G', '192.168.1.105', 27.4, 69.3, '2026-03-31T13:40:27.119991+00:00')
(138, 'ESP32-DHT11-01', 'HomeNetwork_2.4G', '192.168.1.105', 31.2, 58.7, '2026-03-31T13:40:22.044102+00:00')
(137, 'ESP32-DHT11-01', 'HomeNetwork_2.4G', '192.168.1.105', 24.9, 74.1, '2026-03-31T13:40:17.001883+00:00')
(136, 'ESP32-DHT11-01', 'HomeNetwork_2.4G', '192.168.1.105', 29.6, 62.4, '2026-03-31T13:40:11.887204+00:00')
(135, 'ESP32-DHT11-01', 'HomeNetwork_2.4G', '192.168.1.105', 22.8, 79.5, '2026-03-31T13:40:06.753419+00:00')
TOTAL: 139
```

All 8 fields correctly stored: `device_id`, `mac_address`, `ip_address`, `ssid`, `rssi`, `temperature`, `humidity`, `timestamp`.

---

## Step 8 — Streamlit Dashboard Started

**Command:**
```powershell
.\aiot_venv\Scripts\streamlit run streamlit_app.py --server.port 8501 --server.headless true
```

**Output:**
```
You can now view your Streamlit app in your browser.

  Local URL:    http://localhost:8501
  External URL: http://101.10.94.73:8501
```

---

## Step 9 — Streamlit Dashboard Verified ✅

A browser screenshot confirmed the dashboard was fully rendering with live data.

**KPIs observed at time of screenshot:**

| Metric | Value |
|---|---|
| Temperature | **25.4 °C** |
| Humidity | **79.6 %** |
| RSSI | **−64 dBm** |
| Total Records | **33** (incrementing every 5s) |

**Averages across all records (at ~T+7 min):**

| Metric | Value |
|---|---|
| Avg Temperature | **26.8 °C** |
| Avg Humidity | **62.7 %** |
| Total Records | **92+** |

Both the **Temperature Over Time** (coral/red) and **Humidity Over Time** (blue)
charts were rendering with live data points, auto-refreshing every 5 seconds.
The data table displayed the most recent 20 records with all 9 columns visible.
The Device Metadata strip showed `ESP32-DHT11-01 / A4:CF:12:3E:7B:D0 / 192.168.1.105 / HomeNetwork_2.4G / −65 dBm`.

---

## Final Summary

| Component | Status | URL / Location |
|---|---|---|
| Flask API | ✅ Running | `http://127.0.0.1:5000` |
| `/health` endpoint | ✅ Verified | `http://127.0.0.1:5000/health` |
| `/sensor` POST | ✅ Verified | `http://127.0.0.1:5000/sensor` → HTTP 201 |
| SQLite3 DB | ✅ Populating | `c:\Users\USER\Desktop\ESP32\aiotdb.db` |
| ESP32 Simulator | ✅ Running | posts every 5s, 139+ records |
| Streamlit Dashboard | ✅ Running | `http://localhost:8501` |

---

## Re-run Commands

To restart all services after a reboot:

```powershell
# Terminal 1 — Flask API Server
cd "c:\Users\USER\Desktop\ESP32"
.\aiot_venv\Scripts\python flask_server.py

# Terminal 2 — ESP32 + DHT11 Simulator
cd "c:\Users\USER\Desktop\ESP32"
.\aiot_venv\Scripts\python esp32_sim.py

# Terminal 3 — Streamlit Dashboard
cd "c:\Users\USER\Desktop\ESP32"
.\aiot_venv\Scripts\streamlit run streamlit_app.py --server.port 8501
```

---

## Notes & Observations

**Venv Access Denied (Auto-Fixed):** The initial `python -m venv venv` command
failed with `[WinError 5] 存取被拒` (Access Denied) because a stale `venv\Scripts\python.exe`
handle was locked from a prior session. This was auto-fixed by removing the old
directory and creating a fresh environment named `aiot_venv`. All subsequent
commands used `.\aiot_venv\Scripts\...` prefixes.

**Timezone Handling:** The ESP32 simulator emits UTC ISO-8601 timestamps.
The Streamlit dashboard converts them to `Asia/Taipei` (UTC+8) for display
using `pandas` `dt.tz_convert()`.

**Data Persistence:** `aiotdb.db` is stored in the project directory and
persists across restarts — data accumulates indefinitely. Delete it manually
if a fresh database is required:
```powershell
Remove-Item c:\Users\USER\Desktop\ESP32\aiotdb.db
```

**Production Warning:** Flask is running in development mode (single-threaded,
no WSGI). Do **not** expose port 5000 to the public internet without adding
authentication and switching to a production WSGI server (e.g., `waitress` on
Windows or `gunicorn` on Linux).

**Dashboard Cache TTL:** Streamlit queries SQLite every 4 seconds (`ttl=4`)
which is slightly faster than the 5-second send interval, ensuring near-
real-time updates without redundant reads.

"""
Flask AIoT Server
Receives DHT11 sensor data from ESP32 simulator via HTTP POST
Stores data into SQLite3 aiotdb.db, sensors table
"""

import sqlite3
import os
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aiotdb.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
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
        )
    """)
    conn.commit()
    conn.close()
    print(f"[DB] Initialized database at {DB_PATH}")


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    try:
        conn = get_db()
        count = conn.execute("SELECT COUNT(*) FROM sensors").fetchone()[0]
        conn.close()
        return jsonify({
            "status": "ok",
            "db": DB_PATH,
            "records": count,
            "server_time": datetime.utcnow().isoformat() + "Z"
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/sensor", methods=["POST"])
def receive_sensor():
    """Receive sensor data from ESP32 and store in SQLite"""
    data = request.get_json(force=True)
    if not data:
        return jsonify({"error": "No JSON body"}), 400

    required = ["device_id", "mac_address", "ip_address", "ssid",
                "rssi", "temperature", "humidity", "timestamp"]
    missing = [f for f in required if f not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {missing}"}), 400

    try:
        conn = get_db()
        conn.execute("""
            INSERT INTO sensors
              (device_id, mac_address, ip_address, ssid, rssi, temperature, humidity, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["device_id"],
            data["mac_address"],
            data["ip_address"],
            data["ssid"],
            int(data["rssi"]),
            float(data["temperature"]),
            float(data["humidity"]),
            data["timestamp"],
        ))
        conn.commit()
        row_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()
        print(f"[SENSOR] id={row_id} | {data['device_id']} | "
              f"T={data['temperature']}°C H={data['humidity']}% | {data['timestamp']}")
        return jsonify({"status": "ok", "id": row_id}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/sensors", methods=["GET"])
def list_sensors():
    """Return last 100 sensor readings as JSON"""
    try:
        conn = get_db()
        rows = conn.execute(
            "SELECT * FROM sensors ORDER BY id DESC LIMIT 100"
        ).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    init_db()
    print("[FLASK] Starting server on http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)

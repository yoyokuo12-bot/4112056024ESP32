"""
ESP32 DHT11 Simulator
Mimics a WiFi-connected ESP32 board sending temperature & humidity readings
to the Flask /sensor endpoint every 5 seconds.
No network simulation, no packet loss, no WiFi delay.
"""

import time
import random
import requests
from datetime import datetime, timezone

# ── Simulated ESP32 / WiFi metadata ────────────────────────────────────────────
DEVICE_ID   = "ESP32-DHT11-01"
MAC_ADDRESS = "A4:CF:12:3E:7B:D0"
IP_ADDRESS  = "192.168.1.105"
SSID        = "HomeNetwork_2.4G"
RSSI_BASE   = -65          # dBm, reasonable indoor value

FLASK_URL   = "http://127.0.0.1:5000/sensor"
INTERVAL_S  = 5


def fake_dht11():
    """
    Generate realistic DHT11-like readings.
    DHT11 range: Temp 0-50°C (±2°C), Humidity 20-90% RH (±5%).
    We simulate a slowly-drifting indoor environment.
    """
    temperature = round(random.uniform(22.0, 32.0), 1)
    humidity    = round(random.uniform(45.0, 80.0), 1)
    return temperature, humidity


def fake_rssi():
    """Slight RSSI fluctuation ±3 dBm around base."""
    return RSSI_BASE + random.randint(-3, 3)


def send_reading(seq: int):
    temperature, humidity = fake_dht11()
    rssi      = fake_rssi()
    timestamp = datetime.now(timezone.utc).isoformat()

    payload = {
        "device_id":   DEVICE_ID,
        "mac_address": MAC_ADDRESS,
        "ip_address":  IP_ADDRESS,
        "ssid":        SSID,
        "rssi":        rssi,
        "temperature": temperature,
        "humidity":    humidity,
        "timestamp":   timestamp,
    }

    try:
        resp = requests.post(FLASK_URL, json=payload, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        print(f"[#{seq:04d}] Sent → T={temperature}°C  H={humidity}%  "
              f"RSSI={rssi}dBm  →  Flask id={data.get('id')}")
    except requests.exceptions.ConnectionError:
        print(f"[#{seq:04d}] ERROR: Cannot connect to Flask at {FLASK_URL}. "
              "Is the server running?")
    except Exception as exc:
        print(f"[#{seq:04d}] ERROR: {exc}")


def main():
    print("=" * 60)
    print(" ESP32 DHT11 Simulator")
    print(f" Device : {DEVICE_ID}")
    print(f" MAC    : {MAC_ADDRESS}")
    print(f" IP     : {IP_ADDRESS}")
    print(f" SSID   : {SSID}")
    print(f" Target : {FLASK_URL}")
    print(f" Interval: {INTERVAL_S}s")
    print("=" * 60)

    seq = 1
    while True:
        send_reading(seq)
        seq += 1
        time.sleep(INTERVAL_S)


if __name__ == "__main__":
    main()

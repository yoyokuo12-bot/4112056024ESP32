"""
Streamlit AIoT Dashboard
Reads sensor data from SQLite3 aiotdb.db and displays:
  - KPI cards (latest temperature, humidity, RSSI, record count)
  - Data table
  - Temperature over time chart
  - Humidity over time chart
Auto-refreshes every 5 seconds.
"""

import sqlite3
import os
import time
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ESP32 AIoT Dashboard",
    page_icon="🌡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── CSS Theming ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  /* Dark background */
  .stApp { background: #0d1117; color: #e6edf3; }

  /* KPI cards */
  .kpi-card {
    background: linear-gradient(135deg, #161b22 0%, #21262d 100%);
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 20px 24px;
    text-align: center;
    box-shadow: 0 4px 16px rgba(0,0,0,0.4);
  }
  .kpi-label { font-size: 13px; color: #8b949e; letter-spacing: 0.05em; text-transform: uppercase; }
  .kpi-value { font-size: 36px; font-weight: 700; margin: 6px 0 0; }
  .kpi-temp  { color: #ff7b72; }
  .kpi-hum   { color: #79c0ff; }
  .kpi-rssi  { color: #d2a8ff; }
  .kpi-count { color: #56d364; }

  /* Section headings */
  .section-title {
    font-size: 18px; font-weight: 600; color: #e6edf3;
    margin: 28px 0 10px; border-left: 4px solid #388bfd;
    padding-left: 10px;
  }

  /* Hide Streamlit branding */
  #MainMenu, footer, header { visibility: hidden; }
  .block-container { padding-top: 1.5rem; }
</style>
""", unsafe_allow_html=True)

# ── DB utility ─────────────────────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aiotdb.db")


@st.cache_data(ttl=4)      # refresh every 4 s (< 5 s send interval)
def load_data() -> pd.DataFrame:
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        "SELECT * FROM sensors ORDER BY id ASC", conn
    )
    conn.close()
    if not df.empty:
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
        df["timestamp"] = df["timestamp"].dt.tz_convert("Asia/Taipei")
    return df


# ── Header ─────────────────────────────────────────────────────────────────────
col_title, col_refresh = st.columns([5, 1])
with col_title:
    st.markdown("## 🌡️ ESP32 AIoT Dashboard")
    st.caption(f"Live feed from **ESP32-DHT11-01** via Flask → SQLite | "
               f"Last updated: {datetime.now().strftime('%H:%M:%S')}")
with col_refresh:
    st.write("")
    if st.button("🔄 Refresh Now"):
        st.cache_data.clear()
        st.rerun()

st.divider()

# ── Load data ──────────────────────────────────────────────────────────────────
df = load_data()

if df.empty:
    st.warning("⚠️ No data yet — make sure Flask is running and the ESP32 simulator is sending data.")
    st.info(f"Waiting for records in **{DB_PATH}** …")
    time.sleep(5)
    st.rerun()
else:
    latest = df.iloc[-1]

    # ── KPI Cards ──────────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📊 Live KPIs</div>', unsafe_allow_html=True)
    k1, k2, k3, k4 = st.columns(4)

    with k1:
        st.markdown(f"""
        <div class="kpi-card">
          <div class="kpi-label">🌡️ Temperature</div>
          <div class="kpi-value kpi-temp">{latest['temperature']:.1f} °C</div>
        </div>""", unsafe_allow_html=True)

    with k2:
        st.markdown(f"""
        <div class="kpi-card">
          <div class="kpi-label">💧 Humidity</div>
          <div class="kpi-value kpi-hum">{latest['humidity']:.1f} %</div>
        </div>""", unsafe_allow_html=True)

    with k3:
        st.markdown(f"""
        <div class="kpi-card">
          <div class="kpi-label">📶 RSSI</div>
          <div class="kpi-value kpi-rssi">{latest['rssi']} dBm</div>
        </div>""", unsafe_allow_html=True)

    with k4:
        st.markdown(f"""
        <div class="kpi-card">
          <div class="kpi-label">📦 Total Records</div>
          <div class="kpi-value kpi-count">{len(df)}</div>
        </div>""", unsafe_allow_html=True)

    st.write("")   # spacer

    # ── Charts ─────────────────────────────────────────────────────────────────
    plot_df = df.tail(60)   # last 60 readings for charts

    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        st.markdown('<div class="section-title">🌡️ Temperature Over Time</div>', unsafe_allow_html=True)
        fig_temp = px.line(
            plot_df, x="timestamp", y="temperature",
            labels={"timestamp": "Time", "temperature": "Temperature (°C)"},
            color_discrete_sequence=["#ff7b72"],
            template="plotly_dark",
        )
        fig_temp.update_traces(line_width=2, mode="lines+markers", marker_size=4)
        fig_temp.update_layout(
            paper_bgcolor="#0d1117", plot_bgcolor="#161b22",
            margin=dict(l=10, r=10, t=10, b=10),
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="#21262d"),
            height=320,
        )
        st.plotly_chart(fig_temp, use_container_width=True)

    with col_chart2:
        st.markdown('<div class="section-title">💧 Humidity Over Time</div>', unsafe_allow_html=True)
        fig_hum = px.line(
            plot_df, x="timestamp", y="humidity",
            labels={"timestamp": "Time", "humidity": "Humidity (%)"},
            color_discrete_sequence=["#79c0ff"],
            template="plotly_dark",
        )
        fig_hum.update_traces(line_width=2, mode="lines+markers", marker_size=4)
        fig_hum.update_layout(
            paper_bgcolor="#0d1117", plot_bgcolor="#161b22",
            margin=dict(l=10, r=10, t=10, b=10),
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="#21262d"),
            height=320,
        )
        st.plotly_chart(fig_hum, use_container_width=True)

    # ── Data Table ─────────────────────────────────────────────────────────────
    st.markdown('<div class="section-title">📋 Recent Readings</div>', unsafe_allow_html=True)
    display_df = df.tail(20).sort_values("id", ascending=False).copy()
    display_df["timestamp"] = display_df["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")
    display_df = display_df.rename(columns={
        "id": "ID", "device_id": "Device", "mac_address": "MAC",
        "ip_address": "IP", "ssid": "SSID", "rssi": "RSSI (dBm)",
        "temperature": "Temp (°C)", "humidity": "Humidity (%)", "timestamp": "Timestamp"
    })
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    # ── Device metadata sidebar card ───────────────────────────────────────────
    st.markdown('<div class="section-title">📡 Device Metadata</div>', unsafe_allow_html=True)
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Device ID", latest["device_id"])
    m2.metric("MAC Address", latest["mac_address"])
    m3.metric("IP Address", latest["ip_address"])
    m4.metric("SSID", latest["ssid"])
    m5.metric("RSSI", f"{latest['rssi']} dBm")

# ── Auto-refresh every 5 s ─────────────────────────────────────────────────────
st.caption("⏱️ Auto-refreshing every 5 seconds …")
time.sleep(5)
st.rerun()

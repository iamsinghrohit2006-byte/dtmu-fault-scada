import streamlit as st
import numpy as np
import plotly.graph_objects as go
import json
import os
import time
from datetime import datetime

st.set_page_config(
    page_title="DTMU Multi-Fault SCADA Gateway",
    page_icon="⚡",
    layout="wide"
)

LINE_LENGTH = 500.0
V_PROP = 0.67 * 3.0e8
FREQS = np.linspace(100e3, 3.0e6, 512)
DELTA_F = FREQS[1] - FREQS[0]

FEEDERS = ["Feeder-1", "Feeder-2", "Feeder-3"]
PHASES = ["R-Phase", "Y-Phase", "B-Phase"]

BASE_CURRENTS = np.array([
    [15.2, 14.8, 16.1],
    [22.4, 21.0, 23.5],
    [18.0, 17.5, 19.2]
])

def load_faults():
    if os.path.exists("grid_state.json"):
        try:
            with open("grid_state.json", "r") as f:
                data = json.load(f)
                return data.get("faults", [])
        except Exception:
            pass
    return []

def compute_fdr_dsp(fault_list, n_fft=4096):
    alpha = 0.0006 * np.sqrt(FREQS / 1e6)
    beta = 2 * np.pi * FREQS / V_PROP
    gamma = alpha + 1j * beta
    
    if len(fault_list) > 0:
        s11 = np.zeros(len(FREQS), dtype=complex)
        for f in fault_list:
            d = float(f["distance_meters"])
            s11 += 0.95 * np.exp(-2 * gamma * d)
        s11 = s11 / np.sqrt(len(fault_list))
    else:
        s11 = 0.04 * np.exp(-2 * gamma * LINE_LENGTH)
        
    s11 += np.random.normal(0, 0.015, len(FREQS)) + 1j * np.random.normal(0, 0.015, len(FREQS))
    profile = np.abs(np.fft.ifft(s11 * np.hanning(len(s11)), n=n_fft))
    dist_axis = (np.linspace(0, 1.0 / DELTA_F, n_fft) * V_PROP) / 2.0
    
    mask = dist_axis <= LINE_LENGTH
    return dist_axis[mask], profile[mask]

# Read active faults
faults = load_faults()

# Map cuts into a lookup dictionary: (feeder_idx, phase_idx) -> distance
cut_lookup = {}
for f in faults:
    if f["feeder"] in FEEDERS and f["phase"] in PHASES:
        fi = FEEDERS.index(f["feeder"])
        pi = PHASES.index(f["phase"])
        cut_lookup[(fi, pi)] = float(f["distance_meters"])

# Calculate live currents
currents = BASE_CURRENTS + np.random.normal(0, 0.15, BASE_CURRENTS.shape)
for (fi, pi) in cut_lookup.keys():
    currents[fi, pi] = np.random.uniform(0.50, 1.00) # Severed lines have low current

dist_x, prof_y = compute_fdr_dsp(faults)

# UI Display
st.title("⚡ DTMU SCADA Multi-Conductor Fault Monitor")
st.caption("Synchronous 9-Channel CT Surveillance | Multi-Echo FDR Verification")

# 9-Wire Status Grid
st.subheader(f"🌐 Overhead Line Grid ({len(faults)} Severed Lines)")
cols = st.columns(3)

for fi, f_name in enumerate(FEEDERS):
    with cols[fi]:
        st.markdown(f"### {f_name}")
        for pi, p_name in enumerate(["R", "Y", "B"]):
            i_val = currents[fi, pi]
            is_broken = (fi, pi) in cut_lookup
            
            if is_broken:
                b_dist = cut_lookup[(fi, pi)]
                st.error(f"❌ **Phase-{p_name} SEVERED**\nCurrent: **{i_val:.2f} A**\nBreak: **{b_dist:.1f} m**")
            else:
                st.success(f"✅ **Phase-{p_name} INTACT**\nCurrent: **{i_val:.2f} A**\nStatus: Normal")

st.markdown("---")

# Global Alarm Banner
if len(faults) > 0:
    summary_items = [f"`{f['feeder']} - {f['phase']}` at **{f['distance_meters']:.1f}m**" for f in faults]
    st.error(f"""
    🚨 **CRITICAL TRANSMISSION ALARM — {len(faults)} CONDUCTOR BREAK(S) DETECTED**  
    * **Damaged Conductors:** {", ".join(summary_items)}  
    * **SCADA Status:** Dispatched via Ra-02 LoRa Mesh Gateway.
    """)
else:
    st.info("🟢 **GRID NOMINAL:** Continuous 9-channel CT surveillance active. All 9 transmission lines healthy.")

# Diagnostic Charts
c1, c2 = st.columns(2)

with c1:
    st.subheader("📊 9-Channel Current Sensor Readout")
    labels = [f"{f[:2]}-{p[0]}" for f in ["F1","F2","F3"] for p in ['R','Y','B']]
    vals = currents.flatten()
    colors = ['#EF4444' if v < 2.0 else '#2563EB' for v in vals]
    
    fig_ct = go.Figure(go.Bar(
        x=labels, y=vals,
        marker_color=colors,
        text=[f"{v:.1f}A" for v in vals],
        textposition='auto'
    ))
    fig_ct.add_hline(y=2.0, line_dash="dash", line_color="red", annotation_text="Threshold (2.0A)")
    fig_ct.update_layout(yaxis_title="Current (A)", height=320, margin=dict(l=10, r=10, t=25, b=10))
    st.plotly_chart(fig_ct, use_container_width=True)

with c2:
    st.subheader("📍 Multi-Discontinuity FDR Waveform")
    fig_fdr = go.Figure()
    fig_fdr.add_trace(go.Scatter(x=dist_x, y=prof_y, mode='lines', line=dict(color='#059669', width=2), name="Reflection"))
    
    for f in faults:
        d = float(f["distance_meters"])
        fig_fdr.add_vline(x=d, line_dash="dash", line_color="red", annotation_text=f"{d:.1f}m")
        
    fig_fdr.update_layout(xaxis_title="Distance (Meters)", yaxis_title="Echo Amplitude", height=320, margin=dict(l=10, r=10, t=25, b=10))
    st.plotly_chart(fig_fdr, use_container_width=True)

# Auto-refresh
time.sleep(1)
st.rerun()
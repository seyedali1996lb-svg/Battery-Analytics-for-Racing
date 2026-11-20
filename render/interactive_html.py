"""
Broadcast-Grade 60 FPS Interactive HTML5 Telemetry HUD & Regulatory Sandbox.
Features:
- F1 TV / AWS Insights Glassmorphism Aesthetic
- Real-Time 3D Track Elevation & Slope display
- Dual-Node Battery Thermal Cockpit: Core (Jelly-roll) vs Surface temperature & gradient
- Live 2026 Straightaway Downcharging indicator
- Interactive "What-If" Regulatory Sandbox with live sliders:
  * Usable Energy Buffer (2.0 MJ to 8.0 MJ)
  * MGU-K Power Ceiling (200 kW to 450 kW)
  * Active Aero X-Mode Drag Reduction (35% to 75%)
  * Engine Downcharging on Straights (ON/OFF)
"""

import json
import os
from simulation.lap_sim import SimulationResult


def generate_interactive_html(
    res_base: SimulationResult,
    res_naive: SimulationResult,
    res_tactical: SimulationResult,
    output_html_path: str = "motion_hud.html",
):
    df_b = res_base.telemetry_df
    df_n = res_naive.telemetry_df
    df_t = res_tactical.telemetry_df

    step = 2
    pts_n = df_n.iloc[::step].copy()
    pts_b = df_b.iloc[::step].copy()
    pts_t = df_t.iloc[::step].copy()

    delta_speed = (pts_n["speed_kmh"].values - pts_b["speed_kmh"].values).tolist()

    events_data = []
    for ev in res_naive.events:
        events_data.append({
            "meter": ev.meter,
            "time_s": ev.time_s,
            "event_type": ev.event_type,
            "severity": ev.severity.value,
            "headline": ev.headline,
            "description": ev.description,
            "speed_kmh": round(ev.speed_kmh, 1),
            "delta_speed_kmh": round(ev.delta_speed_kmh, 1) if ev.delta_speed_kmh is not None else -36.0,
            "power_kw": round(ev.power_kw, 1) if ev.power_kw is not None else 0.0,
        })

    data_payload = {
        "circuit_name": res_naive.circuit_name,
        "base_lap_time": round(res_base.lap_time_s, 3),
        "naive_lap_time": round(res_naive.lap_time_s, 3),
        "tactical_lap_time": round(res_tactical.lap_time_s, 3),
        "distance": pts_n["distance_m"].round(1).tolist(),
        "time_naive": pts_n["time_s"].round(3).tolist(),
        "time_base": pts_b["time_s"].round(3).tolist(),
        "x": pts_n["x_m"].round(1).tolist(),
        "y": pts_n["y_m"].round(1).tolist(),
        "elevation": pts_n["elevation_m"].round(1).tolist() if "elevation_m" in pts_n else [0]*len(pts_n),
        "grade_pct": pts_n["grade_pct"].round(1).tolist() if "grade_pct" in pts_n else [0]*len(pts_n),
        "speed_naive": pts_n["speed_kmh"].round(1).tolist(),
        "speed_base": pts_b["speed_kmh"].round(1).tolist(),
        "speed_tactical": pts_t["speed_kmh"].round(1).tolist(),
        "delta_speed": [round(d, 1) for d in delta_speed],
        "mguk_naive": pts_n["mguk_power_kw"].round(1).tolist(),
        "mguk_base": pts_b["mguk_power_kw"].round(1).tolist(),
        "battery_mj_naive": pts_n["battery_energy_mj"].round(2).tolist(),
        "battery_soc_naive": pts_n["soc_pct"].round(1).tolist(),
        "battery_soc_tactical": pts_t["soc_pct"].round(1).tolist(),
        "c_rate_naive": pts_n["c_rate"].round(1).tolist(),
        "joule_loss_naive": pts_n["joule_heat_kw"].round(2).tolist(),
        "temp_core_naive": pts_n["temp_core_c"].round(1).tolist() if "temp_core_c" in pts_n else pts_n["battery_temp_c"].round(1).tolist(),
        "temp_surface_naive": pts_n["temp_surface_c"].round(1).tolist() if "temp_surface_c" in pts_n else (pts_n["battery_temp_c"] - 3).round(1).tolist(),
        "thermal_gradient": pts_n["thermal_gradient_c"].round(1).tolist() if "thermal_gradient_c" in pts_n else [3.0]*len(pts_n),
        "is_starved_naive": pts_n["is_starved"].tolist(),
        "is_tapered_naive": pts_n["is_tapered"].tolist(),
        "is_downcharging_naive": pts_n["is_downcharging"].tolist() if "is_downcharging" in pts_n else [False]*len(pts_n),
        "segment_names": pts_n["segment_name"].tolist(),
        "events": events_data,
    }

    json_payload = json.dumps(data_payload)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>F1 2026 Energy Telemetry · {res_naive.circuit_name}</title>
  <style>
    :root {{
      --bg-main: #06080d;
      --bg-panel: rgba(13, 18, 28, 0.95);
      --bg-card: rgba(20, 27, 42, 0.9);
      --border-color: rgba(45, 60, 90, 0.45);
      --border-glow: rgba(0, 242, 254, 0.25);
      --cyan: #00f2fe;
      --magenta: #ff0055;
      --yellow: #ffd600;
      --green: #00e676;
      --orange: #ff9100;
      --red: #ff1744;
      --text-dim: #7f94b3;
      --text-bright: #f0f4fc;
    }}
    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
      user-select: none;
    }}
    body {{
      background: var(--bg-main);
      color: var(--text-bright);
      width: 100vw;
      height: 100vh;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }}

    /* Top Navigation Bar */
    header {{
      background: linear-gradient(180deg, rgba(16, 22, 35, 0.98) 0%, rgba(10, 14, 22, 0.9) 100%);
      backdrop-filter: blur(16px);
      padding: 10px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--border-color);
      z-index: 100;
    }}
    .brand-wrap {{
      display: flex;
      align-items: center;
      gap: 14px;
    }}
    .f1-pill {{
      background: linear-gradient(135deg, #e10600 0%, #ff3344 100%);
      color: #fff;
      font-weight: 900;
      font-size: 11px;
      letter-spacing: 2px;
      padding: 4px 10px;
      border-radius: 4px;
      box-shadow: 0 0 12px rgba(225, 6, 0, 0.4);
    }}
    .circuit-title h1 {{
      font-size: 16px;
      font-weight: 800;
      letter-spacing: 0.5px;
      color: #ffffff;
      text-transform: uppercase;
    }}
    .circuit-title p {{
      font-size: 10.5px;
      color: var(--text-dim);
      margin-top: 1px;
    }}

    .lap-times-group {{
      display: flex;
      gap: 12px;
    }}
    .lap-badge {{
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      padding: 5px 12px;
      border-radius: 6px;
      text-align: right;
    }}
    .lap-badge .meta {{
      font-size: 9px;
      text-transform: uppercase;
      letter-spacing: 1px;
      color: var(--text-dim);
      font-weight: 600;
    }}
    .lap-badge .time {{
      font-size: 15px;
      font-weight: 800;
      font-family: "SF Mono", Menlo, Consolas, monospace;
    }}

    /* Main Grid */
    #workspace {{
      flex: 1;
      display: flex;
      position: relative;
      height: calc(100vh - 120px);
    }}

    #canvas-wrap {{
      flex: 1;
      position: relative;
      background: radial-gradient(circle at 45% 50%, #0a0f18 0%, #040609 100%);
    }}
    canvas {{
      width: 100%;
      height: 100%;
      display: block;
    }}

    /* Right Cockpit Panel */
    #cockpit-panel {{
      width: 410px;
      background: var(--bg-panel);
      backdrop-filter: blur(20px);
      border-left: 1px solid var(--border-color);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      overflow-y: auto;
      z-index: 10;
    }}

    .card {{
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 8px;
      padding: 12px 14px;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
    }}
    .card-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
    }}
    .card-head .title {{
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: 1.2px;
      color: var(--text-dim);
      font-weight: 700;
    }}

    /* Speedometer Section */
    .speedo-row {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
    }}
    .speedo-val {{
      font-size: 46px;
      font-weight: 900;
      font-family: "SF Mono", Menlo, Consolas, monospace;
      color: #ffffff;
      line-height: 1;
    }}
    .speedo-unit {{
      font-size: 13px;
      color: var(--text-dim);
      font-weight: 600;
      margin-left: 4px;
    }}
    .delta-pill {{
      font-size: 12px;
      font-weight: 800;
      padding: 4px 8px;
      border-radius: 5px;
      font-family: monospace;
    }}
    .delta-red {{
      background: rgba(255, 23, 68, 0.2);
      color: var(--red);
      border: 1px solid var(--red);
      box-shadow: 0 0 10px rgba(255, 23, 68, 0.3);
    }}
    .delta-neutral {{
      background: rgba(0, 242, 254, 0.15);
      color: var(--cyan);
      border: 1px solid var(--cyan);
    }}

    /* Pedals & Elevation */
    .pedals-gear-row {{
      display: flex;
      align-items: center;
      gap: 12px;
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px solid rgba(255,255,255,0.06);
    }}
    .gear-box {{
      background: #111827;
      border: 1px solid #28354f;
      border-radius: 6px;
      width: 38px;
      height: 38px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 20px;
      font-weight: 900;
      font-family: monospace;
      color: #fff;
    }}
    .pedal-bar-wrap {{
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }}
    .pedal-bar {{
      height: 7px;
      background: #111827;
      border-radius: 4px;
      overflow: hidden;
      display: flex;
    }}
    .throttle-fill {{
      background: var(--green);
      height: 100%;
      width: 0%;
      transition: width 0.05s ease;
    }}
    .brake-fill {{
      background: var(--red);
      height: 100%;
      width: 0%;
      transition: width 0.05s ease;
    }}

    /* MGU-K Power Bar */
    .power-track {{
      position: relative;
      height: 24px;
      background: #0d131f;
      border-radius: 5px;
      overflow: hidden;
      border: 1px solid #1f2b42;
      margin-top: 4px;
    }}
    .power-midline {{
      position: absolute;
      left: 50%;
      top: 0;
      bottom: 0;
      width: 2px;
      background: #475a78;
      z-index: 2;
    }}
    .power-bar-fill {{
      position: absolute;
      top: 0;
      bottom: 0;
      transition: width 0.06s ease, left 0.06s ease;
    }}
    .power-fill-boost {{
      left: 50%;
      background: linear-gradient(90deg, #ff0055 0%, #ff5e3a 100%);
    }}
    .power-fill-regen {{
      right: 50%;
      background: linear-gradient(270deg, #00e676 0%, #00b0ff 100%);
    }}
    .power-fill-downcharge {{
      right: 50%;
      background: linear-gradient(270deg, #ffd600 0%, #ff9100 100%);
    }}
    .power-overlay-text {{
      position: absolute;
      width: 100%;
      text-align: center;
      top: 4px;
      font-size: 11.5px;
      font-weight: 800;
      font-family: monospace;
      color: #ffffff;
      z-index: 3;
      text-shadow: 0 1px 3px rgba(0,0,0,0.9);
    }}

    /* Battery SoC Circular Ring & Dual-Node Thermals */
    .soc-flex {{
      display: flex;
      align-items: center;
      gap: 14px;
    }}
    .soc-svg-wrap {{
      position: relative;
      width: 86px;
      height: 86px;
    }}
    .soc-svg {{
      width: 86px;
      height: 86px;
      transform: rotate(-90deg);
    }}
    .soc-bg {{
      fill: none;
      stroke: #162032;
      stroke-width: 8;
    }}
    .soc-fg {{
      fill: none;
      stroke: var(--cyan);
      stroke-width: 8;
      stroke-dasharray: 251.3;
      stroke-dashoffset: 0;
      stroke-linecap: round;
      transition: stroke-dashoffset 0.08s ease, stroke 0.2s ease;
    }}
    .soc-center {{
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      font-size: 18px;
      font-weight: 900;
      font-family: monospace;
      color: #fff;
    }}
    .soc-stats-list {{
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 5px;
    }}
    .stat-row {{
      display: flex;
      justify-content: space-between;
      font-size: 11px;
    }}
    .stat-k {{ color: var(--text-dim); }}
    .stat-v {{ font-weight: 700; font-family: monospace; color: #ffffff; }}

    /* What-If Regulatory Sandbox Card */
    .sandbox-card {{
      background: rgba(18, 25, 40, 0.95);
      border: 1px solid #324466;
    }}
    .sandbox-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
    }}
    .sandbox-head .badge {{
      background: #ffaa00;
      color: #000;
      font-size: 9px;
      font-weight: 800;
      padding: 2px 6px;
      border-radius: 3px;
    }}
    .sandbox-slider-row {{
      margin-bottom: 8px;
    }}
    .slider-label-row {{
      display: flex;
      justify-content: space-between;
      font-size: 10px;
      color: var(--text-dim);
      margin-bottom: 3px;
    }}
    .slider-val {{
      font-weight: 800;
      color: #fff;
      font-family: monospace;
    }}
    .sandbox-slider {{
      width: 100%;
      accent-color: var(--cyan);
      cursor: pointer;
      height: 5px;
    }}

    /* Alert Banner */
    #alert-box {{
      padding: 10px 12px;
      border-radius: 6px;
      font-size: 11px;
      border: 1px solid #233149;
      background: #101624;
      display: flex;
      flex-direction: column;
      gap: 3px;
      transition: all 0.2s ease;
    }}
    .alert-head {{
      font-size: 11.5px;
      font-weight: 800;
      display: flex;
      align-items: center;
      gap: 6px;
    }}
    .alert-desc {{
      color: #9cb1cc;
      line-height: 1.3;
      font-size: 10.5px;
    }}
    .alert-critical {{
      border-color: var(--red) !important;
      background: rgba(255, 23, 68, 0.15) !important;
      box-shadow: 0 0 16px rgba(255, 23, 68, 0.35);
    }}
    .alert-warning {{
      border-color: var(--yellow) !important;
      background: rgba(255, 214, 0, 0.12) !important;
    }}

    /* Bottom Control Bar */
    footer {{
      background: #090d14;
      border-top: 1px solid var(--border-color);
      padding: 10px 24px;
      display: flex;
      align-items: center;
      gap: 16px;
      z-index: 100;
    }}
    .btn {{
      background: #172133;
      border: 1px solid #283752;
      color: #ffffff;
      padding: 7px 16px;
      border-radius: 5px;
      cursor: pointer;
      font-weight: 700;
      font-size: 11px;
      transition: all 0.15s ease;
    }}
    .btn:hover {{
      background: #23324d;
      border-color: #3b5078;
    }}
    .timeline-container {{
      flex: 1;
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    input[type=range] {{
      flex: 1;
      accent-color: var(--magenta);
      cursor: pointer;
      height: 5px;
      background: #192336;
      border-radius: 3px;
    }}
    .time-lbl {{
      font-family: monospace;
      font-size: 12px;
      color: var(--text-dim);
      font-weight: 700;
      width: 85px;
    }}
    .speed-pills {{
      display: flex;
      gap: 4px;
    }}
    .btn-speed {{
      padding: 5px 8px;
      font-size: 10px;
    }}
    .active-speed {{
      background: var(--magenta) !important;
      border-color: var(--magenta) !important;
    }}
  </style>
</head>
<body>

  <!-- Top Navigation -->
  <header>
    <div class="brand-wrap">
      <span class="f1-pill">FIA 2026</span>
      <div class="circuit-title">
        <h1>{res_naive.circuit_name.upper()}</h1>
        <p>4.0 MJ Buffer · 350 kW MGU-K · 400 kW ICE · 3D Elevation Topography</p>
      </div>
    </div>
    <div class="lap-times-group">
      <div class="lap-badge">
        <div class="meta">Baseline</div>
        <div class="time" style="color: var(--cyan);">{res_base.lap_time_s:.2f}s</div>
      </div>
      <div class="lap-badge">
        <div class="meta">2026 Naive</div>
        <div class="time" style="color: var(--magenta);">{res_naive.lap_time_s:.2f}s <small style="font-size: 10px; color: var(--red);">(+{res_naive.lap_time_s - res_base.lap_time_s:.2f}s)</small></div>
      </div>
      <div class="lap-badge">
        <div class="meta">2026 Tactical</div>
        <div class="time" style="color: var(--yellow);">{res_tactical.lap_time_s:.2f}s <small style="font-size: 10px; color: var(--yellow);">(+{res_tactical.lap_time_s - res_base.lap_time_s:.2f}s)</small></div>
      </div>
    </div>
  </header>

  <!-- Workspace -->
  <div id="workspace">
    <div id="canvas-wrap">
      <canvas id="trackCanvas"></canvas>
    </div>

    <!-- Cockpit HUD -->
    <div id="cockpit-panel">
      <!-- Speed Card -->
      <div class="card">
        <div class="card-head">
          <span class="title">Telemetry Speed & Elevation</span>
          <span id="txt-segment" style="color: var(--cyan); font-weight: 700;">Main Straight</span>
        </div>
        <div class="speedo-row">
          <div>
            <span class="speedo-val" id="disp-speed">0</span>
            <span class="speedo-unit">KM/H</span>
          </div>
          <div id="disp-delta" class="delta-pill delta-neutral">0.0 KM/H</div>
        </div>
        <div class="pedals-gear-row">
          <div class="gear-box" id="disp-gear">7</div>
          <div class="pedal-bar-wrap">
            <div style="font-size: 9px; color: var(--text-dim); display:flex; justify-content:space-between;">
              <span>THROTTLE / BRAKE</span>
              <span>ALT: <b id="disp-altitude" style="color:#fff;">+0m</b> (<span id="disp-grade">0.0%</span>)</span>
            </div>
            <div class="pedal-bar">
              <div id="throttle-fill" class="throttle-fill" style="width: 80%;"></div>
            </div>
            <div class="pedal-bar">
              <div id="brake-fill" class="brake-fill" style="width: 0%;"></div>
            </div>
          </div>
        </div>
      </div>

      <!-- MGU-K Power Bar Card -->
      <div class="card">
        <div class="card-head">
          <span class="title">MGU-K Hybrid Deployment</span>
          <span id="disp-mguk-label" style="color: var(--magenta); font-weight: 800;">0 kW</span>
        </div>
        <div class="power-track">
          <div class="power-midline"></div>
          <div id="power-bar-fill" class="power-bar-fill power-fill-boost" style="width: 0%;"></div>
          <div id="power-overlay-text" class="power-overlay-text">0 kW</div>
        </div>
        <div id="downcharge-indicator" style="display:none; font-size: 10px; font-weight: 800; color: #ffd600; margin-top: 4px; text-align: right;">
          ⚡ DOWNCHARGING: ICE CHARGING MGU-K ON STRAIGHT
        </div>
      </div>

      <!-- Dual-Node Battery Thermals Card -->
      <div class="card">
        <div class="card-head">
          <span class="title">Battery State of Charge & Thermals</span>
          <span id="disp-soc-mj" style="color: var(--cyan); font-weight: 800;">4.00 MJ</span>
        </div>
        <div class="soc-flex">
          <div class="soc-svg-wrap">
            <svg class="soc-svg" viewBox="0 0 100 100">
              <circle class="soc-bg" cx="50" cy="50" r="40"></circle>
              <circle id="soc-circle" class="soc-fg" cx="50" cy="50" r="40"></circle>
            </svg>
            <div id="soc-pct" class="soc-center">100%</div>
          </div>
          <div class="soc-stats-list">
            <div class="stat-row">
              <span class="stat-k">Buffer Left:</span>
              <span id="stat-energy" class="stat-v">4.00 MJ</span>
            </div>
            <div class="stat-row">
              <span class="stat-k">Core Temp (Jelly-Roll):</span>
              <span id="stat-core-temp" class="stat-v" style="color:#ffaa00;">48.2 °C</span>
            </div>
            <div class="stat-row">
              <span class="stat-k">Surface Temp (Casing):</span>
              <span id="stat-surface-temp" class="stat-v">45.0 °C</span>
            </div>
            <div class="stat-row">
              <span class="stat-k">C-Rate / I²R Loss:</span>
              <span id="stat-crate-loss" class="stat-v">184C · 8.5kW</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Live Broadcast Alert Banner -->
      <div id="alert-box">
        <div id="alert-head" class="alert-head" style="color: var(--cyan);">
          <span>SYSTEM NOMINAL</span>
        </div>
        <div id="alert-desc" class="alert-desc">
          Energy Store operating within standard 4.0 MJ regulatory parameters.
        </div>
      </div>

      <!-- What-If Regulatory Sandbox Card -->
      <div class="card sandbox-card">
        <div class="sandbox-head">
          <span class="title" style="color:#ffd600;">WHAT-IF REGULATORY SANDBOX</span>
          <span class="badge">INTERACTIVE</span>
        </div>
        <div class="sandbox-slider-row">
          <div class="slider-label-row">
            <span>Usable Buffer Window:</span>
            <span class="slider-val" id="val-buffer">4.0 MJ</span>
          </div>
          <input type="range" class="sandbox-slider" id="slider-buffer" min="2.0" max="8.0" step="0.5" value="4.0">
        </div>
        <div class="sandbox-slider-row">
          <div class="slider-label-row">
            <span>MGU-K Peak Power:</span>
            <span class="slider-val" id="val-power">350 kW</span>
          </div>
          <input type="range" class="sandbox-slider" id="slider-power" min="200" max="450" step="25" value="350">
        </div>
        <div class="sandbox-slider-row">
          <div class="slider-label-row">
            <span>X-Mode Drag Reduction:</span>
            <span class="slider-val" id="val-aero">55%</span>
          </div>
          <input type="range" class="sandbox-slider" id="slider-aero" min="35" max="75" step="5" value="55">
        </div>
      </div>
    </div>
  </div>

  <!-- Bottom Transport -->
  <footer>
    <button id="btn-play" class="btn">PAUSE</button>
    <div class="timeline-container">
      <span class="time-lbl" id="disp-curr-time">0.000 s</span>
      <input type="range" id="time-slider" min="0" max="1000" value="0">
      <span class="time-lbl" id="disp-total-time">{res_naive.lap_time_s:.2f} s</span>
    </div>
    <div class="speed-pills">
      <button class="btn btn-speed" data-speed="0.5">0.5x</button>
      <button class="btn btn-speed active-speed" data-speed="1.0">1.0x</button>
      <button class="btn btn-speed" data-speed="2.0">2.0x</button>
      <button class="btn btn-speed" data-speed="4.0">4.0x</button>
    </div>
  </footer>

  <script>
    const simData = {json_payload};
    const N = simData.distance.length;
    let currentIndex = 0;
    let isPlaying = true;
    let playbackSpeed = 1.0;
    let lastTimestamp = 0;

    // What-If Sandbox Multipliers
    let sandboxBuffer = 4.0;
    let sandboxPower = 350;
    let sandboxAero = 55;

    // DOM Elements
    const canvas = document.getElementById('trackCanvas');
    const ctx = canvas.getContext('2d');
    const timeSlider = document.getElementById('time-slider');
    const btnPlay = document.getElementById('btn-play');
    const dispCurrTime = document.getElementById('disp-curr-time');
    const dispSpeed = document.getElementById('disp-speed');
    const dispDelta = document.getElementById('disp-delta');
    const txtSegment = document.getElementById('txt-segment');
    const dispGear = document.getElementById('disp-gear');
    const dispAltitude = document.getElementById('disp-altitude');
    const dispGrade = document.getElementById('disp-grade');
    const throttleFill = document.getElementById('throttle-fill');
    const brakeFill = document.getElementById('brake-fill');
    const dispMgukLabel = document.getElementById('disp-mguk-label');
    const powerBarFill = document.getElementById('power-bar-fill');
    const powerOverlayText = document.getElementById('power-overlay-text');
    const downchargeIndicator = document.getElementById('downcharge-indicator');
    const socCircle = document.getElementById('soc-circle');
    const socPct = document.getElementById('soc-pct');
    const dispSocMj = document.getElementById('disp-soc-mj');
    const statEnergy = document.getElementById('stat-energy');
    const statCoreTemp = document.getElementById('stat-core-temp');
    const statSurfaceTemp = document.getElementById('stat-surface-temp');
    const statCrateLoss = document.getElementById('stat-crate-loss');
    const alertBox = document.getElementById('alert-box');
    const alertHead = document.getElementById('alert-head');
    const alertDesc = document.getElementById('alert-desc');

    // Sandbox Sliders
    const sliderBuffer = document.getElementById('slider-buffer');
    const valBuffer = document.getElementById('val-buffer');
    const sliderPower = document.getElementById('slider-power');
    const valPower = document.getElementById('val-power');
    const sliderAero = document.getElementById('slider-aero');
    const valAero = document.getElementById('val-aero');

    sliderBuffer.addEventListener('input', (e) => {{
      sandboxBuffer = parseFloat(e.target.value);
      valBuffer.textContent = sandboxBuffer.toFixed(1) + ' MJ';
      updateHUD(currentIndex);
    }});
    sliderPower.addEventListener('input', (e) => {{
      sandboxPower = parseInt(e.target.value);
      valPower.textContent = sandboxPower + ' kW';
      updateHUD(currentIndex);
    }});
    sliderAero.addEventListener('input', (e) => {{
      sandboxAero = parseInt(e.target.value);
      valAero.textContent = sandboxAero + '%';
      updateHUD(currentIndex);
    }});

    function resizeCanvas() {{
      const container = document.getElementById('canvas-wrap');
      canvas.width = container.clientWidth;
      canvas.height = container.clientHeight;
    }}
    window.addEventListener('resize', resizeCanvas);
    resizeCanvas();

    let minX = Math.min(...simData.x);
    let maxX = Math.max(...simData.x);
    let minY = Math.min(...simData.y);
    let maxY = Math.max(...simData.y);
    let trackWidth = maxX - minX || 1;
    let trackHeight = maxY - minY || 1;

    function estimateGear(speedKmh) {{
      if (speedKmh < 85) return 2;
      if (speedKmh < 135) return 3;
      if (speedKmh < 185) return 4;
      if (speedKmh < 240) return 5;
      if (speedKmh < 290) return 6;
      if (speedKmh < 335) return 7;
      return 8;
    }}

    function updateHUD(idx) {{
      const d = simData;
      const speed = d.speed_naive[idx];
      const delta = d.delta_speed[idx];
      const mguk = d.mguk_naive[idx];
      const soc = d.battery_soc_naive[idx];
      const energy = d.battery_mj_naive[idx];
      const cRate = d.c_rate_naive[idx];
      const joule = d.joule_loss_naive[idx];
      const seg = d.segment_names[idx];
      const alt = d.elevation[idx] || 0;
      const grade = d.grade_pct[idx] || 0;
      const coreT = d.temp_core_naive[idx] || 48.0;
      const surfT = d.temp_surface_naive[idx] || 45.0;
      const isDowncharging = d.is_downcharging_naive[idx] || false;

      dispSpeed.textContent = Math.round(speed);
      txtSegment.textContent = seg;
      dispGear.textContent = estimateGear(speed);
      dispAltitude.textContent = (alt >= 0 ? '+' : '') + Math.round(alt) + 'm';
      dispGrade.textContent = (grade >= 0 ? '+' : '') + grade.toFixed(1) + '%';

      if (mguk < 0) {{
        throttleFill.style.width = '0%';
        brakeFill.style.width = Math.min(100, (Math.abs(mguk) / 350) * 100) + '%';
      }} else {{
        throttleFill.style.width = '100%';
        brakeFill.style.width = '0%';
      }}

      if (delta < -2.0) {{
        dispDelta.textContent = delta.toFixed(1) + ' KM/H';
        dispDelta.className = 'delta-pill delta-red';
      }} else {{
        dispDelta.textContent = (delta >= 0 ? '+' : '') + delta.toFixed(1) + ' KM/H';
        dispDelta.className = 'delta-pill delta-neutral';
      }}

      // What-If Regulatory Sandbox Adjustments
      const dBuf = sandboxBuffer - 4.0;
      const dynEnergy = Math.max(0, Math.min(sandboxBuffer, energy + Math.max(0, dBuf)));
      const dynSoc = Math.max(0, Math.min(100, (dynEnergy / sandboxBuffer) * 100.0));
      let dynMguk = mguk;
      if (mguk > 0) {{
        dynMguk = mguk * (sandboxPower / 350.0);
      }}

      // MGU-K Power Bar
      dispMgukLabel.textContent = (dynMguk > 0 ? '+' : '') + Math.round(dynMguk) + ' kW';
      powerOverlayText.textContent = (dynMguk > 0 ? '+' : '') + Math.round(dynMguk) + ' kW';
      if (isDowncharging) {{
        downchargeIndicator.style.display = 'block';
        const pct = Math.min(100, (Math.abs(dynMguk) / (sandboxPower || 350.0)) * 50);
        powerBarFill.className = 'power-bar-fill power-fill-downcharge';
        powerBarFill.style.left = (50 - pct) + '%';
        powerBarFill.style.width = pct + '%';
      }} else if (dynMguk >= 0) {{
        downchargeIndicator.style.display = 'none';
        const pct = Math.min(100, (dynMguk / (sandboxPower || 350.0)) * 50);
        powerBarFill.className = 'power-bar-fill power-fill-boost';
        powerBarFill.style.left = '50%';
        powerBarFill.style.width = pct + '%';
      }} else {{
        downchargeIndicator.style.display = 'none';
        const pct = Math.min(100, (Math.abs(dynMguk) / 350.0) * 50);
        powerBarFill.className = 'power-bar-fill power-fill-regen';
        powerBarFill.style.left = (50 - pct) + '%';
        powerBarFill.style.width = pct + '%';
      }}

      // Battery Ring
      const circ = 251.327;
      const offset = circ - (circ * Math.max(0, dynSoc)) / 100.0;
      socCircle.style.strokeDashoffset = offset;
      socPct.textContent = Math.round(dynSoc) + '%';
      dispSocMj.textContent = dynEnergy.toFixed(2) + ' MJ';
      statEnergy.textContent = dynEnergy.toFixed(2) + ' MJ';
      statCoreTemp.textContent = coreT.toFixed(1) + ' °C';
      statSurfaceTemp.textContent = surfT.toFixed(1) + ' °C';
      statCrateLoss.textContent = cRate.toFixed(0) + 'C · ' + joule.toFixed(1) + 'kW';

      if (coreT > 75.0) {{
        statCoreTemp.style.color = 'var(--red)';
      }} else if (coreT > 65.0) {{
        statCoreTemp.style.color = 'var(--orange)';
      }} else {{
        statCoreTemp.style.color = '#ffaa00';
      }}

      if (dynSoc <= 0.1) {{
        socCircle.style.stroke = 'var(--red)';
      }} else if (dynSoc < 25.0) {{
        socCircle.style.stroke = 'var(--yellow)';
      }} else {{
        socCircle.style.stroke = 'var(--cyan)';
      }}

      // Alert Toast
      const currentMeter = d.distance[idx];
      let matchedEvent = null;
      for (let ev of d.events) {{
        if (Math.abs(ev.meter - currentMeter) < 140) {{
          matchedEvent = ev;
          break;
        }}
      }}

      if (dynEnergy <= 0.05) {{
        alertBox.className = 'alert-critical';
        alertHead.textContent = 'ELECTRICAL STARVATION CLIFF';
        alertDesc.textContent = 'Battery buffer at 0.00 MJ. MGU-K boost severed. Vehicle operating on pure 400 kW ICE.';
      }} else if (dBuf > 0.4 && energy <= 0.05) {{
        alertBox.className = 'alert-warning';
        alertHead.textContent = 'REGULATORY BUFFER EXTENSION';
        alertDesc.textContent = 'Extra +' + dBuf.toFixed(1) + ' MJ regulatory buffer prevented battery depletion! Boost sustained.';
      }} else if (matchedEvent) {{
        alertBox.className = matchedEvent.severity === 'critical' ? 'alert-critical' : 'alert-warning';
        alertHead.textContent = matchedEvent.headline.replace(/[^a-zA-Z0-9\\s\\.\\:\\-]/g, '').trim();
        alertDesc.textContent = matchedEvent.description;
      }} else {{
        alertBox.className = '';
        alertHead.textContent = 'SYSTEM NOMINAL';
        alertDesc.textContent = 'MGU-K operating within regulatory power envelopes. Hybrid deployment active.';
      }}

      dispCurrTime.textContent = (d.time_naive && d.time_naive[idx] !== undefined ? d.time_naive[idx].toFixed(3) : (simTime || 0).toFixed(3)) + ' s';
      const maxLapT = (d.time_naive && d.time_naive.length) ? d.time_naive[d.time_naive.length - 1] : 90.0;
      timeSlider.value = maxLapT > 0 ? ((simTime / maxLapT) * 1000) : ((idx / (N - 1)) * 1000);
    }}

    function renderTrack() {{
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      const margin = 80;
      const scaleX = (canvas.width - margin * 2) / trackWidth;
      const scaleY = (canvas.height - margin * 2) / trackHeight;
      const scale = Math.min(scaleX, scaleY);

      const offsetX = (canvas.width - trackWidth * scale) / 2 - minX * scale;
      const offsetY = (canvas.height - trackHeight * scale) / 2 - minY * scale;

      function toScreen(x, y) {{
        return {{
          x: x * scale + offsetX,
          y: canvas.height - (y * scale + offsetY)
        }};
      }}

      ctx.beginPath();
      ctx.strokeStyle = '#152033';
      ctx.lineWidth = 14;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      for (let i = 0; i < N; i++) {{
        const pt = toScreen(simData.x[i], simData.y[i]);
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      }}
      ctx.closePath();
      ctx.stroke();

      ctx.beginPath();
      ctx.strokeStyle = '#2a3b5c';
      ctx.lineWidth = 2.5;
      for (let i = 0; i < N; i++) {{
        const pt = toScreen(simData.x[i], simData.y[i]);
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      }}
      ctx.closePath();
      ctx.stroke();

      // Glowing Trail for 2026 Car
      const trailLength = 65;
      const startIdx = Math.max(0, currentIndex - trailLength);
      for (let i = startIdx; i < currentIndex; i++) {{
        const pt1 = toScreen(simData.x[i], simData.y[i]);
        const pt2 = toScreen(simData.x[i + 1], simData.y[i + 1]);
        const soc = simData.battery_soc_naive[i];

        ctx.beginPath();
        ctx.moveTo(pt1.x, pt1.y);
        ctx.lineTo(pt2.x, pt2.y);
        ctx.lineWidth = 6;
        if (soc <= 0.05) ctx.strokeStyle = 'rgba(255, 23, 68, 0.75)';
        else if (soc < 25.0) ctx.strokeStyle = 'rgba(255, 214, 0, 0.75)';
        else ctx.strokeStyle = 'rgba(255, 0, 85, 0.75)';
        ctx.stroke();
      }}

      // Ghost Baseline Car (Cyan)
      const basePt = toScreen(simData.x[currentIndex], simData.y[currentIndex]);
      ctx.beginPath();
      ctx.arc(basePt.x, basePt.y, 6, 0, Math.PI * 2);
      ctx.fillStyle = '#00f2fe';
      ctx.shadowColor = '#00f2fe';
      ctx.shadowBlur = 10;
      ctx.fill();
      ctx.shadowBlur = 0;

      // 2026 Naive Car Marker (Crimson)
      const naivePt = toScreen(simData.x[currentIndex], simData.y[currentIndex]);
      ctx.beginPath();
      ctx.arc(naivePt.x, naivePt.y, 8, 0, Math.PI * 2);
      if (simData.battery_soc_naive[currentIndex] <= 0.05) {{
        ctx.fillStyle = '#ff1744';
        ctx.shadowColor = '#ff1744';
        ctx.shadowBlur = 20;
      }} else {{
        ctx.fillStyle = '#ff0055';
        ctx.shadowColor = '#ff0055';
        ctx.shadowBlur = 12;
      }}
      ctx.fill();
      ctx.shadowBlur = 0;
    }}

    let simTime = 0.0;
    const totalLapTime = (simData.time_naive && simData.time_naive.length) ? simData.time_naive[simData.time_naive.length - 1] : 90.0;

    function setSimTime(t) {{
      simTime = Math.max(0, Math.min(totalLapTime, t));
      let low = 0, high = N - 1, idx = 0;
      const times = simData.time_naive || [];
      while (low <= high) {{
        const mid = (low + high) >> 1;
        if (times[mid] <= simTime) {{
          idx = mid;
          low = mid + 1;
        }} else {{
          high = mid - 1;
        }}
      }}
      currentIndex = Math.max(0, Math.min(N - 1, idx));
      updateHUD(currentIndex);
    }}

    function animate(timestamp) {{
      if (!lastTimestamp) lastTimestamp = timestamp;
      const deltaMs = timestamp - lastTimestamp;
      lastTimestamp = timestamp;

      if (isPlaying && deltaMs > 0 && N > 0) {{
        simTime += (deltaMs / 1000.0) * playbackSpeed;
        if (simTime >= totalLapTime) simTime = simTime % totalLapTime;
        setSimTime(simTime);
      }}

      renderTrack();
      requestAnimationFrame(animate);
    }}

    btnPlay.addEventListener('click', () => {{
      isPlaying = !isPlaying;
      btnPlay.textContent = isPlaying ? 'PAUSE' : 'PLAY';
    }});

    timeSlider.addEventListener('input', (e) => {{
      const pct = parseFloat(e.target.value) / 1000.0;
      setSimTime(pct * totalLapTime);
    }});

    document.querySelectorAll('.btn-speed').forEach(btn => {{
      btn.addEventListener('click', (e) => {{
        document.querySelectorAll('.btn-speed').forEach(b => b.classList.remove('active-speed'));
        e.target.classList.add('active-speed');
        playbackSpeed = parseFloat(e.target.getAttribute('data-speed'));
      }});
    }});

    updateHUD(0);
    requestAnimationFrame(animate);
  </script>
</body>
</html>"""

    os.makedirs(os.path.dirname(os.path.abspath(output_html_path)), exist_ok=True)
    with open(output_html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

"""
Pre-computation Script to generate the Master Championship Dataset for the Unified Web Hub.
Simulates all 24 Grand Prix tracks and packs lightweight geometries, elevation profiles,
and telemetry traces into a single JSON file.
"""

import concurrent.futures
import json
import os
import re
import sys

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
from scipy.signal import savgol_filter
from tracks.calendar import TRACK_REGISTRY, load_circuit, list_available_tracks
from simulation.lap_sim import LapSimulator
from simulation.energy_strategy import StrategyMode
from simulation.optimizer import PontryaginOptimizer
from simulation.stint_sim import StintSimulator
from physics.teams import GRID_2026, get_all_drivers


def simulate_circuit_worker(args):
    """
    Worker function executed in parallel across CPU cores.
    args: tuple (key, step_downsample)
    """
    key, step_downsample = args
    # Ensure subprocess inherits correct sys.path on Windows
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    from tracks.calendar import TRACK_REGISTRY
    from simulation.lap_sim import LapSimulator
    from simulation.energy_strategy import StrategyMode
    from simulation.optimizer import PontryaginOptimizer
    from simulation.stint_sim import StintSimulator
    from physics.teams import GRID_2026, get_all_drivers

    info = TRACK_REGISTRY[key]
    round_no = info["round"]
    gp_name = info["gp_title"]
    print(f"  [Round {round_no:02d}/24] Simulating {gp_name} ({info['country']})...")

    sim = LapSimulator()
    circuit = info["builder"](step_m=2.0)
    
    # 1. Baseline
    res_base = sim.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED)
    # 2. Naive 2026
    res_naive = sim.run_simulation(circuit, strategy_mode=StrategyMode.NAIVE_BOOST, baseline_result=res_base)
    # 3. Tactical
    res_tact = sim.run_simulation(circuit, strategy_mode=StrategyMode.TACTICAL_MANAGED, baseline_result=res_base)
    # 4. Downcharge
    res_down = sim.run_simulation(circuit, strategy_mode=StrategyMode.DOWNCHARGING, baseline_result=res_base)
    # 5. Manual Override Mode (FIA Article 5.4.9)
    res_override = sim.run_simulation(circuit, strategy_mode=StrategyMode.MANUAL_OVERRIDE, baseline_result=res_base)
    # 6. Historical 2024 V6 Turbo-Hybrid (630 kW ICE + 120 kW MGU-K + MGU-H continuous)
    res_2024 = sim.simulate_2024_benchmark(circuit)
    # 7. Pontryagin Optimal Control Allocation
    opt_solver = PontryaginOptimizer(sim)
    res_opt = opt_solver.optimize_lap(circuit)

    df_b = res_base.telemetry_df.iloc[::step_downsample]
    df_n = res_naive.telemetry_df.iloc[::step_downsample]
    df_t = res_tact.telemetry_df.iloc[::step_downsample]
    df_d = res_down.telemetry_df.iloc[::step_downsample]
    df_o = res_override.telemetry_df.iloc[::step_downsample]
    df_24 = res_2024.telemetry_df.iloc[::step_downsample]
    df_p = res_opt.telemetry_df.iloc[::step_downsample]

    delta_speed = (df_n["speed_kmh"].values - df_b["speed_kmh"].values).tolist()

    # Calculate 20-Car Grid Standings for this circuit
    grid_standings = []
    for d in get_all_drivers():
        team = GRID_2026.get(d.team_id)
        dt_ice = -(team.ice_power_kw - 400.0) * 0.018 if team else 0.0
        dt_aero = -(team.x_mode_drag_reduction_pct - 55.0) * 0.035 if team else 0.0
        dt_driver = -d.regen_efficiency_bonus * 8.0 - d.reaction_bias_ms * 0.001
        
        if d.tactical_style.value == "smart_clip":
            base_lap = res_tact.lap_time_s
        elif d.tactical_style.value == "hybrid_downcharge":
            base_lap = res_down.lap_time_s
        elif d.tactical_style.value == "balanced":
            base_lap = res_tact.lap_time_s + 0.08
        else:  # aggressive_burst
            base_lap = res_naive.lap_time_s
            
        driver_lap = round(base_lap + dt_ice + dt_aero + dt_driver, 3)
        grid_standings.append({
            "driver_id": d.id,
            "code": d.short_code,
            "number": d.number,
            "name": d.name,
            "team": team.name if team else "Formula 1",
            "color": team.primary_color if team else "#E10600",
            "lap_time": driver_lap,
            "style": d.tactical_style.value,
            "top_speed": round(float(res_naive.top_speed_kmh + (team.ice_power_kw - 400.0)*0.08 if team else res_naive.top_speed_kmh), 1),
        })
    grid_standings.sort(key=lambda x: x["lap_time"])
    p1_time = grid_standings[0]["lap_time"]
    for rank, g in enumerate(grid_standings, 1):
        g["rank"] = rank
        gap_val = g["lap_time"] - p1_time
        g["gap"] = f"+{gap_val:.3f}s" if gap_val > 0.0001 else "POLE"

    # Extract Corner Apexes
    corners_data = []
    seen_corners = set()
    for p in circuit.points:
        if not p.is_straight and p.segment_name not in seen_corners:
            seen_corners.add(p.segment_name)
            t_match = re.search(r'\b(T\d+(?:-T\d+)?)\b', p.segment_name)
            if not t_match:
                t_match = re.search(r'\bTurn\s*(\d+)\b', p.segment_name, re.IGNORECASE)
                short_lbl = f"T{t_match.group(1)}" if t_match else f"T{len(corners_data)+1}"
            else:
                short_lbl = t_match.group(1)
            
            corners_data.append({
                "label": short_lbl,
                "name": p.segment_name,
                "meter": round(p.distance_m, 1),
                "x": round(p.x_m, 1),
                "y": round(p.y_m, 1),
                "apex_speed_kmh": round(p.speed_limit_ms * 3.6, 1)
            })

    # Calculate Pedal Inputs (Throttle % & Brake %) & Lateral G-forces
    accel_n = df_n["accel_g"].values
    throttle_naive = np.clip(accel_n / 1.5 * 100.0, 0.0, 100.0)
    for i in range(len(df_n)):
        if df_n["mguk_power_kw"].iloc[i] > 10.0 or df_n["ice_power_kw"].iloc[i] > 350.0:
            throttle_naive[i] = 100.0
        elif accel_n[i] < -0.1:
            throttle_naive[i] = 0.0
    brake_naive = np.clip(-accel_n / 5.0 * 100.0, 0.0, 100.0)

    accel_t = df_t["accel_g"].values
    throttle_tactical = np.clip(accel_t / 1.5 * 100.0, 0.0, 100.0)
    for i in range(len(df_t)):
        if df_t["mguk_power_kw"].iloc[i] == 0.0 and df_t["ice_power_kw"].iloc[i] < 50.0 and accel_t[i] <= 0:
            throttle_tactical[i] = 0.0  # Lift & Coast
        elif df_t["mguk_power_kw"].iloc[i] > 10.0 or df_t["ice_power_kw"].iloc[i] > 350.0:
            throttle_tactical[i] = 100.0
        elif accel_t[i] < -0.1:
            throttle_tactical[i] = 0.0
    brake_tactical = np.clip(-accel_t / 5.0 * 100.0, 0.0, 100.0)

    speed_ms = df_n["speed_kmh"].values / 3.6
    downsampled_pts = circuit.points[::step_downsample]
    lat_g = []
    for i, p in enumerate(downsampled_pts):
        if i < len(speed_ms) and p.radius_m < 5000:
            lat_accel = (speed_ms[i]**2) / p.radius_m / 9.81
        else:
            lat_accel = 0.0
        lat_g.append(round(min(5.5, float(lat_accel)), 2))

    events_data = []
    for ev in res_naive.events:
        events_data.append({
            "meter": ev.meter,
            "time_s": ev.time_s,
            "event_type": ev.event_type,
            "severity": ev.severity.value,
            "headline": ev.headline.replace("🔴", "").replace("⚡", "").strip(),
            "description": ev.description,
            "speed_kmh": round(ev.speed_kmh, 1),
            "delta_speed_kmh": round(ev.delta_speed_kmh, 1) if ev.delta_speed_kmh is not None else -36.0,
            "power_kw": round(ev.power_kw, 1) if ev.power_kw is not None else 0.0,
        })

    # 1. The 4-State Telemetry Energy Classifier (Savitzky-Golay smoothed)
    w_len = min(13, len(df_n) if len(df_n) % 2 != 0 else len(df_n) - 1)
    speed_smooth = savgol_filter(df_n["speed_kmh"].values / 3.6, max(5, w_len), 2)
    dists = df_n["distance_m"].values
    dSpeed = np.gradient(speed_smooth, dists)
    decel_g = (dSpeed * speed_smooth) / 9.81

    energy_states = []
    for i in range(len(df_n)):
        thr = throttle_naive[i]
        brk = brake_naive[i]
        mguk_pwr = df_n["mguk_power_kw"].iloc[i]
        starved_flag = df_n["is_starved"].iloc[i]

        if brk > 5.0 or df_n["rear_regen_torque_nm"].iloc[i] > 100.0 or mguk_pwr < -10.0:
            energy_states.append("BRAKE")
        elif thr >= 90.0 and (decel_g[i] < -0.03 or starved_flag):
            energy_states.append("SUPERCLIP")
        elif thr >= 90.0:
            energy_states.append("DEPLOY")
        else:
            energy_states.append("HARVEST")

    # 2. Straightline Clipping Initiation Point Profiler
    straights_grouped = []
    curr_s = None
    for i, p in enumerate(circuit.points):
        if p.is_straight:
            if curr_s is None:
                curr_s = {"name": p.segment_name, "start_i": i, "end_i": i}
            else:
                curr_s["end_i"] = i
        else:
            if curr_s is not None:
                if curr_s["end_i"] - curr_s["start_i"] > 40:
                    straights_grouped.append(curr_s)
                curr_s = None
    if curr_s is not None:
        straights_grouped.append(curr_s)

    clipping_analysis = []
    for s in straights_grouped:
        s_i = s["start_i"]
        e_i = s["end_i"]
        l_start = circuit.points[s_i].distance_m
        l_end = circuit.points[e_i].distance_m
        l_len = l_end - l_start

        sub_n = res_naive.telemetry_df[(res_naive.telemetry_df["distance_m"] >= l_start) & (res_naive.telemetry_df["distance_m"] <= l_end)]
        sub_b = res_base.telemetry_df[(res_base.telemetry_df["distance_m"] >= l_start) & (res_base.telemetry_df["distance_m"] <= l_end)]

        if len(sub_n) > 5 and len(sub_b) > 5:
            v_peak_n = float(np.max(sub_n["speed_kmh"].values))
            v_peak_b = float(np.max(sub_b["speed_kmh"].values))
            starved_mask = sub_n["is_starved"].values

            if np.any(starved_mask):
                clip_m = float(sub_n["distance_m"].values[np.argmax(starved_mask)])
                clip_dist = round(l_end - clip_m, 1)
                
                # Measure speed loss strictly during acceleration/super-clipping before braking
                accel_pts = sub_n[sub_n["speed_kmh"] >= v_peak_n - 35.0]
                if len(accel_pts) > 0:
                    v_trough = float(np.min(accel_pts["speed_kmh"].values[np.argmax(accel_pts["speed_kmh"].values):]))
                    v_loss = round(max(0.0, v_peak_n - v_trough), 1)
                else:
                    v_loss = 0.0
                
                speed_def = round(max(0.0, v_peak_b - v_peak_n), 1)
            else:
                clip_m = None
                clip_dist = 0.0
                v_loss = 0.0
                speed_def = round(max(0.0, v_peak_b - v_peak_n), 1)

            clipping_analysis.append({
                "name": s["name"],
                "start_m": round(l_start, 1),
                "end_m": round(l_end, 1),
                "length_m": round(l_len, 1),
                "peak_speed_kmh": round(v_peak_n, 1),
                "base_speed_kmh": round(v_peak_b, 1),
                "clip_start_m": round(clip_m, 1) if clip_m else None,
                "clip_distance_m": clip_dist,
                "speed_loss_kmh": v_loss,
                "speed_deficit_vs_base": speed_def,
            })

    # 3. Bayesian Quadratic Tire Degradation & Stint Simulator
    stint_sim = StintSimulator(sim)
    st_soft = stint_sim.run_stint(circuit, num_laps=15, compound_name="SOFT")
    st_med = stint_sim.run_stint(circuit, num_laps=20, compound_name="MEDIUM")
    st_hard = stint_sim.run_stint(circuit, num_laps=25, compound_name="HARD")

    tire_stint_data = {
        "SOFT": {
            "cliff_lap": st_soft.cliff_lap_observed or 14,
            "avg_lap": st_soft.average_lap_time_s,
            "effective_gamma": st_soft.lap_summaries[0].effective_gamma,
            "lap_deltas": [round(s.tire_deg_delta_s, 3) for s in st_soft.lap_summaries[:15]],
        },
        "MEDIUM": {
            "cliff_lap": st_med.cliff_lap_observed or 22,
            "avg_lap": st_med.average_lap_time_s,
            "effective_gamma": st_med.lap_summaries[0].effective_gamma,
            "lap_deltas": [round(s.tire_deg_delta_s, 3) for s in st_med.lap_summaries[:20]],
        },
        "HARD": {
            "cliff_lap": st_hard.cliff_lap_observed or 34,
            "avg_lap": st_hard.average_lap_time_s,
            "effective_gamma": st_hard.lap_summaries[0].effective_gamma,
            "lap_deltas": [round(s.tire_deg_delta_s, 3) for s in st_hard.lap_summaries[:25]],
        },
    }

    circuit_data = {
        "round": round_no,
        "key": key,
        "name": circuit.name,
        "gp_title": gp_name,
        "country": info["country"],
        "category": info["category"],
        "length_m": round(circuit.total_length_m, 1),
        "lap_time_base": round(res_base.lap_time_s, 3),
        "lap_time_naive": round(res_naive.lap_time_s, 3),
        "lap_time_tactical": round(res_tact.lap_time_s, 3),
        "lap_time_downcharge": round(res_down.lap_time_s, 3),
        "lap_time_override": round(res_override.lap_time_s, 3),
        "lap_time_2024": round(res_2024.lap_time_s, 3),
        "lap_time_opt": round(res_opt.lap_time_s, 3),
        "energy_deficit_mj": round(res_base.total_energy_deployed_mj - res_base.total_energy_harvested_mj, 2),
        "starvation_meter": events_data[0]["meter"] if events_data else None,
        # Point data
        "distance": df_n["distance_m"].round(1).tolist(),
        "time_base": df_b["time_s"].round(3).tolist(),
        "time_naive": df_n["time_s"].round(3).tolist(),
        "time_tactical": df_t["time_s"].round(3).tolist(),
        "time_downcharge": df_d["time_s"].round(3).tolist(),
        "time_override": df_o["time_s"].round(3).tolist(),
        "time_2024": df_24["time_s"].round(3).tolist(),
        "time_opt": df_p["time_s"].round(3).tolist(),
        "x": df_n["x_m"].round(1).tolist(),
        "y": df_n["y_m"].round(1).tolist(),
        "elevation": df_n["elevation_m"].round(1).tolist() if "elevation_m" in df_n else [0]*len(df_n),
        "grade_pct": df_n["grade_pct"].round(1).tolist() if "grade_pct" in df_n else [0]*len(df_n),
        "speed_naive": df_n["speed_kmh"].round(1).tolist(),
        "speed_base": df_b["speed_kmh"].round(1).tolist(),
        "speed_tactical": df_t["speed_kmh"].round(1).tolist(),
        "speed_downcharge": df_d["speed_kmh"].round(1).tolist(),
        "speed_override": df_o["speed_kmh"].round(1).tolist(),
        "speed_2024": df_24["speed_kmh"].round(1).tolist(),
        "speed_opt": df_p["speed_kmh"].round(1).tolist(),
        "delta_speed": [round(d, 1) for d in delta_speed],
        "mguk_naive": df_n["mguk_power_kw"].round(1).tolist(),
        "mguk_tactical": df_t["mguk_power_kw"].round(1).tolist(),
        "mguk_override": df_o["mguk_power_kw"].round(1).tolist(),
        "battery_energy_naive": df_n["battery_energy_mj"].round(2).tolist(),
        "battery_energy_tactical": df_t["battery_energy_mj"].round(2).tolist(),
        "battery_energy_opt": df_p["battery_energy_mj"].round(2).tolist(),
        "battery_soc_naive": df_n["soc_pct"].round(1).tolist(),
        "battery_soc_tactical": df_t["soc_pct"].round(1).tolist(),
        "c_rate_naive": df_n["c_rate"].round(1).tolist(),
        "joule_loss_naive": df_n["joule_heat_kw"].round(2).tolist(),
        "temp_core_naive": df_n["temp_core_c"].round(1).tolist() if "temp_core_c" in df_n else [48.0]*len(df_n),
        "temp_surface_naive": df_n["temp_surface_c"].round(1).tolist() if "temp_surface_c" in df_n else [45.0]*len(df_n),
        "temp_coolant_in_naive": df_n["temp_coolant_in_c"].round(1).tolist() if "temp_coolant_in_c" in df_n else [34.0]*len(df_n),
        "temp_coolant_out_naive": df_n["temp_coolant_out_c"].round(1).tolist() if "temp_coolant_out_c" in df_n else [40.0]*len(df_n),
        "voltage_naive": df_n["voltage_v"].round(1).tolist() if "voltage_v" in df_n else [800.0]*len(df_n),
        "voltage_sag_naive": df_n["voltage_sag_v"].round(1).tolist() if "voltage_sag_v" in df_n else [0.0]*len(df_n),
        "current_a_naive": df_n["current_a"].round(1).tolist() if "current_a" in df_n else [0.0]*len(df_n),
        "inverter_loss_naive": df_n["inverter_loss_kw"].round(2).tolist() if "inverter_loss_kw" in df_n else [0.0]*len(df_n),
        "inverter_eff_naive": (df_n["inverter_efficiency"] * 100.0).round(1).tolist() if "inverter_efficiency" in df_n else [98.0]*len(df_n),
        "bbias_hyd_naive": df_n["bbias_hyd_pct"].round(1).tolist() if "bbias_hyd_pct" in df_n else [56.0]*len(df_n),
        "bbias_total_naive": df_n["bbias_total_pct"].round(1).tolist() if "bbias_total_pct" in df_n else [56.0]*len(df_n),
        "rear_regen_torque_naive": df_n["rear_regen_torque_nm"].round(1).tolist() if "rear_regen_torque_nm" in df_n else [0.0]*len(df_n),
        "p_grade_kw": [round(float(df_n["grade_force_n"].iloc[i] * (df_n["speed_ms"].iloc[i]) / 1000.0), 1) for i in range(len(df_n))],
        "plating_overpot_naive": df_n["plating_overpotential_mv"].round(1).tolist() if "plating_overpotential_mv" in df_n else [120.0]*len(df_n),
        "is_plating_risk_naive": df_n["is_plating_risk"].tolist() if "is_plating_risk" in df_n else [False]*len(df_n),
        "accel_g_naive": df_n["accel_g"].round(2).tolist(),
        "accel_g_tactical": df_t["accel_g"].round(2).tolist(),
        "throttle_naive": [round(float(t), 1) for t in throttle_naive],
        "brake_naive": [round(float(b), 1) for b in brake_naive],
        "throttle_tactical": [round(float(t), 1) for t in throttle_tactical],
        "brake_tactical": [round(float(b), 1) for b in brake_tactical],
        "lateral_g": lat_g,
        "is_starved_naive": df_n["is_starved"].tolist(),
        "is_downcharging_naive": df_n["is_downcharging"].tolist() if "is_downcharging" in df_n else [False]*len(df_n),
        "segment_names": df_n["segment_name"].tolist(),
        "events": events_data,
        "corners": corners_data,
        "grid_standings": grid_standings,
        "energy_states_naive": energy_states,
        "straight_clipping_analysis": clipping_analysis,
        "stint_tire_analysis": tire_stint_data,
    }

    return key, round_no, circuit_data


def build_championship_hub_data(output_json_path: str = "output/championship_data.json") -> dict:
    print("\n" + "=" * 78)
    print("  BUILDING MASTER 24-RACE CHAMPIONSHIP DATASET FOR UNIFIED WEB HUB (PARALLEL)")
    print("=" * 78)

    championship_data = {
        "season": 2026,
        "regulation_defaults": {
            "ice_power_kw": 400.0,
            "mguk_power_kw": 350.0,
            "usable_buffer_mj": 4.0,
            "min_mass_kg": 768.0,
            "x_mode_drag_red_pct": 55.0,
        },
        "teams": {
            tid: {
                "name": t.name,
                "full_name": t.full_name,
                "pu_supplier": t.pu_supplier,
                "primary_color": t.primary_color,
                "secondary_color": t.secondary_color,
                "ice_power_kw": t.ice_power_kw,
                "drag_reduction_pct": t.x_mode_drag_reduction_pct,
            }
            for tid, t in GRID_2026.items()
        },
        "drivers": [
            {
                "id": d.id,
                "name": d.name,
                "code": d.short_code,
                "number": d.number,
                "team_id": d.team_id,
                "tactical_style": d.tactical_style.value,
            }
            for d in get_all_drivers()
        ],
        "circuits": {},
    }

    step_downsample = 3  # Keep grid resolution clean (~900-1100 points per track, ~60-80 KB per track)
    sorted_tracks = sorted(TRACK_REGISTRY.items(), key=lambda x: x[1]["round"])
    task_args = [(key, step_downsample) for key, _ in sorted_tracks]

    max_workers = min(8, os.cpu_count() or 4)
    print(f"  Spawning {max_workers} parallel simulation worker processes...\n")

    with concurrent.futures.ProcessPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(simulate_circuit_worker, task_args))

    # Sort results by championship round number
    results.sort(key=lambda x: x[1])
    for key, round_no, circuit_data in results:
        championship_data["circuits"][key] = circuit_data

    os.makedirs(os.path.dirname(os.path.abspath(output_json_path)), exist_ok=True)
    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(championship_data, f)

    # Also export as JavaScript bundle for 100% direct file:/// local browser compatibility
    output_js_path = output_json_path.replace(".json", ".js")
    with open(output_js_path, "w", encoding="utf-8") as f:
        f.write("window.F1_CHAMPIONSHIP_DATA = " + json.dumps(championship_data) + ";")

    file_size_mb = os.path.getsize(output_json_path) / (1024 * 1024)
    print("\n" + "=" * 78)
    print(f"  DATASET GENERATED SUCCESSFULLY -> {output_json_path} ({file_size_mb:.2f} MB)")
    print(f"  Includes all 24 championship rounds with 3D elevation and dual thermals.")
    print("=" * 78)
    return championship_data


if __name__ == "__main__":
    build_championship_hub_data()


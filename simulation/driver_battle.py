"""
F1 2026 Driver Battle & Grid Shootout Simulation Engine.
Simulates head-to-head battles between specific drivers and teams
incorporating custom Power Unit efficiency, battery internal resistance,
and driver tactical deployment styles.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from physics.teams import DriverProfile, TeamProfile, TacticalStyle, GRID_2026, get_driver_by_id, get_team_for_driver
from physics.vehicle import F12026Vehicle
from physics.powertrain import FIA2026PowerUnit
from physics.battery import AdvancedEnergyStoreModel
from physics.aero import ActiveAeroModel
from physics.constants import MGUK_EFFICIENCY_REGEN
from tracks.track import Circuit
from simulation.lap_sim import LapSimulator, SimulationResult
from simulation.energy_strategy import StrategyMode, StrategyParameters


@dataclass
class DriverBattleResult:
    circuit: Circuit
    driver_a: DriverProfile
    team_a: TeamProfile
    sim_a: SimulationResult
    driver_b: DriverProfile
    team_b: TeamProfile
    sim_b: SimulationResult
    lap_delta_s: float                      # time_a - time_b (negative means Driver A is faster)
    winner_driver: DriverProfile
    winner_team: TeamProfile
    top_speed_delta_kmh: float              # v_top_a - v_top_b
    starvation_meter_a: Optional[float]
    starvation_meter_b: Optional[float]
    overtake_events: List[Dict]             # Moments where the lead changes on track
    mini_sectors: List[Dict] = field(default_factory=list)


def compute_mini_sector_dominance(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    driver_a_code: str,
    driver_b_code: str,
    n_sectors: int = 12,
) -> List[Dict]:
    """
    Divide the lap into n_sectors equal-distance mini-sectors and compute
    time delta, mean speed delta, and MGU-K power delta for each window.
    """
    if df_a.empty or df_b.empty or n_sectors < 1:
        return []

    dist_a = df_a["distance_m"].to_numpy(dtype=float)
    time_a = df_a["time_s"].to_numpy(dtype=float)
    speed_a = df_a["speed_kmh"].to_numpy(dtype=float)
    mguk_a = df_a["mguk_power_kw"].to_numpy(dtype=float) if "mguk_power_kw" in df_a.columns else np.zeros_like(dist_a)

    dist_b = df_b["distance_m"].to_numpy(dtype=float)
    time_b = df_b["time_s"].to_numpy(dtype=float)
    speed_b = df_b["speed_kmh"].to_numpy(dtype=float)
    mguk_b = df_b["mguk_power_kw"].to_numpy(dtype=float) if "mguk_power_kw" in df_b.columns else np.zeros_like(dist_b)

    lap_len = float(min(dist_a[-1], dist_b[-1]))
    edges = np.linspace(0.0, lap_len, n_sectors + 1)
    sectors: List[Dict] = []

    for idx in range(n_sectors):
        s0, s1 = float(edges[idx]), float(edges[idx + 1])
        dt_a = float(np.interp(s1, dist_a, time_a) - np.interp(s0, dist_a, time_a))
        dt_b = float(np.interp(s1, dist_b, time_b) - np.interp(s0, dist_b, time_b))
        delta_t = dt_a - dt_b

        mask_a = (dist_a >= s0) & (dist_a <= s1)
        mask_b = (dist_b >= s0) & (dist_b <= s1)
        v_a_mean = float(np.mean(speed_a[mask_a])) if np.any(mask_a) else float(np.interp(0.5 * (s0 + s1), dist_a, speed_a))
        v_b_mean = float(np.mean(speed_b[mask_b])) if np.any(mask_b) else float(np.interp(0.5 * (s0 + s1), dist_b, speed_b))
        p_a_mean = float(np.mean(mguk_a[mask_a])) if np.any(mask_a) else 0.0
        p_b_mean = float(np.mean(mguk_b[mask_b])) if np.any(mask_b) else 0.0

        if abs(delta_t) < 0.001:
            dominant = "EVEN"
        elif delta_t < 0.0:
            dominant = driver_a_code
        else:
            dominant = driver_b_code

        seg_name = ""
        if "segment_name" in df_a.columns and np.any(mask_a):
            seg_series = df_a.loc[mask_a, "segment_name"]
            if not seg_series.empty:
                seg_name = str(seg_series.mode().iloc[0])

        sectors.append({
            "sector": idx + 1,
            "start_m": round(s0, 1),
            "end_m": round(s1, 1),
            "dominant_driver": dominant,
            "time_delta_s": round(delta_t, 4),
            "mean_speed_delta_kmh": round(v_a_mean - v_b_mean, 2),
            "mguk_power_delta_kw": round(p_a_mean - p_b_mean, 1),
            "primary_segment": seg_name,
        })

    return sectors


def create_vehicle_for_driver(driver: DriverProfile, team: TeamProfile, reg_year: int = 2026) -> F12026Vehicle:
    """Builds a custom F12026Vehicle configured with the team's and driver's physical attributes."""
    veh = F12026Vehicle(reg_year=reg_year)
    eff_scalar = team.ice_thermal_efficiency / 0.515
    # Scale team ICE baseline (400 kW nominal in 2026) proportionally to regulation ICE cap (e.g. 420 kW in 2027)
    ice_reg_scale = veh.reg_spec.ice_max_power_kw / 400.0
    scaled_ice_kw = team.ice_power_kw * eff_scalar * ice_reg_scale
    driver_regen_eff = min(0.98, MGUK_EFFICIENCY_REGEN + driver.regen_efficiency_bonus)

    veh.powertrain = FIA2026PowerUnit(
        ice_max_kw=scaled_ice_kw,
        mguk_max_kw=veh.reg_spec.mguk_max_deploy_kw,
        mguk_overtake_kw=veh.reg_spec.mguk_overtake_deploy_kw,
        mguk_max_regen_kw=veh.reg_spec.mguk_max_regen_kw,
        es_usable_capacity_mj=veh.reg_spec.es_usable_capacity_mj,
        mguk_regen_efficiency=driver_regen_eff,
    )
    veh.battery = AdvancedEnergyStoreModel(
        usable_capacity_mj=veh.reg_spec.es_usable_capacity_mj,
        initial_energy_mj=veh.reg_spec.es_usable_capacity_mj,
        base_internal_resistance=team.battery_internal_resistance_mohm / 1000.0,
    )
    # Scale active aero X-mode drag around calibrated AERO_X_MODE_CDA (0.94 m^2)
    # preserving team relative aero hierarchy (+/- ~2%) without halving straight-line drag
    aero_rel_delta = (team.x_mode_drag_reduction_pct - 54.5) / 100.0
    veh.aero.x_cda = veh.aero.x_cda * (1.0 - aero_rel_delta)
    veh.aero.z_cla = team.cornering_downforce_cl
    return veh


def run_driver_simulation(circuit: Circuit, driver: DriverProfile, reg_year: int = 2026) -> Tuple[SimulationResult, TeamProfile]:
    """Runs a full forward lap simulation for a specific driver and team."""
    team = get_team_for_driver(driver)
    veh = create_vehicle_for_driver(driver, team, reg_year=reg_year)
    sim = LapSimulator(veh)

    # 1. Baseline unconstrained run for delta reference
    res_base = sim.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED)

    # 2. Map driver tactical style to strategy mode
    custom_cfg = None
    if driver.tactical_style == TacticalStyle.AGGRESSIVE_BURST:
        strategy = StrategyMode.NAIVE_BOOST
    elif driver.tactical_style == TacticalStyle.SMART_CLIP:
        strategy = StrategyMode.TACTICAL_MANAGED
        custom_cfg = StrategyParameters(
            mode=StrategyMode.TACTICAL_MANAGED,
            enforce_battery_limit=True,
            high_speed_clip_kmh=286.0,
            derating_factor=0.92,
            lift_and_coast_distance_m=80.0,
        )
    elif driver.tactical_style == TacticalStyle.HYBRID_DOWNCHARGE:
        strategy = StrategyMode.DOWNCHARGING
    else:  # BALANCED
        strategy = StrategyMode.TACTICAL_MANAGED
        custom_cfg = StrategyParameters(
            mode=StrategyMode.TACTICAL_MANAGED,
            enforce_battery_limit=True,
            high_speed_clip_kmh=298.0,
            derating_factor=0.97,
            lift_and_coast_distance_m=40.0,
        )

    res = sim.run_simulation(circuit, strategy_mode=strategy, baseline_result=res_base, custom_strategy_params=custom_cfg)
    return res, team


def simulate_driver_battle(circuit: Circuit, driver_a_id: str, driver_b_id: str, reg_year: int = 2026) -> DriverBattleResult:
    """Simulates a head-to-head battle between two drivers on a specific circuit."""
    da = get_driver_by_id(driver_a_id)
    db = get_driver_by_id(driver_b_id)

    if not da:
        raise ValueError(f"Driver '{driver_a_id}' not found on the 2026 grid.")
    if not db:
        raise ValueError(f"Driver '{driver_b_id}' not found on the 2026 grid.")

    res_a, team_a = run_driver_simulation(circuit, da, reg_year=reg_year)
    res_b, team_b = run_driver_simulation(circuit, db, reg_year=reg_year)

    lap_delta = res_a.lap_time_s - res_b.lap_time_s
    winner = da if lap_delta < 0 else db
    winner_team = team_a if lap_delta < 0 else team_b

    # Detect starvation meters
    starve_a = None
    for ev in res_a.events:
        if "starvation" in ev.event_type.lower() or "starvation" in ev.headline.lower():
            starve_a = ev.meter
            break

    starve_b = None
    for ev in res_b.events:
        if "starvation" in ev.event_type.lower() or "starvation" in ev.headline.lower():
            starve_b = ev.meter
            break

    # Analyze Overtake Dynamics across the lap
    df_a = res_a.telemetry_df
    df_b = res_b.telemetry_df
    overtake_events = []

    time_a = df_a["time_s"].values
    time_b = df_b["time_s"].values
    dist = df_a["distance_m"].values

    # Determine genuine initial leader after grid start / first non-zero delta
    lead_a = None
    for i in range(len(dist)):
        dt = time_a[i] - time_b[i]
        if abs(dt) > 0.008:
            lead_a = (dt < 0)
            break
    if lead_a is None:
        lead_a = True

    for i in range(1, len(dist)):
        # Delta time at distance s: t_a - t_b (if t_a < t_b, Car A took less time to get here -> Car A is ahead)
        dt = time_a[i] - time_b[i]
        if abs(dt) <= 0.008:
            continue
        curr_lead_a = (dt < 0)

        if curr_lead_a != lead_a:
            # Lead change detected!
            passer = da if curr_lead_a else db
            passed = db if curr_lead_a else da
            passer_team = team_a if curr_lead_a else team_b
            seg_name = df_a["segment_name"].iloc[i]
            speed_passer = df_a["speed_kmh"].iloc[i] if curr_lead_a else df_b["speed_kmh"].iloc[i]
            speed_passed = df_b["speed_kmh"].iloc[i] if curr_lead_a else df_a["speed_kmh"].iloc[i]
            delta_speed = speed_passer - speed_passed

            overtake_events.append({
                "meter": round(dist[i], 1),
                "segment_name": seg_name,
                "passer": passer.name,
                "passer_team": passer_team.name,
                "passed": passed.name,
                "passer_speed_kmh": round(speed_passer, 1),
                "speed_delta_kmh": round(delta_speed, 1),
                "reason": "Battery Starvation Cliff on Straight" if abs(delta_speed) > 15 else "Tactical Hybrid Clip & Pace",
            })
            lead_a = curr_lead_a

    mini_sectors = compute_mini_sector_dominance(
        df_a, df_b, da.short_code, db.short_code, n_sectors=12
    )

    return DriverBattleResult(
        circuit=circuit,
        driver_a=da,
        team_a=team_a,
        sim_a=res_a,
        driver_b=db,
        team_b=team_b,
        sim_b=res_b,
        lap_delta_s=round(lap_delta, 3),
        winner_driver=winner,
        winner_team=winner_team,
        top_speed_delta_kmh=round(res_a.top_speed_kmh - res_b.top_speed_kmh, 1),
        starvation_meter_a=starve_a,
        starvation_meter_b=starve_b,
        overtake_events=overtake_events,
        mini_sectors=mini_sectors,
    )


def simulate_full_grid_shootout(circuit: Circuit, reg_year: int = 2026) -> List[Dict]:
    """Simulates all 22 drivers on the grid and returns the complete qualifying & pace order."""
    from physics.teams import get_all_drivers

    all_drivers = get_all_drivers()
    results = []

    print(f"\n[Grid Shootout] Simulating {len(all_drivers)}-car field at {circuit.name} ({reg_year} spec)...")
    for d in all_drivers:
        team = get_team_for_driver(d)
        res, _ = run_driver_simulation(circuit, d, reg_year=reg_year)

        starve_meter = None
        for ev in res.events:
            if "starvation" in ev.event_type.lower() or "starvation" in ev.headline.lower():
                starve_meter = ev.meter
                break

        results.append({
            "driver": d,
            "team": team,
            "lap_time_s": res.lap_time_s,
            "top_speed_kmh": res.top_speed_kmh,
            "tactical_style": d.tactical_style.value,
            "starvation_meter": starve_meter,
            "energy_deployed_mj": res.total_energy_deployed_mj,
            "peak_c_rate": res.peak_c_rate,
            "core_temp_c": res.peak_core_temp_c,
        })

    # Sort by lap time ascending (P1 to P20)
    results.sort(key=lambda x: x["lap_time_s"])
    pole_time = results[0]["lap_time_s"]

    for pos, entry in enumerate(results, start=1):
        entry["position"] = pos
        entry["gap_to_pole_s"] = round(entry["lap_time_s"] - pole_time, 3)

    return results

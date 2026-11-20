"""
F1 2026 Driver Battle & Grid Shootout Simulation Engine.
Simulates head-to-head battles between specific drivers and teams
incorporating custom Power Unit efficiency, battery internal resistance,
and driver tactical deployment styles.
"""

from dataclasses import dataclass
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


def create_vehicle_for_driver(driver: DriverProfile, team: TeamProfile) -> F12026Vehicle:
    """Builds a custom F12026Vehicle configured with the team's and driver's physical attributes."""
    veh = F12026Vehicle()
    eff_scalar = team.ice_thermal_efficiency / 0.515
    scaled_ice_kw = team.ice_power_kw * eff_scalar
    driver_regen_eff = min(0.98, MGUK_EFFICIENCY_REGEN + driver.regen_efficiency_bonus)

    veh.powertrain = FIA2026PowerUnit(
        ice_max_kw=scaled_ice_kw,
        mguk_max_kw=350.0,
        mguk_regen_efficiency=driver_regen_eff,
    )
    veh.battery = AdvancedEnergyStoreModel(
        usable_capacity_mj=4.0,
        base_internal_resistance=team.battery_internal_resistance_mohm / 1000.0,
    )
    # Scale active aero X-mode drag according to team's drag reduction
    base_x_cda = veh.aero.z_cda * (1.0 - team.x_mode_drag_reduction_pct / 100.0)
    veh.aero.x_cda = base_x_cda
    veh.aero.z_cla = team.cornering_downforce_cl
    return veh


def run_driver_simulation(circuit: Circuit, driver: DriverProfile) -> Tuple[SimulationResult, TeamProfile]:
    """Runs a full forward lap simulation for a specific driver and team."""
    team = get_team_for_driver(driver)
    veh = create_vehicle_for_driver(driver, team)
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


def simulate_driver_battle(circuit: Circuit, driver_a_id: str, driver_b_id: str) -> DriverBattleResult:
    """Simulates a head-to-head battle between two drivers on a specific circuit."""
    da = get_driver_by_id(driver_a_id)
    db = get_driver_by_id(driver_b_id)

    if not da:
        raise ValueError(f"Driver '{driver_a_id}' not found on the 2026 grid.")
    if not db:
        raise ValueError(f"Driver '{driver_b_id}' not found on the 2026 grid.")

    res_a, team_a = run_driver_simulation(circuit, da)
    res_b, team_b = run_driver_simulation(circuit, db)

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
    )


def simulate_full_grid_shootout(circuit: Circuit) -> List[Dict]:
    """Simulates all 20 drivers on the 2026 grid and returns the complete qualifying & pace order."""
    from physics.teams import get_all_drivers

    all_drivers = get_all_drivers()
    results = []

    print(f"\n[Grid Shootout] Simulating 20-car field at {circuit.name}...")
    for d in all_drivers:
        team = get_team_for_driver(d)
        res, _ = run_driver_simulation(circuit, d)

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

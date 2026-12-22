"""
Forward Lap & Energy Dynamics Simulator for 2026 Formula 1 Cars.
Features:
- Coupled two-pass solver: Backward braking envelope pass + Forward acceleration & energy integration pass
- 3D Track Elevation & Slope Grade Force (Eau Rouge climb, COTA T1 grade, etc.)
- Active aerodynamics (Z-Mode vs X-Mode switching)
- FIA 2026 Power Unit (400 kW ICE + 350 kW MGU-K with Art. 5.4.8 taper)
- 2026 Straightaway Downcharging (ICE charging MGU-K on straights)
- Dual-Node Battery Thermal State (Core vs Surface gradient) & R_int(T, SoC)
- Telemetry recording and event detection
"""

import math
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple

from physics.constants import (
    CAR_MIN_MASS,
    ES_USABLE_CAPACITY_MJ,
    ES_MAX_HARVEST_PER_LAP_MJ,
    GRAVITY_ACCEL,
    TIRE_MU_LATERAL_BASE,
    TIRE_MU_LONGITUDINAL,
)
from physics.vehicle import F12026Vehicle
from physics.aero import AeroMode
from tracks.track import Circuit
from .energy_strategy import StrategyMode, StrategyParameters, get_strategy_config
from .events import EventDetector, SimulationEvent
from .session_data import SessionContext


@dataclass
class SimulationResult:
    circuit_name: str
    strategy_mode: StrategyMode
    lap_time_s: float
    top_speed_kmh: float
    avg_speed_kmh: float
    final_battery_energy_mj: float
    total_energy_deployed_mj: float
    total_energy_harvested_mj: float
    peak_c_rate: float
    peak_joule_heat_loss_kw: float
    final_battery_temp_c: float
    peak_core_temp_c: float
    max_thermal_gradient_c: float
    telemetry_df: pd.DataFrame
    events: List[SimulationEvent]
    session_context: Optional[SessionContext] = None
    initial_battery_energy_mj: float = ES_USABLE_CAPACITY_MJ
    net_battery_delta_mj: float = 0.0
    is_charge_sustaining: bool = False
    final_core_temp_c: Optional[float] = None
    clipping_time_s: float = 0.0
    starvation_time_s: float = 0.0
    taper_time_s: float = 0.0


def compute_time_delta(reference: SimulationResult, target: SimulationResult) -> np.ndarray:
    """
    Compute cumulative lap-time delta (target - reference) in seconds along the lap.
    Negative values mean `target` is ahead of (faster than) `reference`.
    """
    ref_df = reference.telemetry_df
    tgt_df = target.telemetry_df
    if len(ref_df) == len(tgt_df) and np.allclose(ref_df["distance_m"].values, tgt_df["distance_m"].values, atol=1e-3):
        return tgt_df["time_s"].values - ref_df["time_s"].values
    ref_interp = np.interp(tgt_df["distance_m"].values, ref_df["distance_m"].values, ref_df["time_s"].values)
    return tgt_df["time_s"].values - ref_interp


_UNSET = object()


class LapSimulator:
    def __init__(self, vehicle: Optional[F12026Vehicle] = None, reg_year: int = 2026):
        self.vehicle = vehicle if vehicle is not None else F12026Vehicle(reg_year=reg_year)
        self.reg_year = getattr(self.vehicle, "reg_year", int(reg_year))
        self.detector = EventDetector()

    def run_simulation(
        self,
        circuit: Circuit,
        strategy_mode: StrategyMode = StrategyMode.NAIVE_BOOST,
        baseline_result: Optional[SimulationResult] = None,
        initial_battery_energy_mj: Optional[float] = None,
        initial_battery_temp_c: float = 45.0,
        vehicle_mass_kg: Optional[float] = None,
        custom_strategy_params: Optional[StrategyParameters] = None,
        session_context: Optional[SessionContext] = None,
        periodic_speed: bool = True,
        charge_sustaining: bool = False,
        max_harvest_per_lap_mj: Optional[float] = _UNSET,
        mguk_power_schedule_kw: Optional[np.ndarray] = None,
        fault_windows: Optional[List[Tuple[float, float, str, float]]] = None,
        initial_speed_ms: Optional[float] = None,
    ) -> SimulationResult:
        """
        Executes a complete 3D flying lap simulation for a given circuit and strategy.
        Optionally conditions vehicle mass, ambient temperature, track grip, and air density
        on a verified SessionContext (FP1, FP2, FP3, Quali, Race).
        """
        saved_state = (
            self.vehicle.mass_kg,
            self.vehicle.aero.rho,
            self.vehicle.battery.ambient_temp_c,
            self.vehicle.mu_lat,
            self.vehicle.mu_long,
            self.vehicle.battery.usable_capacity_mj,
        )
        try:
            return self._run_simulation_impl(
                circuit=circuit,
                strategy_mode=strategy_mode,
                baseline_result=baseline_result,
                initial_battery_energy_mj=initial_battery_energy_mj,
                initial_battery_temp_c=initial_battery_temp_c,
                vehicle_mass_kg=vehicle_mass_kg,
                custom_strategy_params=custom_strategy_params,
                session_context=session_context,
                periodic_speed=periodic_speed,
                charge_sustaining=charge_sustaining,
                max_harvest_per_lap_mj=max_harvest_per_lap_mj,
                mguk_power_schedule_kw=mguk_power_schedule_kw,
                fault_windows=fault_windows,
                initial_speed_ms=initial_speed_ms,
            )
        finally:
            (
                self.vehicle.mass_kg,
                self.vehicle.aero.rho,
                self.vehicle.battery.ambient_temp_c,
                self.vehicle.mu_lat,
                self.vehicle.mu_long,
                self.vehicle.battery.usable_capacity_mj,
            ) = saved_state

    def _run_simulation_impl(
        self,
        circuit: Circuit,
        strategy_mode: StrategyMode = StrategyMode.NAIVE_BOOST,
        baseline_result: Optional[SimulationResult] = None,
        initial_battery_energy_mj: Optional[float] = None,
        initial_battery_temp_c: float = 45.0,
        vehicle_mass_kg: Optional[float] = None,
        custom_strategy_params: Optional[StrategyParameters] = None,
        session_context: Optional[SessionContext] = None,
        periodic_speed: bool = True,
        charge_sustaining: bool = False,
        max_harvest_per_lap_mj: Optional[float] = _UNSET,
        mguk_power_schedule_kw: Optional[np.ndarray] = None,
        fault_windows: Optional[List[Tuple[float, float, str, float]]] = None,
        initial_speed_ms: Optional[float] = None,
    ) -> SimulationResult:
        if session_context is not None:
            # Apply empirical session variables
            effective_mass = CAR_MIN_MASS + session_context.fuel_load_kg
            self.vehicle.mass_kg = effective_mass
            self.vehicle.aero.rho = session_context.air_density_kg_m3
            self.vehicle.battery.ambient_temp_c = session_context.air_temp_c
            self.vehicle.mu_lat = TIRE_MU_LATERAL_BASE * session_context.track_grip_multiplier
            self.vehicle.mu_long = TIRE_MU_LONGITUDINAL * session_context.track_grip_multiplier
        else:
            if vehicle_mass_kg is not None:
                self.vehicle.mass_kg = vehicle_mass_kg
            if hasattr(circuit, "air_density_kg_m3") and circuit.air_density_kg_m3 is not None:
                self.vehicle.aero.rho = circuit.air_density_kg_m3

        if max_harvest_per_lap_mj is _UNSET:
            eff_max_harvest_mj = (
                self.vehicle.reg_spec.es_max_harvest_per_lap_mj
                if hasattr(self.vehicle, "reg_spec")
                else ES_MAX_HARVEST_PER_LAP_MJ
            )
        else:
            eff_max_harvest_mj = max_harvest_per_lap_mj

        config = custom_strategy_params if custom_strategy_params is not None else get_strategy_config(strategy_mode)
        pts = circuit.points
        N = len(pts)
        if N < 2:
            raise ValueError("Circuit must have at least 2 points.")

        ds = pts[1].distance_m - pts[0].distance_m
        if ds <= 0.0:
            ds = circuit.total_length_m / N

        # =========================================================================
        # 1. Apex Speed Limits
        # =========================================================================
        v_corner_limit = np.zeros(N)
        for i in range(N):
            pt = pts[i]
            if pt.is_straight:
                v_corner_limit[i] = 400.0 / 3.6
            else:
                v_calc = self.vehicle.get_max_cornering_speed(pt.radius_m)
                v_corner_limit[i] = min(v_calc, pt.speed_limit_ms)

        # =========================================================================
        # 2. Backward Braking Envelope Pass (incorporating 3D elevation slope)
        # =========================================================================
        v_brake = np.copy(v_corner_limit)
        for _ in range(2):
            for i in range(N - 1, -1, -1):
                next_idx = (i + 1) % N
                v_next = v_brake[next_idx]
                slope = pts[i].slope_angle_rad
                
                decel_ms2, _, _, _, _ = self.vehicle.calculate_braking_deceleration(
                    v_next, aero_mode=AeroMode.Z_MODE, slope_angle_rad=slope, curvature=pts[i].curvature
                )
                
                v_max_entry = math.sqrt(max(1.0, v_next * v_next + 2.0 * decel_ms2 * ds))
                v_brake[i] = min(v_corner_limit[i], v_max_entry)

        # Precompute distance to next braking zone for Lift & Coast
        dist_to_braking = np.zeros(N)
        current_run = 0.0
        for i in range(N - 1, -1, -1):
            next_idx = (i + 1) % N
            is_braking = (v_brake[next_idx] < v_brake[i] - 0.1)
            if is_braking:
                current_run = 0.0
            else:
                current_run += ds
            dist_to_braking[i] = current_run

        # =========================================================================
        # 3. Forward Acceleration & Energy Dynamics Pass
        # =========================================================================
        spec_cap = (
            self.vehicle.reg_spec.es_usable_capacity_mj
            if hasattr(self.vehicle, "reg_spec")
            else ES_USABLE_CAPACITY_MJ
        )
        eff_initial_energy = spec_cap if initial_battery_energy_mj is None else initial_battery_energy_mj
        if config.enforce_battery_limit:
            battery_cap = spec_cap
            start_energy = min(eff_initial_energy, battery_cap)
        else:
            battery_cap = 999.0
            start_energy = 999.0

        v_initial_seed = initial_speed_ms if initial_speed_ms is not None else min(v_corner_limit[-1], v_brake[0])
        e_initial_seed = start_energy

        # Telemetry record arrays
        time_arr = np.zeros(N)
        dist_arr = np.zeros(N)
        speed_ms_arr = np.zeros(N)
        speed_kmh_arr = np.zeros(N)
        accel_g_arr = np.zeros(N)
        ice_kw_arr = np.zeros(N)
        mguk_kw_arr = np.zeros(N)
        total_pwr_kw_arr = np.zeros(N)
        elec_draw_kw_arr = np.zeros(N)
        battery_mj_arr = np.zeros(N)
        soc_pct_arr = np.zeros(N)
        c_rate_arr = np.zeros(N)
        r_int_arr = np.zeros(N)
        joule_heat_kw_arr = np.zeros(N)
        temp_core_arr = np.zeros(N)
        temp_surface_arr = np.zeros(N)
        temp_coolant_in_arr = np.zeros(N)
        temp_coolant_out_arr = np.zeros(N)
        gradient_arr = np.zeros(N)
        voltage_v_arr = np.zeros(N)
        voltage_sag_v_arr = np.zeros(N)
        current_a_arr = np.zeros(N)
        inverter_loss_kw_arr = np.zeros(N)
        inv_eff_arr = np.zeros(N)
        bbias_hyd_arr = np.zeros(N)
        bbias_total_arr = np.zeros(N)
        rear_regen_nm_arr = np.zeros(N)
        plating_overpotential_mv_arr = np.zeros(N)
        is_plating_risk_arr = np.zeros(N, dtype=bool)
        grade_force_arr = np.zeros(N)
        aero_mode_arr = []
        is_starved_arr = np.zeros(N, dtype=bool)
        is_taper_arr = np.zeros(N, dtype=bool)
        is_downcharging_arr = np.zeros(N, dtype=bool)

        max_passes = 4 if (periodic_speed or charge_sustaining) else 1
        current_time = 0.0
        current_v = v_initial_seed

        for _pass_idx in range(max_passes):
            v_start_pass = v_initial_seed
            e_start_pass = e_initial_seed
            current_v = v_start_pass
            current_time = 0.0
            aero_mode_arr = []

            self.vehicle.battery.usable_capacity_mj = battery_cap
            self.vehicle.battery.reset(
                initial_energy_mj=e_start_pass,
                initial_temp_c=initial_battery_temp_c,
            )
            self.detector.reset()

            for i in range(N):
                pt = pts[i]
                next_idx = (i + 1) % N
                v_brake_next = v_brake[next_idx]
                speed_kmh = current_v * 3.6
                slope = pt.slope_angle_rad

                base_v_kmh = None
                if baseline_result is not None:
                    base_v_kmh = baseline_result.telemetry_df["speed_kmh"].iloc[i]

                is_braking = (current_v > v_brake_next + 0.05)
                is_coasting = False

                # Check active fault windows by elapsed time
                active_fault = None
                if fault_windows:
                    for f_start, f_end, f_type, f_val in fault_windows:
                        if f_start <= current_time < f_end:
                            active_fault = (f_type, f_val)
                            break

                if not is_braking and config.lift_and_coast_distance_m > 0.0:
                    if dist_to_braking[i] <= config.lift_and_coast_distance_m and speed_kmh > 240.0:
                        is_coasting = True

                if is_braking:
                    aero_mode = AeroMode.Z_MODE
                    decel_ms2, regen_elec_kw, friction_kw, aero, bbw_state = self.vehicle.calculate_braking_deceleration(
                        current_v, aero_mode=aero_mode, slope_angle_rad=slope, curvature=pt.curvature
                    )
                    bbias_hyd_arr[i] = bbw_state.hydraulic_brake_bias_pct
                    bbias_total_arr[i] = bbw_state.total_effective_brake_bias_pct
                    rear_regen_nm_arr[i] = bbw_state.rear_regen_torque_nm
                    
                    next_v = max(v_brake_next, math.sqrt(max(1.0, current_v * current_v - 2.0 * decel_ms2 * ds)))
                    dt = (2.0 * ds) / max(1.0, current_v + next_v)

                    if active_fault and active_fault[0] == "regen_suppressed":
                        regen_elec_kw = 0.0

                    # Enforce FIA per-lap kinetic recovery cap (e.g. 8.5 MJ/lap)
                    if config.enforce_battery_limit and eff_max_harvest_mj is not None and regen_elec_kw > 0.0:
                        remaining_harvest_mj = max(0.0, eff_max_harvest_mj - self.vehicle.battery.total_energy_harvested_mj)
                        if remaining_harvest_mj <= 1e-6:
                            regen_elec_kw = 0.0
                        else:
                            max_kw_cap = (remaining_harvest_mj * 1000.0) / max(1e-6, dt)
                            regen_elec_kw = min(regen_elec_kw, max_kw_cap)
                    
                    b_telemetry = self.vehicle.battery.step(-regen_elec_kw, dt)
                    
                    pu_ice_kw = 0.0
                    pu_mguk_kw = -regen_elec_kw
                    pu_total_kw = 0.0
                    elec_draw_kw = -regen_elec_kw
                    accel_g = -decel_ms2 / GRAVITY_ACCEL
                    f_grade = self.vehicle.mass_kg * GRAVITY_ACCEL * math.sin(slope)
                    starved = False
                    tapered = False
                    downcharging = False

                elif is_coasting:
                    aero_mode = AeroMode.X_MODE if pt.is_straight else AeroMode.Z_MODE
                    aero = self.vehicle.aero.calculate_forces(current_v, aero_mode)
                    f_normal = self.vehicle.mass_kg * GRAVITY_ACCEL * math.cos(slope) + aero.downforce_n
                    f_drag = aero.drag_n
                    f_rr = self.vehicle.calculate_rolling_resistance(current_v, f_normal)
                    f_grade = self.vehicle.mass_kg * GRAVITY_ACCEL * math.sin(slope)
                    f_net = -f_drag - f_rr - f_grade
                    accel_ms2 = f_net / self.vehicle.mass_kg
                    
                    next_v = min(v_brake_next, math.sqrt(max(1.0, current_v * current_v + 2.0 * accel_ms2 * ds)))
                    dt = (2.0 * ds) / max(1.0, current_v + next_v)

                    if active_fault and active_fault[0] == "inadvertent_deploy" and self.vehicle.battery.energy_mj > 0.005:
                        p_inadv = min(active_fault[1], self.vehicle.battery.get_available_discharge_power_kw())
                        b_telemetry = self.vehicle.battery.step(p_inadv, dt)
                        pu_mguk_kw = p_inadv
                        elec_draw_kw = p_inadv
                    else:
                        b_telemetry = self.vehicle.battery.step(0.0, dt)
                        pu_mguk_kw = 0.0
                        elec_draw_kw = 0.0

                    pu_ice_kw = 0.0
                    pu_total_kw = 0.0
                    accel_g = accel_ms2 / GRAVITY_ACCEL
                    starved = False
                    tapered = False
                    downcharging = False
                    bbias_hyd_arr[i] = 56.0
                    bbias_total_arr[i] = 56.0
                    rear_regen_nm_arr[i] = 0.0

                else:
                    if pt.is_straight or (speed_kmh > 180.0 and pt.radius_m > 300.0):
                        aero_mode = AeroMode.X_MODE
                    else:
                        aero_mode = AeroMode.Z_MODE

                    # Do not waste MGU-K boost when steady-state clamped at corner apex speed
                    at_corner_limit = (not pt.is_straight) and (current_v >= v_brake_next - 0.05)

                    if at_corner_limit:
                        derate = 0.0
                    elif mguk_power_schedule_kw is not None:
                        max_allowed_kw, _ = self.vehicle.powertrain.get_max_allowed_mguk_boost_kw(
                            speed_kmh, manual_override=config.manual_override
                        )
                        sched_kw = max(0.0, float(mguk_power_schedule_kw[i]))
                        derate = min(1.0, sched_kw / max(1.0, max_allowed_kw)) if max_allowed_kw > 0.0 else 0.0
                    else:
                        derate = config.derating_factor
                        if speed_kmh > config.high_speed_clip_kmh:
                            derate = 0.0

                    accel_ms2, pu_state, aero, f_grade = self.vehicle.calculate_acceleration(
                        speed_ms=current_v,
                        throttle=1.0,
                        aero_mode=aero_mode,
                        slope_angle_rad=slope,
                        manual_override=config.manual_override,
                        derating_factor=derate,
                        enable_downcharging=config.enable_downcharging,
                        curvature=pt.curvature,
                    )

                    next_v = math.sqrt(max(1.0, current_v * current_v + 2.0 * accel_ms2 * ds))
                    next_v = min(next_v, v_brake_next)
                    dt = (2.0 * ds) / max(1.0, current_v + next_v)

                    b_telemetry = self.vehicle.battery.step(pu_state.electrical_draw_kw, dt)

                    pu_ice_kw = pu_state.ice_power_kw
                    pu_mguk_kw = pu_state.mguk_power_kw
                    pu_total_kw = pu_state.total_propulsive_power_kw
                    elec_draw_kw = pu_state.electrical_draw_kw
                    accel_g = accel_ms2 / GRAVITY_ACCEL
                    starved = pu_state.starvation_active
                    tapered = pu_state.taper_active
                    downcharging = pu_state.downcharging_active
                    bbias_hyd_arr[i] = 56.0
                    bbias_total_arr[i] = 56.0
                    rear_regen_nm_arr[i] = 0.0

                # Telemetry points
                time_arr[i] = current_time
                dist_arr[i] = pt.distance_m
                speed_ms_arr[i] = current_v
                speed_kmh_arr[i] = current_v * 3.6
                accel_g_arr[i] = accel_g
                ice_kw_arr[i] = pu_ice_kw
                mguk_kw_arr[i] = pu_mguk_kw
                total_pwr_kw_arr[i] = pu_total_kw
                elec_draw_kw_arr[i] = elec_draw_kw
                battery_mj_arr[i] = b_telemetry.usable_energy_mj
                soc_pct_arr[i] = b_telemetry.soc_pct
                c_rate_arr[i] = b_telemetry.c_rate
                r_int_arr[i] = b_telemetry.r_int_ohms
                joule_heat_kw_arr[i] = b_telemetry.joule_heat_loss_kw
                temp_core_arr[i] = b_telemetry.temp_core_c
                temp_surface_arr[i] = b_telemetry.temp_surface_c
                temp_coolant_in_arr[i] = b_telemetry.temp_coolant_in_c
                temp_coolant_out_arr[i] = b_telemetry.temp_coolant_out_c
                gradient_arr[i] = b_telemetry.thermal_gradient_c
                voltage_v_arr[i] = b_telemetry.voltage_v
                voltage_sag_v_arr[i] = b_telemetry.voltage_sag_v
                current_a_arr[i] = b_telemetry.current_a
                inverter_loss_kw_arr[i] = b_telemetry.inverter_loss_kw
                inv_eff_arr[i] = b_telemetry.inverter_efficiency
                plating_overpotential_mv_arr[i] = b_telemetry.plating_overpotential_mv
                is_plating_risk_arr[i] = b_telemetry.is_plating_risk
                grade_force_arr[i] = f_grade
                aero_mode_arr.append(aero_mode.value)
                is_starved_arr[i] = starved
                is_taper_arr[i] = tapered
                is_downcharging_arr[i] = downcharging

                # Event check
                class DummyPU:
                    pass
                dpu = DummyPU()
                dpu.mguk_power_kw = pu_mguk_kw
                dpu.total_propulsive_power_kw = pu_total_kw
                dpu.starvation_active = bool(starved)
                dpu.taper_active = bool(tapered)
                dpu.override_active = bool(config.manual_override)

                self.detector.check_step(
                    meter=pt.distance_m,
                    time_s=current_time,
                    speed_kmh=speed_kmh,
                    power_state=dpu,
                    battery_state=b_telemetry,
                    baseline_speed_kmh=base_v_kmh,
                    segment_name=pt.segment_name,
                    reg_spec=getattr(self.vehicle, "reg_spec", None),
                )

                current_time += dt
                current_v = next_v

            speed_converged = (not periodic_speed) or (abs(current_v - v_start_pass) < 0.05)
            energy_converged = (not charge_sustaining) or (not config.enforce_battery_limit) or (abs(self.vehicle.battery.energy_mj - e_start_pass) < 0.02)
            if speed_converged and energy_converged:
                break
            if periodic_speed:
                v_initial_seed = min(v_corner_limit[-1], v_brake[0], current_v)
            if charge_sustaining and config.enforce_battery_limit:
                e_initial_seed = max(0.0, min(battery_cap, self.vehicle.battery.energy_mj))

        df = pd.DataFrame({
            "time_s": time_arr,
            "distance_m": dist_arr,
            "speed_ms": speed_ms_arr,
            "speed_kmh": speed_kmh_arr,
            "accel_g": accel_g_arr,
            "ice_power_kw": ice_kw_arr,
            "mguk_power_kw": mguk_kw_arr,
            "total_power_kw": total_pwr_kw_arr,
            "electrical_draw_kw": elec_draw_kw_arr,
            "battery_energy_mj": battery_mj_arr,
            "soc_pct": soc_pct_arr,
            "c_rate": c_rate_arr,
            "r_int_ohms": r_int_arr,
            "joule_heat_kw": joule_heat_kw_arr,
            "temp_core_c": temp_core_arr,
            "temp_surface_c": temp_surface_arr,
            "temp_coolant_in_c": temp_coolant_in_arr,
            "temp_coolant_out_c": temp_coolant_out_arr,
            "thermal_gradient_c": gradient_arr,
            "voltage_v": voltage_v_arr,
            "voltage_sag_v": voltage_sag_v_arr,
            "current_a": current_a_arr,
            "inverter_loss_kw": inverter_loss_kw_arr,
            "inverter_efficiency": inv_eff_arr,
            "bbias_hyd_pct": bbias_hyd_arr,
            "bbias_total_pct": bbias_total_arr,
            "rear_regen_torque_nm": rear_regen_nm_arr,
            "plating_overpotential_mv": plating_overpotential_mv_arr,
            "is_plating_risk": is_plating_risk_arr,
            "grade_force_n": grade_force_arr,
            "elevation_m": [p.z_m for p in pts],
            "grade_pct": [p.grade_pct for p in pts],
            "aero_mode": aero_mode_arr,
            "is_starved": is_starved_arr,
            "is_tapered": is_taper_arr,
            "is_downcharging": is_downcharging_arr,
            "x_m": [p.x_m for p in pts],
            "y_m": [p.y_m for p in pts],
            "segment_name": [p.segment_name for p in pts],
        })

        final_e = float(self.vehicle.battery.energy_mj)
        net_delta = final_e - e_start_pass
        dt_arr = np.diff(time_arr, append=current_time)
        starv_time = float(np.sum(dt_arr[is_starved_arr]))
        taper_time = float(np.sum(dt_arr[is_taper_arr]))
        clip_time = float(np.sum(dt_arr[is_starved_arr | is_taper_arr]))
        return SimulationResult(
            circuit_name=circuit.name,
            strategy_mode=strategy_mode,
            lap_time_s=current_time,
            top_speed_kmh=float(np.max(speed_kmh_arr)),
            avg_speed_kmh=float(np.mean(speed_kmh_arr)),
            final_battery_energy_mj=final_e,
            total_energy_deployed_mj=float(self.vehicle.battery.total_energy_deployed_mj),
            total_energy_harvested_mj=float(self.vehicle.battery.total_energy_harvested_mj),
            peak_c_rate=float(np.max(c_rate_arr)),
            peak_joule_heat_loss_kw=float(np.max(joule_heat_kw_arr)),
            final_battery_temp_c=float(self.vehicle.battery.temp_surface_c),
            peak_core_temp_c=float(np.max(temp_core_arr)),
            max_thermal_gradient_c=float(np.max(gradient_arr)),
            telemetry_df=df,
            events=list(self.detector.events),
            session_context=session_context,
            initial_battery_energy_mj=float(e_start_pass),
            net_battery_delta_mj=net_delta,
            is_charge_sustaining=(abs(net_delta) <= 0.05) if config.enforce_battery_limit else False,
            final_core_temp_c=float(self.vehicle.battery.temp_core_c),
            clipping_time_s=clip_time,
            starvation_time_s=starv_time,
            taper_time_s=taper_time,
        )

    def simulate_2024_benchmark(self, circuit: Circuit) -> SimulationResult:
        """
        Simulates the historical 2024 Formula 1 V6 Turbo-Hybrid regulation benchmark:
        - Mass: 798 kg (vs 768 kg in 2026)
        - ICE: 630 kW (vs 400 kW in 2026)
        - MGU-K: 120 kW (vs 350 kW in 2026)
        - MGU-H: Unlimited continuous turbo-compounding recovery (supplies MGU-K continuously)
        - Combined Power: 750 kW (1,005 hp) SUSTAINED down every straight with zero starvation!
        - Aero: Standard DRS (22% drag reduction) without 2026 active front/rear X-Mode.
        """
        from physics.vehicle import F12026Vehicle
        from physics.powertrain import FIA2026PowerUnit

        # Construct 2024 spec vehicle
        v2024 = F12026Vehicle(mass_kg=798.0)
        v2024.powertrain.ice_max_kw = 630.0
        v2024.powertrain.mguk_max_kw = 120.0
        # 2024 regulations had NO speed taper (Article 5.4.8 is 2026-only)
        v2024.powertrain.enable_speed_taper = False
        # 2024 MGU-H provides direct electrical power to MGU-K, so buffer never depletes
        v2024.battery.usable_capacity_mj = 999.0
        # Standard 2024 DRS provides ~20-22% drag reduction (CdA ~1.10 m2 vs 1.38 m2 standard)
        v2024.aero.z_cda = 1.38
        v2024.aero.z_cla = 3.80
        v2024.aero.x_cda = 1.09
        v2024.aero.x_cla = 2.40

        sim24 = LapSimulator(vehicle=v2024)
        res = sim24.run_simulation(
            circuit,
            strategy_mode=StrategyMode.UNCONSTRAINED,
            initial_battery_energy_mj=999.0,
        )
        return res

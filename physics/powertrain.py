"""
Powertrain Model for 2026 Formula 1 Power Unit:
- Internal Combustion Engine (ICE, 400 kW max, 3000 MJ/h fuel flow cap)
- Motor Generator Unit - Kinetic (MGU-K, 350 kW boost / 350 kW regen)
- FIA Article 5.4.8 speed taper equations
- FIA Article 5.4.9 manual override mode equations
- 2026 Straight-Line ICE Generation ("Gear-Downcharging" on straights)
- Rear-Axle Brake-by-Wire (BBW) regeneration migration dynamics
"""

import math
from dataclasses import dataclass
from typing import Tuple
from .constants import (
    ES_USABLE_CAPACITY_MJ,
    ICE_MAX_POWER_KW,
    ICE_MAX_POWER_W,
    MGUK_MAX_POWER_KW,
    MGUK_MAX_POWER_W,
    MGUK_MAX_REGEN_KW,
    MGUK_MAX_REGEN_W,
    MGUK_EFFICIENCY_BOOST,
    MGUK_EFFICIENCY_REGEN,
    TAPER_START_SPEED_KMH,
    TAPER_CUTOFF_SPEED_KMH,
    OVERRIDE_START_SPEED_KMH,
    OVERRIDE_CUTOFF_SPEED_KMH,
    DRIVELINE_EFFICIENCY,
)


@dataclass
class PowerUnitState:
    speed_kmh: float
    ice_power_kw: float
    mguk_power_kw: float       # Positive = boosting, Negative = regenerating/charging
    total_propulsive_power_kw: float
    electrical_draw_kw: float   # Positive = discharge, Negative = charging
    taper_active: bool
    override_active: bool
    starvation_active: bool
    downcharging_active: bool


@dataclass
class BrakeByWireState:
    total_braking_force_n: float
    front_hydraulic_force_n: float
    rear_hydraulic_force_n: float
    rear_electrical_regen_force_n: float
    rear_regen_torque_nm: float
    hydraulic_brake_bias_pct: float       # Front hydraulic % (migrates forward under regen)
    total_effective_brake_bias_pct: float # Total front %
    is_bbw_active: bool


class FIA2026PowerUnit:
    def __init__(
        self,
        ice_max_kw: float = ICE_MAX_POWER_KW,
        mguk_max_kw: float = MGUK_MAX_POWER_KW,
        enable_speed_taper: bool = True,
        mguk_regen_efficiency: float = MGUK_EFFICIENCY_REGEN,
        mguk_overtake_kw: float = None,
        mguk_max_regen_kw: float = MGUK_MAX_REGEN_KW,
        es_usable_capacity_mj: float = ES_USABLE_CAPACITY_MJ,
    ):
        self.ice_max_kw = ice_max_kw
        self.mguk_max_kw = mguk_max_kw
        self.mguk_overtake_kw = mguk_max_kw if mguk_overtake_kw is None else mguk_overtake_kw
        self.mguk_max_regen_kw = mguk_max_regen_kw
        self.es_usable_capacity_mj = es_usable_capacity_mj
        self.enable_speed_taper = enable_speed_taper
        self.mguk_regen_efficiency = mguk_regen_efficiency
        self.wheel_radius_m = 0.360

    def get_max_allowed_mguk_boost_kw(self, speed_kmh: float, manual_override: bool = False) -> Tuple[float, bool]:
        """
        Calculate maximum allowable MGU-K electrical boost power under FIA 2026 regulations.
        Article 5.4.8 (Standard car ahead):
          - v <= 290 km/h: 350 kW
          - 290 < v < 355 km/h: Linear taper from 350 kW to 0 kW
          - v >= 355 km/h: 0 kW
        Article 5.4.9 (Manual Override Mode - chasing car within 1.0s):
          - v <= 337 km/h: 350 kW
          - 337 < v < 355 km/h: Linear taper from 350 kW to 0 kW
          - v >= 355 km/h: 0 kW
        """
        if speed_kmh < 0.0:
            speed_kmh = 0.0

        if not self.enable_speed_taper:
            return (self.mguk_overtake_kw if manual_override else self.mguk_max_kw), False

        if manual_override:
            peak_kw = self.mguk_overtake_kw
            if speed_kmh <= OVERRIDE_START_SPEED_KMH:
                return peak_kw, False
            elif speed_kmh < OVERRIDE_CUTOFF_SPEED_KMH:
                fraction = (OVERRIDE_CUTOFF_SPEED_KMH - speed_kmh) / (OVERRIDE_CUTOFF_SPEED_KMH - OVERRIDE_START_SPEED_KMH)
                return max(0.0, min(peak_kw, peak_kw * fraction)), True
            else:
                return 0.0, True

        if speed_kmh <= TAPER_START_SPEED_KMH:
            return self.mguk_max_kw, False
        elif speed_kmh < TAPER_CUTOFF_SPEED_KMH:
            fraction = (TAPER_CUTOFF_SPEED_KMH - speed_kmh) / (TAPER_CUTOFF_SPEED_KMH - TAPER_START_SPEED_KMH)
            return max(0.0, min(self.mguk_max_kw, self.mguk_max_kw * fraction)), True
        else:
            return 0.0, True

    def calculate_deployment(
        self,
        speed_ms: float,
        throttle: float,
        battery_energy_mj: float,
        manual_override: bool = False,
        derating_factor: float = 1.0,
        enable_downcharging: bool = False,
        downcharge_rate_kw: float = 90.0,
    ) -> PowerUnitState:
        """
        Calculate power unit state during full/partial throttle acceleration.
        Supports 2026 Straightaway ICE Downcharging.
        """
        speed_kmh = speed_ms * 3.6
        throttle = max(0.0, min(1.0, throttle))

        ice_kw = self.ice_max_kw * throttle

        max_mguk_kw, is_tapering = self.get_max_allowed_mguk_boost_kw(speed_kmh, manual_override=manual_override)
        target_mguk_kw = max_mguk_kw * throttle * derating_factor

        is_starved = False
        is_downcharging = False

        if target_mguk_kw > 0.0 and battery_energy_mj > 0.001:
            mguk_kw = target_mguk_kw
            electrical_draw_kw = mguk_kw / MGUK_EFFICIENCY_BOOST
            total_power_kw = (ice_kw + mguk_kw) * DRIVELINE_EFFICIENCY
        elif enable_downcharging and throttle > 0.85 and speed_kmh > 240.0 and battery_energy_mj < 0.95 * self.es_usable_capacity_mj:
            # Straightaway ICE Downcharging: boost has ended or clipped, ICE charges battery at high speed
            harvest_power_kw = min(downcharge_rate_kw, self.ice_max_kw * 0.35)
            net_propulsive_ice_kw = ice_kw - harvest_power_kw
            mguk_kw = -harvest_power_kw
            electrical_draw_kw = -harvest_power_kw * self.mguk_regen_efficiency
            total_power_kw = net_propulsive_ice_kw * DRIVELINE_EFFICIENCY
            is_downcharging = True
            is_starved = (target_mguk_kw > 0.0 and battery_energy_mj <= 0.001)
        else:
            mguk_kw = 0.0
            electrical_draw_kw = 0.0
            is_starved = (target_mguk_kw > 0.0 and battery_energy_mj <= 0.001)
            total_power_kw = ice_kw * DRIVELINE_EFFICIENCY

        return PowerUnitState(
            speed_kmh=speed_kmh,
            ice_power_kw=ice_kw,
            mguk_power_kw=mguk_kw,
            total_propulsive_power_kw=total_power_kw,
            electrical_draw_kw=electrical_draw_kw,
            taper_active=is_tapering,
            override_active=manual_override,
            starvation_active=is_starved,
            downcharging_active=is_downcharging,
        )

    def calculate_brake_by_wire(
        self,
        speed_ms: float,
        braking_force_n: float,
        battery_energy_mj: float,
        battery_capacity_mj: float,
        target_total_bbias_pct: float = 56.0,
    ) -> Tuple[BrakeByWireState, float, float, float]:
        """
        Brake-by-Wire (BBW) and Rear-Axle Regeneration Dynamics:
        Under 2026 regulations, MGU-K regen is exclusively on the rear axle.
        Calculates the hydraulic brake bias forward migration to prevent rear-axle lockup.
        """
        speed_safe = max(2.5, speed_ms)
        total_braking_power_kw = (braking_force_n * speed_safe) / 1000.0

        energy_headroom_mj = max(0.0, battery_capacity_mj - battery_energy_mj)
        has_battery_room = energy_headroom_mj > 0.001

        max_mechanical_regen_kw = (self.mguk_max_regen_kw / self.mguk_regen_efficiency) if has_battery_room else 0.0
        
        # Target total braking distribution across front and rear axles
        f_target_front = braking_force_n * (target_total_bbias_pct / 100.0)
        f_target_rear = braking_force_n * (1.0 - target_total_bbias_pct / 100.0)

        # Rear regenerative braking capability
        f_regen_demand = (max_mechanical_regen_kw * 1000.0) / speed_safe
        # Rear electrical regen cannot exceed target rear braking force (to avoid rear lockup)
        f_rear_regen = min(f_target_rear, f_regen_demand)

        regen_mech_kw = (f_rear_regen * speed_safe) / 1000.0
        regen_elec_kw = regen_mech_kw * self.mguk_regen_efficiency
        rear_regen_torque_nm = f_rear_regen * self.wheel_radius_m

        # Hydraulic compensation
        f_front_hyd = f_target_front
        f_rear_hyd = max(0.0, f_target_rear - f_rear_regen)
        f_total_hyd = f_front_hyd + f_rear_hyd

        if f_total_hyd > 0.0:
            hyd_bbias_pct = (f_front_hyd / f_total_hyd) * 100.0
        else:
            hyd_bbias_pct = target_total_bbias_pct

        total_actual_front = f_front_hyd
        total_actual_rear = f_rear_hyd + f_rear_regen
        total_effective_bbias = (total_actual_front / max(1.0, braking_force_n)) * 100.0

        friction_brake_kw = max(0.0, total_braking_power_kw - regen_mech_kw)

        bbw_state = BrakeByWireState(
            total_braking_force_n=braking_force_n,
            front_hydraulic_force_n=f_front_hyd,
            rear_hydraulic_force_n=f_rear_hyd,
            rear_electrical_regen_force_n=f_rear_regen,
            rear_regen_torque_nm=rear_regen_torque_nm,
            hydraulic_brake_bias_pct=hyd_bbias_pct,
            total_effective_brake_bias_pct=total_effective_bbias,
            is_bbw_active=f_rear_regen > 100.0,
        )

        return bbw_state, regen_mech_kw, regen_elec_kw, friction_brake_kw

    def calculate_braking_regen(
        self,
        speed_ms: float,
        braking_force_n: float,
        battery_energy_mj: float,
        battery_capacity_mj: float,
    ) -> Tuple[float, float, float]:
        """Legacy helper for backward compatibility."""
        _, regen_mech_kw, regen_elec_kw, friction_kw = self.calculate_brake_by_wire(
            speed_ms=speed_ms,
            braking_force_n=braking_force_n,
            battery_energy_mj=battery_energy_mj,
            battery_capacity_mj=battery_capacity_mj,
        )
        return regen_mech_kw, regen_elec_kw, friction_kw

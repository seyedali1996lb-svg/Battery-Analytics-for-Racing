"""
Vehicle Dynamics and Longitudinal Equations of Motion for 2026 F1 Regulations.
Combines:
- 3D Gravitational Grade Resistance: F_grade = m * g * sin(theta)
- Active Aerodynamics (Z-Mode vs X-Mode)
- Tire friction limit with downforce and grade normal load scaling
- Rolling resistance and driveline losses
- Powertrain with 2026 Straightaway Downcharging
"""

import math
from dataclasses import dataclass
from typing import Optional, Tuple
from .constants import (
    CAR_MIN_MASS,
    GRAVITY_ACCEL,
    TIRE_MU_LATERAL_BASE,
    TIRE_MU_LONGITUDINAL,
    TIRE_ROLLING_RESISTANCE,
    DRIVELINE_EFFICIENCY,
    MGUK_EFFICIENCY_BOOST,
    get_regulation_spec,
)
from .aero import ActiveAeroModel, AeroMode, AeroForces
from .powertrain import FIA2026PowerUnit, PowerUnitState, BrakeByWireState
from .battery import AdvancedEnergyStoreModel, BatteryTelemetry


@dataclass
class VehicleState:
    distance_m: float
    speed_ms: float
    speed_kmh: float
    acceleration_g: float
    aero_mode: AeroMode
    power_state: PowerUnitState
    battery_state: BatteryTelemetry
    drag_n: float
    downforce_n: float
    grade_force_n: float
    tractive_force_n: float
    corner_limit_ms: float


class F12026Vehicle:
    def __init__(
        self,
        mass_kg: float = CAR_MIN_MASS,
        mu_lat: float = TIRE_MU_LATERAL_BASE,
        mu_long: float = TIRE_MU_LONGITUDINAL,
        rolling_resistance_crr: float = TIRE_ROLLING_RESISTANCE,
        reg_year: int = 2026,
        enable_speed_taper: Optional[bool] = None,
        aero_drag_scale: Optional[float] = None,
        aero_downforce_scale: Optional[float] = None,
    ):
        self.mass_kg = mass_kg
        self.mu_lat = mu_lat
        self.mu_long = mu_long
        self.crr = rolling_resistance_crr
        self.reg_year = int(reg_year)
        self.reg_spec = get_regulation_spec(self.reg_year)

        drag_scale = self.reg_spec.aero_drag_scale if aero_drag_scale is None else float(aero_drag_scale)
        downforce_scale = self.reg_spec.aero_downforce_scale if aero_downforce_scale is None else float(aero_downforce_scale)
        taper_enabled = self.reg_spec.enable_speed_taper if enable_speed_taper is None else bool(enable_speed_taper)

        self.aero = ActiveAeroModel(
            drag_scale=drag_scale,
            downforce_scale=downforce_scale,
        )
        self.powertrain = FIA2026PowerUnit(
            ice_max_kw=self.reg_spec.ice_max_power_kw,
            mguk_max_kw=self.reg_spec.mguk_max_deploy_kw,
            enable_speed_taper=taper_enabled,
            mguk_overtake_kw=self.reg_spec.mguk_overtake_deploy_kw,
            mguk_max_regen_kw=self.reg_spec.mguk_max_regen_kw,
            es_usable_capacity_mj=self.reg_spec.es_usable_capacity_mj,
        )
        self.battery = AdvancedEnergyStoreModel(
            usable_capacity_mj=self.reg_spec.es_usable_capacity_mj,
            initial_energy_mj=self.reg_spec.es_usable_capacity_mj,
        )

    def get_max_cornering_speed(self, curvature_radius_m: float, banking_angle_rad: float = 0.0) -> float:
        """
        Calculate maximum cornering speed in Z-Mode given corner radius R = 1 / kappa and road banking theta.
        Incorporates tire lateral friction and active downforce along the inclined road plane.
        """
        if curvature_radius_m >= 10000.0 or curvature_radius_m <= 0.0:
            return 400.0 / 3.6

        m = self.mass_kg
        g = GRAVITY_ACCEL
        cla = self.aero.z_cla
        rho = self.aero.rho
        mu = self.mu_lat

        aero_factor = (mu * 0.5 * rho * cla) / m

        cos_b = math.cos(banking_angle_rad)
        sin_b = math.sin(banking_angle_rad)

        numerator = g * (sin_b + mu * cos_b)
        denominator = ((cos_b - mu * sin_b) / curvature_radius_m) - aero_factor

        if denominator <= 0.0:
            return 360.0 / 3.6

        v_max = math.sqrt(numerator / denominator)
        return min(360.0 / 3.6, v_max)

    def calculate_rolling_resistance(self, speed_ms: float, normal_force_n: float) -> float:
        return self.crr * normal_force_n

    def calculate_acceleration(
        self,
        speed_ms: float,
        throttle: float,
        aero_mode: AeroMode,
        slope_angle_rad: float = 0.0,
        manual_override: bool = False,
        derating_factor: float = 1.0,
        enable_downcharging: bool = False,
        curvature: float = 0.0,
    ) -> Tuple[float, PowerUnitState, AeroForces, float]:
        """
        Calculate forward acceleration incorporating 3D slope grade force and two-way battery feedback.
        """
        speed_safe = max(5.0, speed_ms)
        
        # Aerodynamics
        aero = self.aero.calculate_forces(speed_ms, aero_mode)
        
        # Powertrain deployment
        pu_state = self.powertrain.calculate_deployment(
            speed_ms=speed_ms,
            throttle=throttle,
            battery_energy_mj=self.battery.energy_mj,
            manual_override=manual_override,
            derating_factor=derating_factor,
            enable_downcharging=enable_downcharging,
        )

        # Two-way electro-mechanical battery feedback:
        # If battery cannot physically deliver the demanded electrical draw (thermal throttling or voltage sag),
        # derate MGU-K mechanical boost and net propulsive power accordingly.
        if pu_state.electrical_draw_kw > 0.0:
            available_elec_kw = self.battery.get_available_discharge_power_kw()
            if pu_state.electrical_draw_kw > available_elec_kw:
                pu_state.electrical_draw_kw = available_elec_kw
                pu_state.mguk_power_kw = available_elec_kw * MGUK_EFFICIENCY_BOOST
                pu_state.total_propulsive_power_kw = (pu_state.ice_power_kw + pu_state.mguk_power_kw) * DRIVELINE_EFFICIENCY
                if pu_state.mguk_power_kw <= 0.0:
                    pu_state.starvation_active = True
        
        wheel_power_w = pu_state.total_propulsive_power_kw * 1000.0
        f_engine = wheel_power_w / speed_safe
        
        # Normal force on tires with slope: F_z = m*g*cos(theta) + F_downforce
        f_gravity_normal = self.mass_kg * GRAVITY_ACCEL * math.cos(slope_angle_rad)
        f_normal = f_gravity_normal + aero.downforce_n

        # Combined-slip friction ellipse coupling: (ay/ay_max)^2 + (ax/ax_max)^2 <= 1
        long_grip_factor = 1.0
        if curvature > 0.0:
            a_lat = (speed_ms ** 2) * curvature
            a_lat_max = max(0.1, (self.mu_lat * f_normal) / self.mass_kg)
            lat_ratio = min(0.98, a_lat / a_lat_max)
            long_grip_factor = math.sqrt(max(0.0, 1.0 - (lat_ratio ** 2)))

        # Maximum tire tractive grip limit
        f_traction_max = self.mu_long * f_normal * long_grip_factor
        f_tractive = min(f_engine, f_traction_max)
        
        # Resistances
        f_rr = self.calculate_rolling_resistance(speed_ms, f_normal)
        f_drag = aero.drag_n
        # 3D Gravitational Grade Force: F_grade = m*g*sin(theta) (resisting uphill, aiding downhill)
        f_grade = self.mass_kg * GRAVITY_ACCEL * math.sin(slope_angle_rad)
        
        # Net Force
        f_net = f_tractive - f_drag - f_rr - f_grade
        accel_ms2 = f_net / self.mass_kg
        
        return accel_ms2, pu_state, aero, f_grade

    def calculate_braking_deceleration(
        self,
        speed_ms: float,
        aero_mode: AeroMode = AeroMode.Z_MODE,
        slope_angle_rad: float = 0.0,
        target_bbias_pct: float = 56.0,
        curvature: float = 0.0,
    ) -> Tuple[float, float, float, AeroForces, BrakeByWireState]:
        """
        Calculate maximum braking deceleration incorporating 3D slope grade force,
        combined-slip friction ellipse, and dynamic rear-axle Brake-by-Wire (BBW) regen.
        """
        aero = self.aero.calculate_forces(speed_ms, aero_mode)
        f_gravity_normal = self.mass_kg * GRAVITY_ACCEL * math.cos(slope_angle_rad)
        f_normal = f_gravity_normal + aero.downforce_n

        # Combined-slip friction ellipse for trail braking
        long_grip_factor = 1.0
        if curvature > 0.0:
            a_lat = (speed_ms ** 2) * curvature
            a_lat_max = max(0.1, (self.mu_lat * f_normal) / self.mass_kg)
            lat_ratio = min(0.98, a_lat / a_lat_max)
            long_grip_factor = math.sqrt(max(0.0, 1.0 - (lat_ratio ** 2)))

        # Tire braking grip
        f_tire_brake_max = self.mu_long * f_normal * long_grip_factor
        
        f_drag = aero.drag_n
        f_rr = self.calculate_rolling_resistance(speed_ms, f_normal)
        f_grade = self.mass_kg * GRAVITY_ACCEL * math.sin(slope_angle_rad)
        
        # Uphill grade (f_grade > 0) aids braking; downhill grade (f_grade < 0) resists braking
        f_total_stop = f_tire_brake_max + f_drag + f_rr + f_grade
        decel_ms2 = max(0.5, f_total_stop / self.mass_kg)
        
        bbw_state, regen_mech_kw, regen_elec_kw, friction_kw = self.powertrain.calculate_brake_by_wire(
            speed_ms=speed_ms,
            braking_force_n=f_tire_brake_max,
            battery_energy_mj=self.battery.energy_mj,
            battery_capacity_mj=self.battery.usable_capacity_mj,
            target_total_bbias_pct=target_bbias_pct,
        )
        
        return decel_ms2, regen_elec_kw, friction_kw, aero, bbw_state

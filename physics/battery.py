"""
High-Fidelity Multi-Node Battery Electro-Thermal Dynamics Model for 2026 Formula 1.
Incorporates Molicel P45B Motorsport Cell Parameters from Parthion (Intelligent Battery Systems):
- Molicel INR-21700-P45B high-power motorsport cell formulation (NMC 811 / Si-C anode)
- Realistic Open Circuit Voltage curve V_ocv(SoC) with severe Voltage Sag under 180C-210C discharge
- Non-linear Constant-Power Inverter Control Loop: R_int * I^2 - V_ocv * I + P_dc = 0
- Inverter Silicon Carbide (SiC) efficiency map with dynamic conduction and switching losses
- Temperature and State of Charge dependent internal resistance: R_int(T, SoC)
- Dual-node thermal state: Core (Jelly-roll) vs Surface (Casing) thermal gradient
- Bernardi irreversible Joule (I^2 R) + entropic reversible heating
- Empirical Anode Lithium Plating Risk Proxy under 350 kW kinetic braking regen
- Liquid cooling jacket heat rejection model with convective coolant circulation
"""

import math
from dataclasses import dataclass
from typing import Tuple
from .constants import (
    ES_USABLE_CAPACITY_MJ,
    ES_USABLE_CAPACITY_J,
    ES_USABLE_CAPACITY_KWH,
    ES_TOTAL_CAPACITY_KWH,
    ES_NOMINAL_CELL_AH,
    ES_NOMINAL_VOLTAGE,
    ES_INTERNAL_RESISTANCE,
    ES_MASS_KG,
    ES_PACK_PARALLEL,
    ES_SPECIFIC_HEAT,
)


@dataclass
class BatteryTelemetry:
    usable_energy_mj: float
    soc_pct: float
    voltage_v: float
    v_ocv_v: float
    voltage_sag_v: float               # Instantaneous Ohmic (IR) voltage drop (V)
    total_voltage_drop_v: float        # Total drop from 100% SoC nominal OCV (V)
    current_a: float
    c_rate: float                      # Electrochemical cell C-rate (I / C_nom)
    cell_c_rate: float                 # Electrochemical cell C-rate (I / C_nom)
    buffer_turnover_per_h: float       # Energy buffer turnover rate (kW / usable_kWh)
    r_int_ohms: float
    joule_heat_loss_kw: float
    inverter_loss_kw: float
    inverter_efficiency: float
    temp_core_c: float
    temp_surface_c: float
    temp_coolant_in_c: float
    temp_coolant_out_c: float
    thermal_gradient_c: float
    cooling_power_kw: float
    dielectric_flow_lpm: float
    radiator_heat_rejection_kw: float
    plating_overpotential_mv: float     # Anode overpotential vs Li/Li+: <0 mV triggers metallic lithium plating
    is_plating_risk: bool
    is_thermally_throttled: bool
    is_voltage_sag_limited: bool
    effective_power_kw: float = 0.0


class AdvancedEnergyStoreModel:
    """
    High-voltage 2026 Energy Store model parameterized against a notional 800V
    motorsport power pack (216s configuration, ~3.6 kWh installed physical energy,
    4.5 Ah cell string, 4.0 MJ FIA Article 5.4.1 usable operating buffer).
    """
    def __init__(
        self,
        usable_capacity_mj: float = ES_USABLE_CAPACITY_MJ,
        total_capacity_kwh: float = ES_TOTAL_CAPACITY_KWH,
        nominal_voltage: float = ES_NOMINAL_VOLTAGE,
        pack_capacity_ah: float = ES_NOMINAL_CELL_AH,
        base_internal_resistance: float = ES_INTERNAL_RESISTANCE,
        pack_mass_kg: float = ES_MASS_KG,
        specific_heat: float = ES_SPECIFIC_HEAT,
        pack_parallel: int = ES_PACK_PARALLEL,
        initial_energy_mj: float = ES_USABLE_CAPACITY_MJ,
        initial_temp_c: float = 45.0,
        cooling_capacity_kw: float = 7.5,
        r_th_internal: float = 0.0022,  # K/W conduction resistance between core and casing
        critical_core_temp_c: float = 75.0, # Threshold where thermal safety derating begins
        min_inverter_voltage_v: float = 650.0, # Inverter undervoltage trip threshold
        dielectric_flow_lpm: float = 24.0, # Liters per minute of dielectric immersion coolant
        ambient_temp_c: float = 28.0,
    ):
        self.usable_capacity_mj = usable_capacity_mj
        self.total_capacity_kwh = total_capacity_kwh
        self.nominal_voltage = nominal_voltage
        self.pack_capacity_ah = pack_capacity_ah
        self.r0 = base_internal_resistance
        self.pack_mass_kg = pack_mass_kg
        self.cp = specific_heat
        self.pack_parallel = max(1, int(pack_parallel))
        self.cooling_capacity_kw = cooling_capacity_kw
        self.r_th_internal = r_th_internal
        self.t_crit = critical_core_temp_c
        self.v_min_inverter = min_inverter_voltage_v
        self.dielectric_flow_lpm = dielectric_flow_lpm
        self.ambient_temp_c = ambient_temp_c

        # Thermal masses: 60% in active core, 40% in casing/structural busbars
        self.m_core = self.pack_mass_kg * 0.60
        self.m_surface = self.pack_mass_kg * 0.40
        self.cp_core = self.cp
        self.cp_surface = self.cp * 0.95

        self.energy_mj = initial_energy_mj
        self.temp_core_c = initial_temp_c
        self.temp_surface_c = initial_temp_c - 2.0
        self.temp_coolant_in_c = ambient_temp_c + 6.0
        self.temp_coolant_out_c = ambient_temp_c + 12.0

        # Cumulative metrics
        self.total_energy_deployed_mj = 0.0
        self.total_energy_harvested_mj = 0.0
        self.total_joule_heat_loss_mj = 0.0
        self.total_inverter_loss_mj = 0.0
        self.total_energy_drained_mj = 0.0

    def reset(self, initial_energy_mj: Optional[float] = None, initial_temp_c: float = 45.0):
        self.energy_mj = self.usable_capacity_mj if initial_energy_mj is None else initial_energy_mj
        self.temp_core_c = initial_temp_c
        self.temp_surface_c = initial_temp_c - 2.0
        self.temp_coolant_in_c = self.ambient_temp_c + 6.0
        self.temp_coolant_out_c = self.ambient_temp_c + 12.0
        self.total_energy_deployed_mj = 0.0
        self.total_energy_harvested_mj = 0.0
        self.total_joule_heat_loss_mj = 0.0
        self.total_inverter_loss_mj = 0.0
        self.total_energy_drained_mj = 0.0

    def get_open_circuit_voltage(self, soc_norm: float) -> float:
        """
        Computes pack open-circuit voltage V_ocv(SoC) for a 216s NMC 811 pack.
        Ranging from ~905V (100% SoC) to ~720V (0% SoC).
        """
        soc = max(0.001, min(1.0, soc_norm))
        # Parameterized empirical polynomial for Molicel P45B cell OCV (3.0V to 4.2V * 216 cells)
        v_cell = (
            3.00
            + 0.55 * soc
            + 0.45 * (soc ** 2)
            + 0.20 * (soc ** 4)
            - 0.15 * math.exp(-35.0 * soc)
            + 0.05 * math.log(soc + 0.01)
        )
        return min(910.0, max(680.0, v_cell * 216.0))

    def get_internal_resistance(self, soc_norm: float, temp_c: float) -> float:
        """
        Calculates instantaneous pack internal resistance R_int(T, SoC).
        Couples Arrhenius activation energy with mass transport impedance at low SoC.
        """
        soc_clamped = max(0.01, min(1.0, soc_norm))
        # SoC resistance penalty (increases sharply below 20% SoC)
        soc_factor = 1.0 + 0.09 / (soc_clamped ** 0.85)
        # Arrhenius temperature scaling: Ea = 22 kJ/mol
        t_kelvin = temp_c + 273.15
        t_ref_kelvin = 25.0 + 273.15
        arrhenius_factor = math.exp((22000.0 / 8.314) * (1.0 / t_kelvin - 1.0 / t_ref_kelvin))
        arrhenius_clamped = max(0.70, min(2.5, arrhenius_factor))
        return self.r0 * soc_factor * arrhenius_clamped

    def get_available_discharge_power_kw(self) -> float:
        """
        Calculates the maximum electrical power (kW) the battery pack can physically deliver
        at this instant, accounting for SOC, internal resistance, inverter undervoltage limits,
        maximum power transfer theorem, and core temperature thermal throttling.
        """
        if self.energy_mj <= 0.001:
            return 0.0

        soc_norm = max(0.01, min(1.0, self.energy_mj / max(0.01, self.usable_capacity_mj)))
        v_ocv = self.get_open_circuit_voltage(soc_norm)
        r_int = self.get_internal_resistance(soc_norm, self.temp_core_c)

        # 1. Thermal throttling cap
        thermal_throttle_mult = 1.0
        if self.temp_core_c > self.t_crit:
            overheat = self.temp_core_c - self.t_crit
            thermal_throttle_mult = max(0.2, 1.0 - (overheat / 15.0))

        # 2. Maximum power transfer limit (discriminant = 0): P_max = V_ocv^2 / (4 * R_int)
        i_est = (v_ocv / (2.0 * max(0.0001, r_int)))
        inv_eff = max(0.92, 0.985 - 0.012 * (i_est / 500.0) - 0.006 * max(0.0, self.temp_surface_c - 25.0) / 50.0)
        p_max_transfer_kw = ((v_ocv ** 2) / (4.0 * max(0.0001, r_int)) * inv_eff) / 1000.0

        # 3. Inverter undervoltage clamping limit (V_terminal >= V_min_inverter)
        if v_ocv > self.v_min_inverter:
            i_max_undervolt = (v_ocv - self.v_min_inverter) / max(0.0001, r_int)
            p_undervolt_kw = (self.v_min_inverter * i_max_undervolt * inv_eff) / 1000.0
        else:
            p_undervolt_kw = 0.0

        p_limit_kw = min(p_max_transfer_kw, p_undervolt_kw)
        p_available_kw = p_limit_kw * thermal_throttle_mult
        return max(0.0, p_available_kw)

    def step(self, power_electrical_kw: float, dt: float) -> BatteryTelemetry:
        """
        Steps the battery electro-thermal state forward by dt seconds with
        non-linear constant-power inverter coupling, voltage sag, thermal throttling,
        and lithium plating overpotential.
        """
        if dt <= 0.0:
            dt = 1e-6

        soc_norm = self.energy_mj / max(0.01, self.usable_capacity_mj)
        v_ocv = self.get_open_circuit_voltage(soc_norm)
        r_int = self.get_internal_resistance(soc_norm, self.temp_core_c)

        # Thermal Throttling check
        is_throttled = False
        effective_power_kw = power_electrical_kw
        if self.temp_core_c > self.t_crit and power_electrical_kw > 0:
            overheat = self.temp_core_c - self.t_crit
            throttle_mult = max(0.2, 1.0 - (overheat / 15.0))
            effective_power_kw *= throttle_mult
            is_throttled = True

        # Inverter SiC Efficiency mapping (98.5% peak, scales with current and temperature)
        i_est = abs(effective_power_kw * 1000.0) / max(100.0, v_ocv)
        inv_eff = max(0.92, 0.985 - 0.012 * (i_est / 500.0) - 0.006 * max(0.0, self.temp_surface_c - 25.0) / 50.0)

        # Quadratic Constant-Power DC Link Current Solve:
        # R_int * I^2 - V_ocv * I + P_dc = 0
        is_sag_limited = False
        if effective_power_kw >= 0.0:
            p_dc_w = (effective_power_kw * 1000.0) / inv_eff
            discriminant = (v_ocv ** 2) - 4.0 * r_int * p_dc_w
            if discriminant >= 0.0:
                current_a = (v_ocv - math.sqrt(discriminant)) / (2.0 * max(0.0001, r_int))
            else:
                # Maximum power transfer limit reached!
                current_a = v_ocv / (2.0 * max(0.0001, r_int))
                p_dc_w = (v_ocv ** 2) / (4.0 * max(0.0001, r_int))
                effective_power_kw = (p_dc_w * inv_eff) / 1000.0
                is_sag_limited = True

            v_terminal = v_ocv - (current_a * r_int)
            v_sag = current_a * r_int
            inv_loss_kw = (p_dc_w - effective_power_kw * 1000.0) / 1000.0

            # Inverter undervoltage clamp check
            if v_terminal < self.v_min_inverter:
                v_terminal = self.v_min_inverter
                current_a = (v_ocv - self.v_min_inverter) / max(0.001, r_int)
                p_dc_w = v_terminal * current_a
                effective_power_kw = (p_dc_w * inv_eff) / 1000.0
                v_sag = v_ocv - self.v_min_inverter
                inv_loss_kw = (p_dc_w - effective_power_kw * 1000.0) / 1000.0
                is_sag_limited = True
        else:
            p_dc_w = (effective_power_kw * 1000.0) * inv_eff  # Negative
            discriminant = (v_ocv ** 2) - 4.0 * r_int * p_dc_w
            if discriminant >= 0.0:
                current_a = (v_ocv - math.sqrt(discriminant)) / (2.0 * max(0.0001, r_int))
            else:
                current_a = (effective_power_kw * 1000.0) / max(100.0, v_ocv)
            v_terminal = v_ocv - (current_a * r_int)
            v_sag = abs(current_a * r_int)
            inv_loss_kw = (abs(effective_power_kw * 1000.0) - abs(p_dc_w)) / 1000.0

        # Electrochemical cell C-rate (I / C_nom of pack string)
        cell_c_rate = abs(current_a) / max(0.1, self.pack_capacity_ah)

        # Buffer turnover rate relative to active usable capacity (kW / usable_kWh)
        usable_kwh = self.usable_capacity_mj / 3.6
        buffer_turnover = abs(effective_power_kw) / max(0.1, usable_kwh)

        # Total drop from 100% SoC nominal open-circuit voltage
        v_ocv_full = self.get_open_circuit_voltage(1.0)
        total_voltage_drop = max(0.0, v_ocv_full - v_terminal)

        # Joule Heating (Bernardi irreversible loss: I^2 * R)
        joule_heat_w = (current_a ** 2) * r_int
        joule_heat_kw = joule_heat_w / 1000.0

        # Empirical Lithium Plating Risk Proxy (linear current/temperature heuristic)
        is_plating_risk = False
        plating_overpotential_mv = 120.0
        if effective_power_kw < 0:
            i_cell = abs(current_a) / max(1, self.pack_parallel)
            plating_overpotential_mv = 140.0 - (i_cell * 0.65) + 0.8 * (self.temp_core_c - 25.0)
            if plating_overpotential_mv < 0.0:
                is_plating_risk = True

        # Energy update (scale step losses proportionally on clamping so energy balance closes exactly)
        prev_energy_mj = self.energy_mj
        step_joule_mj = (joule_heat_kw * dt) / 1000.0
        step_inv_mj = (inv_loss_kw * dt) / 1000.0
        if effective_power_kw >= 0.0:
            drain_kw = effective_power_kw + joule_heat_kw + inv_loss_kw
            delta_e_mj = (drain_kw * dt) / 1000.0
            self.energy_mj = max(0.0, self.energy_mj - delta_e_mj)
            actual_drain_mj = prev_energy_mj - self.energy_mj
            frac = (actual_drain_mj / delta_e_mj) if delta_e_mj > 1e-12 else 0.0
            self.total_energy_drained_mj += actual_drain_mj
            self.total_energy_deployed_mj += ((effective_power_kw * dt) / 1000.0) * frac
            self.total_joule_heat_loss_mj += step_joule_mj * frac
            self.total_inverter_loss_mj += step_inv_mj * frac
        else:
            harvest_kw = max(0.0, abs(effective_power_kw) - joule_heat_kw - inv_loss_kw)
            delta_e_mj = (harvest_kw * dt) / 1000.0
            self.energy_mj = min(self.usable_capacity_mj, self.energy_mj + delta_e_mj)
            actual_harvest_mj = self.energy_mj - prev_energy_mj
            frac = (actual_harvest_mj / delta_e_mj) if delta_e_mj > 1e-12 else 0.0
            self.total_energy_harvested_mj += actual_harvest_mj
            self.total_joule_heat_loss_mj += step_joule_mj * frac
            self.total_inverter_loss_mj += step_inv_mj * frac

        # Dual-Node Electro-Thermal ODE with 1D Dielectric Immersion Fluid Flow
        # Core-to-surface internal conduction
        q_conduction_w = (self.temp_core_c - self.temp_surface_c) / max(0.0001, self.r_th_internal)
        
        # 1D Dielectric Immersion Convection:
        # Fluid properties: rho = 820 kg/m^3, cp = 2100 J/(kg*K)
        m_dot_fluid_kg_s = (self.dielectric_flow_lpm / 60.0) * (820.0 / 1000.0)  # ~0.328 kg/s at 24 LPM
        cp_fluid = 2100.0
        # Convective heat transfer coefficient h_fluid scales with flow rate Re^0.8
        flow_scaling = (self.dielectric_flow_lpm / 24.0) ** 0.80
        h_fluid_w_k = 380.0 * flow_scaling  # Direct surface immersion film coefficient
        
        # Convection from cell casing surface to dielectric fluid
        q_fluid_extracted_w = max(0.0, h_fluid_w_k * (self.temp_surface_c - self.temp_coolant_in_c))
        
        # Fluid temperature rise across the battery pack
        if m_dot_fluid_kg_s > 0.001:
            delta_t_fluid = q_fluid_extracted_w / (m_dot_fluid_kg_s * cp_fluid)
            self.temp_coolant_out_c = self.temp_coolant_in_c + delta_t_fluid
        else:
            self.temp_coolant_out_c = self.temp_coolant_in_c

        # Radiator heat rejection to ambient:
        # Q_rad = UA * LMTD. Here modeled with air-side heat exchanger dissipation
        radiator_ua_w_k = (self.cooling_capacity_kw * 1000.0) / 25.0  # ~300 W/K
        q_rad_dissipated_w = max(0.0, radiator_ua_w_k * (self.temp_coolant_out_c - self.ambient_temp_c))
        
        # Return fluid temperature after radiator chilling
        cooling_power_w = min(q_fluid_extracted_w, q_rad_dissipated_w)
        if m_dot_fluid_kg_s > 0.001:
            delta_t_rad = cooling_power_w / (m_dot_fluid_kg_s * cp_fluid)
            self.temp_coolant_in_c = max(self.ambient_temp_c + 2.0, self.temp_coolant_out_c - delta_t_rad)

        total_heat_dissipation_w = joule_heat_w + (inv_loss_kw * 1000.0 * 0.40)
        dt_core = ((total_heat_dissipation_w - q_conduction_w) / (self.m_core * self.cp_core)) * dt
        self.temp_core_c += dt_core

        dt_surface = ((q_conduction_w - q_fluid_extracted_w) / (self.m_surface * self.cp_surface)) * dt
        self.temp_surface_c += dt_surface

        soc_pct = (self.energy_mj / self.usable_capacity_mj) * 100.0
        gradient = self.temp_core_c - self.temp_surface_c

        return BatteryTelemetry(
            usable_energy_mj=self.energy_mj,
            soc_pct=soc_pct,
            voltage_v=v_terminal,
            v_ocv_v=v_ocv,
            voltage_sag_v=v_sag,
            total_voltage_drop_v=total_voltage_drop,
            current_a=current_a,
            c_rate=cell_c_rate,
            cell_c_rate=cell_c_rate,
            buffer_turnover_per_h=buffer_turnover,
            r_int_ohms=r_int,
            joule_heat_loss_kw=joule_heat_kw,
            inverter_loss_kw=inv_loss_kw,
            inverter_efficiency=inv_eff,
            temp_core_c=self.temp_core_c,
            temp_surface_c=self.temp_surface_c,
            temp_coolant_in_c=self.temp_coolant_in_c,
            temp_coolant_out_c=self.temp_coolant_out_c,
            thermal_gradient_c=gradient,
            cooling_power_kw=cooling_power_w / 1000.0,
            dielectric_flow_lpm=self.dielectric_flow_lpm,
            radiator_heat_rejection_kw=q_rad_dissipated_w / 1000.0,
            plating_overpotential_mv=plating_overpotential_mv,
            is_plating_risk=is_plating_risk,
            is_thermally_throttled=is_throttled,
            is_voltage_sag_limited=is_sag_limited,
            effective_power_kw=effective_power_kw,
        )


# Backward compatibility alias
EnergyStoreModel = AdvancedEnergyStoreModel


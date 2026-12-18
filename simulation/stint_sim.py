"""
Grand Prix Multi-Lap Stint & Degradation Simulation Engine for Formula 1 2026.
Incorporates an Empirical Quadratic Tire Wear & AR(1) Pace Model with Rear-Axle BBW Coupling:
- Quadratic degradation: delta_T_tire = alpha + beta * lap + gamma * lap^2
- Rear-Axle Brake-by-Wire Regen Coupling: Heavy rear MGU-K regen (-350 kW, ~3,100 Nm)
  substantially elevates rear tire surface slip heat, accelerating the thermal cliff gamma.
- AR(1) autocorrelated lap-to-lap stochastic noise: epsilon_t = rho * epsilon_{t-1} + sigma * sqrt(1 - rho^2) * N(0, 1)
- Fuel burn-off mass correction: 1.75 kg/lap from ~868 kg to 768 kg minimum mass
- Dual-node battery thermal heat soak accumulation across stint laps
"""

import math
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Dict, Optional
from simulation.lap_sim import LapSimulator, SimulationResult
from simulation.energy_strategy import StrategyMode
from tracks.track import Circuit


@dataclass
class TireCompoundParams:
    name: str
    alpha: float        # Base compound pace delta (s/lap relative to Medium)
    beta: float         # Linear tread wear rate (s/lap)
    gamma_base: float   # Base quadratic thermal cliff rate (s/lap^2)
    cliff_lap: int      # Baseline thermal cliff onset lap
    sigma: float        # Lap-to-lap noise standard deviation (s)
    rho: float          # AR(1) autocorrelation factor (0.65 - 0.85)


COMPOUND_SPECS: Dict[str, TireCompoundParams] = {
    "SOFT": TireCompoundParams(
        name="SOFT",
        alpha=-0.65,
        beta=0.048,
        gamma_base=0.0036,
        cliff_lap=15,
        sigma=0.18,
        rho=0.72,
    ),
    "MEDIUM": TireCompoundParams(
        name="MEDIUM",
        alpha=0.00,
        beta=0.032,
        gamma_base=0.0016,
        cliff_lap=24,
        sigma=0.15,
        rho=0.75,
    ),
    "HARD": TireCompoundParams(
        name="HARD",
        alpha=0.48,
        beta=0.020,
        gamma_base=0.0007,
        cliff_lap=36,
        sigma=0.14,
        rho=0.78,
    ),
}

# Empirical linear degradation priors (s/lap of wear) anchored to 2023-2025
# hierarchical Bayesian fits across 18 races (Soft 0.058, Medium 0.049, Hard 0.037).
# Fresh compound pace offset (alpha) is NOT uniquely identified by race lap times
# alone and should be swept via alpha_override / soft_adv rather than treated as fixed.
EMPIRICAL_LINEAR_SLOPES: Dict[str, float] = {
    "SOFT": 0.058,
    "MEDIUM": 0.049,
    "HARD": 0.037,
}

# Circuit-level wear severity multipliers (1.0 = championship median)
CIRCUIT_WEAR_MULTIPLIERS: Dict[str, float] = {
    "bahrain": 1.25,
    "barcelona": 1.28,
    "suzuka": 1.18,
    "silverstone": 1.15,
    "lusail": 1.22,
    "cota": 1.10,
    "spa": 1.05,
    "hungaroring": 1.08,
    "zandvoort": 1.12,
    "interlagos": 1.06,
    "melbourne": 0.95,
    "shanghai": 1.04,
    "miami": 0.96,
    "imola": 0.92,
    "monza": 0.85,
    "redbullring": 0.98,
    "montreal": 0.88,
    "baku": 0.84,
    "jeddah": 0.86,
    "lasvegas": 0.88,
    "singapore": 0.94,
    "mexico": 0.90,
    "yasmarina": 0.96,
    "monaco": 0.72,
}


def resolve_compound_params(
    compound_name: str,
    circuit_key: Optional[str] = None,
    alpha_override: Optional[float] = None,
    deg_scale: float = 1.0,
    use_empirical_beta: bool = False,
) -> TireCompoundParams:
    """
    Resolve compound parameters with optional circuit wear multiplier, empirical
    linear slope prior, degradation scale factor, and explicit alpha override.
    """
    base = COMPOUND_SPECS.get(compound_name.upper(), COMPOUND_SPECS["MEDIUM"])
    beta = EMPIRICAL_LINEAR_SLOPES[base.name] if use_empirical_beta else base.beta
    circuit_mult = CIRCUIT_WEAR_MULTIPLIERS.get(circuit_key.lower(), 1.0) if circuit_key else 1.0
    scale = max(0.0, float(deg_scale)) * circuit_mult
    alpha = base.alpha if alpha_override is None else float(alpha_override)
    return TireCompoundParams(
        name=base.name,
        alpha=alpha,
        beta=beta * scale,
        gamma_base=base.gamma_base * scale,
        cliff_lap=base.cliff_lap,
        sigma=base.sigma,
        rho=base.rho,
    )


@dataclass
class StintLapSummary:
    lap_number: int
    lap_time_s: float
    base_flying_lap_s: float
    tire_deg_delta_s: float
    fuel_effect_delta_s: float
    stochastic_noise_s: float
    vehicle_mass_kg: float
    fuel_remaining_kg: float
    battery_core_temp_c: float
    battery_surface_temp_c: float
    rear_regen_torque_nm: float
    effective_gamma: float
    compound: str
    top_speed_kmh: float = 0.0


@dataclass
class StintSimulationResult:
    circuit_name: str
    compound: str
    num_laps: int
    total_stint_time_s: float
    average_lap_time_s: float
    cliff_lap_observed: Optional[int]
    lap_summaries: List[StintLapSummary]
    stint_df: pd.DataFrame


class StintSimulator:
    def __init__(self, lap_sim: Optional[LapSimulator] = None):
        self.lap_sim = lap_sim if lap_sim is not None else LapSimulator()

    def run_stint(
        self,
        circuit: Circuit,
        num_laps: int = 20,
        compound_name: str = "MEDIUM",
        starting_fuel_kg: float = 85.0,
        fuel_burn_per_lap_kg: float = 1.75,
        initial_battery_temp_c: float = 45.0,
        strategy_mode: StrategyMode = StrategyMode.TACTICAL_MANAGED,
        rear_regen_scale: float = 1.0,
        random_seed: Optional[int] = 42,
        circuit_key: Optional[str] = None,
        alpha_override: Optional[float] = None,
        deg_scale: float = 1.0,
        use_empirical_beta: bool = False,
    ) -> StintSimulationResult:
        """
        Simulates a continuous multi-lap Grand Prix stint with fuel burn-off,
        empirical quadratic tire wear, AR(1) noise, and rear BBW regen thermal coupling.
        """
        if num_laps <= 0:
            raise ValueError(f"num_laps must be >= 1, got {num_laps}")

        rng = np.random.default_rng(random_seed)

        compound = resolve_compound_params(
            compound_name,
            circuit_key=circuit_key,
            alpha_override=alpha_override,
            deg_scale=deg_scale,
            use_empirical_beta=use_empirical_beta,
        )
        reg_spec = getattr(self.lap_sim.vehicle, "reg_spec", None)
        pack_cap_mj = reg_spec.es_usable_capacity_mj if reg_spec is not None else 4.0

        current_fuel = starting_fuel_kg
        current_battery_temp = initial_battery_temp_c
        current_battery_energy = pack_cap_mj
        base_car_mass = 768.0

        # Baseline single flying lap to establish track mechanical reference (empty fuel mass)
        base_res = self.lap_sim.run_simulation(
            circuit,
            strategy_mode=strategy_mode,
            initial_battery_energy_mj=pack_cap_mj,
            initial_battery_temp_c=45.0,
            vehicle_mass_kg=base_car_mass,
        )
        base_lap_s = base_res.lap_time_s
        mean_rear_regen_nm = float(np.mean(base_res.telemetry_df["rear_regen_torque_nm"].values)) * rear_regen_scale

        # Rear Brake-by-Wire Regen Coupling:
        # Drawing -350 kW regen from the rear tires induces high longitudinal slip heating,
        # which increases the quadratic blister cliff parameter gamma.
        regen_penalty = 1.0 + 0.42 * (mean_rear_regen_nm / 1000.0)
        effective_gamma = compound.gamma_base * regen_penalty

        orig_mass = self.lap_sim.vehicle.mass_kg
        summaries: List[StintLapSummary] = []
        total_time = 0.0
        ar1_noise = 0.0
        cliff_observed = None

        try:
            for lap in range(1, num_laps + 1):
                current_mass = base_car_mass + current_fuel

                # Run actual physics lap simulation with current fuel mass, carried-over battery SoC & temp
                lap_res = self.lap_sim.run_simulation(
                    circuit,
                    strategy_mode=strategy_mode,
                    initial_battery_energy_mj=current_battery_energy,
                    initial_battery_temp_c=current_battery_temp,
                    vehicle_mass_kg=current_mass,
                    periodic_speed=True,
                )

                # Fuel effect relative to empty-tank baseline (for telemetry breakdown)
                fuel_delta = lap_res.lap_time_s - base_lap_s

                # Empirical Quadratic Tire Degradation:
                # delta_T = alpha + beta * lap + gamma * lap^2
                tire_delta = compound.alpha + compound.beta * lap + effective_gamma * (lap ** 2)

                if (lap >= compound.cliff_lap or tire_delta > 1.50) and cliff_observed is None:
                    cliff_observed = lap

                # AR(1) Autocorrelated Noise Process
                raw_innov = rng.normal(0.0, 1.0)
                noise_sigma = compound.sigma * math.sqrt(max(0.01, 1.0 - compound.rho ** 2))
                ar1_noise = compound.rho * ar1_noise + noise_sigma * raw_innov

                net_lap_time = lap_res.lap_time_s + tire_delta + ar1_noise
                lap_top_speed = lap_res.top_speed_kmh

                # Carry over battery energy and core thermal state to next lap
                current_battery_energy = max(0.0, min(pack_cap_mj, lap_res.final_battery_energy_mj))
                next_core_temp = (
                    lap_res.final_core_temp_c
                    if lap_res.final_core_temp_c is not None
                    else lap_res.final_battery_temp_c
                )
                current_battery_temp = min(76.5, max(next_core_temp, current_battery_temp + 0.15))
                current_fuel = max(0.0, current_fuel - fuel_burn_per_lap_kg)
                total_time += net_lap_time

                summaries.append(
                    StintLapSummary(
                        lap_number=lap,
                        lap_time_s=round(net_lap_time, 3),
                        base_flying_lap_s=round(base_lap_s, 3),
                        tire_deg_delta_s=round(tire_delta, 3),
                        fuel_effect_delta_s=round(fuel_delta, 3),
                        stochastic_noise_s=round(ar1_noise, 3),
                        vehicle_mass_kg=round(current_mass, 1),
                        fuel_remaining_kg=round(current_fuel, 1),
                        battery_core_temp_c=round(lap_res.peak_core_temp_c, 1),
                        battery_surface_temp_c=round(lap_res.final_battery_temp_c, 1),
                        rear_regen_torque_nm=round(mean_rear_regen_nm, 1),
                        effective_gamma=round(effective_gamma, 6),
                        compound=compound.name,
                        top_speed_kmh=round(lap_top_speed, 1),
                    )
                )
        finally:
            self.lap_sim.vehicle.mass_kg = orig_mass

        df = pd.DataFrame([s.__dict__ for s in summaries])
        return StintSimulationResult(
            circuit_name=circuit.name,
            compound=compound.name,
            num_laps=num_laps,
            total_stint_time_s=round(total_time, 3),
            average_lap_time_s=round(total_time / num_laps, 3),
            cliff_lap_observed=cliff_observed,
            lap_summaries=summaries,
            stint_df=df,
        )

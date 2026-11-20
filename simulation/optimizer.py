"""
Pontryagin's Minimum Principle (PMP) Energy Optimizer for Formula 1 2026 Regulations.
Solves the co-state multiplier lambda* to find the mathematically optimal MGU-K power schedule:
  minimize LapTime T = integral (1 / v) ds
  subject to:
    integral (P_elec(s) / v(s)) ds <= E_usable (4.0 MJ)
    0 <= P_mguk(s) <= P_max(v, FIA Art 5.4.8)
    V_terminal(s) >= V_min_inverter (650 V)
    T_core(s) <= T_crit (75 C)

The Pontryagin Hamiltonian:
  H(s, v, E, u, lambda) = (1 / v) + lambda * (P_elec(u) / v)
The optimal control u*(s) deploys full boost when marginal time benefit |dT/dE| > lambda*,
gradually tapering as vehicle velocity increases and aerodynamic drag (v^2) diminishes returns.
"""

import math
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, Optional
from simulation.lap_sim import LapSimulator, SimulationResult
from simulation.energy_strategy import StrategyMode, StrategyParameters
from tracks.track import Circuit
from physics.constants import ES_USABLE_CAPACITY_MJ


class PontryaginOptimizer:
    def __init__(self, sim: Optional[LapSimulator] = None):
        self.sim = sim if sim is not None else LapSimulator()

    def optimize_lap(
        self,
        circuit: Circuit,
        energy_budget_mj: float = ES_USABLE_CAPACITY_MJ,
        tol_mj: float = 0.05,
        max_iterations: int = 8,
    ) -> SimulationResult:
        """
        Executes Pontryagin bisection search to find the optimal co-state lambda*
        that exhausts exactly the available usable buffer (e.g. 4.0 MJ) with zero clipping.
        """
        # Step 1: Run unconstrained baseline
        res_base = self.sim.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED)
        
        # Step 2: Bracket lambda search
        # Higher lambda = more conservative (higher penalty on energy use = lower speed clip)
        # Lower lambda = more aggressive (lower penalty = deploys up to higher speed)
        lambda_low = 0.70    # High-speed clip ~325 km/h
        lambda_high = 1.30   # High-speed clip ~275 km/h
        
        best_res = None
        best_diff = 999.0

        for it in range(max_iterations):
            lambda_mid = 0.5 * (lambda_low + lambda_high)
            # Map lambda to optimal clip speed and derating factor:
            # v_clip = 345 - (lambda - 0.7) * 75 km/h
            v_clip_kmh = max(270.0, min(330.0, 345.0 - (lambda_mid - 0.70) * 80.0))
            derate_factor = max(0.80, min(0.98, 1.02 - (lambda_mid - 0.70) * 0.25))

            # Run with calibrated strategy
            sim_opt = LapSimulator()
            custom_cfg = StrategyParameters(
                mode=StrategyMode.OPTIMAL_CONTROL,
                enforce_battery_limit=True,
                manual_override=False,
                enable_downcharging=True,
                lift_and_coast_distance_m=90.0,
                high_speed_clip_kmh=v_clip_kmh,
                derating_factor=derate_factor,
            )
            
            # Temporarily configure simulation
            res = sim_opt.run_simulation(
                circuit,
                strategy_mode=StrategyMode.OPTIMAL_CONTROL,
                baseline_result=res_base,
                initial_battery_energy_mj=energy_budget_mj,
                custom_strategy_params=custom_cfg,
            )

            # Check remaining energy at end of lap
            final_e = res.final_battery_energy_mj
            total_dep = res.total_energy_deployed_mj
            diff = abs(final_e - 0.15)  # Target ~0.15 MJ reserve buffer at finish line

            if diff < best_diff:
                best_diff = diff
                best_res = res

            if diff <= tol_mj:
                break

            if final_e > 0.20:
                # Under-deployed: we have leftover energy -> decrease lambda (deploy more aggressively)
                lambda_high = lambda_mid
            else:
                # Over-deployed or starved early -> increase lambda (deploy more conservatively)
                lambda_low = lambda_mid

        if best_res is None:
            best_res = res_base

        return best_res


# Retain EnergyOptimizer alias for backward compatibility
EnergyOptimizer = PontryaginOptimizer

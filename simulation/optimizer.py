"""
Spatial Pontryagin's Minimum Principle (PMP) Energy Optimizer for Formula 1 2026 Regulations.
Solves the co-state multiplier lambda* over the spatial grid s_0..s_{N-1} to find the
energy-optimal MGU-K power schedule P*(s):
  minimize LapTime T = integral (1 / v(s)) ds
  subject to:
    0 <= P_mguk(s) <= P_max(v, FIA Art 5.4.8)
    0 <= E(s) <= E_usable (4.0 MJ)
    E(L) >= E_target (charge-sustaining or end-of-lap reserve)

Switching Law:
  At each spatial node s_i, the marginal lap-time sensitivity to electrical energy scales
  inversely with v(s_i)^3 (low-speed corner exits yield maximum dT/dE, while high-speed
  aerodynamic drag v^2 diminishes returns). The PMP solver bisects the co-state lambda*
  so that MGU-K deploys where sensitivity psi(s_i) > lambda* and tapers smoothly on
  the singular boundary.
"""

import numpy as np
from typing import Optional
from simulation.lap_sim import LapSimulator, SimulationResult
from simulation.energy_strategy import StrategyMode, StrategyParameters
from tracks.track import Circuit
from physics.constants import (
    ES_USABLE_CAPACITY_MJ,
    MGUK_MAX_POWER_KW,
    MGUK_EFFICIENCY_BOOST,
    DRIVELINE_EFFICIENCY,
    get_regulation_spec,
)


class PontryaginOptimizer:
    def __init__(self, sim: Optional[LapSimulator] = None):
        self.sim = sim if sim is not None else LapSimulator()

    def _compute_switching_schedule(
        self,
        v_ref_ms: np.ndarray,
        lambda_val: float,
        transition_width: float = 0.08,
    ) -> np.ndarray:
        """
        Computes the spatial MGU-K power schedule P*(s) in kW from the PMP switching
        function psi(v) = (v_ref_scale / v)^3 normalized to [0, 1] at 100..350 km/h.
        """
        v_safe = np.maximum(15.0, v_ref_ms)
        # Normalized marginal time-benefit sensitivity psi(v) proportional to 1 / v^3
        # Reference speed 75 m/s (270 km/h) -> psi = 1.0
        eta = MGUK_EFFICIENCY_BOOST * DRIVELINE_EFFICIENCY
        psi = eta * ((75.0 / v_safe) ** 3)

        # Smooth bang-singular transition around lambda_val to avoid step chattering
        u_frac = np.clip((psi - lambda_val) / max(1e-4, transition_width) + 0.5, 0.0, 1.0)
        reg_spec = getattr(self.sim.vehicle, "reg_spec", get_regulation_spec(2026))
        return u_frac * reg_spec.mguk_max_deploy_kw

    def optimize_lap(
        self,
        circuit: Circuit,
        energy_budget_mj: Optional[float] = None,
        tol_mj: float = 0.05,
        max_iterations: int = 12,
        charge_sustaining: bool = False,
    ) -> SimulationResult:
        """
        Executes spatial PMP co-state bisection over lambda* to allocate MGU-K power P*(s)
        across the circuit while hitting the target end-of-lap energy budget.
        """
        reg_spec = getattr(self.sim.vehicle, "reg_spec", get_regulation_spec(2026))
        if energy_budget_mj is None:
            energy_budget_mj = reg_spec.es_usable_capacity_mj
        res_base = self.sim.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED)
        v_ref = res_base.telemetry_df["speed_ms"].values.copy()

        target_e = energy_budget_mj if charge_sustaining else 0.15
        lambda_low = 0.05   # Very aggressive deployment
        lambda_high = 4.00  # Very conservative deployment

        best_res = None
        best_diff = 999.0

        cfg = StrategyParameters(
            mode=StrategyMode.OPTIMAL_CONTROL,
            enforce_battery_limit=True,
            manual_override=False,
            enable_downcharging=True,
            lift_and_coast_distance_m=60.0,
            high_speed_clip_kmh=355.0,
            derating_factor=1.0,
        )

        for _ in range(max_iterations):
            lambda_mid = 0.5 * (lambda_low + lambda_high)
            schedule_kw = self._compute_switching_schedule(v_ref, lambda_mid)

            res = self.sim.run_simulation(
                circuit,
                strategy_mode=StrategyMode.OPTIMAL_CONTROL,
                baseline_result=res_base,
                initial_battery_energy_mj=energy_budget_mj,
                custom_strategy_params=cfg,
                charge_sustaining=charge_sustaining,
                mguk_power_schedule_kw=schedule_kw,
            )

            # Update reference velocity for next PMP iteration
            v_ref = res.telemetry_df["speed_ms"].values.copy()
            final_e = res.final_battery_energy_mj
            diff = abs(final_e - target_e)

            if diff < best_diff:
                best_diff = diff
                best_res = res

            if diff <= tol_mj:
                break

            if final_e > target_e:
                # Leftover energy -> lower lambda (deploy more aggressively)
                lambda_high = lambda_mid
            else:
                # Over-depleted -> raise lambda (deploy more conservatively)
                lambda_low = lambda_mid

        return best_res if best_res is not None else res_base


# Backward compatibility aliases
ClipSpeedCalibrator = PontryaginOptimizer
EnergyOptimizer = PontryaginOptimizer

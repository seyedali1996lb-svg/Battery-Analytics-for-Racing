"""
Probabilistic Common-Random-Numbers (CRN) Multi-Stint Pit & Energy Strategy Simulator.

Evaluates every candidate pit strategy on the SAME random draws (degradation,
fresh compound pace offset, pit-stop loss, and SC/VSC neutralizations) so
strategy rankings and regret metrics are not blurred by Monte Carlo variance.

Key design principles:
* Fresh compound pace advantage (soft vs. hard) is NOT identified by race lap
  times alone; it is treated as an explicit assumption and swept in 1D/2D grids.
* Supports both empirical linear wear and 2026 rear-BBW quadratic cliff terms.
"""
from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
import numpy as np
import pandas as pd

from simulation.race_priors import CircuitRacePriors, get_circuit_priors
from simulation.stint_sim import CIRCUIT_WEAR_MULTIPLIERS, COMPOUND_SPECS, EMPIRICAL_LINEAR_SLOPES

COMPOUNDS = ("SOFT", "MEDIUM", "HARD")
COMP_INDEX = {c: i for i, c in enumerate(COMPOUNDS)}
COMP_SHORT = {"SOFT": "S", "MEDIUM": "M", "HARD": "H"}

Strategy = Tuple[Tuple[str, int], ...]


@dataclass(frozen=True)
class StrategyAssumptions:
    """Explicit unidentifiable or operational assumptions for strategy sweeps."""
    soft_adv: Tuple[float, float] = (0.3, 0.7)     # Fresh soft advantage over fresh hard (s/lap)
    medium_adv: Tuple[float, float] = (0.1, 0.4)   # Fresh medium advantage over fresh hard (s/lap)
    sc_pit_factor: float = 0.50                    # Pit loss multiplier under Safety Car
    vsc_pit_factor: float = 0.65                   # Pit loss multiplier under VSC
    sc_wear: float = 0.30                          # Tyre wear accrued per SC lap
    vsc_wear: float = 0.50                         # Tyre wear accrued per VSC lap


@dataclass(frozen=True)
class NeutralizationDraw:
    """Boolean masks (n_draws, total_laps) of Safety Car and VSC laps."""
    sc_laps: np.ndarray
    vsc_laps: np.ndarray


def describe_strategy(strategy: Strategy) -> str:
    """Format strategy tuple as e.g. 'M(24)-H(33)'."""
    return "-".join(f"{COMP_SHORT[c]}({n})" for c, n in strategy)


def sample_degradation_draws(
    n_draws: int,
    rng: np.random.Generator,
    circuit_key: Optional[str] = None,
    cv: float = 0.18,
) -> np.ndarray:
    """
    Sample (n_draws, 3) linear wear rates [SOFT, MEDIUM, HARD] in s/lap
    from log-normal priors anchored to empirical 2023-2025 slopes and circuit severity.
    """
    mult = CIRCUIT_WEAR_MULTIPLIERS.get(circuit_key.lower(), 1.0) if circuit_key else 1.0
    means = np.array([EMPIRICAL_LINEAR_SLOPES[c] * mult for c in COMPOUNDS], dtype=float)
    sigma_log = np.sqrt(np.log(1.0 + cv ** 2))
    mu_log = np.log(means) - 0.5 * sigma_log ** 2
    # Common race-level factor + compound-specific noise preserves Soft >= Medium >= Hard ordering
    race_z = rng.normal(0.0, 0.7 * sigma_log, size=(n_draws, 1))
    comp_z = rng.normal(0.0, 0.7 * sigma_log, size=(n_draws, 3))
    return np.exp(mu_log[None, :] + race_z + comp_z)


def sample_offsets(
    n_draws: int,
    rng: np.random.Generator,
    assumptions: StrategyAssumptions,
) -> np.ndarray:
    """Sample (n_draws, 3) fresh compound pace offsets [soft, medium, hard=0.0]."""
    soft = rng.uniform(assumptions.soft_adv[0], assumptions.soft_adv[1], size=n_draws)
    med = rng.uniform(assumptions.medium_adv[0], assumptions.medium_adv[1], size=n_draws)
    # Enforce monotonic fresh pace: soft <= medium <= hard (0.0)
    med = np.minimum(med, soft)
    return np.column_stack([-soft, -med, np.zeros(n_draws, dtype=float)])


def sample_pit_losses(
    n_draws: int,
    rng: np.random.Generator,
    priors: CircuitRacePriors,
) -> np.ndarray:
    """Sample (n_draws,) green-flag pit-stop losses clipped to positive values."""
    draws = rng.normal(priors.pit_loss_median_s, priors.pit_loss_sd_s, size=n_draws)
    return np.clip(draws, 10.0, 45.0)


def sample_neutralizations(
    n_draws: int,
    total_laps: int,
    rng: np.random.Generator,
    priors: CircuitRacePriors,
) -> NeutralizationDraw:
    """Sample Poisson SC and VSC periods per draw and place them on race laps."""
    sc_mask = np.zeros((n_draws, total_laps), dtype=bool)
    vsc_mask = np.zeros((n_draws, total_laps), dtype=bool)

    sc_len = max(1, int(round(priors.sc_mean_laps)))
    vsc_len = max(1, int(round(priors.vsc_mean_laps)))

    sc_counts = rng.poisson(priors.sc_rate_per_race, size=n_draws)
    vsc_counts = rng.poisson(priors.vsc_rate_per_race, size=n_draws)

    for i in range(n_draws):
        for _ in range(int(sc_counts[i])):
            if total_laps > sc_len + 2:
                start = int(rng.integers(1, total_laps - sc_len))
                sc_mask[i, start : start + sc_len] = True
        for _ in range(int(vsc_counts[i])):
            if total_laps > vsc_len + 2:
                start = int(rng.integers(1, total_laps - vsc_len))
                vsc_mask[i, start : start + vsc_len] = True

    # SC takes precedence over VSC if overlapping
    vsc_mask &= ~sc_mask
    return NeutralizationDraw(sc_laps=sc_mask, vsc_laps=vsc_mask)


def enumerate_strategies(
    total_laps: int,
    max_stops: int = 2,
    min_stint: int = 8,
    max_stint: Optional[int] = None,
    step: int = 2,
) -> List[Strategy]:
    """
    Enumerate legal dry-race strategies (1 to ``max_stops`` stops, >= 2 distinct
    compounds, exact ``total_laps`` sum) on a stint-length grid of ``step`` laps.
    """
    if max_stint is None:
        max_stint = total_laps

    strategies: List[Strategy] = []
    for n_stops in range(1, max_stops + 1):
        n_stints = n_stops + 1
        for comp_seq in itertools.product(COMPOUNDS, repeat=n_stints):
            if len(set(comp_seq)) < 2:
                continue

            # Partition total_laps across n_stints
            def _partitions(rem: int, k: int) -> Iterable[Tuple[int, ...]]:
                if k == 1:
                    if min_stint <= rem <= max_stint:
                        yield (rem,)
                    return
                hi = min(max_stint, rem - min_stint * (k - 1))
                for first in range(min_stint, hi + 1, step):
                    for rest in _partitions(rem - first, k - 1):
                        yield (first,) + rest

            for lens in _partitions(total_laps, n_stints):
                strategies.append(tuple(zip(comp_seq, lens)))

    return strategies


def simulate_strategy_times(
    strategies: Sequence[Strategy],
    total_laps: int,
    deg: np.ndarray,
    offsets: np.ndarray,
    pit_loss: np.ndarray,
    neutral: NeutralizationDraw,
    assumptions: StrategyAssumptions = StrategyAssumptions(),
    quadratic_gamma: Optional[Dict[str, float]] = None,
) -> np.ndarray:
    """
    Vectorized CRN simulation returning (n_strategies, n_draws) relative race times (s).

    Every strategy is evaluated on the exact same (deg, offsets, pit_loss, neutral)
    draws. Optional ``quadratic_gamma`` adds ``gamma[comp] * wear^2`` per green lap
    to reflect 2026 thermal/BBW cliff behavior.
    """
    n_draws = deg.shape[0]
    n_strat = len(strategies)
    times = np.zeros((n_strat, n_draws), dtype=float)

    green = ~(neutral.sc_laps | neutral.vsc_laps)
    wear_step = np.where(
        neutral.sc_laps,
        assumptions.sc_wear,
        np.where(neutral.vsc_laps, assumptions.vsc_wear, 1.0),
    )

    for s_idx, strat in enumerate(strategies):
        total = np.zeros(n_draws, dtype=float)
        lap_cursor = 0
        for stint_idx, (comp, length) in enumerate(strat):
            ci = COMP_INDEX[comp]
            end = lap_cursor + length
            sl = slice(lap_cursor, end)

            # Cumulative tyre wear across the stint
            w_steps = wear_step[:, sl]
            wear = np.cumsum(w_steps, axis=1) - w_steps  # 0-indexed wear on lap 1 of stint
            g_mask = green[:, sl]

            lap_delta = offsets[:, ci : ci + 1] + deg[:, ci : ci + 1] * wear
            if quadratic_gamma is not None:
                gamma = quadratic_gamma.get(comp, 0.0)
                if gamma > 0.0:
                    lap_delta = lap_delta + gamma * (wear ** 2)

            total += np.sum(np.where(g_mask, lap_delta, 0.0), axis=1)

            # Pit stop at end of stint (except final stint)
            if stint_idx < len(strat) - 1:
                pit_lap = end - 1
                factor = np.where(
                    neutral.sc_laps[:, pit_lap],
                    assumptions.sc_pit_factor,
                    np.where(neutral.vsc_laps[:, pit_lap], assumptions.vsc_pit_factor, 1.0),
                )
                total += pit_loss * factor

            lap_cursor = end

        times[s_idx] = total

    return times


def rank_strategies(
    times: np.ndarray,
    strategies: Sequence[Strategy],
    used: Optional[Counter] = None,
) -> pd.DataFrame:
    """Rank strategies by expected regret across CRN draws."""
    best_per_draw = times.min(axis=0, keepdims=True)
    regret = times - best_per_draw
    best_idx = times.argmin(axis=0)
    n_draws = times.shape[1]
    p_best = np.bincount(best_idx, minlength=len(strategies)) / float(n_draws)

    rows = []
    for i, strat in enumerate(strategies):
        rows.append({
            "strategy": describe_strategy(strat),
            "stops": len(strat) - 1,
            "mean_s": float(times[i].mean()),
            "sd_s": float(times[i].std(ddof=1)) if n_draws > 1 else 0.0,
            "regret_mean_s": float(regret[i].mean()),
            "regret_p90_s": float(np.percentile(regret[i], 90)),
            "p_best": float(p_best[i]),
            "used_by": int(used.get(strat, 0)) if used is not None else 0,
        })

    return pd.DataFrame(rows).sort_values("regret_mean_s").reset_index(drop=True)


def sweep_soft_advantage(
    strategies: Sequence[Strategy],
    total_laps: int,
    deg: np.ndarray,
    pit_loss: np.ndarray,
    neutral: NeutralizationDraw,
    advantages: Sequence[float],
    medium_ratio: float = 0.5,
    used: Optional[Counter] = None,
    assumptions: Optional[StrategyAssumptions] = None,
    quadratic_gamma: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Re-rank on the SAME draws across fixed fresh-soft pace advantages."""
    n_draws = deg.shape[0]
    if assumptions is None:
        assumptions = StrategyAssumptions()
    has_soft = np.array([any(c == "SOFT" for c, _ in st) for st in strategies])
    rows = []
    for adv in advantages:
        off = np.tile([-adv, -adv * medium_ratio, 0.0], (n_draws, 1))
        times = simulate_strategy_times(
            strategies, total_laps, deg, off, pit_loss, neutral,
            assumptions=assumptions, quadratic_gamma=quadratic_gamma,
        )
        table = rank_strategies(times, strategies, used=used)
        best = table.iloc[0]
        prob = np.bincount(times.argmin(axis=0), minlength=len(strategies)) / float(n_draws)
        rows.append({
            "soft_adv_s": float(adv),
            "best": best["strategy"],
            "best_stops": int(best["stops"]),
            "best_uses_soft": bool("S" in best["strategy"]),
            "p_best_is_soft_plan": float(prob[has_soft].sum()),
            "regret_p90_s": float(best["regret_p90_s"]),
        })
    return pd.DataFrame(rows)


def sweep_degradation_scale(
    strategies: Sequence[Strategy],
    total_laps: int,
    deg: np.ndarray,
    offsets: np.ndarray,
    pit_loss: np.ndarray,
    neutral: NeutralizationDraw,
    scales: Sequence[float],
    used: Optional[Counter] = None,
    assumptions: Optional[StrategyAssumptions] = None,
    quadratic_gamma: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Scale all degradation draws by ``k`` and re-rank on the SAME CRN draws."""
    if assumptions is None:
        assumptions = StrategyAssumptions()
    rows = []
    for k in scales:
        times = simulate_strategy_times(
            strategies, total_laps, deg * k, offsets, pit_loss, neutral,
            assumptions=assumptions, quadratic_gamma=quadratic_gamma,
        )
        table = rank_strategies(times, strategies, used=used)
        best = table.iloc[0]
        rows.append({
            "deg_scale": float(k),
            "best": best["strategy"],
            "best_stops": int(best["stops"]),
            "regret_mean_s": float(best["regret_mean_s"]),
            "p_best": float(best["p_best"]),
        })
    return pd.DataFrame(rows)


def sweep_grid(
    strategies: Sequence[Strategy],
    total_laps: int,
    deg: np.ndarray,
    pit_loss: np.ndarray,
    neutral: NeutralizationDraw,
    advantages: Sequence[float],
    scales: Sequence[float],
    medium_ratio: float = 0.5,
    assumptions: Optional[StrategyAssumptions] = None,
    quadratic_gamma: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """2D sensitivity grid over (soft_advantage, degradation_scale) on the SAME draws."""
    n_draws = deg.shape[0]
    if assumptions is None:
        assumptions = StrategyAssumptions()
    rows = []
    for adv in advantages:
        off = np.tile([-adv, -adv * medium_ratio, 0.0], (n_draws, 1))
        for k in scales:
            times = simulate_strategy_times(
                strategies, total_laps, deg * k, off, pit_loss, neutral,
                assumptions=assumptions, quadratic_gamma=quadratic_gamma,
            )
            regret = (times - times.min(axis=0, keepdims=True)).mean(axis=1)
            b = int(regret.argmin())
            rows.append({
                "soft_adv_s": float(adv),
                "deg_scale": float(k),
                "best": describe_strategy(strategies[b]),
                "best_stops": len(strategies[b]) - 1,
                "best_regret_s": float(regret[b]),
            })
    return pd.DataFrame(rows)


def run_circuit_strategy_crn(
    circuit_key: str,
    total_laps: Optional[int] = None,
    n_draws: int = 500,
    max_stops: int = 2,
    min_stint: int = 10,
    step: int = 4,
    use_quadratic_cliff: bool = True,
    seed: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Convenience entrypoint: run a full CRN strategy ranking and 2D sensitivity grid
    for any of the 24 championship circuits using empirical priors.
    """
    priors = get_circuit_priors(circuit_key)
    laps = total_laps if total_laps is not None else priors.typical_race_laps
    rng = np.random.default_rng(seed)
    assumptions = StrategyAssumptions()

    deg = sample_degradation_draws(n_draws, rng, circuit_key=circuit_key)
    offsets = sample_offsets(n_draws, rng, assumptions)
    pit_loss = sample_pit_losses(n_draws, rng, priors)
    neutral = sample_neutralizations(n_draws, laps, rng, priors)

    strategies = enumerate_strategies(laps, max_stops=max_stops, min_stint=min_stint, step=step)
    quad = {c: COMPOUND_SPECS[c].gamma_base for c in COMPOUNDS} if use_quadratic_cliff else None
    times = simulate_strategy_times(
        strategies, laps, deg, offsets, pit_loss, neutral, assumptions=assumptions, quadratic_gamma=quad
    )
    ranking = rank_strategies(times, strategies)
    grid = sweep_grid(
        strategies,
        laps,
        deg,
        pit_loss,
        neutral,
        advantages=[0.2, 0.4, 0.6],
        scales=[0.75, 1.0, 1.25],
        assumptions=assumptions,
        quadratic_gamma=quad,
    )
    return ranking, grid

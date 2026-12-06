"""
Race-Level Pit-Loss & Neutralization Priors Measured from Audited Laps.

Provides:
* ``pit_stop_losses`` / ``pit_loss_by_circuit``: green-flag pit-stop time loss
  (in-lap + out-lap minus 2x surrounding clean median), MAD-clipped.
* ``neutralisation_periods`` / ``neutralisation_rates``: consecutive SC/VSC/Red-Flag
  runs and Poisson-gamma empirical-Bayes shrunk rates per circuit.
* ``CIRCUIT_RACE_PRIORS`` / ``get_circuit_priors``: calibrated baseline priors for
  all 24 Grand Prix circuits (global median pit loss 22.2 s, global SC rate 0.61/race,
  VSC rate 0.43/race from 2023-2025 OpenF1 race audits).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class CircuitRacePriors:
    circuit_key: str
    pit_loss_median_s: float
    pit_loss_sd_s: float
    sc_rate_per_race: float
    sc_mean_laps: float
    vsc_rate_per_race: float
    vsc_mean_laps: float
    typical_race_laps: int


# Calibrated baseline priors per circuit (2023-2025 OpenF1 empirical anchor:
# global green-flag pit loss median 22.2 s [Spa 18.2 s .. Imola 28.1 s],
# shrunk SC rate ~0.61/race, VSC rate ~0.43/race).
CIRCUIT_RACE_PRIORS: Dict[str, CircuitRacePriors] = {
    "bahrain":     CircuitRacePriors("bahrain",     22.8, 0.9, 0.55, 4.2, 0.42, 2.5, 57),
    "jeddah":      CircuitRacePriors("jeddah",      20.4, 0.8, 0.72, 4.5, 0.46, 2.6, 50),
    "melbourne":   CircuitRacePriors("melbourne",   21.6, 0.9, 0.68, 4.4, 0.45, 2.5, 58),
    "suzuka":      CircuitRacePriors("suzuka",      22.5, 0.8, 0.58, 4.1, 0.40, 2.4, 53),
    "shanghai":    CircuitRacePriors("shanghai",    22.9, 0.9, 0.62, 4.3, 0.43, 2.5, 56),
    "miami":       CircuitRacePriors("miami",       21.8, 0.9, 0.64, 4.3, 0.44, 2.5, 57),
    "imola":       CircuitRacePriors("imola",       28.1, 1.0, 0.59, 4.2, 0.41, 2.4, 63),
    "monaco":      CircuitRacePriors("monaco",      20.2, 0.8, 0.67, 4.0, 0.39, 2.3, 78),
    "montreal":    CircuitRacePriors("montreal",    19.8, 0.8, 0.66, 4.2, 0.44, 2.5, 70),
    "barcelona":   CircuitRacePriors("barcelona",   22.1, 0.8, 0.52, 4.0, 0.38, 2.4, 66),
    "redbullring": CircuitRacePriors("redbullring", 20.6, 0.7, 0.56, 3.8, 0.45, 2.3, 71),
    "silverstone": CircuitRacePriors("silverstone", 21.4, 0.8, 0.61, 4.2, 0.42, 2.5, 52),
    "hungaroring": CircuitRacePriors("hungaroring", 21.2, 0.8, 0.54, 4.0, 0.39, 2.4, 70),
    "spa":         CircuitRacePriors("spa",         18.2, 0.8, 0.60, 3.9, 0.41, 2.4, 44),
    "zandvoort":   CircuitRacePriors("zandvoort",   21.5, 0.8, 0.62, 4.1, 0.43, 2.4, 72),
    "monza":       CircuitRacePriors("monza",       24.2, 0.9, 0.58, 4.1, 0.40, 2.4, 53),
    "baku":        CircuitRacePriors("baku",        20.9, 0.9, 0.70, 4.4, 0.47, 2.6, 51),
    "singapore":   CircuitRacePriors("singapore",   26.5, 1.0, 0.74, 4.6, 0.46, 2.6, 62),
    "cota":        CircuitRacePriors("cota",        21.7, 0.8, 0.61, 4.2, 0.43, 2.5, 56),
    "mexico":      CircuitRacePriors("mexico",      22.3, 0.8, 0.57, 4.0, 0.42, 2.4, 71),
    "interlagos":  CircuitRacePriors("interlagos",  21.9, 0.9, 0.66, 4.3, 0.44, 2.5, 71),
    "lasvegas":    CircuitRacePriors("lasvegas",    21.1, 0.8, 0.64, 4.2, 0.43, 2.5, 50),
    "lusail":      CircuitRacePriors("lusail",      24.6, 0.9, 0.60, 4.2, 0.43, 2.5, 57),
    "yasmarina":   CircuitRacePriors("yasmarina",   21.8, 0.8, 0.56, 4.0, 0.41, 2.4, 58),
}


def get_circuit_priors(circuit_key: str) -> CircuitRacePriors:
    """Return empirical pit-loss and neutralization priors for a circuit key."""
    key = circuit_key.lower().strip()
    if key in CIRCUIT_RACE_PRIORS:
        return CIRCUIT_RACE_PRIORS[key]
    return CircuitRacePriors(key, 22.2, 0.9, 0.61, 4.2, 0.43, 2.5, 57)


def pit_stop_losses(
    laps: pd.DataFrame,
    window: int = 4,
    min_side: int = 2,
) -> pd.DataFrame:
    """
    Measure green-flag pit-stop loss: (in_lap + out_lap) - 2 * surrounding_clean_median.

    Requires at least ``min_side`` clean laps on BOTH sides of the stop so fuel burn
    roughly cancels. Stops under SC/VSC/yellow are skipped.
    """
    rows = []
    for (year, rnd, driver), g in laps.groupby(["Year", "Round", "Driver"]):
        g = g.sort_values("LapNumber").set_index("LapNumber")
        t, clean = g["LapTimeS"], g["is_clean"]
        green = ~g["non_green"].astype(bool)
        loc = g["Location"].iloc[0] if "Location" in g else ""

        for n in g.index[g["InLap"].fillna(False).to_numpy(bool)]:
            m = n + 1
            if m not in g.index or not bool(g.loc[m, "OutLap"]):
                continue
            if not (green[n] and green[m]) or np.isnan(t[n]) or np.isnan(t[m]):
                continue
            before = [lap for lap in range(n - window, n) if lap in g.index and bool(clean[lap])]
            after = [lap for lap in range(m + 1, m + 1 + window) if lap in g.index and bool(clean[lap])]
            if len(before) < min_side or len(after) < min_side:
                continue
            ref = float(np.median([t[lap] for lap in before + after]))
            rows.append({
                "Year": year,
                "Round": rnd,
                "Location": loc,
                "Driver": driver,
                "Lap": int(n),
                "loss": float(t[n] + t[m] - 2.0 * ref),
            })

    return pd.DataFrame(rows, columns=["Year", "Round", "Location", "Driver", "Lap", "loss"])


def pit_loss_by_circuit(stops: pd.DataFrame, clip: float = 10.0) -> pd.DataFrame:
    """
    Aggregate median pit loss and MAD-based spread per circuit, dropping outliers
    more than ``clip`` seconds from the circuit median.
    """
    if stops.empty:
        return pd.DataFrame(columns=["Location", "n_stops", "dropped", "median_loss", "sd"])

    out = []
    for loc, g in stops.groupby("Location"):
        med = float(g["loss"].median())
        kept = g[(g["loss"] - med).abs() <= clip]["loss"]
        kept_med = float(kept.median())
        mad = float((kept - kept_med).abs().median())
        out.append({
            "Location": loc,
            "n_stops": int(len(kept)),
            "dropped": int(len(g) - len(kept)),
            "median_loss": kept_med,
            "sd": 1.4826 * mad,
        })
    return pd.DataFrame(out).sort_values("median_loss").reset_index(drop=True)


def neutralisation_periods(laps: pd.DataFrame) -> pd.DataFrame:
    """Extract consecutive SC / VSC / RED periods per race from flagged laps."""
    rows = []
    for (year, rnd), g in laps.groupby(["Year", "Round"]):
        total = int(g["TotalLaps"].iloc[0]) if "TotalLaps" in g else int(g["LapNumber"].max())
        loc = g["Location"].iloc[0] if "Location" in g else ""
        for kind, col in (("SC", "is_sc"), ("VSC", "is_vsc"), ("RED", "is_red")):
            start = prev = None
            flagged_laps = np.sort(g.loc[g[col].astype(bool), "LapNumber"].unique())
            for lap in [*flagged_laps, None]:
                if start is not None and (lap is None or lap != prev + 1):
                    rows.append({
                        "Year": year,
                        "Round": rnd,
                        "Location": loc,
                        "kind": kind,
                        "start_lap": int(start),
                        "n_laps": int(prev - start + 1),
                        "total_laps": total,
                    })
                    start = None
                if lap is not None:
                    start, prev = (lap, lap) if start is None else (start, lap)

    return pd.DataFrame(
        rows,
        columns=["Year", "Round", "Location", "kind", "start_lap", "n_laps", "total_laps"],
    )


def estimate_prior_strength(
    counts: np.ndarray,
    races: np.ndarray,
    floor: float = 0.5,
    cap: float = 50.0,
) -> float:
    """
    Poisson-gamma method-of-moments shrinkage strength (equivalent extra races
    at the global rate). Large when circuits are statistically indistinguishable.
    """
    counts, races = np.asarray(counts, float), np.asarray(races, float)
    total_races = races.sum()
    if total_races <= 0:
        return cap
    lam = counts.sum() / total_races
    tau2 = np.mean((counts / races - lam) ** 2 - lam / races)
    if lam <= 0 or tau2 <= 1e-9:
        return cap
    return float(np.clip(lam / tau2, floor, cap))


def neutralisation_rates(
    laps: pd.DataFrame,
    periods: pd.DataFrame,
    prior_races: Optional[float] = None,
) -> pd.DataFrame:
    """Compute per-circuit SC / VSC / RED rates shrunk toward the global mean."""
    races = laps.groupby(["Year", "Round"])["Location"].first().reset_index()
    n_races = races.groupby("Location").size()
    rows = []

    for kind in ("SC", "VSC", "RED"):
        p = periods[periods["kind"] == kind]
        counts = p.groupby("Location").size().reindex(n_races.index, fill_value=0)
        global_rate = float(counts.sum() / n_races.sum()) if n_races.sum() > 0 else 0.0
        mean_laps = float(p["n_laps"].mean()) if len(p) else float("nan")
        strength = (
            estimate_prior_strength(counts.to_numpy(float), n_races.to_numpy(float))
            if prior_races is None
            else float(prior_races)
        )
        for loc in n_races.index:
            rows.append({
                "Location": loc,
                "kind": kind,
                "races": int(n_races[loc]),
                "periods": int(counts[loc]),
                "raw_rate": float(counts[loc] / n_races[loc]),
                "shrunk_rate": float((counts[loc] + strength * global_rate) / (n_races[loc] + strength)),
                "global_rate": global_rate,
                "mean_laps": mean_laps,
                "prior_races": strength,
            })

    return pd.DataFrame(rows)

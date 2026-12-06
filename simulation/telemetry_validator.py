"""
Spatial Telemetry Validation Engine for 2026 F1 Forward Dynamics.

Upgrades calibration from scalar-only (lap time, Vmax) to distance-aligned
kinematic validation (speed trace v(s), corner apex Vmin, 3-sector speed
residuals, and braking-zone overlap) using FastF1 when available.

Note: Validates only public kinematic/pedal channels (Speed, Throttle, Brake).
Never claims or infers proprietary constructor battery SoC or ERS telemetry.
"""

from dataclasses import dataclass, asdict
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

FASTF1_SESSION_MAP: Dict[str, str] = {
    "fp1": "FP1",
    "fp2": "FP2",
    "fp3": "FP3",
    "sprint_quali": "SQ",
    "sprint": "S",
    "quali": "Q",
    "race": "R",
}


@dataclass
class ReferenceTelemetryTrace:
    """Distance-aligned reference kinematic trace (from FastF1 or injected data)."""

    circuit_key: str
    session_type: str
    driver: str
    lap_time_s: Optional[float]
    distance_m: np.ndarray
    speed_kmh: np.ndarray
    throttle_pct: Optional[np.ndarray] = None
    brake_active: Optional[np.ndarray] = None
    source: str = "FastF1"


@dataclass
class SpatialValidationReport:
    """Distance-aligned residual metrics comparing simulated vs. reference lap."""

    circuit_key: str
    driver: str
    source: str
    n_samples: int
    sim_length_m: float
    ref_length_m: float
    length_mismatch_pct: float
    speed_mae_kmh: float
    speed_rmse_kmh: float
    speed_bias_kmh: float
    vmax_sim_kmh: float
    vmax_ref_kmh: float
    vmax_err_kmh: float
    vmin_sim_kmh: float
    vmin_ref_kmh: float
    vmin_err_kmh: float
    sector_speed_mae_kmh: Dict[str, float]
    sector_speed_bias_kmh: Dict[str, float]
    braking_zone_overlap_pct: Optional[float] = None
    full_throttle_pct_ref: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def extract_fastf1_telemetry(
    lap: Any,
) -> Tuple[Optional[np.ndarray], Optional[np.ndarray], Optional[np.ndarray], Optional[np.ndarray]]:
    """
    Extract (distance_m, speed_kmh, throttle_pct, brake_active) from a FastF1 Lap.

    Uses a 3-tier fallback pattern:
      A. lap.get_car_data(interpolate_edges=True).add_distance()
      B. lap.get_telemetry() using 'Distance'
      C. lap.get_telemetry() deriving cumulative distance from GPS X/Y coords
    Never uses Timedelta SessionTime as a numeric distance axis.
    """
    dist = speed = throttle = brake = None

    # Strategy A: CAN car data + distance interpolation
    try:
        car_data = lap.get_car_data(interpolate_edges=True)
        if car_data is not None and not car_data.empty and "Speed" in car_data.columns:
            car_data_d = car_data.add_distance()
            if "Distance" in car_data_d.columns:
                dist = car_data_d["Distance"].to_numpy(dtype=float)
                speed = car_data_d["Speed"].to_numpy(dtype=float)
                throttle = (
                    car_data_d["Throttle"].to_numpy(dtype=float)
                    if "Throttle" in car_data_d.columns
                    else None
                )
                brake = (
                    car_data_d["Brake"].to_numpy(dtype=float)
                    if "Brake" in car_data_d.columns
                    else None
                )
    except Exception as exc:
        logger.warning("FastF1 Strategy A (get_car_data) failed: %s", exc)

    # Strategy B / C: merged CAN + GPS telemetry
    if dist is None:
        try:
            tel = lap.get_telemetry()
            if tel is not None and not tel.empty and "Speed" in tel.columns:
                speed = tel["Speed"].to_numpy(dtype=float)
                if "Distance" in tel.columns:
                    dist = tel["Distance"].to_numpy(dtype=float)
                elif "X" in tel.columns and "Y" in tel.columns:
                    x = tel["X"].to_numpy(dtype=float)
                    y = tel["Y"].to_numpy(dtype=float)
                    dx = np.diff(x, prepend=x[0])
                    dy = np.diff(y, prepend=y[0])
                    dist = np.cumsum(np.sqrt(dx ** 2 + dy ** 2))
                else:
                    return None, None, None, None

                throttle = (
                    tel["Throttle"].to_numpy(dtype=float)
                    if "Throttle" in tel.columns
                    else None
                )
                brake = (
                    tel["Brake"].to_numpy(dtype=float)
                    if "Brake" in tel.columns
                    else None
                )
        except Exception as exc:
            logger.warning("FastF1 Strategy B/C (get_telemetry) failed: %s", exc)

    if dist is None or speed is None:
        return None, None, None, None

    valid_mask = np.isfinite(dist) & np.isfinite(speed)
    if not np.any(valid_mask) or float(np.nanmax(speed[valid_mask])) < 10.0:
        return None, None, None, None

    dist = dist[valid_mask]
    speed = speed[valid_mask]
    if throttle is not None:
        throttle = throttle[valid_mask]
    if brake is not None:
        brake = brake[valid_mask]

    return dist, speed, throttle, brake


def load_fastf1_reference_trace(
    circuit_key: str,
    gp_name: str,
    year: int = 2026,
    session_type: str = "quali",
    driver_code: Optional[str] = None,
    cache_dir: str = ".cache/fastf1",
) -> Optional[ReferenceTelemetryTrace]:
    """
    Load a distance-aligned fastest-lap kinematic trace via FastF1.

    Returns None gracefully if fastf1 is not installed or the session cannot be loaded.
    """
    try:
        import fastf1  # type: ignore
    except ImportError:
        logger.info("fastf1 is not installed; skipping FastF1 spatial trace load.")
        return None

    ff1_session = FASTF1_SESSION_MAP.get(session_type.lower(), "Q")
    try:
        os.makedirs(cache_dir, exist_ok=True)
        fastf1.Cache.enable_cache(cache_dir)
        session = fastf1.get_session(year, gp_name, ff1_session)
        session.load(telemetry=True, laps=True, weather=False, messages=False)

        laps = session.laps
        if driver_code:
            laps = laps.pick_drivers(driver_code)
        fastest = laps.pick_fastest()
        if fastest is None:
            return None

        dist, speed, throttle, brake = extract_fastf1_telemetry(fastest)
        if dist is None or speed is None:
            return None

        lap_time_s = None
        if "LapTime" in fastest and pd.notna(fastest["LapTime"]):
            lap_time_s = float(fastest["LapTime"].total_seconds())

        drv = str(fastest["Driver"]) if "Driver" in fastest else (driver_code or "FASTEST")
        return ReferenceTelemetryTrace(
            circuit_key=circuit_key,
            session_type=session_type,
            driver=drv,
            lap_time_s=lap_time_s,
            distance_m=dist,
            speed_kmh=speed,
            throttle_pct=throttle,
            brake_active=brake,
            source=f"FastF1 ({year} {gp_name} {ff1_session})",
        )
    except Exception as exc:
        logger.warning("FastF1 session load failed for %s (%s): %s", circuit_key, gp_name, exc)
        return None


def _prepare_monotonic_trace(
    distance_m: np.ndarray,
    *channels: Optional[np.ndarray],
) -> Tuple[np.ndarray, List[Optional[np.ndarray]]]:
    """Sort by distance and deduplicate repeated samples for clean np.interp."""
    dist = np.asarray(distance_m, dtype=float)
    order = np.argsort(dist)
    dist = dist[order]
    _, unique_idx = np.unique(dist, return_index=True)
    dist = dist[unique_idx]

    out_channels: List[Optional[np.ndarray]] = []
    for ch in channels:
        if ch is None:
            out_channels.append(None)
        else:
            arr = np.asarray(ch, dtype=float)[order][unique_idx]
            out_channels.append(arr)
    return dist, out_channels


def validate_telemetry_trace(
    sim_df: pd.DataFrame,
    ref_trace: ReferenceTelemetryTrace,
    n_grid: int = 500,
) -> SpatialValidationReport:
    """
    Compare simulated forward-dynamics telemetry against a reference trace
    on a normalized fractional-distance grid s_norm in [0, 1].
    """
    if sim_df.empty or "distance_m" not in sim_df.columns or "speed_kmh" not in sim_df.columns:
        raise ValueError("sim_df must contain non-empty 'distance_m' and 'speed_kmh' columns.")
    if len(ref_trace.distance_m) < 2 or len(ref_trace.speed_kmh) < 2:
        raise ValueError("ref_trace must contain at least 2 distance/speed samples.")

    sim_accel = sim_df["accel_g"].to_numpy(dtype=float) if "accel_g" in sim_df.columns else None
    sim_dist, [sim_speed, sim_accel] = _prepare_monotonic_trace(
        sim_df["distance_m"].to_numpy(dtype=float),
        sim_df["speed_kmh"].to_numpy(dtype=float),
        sim_accel,
    )
    ref_dist, [ref_speed, ref_throttle, ref_brake] = _prepare_monotonic_trace(
        ref_trace.distance_m,
        ref_trace.speed_kmh,
        ref_trace.throttle_pct,
        ref_trace.brake_active,
    )

    sim_len = float(sim_dist[-1] - sim_dist[0])
    ref_len = float(ref_dist[-1] - ref_dist[0])
    if sim_len <= 0.0 or ref_len <= 0.0:
        raise ValueError("Both simulated and reference traces must span positive distance.")

    sim_s_norm = (sim_dist - sim_dist[0]) / sim_len
    ref_s_norm = (ref_dist - ref_dist[0]) / ref_len
    grid = np.linspace(0.0, 1.0, int(n_grid))

    sim_v = np.interp(grid, sim_s_norm, sim_speed)
    ref_v = np.interp(grid, ref_s_norm, ref_speed)
    err = sim_v - ref_v

    # 3-sector residuals (S1: 0-1/3, S2: 1/3-2/3, S3: 2/3-1)
    sector_bounds = [("S1", 0.0, 1.0 / 3.0), ("S2", 1.0 / 3.0, 2.0 / 3.0), ("S3", 2.0 / 3.0, 1.01)]
    sector_mae: Dict[str, float] = {}
    sector_bias: Dict[str, float] = {}
    for label, lo, hi in sector_bounds:
        mask = (grid >= lo) & (grid < hi)
        s_err = err[mask]
        sector_mae[label] = round(float(np.mean(np.abs(s_err))), 2)
        sector_bias[label] = round(float(np.mean(s_err)), 2)

    # Braking-zone overlap (when both accel_g and reference brake channel exist)
    braking_overlap: Optional[float] = None
    if sim_accel is not None and ref_brake is not None:
        sim_a_grid = np.interp(grid, sim_s_norm, sim_accel)
        ref_b_grid = np.interp(grid, ref_s_norm, ref_brake)
        sim_braking = sim_a_grid < -0.5
        ref_braking = ref_b_grid > 0.5
        union = np.sum(sim_braking | ref_braking)
        if union > 0:
            braking_overlap = round(float(np.sum(sim_braking & ref_braking) / union * 100.0), 1)
        else:
            braking_overlap = 100.0

    full_throttle_ref: Optional[float] = None
    if ref_throttle is not None:
        ref_t_grid = np.interp(grid, ref_s_norm, ref_throttle)
        full_throttle_ref = round(float(np.mean(ref_t_grid >= 95.0) * 100.0), 1)

    vmax_sim = float(np.max(sim_v))
    vmax_ref = float(np.max(ref_v))
    vmin_sim = float(np.min(sim_v))
    vmin_ref = float(np.min(ref_v))
    length_mismatch_pct = abs(sim_len - ref_len) / ref_len * 100.0

    return SpatialValidationReport(
        circuit_key=ref_trace.circuit_key,
        driver=ref_trace.driver,
        source=ref_trace.source,
        n_samples=int(n_grid),
        sim_length_m=round(sim_len, 1),
        ref_length_m=round(ref_len, 1),
        length_mismatch_pct=round(length_mismatch_pct, 2),
        speed_mae_kmh=round(float(np.mean(np.abs(err))), 2),
        speed_rmse_kmh=round(float(np.sqrt(np.mean(err ** 2))), 2),
        speed_bias_kmh=round(float(np.mean(err)), 2),
        vmax_sim_kmh=round(vmax_sim, 1),
        vmax_ref_kmh=round(vmax_ref, 1),
        vmax_err_kmh=round(vmax_sim - vmax_ref, 1),
        vmin_sim_kmh=round(vmin_sim, 1),
        vmin_ref_kmh=round(vmin_ref, 1),
        vmin_err_kmh=round(vmin_sim - vmin_ref, 1),
        sector_speed_mae_kmh=sector_mae,
        sector_speed_bias_kmh=sector_bias,
        braking_zone_overlap_pct=braking_overlap,
        full_throttle_pct_ref=full_throttle_ref,
    )

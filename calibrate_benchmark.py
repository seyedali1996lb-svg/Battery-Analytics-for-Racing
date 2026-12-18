"""
Calibration & Residual Benchmarking Script for the 2026 F1 Simulator.
Compares simulated lap times and top speeds against multi-provider session benchmarks
(OpenF1 + Jolpica-Ergast + Open-Meteo) or calibrated reference benchmarks,
printing explicit model residuals for any weekend session.
"""

import argparse
from typing import Dict, Any, Optional, List

from tracks.calendar import load_circuit, TRACK_REGISTRY
from simulation.lap_sim import LapSimulator
from simulation.energy_strategy import StrategyMode
from simulation.session_data import get_session_context, SessionType
from simulation.telemetry_validator import (
    load_fastf1_reference_trace,
    validate_telemetry_trace,
)


# Reference fallback benchmarks (when offline or before a session runs)
REFERENCE_BENCHMARKS: Dict[str, Dict[str, Any]] = {
    "monza": {"ref_lap_s": 80.5, "ref_top_kmh": 340.0, "source": "Calibrated Reference"},
    "spa": {"ref_lap_s": 104.2, "ref_top_kmh": 328.0, "source": "Calibrated Reference"},
    "lasvegas": {"ref_lap_s": 94.8, "ref_top_kmh": 320.6, "source": "2026 Las Vegas GP Radar / Reference"},
    "bahrain": {"ref_lap_s": 91.0, "ref_top_kmh": 318.0, "source": "Calibrated Reference"},
}


def run_calibration_benchmark(
    tracks: Optional[List[str]] = None,
    session_type: Any = SessionType.QUALI,
    fetch_live: bool = False,
    spatial_validate: bool = False,
    driver_code: Optional[str] = None,
    reg_year: int = 2026,
) -> List[Dict[str, Any]]:
    if tracks is None:
        tracks = [k for k, _ in sorted(TRACK_REGISTRY.items(), key=lambda x: x[1]["round"])]

    sim = LapSimulator(reg_year=reg_year)
    rows = []

    print(f"\n{'Circuit':<12} {'Sim Lap(s)':>10} {'Ref Lap(s)':>10} {'Lap Err(s)':>11} {'Sim Vmax':>10} {'Ref Vmax':>10} {'Vmax Err':>10}  Providers")
    print("-" * 102)

    for key in tracks:
        circuit = load_circuit(key, step_m=2.0)
        ctx = get_session_context(key, session_type=session_type, fetch_live=fetch_live, force_refresh=fetch_live)
        res = sim.run_simulation(
            circuit,
            strategy_mode=StrategyMode.TACTICAL_MANAGED,
            session_context=ctx,
            periodic_speed=True,
        )

        fallback = REFERENCE_BENCHMARKS.get(key, {})
        ref_lap = ctx.reference_real_lap_time_s if ctx.reference_real_lap_time_s is not None else fallback.get("ref_lap_s")
        ref_top = ctx.reference_top_speed_kmh if ctx.reference_top_speed_kmh is not None else fallback.get("ref_top_kmh")

        lap_err = (res.lap_time_s - ref_lap) if ref_lap is not None else None
        v_err = (res.top_speed_kmh - ref_top) if ref_top is not None else None
        providers_str = " + ".join(ctx.providers_used) if ctx.providers_used else "Empirical-Baseline"

        row = {
            "circuit": key,
            "session": ctx.session_type.value,
            "sim_lap_s": round(res.lap_time_s, 3),
            "ref_lap_s": round(ref_lap, 3) if ref_lap is not None else None,
            "lap_error_s": round(lap_err, 3) if lap_err is not None else None,
            "sim_top_kmh": round(res.top_speed_kmh, 1),
            "ref_top_kmh": round(ref_top, 1) if ref_top is not None else None,
            "speed_error_kmh": round(v_err, 1) if v_err is not None else None,
            "providers": providers_str,
        }

        if spatial_validate:
            gp_name = TRACK_REGISTRY.get(key, {}).get("name", key)
            ref_trace = load_fastf1_reference_trace(
                circuit_key=key,
                gp_name=gp_name,
                session_type=ctx.session_type.value,
                driver_code=driver_code,
            )
            if ref_trace is not None:
                report = validate_telemetry_trace(res.telemetry_df, ref_trace)
                row["spatial_report"] = report.to_dict()
                print(
                    f"  -> Spatial ({report.driver}, {report.source}): "
                    f"v(s) MAE={report.speed_mae_kmh:.1f} km/h, RMSE={report.speed_rmse_kmh:.1f} km/h, "
                    f"Vmin err={report.vmin_err_kmh:+.1f} km/h, S1/S2/S3 MAE="
                    f"{report.sector_speed_mae_kmh['S1']:.1f}/"
                    f"{report.sector_speed_mae_kmh['S2']:.1f}/"
                    f"{report.sector_speed_mae_kmh['S3']:.1f} km/h"
                )
            else:
                row["spatial_report"] = None

        rows.append(row)

        ref_lap_str = f"{ref_lap:>10.3f}" if ref_lap is not None else f"{'N/A':>10}"
        lap_err_str = f"{lap_err:>+11.3f}" if lap_err is not None else f"{'N/A':>11}"
        ref_top_str = f"{ref_top:>10.1f}" if ref_top is not None else f"{'N/A':>10}"
        v_err_str = f"{v_err:>+10.1f}" if v_err is not None else f"{'N/A':>10}"
        print(
            f"{key:<12} {res.lap_time_s:>10.3f} {ref_lap_str} {lap_err_str} "
            f"{res.top_speed_kmh:>10.1f} {ref_top_str} {v_err_str}  {providers_str}"
        )

    metrics = compute_residual_metrics(rows)
    if metrics["n"] > 0:
        print("-" * 102)
        print(
            f"Residual Audit (n={metrics['n']}): "
            f"Lap MAE={metrics['lap_mae_s']:.3f}s  RMSE={metrics['lap_rmse_s']:.3f}s  "
            f"Bias={metrics['lap_bias_s']:+.3f}s  |  "
            f"Vmax MAE={metrics['vmax_mae_kmh']:.1f}km/h  RMSE={metrics['vmax_rmse_kmh']:.1f}km/h"
        )

    return rows


def compute_residual_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute held-out / residual audit summary metrics across benchmarked circuits."""
    lap_errs = [float(r["lap_error_s"]) for r in rows if r.get("lap_error_s") is not None]
    v_errs = [float(r["speed_error_kmh"]) for r in rows if r.get("speed_error_kmh") is not None]
    if not lap_errs and not v_errs:
        return {
            "n": 0,
            "lap_mae_s": 0.0,
            "lap_rmse_s": 0.0,
            "lap_bias_s": 0.0,
            "max_abs_lap_err_s": 0.0,
            "vmax_mae_kmh": 0.0,
            "vmax_rmse_kmh": 0.0,
        }
    n_lap = len(lap_errs)
    n_v = len(v_errs)
    return {
        "n": max(n_lap, n_v),
        "lap_mae_s": round(sum(abs(e) for e in lap_errs) / n_lap, 3) if n_lap else 0.0,
        "lap_rmse_s": round((sum(e * e for e in lap_errs) / n_lap) ** 0.5, 3) if n_lap else 0.0,
        "lap_bias_s": round(sum(lap_errs) / n_lap, 3) if n_lap else 0.0,
        "max_abs_lap_err_s": round(max(abs(e) for e in lap_errs), 3) if n_lap else 0.0,
        "vmax_mae_kmh": round(sum(abs(e) for e in v_errs) / n_v, 2) if n_v else 0.0,
        "vmax_rmse_kmh": round((sum(e * e for e in v_errs) / n_v) ** 0.5, 2) if n_v else 0.0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Calibrate 2026 F1 Simulator against multi-provider session data")
    parser.add_argument("--session", default="quali", choices=["fp1", "fp2", "fp3", "sprint_quali", "sprint", "quali", "race"])
    parser.add_argument("--live", action="store_true", help="Query live OpenF1, Jolpica-Ergast, and Open-Meteo APIs")
    parser.add_argument("--spatial", action="store_true", help="Run FastF1 distance-aligned spatial trace validation")
    parser.add_argument("--driver", default=None, help="Optional 3-letter driver code for FastF1 spatial validation")
    parser.add_argument("--reg-year", type=int, choices=[2026, 2027], default=2026, help="FIA Power Unit regulation spec year")
    args = parser.parse_args()
    run_calibration_benchmark(
        session_type=args.session,
        fetch_live=args.live,
        spatial_validate=args.spatial,
        driver_code=args.driver,
        reg_year=args.reg_year,
    )

"""
Unit tests for Tier 1 upgrades:
1. 11-constructor / 22-driver 2026 grid registry (including Cadillac).
2. Spatial telemetry validation & 3-tier FastF1 extraction fallbacks.
"""

import unittest
import numpy as np
import pandas as pd

from calibrate_benchmark import run_calibration_benchmark
from physics.teams import GRID_2026, get_all_drivers, get_driver_by_id, get_team_for_driver
from simulation.driver_battle import simulate_driver_battle
from simulation.lap_sim import LapSimulator
from simulation.energy_strategy import StrategyMode
from simulation.telemetry_validator import (
    ReferenceTelemetryTrace,
    extract_fastf1_telemetry,
    load_fastf1_reference_trace,
    validate_telemetry_trace,
)
from tracks.calendar import load_circuit


class _MockCarData(pd.DataFrame):
    def add_distance(self):
        out = self.copy()
        out["Distance"] = np.linspace(0.0, 5000.0, len(out))
        return out


class _MockLapStrategyA:
    def get_car_data(self, interpolate_edges=True):
        return _MockCarData({
            "Speed": [100.0, 200.0, 300.0, 150.0],
            "Throttle": [50.0, 100.0, 100.0, 0.0],
            "Brake": [0.0, 0.0, 0.0, 1.0],
        })


class _MockLapStrategyC_GPS:
    def get_car_data(self, interpolate_edges=True):
        raise RuntimeError("CAN car_data unavailable")

    def get_telemetry(self):
        return pd.DataFrame({
            "X": [0.0, 100.0, 200.0, 300.0],
            "Y": [0.0, 0.0, 0.0, 0.0],
            "Speed": [120.0, 220.0, 310.0, 140.0],
        })


class _MockLapInvalidSpeed:
    def get_car_data(self, interpolate_edges=True):
        return _MockCarData({"Speed": [0.0, 0.0, np.nan]})

    def get_telemetry(self):
        return pd.DataFrame()


class TestGrid2026Completeness(unittest.TestCase):
    def test_11_constructors_and_22_drivers(self):
        self.assertEqual(len(GRID_2026), 11)
        self.assertIn("cadillac", GRID_2026)

        drivers = get_all_drivers()
        self.assertEqual(len(drivers), 22)
        self.assertEqual(len({d.id for d in drivers}), 22)
        self.assertEqual(len({d.short_code for d in drivers}), 22)
        self.assertEqual(len({d.number for d in drivers}), 22)

    def test_cadillac_drivers_and_battle(self):
        perez = get_driver_by_id("perez")
        bottas = get_driver_by_id("BOT")
        self.assertIsNotNone(perez)
        self.assertIsNotNone(bottas)
        self.assertEqual(get_team_for_driver(perez).id, "cadillac")
        self.assertEqual(get_team_for_driver(bottas).id, "cadillac")

        monza = load_circuit("monza", step_m=5.0)
        battle = simulate_driver_battle(monza, "perez", "bottas")
        self.assertEqual(battle.driver_a.short_code, "PER")
        self.assertEqual(battle.driver_b.short_code, "BOT")
        self.assertGreater(battle.sim_a.lap_time_s, 60.0)


class TestSpatialTelemetryValidator(unittest.TestCase):
    def test_extract_fastf1_telemetry_fallbacks(self):
        d, v, t, b = extract_fastf1_telemetry(_MockLapStrategyA())
        self.assertIsNotNone(d)
        self.assertEqual(len(v), 4)
        self.assertAlmostEqual(float(d[-1]), 5000.0)
        self.assertIsNotNone(t)
        self.assertIsNotNone(b)

        d_gps, v_gps, t_gps, b_gps = extract_fastf1_telemetry(_MockLapStrategyC_GPS())
        self.assertIsNotNone(d_gps)
        self.assertAlmostEqual(float(d_gps[-1]), 300.0)
        self.assertEqual(float(v_gps[2]), 310.0)
        self.assertIsNone(t_gps)
        self.assertIsNone(b_gps)

        d_bad, v_bad, _, _ = extract_fastf1_telemetry(_MockLapInvalidSpeed())
        self.assertIsNone(d_bad)
        self.assertIsNone(v_bad)

    def test_validate_telemetry_trace_against_monza_sim(self):
        circuit = load_circuit("monza", step_m=5.0)
        sim_res = LapSimulator().run_simulation(circuit, strategy_mode=StrategyMode.TACTICAL_MANAGED)
        df = sim_res.telemetry_df

        # Exact self-reference check
        exact_ref = ReferenceTelemetryTrace(
            circuit_key="monza",
            session_type="quali",
            driver="SIM",
            lap_time_s=sim_res.lap_time_s,
            distance_m=df["distance_m"].to_numpy(dtype=float),
            speed_kmh=df["speed_kmh"].to_numpy(dtype=float),
            brake_active=(df["accel_g"].to_numpy(dtype=float) < -0.5).astype(float),
            source="SelfCheck",
        )
        exact_report = validate_telemetry_trace(df, exact_ref, n_grid=300)
        self.assertAlmostEqual(exact_report.speed_mae_kmh, 0.0, places=2)
        self.assertAlmostEqual(exact_report.vmax_err_kmh, 0.0, places=1)
        self.assertGreaterEqual(exact_report.braking_zone_overlap_pct, 95.0)

        # +10 km/h shifted reference check
        shifted_ref = ReferenceTelemetryTrace(
            circuit_key="monza",
            session_type="quali",
            driver="REF",
            lap_time_s=sim_res.lap_time_s,
            distance_m=df["distance_m"].to_numpy(dtype=float),
            speed_kmh=df["speed_kmh"].to_numpy(dtype=float) + 10.0,
            throttle_pct=np.full(len(df), 100.0),
            brake_active=(df["accel_g"].to_numpy(dtype=float) < -0.5).astype(float),
            source="ShiftedCheck",
        )
        shifted_report = validate_telemetry_trace(df, shifted_ref, n_grid=300)
        self.assertAlmostEqual(shifted_report.speed_mae_kmh, 10.0, places=1)
        self.assertAlmostEqual(shifted_report.speed_bias_kmh, -10.0, places=1)
        self.assertEqual(set(shifted_report.sector_speed_mae_kmh.keys()), {"S1", "S2", "S3"})
        self.assertAlmostEqual(shifted_report.full_throttle_pct_ref, 100.0, places=1)

    def test_graceful_fastf1_unavailable_and_benchmark_hook(self):
        trace = load_fastf1_reference_trace("monza", "Italian Grand Prix", year=2026)
        # Should return None cleanly when fastf1 is not installed or offline
        self.assertTrue(trace is None or isinstance(trace, ReferenceTelemetryTrace))

        rows = run_calibration_benchmark(tracks=["monza"], spatial_validate=True)
        self.assertEqual(len(rows), 1)
        self.assertIn("spatial_report", rows[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)

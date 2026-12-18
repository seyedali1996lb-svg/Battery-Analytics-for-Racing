"""Regression tests for High-Severity codebase audit fixes."""

import os
import tempfile
import unittest
from types import SimpleNamespace

from calibrate_benchmark import compute_residual_metrics
from physics.battery import AdvancedEnergyStoreModel
from physics.constants import AERO_X_MODE_CDA, get_regulation_spec
from physics.teams import get_driver_by_id, get_team_for_driver
from render.telemetry_plot import plot_telemetry_comparison
from simulation.driver_battle import create_vehicle_for_driver
from simulation.energy_strategy import StrategyMode
from simulation.events import EventDetector
from simulation.lap_audit import build_openf1_lap_table, flag_laps
from simulation.lap_sim import LapSimulator
from simulation.optimizer import PontryaginOptimizer
from simulation.race_priors import get_circuit_priors
from simulation.race_strategy import enumerate_strategies, sample_degradation_draws, sample_neutralizations, sample_pit_losses, sweep_grid
from simulation.session_data import get_session_context
from simulation.stint_sim import StintSimulator
from tracks.calendar import load_circuit


class TestAuditFixes(unittest.TestCase):
    def test_lap_sim_events_not_aliased_across_runs(self):
        circuit = load_circuit("monza", step_m=8.0)
        sim = LapSimulator()
        res_unconstrained = sim.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED)
        events_first = list(res_unconstrained.events)

        res_naive = sim.run_simulation(circuit, strategy_mode=StrategyMode.NAIVE_BOOST, baseline_result=res_unconstrained)
        self.assertEqual(res_unconstrained.events, events_first)
        self.assertIsNot(res_unconstrained.events, res_naive.events)

    def test_event_detector_no_false_positives_on_braking_or_override(self):
        det = EventDetector()
        batt_empty = SimpleNamespace(usable_energy_mj=0.0, soc_pct=0.0)
        pu_braking = SimpleNamespace(
            mguk_power_kw=-350.0,
            total_propulsive_power_kw=0.0,
            starvation_active=False,
            taper_active=False,
            override_active=False,
        )
        # Braking at 310 km/h with empty battery should NOT trigger starvation or taper
        det.check_step(1000.0, 10.0, 310.0, pu_braking, batt_empty, segment_name="T1 Braking")
        self.assertEqual(len(det.events), 0)

        # Manual override at 320 km/h (below 337 km/h) should NOT trigger taper
        pu_override = SimpleNamespace(
            mguk_power_kw=350.0,
            total_propulsive_power_kw=750.0,
            starvation_active=False,
            taper_active=False,
            override_active=True,
        )
        det.check_step(1100.0, 11.0, 320.0, pu_override, SimpleNamespace(usable_energy_mj=2.0, soc_pct=50.0), segment_name="Main Straight")
        self.assertEqual(len(det.events), 0)

        # Active taper in 2027 uses 300 kW formula and has no emojis
        pu_taper_27 = SimpleNamespace(
            mguk_power_kw=200.0,
            total_propulsive_power_kw=620.0,
            starvation_active=False,
            taper_active=True,
            override_active=False,
        )
        det.check_step(
            1200.0, 12.0, 310.0, pu_taper_27, SimpleNamespace(usable_energy_mj=2.0, soc_pct=50.0),
            segment_name="Main Straight", reg_spec=get_regulation_spec(2027),
        )
        self.assertEqual(len(det.events), 1)
        self.assertIn("300 * (355 - v) / 65", det.events[0].description)
        self.assertNotIn("⚡", det.events[0].headline)

    def test_calibration_metrics_exclude_none_benchmarks(self):
        rows = [
            {"lap_error_s": 2.0, "speed_error_kmh": -4.0},
            {"lap_error_s": None, "speed_error_kmh": None},
            {"lap_error_s": None, "speed_error_kmh": None},
        ]
        m = compute_residual_metrics(rows)
        self.assertEqual(m["n"], 1)
        self.assertAlmostEqual(m["lap_mae_s"], 2.0, places=3)
        self.assertAlmostEqual(m["vmax_mae_kmh"], 4.0, places=2)

    def test_driver_battle_x_mode_drag_stays_calibrated_and_supports_2027(self):
        ver = get_driver_by_id("verstappen")
        rb = get_team_for_driver(ver)
        veh26 = create_vehicle_for_driver(ver, rb, reg_year=2026)
        self.assertAlmostEqual(veh26.aero.x_cda, AERO_X_MODE_CDA, delta=0.05)

        veh27 = create_vehicle_for_driver(ver, rb, reg_year=2027)
        self.assertEqual(veh27.powertrain.mguk_max_kw, 300.0)
        self.assertEqual(veh27.battery.usable_capacity_mj, 4.5)

    def test_battery_reset_optimizer_and_stint_respect_2027_capacity(self):
        batt27 = AdvancedEnergyStoreModel(usable_capacity_mj=4.5, initial_energy_mj=4.5)
        batt27.step(200.0, 2.0)
        batt27.reset()
        self.assertEqual(batt27.energy_mj, 4.5)

        circuit = load_circuit("monza", step_m=10.0)
        sim27 = LapSimulator(reg_year=2027)
        opt = PontryaginOptimizer(sim27)
        sched = opt._compute_switching_schedule(
            __import__("numpy").array([50.0, 80.0]), lambda_val=0.0
        )
        self.assertLessEqual(float(sched.max()), 300.01)

        stint = StintSimulator(sim27)
        stint_res = stint.run_stint(circuit, num_laps=2, compound_name="MEDIUM", circuit_key="monza")
        self.assertEqual(len(stint_res.lap_summaries), 2)

    def test_telemetry_plot_handles_none_tactical_and_2027_bounds(self):
        circuit = load_circuit("monza", step_m=10.0)
        sim27 = LapSimulator(reg_year=2027)
        res_b = sim27.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED)
        res_n = sim27.run_simulation(circuit, strategy_mode=StrategyMode.NAIVE_BOOST, baseline_result=res_b)
        with tempfile.TemporaryDirectory() as tmpdir:
            out_png = os.path.join(tmpdir, "plot_2027.png")
            plot_telemetry_comparison(res_b, res_n, res_tactical=None, output_path=out_png)
            self.assertTrue(os.path.isfile(out_png))
            self.assertGreater(os.path.getsize(out_png), 10_000)

    def test_lap_audit_yellow_and_timestamp_clear_not_sticky(self):
        laps_json = [
            {"driver_number": 1, "lap_number": 1, "lap_duration": 90.0, "date_start": "2026-06-01T14:00:00Z"},
            {"driver_number": 1, "lap_number": 2, "lap_duration": 95.0, "date_start": "2026-06-01T14:01:30Z"},
            {"driver_number": 1, "lap_number": 3, "lap_duration": 90.1, "date_start": "2026-06-01T14:03:05Z"},
            {"driver_number": 1, "lap_number": 4, "lap_duration": 90.0, "date_start": "2026-06-01T14:04:35Z"},
        ]
        # Lap 2 has a Yellow flag; Lap 3 has a TRACK CLEAR with lap_number=None resolved by timestamp
        rc_json = [
            {"lap_number": 2, "flag": "YELLOW", "category": "Flag", "message": "YELLOW IN SECTOR 1", "date": "2026-06-01T14:01:45Z"},
            {"lap_number": None, "flag": "CLEAR", "category": "Flag", "message": "TRACK CLEAR", "date": "2026-06-01T14:03:10Z"},
        ]
        stints_json = [{"driver_number": 1, "stint_number": 1, "lap_start": 1, "lap_end": 4, "compound": "MEDIUM", "tyre_age_at_start": 0}]
        tbl = build_openf1_lap_table(laps_json, stints_json=stints_json, race_control_json=rc_json)
        self.assertEqual(list(tbl["TrackStatus"]), ["1", "2", "1", "1"])
        flagged = flag_laps(tbl)
        # Lap 1 is lap_one, Lap 2 is non_green, while Laps 3 and 4 must be clean ("ok")
        self.assertEqual(list(flagged["exclude_reason"]), ["lap_one", "non_green", "ok", "ok"])

    def test_battery_energy_balance_closes_on_clamping(self):
        batt = AdvancedEnergyStoreModel(usable_capacity_mj=4.0, initial_energy_mj=0.05)
        # Large discharge that hits 0.0 MJ clamp
        batt.step(350.0, 2.0)
        self.assertAlmostEqual(batt.energy_mj, 0.0, places=9)
        net_used = batt.total_energy_deployed_mj + batt.total_joule_heat_loss_mj + batt.total_inverter_loss_mj
        self.assertAlmostEqual(0.05 - net_used, batt.energy_mj, places=6)

        # Large regen from near-full that hits 4.0 MJ clamp
        batt_full = AdvancedEnergyStoreModel(usable_capacity_mj=4.0, initial_energy_mj=3.95)
        batt_full.step(-350.0, 2.0)
        self.assertAlmostEqual(batt_full.energy_mj, 4.0, places=9)
        self.assertAlmostEqual(batt_full.total_energy_harvested_mj, 0.05, places=6)

    def test_lap_sim_restores_vehicle_state_after_session_context(self):
        circuit = load_circuit("monza", step_m=10.0)
        sim = LapSimulator()
        orig_mass = sim.vehicle.mass_kg
        orig_rho = sim.vehicle.aero.rho
        orig_mu = sim.vehicle.mu_lat
        orig_cap = sim.vehicle.battery.usable_capacity_mj

        ctx = get_session_context("mexico", "quali", fetch_live=False)
        sim.run_simulation(circuit, strategy_mode=StrategyMode.UNCONSTRAINED, session_context=ctx)

        self.assertAlmostEqual(sim.vehicle.mass_kg, orig_mass, places=6)
        self.assertAlmostEqual(sim.vehicle.aero.rho, orig_rho, places=6)
        self.assertAlmostEqual(sim.vehicle.mu_lat, orig_mu, places=6)
        self.assertAlmostEqual(sim.vehicle.battery.usable_capacity_mj, orig_cap, places=6)

    def test_stint_num_laps_guard_and_sweep_grid_quadratic_gamma(self):
        circuit = load_circuit("monza", step_m=10.0)
        stint = StintSimulator(LapSimulator())
        with self.assertRaises(ValueError):
            stint.run_stint(circuit, num_laps=0)

        rng = __import__("numpy").random.default_rng(7)
        priors = get_circuit_priors("monza")
        deg = sample_degradation_draws(20, rng, circuit_key="monza")
        pit = sample_pit_losses(20, rng, priors)
        neu = sample_neutralizations(20, 40, rng, priors)
        strats = enumerate_strategies(40, max_stops=1, min_stint=12, step=6)
        grid = sweep_grid(
            strats, 40, deg, pit, neu, advantages=[0.3], scales=[1.0],
            quadratic_gamma={"SOFT": 0.01, "MEDIUM": 0.005, "HARD": 0.001},
        )
        self.assertEqual(len(grid), 1)


if __name__ == "__main__":
    unittest.main()

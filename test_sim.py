"""
Automated verification & physics-invariant test suite for the 2026 F1 simulation engine.
Compatible with both `python test_sim.py` (unittest) and `pytest`.
"""

import unittest
from physics.constants import (
    CAR_MIN_MASS,
    ES_CELL_CAPACITY_AH,
    ES_CELL_NOMINAL_VOLTAGE,
    ES_INTERNAL_RESISTANCE,
    ES_MAX_HARVEST_PER_LAP_MJ,
    ES_NOMINAL_CELL_AH,
    ES_NOMINAL_VOLTAGE,
    ES_PACK_PARALLEL,
    ES_PACK_SERIES,
    ES_TOTAL_CAPACITY_KWH,
    ES_USABLE_CAPACITY_MJ,
    MGUK_MAX_POWER_KW,
)
from physics.battery import AdvancedEnergyStoreModel
from physics.powertrain import FIA2026PowerUnit
from physics.vehicle import F12026Vehicle
from simulation.energy_strategy import StrategyMode
from simulation.lap_sim import LapSimulator
from simulation.optimizer import PontryaginOptimizer
from simulation.stint_sim import StintSimulator
from tracks.monza import create_monza_circuit
from render.incident_plot import generate_incident_figure
from calibrate_benchmark import run_calibration_benchmark


class TestPackConstantsAndTopology(unittest.TestCase):
    def test_pack_topology_consistency(self):
        self.assertAlmostEqual(
            ES_NOMINAL_VOLTAGE,
            ES_PACK_SERIES * ES_CELL_NOMINAL_VOLTAGE,
            places=4,
        )
        self.assertAlmostEqual(
            ES_NOMINAL_CELL_AH,
            ES_CELL_CAPACITY_AH * ES_PACK_PARALLEL,
            places=4,
        )
        self.assertAlmostEqual(
            ES_TOTAL_CAPACITY_KWH,
            (ES_NOMINAL_VOLTAGE * ES_NOMINAL_CELL_AH) / 1000.0,
            places=4,
        )
        # Reconciled with teams.py pack resistance range (2.9-3.8 mOhm)
        self.assertGreaterEqual(ES_INTERNAL_RESISTANCE, 0.002)
        self.assertLessEqual(ES_INTERNAL_RESISTANCE, 0.005)


class TestBatteryEnergyConservation(unittest.TestCase):
    def test_discharge_and_regen_energy_balance(self):
        batt = AdvancedEnergyStoreModel(initial_energy_mj=2.5, initial_temp_c=40.0)
        e_start = batt.energy_mj

        # 5 seconds of 200 kW discharge, then 3 seconds of 150 kW regen (staying inside [0, 4.0] MJ)
        for _ in range(50):
            batt.step(200.0, 0.1)
        for _ in range(30):
            batt.step(-150.0, 0.1)

        self.assertGreater(batt.energy_mj, 0.0)
        self.assertLess(batt.energy_mj, batt.usable_capacity_mj)

        expected_delta = batt.total_energy_harvested_mj - batt.total_energy_drained_mj
        actual_delta = batt.energy_mj - e_start
        self.assertAlmostEqual(actual_delta, expected_delta, places=6)
        # Verify internal Joule and inverter losses are strictly positive and accounted for
        self.assertGreater(batt.total_joule_heat_loss_mj, 0.0)
        self.assertGreater(batt.total_inverter_loss_mj, 0.0)
        self.assertGreater(batt.total_energy_drained_mj, batt.total_energy_deployed_mj)

    def test_battery_bounds_clamped(self):
        batt = AdvancedEnergyStoreModel(initial_energy_mj=0.05)
        for _ in range(50):
            batt.step(350.0, 0.1)
        self.assertGreaterEqual(batt.energy_mj, 0.0)

        batt.reset(initial_energy_mj=ES_USABLE_CAPACITY_MJ - 0.05)
        for _ in range(50):
            batt.step(-350.0, 0.1)
        self.assertLessEqual(batt.energy_mj, ES_USABLE_CAPACITY_MJ)


class TestFIARegulatoryEnvelopes(unittest.TestCase):
    def test_article_5_4_8_standard_taper(self):
        pu = FIA2026PowerUnit()
        p_low, taper_low = pu.get_max_allowed_mguk_boost_kw(290.0, manual_override=False)
        self.assertAlmostEqual(p_low, MGUK_MAX_POWER_KW, places=4)
        self.assertFalse(taper_low)

        p_mid, taper_mid = pu.get_max_allowed_mguk_boost_kw(322.5, manual_override=False)
        self.assertAlmostEqual(p_mid, MGUK_MAX_POWER_KW * 0.5, places=4)
        self.assertTrue(taper_mid)

        p_high, taper_high = pu.get_max_allowed_mguk_boost_kw(355.0, manual_override=False)
        self.assertAlmostEqual(p_high, 0.0, places=4)
        self.assertTrue(taper_high)

    def test_article_5_4_9_manual_override(self):
        pu = FIA2026PowerUnit()
        p_337, taper_337 = pu.get_max_allowed_mguk_boost_kw(337.0, manual_override=True)
        self.assertAlmostEqual(p_337, MGUK_MAX_POWER_KW, places=4)
        self.assertFalse(taper_337)

        p_mid, taper_mid = pu.get_max_allowed_mguk_boost_kw(346.0, manual_override=True)
        self.assertAlmostEqual(p_mid, MGUK_MAX_POWER_KW * 0.5, places=4)
        self.assertTrue(taper_mid)

        p_355, _ = pu.get_max_allowed_mguk_boost_kw(355.0, manual_override=True)
        self.assertAlmostEqual(p_355, 0.0, places=4)


class TestLapPhysicsInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.monza = create_monza_circuit(step_m=2.0)

    def test_periodic_speed_and_battery_bounds(self):
        sim = LapSimulator()
        res = sim.run_simulation(self.monza, strategy_mode=StrategyMode.TACTICAL_MANAGED, periodic_speed=True)

        v_start = float(res.telemetry_df["speed_kmh"].iloc[0])
        v_end = float(res.telemetry_df["speed_kmh"].iloc[-1])
        self.assertLess(abs(v_start - v_end), 1.0)

        self.assertGreaterEqual(float(res.telemetry_df["battery_energy_mj"].min()), 0.0)
        self.assertLessEqual(float(res.telemetry_df["battery_energy_mj"].max()), ES_USABLE_CAPACITY_MJ + 1e-6)
        self.assertLessEqual(res.total_energy_harvested_mj, ES_MAX_HARVEST_PER_LAP_MJ + 1e-3)
        self.assertLessEqual(float(res.telemetry_df["mguk_power_kw"].max()), MGUK_MAX_POWER_KW + 1e-6)

    def test_charge_sustaining_convergence(self):
        sim = LapSimulator()
        res = sim.run_simulation(
            self.monza,
            strategy_mode=StrategyMode.TACTICAL_MANAGED,
            periodic_speed=True,
            charge_sustaining=True,
        )
        self.assertLessEqual(abs(res.net_battery_delta_mj), 0.05)
        self.assertTrue(res.is_charge_sustaining)

    def test_mass_drag_and_resistance_monotonicity(self):
        sim_light = LapSimulator(F12026Vehicle(mass_kg=CAR_MIN_MASS))
        res_light = sim_light.run_simulation(self.monza, strategy_mode=StrategyMode.NAIVE_BOOST)

        sim_heavy = LapSimulator(F12026Vehicle(mass_kg=CAR_MIN_MASS + 50.0))
        res_heavy = sim_heavy.run_simulation(self.monza, strategy_mode=StrategyMode.NAIVE_BOOST)
        self.assertGreater(res_heavy.lap_time_s, res_light.lap_time_s)

        veh_draggy = F12026Vehicle()
        veh_draggy.aero.x_cda *= 1.15
        res_draggy = LapSimulator(veh_draggy).run_simulation(self.monza, strategy_mode=StrategyMode.NAIVE_BOOST)
        self.assertLess(res_draggy.top_speed_kmh, res_light.top_speed_kmh)

        veh_high_r = F12026Vehicle()
        veh_high_r.battery.r0 = ES_INTERNAL_RESISTANCE * 4.0
        res_high_r = LapSimulator(veh_high_r).run_simulation(self.monza, strategy_mode=StrategyMode.NAIVE_BOOST)
        self.assertGreater(res_high_r.peak_joule_heat_loss_kw, res_light.peak_joule_heat_loss_kw)

    def test_pmp_optimizer_and_stint_stepping(self):
        opt = PontryaginOptimizer()
        res_opt = opt.optimize_lap(self.monza, energy_budget_mj=ES_USABLE_CAPACITY_MJ)
        self.assertGreaterEqual(res_opt.final_battery_energy_mj, 0.0)
        self.assertLessEqual(float(res_opt.telemetry_df["mguk_power_kw"].max()), MGUK_MAX_POWER_KW + 1e-6)
        self.assertGreater(res_opt.lap_time_s, 60.0)

        stint = StintSimulator().run_stint(self.monza, num_laps=4, compound_name="MEDIUM")
        self.assertEqual(len(stint.stint_df), 4)
        self.assertGreater(stint.average_lap_time_s, 60.0)
        # Fuel burn-off reduces vehicle mass across laps
        self.assertLess(
            float(stint.stint_df["vehicle_mass_kg"].iloc[-1]),
            float(stint.stint_df["vehicle_mass_kg"].iloc[0]),
        )

    def test_combined_slip_friction_ellipse(self):
        veh = F12026Vehicle()
        a_straight, _, _, _ = veh.calculate_acceleration(40.0, 1.0, aero_mode=veh.aero.__class__.__mro__[0].__dict__.get("Z_MODE") or __import__("physics.aero").aero.AeroMode.Z_MODE, curvature=0.0)
        from physics.aero import AeroMode
        a_str, _, _, _ = veh.calculate_acceleration(40.0, 1.0, aero_mode=AeroMode.Z_MODE, curvature=0.0)
        a_corner, _, _, _ = veh.calculate_acceleration(40.0, 1.0, aero_mode=AeroMode.Z_MODE, curvature=1.0 / 95.0)
        self.assertLessEqual(a_corner, a_str)

    def test_incident_reconstruction_via_core_sim(self):
        metrics = generate_incident_figure()
        self.assertGreater(metrics["delta_t_sim_s"], 0.0)
        self.assertGreater(metrics["delta_v_final_kmh"], 0.0)

    def test_calibration_benchmark_runs(self):
        rows = run_calibration_benchmark(tracks=["monza", "lasvegas"], fetch_live=False)
        self.assertEqual(len(rows), 2)

    def test_modular_web_hub_assets(self):
        import os
        from render.generate_web_hub import build_index_html

        html = build_index_html("output/index.html")
        self.assertIn("tracks/manifest.js", html)
        self.assertIn("static/hub.css", html)
        self.assertIn("static/hub.js", html)
        self.assertIn("CLIENT-SIDE APPROXIMATION", html)
        self.assertTrue(os.path.exists("output/static/hub.css"))
        self.assertTrue(os.path.exists("output/static/hub.js"))
        self.assertTrue(os.path.exists("output/tracks/manifest.json"))
        self.assertTrue(os.path.exists("output/tracks/monza.json"))

    def test_multi_provider_weekend_sessions(self):
        from simulation.session_data import get_session_context, SessionType

        for sess in [
            SessionType.FP1,
            SessionType.FP2,
            SessionType.FP3,
            SessionType.SPRINT_QUALI,
            SessionType.SPRINT,
            SessionType.QUALI,
            SessionType.RACE,
        ]:
            ctx = get_session_context("monza", session_type=sess, fetch_live=False)
            self.assertEqual(ctx.session_type, sess)
            self.assertGreater(ctx.air_density_kg_m3, 0.8)
            self.assertTrue(len(ctx.providers_used) >= 1)

    def test_all_24_calendar_circuits_invariants(self):
        from tracks.calendar import TRACK_REGISTRY, load_circuit

        sim = LapSimulator()
        self.assertEqual(len(TRACK_REGISTRY), 24)
        for key in TRACK_REGISTRY:
            circuit = load_circuit(key, step_m=10.0)
            res = sim.run_simulation(circuit, strategy_mode=StrategyMode.TACTICAL_MANAGED, periodic_speed=True)
            self.assertGreater(res.lap_time_s, 55.0, msg=f"{key} lap time too low")
            self.assertGreaterEqual(float(res.telemetry_df["battery_energy_mj"].min()), 0.0, msg=f"{key} negative SoC")
            self.assertLessEqual(float(res.telemetry_df["battery_energy_mj"].max()), ES_USABLE_CAPACITY_MJ + 1e-6, msg=f"{key} SoC > 4.0 MJ")
            self.assertLessEqual(res.total_energy_harvested_mj, ES_MAX_HARVEST_PER_LAP_MJ + 1e-3, msg=f"{key} harvest > cap")


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Unit tests for FIA 2026 vs. 2027 Power Unit regulation presets."""

import unittest

from physics.constants import get_regulation_spec
from physics.vehicle import F12026Vehicle
from simulation.energy_strategy import StrategyMode
from simulation.lap_sim import LapSimulator
from tracks.calendar import load_circuit


class TestReg2027(unittest.TestCase):
    def test_regulation_specs_values(self):
        s26 = get_regulation_spec(2026)
        self.assertEqual(s26.ice_max_power_kw, 400.0)
        self.assertEqual(s26.mguk_max_deploy_kw, 350.0)
        self.assertEqual(s26.mguk_overtake_deploy_kw, 350.0)
        self.assertEqual(s26.mguk_max_regen_kw, 350.0)
        self.assertEqual(s26.es_usable_capacity_mj, 4.0)

        s27 = get_regulation_spec(2027)
        self.assertEqual(s27.ice_max_power_kw, 420.0)
        self.assertEqual(s27.mguk_max_deploy_kw, 300.0)
        self.assertEqual(s27.mguk_overtake_deploy_kw, 350.0)
        self.assertEqual(s27.mguk_max_regen_kw, 375.0)
        self.assertEqual(s27.es_usable_capacity_mj, 4.5)

        with self.assertRaises(ValueError):
            get_regulation_spec(2030)

    def test_2027_powertrain_deploy_overtake_and_regen_caps(self):
        v27 = F12026Vehicle(reg_year=2027)
        pu = v27.powertrain

        # Standard deployment capped at 300 kW <= 290 km/h
        std_kw, is_taper = pu.get_max_allowed_mguk_boost_kw(250.0, manual_override=False)
        self.assertAlmostEqual(std_kw, 300.0, places=4)
        self.assertFalse(is_taper)

        # Midpoint standard taper (322.5 km/h -> 150 kW)
        mid_kw, is_taper_mid = pu.get_max_allowed_mguk_boost_kw(322.5, manual_override=False)
        self.assertAlmostEqual(mid_kw, 150.0, places=4)
        self.assertTrue(is_taper_mid)

        # Overtake Mode retains 350 kW up to 337 km/h
        ov_kw, is_taper_ov = pu.get_max_allowed_mguk_boost_kw(330.0, manual_override=True)
        self.assertAlmostEqual(ov_kw, 350.0, places=4)
        self.assertFalse(is_taper_ov)

        # Braking regen ceiling reaches 375 kW electrical under heavy high-speed braking
        _, _, regen_elec_kw, _ = pu.calculate_brake_by_wire(
            speed_ms=85.0,
            braking_force_n=35000.0,
            battery_energy_mj=1.0,
            battery_capacity_mj=4.5,
        )
        self.assertAlmostEqual(regen_elec_kw, 375.0, places=3)

    def test_2026_default_regression_and_2027_end_to_end_lap(self):
        circuit = load_circuit("yasmarina", step_m=8.0)

        sim_default = LapSimulator()
        sim_2026 = LapSimulator(reg_year=2026)
        res_def = sim_default.run_simulation(circuit, strategy_mode=StrategyMode.NAIVE_BOOST)
        res_26 = sim_2026.run_simulation(circuit, strategy_mode=StrategyMode.NAIVE_BOOST)

        self.assertAlmostEqual(res_def.lap_time_s, res_26.lap_time_s, places=6)
        self.assertAlmostEqual(res_def.total_energy_harvested_mj, res_26.total_energy_harvested_mj, places=6)
        self.assertAlmostEqual(res_26.initial_battery_energy_mj, 4.0, places=4)

        sim_2027 = LapSimulator(reg_year=2027)
        res_27 = sim_2027.run_simulation(circuit, strategy_mode=StrategyMode.NAIVE_BOOST)
        df27 = res_27.telemetry_df

        self.assertAlmostEqual(res_27.initial_battery_energy_mj, 4.5, places=4)
        self.assertLessEqual(float(df27["mguk_power_kw"].max()), 300.01)
        self.assertAlmostEqual(float(df27["ice_power_kw"].max()), 420.0, places=2)
        self.assertGreater(res_27.total_energy_harvested_mj, res_26.total_energy_harvested_mj)


if __name__ == "__main__":
    unittest.main()

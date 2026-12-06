"""
Unit & Invariant Tests for Empirical Lap Auditing, Race Priors,
Compound Sweeps, CRN Multi-Stint Strategy Simulation, and Residual Audits.
"""
import unittest
import numpy as np
import pandas as pd

from simulation.lap_audit import build_openf1_lap_table, exclusion_summary, flag_laps
from simulation.race_priors import (
    estimate_prior_strength,
    get_circuit_priors,
    neutralisation_periods,
    neutralisation_rates,
    pit_loss_by_circuit,
    pit_stop_losses,
)
from simulation.race_strategy import (
    StrategyAssumptions,
    enumerate_strategies,
    rank_strategies,
    run_circuit_strategy_crn,
    sample_degradation_draws,
    sample_neutralizations,
    sample_offsets,
    sample_pit_losses,
    simulate_strategy_times,
    sweep_degradation_scale,
    sweep_grid,
    sweep_soft_advantage,
)
from simulation.stint_sim import StintSimulator, resolve_compound_params
from tracks.calendar import load_circuit
from calibrate_benchmark import compute_residual_metrics


class TestLapAudit(unittest.TestCase):
    def _sample_laps(self):
        return pd.DataFrame([
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 1, "TotalLaps": 10, "LapTimeS": 95.0, "InLap": False, "OutLap": False, "Compound": "MEDIUM", "Stint": 1, "TyreLife": 1, "TrackStatus": "1", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 2, "TotalLaps": 10, "LapTimeS": 82.0, "InLap": False, "OutLap": False, "Compound": "MEDIUM", "Stint": 1, "TyreLife": 2, "TrackStatus": "1", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 3, "TotalLaps": 10, "LapTimeS": 82.2, "InLap": True, "OutLap": False, "Compound": "MEDIUM", "Stint": 1, "TyreLife": 3, "TrackStatus": "1", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 4, "TotalLaps": 10, "LapTimeS": 102.0, "InLap": False, "OutLap": True, "Compound": "HARD", "Stint": 2, "TyreLife": 1, "TrackStatus": "1", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 5, "TotalLaps": 10, "LapTimeS": 115.0, "InLap": False, "OutLap": False, "Compound": "HARD", "Stint": 2, "TyreLife": 2, "TrackStatus": "14", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 6, "TotalLaps": 10, "LapTimeS": 82.1, "InLap": False, "OutLap": False, "Compound": "INTERMEDIATE", "Stint": 2, "TyreLife": 3, "TrackStatus": "1", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 7, "TotalLaps": 10, "LapTimeS": 82.3, "InLap": False, "OutLap": False, "Compound": "HARD", "Stint": 2, "TyreLife": np.nan, "TrackStatus": "1", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 8, "TotalLaps": 10, "LapTimeS": 82.4, "InLap": False, "OutLap": False, "Compound": "HARD", "Stint": 2, "TyreLife": 5, "TrackStatus": "1", "Deleted": True},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 9, "TotalLaps": 10, "LapTimeS": 99.0, "InLap": False, "OutLap": False, "Compound": "HARD", "Stint": 2, "TyreLife": 6, "TrackStatus": "1", "Deleted": False},
            {"Year": 2026, "Round": 1, "Location": "Monza", "Driver": "1", "LapNumber": 10, "TotalLaps": 10, "LapTimeS": 82.5, "InLap": False, "OutLap": False, "Compound": "HARD", "Stint": 2, "TyreLife": 7, "TrackStatus": "1", "Deleted": False},
        ])

    def test_flag_laps_preserves_rows_and_assigns_reasons(self):
        df = self._sample_laps()
        flagged = flag_laps(df)
        self.assertEqual(len(flagged), len(df))
        expected = [
            "lap_one", "ok", "in_lap", "out_lap", "non_green",
            "non_dry_compound", "missing_tyre_life", "deleted", "slow", "ok",
        ]
        self.assertEqual(flagged["exclude_reason"].tolist(), expected)
        self.assertTrue(bool(flagged.loc[4, "is_sc"]))
        self.assertAlmostEqual(float(exclusion_summary(flagged).sum()), 1.0, places=3)

    def test_build_openf1_lap_table_rebuilds_status_and_stints(self):
        laps = [
            {"driver_number": 16, "lap_number": 1, "lap_duration": 90.0, "is_pit_out_lap": False},
            {"driver_number": 16, "lap_number": 2, "lap_duration": 81.5, "is_pit_out_lap": False},
            {"driver_number": 16, "lap_number": 3, "lap_duration": 110.0, "is_pit_out_lap": False},
            {"driver_number": 16, "lap_number": 4, "lap_duration": 98.0, "is_pit_out_lap": True},
        ]
        stints = [
            {"driver_number": 16, "stint_number": 1, "lap_start": 1, "lap_end": 3, "compound": "SOFT", "tyre_age_at_start": 0},
            {"driver_number": 16, "stint_number": 2, "lap_start": 4, "lap_end": 4, "compound": "HARD", "tyre_age_at_start": 2},
        ]
        rc = [
            {"lap_number": 3, "category": "SafetyCar", "message": "SAFETY CAR DEPLOYED"},
            {"lap_number": 4, "flag": "GREEN", "message": "TRACK CLEAR"},
        ]
        tbl = build_openf1_lap_table(laps, stints, rc, year=2026, round_num=16, location="Monza")
        flagged = flag_laps(tbl)
        self.assertEqual(flagged.loc[1, "exclude_reason"], "ok")
        self.assertEqual(flagged.loc[2, "exclude_reason"], "in_lap")
        self.assertTrue(bool(flagged.loc[2, "is_sc"]))
        self.assertEqual(flagged.loc[3, "Compound"], "HARD")
        self.assertEqual(float(flagged.loc[3, "TyreLife"]), 3.0)


class TestRacePriors(unittest.TestCase):
    def test_pit_stop_loss_and_neutralisation_rates(self):
        rows = []
        for lap in range(1, 13):
            is_in = lap == 6
            is_out = lap == 7
            t = 91.0 if is_in else (93.0 if is_out else 80.0)
            status = "4" if lap in (10, 11) else "1"
            rows.append({
                "Year": 2025, "Round": 1, "Location": "Spa", "Driver": "1",
                "LapNumber": lap, "TotalLaps": 12, "LapTimeS": t,
                "InLap": is_in, "OutLap": is_out, "Compound": "MEDIUM",
                "Stint": 1 if lap <= 6 else 2, "TyreLife": float(lap),
                "TrackStatus": status, "Deleted": False,
            })
        flagged = flag_laps(pd.DataFrame(rows))
        stops = pit_stop_losses(flagged, window=4, min_side=2)
        self.assertEqual(len(stops), 1)
        self.assertAlmostEqual(float(stops.loc[0, "loss"]), (91.0 + 93.0) - 2.0 * 80.0, places=5)

        summary = pit_loss_by_circuit(stops)
        self.assertAlmostEqual(float(summary.loc[0, "median_loss"]), 24.0, places=5)

        periods = neutralisation_periods(flagged)
        self.assertEqual(len(periods), 1)
        self.assertEqual(periods.loc[0, "kind"], "SC")
        self.assertEqual(int(periods.loc[0, "n_laps"]), 2)

        rates = neutralisation_rates(flagged, periods)
        sc_row = rates[rates["kind"] == "SC"].iloc[0]
        self.assertAlmostEqual(float(sc_row["shrunk_rate"]), 1.0, places=5)

    def test_prior_strength_shrinks_uniform_counts(self):
        strength = estimate_prior_strength(np.array([2, 2, 2]), np.array([3, 3, 3]))
        self.assertEqual(strength, 50.0)

    def test_get_circuit_priors_known_and_fallback(self):
        spa = get_circuit_priors("spa")
        self.assertAlmostEqual(spa.pit_loss_median_s, 18.2, places=2)
        unknown = get_circuit_priors("nonexistent_track")
        self.assertAlmostEqual(unknown.pit_loss_median_s, 22.2, places=2)


class TestCompoundPriorsAndCRNStrategy(unittest.TestCase):
    def test_resolve_compound_params_and_stint_sim_sweeps(self):
        p_default = resolve_compound_params("SOFT")
        p_scaled = resolve_compound_params("SOFT", circuit_key="bahrain", alpha_override=-0.25, deg_scale=1.5, use_empirical_beta=True)
        self.assertEqual(p_scaled.alpha, -0.25)
        self.assertGreater(p_scaled.beta, p_default.beta)

        circuit = load_circuit("monza", step_m=5.0)
        stint_sim = StintSimulator()
        r_base = stint_sim.run_stint(circuit, num_laps=3, compound_name="SOFT", random_seed=7)
        r_high = stint_sim.run_stint(circuit, num_laps=3, compound_name="SOFT", random_seed=7, deg_scale=2.0, alpha_override=-0.10)
        self.assertNotEqual(r_base.total_stint_time_s, r_high.total_stint_time_s)

    def test_enumerate_strategies_legality(self):
        strats = enumerate_strategies(total_laps=50, max_stops=2, min_stint=10, step=5)
        self.assertGreater(len(strats), 0)
        for st in strats:
            self.assertEqual(sum(n for _, n in st), 50)
            self.assertGreaterEqual(len({c for c, _ in st}), 2)

    def test_crn_variance_reduction_and_sweeps(self):
        priors = get_circuit_priors("monza")
        rng = np.random.default_rng(123)
        n_draws = 200
        laps = 53
        deg = sample_degradation_draws(n_draws, rng, circuit_key="monza")
        offsets = sample_offsets(n_draws, rng, StrategyAssumptions())
        pit_loss = sample_pit_losses(n_draws, rng, priors)
        neutral = sample_neutralizations(n_draws, laps, rng, priors)

        strats = [(("MEDIUM", 25), ("HARD", 28)), (("SOFT", 15), ("HARD", 38)), (("MEDIUM", 18), ("HARD", 18), ("SOFT", 17))]
        times = simulate_strategy_times(strats, laps, deg, offsets, pit_loss, neutral)
        ranking = rank_strategies(times, strats)
        self.assertEqual(len(ranking), 3)
        self.assertAlmostEqual(float(ranking["p_best"].sum()), 1.0, places=5)

        adv_sweep = sweep_soft_advantage(strats, laps, deg, pit_loss, neutral, [0.1, 0.5, 0.9])
        self.assertEqual(len(adv_sweep), 3)
        deg_sweep = sweep_degradation_scale(strats, laps, deg, offsets, pit_loss, neutral, [0.8, 1.2])
        self.assertEqual(len(deg_sweep), 2)
        grid = sweep_grid(strats, laps, deg, pit_loss, neutral, [0.2, 0.6], [0.8, 1.2])
        self.assertEqual(len(grid), 4)

    def test_run_circuit_strategy_crn_smoke(self):
        ranking, grid = run_circuit_strategy_crn("spa", n_draws=100, step=6, seed=99)
        self.assertGreater(len(ranking), 0)
        self.assertEqual(len(grid), 9)

    def test_compute_residual_metrics(self):
        metrics = compute_residual_metrics([
            {"lap_error_s": 2.0, "speed_error_kmh": -4.0},
            {"lap_error_s": -2.0, "speed_error_kmh": 2.0},
        ])
        self.assertEqual(metrics["n"], 2)
        self.assertAlmostEqual(metrics["lap_mae_s"], 2.0, places=3)
        self.assertAlmostEqual(metrics["lap_bias_s"], 0.0, places=3)
        self.assertAlmostEqual(metrics["vmax_mae_kmh"], 3.0, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

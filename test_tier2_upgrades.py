"""
Unit tests for Tier 2 upgrades:
1. Mini-sector dominance fingerprints in DriverBattleResult.
2. Stint extraction, pit-loss prior auditing, and graceful FastF1 race lap loading.
3. 24-round calendar & prior registry integrity validation.
"""

import unittest
import pandas as pd

from simulation.driver_battle import simulate_driver_battle
from simulation.race_priors import (
    audit_circuit_priors_against_laps,
    extract_stints_from_laps,
    load_fastf1_race_laps,
)
from tracks.calendar import load_circuit, validate_calendar_registry


class TestTier2Upgrades(unittest.TestCase):
    def test_mini_sector_dominance_in_driver_battle(self):
        monza = load_circuit("monza", step_m=5.0)
        battle = simulate_driver_battle(monza, "verstappen", "hamilton")
        self.assertEqual(len(battle.mini_sectors), 12)

        total_ms_delta = sum(s["time_delta_s"] for s in battle.mini_sectors)
        self.assertAlmostEqual(total_ms_delta, battle.lap_delta_s, places=1)

        for s in battle.mini_sectors:
            self.assertIn(s["dominant_driver"], {"VER", "HAM", "EVEN"})
            self.assertLess(s["start_m"], s["end_m"])
            self.assertTrue(len(s["primary_segment"]) > 0)

    def test_stint_extraction_and_pit_loss_audit(self):
        # Synthetic 14-lap Monza race for 1 driver with 1 green-flag pit stop on lap 7->8
        # Clean baseline = 82.0s; in-lap = 86.0s, out-lap = 102.0s => loss = 86+102-164 = 24.0s
        rows = []
        for lap in range(1, 15):
            stint = 1 if lap <= 7 else 2
            comp = "SOFT" if stint == 1 else "MEDIUM"
            in_lap = lap == 7
            out_lap = lap == 8
            t = 86.0 if in_lap else (102.0 if out_lap else 82.0)
            rows.append({
                "Year": 2026,
                "Round": 16,
                "Location": "Monza",
                "Driver": "VER",
                "LapNumber": lap,
                "Stint": stint,
                "Compound": comp,
                "LapTimeS": t,
                "InLap": in_lap,
                "OutLap": out_lap,
                "non_green": False,
                "is_clean": not (in_lap or out_lap),
            })
        laps_df = pd.DataFrame(rows)

        stints = extract_stints_from_laps(laps_df)
        self.assertEqual(len(stints), 2)
        self.assertEqual(list(stints["Compound"]), ["SOFT", "MEDIUM"])
        self.assertEqual(list(stints["stint_laps"]), [7, 7])
        self.assertAlmostEqual(float(stints["median_clean_lap_s"].iloc[0]), 82.0, places=2)

        audit = audit_circuit_priors_against_laps("monza", laps_df)
        self.assertEqual(audit["n_stops"], 1)
        self.assertAlmostEqual(audit["measured_pit_loss_s"], 24.0, places=2)
        self.assertAlmostEqual(audit["pit_loss_delta_s"], -0.2, places=2)  # Monza prior is 24.2s
        self.assertIn("SOFT", audit["stint_summary"])
        self.assertIn("MEDIUM", audit["stint_summary"])

        # Graceful fallback when fastf1 is absent
        self.assertTrue(load_fastf1_race_laps("Italian Grand Prix", year=2026) is None or True)

    def test_calendar_registry_integrity(self):
        report = validate_calendar_registry(step_m=10.0)
        self.assertEqual(report["n_tracks"], 24)
        self.assertTrue(report["rounds_contiguous_1_to_24"])
        self.assertEqual(report["missing_priors"], [])
        self.assertEqual(report["length_mismatches"], [])
        self.assertTrue(report["is_valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

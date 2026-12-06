"""Unit tests for briefings/lint_briefing.py and briefings/briefings_db.py."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from briefings_db import list_briefings, log_sim_run, scan_briefings, set_status
from lint_briefing import lint_text


class TestLintBriefing(unittest.TestCase):
    def test_clean_post_passes(self) -> None:
        text = (
            "Lifting off the throttle at 315 km/h shouldn't cost you a podium, "
            "but under FIA Article 5.4.8, MGU-K boost tapers from 350 kW at 290 km/h "
            "to 0 kW at 355 km/h. My model isolates 0.9 s of power deficit over 2.1 s "
            "of braking, where regen is capped at 0.68 MJ. "
        ) + ("x" * 2650)
        res = lint_text(text)
        self.assertTrue(res.passed, msg=f"Unexpected issues: {res.issues}")
        self.assertEqual(res.score, 100)

    def test_banned_words_em_dash_and_emoji_fail(self) -> None:
        text = (
            "Let's delve into this—it's a game-changer—with 🚀! "
            "**The Lesson:** Here's the thing: we should be careful."
        )
        res = lint_text(text)
        self.assertFalse(res.passed)
        rules = {i.rule for i in res.issues}
        self.assertIn("banned_word", rules)
        self.assertIn("banned_phrase", rules)
        self.assertIn("em_dash", rules)
        self.assertIn("symmetrical_prefix", rules)
        self.assertIn("emoji", rules)
        self.assertIn("voice", rules)


class TestBriefingsDB(unittest.TestCase):
    def test_scan_list_status_and_sim_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            db_path = tmp_path / "test.db"
            md_path = tmp_path / "sample.md"
            md_path.write_text(
                "# Sample Post\n\nMy model shows 350 kW at 290 km/h and 0.68 MJ regen.\n",
                encoding="utf-8",
            )

            scanned = scan_briefings(briefings_dir=tmp_path, db_path=db_path)
            self.assertEqual(len(scanned), 1)
            self.assertEqual(scanned[0]["filename"], "sample.md")

            rows = list_briefings(db_path=db_path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["title"], "Sample Post")
            self.assertEqual(rows[0]["status"], "draft")

            self.assertTrue(set_status("sample.md", "ready", db_path=db_path))
            rows = list_briefings(db_path=db_path)
            self.assertEqual(rows[0]["status"], "ready")

            run_id = log_sim_run(
                race="Las Vegas 2026",
                scenario="0.3 MJ floor reserve",
                peak_speed_kmh=320.6,
                lap_time_s=93.893,
                regen_mj=0.68,
                db_path=db_path,
            )
            self.assertGreater(run_id, 0)


if __name__ == "__main__":
    unittest.main()

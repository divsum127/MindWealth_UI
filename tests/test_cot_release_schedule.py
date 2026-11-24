"""COT freshness note follows the release schedule, not a day-count lag (Rohit 15 Oct item 1h)."""

import unittest

from src.macro_intelligence.data.source_freshness import cot_release_schedule


class CotReleaseScheduleTest(unittest.TestCase):
    def test_midweek_note_has_position_release_and_next_release(self):
        s = cot_release_schedule("2026-10-14", "2026-10-06")
        self.assertEqual(s["release_date"], "2026-10-09")
        self.assertEqual(s["next_release"], "2026-10-16")
        self.assertEqual(s["missed_releases"], 0)
        self.assertEqual(s["data_status"], "CURRENT")
        self.assertIn("positions as of Tue 6 Oct, released Fri 9 Oct, next release Fri 16 Oct", s["note"])
        self.assertNotIn("lag", s["note"])

    def test_friday_run_before_release_is_not_missed(self):
        s = cot_release_schedule("2026-10-16", "2026-10-06")
        self.assertEqual(s["missed_releases"], 0)
        self.assertEqual(s["next_release"], "2026-10-16")

    def test_missed_release_after_friday_passes(self):
        s = cot_release_schedule("2026-10-17", "2026-10-06")
        self.assertEqual(s["missed_releases"], 1)
        self.assertEqual(s["data_status"], "MISSED_RELEASE")
        self.assertIn("MISSED RELEASE", s["note"])

    def test_two_missed_releases(self):
        self.assertEqual(cot_release_schedule("2026-10-27", "2026-10-06")["missed_releases"], 2)

    def test_no_position_date(self):
        self.assertEqual(cot_release_schedule("2026-10-14", None)["data_status"], "NO_DATA")


if __name__ == "__main__":
    unittest.main()

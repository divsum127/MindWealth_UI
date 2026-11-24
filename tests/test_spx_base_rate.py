"""Base rate next to every combo hit rate (MR-033, Rohit 15 Oct 3b)."""

import unittest

import pandas as pd

from src.macro_intelligence.claude.nightly_briefing import no_combo_sentence
from src.macro_intelligence.engine.hit_rates import spx_base_rate


class SpxBaseRateTest(unittest.TestCase):
    def setUp(self):
        idx = pd.date_range("2020-01-03", periods=60, freq="W-FRI")
        # rises every week except a flat-then-down stretch
        vals = [100 + i for i in range(40)] + [139 - i for i in range(20)]
        self.s = pd.Series(vals, index=idx, dtype=float)

    def test_up_and_down_shares_exclude_flat_weeks(self):
        up = spx_base_rate(self.s, "spx_1w", True)
        down = spx_base_rate(self.s, "spx_1w", False)
        self.assertEqual(up["base_n"], 59)
        # 39 up weeks, 19 down weeks, 1 flat week that counts as neither
        self.assertAlmostEqual(up["base_rate"], round(39 / 59, 4))
        self.assertAlmostEqual(down["base_rate"], round(19 / 59, 4))

    def test_window_limits_sample(self):
        r = spx_base_rate(self.s, "spx_1w", True, start="2020-01-03", end="2020-06-26")
        self.assertEqual(r["base_rate"], 1.0)
        self.assertEqual(r["base_end"], "2020-06-26")

    def test_no_combo_sentence_only_when_nothing_active(self):
        base = {"spx_base_rate_3m": {"base_rate": 0.70, "base_avg_return": 2.4, "base_n": 1900,
                                     "base_start": "1990-01-05", "base_end": "2026-07-10"}}
        self.assertIn("no directional tilt", no_combo_sentence({**base, "active_combos": []}))
        self.assertIsNone(no_combo_sentence({**base, "active_combos": [{"combo": "F"}]}))


if __name__ == "__main__":
    unittest.main()

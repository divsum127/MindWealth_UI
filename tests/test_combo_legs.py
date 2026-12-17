"""Leg table passed to the nightly brief (Rohit 15 Oct 5b): counts and gates come from code."""

import unittest
from unittest.mock import patch

from src.macro_intelligence.engine import combo_legs


def _readings():
    return {
        "NFCI": {"raw_value": -0.494, "signal_tier": "NORMAL"},
        "HY": {"raw_value": 3.16, "signal_tier": "NORMAL", "pctile_rank_3yr": 65.0},
        "WALCL": {"raw_value": 0.10, "signal_tier": "NORMAL"},
        "CNH": {"raw_value": -0.24, "signal_tier": "NORMAL"},
        "WTI": {"raw_value": -6.24, "signal_tier": "RARE"},
        "VIX": {"raw_value": 16.93, "signal_tier": "NORMAL", "pctile_rank_3yr": 58.0},
        "VXTS": {"raw_value": 1.11, "signal_tier": "RARE"},
        "CFTC": {"raw_value": -415909.9, "signal_tier": "NORMAL", "pctile_rank_3yr": 19.2},
        "CPI": {"raw_value": 0.0, "signal_tier": "NORMAL"},
        "CAPE": {"raw_value": 41.84, "signal_tier": "EXTREME"},
    }


class ComboLegTableTest(unittest.TestCase):
    def setUp(self):
        p0 = patch.object(combo_legs, "_hy_change_bps", return_value=20.0)
        p3 = patch.object(combo_legs, "spx_near_52w_high", return_value=True)
        p0.start(); p3.start()
        self.addCleanup(p0.stop); self.addCleanup(p3.stop)
        p1 = patch.object(combo_legs, "_hy_4wk_change_bps", return_value=46.0)
        p2 = patch.object(combo_legs, "_spx_weekly_state", return_value={"above": True, "was_below_prior_week": False, "weekly_gain_pct": 0.5, "pct_vs_wma": 8.9})
        p1.start(); p2.start()
        self.addCleanup(p1.stop); self.addCleanup(p2.stop)
        self.rows = {r["combo"]: r for r in combo_legs.build_combo_leg_table("2026-10-14", _readings())}

    def test_c_counts_flat_walcl(self):
        c = self.rows["C"]
        self.assertEqual((c["legs_met"], c["legs_required"]), (1, 3))
        self.assertEqual(c["nearest_unmet_leg"]["leg"], "CPI surprise")

    def test_g_counts_vix_and_hy_widening(self):
        g = self.rows["G1"]
        self.assertEqual(g["legs_met"], 2)
        self.assertEqual(g["nearest_unmet_leg"]["leg"], "VXTS")
        self.assertAlmostEqual(g["nearest_unmet_leg"]["distance_to_gate"], 0.11, places=2)
        g2 = self.rows["G2"]
        self.assertEqual(g2["legs_met"], 1)   # HY 13w +20 < 40, VXTS 1.11 >= 1.05, VIX ok

    def test_e_two_of_three_and_direction_labels(self):
        # Flag mode: CAPE + NFCI not tight are the gate; CFTC is a side flag (19th, not met).
        self.assertEqual(self.rows["E"]["legs_met"], 2)
        self.assertFalse(self.rows["E"]["side_flag"]["met"])
        self.assertTrue(self.rows["B"]["direction"].startswith("BULLISH"))
        self.assertIn("EASY MONEY", self.rows["A"]["direction"])

    def test_every_combo_present(self):
        self.assertEqual(sorted(self.rows), ["A", "B", "C", "D", "D_CONF", "E", "F", "G1", "G2"])


if __name__ == "__main__":
    unittest.main()

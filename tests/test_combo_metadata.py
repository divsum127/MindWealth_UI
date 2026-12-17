"""Combo hit-rate metadata — horizons and direction."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.macro_intelligence.engine.combo_metadata import (
    combo_bullish,
    combo_fed_cycle_slice_stats,
    combo_hit_rate_stats,
    combo_primary_horizon,
    combo_show_hit_rate,
    format_hit_rate_display,
    horizon_display_label,
    min_episodes_for_hit_rate,
)


class TestComboMetadata(unittest.TestCase):
    def test_combo_e_bearish_12m(self) -> None:
        self.assertFalse(combo_bullish("E"))
        self.assertEqual(combo_primary_horizon("E"), "spx_12m")
        self.assertEqual(horizon_display_label("spx_12m"), "12M")

    def test_combo_g_no_hit_rate(self) -> None:
        # Rohit 30 Nov: G1/G2 replace G; their evidence lives in g_signals / combo_cards.
        for g in ("G1", "G2"):
            self.assertIsNone(combo_bullish(g))
            self.assertFalse(combo_show_hit_rate(g))

    def test_combo_b_bullish_3m(self) -> None:
        self.assertTrue(combo_bullish("B"))
        self.assertEqual(combo_primary_horizon("B"), "spx_3m")

    def test_combo_b_uses_episodes_not_raw_weekly_rows(self) -> None:
        """macro_tasks 3a.2: the 274 was weekly rows (WATCH included). B is now de-duplicated 3-of-3
        fire episodes; with 3 genuine episodes it shows no hit rate (5-episode display floor)."""
        from unittest.mock import patch

        with patch(
            "src.macro_intelligence.engine.combo_metadata.raw_hit_rate",
            side_effect=AssertionError("card data must not query raw weekly rows"),
        ):
            stats = combo_hit_rate_stats("B")
        self.assertNotEqual(stats.get("n_obs_primary"), 274)
        self.assertEqual(stats["n_episodes"], len(stats["episodes"]))
        self.assertTrue(all(e["start"] for e in stats["episodes"]))
        if stats["n_obs_primary"] < 5:
            self.assertTrue(stats["insufficient_episodes"])
            self.assertIsNone(stats["hit_rate_primary"])

    def test_combo_d_1w_horizon(self) -> None:
        self.assertEqual(combo_primary_horizon("D"), "spx_1w")
        self.assertEqual(horizon_display_label("spx_1w"), "1W")

    def test_combo_d_uses_validated_production_score(self) -> None:
        stats = combo_hit_rate_stats("D")
        self.assertEqual(stats["n_obs_primary"], 46)
        self.assertAlmostEqual(stats["hit_rate_primary"], 0.5652)
        self.assertAlmostEqual(stats["avg_return_primary"], -0.3499)
        # macro_tasks 3a.1: a frozen panel that has not passed rules b-e is PROVISIONAL.
        self.assertEqual(stats["publication_status"], "PROVISIONAL")
        self.assertEqual(format_hit_rate_display(stats), ("56.5% (1W) n=46", "-0.3% (1W)"))

    def test_combo_e_suppresses_metric_until_mr004_is_resolved(self) -> None:
        stats = combo_hit_rate_stats("E")
        self.assertEqual(stats["publication_status"], "PENDING")
        self.assertIsNone(stats["hit_rate_primary"])
        self.assertIsNone(stats["avg_return_primary"])
        self.assertEqual(format_hit_rate_display(stats), ("pending", "pending"))

    def test_combo_c_min_episodes_config(self) -> None:
        self.assertEqual(min_episodes_for_hit_rate("C"), 5)

    def test_format_hit_rate_insufficient_episodes(self) -> None:
        stats = {
            "show_hit_rate": True,
            "insufficient_episodes": True,
            "n_obs_primary": 4,
            "min_episodes_required": 5,
        }
        hr, avg = format_hit_rate_display(stats)
        self.assertEqual(hr, "insufficient episodes")
        self.assertEqual(avg, "—")

    def test_combo_c_hit_rate_stats_insufficient_when_few_fires(self) -> None:
        from unittest.mock import patch

        with patch(
            "src.macro_intelligence.engine.episodes.episode_hit_rate",
            return_value={"hit_rate": 0.0, "n_obs": 4, "n_episodes": 4, "fire_rows": 7,
                          "avg_return": 17.8, "median_return": 17.8, "period": None},
        ):
            stats = combo_hit_rate_stats("C")
        self.assertTrue(stats.get("insufficient_episodes"))
        self.assertIsNone(stats.get("hit_rate_primary"))
        self.assertEqual(stats.get("n_obs_primary"), 4)
        hr, avg = format_hit_rate_display(stats)
        self.assertEqual(hr, "insufficient episodes")

    def test_combo_d_fed_cycle_slices_qe_usable(self) -> None:
        stats = combo_fed_cycle_slice_stats("D")
        self.assertIsNotNone(stats)
        assert stats is not None
        self.assertEqual(stats["min_episodes"], 9)
        by_regime = {s["fed_cycle"]: s for s in stats["slices"]}
        self.assertEqual(by_regime["CUTTING_LATE"]["verdict"], "USE")
        self.assertEqual(by_regime["HIKING_LATE"]["verdict"], "USE")
        qe = by_regime["QE"]
        self.assertEqual(qe["verdict"], "USE")
        qe_1w = qe["horizons"]["spx_1w"]
        self.assertEqual(qe_1w["n"], 9)
        self.assertAlmostEqual(qe_1w["hit_rate"], 0.4444, places=4)
        self.assertAlmostEqual(qe_1w["avg_return"], 0.649, places=3)
        self.assertEqual(qe_1w["label"], "1W")

    def test_combo_b_no_fed_cycle_slices(self) -> None:
        self.assertIsNone(combo_fed_cycle_slice_stats("B"))


if __name__ == "__main__":
    unittest.main()

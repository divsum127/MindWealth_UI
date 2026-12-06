"""SSI 3-layer superindex tests."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.sentiment_superindex.engine.superindex import (
    build_layer1,
    build_layer2,
    build_layer3,
    build_superindex,
)


def _flat_series(value: float, days: int = 400) -> pd.Series:
    idx = pd.bdate_range("2020-01-01", periods=days)
    return pd.Series([value] * days, index=idx, dtype=float)


class TestSSISuperindex(unittest.TestCase):
    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_superindex_equals_weighted_layer_scores(self, mock_load):
        mock_load.return_value = {
            "aaii_spread": _flat_series(10.0),
            "naaim_exposure": _flat_series(80.0),
            "put_call_ema": _flat_series(0.85),
            "cnn_fg": _flat_series(50.0),
            "pct_above_200dma": _flat_series(55.0),
            "mcclellan": _flat_series(5.0),
            "nh_nl_ratio": _flat_series(0.6),
            "hyg_lqd": _flat_series(0.72),
            "skew": _flat_series(130.0),
            "vix_ratio": _flat_series(1.0),
            "rbsa_cta": _flat_series(0.4),
            "cftc_fm_net": _flat_series(100_000.0),
            "cftc_rm_net": _flat_series(200_000.0),
            "rm_fm_div": _flat_series(30.0),
        }

        result = build_superindex("2021-06-01")
        layers = result["layers"]
        expected = (
            0.40 * layers["layer1"]["score"]
            + 0.35 * layers["layer2"]["score"]
            + 0.25 * layers["layer3"]["score"]
        )
        self.assertAlmostEqual(result["ssi_level"], expected, places=6)

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_layer_builders_return_zscore_components(self, mock_load):
        mock_load.return_value = {
            "aaii_spread": _flat_series(12.0),
            "naaim_exposure": _flat_series(75.0),
            "put_call_ema": _flat_series(0.85),
            "cnn_fg": _flat_series(40.0),
            "pct_above_200dma": _flat_series(60.0),
            "mcclellan": _flat_series(8.0),
            "nh_nl_ratio": _flat_series(0.7),
            "hyg_lqd": _flat_series(0.71),
            "skew": _flat_series(125.0),
            "vix_ratio": _flat_series(0.98),
            "rbsa_cta": _flat_series(0.35),
            "cftc_fm_net": _flat_series(90_000.0),
            "cftc_rm_net": _flat_series(180_000.0),
            "rm_fm_div": _flat_series(27.0),
        }

        l1 = build_layer1("2021-06-01")
        self.assertIsNotNone(l1["score"])
        self.assertNotIn("pct_above_200dma", l1["components"])
        self.assertIn("put_call_ema", l1["components"])
        l2 = build_layer2("2021-06-01")
        self.assertIn("pct_above_200dma", l2["components"])
        for comp in l1["components"].values():
            self.assertIn("norm", comp)
            self.assertIn("raw", comp)
            self.assertIn("contribution", comp)

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_component_contributions_sum_to_layer_score(self, mock_load):
        mock_load.return_value = {
            "aaii_spread": _flat_series(12.0),
            "naaim_exposure": _flat_series(75.0),
            "put_call_ema": _flat_series(0.85),
            "cnn_fg": _flat_series(40.0),
            "pct_above_200dma": _flat_series(60.0),
            "mcclellan": _flat_series(8.0),
            "nh_nl_ratio": _flat_series(0.7),
            "hyg_lqd": _flat_series(0.71),
            "skew": _flat_series(125.0),
            "vix_ratio": _flat_series(0.98),
            "rbsa_cta": _flat_series(0.35),
            "cftc_fm_net": _flat_series(90_000.0),
            "cftc_rm_net": _flat_series(180_000.0),
            "rm_fm_div": _flat_series(27.0),
        }

        l1 = build_layer1("2021-06-01")
        contrib_sum = sum(
            float(comp["contribution"])
            for comp in l1["components"].values()
            if comp.get("contribution") is not None
        )
        self.assertAlmostEqual(l1["score"], contrib_sum, places=4)
        self.assertAlmostEqual(
            l1["components"]["aaii_spread"]["effective_weight"],
            l1["signal_coverage"]["effective_weights"]["aaii_spread"],
            places=4,
        )

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_layer1_missing_put_call_redistributes_under_cap(self, mock_load):
        """Without put/call: AAII and CNN may not absorb (Rohit 12 Oct items 12/14), NAAIM takes
        up to 1.5x its 35% (52.5%), and the 2.5% that cannot be placed shrinks Layer 1."""
        mock_load.return_value = {
            "aaii_spread": _flat_series(10.0),
            "naaim_exposure": _flat_series(80.0),
            "cnn_fg": _flat_series(50.0),
            "pct_above_200dma": _flat_series(55.0),
            "mcclellan": _flat_series(5.0),
            "nh_nl_ratio": _flat_series(0.6),
            "hyg_lqd": _flat_series(0.72),
            "skew": _flat_series(130.0),
            "vix_ratio": _flat_series(1.0),
            "rbsa_cta": _flat_series(0.4),
            "cftc_fm_net": _flat_series(100_000.0),
            "cftc_rm_net": _flat_series(200_000.0),
            "rm_fm_div": _flat_series(30.0),
        }

        l1 = build_layer1("2021-06-01")
        cov = l1["signal_coverage"]
        self.assertEqual(cov["configured_count"], 4)
        self.assertEqual(cov["available_count"], 3)
        self.assertTrue(cov["weights_renormalized"])
        self.assertEqual(cov["missing"], ["put_call_ema"])
        self.assertAlmostEqual(cov["effective_weights"]["aaii_spread"], 0.30, places=4)
        self.assertAlmostEqual(cov["effective_weights"]["naaim_exposure"], 0.525, places=4)
        self.assertAlmostEqual(cov["effective_weights"]["cnn_fg"], 0.15, places=4)
        self.assertEqual(cov["effective_weights"]["put_call_ema"], 0.0)
        self.assertAlmostEqual(cov["layer_share"], 0.975, places=4)
        self.assertAlmostEqual(cov["unplaced_weight"], 0.025, places=4)

        norms = {k: v["norm"] for k, v in l1["components"].items() if v.get("norm") is not None}
        expected = (
            0.30 * norms["aaii_spread"]
            + 0.525 * norms["naaim_exposure"]
            + 0.15 * norms["cnn_fg"]
        ) / 0.975
        self.assertAlmostEqual(l1["score"], expected, places=6)

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_composite_uses_norm_not_raw(self, mock_load):
        """Layer scores must come from normalized values, not raw inputs."""
        idx = pd.bdate_range("2020-01-01", periods=400)
        hyg = pd.Series(np.linspace(0.65, 0.80, len(idx)), index=idx)
        mock_load.return_value = {
            "aaii_spread": _flat_series(5.0),
            "naaim_exposure": _flat_series(70.0),
            "put_call_ema": _flat_series(0.85),
            "cnn_fg": _flat_series(45.0),
            "pct_above_200dma": _flat_series(50.0),
            "mcclellan": _flat_series(3.0),
            "nh_nl_ratio": _flat_series(0.55),
            "hyg_lqd": hyg,
            "skew": _flat_series(128.0),
            "vix_ratio": _flat_series(1.02),
            "rbsa_cta": _flat_series(0.5),
            "cftc_fm_net": _flat_series(80_000.0),
            "cftc_rm_net": _flat_series(160_000.0),
            "rm_fm_div": _flat_series(24.0),
        }

        result = build_superindex("2021-06-01")
        hyg_norm = result["layers"]["layer2"]["components"]["hyg_lqd"]["norm"]
        hyg_raw = result["layers"]["layer2"]["components"]["hyg_lqd"]["raw"]
        self.assertNotAlmostEqual(hyg_norm, hyg_raw, places=2)

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_layer_signal_coverage_when_input_missing(self, mock_load):
        series = {
            "aaii_spread": _flat_series(12.0),
            "naaim_exposure": _flat_series(75.0),
            "cnn_fg": _flat_series(40.0),
            "pct_above_200dma": _flat_series(60.0),
            "mcclellan": _flat_series(8.0),
            "nh_nl_ratio": _flat_series(0.7),
            "hyg_lqd": _flat_series(0.71),
            "skew": _flat_series(125.0),
            "vix_ratio": _flat_series(0.98),
            "rbsa_cta": _flat_series(0.35),
            "cftc_fm_net": _flat_series(90_000.0),
            "cftc_rm_net": _flat_series(180_000.0),
            "rm_fm_div": _flat_series(27.0),
        }
        mock_load.return_value = series

        l1 = build_layer1("2021-06-01")
        coverage = l1["signal_coverage"]
        self.assertEqual(coverage["configured_count"], 4)
        self.assertEqual(coverage["available_count"], 3)
        self.assertTrue(coverage["weights_renormalized"])
        self.assertEqual(coverage["missing"], ["put_call_ema"])
        # AAII keeps its nominal 30%: it may not absorb a Layer 1 loss (SSI_CONFIG redistribution).
        self.assertEqual(coverage["effective_weights"]["aaii_spread"], 0.30)
        self.assertEqual(coverage["effective_weights"]["put_call_ema"], 0.0)


if __name__ == "__main__":
    unittest.main()


class TestComputeSsiAtDateSuperindexReuse(unittest.TestCase):
    """Passing a prebuilt superindex must change nothing but the number of builds.

    `build_positioning_payload` builds the composite and then asks for the percentile, which used
    to build an identical composite a second time. That doubled the cost of every date in
    `scripts/rebuild_ssi_history.py`'s 3,196-date loop.
    """

    def test_prebuilt_superindex_matches_internal_build(self) -> None:
        from unittest.mock import patch

        from src.sentiment_superindex.engine.ssi_score import compute_ssi_at_date
        from src.sentiment_superindex.engine.superindex import build_superindex

        as_of = "2026-08-14"
        prebuilt = build_superindex(as_of)

        level_a, pctile_a, comps_a = compute_ssi_at_date(as_of)
        with patch(
            "src.sentiment_superindex.engine.ssi_score.build_superindex"
        ) as mock_build:
            level_b, pctile_b, comps_b = compute_ssi_at_date(as_of, superindex=prebuilt)
        mock_build.assert_not_called()

        self.assertEqual(level_a, level_b)
        self.assertEqual(pctile_a, pctile_b)
        self.assertEqual(sorted(comps_a.keys()), sorted(comps_b.keys()))


class TestRohit12OctWeightingAndSign(unittest.TestCase):
    """Rohit 12 Oct 2026: RM directional (item 10), redistribution cap and shrink (items 11/12/14)."""

    @staticmethod
    def _series(rm_last: float = 200_000.0) -> dict[str, pd.Series]:
        idx = pd.bdate_range("2020-01-01", periods=400)
        rm = pd.Series(np.linspace(100_000.0, 200_000.0, len(idx)), index=idx)
        rm.iloc[-1] = rm_last
        return {
            "aaii_spread": _flat_series(10.0),
            "naaim_exposure": _flat_series(80.0),
            "put_call_ema": _flat_series(0.85),
            "cnn_fg": _flat_series(50.0),
            "pct_above_200dma": _flat_series(55.0),
            "mcclellan": _flat_series(5.0),
            "nh_nl_ratio": _flat_series(0.6),
            "hyg_lqd": _flat_series(0.72),
            "skew": _flat_series(130.0),
            "vix_ratio": _flat_series(1.0),
            "rbsa_cta": _flat_series(0.4),
            "cftc_fm_net": _flat_series(100_000.0),
            "cftc_rm_net": rm,
            "rm_fm_div": _flat_series(30.0),
        }

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_above_average_real_money_long_contributes_negative(self, mock_load):
        series = self._series(rm_last=260_000.0)
        mock_load.return_value = series
        as_of = series["cftc_rm_net"].index[-1] + pd.Timedelta(days=3)
        rm = build_layer3(as_of)["components"]["cftc_rm_net"]
        self.assertGreater(rm["z_raw"], 0, "RM is above its history: raw z positive")
        self.assertLess(rm["norm"], 0, "...and it must vote long (negative)")
        self.assertLess(rm["contribution"], 0)
        self.assertTrue(rm["sign_flipped"])
        self.assertAlmostEqual(rm["norm"], -rm["z_raw"], places=3)

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_rbsa_never_absorbs_cot_weight_and_layer_shrinks(self, mock_load):
        series = self._series()
        for key in ("cftc_fm_net", "cftc_rm_net", "rm_fm_div"):
            series.pop(key)
        mock_load.return_value = series
        result = build_superindex("2021-06-01")
        l3 = result["layers"]["layer3"]
        cov = l3["signal_coverage"]
        self.assertAlmostEqual(cov["effective_weights"]["rbsa_cta"], 0.15, places=4)
        self.assertAlmostEqual(cov["layer_share"], 0.15, places=4)

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_missing_naaim_goes_to_put_call_only_up_to_its_cap(self, mock_load):
        series = self._series()
        series.pop("naaim_exposure")
        mock_load.return_value = series
        result = build_superindex("2021-06-01")
        cov = result["layers"]["layer1"]["signal_coverage"]
        self.assertAlmostEqual(cov["effective_weights"]["aaii_spread"], 0.30, places=4)
        self.assertAlmostEqual(cov["effective_weights"]["cnn_fg"], 0.15, places=4)
        self.assertAlmostEqual(cov["effective_weights"]["put_call_ema"], 0.30, places=4)
        self.assertAlmostEqual(cov["unplaced_weight"], 0.25, places=4)
        layers = result["layers"]
        expected = (
            0.40 * 0.75 * layers["layer1"]["score"]
            + 0.35 * layers["layer2"]["score"]
            + 0.25 * layers["layer3"]["score"]
        )
        self.assertAlmostEqual(result["ssi_level"], expected, places=6)
        self.assertAlmostEqual(layers["layer1"]["effective_weight"], 0.30, places=4)

    def test_insufficient_history_is_not_a_zero(self):
        from src.sentiment_superindex.engine.superindex import normalize_component

        short = pd.Series([1.0, 2.0, 3.0])
        self.assertIsNone(normalize_component("rm_fm_div", 0.0, short, 3.0))

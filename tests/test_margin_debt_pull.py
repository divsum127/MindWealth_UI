"""Tests for margin debt FRED pull."""

from __future__ import annotations

import sys
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.sentiment_superindex.data.margin_debt_pull import FRED_SERIES_IDS, fetch_margin_debt
from src.sentiment_superindex.data.pull_all import load_all_series


class TestMarginDebtPull(unittest.TestCase):
    @patch("src.sentiment_superindex.data.margin_debt_pull.save_cached_series")
    @patch("src.sentiment_superindex.data.margin_debt_pull._fetch_fred_margin_debt")
    def test_fetch_margin_debt_returns_live_rows_when_a_source_exists(
        self, mock_live, mock_save
    ) -> None:
        """If a real source is ever wired in, its rows come through under the right name.

        `save_cached_series` is patched because `fetch_margin_debt` writes to the real cache path
        on success — without this, the mock row lands in
        `macro_intelligence/data/ssi/margin_debt.csv` as if it were data.
        """
        mock_live.return_value = pd.Series([110.0], index=pd.DatetimeIndex(["2020-02-01"]))
        s = fetch_margin_debt()
        self.assertEqual(len(s), 1)
        self.assertEqual(s.name, "margin_debt")
        mock_save.assert_called_once()

    def test_fetch_margin_debt_is_quarantined(self) -> None:
        """No source is configured today, so the pull must return nothing.

        Guards the 2026-09-03 quarantine: the old fallback returned MDSP (mortgage debt service
        as a share of disposable income, quarterly) under the name ``margin_debt``. Serving a
        wrong series is worse than serving none, and the mislabelled cache must not leak back in.
        """
        self.assertEqual(FRED_SERIES_IDS, ())
        s = fetch_margin_debt()
        self.assertTrue(s.empty)

    def test_quarantined_cache_is_not_read(self) -> None:
        """Even with a populated cache file on disk, the pull stays empty."""
        with patch("src.sentiment_superindex.data.margin_debt_pull.load_cached_series") as mock_cache:
            mock_cache.return_value = pd.Series([100.0], index=pd.DatetimeIndex(["2020-01-01"]))
            s = fetch_margin_debt()
        mock_cache.assert_not_called()
        self.assertTrue(s.empty)

    def test_load_all_series_includes_margin_debt(self) -> None:
        """`load_all_series` exposes whatever `fetch_margin_debt` returns, under `margin_debt`.

        Every loader is patched where `pull_all` looks it up (it imports them by name), so the
        test needs no network or data files. `_CACHE` is swapped out so the stub series do not
        leak into later tests.
        """
        margin = pd.Series([1.0], index=pd.DatetimeIndex(["2020-01-01"]), name="margin_debt")
        stubbed = [
            "hyg_lqd_4w_change_pct",
            "rbsa_cta_equity_exposure",
            "load_cnn_series",
            "vix_ratio_series",
            "fetch_aaii_spread",
            "fetch_naaim_exposure",
            "fetch_put_call_ema",
            "fetch_pct_above_200dma",
            "fetch_mcclellan_oscillator",
            "fetch_skew",
            "fetch_nh_nl_ratio",
            "fetch_cftc_fast_money_net",
            "fetch_cftc_asset_manager_net",
            "rm_fm_divergence_series",
            "refresh_cftc_zip_if_stale",
        ]
        mod = "src.sentiment_superindex.data.pull_all"
        with ExitStack() as stack:
            stack.enter_context(patch(f"{mod}._CACHE", {}))
            for name in stubbed:
                stack.enter_context(patch(f"{mod}.{name}", return_value=pd.Series(dtype=float)))
            stack.enter_context(patch(f"{mod}.fetch_margin_debt", return_value=margin))
            loaded = load_all_series(force=True)
            self.assertIs(loaded["margin_debt"], margin)


if __name__ == "__main__":
    unittest.main()

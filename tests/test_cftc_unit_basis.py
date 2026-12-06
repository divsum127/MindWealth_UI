"""The 2023-05-02 CFTC unit seam: restatement and the standing break test.

CFTC redefined the "S&P 500 Consolidated" line on 2023-05-02 -- before it was big-contract
($250) equivalents with micro excluded, after it is E-mini ($50) equivalents with micro
included. The published series therefore scales ~5x in one week and no rolling window spanning
that date is rankable. Fixture rows are the real CFTC prints for the two weeks either side.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.macro_intelligence.data.cftc_pull import (  # noqa: E402
    _emini_equivalent_series,
    _positioning_series,
    _stitch_legacy_consolidated_net,
    detect_unit_break,
)

FIXTURE = Path(__file__).parent / "fixtures" / "cftc" / "tff_unit_break_sample.csv"
PLAIN_FIXTURE = Path(__file__).parent / "fixtures" / "cftc" / "tff_sample.csv"
PRE = pd.Timestamp("2023-04-25")
POST = pd.Timestamp("2023-05-02")


class TestCftcUnitBasis(unittest.TestCase):
    def setUp(self):
        self.df = pd.read_csv(FIXTURE)

    def test_published_consolidated_line_carries_the_seam(self):
        """Baseline: the seam is in the source, not introduced by our parsing."""
        fm = _stitch_legacy_consolidated_net(self.df, asset_manager=False)
        self.assertAlmostEqual(fm.loc[PRE], -95014.0)
        self.assertAlmostEqual(fm.loc[POST], -457123.0)
        self.assertGreater(abs(fm.loc[POST] / fm.loc[PRE]), 4.5)

    def test_restated_series_is_continuous_across_the_seam(self):
        fm = _emini_equivalent_series(self.df, asset_manager=False)
        # E-mini net + micro net / 10, both weeks in the same unit.
        self.assertAlmostEqual(fm.loc[PRE], (142442 - 617508) + (142555 - 76601) / 10)
        self.assertAlmostEqual(fm.loc[POST], (134979 - 602843) + (168099 - 60691) / 10)
        self.assertLess(abs(fm.loc[POST] / fm.loc[PRE]), 1.1)

    def test_restated_matches_published_consolidated_after_the_change(self):
        """Post-2023 the restatement must reproduce CFTC's own number, not merely be smooth."""
        for asset_manager in (False, True):
            restated = _emini_equivalent_series(self.df, asset_manager=asset_manager)
            published = _stitch_legacy_consolidated_net(self.df, asset_manager=asset_manager)
            self.assertLessEqual(abs(restated.loc[POST] - published.loc[POST]), 1.0)

    def test_pre_change_restatement_is_five_times_the_published_line(self):
        """Big-contract equivalents -> E-mini equivalents is a factor of five, plus micro."""
        rm = _emini_equivalent_series(self.df, asset_manager=True)
        published = _stitch_legacy_consolidated_net(self.df, asset_manager=True)
        ratio = rm.loc[PRE] / published.loc[PRE]
        self.assertGreater(ratio, 4.9)
        self.assertLess(ratio, 5.2)

    def test_open_interest_uses_the_same_basis(self):
        oi = _emini_equivalent_series(self.df, open_interest=True)
        self.assertAlmostEqual(oi.loc[POST], 2276183 + 284500 / 10)
        self.assertLess(oi.loc[POST] / oi.loc[PRE], 1.1)

    def test_detect_unit_break_flags_the_published_series(self):
        published = pd.DataFrame(
            {
                "open_interest": [453159.0, 2304633.0],
                "fm_net": [-95014.0, -457123.0],
                "rm_net": [116895.0, 594746.0],
            },
            index=[PRE, POST],
        )
        breaks = detect_unit_break(published)
        self.assertEqual(len(breaks), 1)
        self.assertEqual(breaks[0]["date"], "2023-05-02")
        self.assertGreater(breaks[0]["common_factor"], 4.5)

    def test_detect_unit_break_ignores_a_large_but_disagreeing_move(self):
        """Positioning can triple in a week; open interest does not follow it tick for tick."""
        positioning = pd.DataFrame(
            {
                "open_interest": [2265266.0, 2298954.0],
                "fm_net": [-90000.0, -280000.0],
                "rm_net": [537506.0, 540000.0],
            },
            index=[PRE, POST],
        )
        self.assertEqual(detect_unit_break(positioning), [])

    def test_restated_series_has_no_break(self):
        restated = pd.DataFrame(
            {
                "open_interest": _emini_equivalent_series(self.df, open_interest=True),
                "fm_net": _emini_equivalent_series(self.df, asset_manager=False),
                "rm_net": _emini_equivalent_series(self.df, asset_manager=True),
            }
        )
        self.assertEqual(detect_unit_break(restated), [])

    def test_falls_back_to_consolidated_when_component_lines_are_absent(self):
        """Older fixtures and any file holding only the Consolidated line must still parse."""
        plain = pd.read_csv(PLAIN_FIXTURE)
        self.assertTrue(_emini_equivalent_series(plain, asset_manager=False).empty)
        fm = _positioning_series(plain, asset_manager=False)
        self.assertFalse(fm.empty)
        self.assertAlmostEqual(fm.loc[pd.Timestamp("2022-10-11")], -60000.0)


if __name__ == "__main__":
    unittest.main()


class TestReportDateParsingPerformancePath(unittest.TestCase):
    """The legacy-format fast path must parse exactly what `format="mixed"` parsed.

    `_parse_report_dates` handles two layouts: the yearly files are ISO, the 2006-2016 bulk file
    is "M/D/YYYY 12:00:00 AM". The fallback used to hand every non-ISO row to `format="mixed"`,
    which is per-element `dateutil` in Python. Profiling the SSI history rebuild on 2026-09-03
    measured that single line at ~36.6s of a 37.5s call, repeated seven times per date. Trying the
    known legacy format first is the C path; `"mixed"` stays behind it so an unrecognised layout
    is still parsed rather than coerced to NaT and silently dropped -- the 2026-08-20 defect this
    function's docstring records.
    """

    def _both_layouts(self) -> pd.Series:
        return pd.Series(
            [
                "2023-05-02",                 # ISO, yearly file
                "2017-01-03",                 # ISO
                "6/13/2006 12:00:00 AM",      # legacy bulk file
                "12/26/2016 12:00:00 AM",     # legacy bulk file
                None,                         # genuinely absent
            ]
        )

    def test_matches_the_mixed_fallback_exactly(self) -> None:
        from src.macro_intelligence.data.cftc_pull import _parse_report_dates

        values = self._both_layouts()
        fast = _parse_report_dates(values)

        iso = pd.to_datetime(values, format="%Y-%m-%d", errors="coerce")
        missing = iso.isna() & values.notna()
        reference = iso.copy()
        reference.loc[missing] = pd.to_datetime(
            values.loc[missing], errors="coerce", format="mixed"
        )

        self.assertTrue(fast.equals(reference))

    def test_legacy_bulk_rows_are_not_dropped(self) -> None:
        from src.macro_intelligence.data.cftc_pull import _parse_report_dates

        parsed = _parse_report_dates(self._both_layouts())
        self.assertEqual(parsed.isna().sum(), 1)  # only the genuine None
        self.assertEqual(parsed.iloc[2], pd.Timestamp("2006-06-13"))
        self.assertEqual(parsed.iloc[3], pd.Timestamp("2016-12-26"))

    def test_an_unknown_layout_still_falls_through_to_mixed(self) -> None:
        from src.macro_intelligence.data.cftc_pull import _parse_report_dates

        parsed = _parse_report_dates(pd.Series(["13 Jun 2006"]))
        self.assertEqual(parsed.iloc[0], pd.Timestamp("2006-06-13"))


class TestDerivedSeriesCache(unittest.TestCase):
    """`cftc_layer3_snapshot` asks for the FM/RM series seven times for one date."""

    def test_second_call_is_served_from_cache(self) -> None:
        from unittest.mock import patch

        from src.macro_intelligence.data import cftc_pull as C

        frame = pd.DataFrame({"x": [1]})
        series = pd.Series([1.0], index=pd.DatetimeIndex(["2020-01-07"]))
        C._TFF_SERIES_CACHE.clear()
        with patch.object(C, "_download_frames", return_value=frame) as mock_dl, patch.object(
            C, "_positioning_series", return_value=series
        ) as mock_ps:
            first = C.fetch_cftc_fast_money_net()
            second = C.fetch_cftc_fast_money_net()
        self.assertEqual(mock_dl.call_count, 1)
        self.assertEqual(mock_ps.call_count, 1)
        self.assertTrue(first.equals(second))
        C._TFF_SERIES_CACHE.clear()

    def test_a_fresh_zip_download_invalidates_the_derived_series(self) -> None:
        """Otherwise a new download would be masked by a stale derived series."""
        import inspect

        from src.macro_intelligence.data import cftc_pull as C

        for fn in (C.refresh_cftc_zip_if_stale, C.force_refresh_cftc_zip):
            src = inspect.getsource(fn)
            self.assertIn("_TFF_RAW_CACHE.clear()", src)
            self.assertIn("_TFF_SERIES_CACHE.clear()", src)


def test_full_history_pctile_has_52_week_warmup():
    """macro_tasks 1g.4: no full-history rank before 52 weeks of history exist."""
    import numpy as np
    import pandas as pd

    from src.sentiment_superindex.analysis.cftc_netoi_rerun import full_history_pctile

    s = pd.Series(np.arange(120, dtype=float), index=pd.date_range("2006-06-13", periods=120, freq="7D"))
    out = full_history_pctile(s, warmup_weeks=52)
    assert out.iloc[:52].isna().all()
    assert out.iloc[52:].notna().all()
    assert out.index[52].strftime("%Y-%m-%d") == "2007-06-12"

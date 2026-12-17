"""CFTC positioning pattern tests."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.sentiment_superindex.data.cftc_patterns import evaluate_cftc_positioning


class _FreshnessRow:
    def __init__(self, *, stale: bool, source_date: str, expected_source_date: str):
        self.stale = stale
        self.source_date = source_date
        self.expected_source_date = expected_source_date


class TestCftcPatterns(unittest.TestCase):
    @patch("src.sentiment_superindex.data.cftc_patterns.check_cftc_freshness")
    def test_none_pattern_when_percentiles_neutral(self, mock_fresh):
        mock_fresh.return_value = _FreshnessRow(
            stale=False,
            source_date="2026-07-29",
            expected_source_date="2026-07-29",
        )
        out = evaluate_cftc_positioning(67.0, 61.0, "2026-08-04")
        self.assertEqual(out["positioning_pattern"], None)
        self.assertFalse(out["squeeze_setup"])
        self.assertFalse(out["liquidity_exit"])
        self.assertEqual(out["pattern_label"], "None")
        self.assertEqual(out["data_freshness"], "current")
        self.assertEqual(out["status"], "CONFIRMED")

    @patch("src.sentiment_superindex.data.cftc_patterns.check_cftc_freshness")
    def test_squeeze_pattern(self, mock_fresh):
        mock_fresh.return_value = _FreshnessRow(
            stale=False,
            source_date="2026-07-29",
            expected_source_date="2026-07-29",
        )
        # Placeholder cut (Rohit 13 Aug): FM<10 with no RM leg. RM is deliberately set to a value
        # that would have failed the retired RM>45 condition, to prove the leg is really gone.
        out = evaluate_cftc_positioning(8.0, 20.0, "2026-08-04")
        self.assertEqual(out["positioning_pattern"], "squeeze")
        self.assertTrue(out["squeeze_setup"])
        self.assertFalse(out["liquidity_exit"])
        self.assertEqual(out["pattern_label"], "Squeeze")
        self.assertIn("Fast money", out["plain_english"])

    @patch("src.sentiment_superindex.data.cftc_patterns.check_cftc_freshness")
    def test_liquidity_exit_pattern(self, mock_fresh):
        mock_fresh.return_value = _FreshnessRow(
            stale=False,
            source_date="2026-07-29",
            expected_source_date="2026-07-29",
        )
        # Rohit 17 Dec 3g: both legs, FM >= 80th AND RM below the 20th (3-year net/OI).
        out = evaluate_cftc_positioning(85.0, 15.0, "2026-08-04")
        self.assertEqual(out["positioning_pattern"], "liquidity_exit")
        self.assertFalse(out["squeeze_setup"])
        self.assertTrue(out["liquidity_exit"])
        self.assertEqual(out["pattern_label"], "Liquidity Exit")
        # FM alone no longer fires it: 8 Dec had FM 96th with RM 28th, so no flag.
        out = evaluate_cftc_positioning(96.0, 28.0, "2026-08-04")
        self.assertFalse(out["liquidity_exit"])

    def test_liquidity_exit_is_provisional_squeeze_held(self):
        from src.sentiment_superindex.data.cftc_patterns import pattern_signoff_block, pattern_status

        self.assertEqual(pattern_status("liquidity_exit"), "PROVISIONAL")
        self.assertEqual(pattern_status("squeeze"), "HELD")
        self.assertEqual(pattern_signoff_block()["per_pattern"]["liquidity_exit"], "PROVISIONAL")

    @patch("src.sentiment_superindex.data.cftc_patterns.check_cftc_freshness")
    def test_waiting_for_friday_when_stale(self, mock_fresh):
        mock_fresh.return_value = _FreshnessRow(
            stale=True,
            source_date="2026-07-22",
            expected_source_date="2026-07-29",
        )
        out = evaluate_cftc_positioning(40.0, 40.0, "2026-08-04")
        self.assertEqual(out["data_freshness"], "waiting_for_friday_release")
        self.assertEqual(out["status"], "PENDING_CFTC_CONFIRM")
        # Holiday-aware release rule (cot_release.release_date): the Friday of the position week.
        # Position + 3 days put this Wednesday-dated fixture on Saturday 2026-07-25.
        self.assertEqual(out["release_date"], "2026-07-24")
        # next_release must be in the FUTURE relative to as_of. It used to be computed as
        # expected_release + 3 days, which returns the Friday that has already passed
        # (2026-08-01 here, four days before the 2026-08-04 as-of) -- the tile then advertised
        # a "next release" date in the past. The overdue release is `expected_release`;
        # `next_release` is the next scheduled one.
        self.assertEqual(out["next_release"], "2026-08-07")
        self.assertGreater(
            pd.Timestamp(out["next_release"]), pd.Timestamp("2026-08-04")
        )
        self.assertEqual(out["expected_release"], "2026-07-29")


if __name__ == "__main__":
    unittest.main()


class TestPatternRuleLegs(unittest.TestCase):
    """A leg absent from the config must not be silently reinstated from a code default."""

    @patch("src.sentiment_superindex.data.cftc_patterns.check_cftc_freshness")
    def test_squeeze_ignores_rm_entirely(self, mock_fresh):
        mock_fresh.return_value = _FreshnessRow(
            stale=False, source_date="2026-07-29", expected_source_date="2026-07-29"
        )
        for rm_pctile in (1.0, 50.0, 99.0):
            out = evaluate_cftc_positioning(5.0, rm_pctile, "2026-08-04")
            self.assertEqual(out["positioning_pattern"], "squeeze", f"RM {rm_pctile} changed the verdict")

    @patch("src.sentiment_superindex.data.cftc_patterns.check_cftc_freshness")
    def test_boundaries(self, mock_fresh):
        mock_fresh.return_value = _FreshnessRow(
            stale=False, source_date="2026-07-29", expected_source_date="2026-07-29"
        )
        # "FM<10" is strict, "display >=80" is inclusive -- the cuts are written that way.
        self.assertEqual(evaluate_cftc_positioning(10.0, 50.0, "2026-08-04")["positioning_pattern"], None)
        self.assertEqual(evaluate_cftc_positioning(9.99, 50.0, "2026-08-04")["positioning_pattern"], "squeeze")
        # Liquidity exit (Rohit 17 Dec 3g): FM >= 80 inclusive AND RM < 20 strict.
        self.assertEqual(evaluate_cftc_positioning(80.0, 19.99, "2026-08-04")["positioning_pattern"], "liquidity_exit")
        self.assertEqual(evaluate_cftc_positioning(79.99, 19.99, "2026-08-04")["positioning_pattern"], None)
        self.assertEqual(evaluate_cftc_positioning(80.0, 20.0, "2026-08-04")["positioning_pattern"], None)

    def test_pattern_rules_published_for_the_ui(self):
        from src.sentiment_superindex.data.cftc_patterns import pattern_rules

        rules = pattern_rules()
        self.assertEqual(rules["squeeze"], {"fm_pctile_max": 10.0})
        self.assertEqual(rules["liquidity_exit"], {"fm_pctile_min": 80.0, "rm_pctile_max": 20.0})


def test_cot_availability_follows_the_release_calendar():
    """24 Nov 2026 report (Thanksgiving week) is public Mon 30 Nov, not Fri 27 Nov."""
    import pandas as pd

    from src.sentiment_superindex.data.staleness import observation_as_of

    s = pd.Series(
        [1.0, 2.0, 3.0],
        index=pd.to_datetime(["2026-11-17", "2026-11-24", "2026-12-01"]),
    )
    raw, stale, _ = observation_as_of(s, pd.Timestamp("2026-11-27"), series_key="cftc_fm_net")
    assert raw == 1.0  # 17 Nov report (released Fri 20 Nov), 24 Nov not public yet
    assert stale == 7
    # ...but no release has been missed: the 24 Nov report is due Mon 30 Nov.
    from src.sentiment_superindex.data.staleness import missed_releases

    assert missed_releases("cftc_fm_net", stale, series=s, as_of="2026-11-27") == 0
    assert missed_releases("cftc_fm_net", 10, series=s.iloc[:1], as_of="2026-11-30") == 1
    raw, stale, _ = observation_as_of(s, pd.Timestamp("2026-11-30"), series_key="cftc_fm_net")
    assert raw == 2.0 and stale == 0
    raw, stale, _ = observation_as_of(s, pd.Timestamp("2026-12-03"), series_key="cftc_fm_net")
    assert raw == 2.0 and stale == 3  # 1 Dec report not out until Fri 4 Dec


def test_unreleased_cot_report_is_not_used_before_its_release(monkeypatch):
    """Rohit / orc 17 Dec: the 16 Dec SSI showed "as of 2026-12-14 positions, released 2026-12-18"
    and a divergence from that week, although every scored input used 8 Dec."""
    import pandas as pd

    from src.sentiment_superindex.data import cftc_ssi

    idx = pd.DatetimeIndex(["2026-12-01", "2026-12-08", "2026-12-14"])
    monkeypatch.setattr(cftc_ssi, "rm_fm_divergence_series", lambda: pd.Series([-56.4, -67.9, -96.8], index=idx))
    monkeypatch.setattr(cftc_ssi, "persist_cftc_snapshot", lambda as_of: type("S", (), {
        "fm_pctile": 95.5, "rm_pctile": 27.6, "fm_net": -212746.1, "rm_net": 932054.3})())
    monkeypatch.setattr(cftc_ssi, "evaluate_gross_net_divergence", lambda as_of: {})
    monkeypatch.setattr(
        "src.sentiment_superindex.data.cftc_patterns.fetch_cftc_fast_money_net",
        lambda: pd.Series([-232336.7, -212746.1, -142243.0], index=idx),
    )
    out = cftc_ssi.cftc_layer3_snapshot("2026-12-16")
    assert out["rm_fm_divergence"] == -67.9
    assert out["position_date"] == "2026-12-08"

"""SSI staleness caps and carried-forward weight penalties."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import yaml

from src.config_paths import SSI_CONFIG
from src.sentiment_superindex.config import staleness_policy, weight_penalty_for
from src.sentiment_superindex.data.alignment import align_to_daily, calendar_day_index, max_stale_days_for_cadence
from src.sentiment_superindex.data.staleness import missed_releases, observation_as_of
from src.sentiment_superindex.engine.superindex import build_layer1


class TestSSIStaleness(unittest.TestCase):
    def test_policy_comes_from_yaml_not_a_code_copy(self) -> None:
        """The YAML is the single source: the resolved policy must equal the file verbatim.

        Asserting against literals here is what previously let code and config drift while
        both tests passed (audit 2026-08-18). This compares the two directly instead.
        """
        block = yaml.safe_load(SSI_CONFIG.read_text(encoding="utf-8"))["staleness"]
        max_days, default_penalty, overrides = staleness_policy()
        self.assertEqual(max_days, {k: int(v) for k, v in block["max_stale_days"].items()})
        self.assertAlmostEqual(default_penalty, float(block["weight_penalty"]))
        self.assertEqual(
            overrides,
            {k: float(v) for k, v in (block.get("weight_penalty_by_signal") or {}).items()},
        )

    def test_staleness_policy_matches_rohit_missed_release_rule(self) -> None:
        """Guards the shipped values against silent edits.

        Rohit 12 Oct 2026, item 14: a weekly input is carried at full weight through one missed
        release (7-13 days after its release) and dropped from the second (14+). The Test 21
        decay penalties (sheet C46, 2026-08-07) are retired, so every carry multiplier is 1.0.
        """
        max_days, default_penalty, overrides = staleness_policy()
        self.assertEqual(max_days["weekly"], 13)
        self.assertEqual(max_days["monthly"], 30)
        self.assertEqual(max_days["daily"], 3)
        self.assertAlmostEqual(default_penalty, 1.0)
        self.assertEqual(overrides, {})

    def test_missing_staleness_block_raises_rather_than_defaulting(self) -> None:
        """A config without the block must fail loudly, never score on a code fallback."""
        staleness_policy.cache_clear()
        with patch("src.sentiment_superindex.config.load_config", return_value={}):
            with self.assertRaises(ValueError):
                staleness_policy()
        staleness_policy.cache_clear()
        self.assertEqual(staleness_policy()[0]["weekly"], 13)

    def test_per_signal_penalty_aaii_no_decay(self) -> None:
        series = pd.Series([10.0], index=pd.DatetimeIndex(["2026-01-01"]))
        raw, stale_days, mult = observation_as_of(series, pd.Timestamp("2026-01-03"), series_key="aaii_spread")
        self.assertEqual(raw, 10.0)
        self.assertEqual(stale_days, 2)
        self.assertAlmostEqual(mult, 1.0)
        self.assertAlmostEqual(weight_penalty_for("aaii_spread"), 1.0)

    def test_cftc_carry_before_next_release_keeps_full_weight(self) -> None:
        """CFTC age is measured from its Friday release, not its Tuesday position date.

        The 07-28 snapshot publishes on Friday 07-31, so read on Tuesday 08-04 it is **4** days
        old -- the current print, no release missed. It used to be cut to 0.18 of its weight
        here (Test 21), which pushed Layer 3 onto RBSA every Saturday-to-Thursday. Since
        2026-10-13 it keeps full weight (Rohit 12 Oct, item 14).
        """
        series = pd.Series([-300_000.0], index=pd.DatetimeIndex(["2026-07-28"]))
        raw, stale_days, mult = observation_as_of(
            series, pd.Timestamp("2026-08-04"), series_key="cftc_fm_net"
        )
        self.assertEqual(raw, -300_000.0)
        self.assertEqual(stale_days, 4)
        self.assertAlmostEqual(mult, 1.0)
        self.assertEqual(missed_releases("cftc_fm_net", stale_days), 0)

    def test_weekly_one_missed_release_is_carried_at_full_weight(self) -> None:
        series = pd.Series([10.0], index=pd.DatetimeIndex(["2026-01-01"]))
        raw, stale_days, mult = observation_as_of(series, pd.Timestamp("2026-01-10"), series_key="aaii_spread")
        self.assertEqual(raw, 10.0)
        self.assertEqual(stale_days, 9)
        self.assertAlmostEqual(mult, 1.0)
        self.assertEqual(missed_releases("aaii_spread", stale_days), 1)

    def test_weekly_dropped_on_second_missed_release(self) -> None:
        series = pd.Series([10.0], index=pd.DatetimeIndex(["2026-01-01"]))
        raw, stale_days, mult = observation_as_of(series, pd.Timestamp("2026-01-14"), series_key="aaii_spread")
        self.assertEqual(raw, 10.0)
        self.assertEqual(stale_days, 13)
        raw, stale_days, mult = observation_as_of(series, pd.Timestamp("2026-01-15"), series_key="aaii_spread")
        self.assertIsNone(raw)
        self.assertEqual(stale_days, 14)
        self.assertEqual(mult, 0.0)
        self.assertEqual(missed_releases("aaii_spread", stale_days), 2)

    def test_monthly_allows_30_calendar_days(self) -> None:
        series = pd.Series([1.0], index=pd.DatetimeIndex(["2026-01-01"]))
        raw, stale_days, mult = observation_as_of(series, pd.Timestamp("2026-01-30"), series_key="margin_debt")
        self.assertEqual(raw, 1.0)
        self.assertEqual(stale_days, 29)
        self.assertAlmostEqual(mult, 1.0)

    def test_monthly_dropped_after_30_days(self) -> None:
        series = pd.Series([1.0], index=pd.DatetimeIndex(["2026-01-01"]))
        raw, stale_days, _ = observation_as_of(series, pd.Timestamp("2026-02-01"), series_key="margin_debt")
        self.assertIsNone(raw)
        self.assertEqual(stale_days, 31)

    def test_daily_allows_three_calendar_days(self) -> None:
        series = pd.Series([50.0], index=pd.DatetimeIndex(["2026-01-02"]))
        raw, stale_days, mult = observation_as_of(series, pd.Timestamp("2026-01-05"), series_key="cnn_fg")
        self.assertEqual(raw, 50.0)
        self.assertEqual(stale_days, 3)
        self.assertAlmostEqual(mult, 1.0)

    def test_daily_dropped_after_three_days(self) -> None:
        series = pd.Series([50.0], index=pd.DatetimeIndex(["2026-01-02"]))
        raw, stale_days, _ = observation_as_of(series, pd.Timestamp("2026-01-06"), series_key="cnn_fg")
        self.assertIsNone(raw)
        self.assertEqual(stale_days, 4)

    def test_align_to_daily_monthly_uses_30_not_5(self) -> None:
        obs = pd.Series([1.0], index=pd.DatetimeIndex(["2026-01-01"]))
        cal = calendar_day_index("2026-01-02", "2026-02-01")
        out = align_to_daily(obs, cal, cadence="monthly")
        self.assertEqual(out.notna().sum(), 30)
        weekly_out = align_to_daily(obs, cal, cadence="weekly")
        self.assertEqual(weekly_out.notna().sum(), 13)

    def test_max_stale_days_for_cadence(self) -> None:
        self.assertEqual(max_stale_days_for_cadence("weekly"), 13)
        self.assertEqual(max_stale_days_for_cadence("monthly"), 30)
        self.assertEqual(max_stale_days_for_cadence("daily"), 3)

    @patch("src.sentiment_superindex.engine.superindex.load_all_series")
    def test_stale_aaii_keeps_full_effective_weight_with_no_penalty(self, mock_load) -> None:
        idx = pd.bdate_range("2020-01-01", "2026-01-05")
        mock_load.return_value = {
            # Enough history to z-score (an input with < 30 points is excluded, not scored 0).
            "aaii_spread": pd.Series(
                10.0, index=pd.bdate_range("2020-01-01", "2026-01-02")
            ),
            "naaim_exposure": pd.Series([80.0] * len(idx), index=idx),
            "put_call_ema": pd.Series([0.85] * len(idx), index=idx),
            "cnn_fg": pd.Series([50.0] * len(idx), index=idx),
            "pct_above_200dma": pd.Series([55.0] * len(idx), index=idx),
            "mcclellan": pd.Series([5.0] * len(idx), index=idx),
            "nh_nl_ratio": pd.Series([0.6] * len(idx), index=idx),
            "hyg_lqd": pd.Series([0.72] * len(idx), index=idx),
            "skew": pd.Series([130.0] * len(idx), index=idx),
            "vix_ratio": pd.Series([1.0] * len(idx), index=idx),
            "rbsa_cta": pd.Series([0.4] * len(idx), index=idx),
            "cftc_fm_net": pd.Series([100_000.0] * len(idx), index=idx),
            "cftc_rm_net": pd.Series([200_000.0] * len(idx), index=idx),
            "rm_fm_div": pd.Series([30.0] * len(idx), index=idx),
            "margin_debt": pd.Series([500.0] * len(idx), index=idx),
        }

        l1 = build_layer1("2026-01-05")
        cov = l1["signal_coverage"]
        self.assertIn("aaii_spread", cov["stale"])
        eff = cov["effective_weights"]["aaii_spread"]
        self.assertAlmostEqual(eff, cov["nominal_weights"]["aaii_spread"], places=4)


if __name__ == "__main__":
    unittest.main()


class TestPublicationLagCftc(unittest.TestCase):
    """CFTC is dated to its Tuesday snapshot and published on the Friday.

    Two defects fixed together on 2026-09-03:

    * **Look-ahead** — `observation_as_of` selected on the observation's own date, so a Tuesday
      value was usable from Tuesday, three days before release. Every historical Wed/Thu Layer 3
      value was built on data the market had not seen.
    * **Wrong staleness basis** — age measured from the Tuesday meant an 8-day weekly cap expired
      on the Wednesday/Thursday *before* Friday's print could land, so Layer 3 left the composite
      every Wed/Thu by construction and `coverage_ok` went false.
    """

    def _weekly_cftc(self) -> pd.Series:
        # Tuesday position dates
        return pd.Series(
            [1.0, 2.0, 3.0],
            index=pd.to_datetime(["2026-08-18", "2026-08-25", "2026-09-01"]),
        )

    def test_a_print_is_not_visible_before_its_release(self) -> None:
        s = self._weekly_cftc()
        # On the Tuesday itself the 08-25 snapshot does not exist yet; the 08-18 one does.
        raw, stale, _ = observation_as_of(s, pd.Timestamp("2026-08-25"), series_key="cftc_fm_net")
        self.assertEqual(raw, 1.0)
        self.assertEqual(stale, 4)  # released 08-21

    def test_it_becomes_visible_on_the_friday_at_full_weight(self) -> None:
        s = self._weekly_cftc()
        raw, stale, weight = observation_as_of(
            s, pd.Timestamp("2026-08-28"), series_key="cftc_fm_net"
        )
        self.assertEqual(raw, 2.0)
        self.assertEqual(stale, 0)
        self.assertEqual(weight, 1.0)

    def test_layer3_survives_wednesday_and_thursday(self) -> None:
        """The whole point: age must stay inside the weekly cap all week."""
        s = self._weekly_cftc()
        for day, expected_age in (("2026-09-02", 5), ("2026-09-03", 6)):
            with self.subTest(day=day):
                raw, stale, weight = observation_as_of(
                    s, pd.Timestamp(day), series_key="cftc_fm_net"
                )
                self.assertIsNotNone(raw, "Layer 3 must not drop out mid-week")
                self.assertEqual(stale, expected_age)
                self.assertLessEqual(stale, 13)
                self.assertGreater(weight, 0.0)

    def test_a_genuinely_missed_release_is_still_dropped(self) -> None:
        """One skipped CFTC week carries; the second skipped week drops it."""
        s = pd.Series([1.0], index=pd.to_datetime(["2026-08-18"]))  # released Fri 08-21
        raw, stale, weight = observation_as_of(
            s, pd.Timestamp("2026-09-03"), series_key="cftc_fm_net"
        )
        self.assertEqual(raw, 1.0)
        self.assertEqual(stale, 13)  # 08-28 missed: carried, flagged
        self.assertEqual(weight, 1.0)
        raw, stale, weight = observation_as_of(
            s, pd.Timestamp("2026-09-04"), series_key="cftc_fm_net"
        )
        self.assertIsNone(raw)
        self.assertEqual(stale, 14)  # 09-04 missed too: dropped
        self.assertEqual(weight, 0.0)

    def test_zero_lag_signals_are_untouched(self) -> None:
        """AAII publishes its Thursday survey on the Thursday - nothing should move."""
        s = pd.Series([5.0], index=pd.to_datetime(["2026-08-27"]))
        raw, stale, weight = observation_as_of(
            s, pd.Timestamp("2026-08-27"), series_key="aaii_spread"
        )
        self.assertEqual(raw, 5.0)
        self.assertEqual(stale, 0)
        self.assertEqual(weight, 1.0)


class TestRedistributionCap(unittest.TestCase):
    def _comps(self, present: list[str]) -> dict[str, dict]:
        return {k: {"raw": 1.0, "weight_multiplier": 1.0} for k in present}

    def test_cap_multiple_limits_receiver(self) -> None:
        from src.sentiment_superindex.data.staleness import effective_input_weights

        nominal = {"cftc_fm_net": 0.35, "cftc_rm_net": 0.30, "rm_fm_div": 0.20, "rbsa_cta": 0.15}
        eff = effective_input_weights(
            list(nominal), self._comps(["cftc_rm_net", "rbsa_cta"]), nominal, layer_key="layer3"
        )
        self.assertAlmostEqual(eff["cftc_rm_net"], 0.45, places=6)  # 1.5 x 30%
        self.assertAlmostEqual(eff["rbsa_cta"], 0.15, places=6)  # never receives
        self.assertAlmostEqual(sum(eff.values()), 0.60, places=6)

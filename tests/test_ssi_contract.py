"""SSI contract tests — the invariants that must hold on every build.

These lock in the 2026-09-03 remediation. Each one corresponds to a defect that was live in
production data on 2026-09-02 and would have been caught here.

Design notes
------------
* **Nothing in this file pulls live data.** Everything reads `ssi.db`, the tracked input CSVs, or
  the config. `load_all_series()` takes 1-2 minutes and hits the network, which makes it useless
  as a test dependency. The one place a payload is built (`test_payload_*`) uses a stub series set.
* **These are contract tests, not unit tests of arithmetic.** They assert the properties a
  consumer relies on: no weekend rows, one engine vintage, no look-ahead, coverage declared.
* The end-to-end class at the bottom skips unless a dev API is reachable, so the file is safe in
  CI and useful on a box where the service runs.

Companion: `tests/test_ssi_known_gaps.py` holds the specification for what is *still broken*.
Those are `xfail(strict=True)` so they flip to a hard failure the moment they start passing.
"""

from __future__ import annotations

import collections
import json
import os
import sqlite3
import sys
import unittest
from pathlib import Path

import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config_paths import SSI_DB, SSI_DATA_DIR  # noqa: E402
from src.sentiment_superindex.config import (  # noqa: E402
    SSI_INPUT_CADENCE,
    load_config,
    publication_lag_days,
    staleness_policy,
)
from src.sentiment_superindex.data.staleness import observation_as_of  # noqa: E402

HISTORY_START = "2015-01-01"


def _rows() -> pd.DataFrame:
    """Every stored SSI day, with the payload parsed. Read once per module."""
    if not SSI_DB.exists():
        pytest.skip(f"ssi.db not present at {SSI_DB}")
    con = sqlite3.connect(SSI_DB)
    try:
        df = pd.read_sql(
            "select date, ssi_level, ssi_percentile_5y, ssi_multiplier, layer2_status, "
            "layer2_confirmed_count, payload_json, created_at from ssi_daily order by date",
            con,
        )
    finally:
        con.close()
    if df.empty:
        pytest.skip("ssi_daily is empty")
    return df


_DF: pd.DataFrame | None = None


def _df() -> pd.DataFrame:
    global _DF
    if _DF is None:
        _DF = _rows()
    return _DF


def _csv(name: str, value_col: str) -> pd.Series:
    path = SSI_DATA_DIR / name
    if not path.exists():
        pytest.skip(f"{name} not present")
    frame = pd.read_csv(path, parse_dates=["date"])
    return frame.set_index("date")[value_col].dropna()


# ─────────────────────────────────────────────────────────────────────────────
# The stored history
# ─────────────────────────────────────────────────────────────────────────────


class TestStoredHistoryShape(unittest.TestCase):
    def test_one_engine_vintage_only(self) -> None:
        """Every row must come from the current engine.

        Until 2026-09-03 the table was a 21 July vintage that predated the CNN backfill, the
        staleness caps, the breadth repairs and the CFTC restatement. `staleness_policy` is only
        emitted by the post-2026-08-20 engine, so its absence identifies a stale row exactly.
        """
        df = _df()
        stale = df[~df.payload_json.str.contains("staleness_policy", na=False)]
        self.assertEqual(
            len(stale),
            0,
            f"{len(stale)} rows predate the current engine, e.g. "
            f"{stale.date.head(5).tolist()}. Run scripts/rebuild_ssi_history.py.",
        )

    def test_trading_days_only(self) -> None:
        """No weekend may carry a scored SSI value.

        The pre-remediation table held 420 Saturdays and a Sunday with real values on them, so
        any join to returns was partly a join to days the market was shut.
        """
        days = collections.Counter(pd.Timestamp(d).day_name() for d in _df().date)
        self.assertEqual(days.get("Saturday", 0), 0, "Saturday rows present")
        self.assertEqual(days.get("Sunday", 0), 0, "Sunday rows present")

    def test_dates_are_unique_and_chronological(self) -> None:
        df = _df()
        self.assertEqual(len(df), df.date.nunique(), "duplicate dates in ssi_daily")
        self.assertTrue(df.date.is_monotonic_increasing)

    def test_history_starts_at_the_configured_start(self) -> None:
        self.assertEqual(_df().date.iloc[0], HISTORY_START)

    def test_no_row_is_dated_in_the_future(self) -> None:
        today = pd.Timestamp.now().strftime("%Y-%m-%d")
        self.assertLessEqual(_df().date.iloc[-1], today)


class TestStoredHistoryValues(unittest.TestCase):
    def test_multiplier_is_one_of_the_three_allowed_values(self) -> None:
        allowed = {0.8, 1.0, 1.2}
        seen = set(_df().ssi_multiplier.dropna().round(4).unique())
        self.assertTrue(
            seen.issubset(allowed), f"unexpected multipliers: {sorted(seen - allowed)}"
        )

    def test_percentile_is_within_bounds(self) -> None:
        pct = _df().ssi_percentile_5y.dropna()
        self.assertGreaterEqual(pct.min(), 0.0)
        self.assertLessEqual(pct.max(), 100.0)

    def test_level_is_within_the_zscore_clip_envelope(self) -> None:
        """A weighted mean of layer means, each clipped at ±3, cannot exceed ±3."""
        clip = float(load_config()["ssi_score"]["zscore_clip"])
        level = _df().ssi_level.dropna().abs()
        self.assertLessEqual(level.max(), clip, "composite outside the z-score clip envelope")

    def test_no_negative_zero_anywhere_in_the_payloads(self) -> None:
        """`-0.0` renders as `-0` on the page, and `0.0 == -0.0` so it must be caught by sign bit.

        Sheet row 70 ("DBMF Beta no longer displays '-0'") was marked Completed twice on partial
        fixes: once on the front end, once on the API's `_round2`. Neither covered `norm` and
        `contribution`, which the engine writes -- 118 negative zeros were still in the stored
        payloads on 2026-09-03, every one of them dbmf_beta, the exact field the row was about.
        """
        import math

        offenders: list[str] = []

        def walk(node: object, path: str, date: str) -> None:
            if isinstance(node, dict):
                for key, value in node.items():
                    walk(value, f"{path}.{key}", date)
            elif isinstance(node, list):
                for i, value in enumerate(node):
                    walk(value, f"{path}[{i}]", date)
            elif isinstance(node, float) and node == 0.0 and math.copysign(1.0, node) < 0:
                offenders.append(f"{date}{path}")

        for row in _df().itertuples():
            walk(json.loads(row.payload_json), "", row.date)
        self.assertEqual(
            offenders[:5], [], f"{len(offenders)} negative-zero values in stored payloads"
        )


class TestNoLookaheadInStoredHistory(unittest.TestCase):
    """Layer 4 is evaluated live only, so a backdated row must not claim a regime.

    `build_regime_block()` takes no as-of date: it reads the current Runic variables and the
    latest SPX close. Before the guard, every rebuilt row back to 2015 carried
    `NORMAL / ABOVE_MA200 / BENIGN` — 2026's regime on a 2015 date.
    """

    def test_historical_rows_do_not_carry_regime_labels(self) -> None:
        df = _df()
        today = pd.Timestamp.now().strftime("%Y-%m-%d")
        historical = df[df.date < today]
        if historical.empty:
            self.skipTest("no historical rows")
        leaked: list[str] = []
        for row in historical.itertuples():
            regime = json.loads(row.payload_json).get("regime") or {}
            if not any(k in regime for k in ("vix_regime", "trend_regime", "credit_regime")):
                continue
            # A row the nightly wrote on its own date carries the regime it evaluated live that
            # day -- point-in-time, not look-ahead. Accept it only with the live stamp on the
            # row's own date, or (rows written before the stamp existed, 2026-11-05..23) when
            # the row was created on its own date by the 08:00 UTC nightly.
            if regime.get("evaluated_live") and regime.get("evaluated_on") == row.date:
                continue
            if str(getattr(row, "created_at", "") or "")[:10] == row.date:
                continue
            leaked.append(row.date)
        self.assertEqual(
            leaked[:5], [], f"{len(leaked)} historical rows carry live regime labels"
        )

    def test_historical_rows_say_why_the_regime_is_absent(self) -> None:
        df = _df()
        historical = df[df.date < pd.Timestamp.now().strftime("%Y-%m-%d")]
        # Rebuilt (backdated) rows only: the ones not written live on their own date.
        rebuilt = [
            r for r in historical.itertuples()
            if not (json.loads(r.payload_json).get("regime") or {}).get("evaluated_live")
            and str(getattr(r, "created_at", "") or "")[:10] != r.date
        ]
        if not rebuilt:
            self.skipTest("no rebuilt historical rows")
        regime = json.loads(rebuilt[-1].payload_json).get("regime") or {}
        self.assertIs(regime.get("available"), False)
        self.assertIn("reason", regime)


# ─────────────────────────────────────────────────────────────────────────────
# Publication lag — availability and age
# ─────────────────────────────────────────────────────────────────────────────


class TestPublicationLag(unittest.TestCase):
    """COT is dated to its Tuesday snapshot and published on the Friday.

    Rohit sir predicted the consequence on 2026-08-02: *"a 5-day fill expires before the next
    Friday print, so Layer 3 would go null every Wed/Thu."* It was happening.
    """

    def setUp(self) -> None:
        self.series = pd.Series(
            [1.0, 2.0, 3.0],
            index=pd.to_datetime(["2026-08-18", "2026-08-25", "2026-09-01"]),
        )

    def test_cot_series_carry_a_three_day_lag(self) -> None:
        for key in ("cftc_fm_net", "cftc_rm_net", "rm_fm_div"):
            with self.subTest(key=key):
                self.assertEqual(publication_lag_days(key), 3)

    def test_every_other_input_publishes_on_its_own_date(self) -> None:
        for key in SSI_INPUT_CADENCE:
            if key.startswith("cftc_") or key == "rm_fm_div":
                continue
            with self.subTest(key=key):
                self.assertEqual(publication_lag_days(key), 0)

    def test_a_print_is_invisible_before_release(self) -> None:
        raw, _, _ = observation_as_of(
            self.series, pd.Timestamp("2026-08-25"), series_key="cftc_fm_net"
        )
        self.assertEqual(raw, 1.0, "the 08-25 snapshot must not be visible on 08-25")

    def test_layer3_survives_every_weekday(self) -> None:
        """The whole point of the fix: age stays inside the weekly cap all week."""
        cap = staleness_policy()[0]["weekly"]
        for day in ("2026-09-01", "2026-09-02", "2026-09-03", "2026-09-04"):
            with self.subTest(day=day):
                raw, stale, weight = observation_as_of(
                    self.series, pd.Timestamp(day), series_key="cftc_fm_net"
                )
                self.assertIsNotNone(raw, f"Layer 3 dropped out on {day}")
                self.assertLessEqual(stale, cap)
                self.assertGreater(weight, 0.0)

    def test_a_missed_release_is_still_dropped(self) -> None:
        # Released Fri 08-21; 08-28 and 09-04 both missed by 09-04 -> dropped (two misses).
        one = pd.Series([1.0], index=pd.to_datetime(["2026-08-18"]))
        raw, stale, weight = observation_as_of(
            one, pd.Timestamp("2026-09-04"), series_key="cftc_fm_net"
        )
        self.assertIsNone(raw)
        self.assertEqual(weight, 0.0)
        self.assertGreater(stale, staleness_policy()[0]["weekly"])


# ─────────────────────────────────────────────────────────────────────────────
# Input data
# ─────────────────────────────────────────────────────────────────────────────


class TestInputCoverage(unittest.TestCase):
    def test_breadth_series_reach_2014(self) -> None:
        """`series_from_breadth` accepts a start but only filters with it — the download is
        always `period="5y"`, so these three can only be deepened by an explicit backfill.
        `pct_above_200dma` began in 2020 until 2026-09-03, so Layer 2 ran on 5 of 6 before then.
        """
        for name, col in (
            ("pct_above_200dma.csv", "pct"),
            ("nh_nl_ratio.csv", "ratio"),
            ("mcclellan_oscillator.csv", "oscillator"),
        ):
            with self.subTest(series=name):
                s = _csv(name, col)
                self.assertLessEqual(
                    str(s.index.min())[:10],
                    "2014-12-31",
                    f"{name} starts {str(s.index.min())[:10]}; Layer 2 is short before that",
                )

    def test_mcclellan_has_no_zero_fill_artefacts(self) -> None:
        """Missing `net_advances` used to be `fillna(0)`-ed straight into the EMA."""
        s = _csv("mcclellan_oscillator.csv", "oscillator")
        self.assertEqual((s == 0).sum(), 0, "exact-zero rows are fillna artefacts")

    def test_cnn_is_the_equity_index_and_reaches_2012(self) -> None:
        path = SSI_DATA_DIR / "cnn_fear_greed.csv"
        if not path.exists():
            self.skipTest("cnn cache absent")
        frame = pd.read_csv(path, parse_dates=["date"])
        self.assertEqual(
            (frame["source"] == "crypto_proxy").sum(), 0, "crypto-proxy rows are contamination"
        )
        self.assertLessEqual(str(frame["date"].min())[:10], "2012-12-31")

    def test_cnn_values_are_on_the_0_100_scale(self) -> None:
        s = _csv("cnn_fear_greed.csv", "score")
        self.assertGreaterEqual(s.min(), 0.0)
        self.assertLessEqual(s.max(), 100.0)

    def test_the_mislabelled_margin_debt_cache_is_not_readable_as_margin_debt(self) -> None:
        """It held FRED `MDSP` — mortgage debt service as a share of disposable income."""
        self.assertFalse(
            (SSI_DATA_DIR / "margin_debt.csv").exists(),
            "margin_debt.csv is back; check nothing wrote a mock or restored MDSP",
        )


class TestCftcRestatement(unittest.TestCase):
    """The Consolidated line changed definition on 2023-05-02 (E-mini/5 + big → E-mini + micro/10)."""

    PATH = _ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"

    def setUp(self) -> None:
        if not self.PATH.exists():
            self.skipTest("restated CFTC export absent")
        self.df = pd.read_csv(self.PATH, parse_dates=["Date"]).set_index("Date").sort_index()

    def test_series_is_on_the_emini_equivalent_basis(self) -> None:
        self.assertIn("Unit", self.df.columns)
        self.assertEqual(set(self.df["Unit"].unique()), {"emini_equivalent"})

    def test_series_starts_2006_not_2010(self) -> None:
        self.assertLessEqual(str(self.df.index.min())[:10], "2006-12-31")

    def test_no_five_fold_seam_at_the_definition_change(self) -> None:
        before = self.df.loc[:"2023-04-25", "FM_Net"].iloc[-1]
        after = self.df.loc["2023-05-02":, "FM_Net"].iloc[0]
        ratio = abs(after / before) if before else float("inf")
        self.assertLess(
            ratio, 2.0, f"FM_Net jumps {ratio:.1f}x across 2023-05-02 — the unit seam is back"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Scoring policy
# ─────────────────────────────────────────────────────────────────────────────


class TestScoringPolicy(unittest.TestCase):
    def test_layer_weights_are_forty_thirtyfive_twentyfive(self) -> None:
        w = load_config()["ssi_score"]["layer_weights"]
        self.assertAlmostEqual(w["layer1"], 0.40)
        self.assertAlmostEqual(w["layer2"], 0.35)
        self.assertAlmostEqual(w["layer3"], 0.25)
        self.assertAlmostEqual(sum(w.values()), 1.0)

    def test_layer1_input_weights_match_the_spec(self) -> None:
        w = load_config()["ssi_score"]["layer1_input_weights"]
        self.assertAlmostEqual(w["aaii_spread"], 0.30)
        self.assertAlmostEqual(w["naaim_exposure"], 0.35)
        self.assertAlmostEqual(w["put_call_ema"], 0.20)
        self.assertAlmostEqual(w["cnn_fg"], 0.15)
        self.assertAlmostEqual(sum(w.values()), 1.0)

    def test_layer2_has_exactly_the_documented_five(self) -> None:
        cfg = load_config()["ssi_score"]
        self.assertEqual(
            sorted(cfg["layers"]["layer2"]),
            sorted(
                [
                    "mcclellan",
                    "nh_nl_ratio",
                    "hyg_lqd",
                    "vix_ratio",
                    "pct_above_200dma",
                ]
            ),
            "DBMF (Layer 3) and CNN F&G (Layer 1) were both wrongly voting in Layer 2",
        )
        # CBOE SKEW is shown but never scored or voted (Rohit 19 Oct 2026 item 22, re-confirmed
        # 24 Nov "per my email").
        self.assertEqual(cfg["info_only_inputs"]["layer2"], ["skew"])
        self.assertEqual(cfg["score_only_inputs"]["layer2"], [])

    def test_staleness_caps_are_the_calibrated_values(self) -> None:
        caps, default_penalty, per_signal = staleness_policy()
        self.assertEqual(caps["weekly"], 13)
        self.assertEqual(caps["daily"], 3)
        self.assertEqual(caps["monthly"], 30)
        # Rohit 12 Oct 2026, item 14: one missed release carries with no weight change, so the
        # Test 21 decay penalties (COT 0.18 / 0.29) are retired.
        self.assertAlmostEqual(default_penalty, 1.0)
        self.assertEqual(per_signal, {})

    def test_coverage_minimums_are_declared(self) -> None:
        cov = load_config()["coverage"]
        self.assertEqual(cov["min_available_count"]["layer1"], 3)
        self.assertEqual(cov["min_available_count"]["layer2"], 4)
        self.assertEqual(cov["min_available_count"]["layer3"], 2)
        self.assertAlmostEqual(cov["min_nominal_weight_retained"], 0.60)


class TestCoverageGateIsHonest(unittest.TestCase):
    """A gate decision built on a fraction of its inputs is not a market call."""

    def test_every_stored_row_declares_its_coverage(self) -> None:
        missing = [
            row.date
            for row in _df().itertuples()
            if "coverage_ok" not in json.loads(row.payload_json)
        ]
        self.assertEqual(missing[:5], [], f"{len(missing)} rows do not declare coverage")

    def test_an_unreliable_layer_forces_a_neutral_multiplier(self) -> None:
        """Without this, a dead feed publishes "UNCONFIRMED, 0.80x" as though the market moved."""
        offenders: list[str] = []
        for row in _df().itertuples():
            payload = json.loads(row.payload_json)
            if payload.get("coverage_ok") is False and payload.get("ssi_multiplier") != 1.0:
                offenders.append(row.date)
        self.assertEqual(
            offenders[:5], [], f"{len(offenders)} rows size off an incomplete composite"
        )

    def test_a_dropped_component_always_says_why(self) -> None:
        offenders: list[str] = []
        for row in _df().tail(60).itertuples():  # recent rows carry the richer schema
            payload = json.loads(row.payload_json)
            for layer in (payload.get("layers") or {}).values():
                for key, comp in (layer.get("components") or {}).items():
                    if comp.get("excluded_from_score") and not comp.get("excluded_reason"):
                        offenders.append(f"{row.date}:{key}")
        self.assertEqual(offenders[:5], [], "components excluded without a stated reason")


class TestPatternSignoffGate(unittest.TestCase):
    """SQUEEZE / LIQUIDITY EXIT must not be published while sign-off is held.

    He said yes to *showing* them on 2026-08-02 (option B, display and alert only) and declined
    the *thresholds* on 2026-08-04. So the flags stay suppressed until the thresholds land.
    """

    def test_the_gate_defaults_to_held(self) -> None:
        from src.sentiment_superindex.data import cftc_patterns as patterns

        self.assertFalse(patterns.patterns_signed_off())

    def test_suppressed_flags_are_none_not_false(self) -> None:
        """`False` asserts "no squeeze today", which rejected thresholds cannot support."""
        from api.services.reports_service import _layer3_flags

        flags = _layer3_flags(
            {"squeeze_setup": True, "liquidity_exit": True, "positioning_pattern": "squeeze"}
        )
        self.assertIsNone(flags["squeeze_setup"])
        # Rohit 17 Dec 3g: liquidity exit is published as PROVISIONAL; squeeze stays held.
        self.assertTrue(flags["liquidity_exit"])
        self.assertEqual(flags["pattern_signoff"]["status"], "HELD")

    def test_stored_rows_do_not_assert_a_pattern(self) -> None:
        offenders: list[str] = []
        for row in _df().tail(30).itertuples():
            meta = (json.loads(row.payload_json).get("inputs_meta") or {}).get(
                "layer3_cftc"
            ) or {}
            if meta.get("squeeze_setup") or meta.get("liquidity_exit"):
                offenders.append(row.date)
        self.assertEqual(offenders, [], "unapproved pattern flags are being published")


# ─────────────────────────────────────────────────────────────────────────────
# End to end — needs a running API
# ─────────────────────────────────────────────────────────────────────────────

_API = os.environ.get("SSI_E2E_BASE_URL", "http://127.0.0.1:8507/api/v1")
_KEY = os.environ.get("SSI_E2E_API_KEY", "")


def _get(path: str) -> dict:
    import urllib.error
    import urllib.request

    req = urllib.request.Request(f"{_API}{path}")
    if _KEY:
        req.add_header("X-API-Key", _KEY)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:  # pragma: no cover - environment dependent
        if exc.code == 401:
            pytest.skip("API requires a key; set SSI_E2E_API_KEY")
        raise
    except Exception as exc:  # pragma: no cover - environment dependent
        pytest.skip(f"SSI API not reachable at {_API}: {exc}")


@pytest.mark.e2e
class TestApiEndToEnd(unittest.TestCase):
    """Contract of what the API actually serves. Skips when no API is running."""

    def test_summary_carries_the_fields_a_consumer_needs(self) -> None:
        body = _get("/macro/ssi/summary")
        for key in (
            "date",
            "ssi_level",
            "ssi_percentile_5y",
            "ssi_multiplier",
            "coverage_ok",
            "layer2_status",
        ):
            self.assertIn(key, body)
        self.assertIn(body["ssi_multiplier"], (0.8, 1.0, 1.2))
        self.assertGreaterEqual(body["ssi_percentile_5y"], 0.0)
        self.assertLessEqual(body["ssi_percentile_5y"], 100.0)

    def test_history_date_range_is_uncapped(self) -> None:
        """The 90-row clamp would have silently truncated a multi-year study."""
        today = pd.Timestamp.now().strftime("%Y-%m-%d")
        body = _get(f"/macro/ssi/history?start={HISTORY_START}&end={today}")
        self.assertGreater(body["days_available"], 90)
        self.assertIsNone(body["days_requested"])

    def test_history_days_path_is_still_clamped(self) -> None:
        body = _get("/macro/ssi/history?days=999")
        self.assertEqual(body["days_requested"], 90)

    def test_history_series_is_clean(self) -> None:
        today = pd.Timestamp.now().strftime("%Y-%m-%d")
        rows = _get(f"/macro/ssi/history?start={HISTORY_START}&end={today}")["series"]
        dates = [r["date"] for r in rows]
        self.assertEqual(dates, sorted(dates), "series is not chronological")
        self.assertEqual(len(dates), len(set(dates)), "duplicate dates in the series")
        weekend = [d for d in dates if pd.Timestamp(d).day_name() in ("Saturday", "Sunday")]
        self.assertEqual(weekend[:5], [], "weekend rows served to a consumer")

    def test_layers_endpoint_publishes_six_layer2_votes(self) -> None:
        body = _get("/analytics/sentiment/layers")
        votes = body["layer2_gate_votes"]
        self.assertEqual(len(votes), 6)
        self.assertEqual(
            sorted(v["input"] for v in votes),
            sorted(
                [
                    "mcclellan",
                    "nh_nl_ratio",
                    "hyg_lqd",
                    "skew",
                    "vix_ratio",
                    "pct_above_200dma",
                    # CBOE SKEW scores again since 2026-11-24 (bearish, score-only, no vote).
                    "skew",
                ]
            ),
        )

    def test_layers_endpoint_suppresses_unapproved_flags(self) -> None:
        flags = _get("/analytics/sentiment/layers")["layer3_flags"]
        self.assertIsNone(flags["squeeze_setup"])
        self.assertIsNone(flags["liquidity_exit"])
        self.assertEqual(flags["pattern_signoff"]["status"], "HELD")

    def test_the_api_and_the_database_agree(self) -> None:
        """Three surfaces read the same day; a divergence means one is serving a stale file."""
        summary = _get("/macro/ssi/summary")
        df = _df()
        row = df[df.date == summary["date"]]
        if row.empty:
            self.skipTest(f"{summary['date']} not in ssi.db yet")
        self.assertAlmostEqual(float(row.ssi_level.iloc[0]), summary["ssi_level"], places=4)
        self.assertAlmostEqual(
            float(row.ssi_multiplier.iloc[0]), summary["ssi_multiplier"], places=4
        )

    def test_cot_staleness_is_reported_on_the_release_basis(self) -> None:
        """Reporting the position-date age put the tile at "9 days, cap 8" on a day the layer
        was correctly scored — the display contradicting the score."""
        meta = _get("/macro/sentiment/positioning")["inputs_meta"]["layer3_cftc"]
        self.assertEqual(meta["stale_days_basis"], "release_date")
        self.assertIn("position_age_days", meta)
        if meta.get("scored_in_ssi"):
            self.assertLessEqual(meta["stale_days"], meta["max_stale_days"])


if __name__ == "__main__":
    unittest.main()


class TestBackfillDurability(unittest.TestCase):
    """A backfill must survive the daily pull.

    The 2026-09-03 breadth backfill was reverted within the hour: `pct_above_200dma` went from
    3,186 rows back to 1,677 starting 2020 again. Cause — `pull_all` calls
    `fetch_pct_above_200dma("2015-01-01")` and the pull filtered *its own cache* by that start
    before re-saving, so any history deeper than the caller's floor was discarded on every run.
    Trimming the live download is right; trimming our own accumulated history is data loss.
    """

    def test_the_pulls_do_not_filter_their_own_cache(self) -> None:
        import inspect

        from src.sentiment_superindex.data import (
            mcclellan_pull,
            nh_nl_pull,
            pct_200dma_pull,
        )

        for module, fn_name in (
            (pct_200dma_pull, "fetch_pct_above_200dma"),
            (nh_nl_pull, "fetch_nh_nl_ratio"),
            (mcclellan_pull, "fetch_mcclellan_oscillator"),
        ):
            with self.subTest(module=module.__name__):
                src = inspect.getsource(getattr(module, fn_name))
                self.assertNotIn(
                    "filter_series_from(cached", src,
                    f"{module.__name__} truncates its own cache on every pull",
                )
                self.assertIn(
                    "filter_series_from(live", src,
                    f"{module.__name__} should still bound the live download",
                )


class TestMcclellanEmaWarmup(unittest.TestCase):
    """The oscillator's own initialisation must never reach the cache.

    `ewm(adjust=False)` seeds both EMAs on the first observation, so their difference is *exactly*
    0.0 on row one. The daily pull recomputes over a rolling 5-year window from a cold start and
    `merge_series` prefers the new value, so every run planted its window's cold-start zero over
    the warm cached value. 2021-09-03 came back three times on 2026-09-03 no matter how often the
    series was cleaned, which is what identified the mechanism.
    """

    def test_a_cold_start_segment_yields_no_exact_zero(self) -> None:
        from src.sentiment_superindex.data.mcclellan_pull import _classic_mcclellan

        net = pd.Series(
            range(-60, 60), index=pd.bdate_range("2021-01-01", periods=120), dtype=float
        )
        osc = _classic_mcclellan(net)
        self.assertEqual((osc == 0).sum(), 0)
        self.assertLess(len(osc), len(net), "warmup rows were not discarded")

    def test_missing_days_are_dropped_not_zero_filled(self) -> None:
        """`fillna(0)` asserts "as many fell as rose" on a day with no data.

        Checked against the source with the docstring stripped — the docstring deliberately names
        `fillna(0)` when explaining the old defect, and the first version of this test matched that
        prose instead of the code.
        """
        import ast
        import inspect

        from src.sentiment_superindex.data import mcclellan_pull

        tree = ast.parse(inspect.getsource(mcclellan_pull._classic_mcclellan).strip())
        fn = tree.body[0]
        if isinstance(fn.body[0], ast.Expr) and isinstance(fn.body[0].value, ast.Constant):
            fn.body = fn.body[1:]  # drop the docstring
        code = ast.unparse(fn)
        self.assertNotIn("fillna(0)", code, "missing days are being zero-filled again")
        self.assertIn("dropna()", code)

"""SSI known gaps — the specification for what is still broken, as executable tests.

**These are expected to FAIL today.** Every one is marked `xfail(strict=True)`, which means:

* today it reports as `xfailed` — a known gap, not a broken build, so CI stays green;
* the moment the underlying issue is actually fixed, the unexpected pass becomes a **hard
  failure**, forcing whoever fixed it to come here, delete the marker, and move the test into
  `test_ssi_contract.py`.

That is the point. A to-do list rots; a strict xfail cannot. It tells you the day something starts
working, and it refuses to let a fix land silently.

Each test's docstring carries the evidence and what "fixed" means, so nobody has to reconstruct
the reasoning from a one-line assertion. Cross-references:

* `docs/ssi_validation/SSI_PENDING_ISSUES_20260903.md` — the same items in prose, with owners
* `docs/ssi_validation/SSI_LAYER_ISSUE_REGISTER_20260903.md` — which were ever mailed to Rohit sir

Run just these:      pytest tests/test_ssi_known_gaps.py -v
See which now pass:  pytest tests/test_ssi_known_gaps.py -v -rX
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.config_paths import SSI_DATA_DIR, SSI_DB  # noqa: E402

ARTIFACTS = _ROOT / "macro_intelligence" / "analysis" / "ssi_validation"
HISTORY_START = "2015-01-01"


def _csv(name: str, value_col: str) -> pd.Series:
    path = SSI_DATA_DIR / name
    if not path.exists():
        pytest.skip(f"{name} not present")
    return pd.read_csv(path, parse_dates=["date"]).set_index("date")[value_col].dropna()


def _stored_dates() -> list[str]:
    if not SSI_DB.exists():
        pytest.skip("ssi.db not present")
    con = sqlite3.connect(SSI_DB)
    try:
        return [r[0] for r in con.execute("select date from ssi_daily order by date")]
    finally:
        con.close()


# ─────────────────────────────────────────────────────────────────────────────
# Layer 1 — input coverage
# ─────────────────────────────────────────────────────────────────────────────


# Closed 2026-11-23: NAAIM went behind a member login ~Jul 2026; StockCharts `!NAAIM` now
# supplies the weekly print (src/sentiment_superindex/data/stockcharts.py). Kept as a live guard.
def test_naaim_is_fresh_enough_to_score() -> None:
    """NAAIM is 35% of Layer 1 and has not printed since 2026-07-29.

    Every free route was re-checked on 2026-08-20 and again 2026-09-03 and all are closed: the
    exposure-index page dropped its table, `index.naaim.org` requires sign-in, both public
    iframes are frozen at 2026-05-13 and 2026-05-06 (older than our own cache), the Wayback
    Machine has nothing after June 2026, and FRED carries no NAAIM series.

    Consequence: Layer 1 runs on 3 of its 4 signals every day, weights renormalised to
    AAII 46.2 / Put-Call 30.8 / CNN 23.1 against a spec of 30 / 20 / 15.

    **Fixed when:** the cache carries a print inside the 8-day weekly cap, whether scraped or
    hand-entered under the `manual` provenance tag the cache already reserves.
    """
    from src.sentiment_superindex.config import staleness_policy

    naaim = _csv("naaim_exposure.csv", "exposure")
    age = (pd.Timestamp.now().normalize() - naaim.index.max().normalize()).days
    assert age <= staleness_policy()[0]["weekly"], (
        f"NAAIM is {age} days old; last print {naaim.index.max().date()}"
    )


@pytest.mark.xfail(
    strict=True,
    reason="CBOE stopped publishing totalpc.csv after 2019-10-04 and the CNN replacement starts "
    "2020-07-14. The documented fill is the Equibles API and EQUIBLES_API_KEY is not set. "
    "Pending item A2.",
)
def test_put_call_has_no_multi_month_gap() -> None:
    """Put/Call is 20% of Layer 1 and has a 284-day hole across the whole COVID crash.

    Nothing between **2019-10-04 and 2020-07-14** — the only gap over five days in a 5,550-row
    series. Layer 1 therefore ran at its bare 3-of-4 minimum right through the crash, and for
    2020-06-09 to 2020-07-08 it fell below the coverage floor entirely.

    This is not cosmetic: Tests 1, 2 and 9 all lean on COVID, and Test 9's entire finding is that
    percentile beats z-score *in the 2020 and 2022 crises*.

    **Fixed when:** the series has no gap longer than a week anywhere in its span.
    """
    s = _csv("put_call_ema.csv", "put_call_ema" if "put_call_ema" in
             pd.read_csv(SSI_DATA_DIR / "put_call_ema.csv", nrows=1).columns else "value")
    gaps = s.index.to_series().diff().dt.days
    worst = gaps.max()
    where = gaps.idxmax()
    assert worst <= 7, f"{int(worst)}-day gap ending {where.date()}"


@pytest.mark.xfail(
    strict=True,
    reason="The 21 sessions 2020-06-09..2020-07-08 cannot be scored: Layer 1 falls below its "
    "minimum input count inside the put/call gap, so build_ssi_history excludes them by design. "
    "Resolves with A2, not separately.",
)
def test_every_nyse_session_since_2015_has_an_ssi_row() -> None:
    """A consumer joining our history to returns should not hit unexplained holes.

    The gap is deliberate rather than a bug — the engine declines to score a date whose Layer 1
    cannot be built — but it is still a hole in the exported series, and Ahil's backtest has to
    know about it. Recording it as a test rather than a paragraph in a handoff note.

    **Fixed when:** the put/call gap is filled, at which point these sessions become scoreable.
    """
    import pandas_market_calendars as mcal

    stored = set(_stored_dates())
    today = pd.Timestamp.now().normalize()
    sessions = mcal.get_calendar("NYSE").schedule(start_date=HISTORY_START, end_date=today).index
    missing = [str(d.date()) for d in sessions if str(d.date()) not in stored]
    assert missing == [], f"{len(missing)} sessions have no SSI row, e.g. {missing[:6]}"


# ─────────────────────────────────────────────────────────────────────────────
# Layer 2 — the gate
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.xfail(
    strict=True,
    reason="Sheet row 40 is marked Completed but only half of it was: the gate does read the "
    "z-score norm, so no vote was dropped, but the basis is still not uniform across rows. "
    "Unifying it changes vote behaviour, so it needs a decision. Pending item D1.",
)
def test_every_layer2_vote_publishes_the_basis_it_voted_on() -> None:
    """A reader cannot currently tell which rule fired on which Layer 2 row.

    Today four of the six votes carry `norm`, `hyg_lqd` carries a `pctile` (99.95 on 2026-09-03)
    and `vix_ratio` carries neither — just a raw value and a verdict. That is exactly the
    confusion Rohit sir reported on 2026-08-02 when three rows showed raw values and three showed
    z-scores, and the three showing raw values were the three failing to confirm.

    **Fixed when:** every vote carries a `norm`, or every vote carries an explicit
    `basis` field naming what it was tested against.
    """
    if not SSI_DB.exists():
        pytest.skip("ssi.db not present")
    con = sqlite3.connect(SSI_DB)
    try:
        row = con.execute(
            "select payload_json from ssi_daily order by date desc limit 1"
        ).fetchone()
    finally:
        con.close()
    votes = (json.loads(row[0]).get("inputs") or {}).get("layer2_gate_votes") or []
    if not votes:
        pytest.skip("no layer2 votes in the latest payload")
    inconsistent = [v["input"] for v in votes if "norm" not in v and "basis" not in v]
    assert inconsistent == [], f"votes with no stated basis: {inconsistent}"


# ─────────────────────────────────────────────────────────────────────────────
# Layer 3 — CFTC
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.xfail(
    strict=True,
    reason="The configured liquidity_exit rule has silently lost its RM leg: CONFIG.yaml has "
    "`{fm_pctile_min: 80}` with no RM condition, while every spec and mail describes it as "
    "RM<30 AND FM>60. Needs Rohit sir's respec, not a threshold tweak. Pending item B3.",
)
def test_liquidity_exit_config_matches_its_specification() -> None:
    """The rule in code is not the rule anyone agreed, and this test found that out.

    B3 was written up as "the RM leg is unreachable" — RM_pct<30 covered 49.7% of weeks before the
    2023-05-02 restatement and 0.0% after, last firing 2023-03-28. That is true of the *documented*
    rule. But the rule actually in `CONFIG.yaml` is `liquidity_exit: {fm_pctile_min: 80}` — a
    single FM leg, no RM condition at all. So the pattern in code fires readily and means something
    different from the pattern in the spec.

    Which is worse than an unreachable rule: an unreachable rule is silent, whereas this one
    produces flags under a name whose definition it no longer matches. It is suppressed today by
    the sign-off gate, so nothing is published on it.

    **Fixed when:** the configured legs match the agreed definition, whatever Rohit sir respecs it
    to — or the rule is retired.
    """
    from src.sentiment_superindex.data.cftc_patterns import pattern_rules

    rule = pattern_rules().get("liquidity_exit") or {}
    assert "rm_pctile_max" in rule, (
        f"liquidity_exit is configured as {rule} — the RM leg every spec describes is absent"
    )


@pytest.mark.xfail(
    strict=True,
    reason="The CFTC Traders in Financial Futures report begins in 2006, so with a 156-week "
    "window the first rankable week is 2009-06-02. There is no 2003 file to download. Needs a "
    "decision between a shorter window, an expanding window, or the legacy report. Item A3.",
)
def test_cftc_percentiles_cover_the_2008_crisis() -> None:
    """Sheet row 75 asks for percentiles valid from 2006 so 2008 enters the forward returns.

    It is not achievable by backfilling — the data does not exist. Encoded as a test so the gap
    stays visible rather than being rediscovered each time someone asks why 2008 is missing from
    every CFTC grid.

    **Fixed when:** a decision lands and the percentile column is populated across 2008.
    """
    path = _ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"
    if not path.exists():
        pytest.skip("CFTC export absent")
    df = pd.read_csv(path, parse_dates=["Date"]).set_index("Date").sort_index()
    crisis = df.loc["2008-01-01":"2008-12-31", "FM_Pctile_3yr_Rolling"].dropna()
    assert len(crisis) > 40, f"only {len(crisis)} ranked weeks in 2008"


# ─────────────────────────────────────────────────────────────────────────────
# Layer 4 — regime
# ─────────────────────────────────────────────────────────────────────────────


@pytest.mark.xfail(
    strict=True,
    reason="build_regime_block() takes no as-of date; historical rows honestly return "
    "available=false rather than stamping today's labels. Making it point-in-time needs "
    "historical VIX percentile and HY OAS as-of, which is macro-side work. Item C4.",
)
def test_layer4_regime_is_point_in_time() -> None:
    """Refusing to answer is honest, but it is still a missing capability.

    Until 2026-09-03 every backdated row carried `NORMAL / ABOVE_MA200 / BENIGN` — 2026's regime
    on a 2015 date — which is look-ahead for anyone joining stored history to forward returns.
    The guard closed the leak; it did not build the feature.

    **Fixed when:** a historical row carries a regime evaluated as of that date. Note the
    consumer-facing alternative that already works today: `GET /macro/regime/history`.
    """
    if not SSI_DB.exists():
        pytest.skip("ssi.db not present")
    con = sqlite3.connect(SSI_DB)
    try:
        # The rebuilt history (rows not written live on their own date) is what still lacks a
        # point-in-time regime. Since 2026-11-05 the nightly stamps its own row live, so the
        # newest row proves nothing; the oldest rebuilt row is the honest probe.
        row = con.execute(
            "select date, payload_json from ssi_daily where date < ? "
            "and substr(coalesce(created_at, ''), 1, 10) != date order by date limit 1",
            (pd.Timestamp.now().strftime("%Y-%m-%d"),),
        ).fetchone()
    finally:
        con.close()
    if not row:
        pytest.skip("no historical rows")
    regime = json.loads(row[1]).get("regime") or {}
    assert regime.get("vix_regime"), f"{row[0]} has no point-in-time regime"


# ─────────────────────────────────────────────────────────────────────────────
# Validation programme
# ─────────────────────────────────────────────────────────────────────────────


def test_test15_has_a_real_result() -> None:
    """The completed four-shard rerun must remain available and non-empty.

    The runner used Python 3.12 against a `cpython-310`-only C++ module, so `import cpp_functions`
    resolved to an empty namespace package with 0 symbols and no ImportError; a missing
    `data.initialize_data()` made every symbol lookup raise `NameError: df_stake`; and the scan
    loop caught both silently. Worse, the failed run left shard caches marked `scan_complete`, so
    every re-run since 2026-08-11 replayed the zero in ~25 seconds without scanning a date.

    This used to be a strict expected failure. The non-void artifact now exists, so this is a
    normal regression test: losing it or replacing it with another n=0 artifact must fail CI.
    """
    artifacts = sorted(ARTIFACTS.glob("15_sbi_short_2*.json"))
    real = [p for p in artifacts if "VOID" not in p.name]
    assert real, "no non-void Test 15 artifact"
    latest = json.loads(real[-1].read_text())
    assert latest.get("n_short_entries", 0) > 0, f"{real[-1].name} still reports n=0"


@pytest.mark.xfail(
    strict=True,
    reason="8 of the 2026-09-03 re-runs (10, 20, 22, 01/02, 09, 12, 14, 21) predate the "
    "publication-lag fix that landed at 14:05 and the rebuild that finished at 14:21, so they "
    "score against a composite that has since moved. Section 0 of the pending-issues doc.",
)
def test_no_validation_artifact_predates_the_engine_it_scores() -> None:
    """An artifact dated today can still be stale if the inputs moved after it ran.

    This is the failure Rohit sir warned about on 2026-08-06 in a form he did not anticipate: not
    two people re-running the same grid, but one changing the inputs under the other's grid. The
    artifacts still carry today's date, so nothing looks wrong until you check the clock.

    **Fixed when:** every artifact is newer than the last change to the scoring engine.
    """
    engine_files = [
        _ROOT / "src/sentiment_superindex/data/staleness.py",
        _ROOT / "src/sentiment_superindex/engine/superindex.py",
        _ROOT / "src/sentiment_superindex/engine/positioning.py",
        _ROOT / "macro_intelligence/SSI_CONFIG.yaml",
    ]
    engine_mtime = max(p.stat().st_mtime for p in engine_files if p.exists())
    stale = [
        p.name
        for p in ARTIFACTS.glob("*.json")
        if "VOID" not in p.name and p.stat().st_mtime < engine_mtime
    ]
    assert stale == [], f"{len(stale)} artifacts predate the current engine, e.g. {stale[:6]}"


@pytest.mark.xfail(
    strict=True,
    reason="The Approve column in docs/ssi_validation/SIGNOFF.md has never been filled. "
    "Nothing in the SSI threshold set has ever been signed off. Item D5.",
)
def test_signoff_sheet_has_been_signed() -> None:
    """The sign-off sheet is the record of what was approved, and it records nothing.

    Until 2026-09-03 it also *read* as though the suite were finished — listing Tests 3 and 4 as
    DONE while they had been held since 7 August, and Test 16 as 12/12 when it was 11 PASS and
    1 WARN. The text is corrected; the approvals are still absent.

    **Fixed when:** the Approve column has entries and the signature line is filled.
    """
    path = _ROOT / "docs/ssi_validation/SIGNOFF.md"
    if not path.exists():
        pytest.skip("SIGNOFF.md absent")
    text = path.read_text()
    assert "**Signed:** _______________" not in text, "signature line is still blank"


@pytest.mark.xfail(
    strict=True,
    reason="margin_debt was serving FRED MDSP (mortgage debt service as a share of disposable "
    "income) under the name margin debt. Quarantined 2026-09-03 rather than substituting another "
    "plausible-looking id, which is what caused the original defect. Item D4.",
)
def test_margin_debt_has_a_real_source() -> None:
    """Not scored in the SSI, so nothing published moved — but Test 21's row is void.

    FINRA publishes the monthly margin statistics on finra.org; the Z.1 broker-dealer lines on
    FRED are quarterly and measure something else again.

    **Fixed when:** a source is agreed and `fetch_margin_debt()` returns rows that are actually
    broker debit balances.
    """
    from src.sentiment_superindex.data.margin_debt_pull import fetch_margin_debt

    series = fetch_margin_debt()
    assert not series.empty, "no margin-debt source configured"


# ─────────────────────────────────────────────────────────────────────────────
# Deployment parity — opt in, needs the prod clone on the same host
# ─────────────────────────────────────────────────────────────────────────────

_PROD_DB = Path("/home/ubuntu/uiv2/prod/MindWealth_UI/macro_intelligence/data/ssi/ssi.db")


@pytest.mark.xfail(
    strict=True,
    reason="Prod has none of the 2026-09-03 work: its ssi.db holds ~49 days, its CNN file starts "
    "2018 with the backfill missing, and its CFTC series still carries the 2023 unit break. "
    "Needs the merge plus a rebuild on prod, in that order. Item F1.",
)
@pytest.mark.skipif(
    os.environ.get("SSI_CHECK_PROD") != "1",
    reason="set SSI_CHECK_PROD=1 to compare against the prod clone (read-only)",
)
def test_prod_history_matches_dev() -> None:
    """Rohit sir reads the website, which is served from prod.

    Read-only: this opens the prod database and never writes to it. The point is that "the SSI is
    fixed" is not a true statement about the surface he actually looks at until this passes.

    **Fixed when:** prod's stored history is the same depth as dev's.
    """
    if not _PROD_DB.exists():
        pytest.skip("prod clone not on this host")
    con = sqlite3.connect(f"file:{_PROD_DB}?mode=ro", uri=True)
    try:
        prod_rows = con.execute("select count(*) from ssi_daily").fetchone()[0]
    finally:
        con.close()
    dev_rows = len(_stored_dates())
    assert prod_rows >= dev_rows * 0.95, f"prod has {prod_rows} rows, dev has {dev_rows}"

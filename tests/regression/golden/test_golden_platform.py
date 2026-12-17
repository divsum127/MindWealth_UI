"""Golden tier: the data and dev API Rohit reads, checked without any LLM call.

Needs the dev API (REGRESSION_API_BASE, default http://127.0.0.1:8507) for the
API checks; local-data checks run on the trade_store files of this checkout.
Every check here is an issue Rohit has reported at least once.
"""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

from tests.regression import _support as S

needs_api = pytest.mark.skipif(not S.api_reachable(), reason="dev API not reachable")


# ── reports: Outstanding count and raw-price spot check ──────────────────


def test_outstanding_report_present_and_on_a_trading_day():
    path = S.latest_report()
    assert path is not None, "no *_outstanding_signal.csv in trade_store/US"
    day = path.name[:10]
    assert S.is_trading_day(day), f"outstanding report dated {day}, not a trading day"


def test_outstanding_spot_check_matches_raw_prices():
    results = S.spot_check_rows(S.load_outstanding(), n=10)
    assert len(results) >= 8, "too few parsable open rows to spot-check"
    bad = [r for r in results if any(v is False for k, v in r.items() if k != "row")]
    checks = sum(1 for r in results for k, v in r.items() if k != "row" and v is not None)
    assert not bad, f"{len(bad)} of {len(results)} rows disagree with raw OHLC ({checks} checks): {bad}"


@needs_api
def test_api_outstanding_count_matches_report_file():
    df = S.load_outstanding()
    counts = S.api_get("/signals/counts")["outstanding"]
    assert counts["total"] == len(df)
    assert counts["exited"] == len(df) - len(S.open_rows(df))


def test_chatbot_inventory_block_matches_report():
    from chatbot.prior_turn_guard import build_outstanding_inventory_block

    df = S.load_outstanding()
    c = S.side_counts(S.open_rows(df))
    block = build_outstanding_inventory_block(df)
    assert f"Open signals (Exit column 'No Exit Yet'): {c['total']} (long {c['long']}, short {c['short']})" in block


# ── chatbot data layer (no LLM) ──────────────────────────────────────────


def test_chatbot_as_of_is_a_trading_day():
    from chatbot.data_as_of import last_close_date

    day = last_close_date()
    assert day and S.is_trading_day(day), f"chatbot DATA AS-OF {day} is not a trading day"


@pytest.mark.parametrize("assets", [["MSFT", "META"], ["NVDA"], ["HDFCBANK.NS"], ["MCY.NZ"]])
def test_open_entry_load_has_no_exit_fired_rows_and_tags_sources(assets):
    from chatbot.smart_data_fetcher import SOURCE_COL, SmartDataFetcher

    df = SmartDataFetcher()._load_entry_source_dataframe(assets=assets)
    if df.empty:
        pytest.skip(f"no open rows for {assets} today")
    if "exit_fired" in df.columns:
        # The live Outstanding report wins over the flag (core can list a row as
        # No Exit Yet while entry.csv says exit_fired, e.g. HDFCBANK.NS 15 Nov).
        listed = set(S.open_rows(S.load_outstanding())[S.COMPOUND].astype(str))
        fired = df["exit_fired"].astype(str).str.lower().isin(["true", "1", "yes"]) & ~df[
            "Symbol, Signal, Signal Date/Price[$]"
        ].astype(str).isin(listed)
        assert not fired.any(), f"exit_fired rows served as open: {df[fired]['Symbol, Signal, Signal Date/Price[$]'].tolist()}"
    assert df[SOURCE_COL].notna().all()
    syms = set(df["Symbol, Signal, Signal Date/Price[$]"].astype(str).str.split(",").str[0])
    assert syms <= set(assets)


# ── SSI ───────────────────────────────────────────────────────────────────


@needs_api
def test_ssi_inputs_all_live_and_fresh():
    d = S.api_get("/macro/sentiment/positioning")
    assert d["coverage_ok"] is True, d.get("coverage_unreliable_layers")
    comps = {
        f"{layer}.{name}": c
        for layer, v in d["layers"].items()
        for name, c in (v.get("components") or {}).items()
    }
    assert len(comps) >= 13, f"only {len(comps)} SSI inputs: {sorted(comps)}"
    excluded = [k for k, c in comps.items() if c.get("excluded")]
    assert not excluded, f"excluded SSI inputs: {excluded}"
    meta = {k: v for layer in d["inputs_meta"].values() if isinstance(layer, dict)
            for k, v in layer.items() if isinstance(v, dict) and "stale_days" in v}
    stale = {k: (v["stale_days"], v["max_stale_days"]) for k, v in meta.items()
             if v.get("max_stale_days") is not None and v["stale_days"] > v["max_stale_days"]}
    assert not stale, f"stale SSI inputs (days, max): {stale}"


@needs_api
def test_ssi_multiplier_is_one_number_everywhere():
    summary = S.api_get("/macro/ssi/summary")
    mult = S.api_get("/macro/ssi/multiplier")
    pos = S.api_get("/macro/sentiment/positioning")
    values = {summary["ssi_multiplier"], mult["ssi_multiplier"], pos["ssi_multiplier"]}
    assert len(values) == 1, f"SSI multiplier differs across endpoints: {values}"
    assert summary["ssi_level"] == mult["ssi_level"] == pos["ssi_level"]


@needs_api
def test_no_not_provided_text_in_macro_outputs():
    blobs = {
        "narrative": json.dumps(S.api_get("/macro/narrative")),
        "status": json.dumps(S.api_get("/macro/status")),
        "ssi_summary": json.dumps(S.api_get("/macro/ssi/summary")),
    }
    claude = S.REPO / "chatbot" / "data" / "claude_report.txt"
    if claude.is_file():
        blobs["claude_report"] = claude.read_text(errors="ignore")
    hits = {k: m.group(0) for k, v in blobs.items()
            for m in [re.search(r"Not provided[^.\"]{0,60}", v)] if m}
    # [W38]: core send_email.py was fixed 23 Nov 22:09 UTC, after that night's
    # 22:00 run had loaded the old code, so the 23 Nov report still says it.
    # Pending only until the first report written by the fixed code.
    if set(hits) == {"claude_report"} and _report_date() <= "2026-11-23":
        pytest.xfail(f"[W38] re-check after the 24 Nov 22:00 UTC run (report {_report_date()}): {hits}")
    assert not hits, f"'Not provided' text found: {hits}"


def test_claude_report_never_says_an_exit_reinforces():
    """[W-xf 25 Nov] Rohit: "exit should not reinforce a long". Only same-direction ENTRY
    signals reinforce; an exit is a caution or context. Checks the Claude report the
    chatbot serves and the latest one in core trade_store."""
    paths = [S.REPO / "chatbot" / "data" / "claude_report.txt"]
    core = sorted(Path("/home/ubuntu/MindWealth/trade_store/US").glob("*_claude_signals_report.txt"))
    if core:
        paths.append(core[-1])
    ok = re.compile(r"not reinforc|never reinforc|no reinforc|exits? (?:never|do not|don't) reinforc|exits? never do\b", re.I)
    bad = re.compile(r"exit[^\n]{0,200}reinforc|reinforc[^\n]{0,200}exit", re.I)
    hits = {}
    for path in paths:
        if path.is_file():
            lines = [l.strip()[:160] for l in path.read_text(errors="ignore").splitlines()
                     if bad.search(l) and not ok.search(l)]
            if lines:
                hits[str(path)] = lines[:3]
    assert not hits, f"report says an exit reinforces something: {hits}"


def _report_date() -> str:
    """Date of the latest Claude signals report synced into this checkout."""
    files = sorted(S.TRADE_US.glob("*_claude_signals_report.txt")) or sorted(S.TRADE_US.glob("*_outstanding_signal.csv"))
    return files[-1].name[:10] if files else "9999-99-99"


# ── macro levels ─────────────────────────────────────────────────────────


@needs_api
def test_macro_variables_percentiles_in_range_and_units_shown():
    d = S.api_get("/macro/runic/variables/current")
    bad_pct, no_units = [], []
    for v in d["variables_dashboard"]:
        p = v.get("pctile_3yr")
        if p is not None and not (0 <= float(p) <= 100):
            bad_pct.append((v["variable"], p))
        shown = str(v.get("current_display") or "")
        if v["variable"] in ("HY", "WALCL", "CNH", "WTI", "GSR", "CURVE", "CPI", "CAPE", "CFTC") and not re.search(
            r"%|bps|x\b|pp|contracts|change", shown
        ):
            no_units.append((v["variable"], shown))
    assert not bad_pct, f"percentiles outside 0-100: {bad_pct}"
    assert not no_units, f"CURRENT without units: {no_units}"


@needs_api
def test_runic_run_uses_the_daily_close():
    st = S.api_get("/macro/status")
    stamp = st.get("runic_generated_at_et") or ""
    m = re.search(r"(\d{4}-\d\d-\d\d)T(\d\d):(\d\d)", stamp)
    assert m, f"no Runic generation time: {stamp}"
    from datetime import date, time

    from src.macro_intelligence.data.us_market_calendar import nyse_close_time

    # 16:00 ET normally, 13:00 ET on NYSE early-close days (27 Nov, 24 Dec 2026); a weekend or
    # holiday run has no session to wait for.
    run_day = date.fromisoformat(m.group(1))
    # A rerun on a later morning for an earlier session (e.g. 3 Dec 07:10 ET writing the 2 Dec close)
    # is after that session's close, so it already uses the daily close.
    snap = json.loads(Path("macro_intelligence/output/runic_output.json").read_text(encoding="utf-8"))
    data_day = date.fromisoformat(str(snap.get("date"))[:10]) if snap.get("date") else run_day
    if data_day < run_day:
        return
    close_t = nyse_close_time(run_day)
    ran = time(int(m.group(2)), int(m.group(3)))
    assert close_t is None or ran >= close_t, f"Runic ran before the {close_t} ET close: {stamp}"


# ── conviction ───────────────────────────────────────────────────────────


@needs_api
def test_sftby_is_not_labelled_a_buy_while_coverage_is_incomplete():
    d = S.api_get("/conviction/lookup/SFTBY")
    verdict = str((d.get("if_buy_signal") or {}).get("verdict") or "")
    if d.get("coverage_incomplete"):
        assert "BUY" not in verdict.upper().replace("IF_BUY", ""), verdict
    assert d.get("business_type") == "holding_company"

"""System price vs live market price (Rohit, WhatsApp 23 Nov 2026, 19:20 ET).

The chatbot quoted META at 560.84 (20 Nov close; the 23 Nov sync had not finished)
while the market closed at 597.60. No network here: quotes are injected.
"""

import pandas as pd
import pytest

from chatbot import live_price_check as L

TARGETS = (
    "Targets (Historic Rise or Fall to Pivot/Avg % Gain of Historic Winning trades/"
    "Function Specific Target/Horizontal/F-Stack 1/F-Stack 2/EMA 200) [$]"
)
STOPS = "Stop Loss (Recent Extrema/Horizontal/F-Stack 1/F-Stack 2/F-Track 1/F-Track 2/EMA 200) [$]"


@pytest.fixture(autouse=True)
def _enabled(monkeypatch):
    monkeypatch.setattr(L, "ENABLED", True)


def _row(sym="META", side="Long", entry=657.15, day="2026-11-20", px=560.84):
    return {
        L.COMPOUND_COL: f"{sym}, {side}, 2025-12-16 (Price: {entry})",
        L.TODAY_COL: f"{day} (Price: {px}), 14.66% below",
        TARGETS: "694.02/720.89/No target/No target/842.48/No target/671.07",
        STOPS: "540.00/No stop loss/No stop loss/No stop loss/No stop loss/No stop loss/No stop loss",
    }


def _quote(price, day="2026-11-23", source="yfinance", usable=True, ext=None):
    q = L.LiveQuote("META", price, day, "close", source, "2026-11-23 19:20 ET", usable_for_math=usable)
    if ext:
        q.extended_price, q.extended_label = ext, "post-market 19:20 ET"
    return q


def _check(df, quote):
    return L.run_checks(df, quote_fn=lambda s, sp: quote)


def test_stale_system_price_is_material_and_recomputed():
    [c] = _check(pd.DataFrame([_row()]), _quote(597.60, ext=601.16))
    assert c.status == "MATERIAL"
    assert c.diff_pct == pytest.approx(6.55, abs=0.01)
    r = c.rows[0]
    assert r["mtm_market_pct"] == pytest.approx(-9.06, abs=0.01)
    assert r["mtm_system_pct"] == pytest.approx(-14.66, abs=0.01)
    assert any(l.startswith("Target Pivot 694.02: +16.13% vs market") for l in r["levels"])
    assert any(l.startswith("Stop RecentExtrema 540.00: -9.64% vs market") for l in r["levels"])
    block = L.format_section([c])
    assert "System 560.84 (2026-11-20 close, nightly sync)" in block
    assert "Market 597.60 (2026-11-23 close, yfinance, checked 2026-11-23 19:20 ET)" in block
    assert "Extended hours: 601.16" in block and "info only" in block
    assert "MTM on market -9.06% (system -14.66%)" in block


def test_nearest_stop_recomputed_on_market():
    row = {k: v for k, v in _row().items() if k not in (TARGETS, STOPS)}
    row.update(nearest_support_stop=556.26, nearest_support_stop_type="F-Stack 1")
    [c] = _check(pd.DataFrame([row]), _quote(597.60))
    assert "Nearest stop 556.26 (F-Stack 1): -6.92% vs market" in c.rows[0]["levels"]


def test_asked_ticker_without_rows_still_checked(monkeypatch):
    monkeypatch.setattr(L, "_system_from_stock_data", lambda s: ("2026-11-20", 560.84))
    checks = L.run_checks(pd.DataFrame(), assets=["meta"], quote_fn=lambda s, sp: _quote(597.60))
    assert [(c.symbol, c.status, c.system_price) for c in checks] == [("META", "MATERIAL", 560.84)]
    assert checks[0].rows == []


def test_short_mtm_sign_flips():
    [c] = _check(pd.DataFrame([_row(side="Short", entry=600.0)]), _quote(597.60))
    assert c.rows[0]["mtm_market_pct"] == pytest.approx(0.40, abs=0.01)


def test_fresh_system_price_in_line_no_recompute():
    [c] = _check(pd.DataFrame([_row(day="2026-11-23", px=597.60)]), _quote(597.60))
    assert c.status == "IN_LINE" and c.rows == []


def test_newer_bar_small_gap_is_newer_in_line():
    [c] = _check(pd.DataFrame([_row(px=596.0)]), _quote(597.60))
    assert c.status == "NEWER_IN_LINE" and c.rows == []


def test_source_failure_falls_back_to_system_with_note():
    [c] = _check(pd.DataFrame([_row()]), None)
    assert c.status == "UNAVAILABLE"
    block = L.format_section([c])
    assert "live check unavailable" in block
    assert "system price as of <date>" in block


def test_raising_quote_fn_never_breaks_answer():
    def boom(s, sp):
        raise RuntimeError("yahoo down")

    [c] = L.run_checks(pd.DataFrame([_row()]), quote_fn=boom)
    assert c.status == "UNAVAILABLE"


def test_web_fallback_is_display_only():
    [c] = _check(pd.DataFrame([_row()]), _quote(600.0, day="", source="tavily", usable=False))
    assert c.status == "WEB_ONLY" and c.rows == []
    assert "unverified" in L.format_section([c])


def test_get_live_quote_falls_through_sources_and_caches():
    L.clear_cache()
    calls = []

    def yf_fail(s, sp):
        calls.append("yf")
        raise TimeoutError

    def web(s, sp):
        calls.append("web")
        return _quote(600.0, source="tavily", usable=False)

    q1 = L.get_live_quote("META", 560.84, fetchers=[yf_fail, web])
    q2 = L.get_live_quote("META", 560.84, fetchers=[yf_fail, web])
    assert q1 is q2 and q1.source == "tavily"
    assert calls == ["yf", "web"]  # second call served from cache
    L.clear_cache()


def test_slow_source_hits_budget(monkeypatch):
    import time

    monkeypatch.setattr(L, "TOTAL_BUDGET_SECS", 0.2)
    t0 = time.time()
    [c] = L.run_checks(pd.DataFrame([_row()]), quote_fn=lambda s, sp: time.sleep(1.5) or _quote(597.6))
    assert time.time() - t0 < 1.0
    assert c.status == "UNAVAILABLE"


def test_ticker_cap_noted(monkeypatch):
    monkeypatch.setattr(L, "MAX_TICKERS", 1)
    df = pd.DataFrame([_row("META"), _row("AAPL")])
    checks = _check(df, _quote(597.60))
    assert [c.symbol for c in checks] == ["META"]
    assert "1 more ticker(s) not checked" in L.format_section(checks)


def test_disabled_or_empty(monkeypatch):
    assert L.run_checks(pd.DataFrame()) == []
    monkeypatch.setattr(L, "ENABLED", False)
    assert L.run_checks(pd.DataFrame([_row()])) == []


def test_build_section_swallows_errors(monkeypatch):
    monkeypatch.setattr(L, "run_checks", lambda df, assets=None: (_ for _ in ()).throw(ValueError("x")))
    assert L.build_live_price_section(pd.DataFrame([_row()])) == ("", [])

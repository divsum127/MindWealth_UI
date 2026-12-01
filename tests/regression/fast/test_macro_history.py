"""Fast tier: macro variable history lookups (Rohit 27 Nov 2026).

The chatbot only saw the latest nightly VXTS / CAPE reading, so "lowest VXTS
this week" and "CAPE on 24 Nov" had no data behind them, and the one VXTS it did
see was an intraday print. These tests pin the parser, the runic.db read and the
close / intraday / live labelling. No network: a temp SQLite DB and a fake
exchange fetcher stand in for runic.db and Yahoo.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime

import pytest

from chatbot import macro_history as mh
from chatbot.agents.llm_router import _MACRO_QUERY_RE
from chatbot.macro_context import is_macro_relevant

NOW = datetime(2026, 11, 27, 18, 30, tzinfo=mh._ET)          # Fri, after the close
NOW_OPEN = datetime(2026, 11, 24, 11, 15, tzinfo=mh._ET)     # Tue, session open


@pytest.fixture()
def db(tmp_path):
    path = tmp_path / "runic.db"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE daily_readings (date TEXT, var_id TEXT, raw_value REAL, pctile_rank_3yr REAL, "
        "signal_tier TEXT, direction TEXT, meta_json TEXT, unconditional_pctile REAL, regime_pctile REAL, "
        "PRIMARY KEY (date, var_id))"
    )
    rows = [
        ("2026-11-20", "VXTS", 0.9108, "RARE", "{}"),
        ("2026-11-23", "VXTS", 0.9292, "RARE", "{}"),
        ("2026-11-24", "VXTS", 0.9579, "NORMAL", "{}"),
        ("2026-11-25", "VXTS", 0.9662, "NORMAL", "{}"),
        ("2026-11-26", "VXTS", 0.9293, "RARE", "{}"),
        ("2026-11-27", "VXTS", 0.9293, "RARE", "{}"),
        ("2026-11-23", "CAPE", 36.44, "EXTREME", json.dumps({"source_date": "2026-11-20"})),
        ("2026-11-24", "CAPE", 38.21, "EXTREME", json.dumps({"source_date": "2026-11-23"})),
        ("2026-11-25", "CAPE", 38.21, "EXTREME", json.dumps({"source_date": "2026-11-23"})),
    ]
    for d, v, raw, tier, meta in rows:
        conn.execute(
            "INSERT INTO daily_readings VALUES (?,?,?,?,?,?,?,?,?)",
            (d, v, raw, 2.0, tier, "", meta, 2.0, 0.0),
        )
    conn.commit()
    conn.close()
    return str(path)


def _fake_exchange(open_now=False):
    def fetch(var_id, start, end, now_et, want_intraday):
        sessions = [
            mh.SessionRow("2026-11-23", 0.9579, 0.9039, 0.9590, "09:35 ET", "15:40 ET", "5-min bars"),
            mh.SessionRow("2026-11-24", 0.9662, 0.9212, 0.9733, "09:30 ET", "12:40 ET", "5-min bars"),
            mh.SessionRow("2026-11-25", 0.9293, 0.8604, 0.9427, "09:40 ET", "14:50 ET", "5-min bars"),
        ]
        sessions = [s for s in sessions if start.isoformat() <= s.day <= end.isoformat()]
        return mh.ExchangeData(
            var_id=var_id, sessions=sessions, session_open=open_now,
            live_value=0.9492 if open_now else None, live_time="11:10 ET" if open_now else "",
            today_low=0.9401 if open_now else None, today_high=0.9550 if open_now else None,
            last_close=sessions[-1] if sessions else None,
        )
    return fetch


# --- parsing -----------------------------------------------------------------

@pytest.mark.parametrize("q,vars_", [
    ("what was the lowest VXTS this week", ["VXTS"]),
    ("vix term structure low this week", ["VXTS"]),
    ("CAPE on 24 Nov", ["CAPE"]),
    ("shiller pe history last month", ["CAPE"]),
    ("VIX high yesterday", ["VIX"]),
    ("hy spread since 1 Nov", ["HY"]),
    ("gold silver ratio past 30 days", ["GSR"]),
])
def test_detects_variables(q, vars_):
    req = mh.parse_history_request(q, NOW)
    assert req is not None and req.variables == vars_


def test_vix3m_is_not_vix():
    assert mh.detect_variables("vix3m over vix") == ["VXTS"]


def test_non_history_question_is_none():
    assert mh.parse_history_request("what is the macro regime?", NOW) is None
    assert mh.parse_history_request("open signals for NVDA this week", NOW) is None


def test_this_week_window():
    req = mh.parse_history_request("lowest vxts this week", NOW)
    assert (req.start, req.end) == (date(2026, 11, 23), date(2026, 11, 27))


def test_specific_date_resolves_to_past():
    req = mh.parse_history_request("CAPE on 24 Nov", NOW)
    assert req.dates == [date(2026, 11, 24)]
    req = mh.parse_history_request("vxts on Dec 5", NOW)   # Dec 5 2026 is in the future -> 2025
    assert req.dates == [date(2025, 12, 5)]


def test_last_week_and_rolling():
    req = mh.parse_history_request("vxts last week", NOW)
    assert (req.start, req.end) == (date(2026, 11, 16), date(2026, 11, 22))
    req = mh.parse_history_request("cape past 3 months", NOW)
    assert req.start == date(2026, 8, 27)


def test_history_aliases_route_to_macro():
    for q in ("vix term structure this week", "shiller pe last month", "credit spreads this week"):
        assert is_macro_relevant(q)
        assert _MACRO_QUERY_RE.search(q)


# --- block contents ----------------------------------------------------------

def test_lowest_vxts_this_week_uses_session_dates(db):
    block = mh.build_history_block("what was the lowest VXTS this week", NOW, db=db,
                                   exchange_fetcher=_fake_exchange())
    assert "lowest close 0.9293 on 2026-11-25 (Wed)" in block
    assert "lowest intraday 0.8604 on 2026-11-25 at 09:40 ET" in block
    # engine tier attached to the session whose close the engine stored (run 26 Nov)
    assert "engine tier RARE" in block and "(engine run 2026-11-26)" in block
    assert "nightly RUN date" in block
    assert "US cash session is CLOSED" in block


def test_cape_on_date_carries_source_date(db):
    block = mh.build_history_block("CAPE on 24 Nov", NOW, db=db, exchange_fetcher=_fake_exchange())
    assert "2026-11-24 (Tue): 38.21" in block
    assert "source_date 2026-11-23" in block
    assert "Exchange closes" not in block  # CAPE has no exchange section


def test_weekend_date_falls_back_to_earlier_run(db):
    block = mh.build_history_block("CAPE on 22 Nov", NOW, db=db, exchange_fetcher=_fake_exchange())
    assert "nearest earlier run date 2026-11-20" in block or "no engine rows" in block


def test_live_intraday_labelled_beside_close(db):
    block = mh.build_history_block("VXTS now vs close", NOW_OPEN, db=db,
                                   exchange_fetcher=_fake_exchange(open_now=True))
    assert "LIVE NOW, US cash session OPEN: intraday VXTS 0.9492 at 11:10 ET" in block
    assert "NOT a close" in block
    assert "last settled close" in block


def test_exchange_failure_says_unavailable(db):
    def boom(*a, **k):
        raise RuntimeError("yahoo down")
    block = mh.build_history_block("lowest vxts this week", NOW, db=db, exchange_fetcher=boom)
    assert "unavailable: fetch failed: yahoo down" in block
    # engine rows still served
    assert "2026-11-25 (Wed): 0.9662" in block


def test_no_intraday_feed_for_cape(db):
    block = mh.build_history_block("CAPE intraday right now this week", NOW, db=db,
                                   exchange_fetcher=_fake_exchange())
    assert "no intraday feed for CAPE" in block


def test_legend_forbids_invention(db):
    block = mh.build_history_block("lowest vxts this week", NOW, db=db, exchange_fetcher=_fake_exchange())
    assert "say it is not available" in block and "Never estimate" in block


def test_macro_context_carries_history_block(monkeypatch):
    """SOURCE D gets the history section first, even when the regime fetches fail."""
    from chatbot import macro_context as mc

    monkeypatch.setattr(mc, "ENABLE_MACRO_CONTEXT", True)
    monkeypatch.setattr(mh, "build_history_block", lambda msg: "=== MACRO VARIABLE HISTORY (stub) ===")

    class NoApi:
        def get(self, *a, **k):
            return None

    out = mc.MacroContextBuilder(client=NoApi()).build("lowest vxts this week")
    assert out and "MACRO VARIABLE HISTORY (stub)" in out
    assert out.startswith("QUESTION TYPE: MindWealth macro variable") and "=== SOURCE D" in out


def test_history_question_turns_web_off():
    from chatbot.agents.llm_router import apply_macro_history_web_off

    internal, web, queries, _ = apply_macro_history_web_off("CAPE on 24 Nov", True, True, ["cape"], "r")
    assert (internal, web, queries) == (True, False, None)
    # news / reason asks keep the web
    assert apply_macro_history_web_off("why did VXTS drop this week", True, True, ["q"], "r")[1] is True
    # non-history questions are untouched
    assert apply_macro_history_web_off("what is the macro regime", True, True, ["q"], "r")[1] is True


@pytest.mark.parametrize("q,expected", [
    ("what was the lowest VXTS this week?", True),
    ("what was CAPE on 24 Nov?", True),
    ("VXTS now vs the last close?", True),
    ("VXTS this week and my open NVDA positions", False),   # signal wording keeps the full pipeline
    ("what is the macro regime and VIX this week", False),  # regime answer needs the nightly sections
    ("open signals for AAPL", False),
])
def test_macro_history_only(q, expected):
    assert mh.is_macro_history_only(q) is expected

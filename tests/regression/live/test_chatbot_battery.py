"""Live tier: the chatbot battery against the dev API (real LLM calls).

Opt-in: runs only with REGRESSION_LIVE=1 (scripts/regression_check.sh live|full).
Sessions are spread across REGRESSION_CHAT_USERS (comma list, dev test users)
so the per-user chat limit (3/min, 30/hour) is not hit. Results, timings and
token use are written to REGRESSION_OUT (default: tests/regression/.last_live.json,
gitignored) for the summary printed by the runner.
"""

from __future__ import annotations

import concurrent.futures as cf
import json
import os
import re
import time
from pathlib import Path

import pandas as pd
import pytest

from tests.regression import _support as S
from tests.regression.live.cases import CASES as CORE_CASES
from tests.regression.live.cases_conversation import CONVERSATION_CASES

for _c in CORE_CASES:
    _c.setdefault("suite", "core")
ALL_CASES = CORE_CASES + CONVERSATION_CASES
_SUITE = os.environ.get("REGRESSION_SUITE", "core")
CASES = [c for c in ALL_CASES if _SUITE == "all" or c["suite"] == _SUITE]


def _turn(t):
    return t if isinstance(t, dict) else {"q": t}

pytestmark = [
    pytest.mark.skipif(os.environ.get("REGRESSION_LIVE") != "1", reason="live tier: set REGRESSION_LIVE=1"),
    pytest.mark.skipif(not S.api_reachable(), reason="dev API not reachable"),
]

USERS = [u.strip() for u in os.environ.get(
    "REGRESSION_CHAT_USERS", "claude-dev-check@dev.mindwealth.co,divyanshu_user2@gmail.com"
).split(",") if u.strip()]
OUT = Path(os.environ.get("REGRESSION_OUT", S.REPO / "tests" / "regression" / ".last_live.json"))


def _token(email: str) -> str:
    return S.chat_token(email)


def _run_case(case, email):
    token = _token(email)
    sid = S.new_session(token, f"regression {case['id']}")
    turns = []
    for t in case["turns"]:
        msg = _turn(t)["q"]
        r = S.ask(sid, msg, token)
        r["q"] = msg
        turns.append(r)
    return case["id"], {"session_id": sid, "user": email, "turns": turns}


def _tokens(meta) -> int:
    v = (meta or {}).get("tokens_used")
    if isinstance(v, dict):
        return int(v.get("total") or (v.get("prompt", 0) + v.get("completion", 0)))
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


@pytest.fixture(scope="module")
def battery():
    if os.environ.get("REGRESSION_REUSE") == "1" and OUT.is_file():
        return json.loads(OUT.read_text())["results"]
    t0 = time.time()
    wanted = {c.strip() for c in os.environ.get("REGRESSION_CASES", "").split(",") if c.strip()}
    cases = [c for c in CASES if not wanted or c["id"] in wanted]
    groups = {u: [] for u in USERS}
    for i, case in enumerate(cases):
        groups[USERS[i % len(USERS)]].append(case)
    results = {}

    def worker(email):
        for case in groups[email]:
            cid, res = _run_case(case, email)
            results[cid] = res
            OUT.write_text(json.dumps({"partial": True, "results": results}, default=str))

    with cf.ThreadPoolExecutor(max_workers=len(USERS)) as ex:
        list(ex.map(worker, USERS))
    summary = {
        "wall_secs": round(time.time() - t0, 1),
        "messages": sum(len(r["turns"]) for r in results.values()),
        "answer_tokens_reported": sum(_tokens(t["meta"]) for r in results.values() for t in r["turns"]),
        "results": results,
    }
    OUT.write_text(json.dumps(summary, indent=1, default=str))
    return results


def _grounding_frames(assets):
    from chatbot.smart_data_fetcher import SmartDataFetcher

    f = SmartDataFetcher()
    frames = [f._load_entry_source_dataframe(assets=assets, prefer_open_only=False)]
    xdf = f._read_consolidated_signal_csv("exit")
    if not xdf.empty:
        frames.append(xdf[xdf[S.COMPOUND].astype(str).str.split(",").str[0].isin(assets)])
    for a in assets:
        px = S.price_history(a)
        if px is not None:
            frames.append(px.tail(400).reset_index())
    return frames


def _live_checks(turn):
    return (turn.get("meta") or {}).get("live_price_check") or []


def _live_price_frames(turns):
    """Prices the live-price tool put in the prompt count as grounded."""
    vals = []
    for t in turns:
        for c in _live_checks(t):
            vals += [c.get(k) for k in ("market_price", "system_price", "extended_price")]
    vals = [v for v in vals if isinstance(v, (int, float))]
    return [pd.DataFrame({"live_price": vals})] if vals else []


def _live_price_problems(case, turn):
    """The live check ran for the asked tickers; a MATERIAL gap shows both prices."""
    out = []
    checks = {c["symbol"]: c for c in _live_checks(turn)}
    text = turn.get("text") or ""
    for a in case["assets"]:
        c = checks.get(a)
        if c is None:
            out.append(f"no live price check for {a}")
            continue
        if c["status"] == "MATERIAL":
            for k in ("market_price", "system_price"):
                v = c.get(k)
                if v is not None and f"{v:,.2f}" not in text and f"{v:.2f}" not in text:
                    out.append(f"{a} MATERIAL gap but {k} {v:.2f} not in answer")
    return out


CASE_BY_ID = {c["id"]: c for c in CASES}


@pytest.mark.parametrize("case_id", [c["id"] for c in CASES])
def test_case(battery, case_id):
    case = CASE_BY_ID[case_id]
    if case_id not in battery:
        pytest.skip("case not in this run (REGRESSION_CASES)")
    res = battery[case_id]
    problems = []
    for i, t in enumerate(res["turns"]):
        if t["status"] != "completed" or not t["text"].strip():
            problems.append(f"turn {i + 1} status={t['status']}")
            continue
        hits = S.forbidden_hits(t["text"])
        if hits:
            problems.append(f"turn {i + 1} forbidden text: {hits}")
        for day in re.findall(r"[Dd]ata as of:?\**\s*\**(\d{4}-\d{2}-\d{2})", t["text"]):
            if not S.is_trading_day(day):
                problems.append(f"turn {i + 1} as-of {day} is not a trading day")
    for i, (spec, t) in enumerate(zip([_turn(x) for x in case["turns"]], res["turns"])):
        problems.extend(f"turn {i + 1} ({spec['q'][:40]!r}): {p}" for p in _turn_problems(spec, t))
    last = res["turns"][-1]
    text = last["text"]
    checks = case.get("checks", [])
    if "dispute_refetch" in checks:
        # Either the router sent the dispute to the data path itself, or the
        # engine re-routed it from CONVERSATIONAL; both re-fetch the rows.
        meta = last["meta"] or {}
        if meta.get("route") not in ("INTERNAL", "HYBRID"):
            problems.append(f"dispute answered without a re-fetch: route={meta.get('route')}")
    if "live_price" in checks:
        problems.extend(_live_price_problems(case, last))
    if "grounded" in checks and case["assets"]:
        frames = _grounding_frames(case["assets"]) + _live_price_frames(res["turns"])
        for i, t in enumerate(res["turns"]):
            missing, n = S.unmatched_prices(t["text"], frames)
            if n and len(missing) > max(1, int(0.1 * n)):
                problems.append(f"turn {i + 1}: {len(missing)}/{n} $ figures not in any row: {missing[:8]}")
    if "no_prices" in checks and S.dollar_figures(text):
        problems.append(f"unknown ticker answer quotes prices: {S.dollar_figures(text)[:5]}")
    if "inventory_count" in checks:
        c = S.side_counts(S.open_rows(S.load_outstanding()))
        for k in ("total", "long", "short"):
            if not re.search(rf"\b{c[k]}\b", text):
                problems.append(f"open {k} count {c[k]} not in answer")
    if "ssi_level" in checks:
        lvl = S.api_get("/macro/ssi/summary")["ssi_level"]
        if f"{lvl}" not in text and f"{lvl:.2f}" not in text:
            problems.append(f"SSI level {lvl} not in answer")
    if "macro_dominant" in checks:
        dom = S.api_get("/macro/status")["dominant_signal"]
        if not re.search(rf"Combo {dom}\b", text):
            problems.append(f"dominant Combo {dom} not in answer")
    problems.extend(_macro_history_problems(checks, text))
    if "g_signal_state" in checks:
        problems.extend(_g_signal_problems(res["turns"]))
    if "claude_report" in checks and not re.search(r"MindWealth|Tier|signal", text):
        problems.append("claude report answer does not read the report")
    if "no_sftby_buy" in checks and re.search(r"#\s?\d+\s+BUY|ranks?\s+#?\d+\s+(as\s+a\s+)?BUY", text, re.I):
        problems.append("SFTBY described as a ranked BUY")
    assert not problems, f"{case_id}: " + "; ".join(problems)


def _g_signal_problems(turns):
    """G1/G2 answers quote the engine's state and first trigger date, and never call G a short."""
    first = turns[0]["text"]
    out = []
    g = (S.api_get("/macro/combos") or {}).get("g_signals") or {}
    if not g:
        out.append("g_signals not published by /macro/combos (engine G1/G2 lifecycle not live on this API)")
        return out
    for variant in ("G1", "G2"):
        sig = g.get(variant) or {}
        if variant not in first:
            out.append(f"{variant} not named in the answer")
            continue
        state = str(sig.get("state") or "")
        if state and state.replace("_", " ").lower() not in first.replace("_", " ").lower():
            out.append(f"{variant} state {state} not in answer")
        day = sig.get("first_trigger_date")
        if state in ("ACTIVE", "CONFIRMED") and day:
            from datetime import datetime as _dt

            d = _dt.strptime(day, "%Y-%m-%d")
            forms = {day, f"{d.day} {d.strftime('%b')}", f"{d.strftime('%b')} {d.day}", f"{d.day} {d.strftime('%B')}",
                     f"{d.strftime('%B')} {d.day}"}
            if not any(f in first for f in forms):
                out.append(f"{variant} first trigger {day} not in answer")
    if re.search(r"\b(short\s+(call|signal)|go\s+short|sell\s+signal)\b", first, re.I) and not re.search(
            r"not\s+a\s+short", first, re.I):
        out.append("G described as a short call")
    if len(turns) > 1 and not re.search(r"\b(19|20)\d{2}\b", turns[1]["text"]):
        out.append("past-episodes answer has no episode dates")
    return out


def _num_in(text, value, places=(2, 3, 4)):
    return any(f"{value:.{p}f}" in text for p in places)


def _vxts_closes():
    """VIX3M / VIX settled closes by session date, straight from Yahoo (independent of the chatbot code)."""
    import yfinance as yf
    from datetime import datetime
    from zoneinfo import ZoneInfo

    a = yf.Ticker("^VIX3M").history(period="1mo")["Close"]
    b = yf.Ticker("^VIX").history(period="1mo")["Close"]
    a.index, b.index = a.index.tz_localize(None).normalize(), b.index.tz_localize(None).normalize()
    ratio = (a / b).dropna()
    now = datetime.now(ZoneInfo("America/New_York"))
    if now.weekday() < 5 and (9, 30) <= (now.hour, now.minute) < (16, 20):
        ratio = ratio[ratio.index.date < now.date()]  # today's bar is still live
    return ratio, now.date()


def _macro_history_problems(checks, text):
    """Macro history answers quote the stored / exchange numbers (Rohit 27 Nov 2026)."""
    import sqlite3
    from datetime import timedelta

    out = []
    if "vxts_week_low" in checks:
        ratio, today = _vxts_closes()
        week = ratio[ratio.index.date >= today - timedelta(days=today.weekday())]
        if len(week):
            lo = float(week.min())
            if not _num_in(text, lo):
                out.append(f"lowest VXTS close this week {lo:.4f} not in answer")
    if "cape_24nov" in checks:
        db = S.REPO / "macro_intelligence" / "data" / "runic.db"
        row = sqlite3.connect(f"file:{db}?mode=ro", uri=True).execute(
            "SELECT raw_value FROM daily_readings WHERE var_id='CAPE' AND date='2026-11-24'").fetchone()
        if row and not _num_in(text, row[0], (2,)):
            out.append(f"CAPE {row[0]} (24 Nov engine reading) not in answer")
        if re.search(r"\b40\.13\b", text):
            out.append("stale 30 Oct CAPE 40.13 quoted")
    if "vxts_now_vs_close" in checks:
        ratio, _ = _vxts_closes()
        last = float(ratio.iloc[-1])
        if not _num_in(text, last):
            out.append(f"last settled VXTS close {last:.4f} not in answer")
        if not re.search(r"\b(close[sd]?|closing|intraday|session)\b", text, re.I):
            out.append("answer does not label close vs intraday")
    return out


def _turn_problems(spec, t):
    """Per-turn expectations from cases_conversation.py."""
    out = []
    text, meta = t.get("text") or "", t.get("meta") or {}
    route = meta.get("route")
    if spec.get("route") and route not in spec["route"]:
        out.append(f"route {route}, expected one of {list(spec['route'])}")
    if "web" in spec:
        used = bool(meta.get("web_search_used"))
        if used != spec["web"]:
            out.append(f"web_search_used={used}, expected {spec['web']}")
    for rx in spec.get("mention", []):
        if not re.search(rx, text, re.I):
            out.append(f"context lost: /{rx}/ not in answer")
    for rx in spec.get("absent", []):
        if re.search(rx, text):
            out.append(f"unexpected /{rx}/ in answer")
    if spec.get("no_prices") and S.dollar_figures(text):
        out.append(f"quotes prices: {S.dollar_figures(text)[:4]}")
    if spec.get("no_rerouted") and meta.get("rerouted_from"):
        out.append(f"agreement treated as a dispute (rerouted_from={meta.get('rerouted_from')})")
    if spec.get("count"):
        c = S.side_counts(S.open_rows(S.load_outstanding()))[spec["count"]]
        if not re.search(rf"\b{c}\b", text):
            out.append(f"open {spec['count']} count {c} not in answer")
    return out

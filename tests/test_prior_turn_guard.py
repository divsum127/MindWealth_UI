"""Guards for follow-up turns after a data-grounded answer (Rohit, 24 Nov 2026).

Session ac961044 on dev: "please check msft and meta ... outstanding signals"
got 40 entry rows and an answer that matched them row for row. The next turn,
"what ??? you got cinfused", routed CONVERSATIONAL, saw history with the data
stripped, and replied "I completely fabricated that entire analysis ... Data
as of: 2025-01-22 / NO DATA RETURNED". These tests pin the fix.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd
import pytest

from chatbot.agents.intent_classifier import IntentResult
from chatbot.agents.master_router import (
    ROUTE_CONVERSATIONAL,
    ROUTE_INTERNAL,
    RouteDecision,
)
from chatbot.agents.synthesis_agent import SynthesisAgent
from chatbot.chatbot_engine import ChatbotEngine, refresh_stored_system_prompt
from chatbot.config import SYSTEM_PROMPT
from chatbot.prior_turn_guard import (
    build_prior_data_provenance_note,
    find_last_data_turn,
    is_challenge_to_prior_answer,
)
from chatbot.smart_data_fetcher import (
    SIGNAL_DATA_SOURCE_COL,
    SOURCE_COL,
    SmartDataFetcher,
    _keep_source_tag,
)

DATA_TURN = {
    "role": "user",
    "timestamp": "2026-11-23T23:34:41+00:00",
    "content": (
        "User Query: please check msft and meta for me in terms of outsatndign signals...\n\n"
        "=== SIGNAL DATA CONTEXT ===\n\n=== ENTRY SIGNALS (JSON) ===\n"
        '{\n  "signal_type": "entry",\n  "record_count": 40,\n  "data": []\n}\n'
        '=== EXIT SIGNALS (JSON) ===\n{\n  "signal_type": "exit",\n  "record_count": 7,\n  "data": []\n}'
    ),
    "metadata": {
        "input_type": "smart_query",
        "selected_signal_types": ["entry", "exit", "portfolio_target_achieved"],
        "assets": ["MSFT", "META"],
        "functions": None,
    },
}
ANSWER_TURN = {
    "role": "assistant",
    "content": "DELTADRIFT - Daily (2026-02-11) Entry $404.89 | Current MTM +19.67%, 282 days",
}


def _history():
    return [{"role": "system", "content": SYSTEM_PROMPT}, DATA_TURN, ANSWER_TURN]


# ── detection ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "msg",
    [
        "what ??? you got cinfused",
        "obviously why the fuck did you fgive me rubbish?",
        "are you sure about the META numbers",
        "that's wrong",
        "did you make that up",
        "double check MSFT please",
        "is that correct?",
    ],
)
def test_challenge_detected(msg):
    assert is_challenge_to_prior_answer(msg)


@pytest.mark.parametrize("msg", ["thanks", "ok great", "hi", "what does R:R mean"])
def test_plain_chat_not_challenge(msg):
    assert not is_challenge_to_prior_answer(msg)


def test_find_last_data_turn_reads_assets_and_rows():
    info = find_last_data_turn(_history())
    assert info["assets"] == ["MSFT", "META"]
    assert info["selected_signal_types"][0] == "entry"
    assert info["row_counts"] == {"entry": 40, "exit": 7}


def test_no_data_turn_returns_none():
    hist = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]
    assert find_last_data_turn(hist) is None


def test_provenance_note_forbids_false_confession():
    note = build_prior_data_provenance_note(find_last_data_turn(_history()))
    assert "MSFT, META" in note
    assert "entry 40 rows" in note
    assert "Never say an earlier answer was fabricated" in note


# ── engine routing ────────────────────────────────────────────────────────


def _engine_with_router(route: str):
    engine = object.__new__(ChatbotEngine)
    engine.history_manager = SimpleNamespace(
        conversation_history=_history(),
        get_messages_for_api=lambda **_: [],
        add_message=lambda *a, **k: None,
    )
    intent = IntentResult(
        primary_intent="CONVERSATIONAL",
        confidence=0.92,
        is_hybrid=False,
        secondary_intent=None,
        reasoning="",
        data_scope_hint=None,
        classified_by="llm_router",
    )
    router = MagicMock()
    router.route.return_value = RouteDecision(route=route, intent_result=intent)
    engine._get_router = lambda: router
    engine._build_conviction_block = lambda *a, **k: None
    engine._build_macro_block = lambda *a, **k: None
    engine._build_platform_block = lambda *a, **k: None
    engine._persist_flow_trace = lambda *a, **k: None
    engine.data_processor = SimpleNamespace(get_available_tickers=lambda: ["MSFT", "META"])
    return engine


def test_dispute_reroutes_to_internal_with_prior_assets():
    engine = _engine_with_router(ROUTE_CONVERSATIONAL)
    calls = {}

    def smart_query(**kwargs):
        calls.update(kwargs)
        return "rechecked", {}

    engine.smart_query = smart_query
    engine._answer_from_history = MagicMock(side_effect=AssertionError("must not run"))

    _, meta = engine.smart_followup_query(
        user_message="what ??? you got cinfused",
        selected_signal_types=["entry"],
        assets=None,
    )
    assert calls["assets"] == ["MSFT", "META"]
    assert calls["selected_signal_types"] == ["entry", "exit", "portfolio_target_achieved"]
    assert "RE-CHECK REQUEST" in calls["additional_context"]
    assert meta["route"] == ROUTE_INTERNAL
    assert meta["rerouted_from"] == ROUTE_CONVERSATIONAL


def test_plain_chat_after_data_answer_gets_provenance_note():
    engine = _engine_with_router(ROUTE_CONVERSATIONAL)
    seen = {}

    def answer(user_message, meta, additional_context=None):
        seen["ctx"] = additional_context
        return "ok", meta

    engine._answer_from_history = answer
    engine.smart_query = MagicMock(side_effect=AssertionError("must not fetch"))
    engine.smart_followup_query(user_message="thanks", selected_signal_types=["entry"])
    assert "PRIOR ANSWER PROVENANCE" in seen["ctx"]


# ── empty context and system prompt ───────────────────────────────────────


def test_empty_context_says_no_data():
    block = SynthesisAgent()._build_source_a(None, None, False, None, "2026-11-24T00:00:00")
    assert "STATUS: NO DATA RETURNED" in block


def test_system_prompt_has_provenance_and_no_rows_rules():
    assert "Earlier answers keep their provenance" in SYSTEM_PROMPT
    assert "No rows, no numbers" in SYSTEM_PROMPT


def test_stored_session_prompt_is_refreshed_keeping_memory():
    old = (
        "You are an expert financial trading analyst assistant for MindWealth. OLD RULES"
        "\n\n=== MEMORY FROM PREVIOUS SESSIONS ===\nlast time: NVDA\n=== END OF MEMORY ==="
    )
    out = refresh_stored_system_prompt(old)
    assert out.startswith(SYSTEM_PROMPT)
    assert "OLD RULES" not in out
    assert out.endswith("last time: NVDA\n=== END OF MEMORY ===")
    assert refresh_stored_system_prompt("custom prompt") == "custom prompt"
    assert refresh_stored_system_prompt("") == SYSTEM_PROMPT


# ── source tag survives column selection ──────────────────────────────────


def test_source_tag_kept_through_projection():
    df = pd.DataFrame({"Function": ["X"], SOURCE_COL: ["virtual_trading"]})
    cols = _keep_source_tag(df, ["Function", SIGNAL_DATA_SOURCE_COL])
    assert cols == ["Function", SOURCE_COL]
    out = SmartDataFetcher._finalize_signal_source_column(df[cols])
    assert out[SIGNAL_DATA_SOURCE_COL].tolist() == ["virtual_trading"]


def test_msft_meta_multi_ticker_load_on_dev_data():
    """Both symbols load together, every row tagged with its source (dev data)."""
    fetcher = SmartDataFetcher()
    try:
        df = fetcher._load_entry_source_dataframe(assets=["MSFT", "META"])
    except Exception as exc:  # pragma: no cover - data not on this host
        pytest.skip(f"trade data unavailable: {exc}")
    if df.empty:
        pytest.skip("no entry data on this host")
    symbols = set(df["Symbol, Signal, Signal Date/Price[$]"].astype(str).str.split(",").str[0])
    assert {"MSFT", "META"} <= symbols
    assert df[SOURCE_COL].notna().all()


# ── battery follow-ups (Q15, Q18, Q19, Q12) ───────────────────────────────


def test_inventory_block_counts_open_and_exited_separately():
    from chatbot.prior_turn_guard import build_outstanding_inventory_block

    df = pd.DataFrame(
        {
            "Symbol, Signal, Signal Date/Price[$]": [
                "AAA, Long, 2026-11-20 (Price: 1)",
                "BBB, Short, 2026-11-19 (Price: 2)",
                "CCC, Long, 2026-11-01 (Price: 3)",
            ],
            "Exit Signal Date/Price[$]": ["No Exit Yet", "No Exit Yet", "2026-11-20 (Price: 4)"],
        }
    )
    block = build_outstanding_inventory_block(df)
    assert "Open signals (Exit column 'No Exit Yet'): 2 (long 1, short 1)" in block
    assert "retention window: 1 (long 1, short 0)" in block


def test_no_data_message_names_untracked_ticker():
    from chatbot.chatbot_engine import _no_data_message

    assert _no_data_message("dates", ["ZZQX"]).startswith("ZZQX is not in the MindWealth universe")
    assert _no_data_message("dates", []) == "dates"


def test_claude_report_block_loaded_when_selected():
    engine = object.__new__(ChatbotEngine)
    engine.data_processor = SimpleNamespace(load_claude_report=lambda: "REPORT BODY")
    block = engine._claude_report_block_for({"selected_signal_types": ["claude_report"]})
    assert "CLAUDE COMPREHENSIVE REPORT" in block and block.endswith("REPORT BODY")
    assert engine._claude_report_block_for({"selected_signal_types": ["entry"]}) is None


def test_macro_legend_defines_ssi():
    from chatbot.macro_context import _MACRO_LEGEND

    assert "Super Sentiment Index" in _MACRO_LEGEND
    assert "Signal Strength Indicator" in _MACRO_LEGEND


# ── 24 Nov follow-ups: as-of label, exit_fired rows ───────────────────────


def test_last_close_is_trading_bar_not_sunday_fetch(tmp_path):
    from datetime import date

    from chatbot.data_as_of import last_close_date

    (tmp_path / "SPY.csv").write_text(
        "Date,Close\n2026-11-19,715.8\n2026-11-20,689.8\n2026-11-23,700.1\n"
    )
    # Sunday 22 Nov fetch holds Friday 20 Nov (the 23 Nov bar is after the fetch).
    assert last_close_date(date(2026, 11, 22), [tmp_path]) == "2026-11-20"
    # No price file: weekend roll-back.
    assert last_close_date(date(2026, 11, 22), [tmp_path / "none"]) == "2026-11-20"
    assert last_close_date(date(2026, 11, 23), [tmp_path]) == "2026-11-23"


def test_exit_fired_rows_are_not_open(tmp_path):
    fetcher = object.__new__(SmartDataFetcher)
    df = pd.DataFrame(
        {
            "Function": ["TRENDPULSE", "TRENDPULSE", "FRACTAL TRACK"],
            "Symbol, Signal, Signal Date/Price[$]": [
                "META, Long, 2026-09-22 (Price: 736.595)",
                "META, Long, 2026-10-27 (Price: 620.19)",
                "MSFT, Long, 2026-03-15 (Price: 395.55)",
            ],
            "Interval, Confirmation Status": ["Daily, x", "Daily, x", "Weekly, x"],
            "Signal Open Price": [736.0, 620.0, 395.0],
            "exit_fired": [True, False, "True"],
        }
    )
    out = fetcher._drop_exit_fired_rows(df, None)
    assert out["Symbol, Signal, Signal Date/Price[$]"].tolist() == [
        "META, Long, 2026-10-27 (Price: 620.19)"
    ]
    # A row the current Outstanding report still lists stays open.
    report = tmp_path / "out.csv"
    df.iloc[[0]].drop(columns=["exit_fired"]).to_csv(report, index=False)
    kept = fetcher._drop_exit_fired_rows(df, report)
    assert len(kept) == 2


def test_wording_detectors_ignore_quoted_context():
    from chatbot.chatbot_engine import _user_explicitly_mentions_date_window
    from chatbot.prior_turn_guard import current_question
    from chatbot.smart_data_fetcher import _mentions_closed_position

    wrapped = (
        "CONVERSATION CONTEXT (for reference):\n"
        "Previous answer: as of today 2026-11-20, close the 2 positions where exit fired\n\n"
        "CURRENT QUESTION: what ??? you got cinfused\n\n"
        "NOTE: Use the conversation context above."
    )
    assert current_question(wrapped) == "what ??? you got cinfused"
    assert not _user_explicitly_mentions_date_window(wrapped)
    assert not _mentions_closed_position(wrapped)
    assert _user_explicitly_mentions_date_window("signals from 2026-01-01 to 2026-02-01")
    assert _mentions_closed_position("replace FPH and MFT that I sold")


def test_missing_open_keys_ignores_exit_fired_rows(tmp_path, monkeypatch):
    """[5 Dec] all_signal kept TSLA TRENDPULSE Daily 2026-10-27 as "No Exit Yet" with
    exit_fired=True after the 3 Dec Daily exit. The entry fetch drops it, so the
    deep-dive completeness check must not report it as a missing open signal."""
    import pandas as pd

    import chatbot.smart_data_fetcher as sdf

    cols = {
        "Function": ["TRENDPULSE", "TRENDPULSE"],
        "Symbol, Signal, Signal Date/Price[$]": [
            "TSLA, Long, 2026-10-27 (Price: 407.46)",
            "TSLA, Long, 2026-11-01 (Price: 399.81)",
        ],
        "Exit Signal Date/Price[$]": ["No Exit Yet", "No Exit Yet"],
        "Interval, Confirmation Status": [
            "Daily, is CONFIRMED on 2026-10-27",
            "Weekly, is CONFIRMED on 2026-10-30",
        ],
        "exit_fired": [True, False],
    }
    all_sig = tmp_path / "all.csv"
    pd.DataFrame(cols).to_csv(all_sig, index=False)
    outstanding = tmp_path / "out.csv"
    pd.DataFrame(cols).iloc[0:0].to_csv(outstanding, index=False)
    monkeypatch.setattr(sdf, "resolve_all_signal_path", lambda: all_sig)
    monkeypatch.setattr(sdf, "resolve_outstanding_signal_path", lambda: outstanding)

    missing = sdf.compute_missing_open_entry_keys("TSLA", None)
    assert len(missing) == 1 and "2026-11-01" in missing[0] and "Weekly" in missing[0], missing

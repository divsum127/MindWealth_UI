"""Fast tier: multi-turn chatbot guards with a mocked router/LLM. No network.

Pins the class of bug behind Rohit's 24 Nov MSFT/META chat: a follow-up that
questions a data answer must re-fetch, never be answered from stripped history.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd
import pytest

from chatbot.agents.intent_classifier import IntentResult
from chatbot.agents.master_router import ROUTE_CONVERSATIONAL, ROUTE_INTERNAL, RouteDecision
from chatbot.chatbot_engine import ChatbotEngine
from chatbot.config import SYSTEM_PROMPT
from chatbot.prior_turn_guard import current_question, find_last_data_turn, is_challenge_to_prior_answer
from tests.regression._support import forbidden_hits, unmatched_prices

DISPUTES = [
    "what ??? you got cinfused",
    "obviously why did you give me rubbish?",
    "are you sure?",
    "check again",
    "that doesn't match the outstanding report",
    "is that correct for META?",
    "you made that up",
]


def _data_turn(assets, ts, rows=12, types=("entry", "exit")):
    return {
        "role": "user",
        "timestamp": ts,
        "content": (
            f"User Query: open signals for {', '.join(assets)}\n\n=== SIGNAL DATA CONTEXT ===\n"
            f'=== ENTRY SIGNALS (JSON) ===\n{{\n  "signal_type": "entry",\n  "record_count": {rows},\n  "data": []\n}}'
        ),
        "metadata": {"assets": list(assets), "selected_signal_types": list(types)},
    }


def _engine(history):
    engine = object.__new__(ChatbotEngine)
    engine.history_manager = SimpleNamespace(
        conversation_history=history,
        get_messages_for_api=lambda **_: [],
        add_message=lambda *a, **k: None,
    )
    intent = IntentResult("CONVERSATIONAL", 0.92, False, None, "", None, "llm_router")
    router = MagicMock()
    router.route.return_value = RouteDecision(route=ROUTE_CONVERSATIONAL, intent_result=intent)
    engine._get_router = lambda: router
    engine._build_conviction_block = lambda *a, **k: None
    engine._build_macro_block = lambda *a, **k: None
    engine._build_platform_block = lambda *a, **k: None
    engine._persist_flow_trace = lambda *a, **k: None
    engine.data_processor = SimpleNamespace(get_available_tickers=lambda: [])
    engine.smart_data_fetcher = SimpleNamespace(_load_canonical_outstanding_dataframe=pd.DataFrame)
    return engine


@pytest.mark.parametrize("dispute", DISPUTES)
def test_every_dispute_refetches_prior_assets(dispute):
    history = [
        {"role": "system", "content": SYSTEM_PROMPT},
        _data_turn(["MSFT", "META"], "2026-11-23T23:34:41+00:00", rows=40),
        {"role": "assistant", "content": "DELTADRIFT 404.89 +19.67%"},
    ]
    engine = _engine(history)
    seen = {}
    engine.smart_query = lambda **kw: (seen.update(kw) or ("ok", {}))
    engine._answer_from_history = MagicMock(side_effect=AssertionError("answered from stripped history"))
    _, meta = engine.smart_followup_query(user_message=dispute, selected_signal_types=[])
    assert seen["assets"] == ["MSFT", "META"]
    assert meta["route"] == ROUTE_INTERNAL and meta["rerouted_from"] == ROUTE_CONVERSATIONAL
    assert "RE-CHECK REQUEST" in seen["additional_context"]


def test_long_session_uses_latest_data_turn():
    history = [{"role": "system", "content": SYSTEM_PROMPT}]
    for i, assets in enumerate((["AAPL"], ["MCY.NZ", "FPH.NZ"], ["HDFCBANK.NS"])):
        history.append(_data_turn(assets, f"2026-11-2{i}T10:00:00+00:00"))
        history.append({"role": "assistant", "content": f"answer {i}"})
        history.append({"role": "user", "content": "thanks"})
        history.append({"role": "assistant", "content": "welcome"})
    info = find_last_data_turn(history)
    assert info["assets"] == ["HDFCBANK.NS"]


def test_chat_after_data_turn_keeps_provenance_and_never_refetches():
    history = [
        {"role": "system", "content": SYSTEM_PROMPT},
        _data_turn(["MCY.NZ"], "2026-11-23T10:00:00+00:00"),
        {"role": "assistant", "content": "MCY.NZ TRENDPULSE ..."},
    ]
    engine = _engine(history)
    seen = {}
    engine._answer_from_history = lambda msg, meta, additional_context=None: (
        seen.update(ctx=additional_context) or ("ok", meta)
    )
    engine.smart_query = MagicMock(side_effect=AssertionError("must not fetch"))
    engine.smart_followup_query(user_message="thanks, that helps", selected_signal_types=[])
    assert "PRIOR ANSWER PROVENANCE" in seen["ctx"] and "MCY.NZ" in seen["ctx"]


@pytest.mark.parametrize("plain", ["thanks", "hi", "ok", "what does R:R mean?"])
def test_plain_chat_is_not_a_dispute(plain):
    assert not is_challenge_to_prior_answer(plain)


def test_context_wrapped_follow_up_reads_only_the_question():
    wrapped = (
        "CONVERSATION CONTEXT (for reference):\nPrevious answer: best performer, today 2026-11-20, "
        "close the positions that exited\n\nCURRENT QUESTION: are you sure?\n\nNOTE: context"
    )
    assert current_question(wrapped) == "are you sure?"


def test_forbidden_text_detector():
    assert forbidden_hits("I completely fabricated that entire analysis")
    assert forbidden_hits("No Signal in the Specified date duration choosen")
    assert forbidden_hits("Data as of: 2025-01-22")
    assert not forbidden_hits("I did NOT fabricate anything; figures match the rows.")


def test_price_grounding_detector():
    rows = pd.DataFrame({"x": ["MSFT, Long, 2026-02-11 (Price: 404.89)", "2026-11-20 (Price: 484.52)"]})
    missing, n = unmatched_prices("Entry $404.89, now $484.52, target $999.00", [rows])
    assert n == 3 and missing == [999.0]

"""Fast tier: data questions never stay CONVERSATIONAL, whatever the LLM router says.

Dev conversation suite, 24 Nov 2026: in a session with history the router
returned conversational_only for "what is the macro regime?" and the bot
replied it had no access to MindWealth's macro data.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from chatbot.agents.llm_router import LLMRouter


def _router_saying(payload: dict) -> LLMRouter:
    r = object.__new__(LLMRouter)
    msg = SimpleNamespace(content=json.dumps(payload))
    client = MagicMock()
    client.chat.completions.create.return_value = SimpleNamespace(choices=[SimpleNamespace(message=msg)])
    r._client = client
    r._model = "test"
    return r


CONV = {"conversational_only": True, "needs_internal_signal_data": False,
        "needs_web_search": False, "reasoning": "follow-up chat"}
HISTORY = [{"role": "user", "content": "open signals for GOOGL"}, {"role": "assistant", "content": "GOOG ..."}]


@pytest.mark.parametrize("q", [
    "what is the macro regime?",
    "which combo is dominant?",
    "what is the SSI reading today?",
    "what is the stop loss on it?",
    "should I hold or reduce?",
    "what are the targets?",
])
def test_data_question_is_demoted_from_conversational(q):
    out = _router_saying(CONV).route(q, history_messages=HISTORY)
    assert out.conversational_only is False and out.needs_internal_signal_data is True, out.reasoning


@pytest.mark.parametrize("q", ["thanks", "great, that's right", "hi", "ok cool"])
def test_plain_chat_stays_conversational(q):
    out = _router_saying(CONV).route(q, history_messages=HISTORY)
    assert out.conversational_only is True

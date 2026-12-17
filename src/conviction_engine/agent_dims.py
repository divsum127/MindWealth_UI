"""Claude web-search agent dimensions for quarterly full recalculation (v6)."""

from __future__ import annotations

import json
import logging
import os
import threading
from typing import Any

logger = logging.getLogger(__name__)

_AGENT_SEMAPHORE = threading.Semaphore(4)
_USAGE_LOCAL = threading.local()
# Keep the model configurable so the request-only pilot (Rohit 24 Sep 2026: NVDA and
# GOOGL, hard USD 5 cap) can compare candidates without a code change. The previous
# default, claude-sonnet-4-5-20250929, passed its retirement window on 29 Sep 2026.
_DEFAULT_MODEL = os.environ.get("CONVICTION_AGENT_MODEL", "claude-opus-5-5")
# Effort is the depth control on current models (thinking is always on). Opus 5.5
# defaults to "medium"; it is set explicitly so a model switch cannot change it silently.
_DEFAULT_EFFORT = os.environ.get("CONVICTION_AGENT_EFFORT", "medium")

# Models with thinking always on: thinking tokens count against max_tokens, so the old
# 1500/3000 caps would truncate the JSON reply mid-object.
_THINKING_MODEL_PREFIXES = ("claude-opus-5", "claude-sonnet-5", "claude-fable-5", "claude-haiku-5")
_THINKING_MIN_MAX_TOKENS = 16000
# Dynamic-filtering web search needs Opus 4.6+/Sonnet 4.6+; older models keep the basic tool.
_DYNAMIC_SEARCH_PREFIXES = _THINKING_MODEL_PREFIXES + ("claude-opus-4-6", "claude-opus-4-7", "claude-opus-4-8", "claude-sonnet-4-6")
# Server-side refusal fallback ("default" routes by refusal category, no model list).
_FALLBACK_MODEL_PREFIXES = ("claude-opus-5", "claude-sonnet-5-5", "claude-fable-5")


def _request_options(model: str, max_tokens: int) -> dict[str, Any]:
    """Model-dependent request fields. Sent via extra_body/extra_headers because the
    pinned SDK (anthropic 0.43) predates output_config, fallbacks and the new tool type."""
    options: dict[str, Any] = {
        "max_tokens": max_tokens,
        "tools": [{"type": "web_search_20250305", "name": "web_search"}],
    }
    if model.startswith(_DYNAMIC_SEARCH_PREFIXES):
        options["tools"] = [{"type": "web_search_20260209", "name": "web_search"}]
    if model.startswith(_THINKING_MODEL_PREFIXES):
        options["max_tokens"] = max(max_tokens, _THINKING_MIN_MAX_TOKENS)
        options["extra_body"] = {"output_config": {"effort": _DEFAULT_EFFORT}}
    if model.startswith(_FALLBACK_MODEL_PREFIXES):
        options.setdefault("extra_body", {})["fallbacks"] = "default"
        options["extra_headers"] = {"anthropic-beta": "server-side-fallback-2026-07-01"}
    return options


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _clamp_score(score: Any, low: int = -1, high: int = 2) -> int:
    try:
        v = int(round(float(score)))
    except (TypeError, ValueError):
        return 0
    return max(low, min(high, v))


def _parse_json_text(text: str) -> dict[str, Any]:
    """Extract the JSON object from a model reply.

    With server-side web search the model routinely answers with prose first and the
    JSON after it, or wraps the JSON in a fenced block. The old parser called
    ``json.loads`` on the whole reply, so any preamble raised "Expecting value: line 1
    column 1" and the dimension was recorded as failed. That is how MCY and SPK ended
    up with four of five agentic dimensions failing on a working API key.
    """
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("empty model reply")

    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except ValueError:
        pass

    # Fall back to the first balanced {...} object anywhere in the reply.
    start = cleaned.find("{")
    while start != -1:
        depth = 0
        in_string = False
        escape = False
        for index in range(start, len(cleaned)):
            char = cleaned[index]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start : index + 1]
                    try:
                        return json.loads(candidate)
                    except ValueError:
                        break
        start = cleaned.find("{", start + 1)
    raise ValueError("no JSON object found in model reply")


def _call_claude_web_search(
    *,
    system: str,
    user: str,
    max_tokens: int = 1500,
) -> dict[str, Any]:
    import anthropic

    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    response = client.messages.create(
        model=_DEFAULT_MODEL,
        system=system,
        messages=[{"role": "user", "content": user}],
        **_request_options(_DEFAULT_MODEL, max_tokens),
    )
    stop_reason = getattr(response, "stop_reason", None)
    if stop_reason == "refusal":
        # Callers treat any exception as "dimension not scored" (neutral 0), which is the
        # July rule for missing data; a refusal must never read as a scored answer.
        raise ValueError(f"model declined the request (stop_reason=refusal, model={getattr(response, 'model', _DEFAULT_MODEL)})")
    if stop_reason == "max_tokens":
        raise ValueError("model reply hit max_tokens before the JSON closed")
    result_text = "".join(b.text for b in response.content if getattr(b, "type", None) == "text")
    result = _parse_json_text(result_text)

    # Preserve raw metering on every dimension. A universe run is five model calls per
    # equity, and without these counters its cost cannot be audited after the fact.
    usage = getattr(response, "usage", None)
    server_tool_use = getattr(usage, "server_tool_use", None)
    # The served model can differ from the requested one when a fallback ran.
    result["_api_model"] = getattr(response, "model", None) or _DEFAULT_MODEL
    result["_api_effort"] = _DEFAULT_EFFORT if _DEFAULT_MODEL.startswith(_THINKING_MODEL_PREFIXES) else None
    result["_api_usage"] = {
        "input_tokens": int(getattr(usage, "input_tokens", 0) or 0),
        "output_tokens": int(getattr(usage, "output_tokens", 0) or 0),
        "cache_creation_input_tokens": int(
            getattr(usage, "cache_creation_input_tokens", 0) or 0
        ),
        "cache_read_input_tokens": int(
            getattr(usage, "cache_read_input_tokens", 0) or 0
        ),
        "web_search_requests": int(
            getattr(server_tool_use, "web_search_requests", 0) or 0
        ),
    }
    # Some compute_* functions rebuild their result dict and drop the keys above (CEO
    # quality does), so also keep a per-thread tally the caller can drain. On-demand
    # research needs it to enforce its USD cap.
    if getattr(_USAGE_LOCAL, "calls", None) is not None:
        _USAGE_LOCAL.calls.append((result["_api_model"], dict(result["_api_usage"])))
    return result


def start_usage_tally() -> None:
    _USAGE_LOCAL.calls = []


def drain_usage_tally() -> list[tuple[str, dict[str, int]]]:
    calls = getattr(_USAGE_LOCAL, "calls", None) or []
    _USAGE_LOCAL.calls = []
    return calls


def _apply_confidence_rules(result: dict[str, Any], *, default_score: int = 0) -> dict[str, Any]:
    """Apply deterministic confidence caps and preserve how the final value was reached.

    The original implementation only retained the final confidence. That made a 0.35
    indistinguishable from a model-reported 0.35 even when Python had reduced a much
    higher answer because it had fewer than two sources. Keep both values and the caps
    for future audit rows; the scoring rule itself is unchanged.
    """
    try:
        reported_confidence = float(result.get("confidence", 0.0))
    except (TypeError, ValueError):
        reported_confidence = 0.0
    result["reported_confidence"] = reported_confidence
    confidence_caps_applied: list[dict[str, Any]] = []

    sources = result.get("sources") or []
    if len(sources) < 2:
        result["confidence"] = min(reported_confidence, 0.35)
        confidence_caps_applied.append(
            {"rule": "fewer_than_two_sources", "cap": 0.35}
        )
    ev_for = str(result.get("evidence_for") or "")
    ev_against = str(result.get("evidence_against") or "")
    if len(ev_against) > len(ev_for) + 30:
        result["confidence"] = min(float(result.get("confidence", 0.5)), 0.55)
        confidence_caps_applied.append(
            {"rule": "opposing_evidence_text_longer", "cap": 0.55}
        )
    result["confidence_caps_applied"] = confidence_caps_applied
    if float(result.get("confidence", 0)) < 0.7:
        result["score"] = default_score
        rationale = str(result.get("rationale") or "")
        if "defaulted" not in rationale.lower():
            result["rationale"] = (rationale + " [defaulted: confidence below threshold]").strip()
    result["score"] = _clamp_score(result.get("score", default_score))
    return result


def compute_macro_tailwind(
    ticker: str,
    company_name: str,
    business_type: str,
    current_year: int | None = None,
) -> dict[str, Any]:
    from datetime import datetime

    year = current_year or datetime.now().year
    system = """You are a fundamental investment analyst. Score conservatively.
Look specifically for THREATS before tailwinds.
Search first, then end your reply with this exact JSON object and nothing after it:
{"score": <-1|0|1|2>,
 "rationale": "<max 120 chars>",
 "key_risk": "<main threat>",
 "evidence_for": "<supporting fact>",
 "evidence_against": "<contradicting fact>",
 "sources": ["<url or source 1>"],
 "confidence": <0.0-1.0>}
If sources list is empty: confidence MUST be below 0.4."""
    user = f"""Search macro environment for {company_name} ({ticker}).
Business type: {business_type}. Year: {year}.
Score NET macro tailwind for THIS company: +2 strong tailwind, +1 mild, 0 neutral, -1 headwind."""

    try:
        with _AGENT_SEMAPHORE:
            result = _call_claude_web_search(system=system, user=user)
        return _apply_confidence_rules(result, default_score=0)
    except Exception as exc:
        logger.warning("[macro_tailwind] %s failed: %s", ticker, exc)
        return {
            "score": 0,
            "rationale": "Agent unavailable — defaulted neutral",
            "key_risk": "",
            "confidence": 0.0,
            "sources": [],
        }


def compute_ceo_quality_agent(ticker: str, company_name: str, current_year: int | None = None) -> dict[str, Any]:
    from datetime import datetime

    year = current_year or datetime.now().year
    system = """Score CEO quality 0-10 for investment quality. Search first, then fetch the
specific URL search returns — do not attempt a direct domain fetch. Good source hints:
Harvard Business Review's "Best-Performing CEOs" rankings (tenure-based financial + ESG
performance — cite even if the ranking edition is a few years old, note it as dated
directional evidence), LinkedIn (employee/analyst commentary), Comparably (employee-rated
CEO scores). Search, then end your reply with the JSON object and nothing after it. JSON shape:
{"score_0_10": <0-10>, "rationale": "<max 120 chars>", "sources": [], "confidence": <0-0-1>,
 "evidence_for": "", "evidence_against": ""}"""
    user = f"Search {company_name} ({ticker}) CEO tenure track record domain expertise {year}."

    try:
        with _AGENT_SEMAPHORE:
            raw = _call_claude_web_search(system=system, user=user, max_tokens=1500)
        score_10 = _float_or_none(raw.get("score_0_10"))
        if score_10 is None:
            score_10 = _float_or_none(raw.get("score"))
        detail = _apply_confidence_rules(
            {"score": 0, "rationale": raw.get("rationale", ""), "sources": raw.get("sources", []),
             "confidence": raw.get("confidence", 0.5), "evidence_for": raw.get("evidence_for", ""),
             "evidence_against": raw.get("evidence_against", "")},
            default_score=0,
        )
        # Below the confidence bar the CEO dimension is unscored, exactly like moat.
        # `_apply_confidence_rules()` zeros its generic `score`, but BQ consumes
        # `score_0_10`; leaving the raw value here let a low-confidence 8/10 award +2.
        detail["score_0_10"] = (
            score_10 if float(detail.get("confidence", 0) or 0) >= 0.7 else None
        )
        return detail
    except Exception as exc:
        logger.warning("[ceo_quality] %s failed: %s", ticker, exc)
        # score_0_10 = None, NOT 5.0. A 5.0 maps to +1 BQ, so a failed search used to
        # award a point of business quality it had no evidence for — the same class of
        # bug as a skipped dimension scoring a silent 0 (Rohit 1 Sep, E1).
        return {"score_0_10": None, "rationale": "Agent unavailable", "confidence": 0.0, "sources": []}


def compute_competitive_moat_agent(
    ticker: str,
    company_name: str,
    current_year: int | None = None,
    is_hardware_sector: bool = False,
) -> dict[str, Any]:
    from datetime import datetime

    year = current_year or datetime.now().year
    system = (
        'You are an adversarial investment analyst. First identify the 3 most significant '
        "threats to this company's competitive position, including new entrants, technology "
        "disruption, or margin erosion risks. Only then score overall moat strength. "
        "Apply a conservative bias. "
    )
    if is_hardware_sector:
        # Item 6 (Q3 answer): G2 measures software UX satisfaction, not chip/hardware
        # competitive position — keyed off raw sector/industry tokens so it applies to
        # every semiconductor/hardware name, not just the ones that clear the 40%
        # high_margin_hardware margin test.
        system += (
            "This is a semiconductor/hardware company: do NOT use G2 as a source, it "
            "measures software UX satisfaction and is not relevant here. Prefer Gartner, "
            "patent-database filings, and industry-analyst reports instead. "
        )
    system += (
        "Search first, then fetch the specific URL returned by search — do not attempt a "
        "direct domain fetch. End your reply with this JSON object and nothing after it: "
        '{"score_0_10":<0-10>,"rationale":"<120chars>","threats":["str","str","str"],'
        '"moat_sources":["str"],"evidence_against":"<str>","sources":["str"],"confidence":<float>}'
    )
    user = f"Adversarial moat analysis for {company_name} ({ticker}) in {year}."

    try:
        with _AGENT_SEMAPHORE:
            raw = _call_claude_web_search(system=system, user=user, max_tokens=3000)
        # `or 5.0` also swallowed a legitimate score of 0, which is falsy — a moat rated
        # 0/10 was being reported as an average 5/10.
        score_10 = _float_or_none(raw.get("score_0_10"))
        detail = _apply_confidence_rules(
            {
                "score": 0,
                "rationale": raw.get("rationale", ""),
                "sources": raw.get("sources", []),
                "confidence": raw.get("confidence", 0.5),
                "evidence_against": raw.get("evidence_against", ""),
                "threats": raw.get("threats", []),
            },
            default_score=0,
        )
        # Below the confidence bar the dimension is unscored, not average. A 5.0 maps to
        # +1 BQ, so the old fallback awarded a point of business quality on an answer the
        # engine had just decided not to trust (Rohit 1 Sep, E1).
        detail["score_0_10"] = score_10 if float(detail.get("confidence", 0) or 0) >= 0.7 else None
        return detail
    except Exception as exc:
        logger.warning("[competitive_moat] %s failed: %s", ticker, exc)
        # See the ceo_quality note: None, never a mid-scale score.
        return {"score_0_10": None, "rationale": "Agent unavailable", "confidence": 0.0, "sources": []}


def compute_deal_delay_agent(ticker: str, company_name: str, current_year: int | None = None) -> dict[str, Any]:
    """Dim 13 (deal-delay / decel risk) — the 4th fully-agentic BQ dimension, previously
    override-only (``deal_delay_risk``/``deal_delay_flag`` in `fundamentals_enriched.py`).

    Per item 9 (Q8 answer / Section 9 of the 28 July note), a transcript scan can surface
    two mutually-exclusive, opposite-implication signals — this agent asks for both in one
    pass so a supply-constrained name (e.g. GOOGL's Q2 2026 backlog commentary) never gets
    silently forced into the deal-delay bucket for lack of a distinct flag:
    - ``deal_delay``: timing-slippage language (deals pushed out, elongated sales cycles,
      customs/regulatory holds) — negative demand signal, BQ -1/-2.
    - ``supply_constraint``: capacity-rationing / backlog-growth language — demand
      *exceeds* supply, opposite direction — informational only (item 9), never negative.
    """
    from datetime import datetime

    year = current_year or datetime.now().year
    system = """You are a fundamental analyst scanning the most recent earnings call
transcript for exactly two distinct, mutually-exclusive signals — decide which one (if
any) actually applies, do not force a result:
1. deal_delay: deals/orders pushed out, elongated sales cycles, customs/regulatory
   shipment holds, customer budget freezes — a NEGATIVE demand signal.
2. supply_constraint: capacity being rationed, backlog growing faster than it can be
   fulfilled, demand outstripping supply — the OPPOSITE signal (often a positive demand
   proxy paired with a margin/capex risk, not a negative one).
If transcript language does not clearly support either, use "none".
Search first, then end your reply with this exact JSON object and nothing after it:
{"signal": "<deal_delay|supply_constraint|none>",
 "score": <-2|-1|0>,
 "rationale": "<max 120 chars>",
 "supply_constraint_detail": "<backlog $ / capacity detail if signal=supply_constraint, else empty>",
 "evidence_for": "<supporting quote/fact>",
 "evidence_against": "<contradicting fact>",
 "sources": ["<url>"],
 "confidence": <0.0-1.0>}
score MUST be 0 unless signal is "deal_delay" (then -1 mild / -2 severe timing slippage).
If sources list is empty: confidence MUST be below 0.4."""
    user = f"Search the most recent earnings call transcript for {company_name} ({ticker}), {year}, for deal-delay or supply-constraint language."

    try:
        with _AGENT_SEMAPHORE:
            result = _call_claude_web_search(system=system, user=user, max_tokens=3000)
        detail = _apply_confidence_rules(result, default_score=0)
        if detail.get("signal") != "deal_delay":
            detail["score"] = 0
        return detail
    except Exception as exc:
        logger.warning("[deal_delay] %s failed: %s", ticker, exc)
        return {
            "signal": "none",
            "score": 0,
            "rationale": "Agent unavailable — defaulted neutral",
            "supply_constraint_detail": "",
            "confidence": 0.0,
            "sources": [],
        }


def analyst_score_to_bq(score_10: float | None) -> float:
    """0-10 agent score → BQ points."""
    if score_10 is None:
        return 0.0
    if score_10 >= 8:
        return 2.0
    if score_10 >= 5:
        return 1.0
    if score_10 >= 3:
        return 0.0
    return -1.0


def compute_reinvestment_runway_agent(
    ticker: str,
    company_name: str,
    revenue_ttm: float | None = None,
    backlog_detail: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Dim 15 (TAM / reinvestment runway) — Tiers 2+3 of the three-tier sourcing split
    (item 20 / Section 12.1): company-stated TAM (transcript text extraction) plus an
    independent third-party market-size estimate (search-then-fetch of a public
    press-release headline number), asked for together so the agent can cross-check one
    against the other rather than reporting a single unverified figure.

    Tier 1 (mechanical SEC XBRL revenue-backlog fact, ``tam_sourcing.py``) is fetched by
    the caller and passed in as ``backlog_detail`` — for companies that don't publish a
    TAM number at all (e.g. GOOGL per the note's own worked example), the backlog is the
    best structured demand proxy and is threaded into the prompt as context rather than
    forcing the agent to guess or leave the whole dimension blank.
    """
    backlog_note = ""
    if backlog_detail and backlog_detail.get("backlog_usd"):
        backlog_note = (
            f" Company's SEC-filed remaining performance obligation (backlog) as of "
            f"{backlog_detail.get('as_of')}: ${backlog_detail['backlog_usd']:,.0f} — use this as a "
            f"structured demand proxy if no company-stated TAM figure exists, and note it in the rationale."
        )
    system = """Find TWO things for this company, not one:
1. Company-stated TAM: management's own spoken figure from an earnings call, investor
   day, or keynote (e.g. "$3-4T AI infrastructure spend by 2030") — search transcripts
   (Motley Fool / Seeking Alpha / company IR all work), this is spoken commentary, not a
   filed number.
2. Independent third-party market-size estimate: a named research firm's headline number
   (IDC, Gartner, Synergy Research, SIA-Deloitte, Persistence Market Research, Grand View
   Research, etc.) as a cross-check against #1 — search first, then fetch the specific
   URL search returns (these firms publish headline numbers on free press-release pages
   specifically to be cited; do not attempt a direct domain fetch).
If the company doesn't publish a TAM figure, say so explicitly and rely on #2 plus any
backlog/demand-proxy context provided.
Search first, then end your reply with this JSON object and nothing after it:
{"tam_usd": <float|null, company-stated>, "tam_source": "<source>",
"independent_tam_usd": <float|null>, "independent_tam_source": "<research firm + report>",
"rationale": "<includes both figures + sources, and a note if they diverge meaningfully>",
"sources": ["url"], "confidence": <0-1>}"""
    user = (
        f"Total addressable market TAM for {company_name} ({ticker}). Revenue TTM USD: {revenue_ttm}."
        + backlog_note
    )
    try:
        with _AGENT_SEMAPHORE:
            raw = _call_claude_web_search(system=system, user=user, max_tokens=3000)
        result = _apply_confidence_rules(raw, default_score=0)
        if backlog_detail:
            result["revenue_backlog_detail"] = backlog_detail
        tam = _float_or_none(raw.get("tam_usd"))
        independent_tam = _float_or_none(raw.get("independent_tam_usd"))
        result["independent_tam_usd"] = independent_tam
        result["independent_tam_source"] = raw.get("independent_tam_source")
        rev = revenue_ttm
        # Prefer the company-stated figure for the sizing ratio when available (matches
        # the original spec's TAM-vs-revenue runway framing); fall back to the
        # independent estimate when the company doesn't publish its own number.
        multiple_basis = tam if tam is not None else independent_tam
        if multiple_basis and rev and rev > 0:
            result["tam_revenue_multiple"] = round(multiple_basis / rev, 2)
        return result
    except Exception as exc:
        logger.warning("[reinvestment_runway] %s failed: %s", ticker, exc)
        return {
            "tam_usd": None,
            "independent_tam_usd": None,
            "revenue_backlog_detail": backlog_detail,
            "rationale": "Agent unavailable",
            "confidence": 0.0,
            "sources": [],
        }


def run_agent_dimensions(
    ticker: str,
    company_name: str,
    business_type: str,
    *,
    skip_agents: bool = False,
    revenue_ttm: float | None = None,
    is_hardware_sector: bool = False,
) -> dict[str, Any]:
    """Run macro / CEO / moat / deal-delay / reinvestment agent calls (sequential with
    semaphore). Deal-delay (item 20) is the 4th fully-agentic BQ dimension, previously
    override-only. Reinvestment-runway's Tier-1 revenue-backlog fact (item 20 /
    Section 12.1) is fetched mechanically here — zero agentic cost — before the Tier-2/3
    agent call, so it's available as demand-proxy context for names with no TAM figure.
    """
    if skip_agents or not os.environ.get("ANTHROPIC_API_KEY"):
        return {}
    from .tam_sourcing import fetch_revenue_backlog_xbrl

    try:
        backlog_detail = fetch_revenue_backlog_xbrl(ticker)
    except Exception as exc:
        logger.warning("[revenue_backlog] %s failed: %s", ticker, exc)
        backlog_detail = None

    return {
        "macro_tailwind_detail": compute_macro_tailwind(ticker, company_name, business_type),
        "ceo_quality_detail": compute_ceo_quality_agent(ticker, company_name),
        "competitive_moat_detail": compute_competitive_moat_agent(ticker, company_name, is_hardware_sector=is_hardware_sector),
        "deal_delay_detail": compute_deal_delay_agent(ticker, company_name),
        "reinvestment_runway_detail": compute_reinvestment_runway_agent(ticker, company_name, revenue_ttm, backlog_detail),
    }

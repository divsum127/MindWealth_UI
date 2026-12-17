"""Keep follow-up turns honest about answers that were grounded in signal data.

The history the model sees on later turns has every earlier data payload
stripped (``HistoryManager.get_messages_for_api(strip_data=True)``), which keeps
tokens down but leaves the model looking at its own figures with no source.
Asked "you got confused", a history-only reply then concludes it made the
numbers up and says so, even when every figure matched its rows.

Observed on dev, 24 Nov 2026 (session ac961044): MSFT + META outstanding
signals, 40 entry rows supplied, the answer matched them row for row; the
follow-up "what ??? you got cinfused" routed CONVERSATIONAL and replied
"I completely fabricated that entire analysis ... Data as of: 2025-01-22".

Two guards live here:

* ``is_challenge_to_prior_answer`` — a dispute of the previous answer is
  re-routed to the internal fetch for the same symbols (see chatbot_engine).
* ``build_prior_data_provenance_note`` — any other history-only turn is told
  that the earlier answer was data-grounded and the data was trimmed.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

# Markers that only appear in a user turn that carried a signal payload.
_DATA_MARKERS = (
    "=== SIGNAL DATA CONTEXT ===",
    "SIGNALS (JSON) ===",
    "=== SOURCE A: MINDWEALTH SIGNAL DATA",
)

_RECORD_COUNT_RE = re.compile(
    r'"signal_type":\s*"(?P<st>[a-z_]+)",\s*"record_count":\s*(?P<n>\d+)'
)
_SOURCE_A_ROWS_RE = re.compile(r"--- Signal Type: (?P<st>[A-Z_]+) \| Rows: (?P<n>\d+) ---")

# Wording that disputes, doubts or asks to verify the previous answer.
_CHALLENGE_RE = re.compile(
    r"\bconfus|\bwrong\b|\bincorrect\b|\binaccurate\b|\brubbish\b|\bgarbage\b|\bnonsense\b"
    r"|\bbull\s*shit\b|\bbs\b|\bfake\b|\blies\b|\blying\b|\bmade\s+(it|that|this|them)\s+up\b"
    r"|\bmake\s+(it|that|this)\s+up\b|\bfabricat|\bhallucinat|\binvent(ed|ing)?\b"
    r"|\bare\s+you\s+sure\b|\bsure\s+about\b|\bdouble[\s-]*check|\bcheck\s+(it\s+|that\s+|this\s+)?again\b"
    r"|\bre-?check\b|\bverify\b|\bnot\s+(right|correct|true)\b|\bdoes\s*n.?t\s+(match|add\s+up|look\s+right)\b"
    r"|\bmistakes?\b|\berrors?\b|\bis\s+(that|this|it)\s+(true|correct|right|real)\b"
    r"|\bwhere\s+(did|does)\s+(that|this|it)\s+come\s+from\b|\bwhy\s+did\s+you\b"
    r"|\?{3,}|\bwhat\s*\?{2,}",
    re.I,
)


def current_question(message: Optional[str]) -> str:
    """The user's own words from a follow-up wrapped in conversation context.

    Follow-ups reach the extractor and fetcher as ``CONVERSATION CONTEXT ...
    CURRENT QUESTION: <words> NOTE: ...``. Wording detectors must judge only
    <words>: the context quotes earlier answers, whose dates and "close/exit"
    vocabulary made "what ??? you got cinfused" look like an explicit date
    window and a sold-position question (dev battery Q01, 24 Nov 2026).
    """
    text = str(message or "")
    if "CURRENT QUESTION:" in text:
        text = text.rsplit("CURRENT QUESTION:", 1)[-1]
        text = text.split("\n\nNOTE:", 1)[0]
    return text.strip()


def is_challenge_to_prior_answer(message: str) -> bool:
    """True when the message disputes, doubts or asks to verify the last answer."""
    return bool(_CHALLENGE_RE.search(message or ""))


def _as_list(value: Any) -> List[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    try:
        return [str(v) for v in value if v]
    except TypeError:
        return []


def find_last_data_turn(history: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Return assets, signal types and row counts of the latest data-bearing user turn."""
    for msg in reversed(history or []):
        if msg.get("role") != "user":
            continue
        content = str(msg.get("content") or "")
        if not any(marker in content for marker in _DATA_MARKERS):
            continue
        meta = msg.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}
        row_counts: Dict[str, int] = {}
        for m in _RECORD_COUNT_RE.finditer(content):
            row_counts[m.group("st")] = row_counts.get(m.group("st"), 0) + int(m.group("n"))
        if not row_counts:
            for m in _SOURCE_A_ROWS_RE.finditer(content):
                row_counts[m.group("st").lower()] = int(m.group("n"))
        return {
            "assets": _as_list(meta.get("assets")),
            "selected_signal_types": _as_list(meta.get("selected_signal_types")),
            "functions": _as_list(meta.get("functions")),
            "row_counts": row_counts,
            "timestamp": msg.get("timestamp"),
        }
    return None


def _describe(info: Dict[str, Any]) -> str:
    assets = ", ".join(info.get("assets") or []) or "the symbols in that question"
    counts = info.get("row_counts") or {}
    rows = ", ".join(f"{st} {n} rows" for st, n in counts.items()) or "signal rows"
    when = info.get("timestamp") or "an earlier turn"
    return f"assets {assets}; {rows}; loaded {when}"


def build_prior_data_provenance_note(info: Dict[str, Any]) -> str:
    """System note for a history-only turn that follows a data-grounded answer."""
    return (
        "=== PRIOR ANSWER PROVENANCE (system note, not written by the user) ===\n"
        "The earlier analysis in this conversation was generated from MindWealth signal data "
        f"supplied with that turn ({_describe(info)}). To save space that data has been trimmed "
        "from the history you can see now; it was real and the earlier figures came from it.\n"
        "Rules for this reply:\n"
        "- Never say an earlier answer was fabricated, invented or hallucinated just because you "
        "cannot see its data now.\n"
        "- Never state a 'data as of' date, a 'no data returned' status or a row count for an "
        "earlier turn other than what this note says.\n"
        "- Do not add new prices, dates or percentages. If the user doubts a figure, say the "
        "earlier answer came from the signal data loaded at that time and offer to re-pull it."
    )


def build_recheck_note(info: Dict[str, Any]) -> str:
    """Instruction for a re-fetched turn after the user disputed the previous answer."""
    return (
        "=== RE-CHECK REQUEST (system note, not written by the user) ===\n"
        "The user is questioning the previous answer. That answer was generated from MindWealth "
        f"signal data ({_describe(info)}); the same symbols have been re-fetched below.\n"
        "Check the previous answer's figures against these fresh rows. State plainly which "
        "figures match and correct any that differ, quoting the row. Do not claim the earlier "
        "answer was fabricated unless a figure in it appears in no row below. If something "
        "in the previous answer was confusing (several open signals per symbol, exit_fired rows, "
        "rows from different sources), explain it briefly."
    )


_EXIT_COL = "Exit Signal Date/Price[$]"
_COMPOUND_COL = "Symbol, Signal, Signal Date/Price[$]"


def build_outstanding_inventory_block(df) -> Optional[str]:
    """Deterministic open/exited counts of the canonical outstanding report."""
    if df is None or getattr(df, "empty", True) or _COMPOUND_COL not in df.columns:
        return None
    exit_vals = (
        df[_EXIT_COL].astype(str) if _EXIT_COL in df.columns else None
    )
    is_open = (
        exit_vals.str.contains("No Exit", case=False, na=False)
        if exit_vals is not None
        else None
    )
    side = df[_COMPOUND_COL].astype(str).str.split(",").str[1].str.strip()
    total = len(df)
    lines = ["=== PRECOMPUTED OUTSTANDING INVENTORY (exact counts — quote these, do not recount) ==="]
    if is_open is None:
        lines.append(f"Rows in report: {total} (long {int((side == 'Long').sum())}, short {int((side == 'Short').sum())})")
        return "\n".join(lines)
    o_side = side[is_open]
    x_side = side[~is_open]
    lines.append(
        f"Open signals (Exit column 'No Exit Yet'): {int(is_open.sum())} "
        f"(long {int((o_side == 'Long').sum())}, short {int((o_side == 'Short').sum())})"
    )
    lines.append(
        f"Recently exited, still listed in the report's retention window: {int((~is_open).sum())} "
        f"(long {int((x_side == 'Long').sum())}, short {int((x_side == 'Short').sum())})"
    )
    lines.append(f"Total rows in the Outstanding report: {total}")
    lines.append(
        "When asked how many outstanding / open signals there are, the answer is the open count; "
        "mention the recently exited rows separately."
    )
    return "\n".join(lines)


_SSI_QUESTION_RE = re.compile(r"\bssi\b|super\s*sentiment", re.I)
_BREADTH_WORDS_RE = re.compile(r"\b(breadth|sbi|signal\s+breadth)\b", re.I)


def build_ssi_focus_block(user_message: Optional[str], macro_block: Optional[str]) -> Optional[str]:
    """Put the Super Sentiment Index values first for an SSI question.

    With breadth rows in the same payload the model twice answered "SSI" as a
    "Signal Strength Indicator (Breadth)" built from new-signal counts, even
    with a field note saying otherwise (dev battery 24 Nov 2026, Q12 and the
    regression run). The SSI section is copied to the top with the rule beside it.
    """
    question = current_question(user_message)
    if not macro_block or not _SSI_QUESTION_RE.search(question) or _BREADTH_WORDS_RE.search(question):
        return None
    start = macro_block.find("Super Sentiment Index")
    if start < 0:
        return None
    end = macro_block.find("\n\n", start)
    section = macro_block[start: end if end > 0 else start + 800].strip()
    return (
        "=== SSI QUESTION — ANSWER FROM THIS (system note) ===\n"
        "SSI = MindWealth's Super Sentiment Index. Lead with these values:\n"
        f"{section}\n"
        "Breadth / new-signal counts elsewhere in this message are NOT the SSI; do not call "
        "them SSI or a 'Signal Strength Indicator'."
    )

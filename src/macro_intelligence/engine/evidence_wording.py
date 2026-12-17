"""One place for the evidence and card wording (Rohit 11 Dec 2026 points 5, 6, 9; 13 Dec point 22).

Every surface (cards, nightly report, alerts, API, chatbot) prints these strings; nothing else should
build a grade. The grade replaces "Provisional" and always comes with the record and what normal is:

  8+ episodes   "Statistically solid"              10+ points over normal and p < 0.05
                "Better than normal, small sample" 10+ points over normal, p 0.05 or more
                "No better than normal"            anything else
  under 8       "Few episodes (n), not yet judged" never a pass or a fail
"""

from __future__ import annotations

from typing import Any

MIN_EPISODES = 8
EDGE_PP = 10.0
P_MAX = 0.05
SOLID = "Statistically solid"
BETTER = "Better than normal, small sample"
NO_BETTER = "No better than normal"
FM_HIGH = "Fast Money least short in 3 years"  # point 9: at the 95th pctile it is still net short
PAUSE_MESSAGE = "Consider pausing new structural longs / trimming size."


def few(n: int) -> str:
    return f"Few episodes ({n}), not yet judged"


def grade(n: int | None, hit_rate: float | None, base_rate: float | None, p_value: float | None) -> str:
    n = int(n or 0)
    if n < MIN_EPISODES:
        return few(n)
    if hit_rate is None or base_rate is None or round((hit_rate - base_rate) * 100, 6) < EDGE_PP:
        return NO_BETTER
    return SOLID if p_value is not None and p_value < P_MAX else BETTER


def _what(measure: str | None) -> str:
    """'SPX up at 3M' -> 'up at 3M'; 'SPX fell 5% before rising 5% within 12M' -> 'fell 5% before ...'."""
    text = str(measure or "").strip()
    return text[4:].split(" (")[0] if text.startswith("SPX ") else text


def record_text(hits: int | None, n: int | None, base_rate: float | None, measure: str | None) -> str:
    if not n or hits is None:
        return "no graded episodes yet"
    base = "" if base_rate is None else f" vs {round(base_rate * 100)}% on a normal day"
    return f"{int(hits)} of {int(n)} ({round(100 * int(hits) / int(n))}%) {_what(measure)}{base}".replace("  ", " ")


def evidence_text(
    hits: int | None, n: int | None, base_rate: float | None, p_value: float | None, measure: str | None
) -> str:
    """'Better than normal, small sample: 7 of 8 (88%) up at 3M vs 75% on a normal day' or
    '4 of 6 (67%) fell 7% ... Few episodes (6), not yet judged'."""
    hr = None if not n or hits is None else int(hits) / int(n)
    label = grade(n, hr, base_rate, p_value)
    rec = record_text(hits, n, base_rate, measure)
    return f"{rec}. {label}" if int(n or 0) < MIN_EPISODES else f"{label}: {rec}"


def is_no_better(label: str | None) -> bool:
    # "context only" is the pre-11 Dec label, still present in older snapshots.
    return str(label or "") == NO_BETTER or "context only" in str(label or "").lower()


# -------------------------------------------------------------------------------- G card states
def day(iso: str | None) -> str:
    """'2026-11-19' -> '19 Nov' (the year is added when it is not this year)."""
    import pandas as pd

    if not iso:
        return "?"
    t = pd.Timestamp(iso)
    return f"{t.day} {t.strftime('%b')}" + ("" if t.year == pd.Timestamp.now().year else f" {t.year}")


def outcome_label(outcome: str | None, on: str | None = None) -> str:
    """Point 5: CONFIRMED -> PLAYED OUT [date], FAILED -> DID NOT PLAY OUT, EXPIRED kept."""
    o = str(outcome or "").upper()
    if o == "CONFIRMED":
        return "PLAYED OUT" + (f" {day(on)}" if on else "")
    return {"FAILED": "DID NOT PLAY OUT", "RECENTLY_RESOLVED": "RECENTLY RESOLVED"}.get(o, o.replace("_", " "))


def card_message(state: str | None) -> str | None:
    """What a lit card asks for. Played out = information plus the record, nothing to do."""
    s = str(state or "").upper()
    if s == "ACTIVE":
        return PAUSE_MESSAGE
    return "Already played out: for information only, see the record." if s == "CONFIRMED" else None


def refire_text(count: Any) -> str:
    n = int(count or 0)
    return "" if n <= 0 else f"re-fired {n} time" + ("s" if n > 1 else "")

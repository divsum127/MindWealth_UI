"""Email subjects that say what fired and what it means (Rohit 11 Dec point 7 and 14 Dec Slack).

His examples: "Combo D fired - temporary correction likely" and "Never just 'G2'". Every subject names
the signal in plain words first, then what it means or asks for; the letter only follows in brackets.
"""

from __future__ import annotations

from typing import Any, Mapping

from src.macro_intelligence.engine.evidence_wording import day

MAX_SHOWN = 2

G_NAMES = {"G1": "Fast credit-jump warning (G1)", "G2": "Slow credit-deterioration warning (G2)"}
D_NAMES = {"D": "Combo D", "D_CONF": "Combo D-confirmed"}
_PAUSE = "consider pausing new longs / trimming size"

# (variable, HIGH/LOW side) -> plain subject; {v} is the reading.
_VARIABLE = {
    ("VIX", "UP"): "VIX {v}, market fear high",
    ("VXTS", "UP"): "VIX curve very steep ({v}), markets calm, context only",
    ("VXTS", "DOWN"): "VIX curve inverted ({v}), near-term fear above 3-month",
    ("HY", "UP"): "Junk-bond spreads wide at {v}, credit stress building",
    ("CFTC", "UP"): "Fast Money least short in 3 years, little short-covering fuel left",
    ("CFTC", "DOWN"): "Fast Money most short in 3 years, room for a short-covering rally",
    ("GSR", "UP"): "Gold beating silver by {v}, investors turning defensive",
    ("GSR", "DOWN"): "Silver beating gold by {v}, risk appetite strong",
    ("WTI", "UP"): "Oil up {v}, inflation pressure",
    ("WTI", "DOWN"): "Oil down {v}, demand worries or easing inflation",
    ("CAPE", "UP"): "US stocks expensive, CAPE {v}, context not timing",
    ("CAPE", "DOWN"): "US stocks cheap, CAPE {v}, context not timing",
    ("NFCI", "UP"): "Financial conditions tightening, headwind for stocks",
    ("NFCI", "DOWN"): "Financial conditions very easy, supportive for now",
    ("WALCL", "UP"): "Fed balance sheet growing fast ({v}), liquidity tailwind",
    ("WALCL", "DOWN"): "Fed balance sheet shrinking fast ({v}), liquidity headwind",
    ("CNH", "UP"): "Chinese yuan weakening fast ({v}), global stress sign",
    ("CNH", "DOWN"): "Chinese yuan strengthening fast ({v}), risk appetite sign",
    ("CURVE", "UP"): "US yield curve steepening fast, watch growth and rates",
    ("CURVE", "DOWN"): "US yield curve deeply inverted ({v}), recession warning",
    ("CPI", "UP"): "US inflation hotter than forecast by {v}",
    ("CPI", "DOWN"): "US inflation cooler than forecast by {v}",
    # Rohit 17 Dec item 8: display only, never emails on its own (CONFIG tier_alert_email: false).
    ("USD", "UP"): "US dollar unusually strong ({v}), context only",
    ("USD", "DOWN"): "US dollar unusually weak ({v}), context only",
}


def _reading(variable: str, current: Any) -> str:
    try:
        v = float(current)
    except (TypeError, ValueError):
        return "n/a"
    if variable == "HY":
        return f"{v * 100 if v < 50 else v:.0f}bps"
    if variable in ("GSR", "WTI", "WALCL", "CNH"):
        return f"{abs(v):.1f}% in 4 weeks"
    if variable == "CPI":
        return f"{abs(v):.1f} points"
    if variable == "CURVE":
        return f"{v:+.0f}bps"
    if variable in ("VIX", "VXTS"):
        return f"{v:.2f}"
    return f"{v:.1f}"


def variable_subject(event: Mapping[str, Any]) -> str:
    name = str(event.get("variable") or "").upper()
    side = str(event.get("direction") or "UP").upper()
    if name == "CFTC" and event.get("tier") == "RARE":  # 85th or 15th, not the 3-year extreme
        more = "less short" if side == "UP" else "more short"
        return f"Fast Money much {more} than usual over 3 years [RARE]"
    text = _VARIABLE.get((name, side)) or _VARIABLE.get((name, "UP")) or f"{name} at an unusual level ({{v}})"
    return f"{text.format(v=_reading(name, event.get('current')))} [{event.get('tier')}]"


def g_subject(variant: str, sig: Mapping[str, Any]) -> str:
    name = G_NAMES.get(variant, str(sig.get("name") or variant))
    event = sig.get("event_today")
    state = str(sig.get("outcome") or sig.get("state") or "").upper()
    since = day(sig.get("first_trigger_date"))
    if event == "FIRE":
        return f"{name} fired: {_PAUSE}"
    if event == "REFIRE":
        return f"{name} fired again: {_PAUSE}" if state == "ACTIVE" else f"{name} fired again after playing out: information only"
    if event == "STATE_CHANGE" and state == "CONFIRMED":
        return f"{name} played out: SPX down {float(sig.get('confirm_pct') or 5):g}% since {since}, information only now"
    if state == "FAILED":
        return f"{name} did not play out: SPX up {float(sig.get('fail_pct') or 5):g}% since {since}, warning over"
    if event == "EXPIRY":
        how = "after playing out" if state == "CONFIRMED" else "with no big move either way"
        return f"{name} closed {how}: warning of {since} is over"
    return f"{name}: {sig.get('state_label') or state}"


def d_subject(kind: str) -> str:
    """Same meaning as the card (Rohit 13 Dec point 22): a dip within a month, not a sell signal."""
    return f"{D_NAMES.get(kind, kind)} fired: risk of a dip within 1 month, don't chase new longs (not a sell signal)"


def join(parts: list[str]) -> str:
    shown = " · ".join(parts[:MAX_SHOWN])
    extra = len(parts) - MAX_SHOWN
    return shown + (f" · +{extra} more" if extra > 0 else "")


def d_events(runic: Mapping[str, Any]) -> list[dict[str, Any]]:
    """D / D-confirmed on the first day of a new episode (the engine's own banner item)."""
    items = ((runic.get("site_banner") or {}).get("items")) or []
    cards = runic.get("combo_cards") or {}
    out = []
    for it in items:
        kind = it.get("kind")
        if kind in D_NAMES and it.get("event") == "FIRE":
            text = (cards.get(kind) or {}).get("card_text") or it.get("text") or ""
            out.append({"kind": kind, "subject": d_subject(kind), "line": f"{D_NAMES[kind]} FIRED. {text}".strip()})
    return out


def nightly_headline(runic: Mapping[str, Any], variable_events: list[Mapping[str, Any]] | None = None) -> str:
    """Headline for the nightly report: today's events, else what is live."""
    events = [e["subject"] for e in d_events(runic)]
    g = runic.get("g_signals") or {}
    events += [g_subject(v, g[v]) for v in ("G2", "G1") if (g.get(v) or {}).get("event_today")]
    events += [variable_subject(e) for e in variable_events or []]
    if events:
        return join(events)
    live = []
    for v in ("G2", "G1"):
        state = (g.get(v) or {}).get("state")
        if state in ("ACTIVE", "CONFIRMED"):
            live.append(G_NAMES[v] + (" still on" if state == "ACTIVE" else " already played out"))
    posture = str(runic.get("brave_fearful_display") or runic.get("brave_fearful") or "NEUTRAL").replace("_", " ").lower()
    return "No new signal today · " + " · ".join([f"posture {posture}", *live])

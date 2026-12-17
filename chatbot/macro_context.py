"""
Build the "SOURCE D" prompt block: MindWealth's own macro regime, Runic combos,
SSI sentiment layers and portfolio risk posture.

The chatbot could reach signals and conviction but had no macro feed at all, so
"what is the current macro regime and which combo is dominant?" was answered
from web search — and the web answer ("transitional, mixed signals") directly
contradicted our own nightly output (Combo F dominant, week 20 of 26, TACTICAL
EASY MONEY). Every number here is computed nightly and served over HTTP; none of
it was reachable from a chat turn.

Data comes from our own API (see ``chatbot/tools/mindwealth_api_client.py``):

    GET /macro/runic/nightly    regime, dominant signal, active/watch combos
    GET /macro/ssi/summary      SSI level, percentile, multiplier, Layer 2 state
    GET /portfolio/risk         cluster weights, breaches, conviction summary

Every fetch degrades to "section omitted" rather than raising: this is
enrichment inside a job worker thread, not a hard dependency.
"""

import logging
import re
from typing import Any, Dict, List, Optional

from .config import (
    CONVICTION_CONTEXT_TIMEOUT_SECONDS,
    ENABLE_MACRO_CONTEXT,
    MACRO_CONTEXT_BOOK_ID,
    MINDWEALTH_API_BASE_URL,
)
from .tools.mindwealth_api_client import MindWealthAPIClient

logger = logging.getLogger(__name__)

# Mirrors ``llm_router._MACRO_QUERY_RE``. Kept as its own copy so the context
# builder stays usable when the router is bypassed (presets, direct calls).
_MACRO_RELEVANT_RE = re.compile(
    r"\b(macro\s+(regime|backdrop|picture|view)|current\s+regime|regime\b)"
    r"|\bcombo\s*[a-g]?\b|\brunic\b"
    r"|\b(g\s*[12]|g[- ]?signals?|d[- _]?conf(irmed)?|fast\s+credit\s+jump|slow\s+credit\s+deterioration)\b"
    r"|\b(since\s+the\s+trigger|past\s+episodes?|dip\s+warning|intraday\s+flash)\b"
    r"|\b(ssi|super\s*sentiment|sentiment\s+(index|layer|regime))\b"
    r"|\b(fear\s*(and|&|/)?\s*greed|naaim|aaii|put[- ]?call)\b"
    r"|\b(market\s+breadth|breadth)\b"
    r"|\b(vix|vxts|cape|nfci|walcl|liquidity\s+(regime|conditions))\b"
    r"|\b(vix\s*term\s*structure|shiller|credit\s+spreads?|high[- ]yield\s+spreads?|hy\s+spreads?|"
    r"gold\s*(/|to)?\s*silver(\s+ratio)?|financial\s+conditions|fed\s+balance\s+sheet)\b"
    r"|\b(fed\s+cycle|yield\s+curve|steepening|inversion)\b"
    r"|\b(position\s+sizing|sizing\s+multiplier|portfolio\s+(nav|risk|exposure|allocation)|"
    r"cluster\s+weight|drawdown)\b"
    r"|\bsystem\s+posture\b|\bdominant\s+signal\b"
    r"|\bmarket\s+(outlook|conditions|environment)\b",
    re.I,
)

_MACRO_LEGEND = (
    "Field notes (quote these values verbatim; do NOT substitute web commentary "
    "for MindWealth's own regime call):\n"
    "- 'dominant_signal' is the Runic combo the engine ranks highest today; "
    "combos are lettered A-G and each has its own validated hit rate and horizon.\n"
    "- A combo in WATCH is not firing; it has met some legs and not others. Do "
    "not present a WATCH combo as an active signal.\n"
    "- 'ssi_multiplier' scales position sizing. Layer 2 CONFIRMED means the "
    "sentiment gate passed; it is not a directional view on its own.\n"
    "- 'vix_bypass' true means the SSI multiplier is being discarded for sizing "
    "that day — say so explicitly if it is set.\n"
    "- 'SSI' at MindWealth always means the Super Sentiment Index in the "
    "'Super Sentiment Index' section above (level, 5y percentile, multiplier, "
    "layer 2). It is never a breadth count or a 'Signal Strength Indicator': "
    "answer SSI questions from that section, not from breadth / new-signal rows.\n"
    "- G1/G2 are dip warnings, not short calls. For 'is G live / since when / what state', "
    "'what has SPX done since the trigger' and 'past episodes', answer from the G signals block "
    "(state, the date that state began, first/last trigger, SPX vs trigger, episode list). The state "
    "date and the trigger date differ: say e.g. 'CONFIRMED since 19 Nov, triggered 16 Oct'; never "
    "call the trigger date the date it was confirmed. If a G variant is INACTIVE say so "
    "and give its last episode from the history list.\n"
    "- If the web (SOURCE B) describes a different regime, MindWealth's regime "
    "here is the answer; surface the disagreement rather than adopting the web's."
)


def is_macro_relevant(user_message: Optional[str]) -> bool:
    """True when the query is a macro / regime / sentiment / portfolio ask."""
    if not user_message or not str(user_message).strip():
        return False
    return bool(_MACRO_RELEVANT_RE.search(str(user_message)))


def _fmt(value: Any) -> str:
    if value is None or value == "":
        return "n/a"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def _combo_line(combo: Dict[str, Any]) -> str:
    name = combo.get("combo") or combo.get("runic_combo") or combo.get("id") or "?"
    bits = [f"Combo {name}"]
    for key, label in (
        ("label", ""),
        ("status", "status"),
        ("week", "week"),
        ("weeks_total", "of"),
        ("direction", ""),
        ("hit_rate", "hit_rate"),
        ("horizon", "horizon"),
    ):
        val = combo.get(key)
        if val in (None, ""):
            continue
        bits.append(f"{label}={_fmt(val)}" if label else _fmt(val))
    return "- " + " | ".join(bits)


def _current_variable_lines(data: Dict[str, Any]) -> List[str]:
    """Expose the two regime dimensions most often confused in chat answers."""
    snapshot_as_of = _fmt(data.get("date"))
    rows = data.get("variables_dashboard") or []
    by_name = {
        str(row.get("variable", "")).upper(): row
        for row in rows
        if isinstance(row, dict) and row.get("variable")
    }

    lines = [
        "Current internal VIX and CAPE fields:",
        "- VIX is a volatility input; CAPE is a valuation input. "
        "Never use CAPE's valuation regime as a substitute for the VIX regime.",
    ]
    for name, meaning in (("VIX", "volatility"), ("CAPE", "valuation")):
        row = by_name.get(name)
        if not row:
            lines.append(
                f"- {name}: unavailable in variables_dashboard; Runic snapshot_as_of: "
                f"{snapshot_as_of}"
            )
            continue

        lines.append(f"- {name} level: {_fmt(row.get('current'))}")
        lines.append(f"- {name} {meaning} regime/tier: {_fmt(row.get('tier'))}")
        if row.get("pctile_3yr") is not None:
            lines.append(f"- {name} percentile ({_pctile_label(name)}): {_pctile_for(name, row.get('pctile_3yr'))}")
        source_date = row.get("source_date")
        if source_date:
            lines.append(f"- {name} source_as_of: {_fmt(source_date)}")
        else:
            lines.append(
                f"- {name} source_as_of: unavailable; Runic snapshot_as_of: {snapshot_as_of}"
            )
    return lines


def _pctile_label(name: Any) -> str:
    """Window the stored percentile of this variable really uses (CONFIG), e.g. "3y" or
    "full history since 1881". The chatbot called every percentile 3y, so CAPE (full history)
    was reported as "98.57th percentile over 3 years" (Rohit 7 and 13 Nov)."""
    try:
        from src.macro_intelligence.config import load_config

        for v in load_config().get("variables", []):
            if isinstance(v, dict) and v.get("id") == name:
                if v.get("pctile_window") == "rolling_3y":
                    return "3y"
                start = str(v.get("pctile_start") or "")[:4]
                return f"full history since {start}" if start else "full history"
    except Exception:
        pass
    return "3y"


def _tier_flag_lines(data: Dict[str, Any]) -> List[str]:
    """Every variable at RARE or EXTREME tier: these must be called out in answers."""
    flagged = [
        row for row in (data.get("variables_dashboard") or [])
        if isinstance(row, dict) and str(row.get("tier") or "").upper() in ("RARE", "EXTREME")
    ]
    if not flagged:
        return ["Variables at RARE/EXTREME tier: none"]
    flagged.sort(key=lambda r: str(r.get("tier")).upper() != "EXTREME")
    lines = ["Variables at RARE/EXTREME tier (always flag these when discussing macro):"]
    for row in flagged:
        bits = [
            f"- {_fmt(row.get('variable'))}: {_fmt(row.get('current'))}",
            f"tier {_fmt(row.get('tier'))}",
        ]
        if row.get("direction"):
            bits.append(f"direction {_fmt(row.get('direction'))}")
        if row.get("pctile_3yr") is not None:
            bits.append(f"pctile ({_pctile_label(row.get('variable'))}) {_pctile_for(row.get('variable'), row.get('pctile_3yr'))}")
        lines.append(" | ".join(bits))
    return lines


def _pctile1(v: Any) -> str:
    """Percentiles with one decimal (95.5th, not 95.5128)."""
    try:
        return f"{float(v):.1f}"
    except (TypeError, ValueError):
        return _fmt(v)


def _pctile_for(name: Any, v: Any) -> str:
    """CFTC percentile with one decimal (lead 3 Dec: 95.5th, never 95.5128); others unchanged."""
    return _pctile1(v) if str(name or "").upper() == "CFTC" else _fmt(v)


def _pct(v: Any) -> str:
    try:
        return f"{float(v):+.1f}%"
    except (TypeError, ValueError):
        return "n/a"


def _leg_value(v: Any) -> str:
    try:
        from api.services.macro_watch import fmt_leg_value

        return fmt_leg_value(v)
    except Exception:
        return _fmt(v)


def _state_since(g: Dict[str, Any]) -> Optional[str]:
    try:
        from api.services.macro_watch import g_state_since

        return g_state_since(g)
    except Exception:
        return g.get("state_since")


# Reader wording for the engine state codes (Rohit 11 Dec 2026 point 5).
_G_WORDS = {"CONFIRMED": "PLAYED OUT", "FAILED": "DID NOT PLAY OUT", "RECENTLY_RESOLVED": "RECENTLY RESOLVED"}


def _g_signal_lines(data: Dict[str, Any]) -> List[str]:
    """G1 / G2 lifecycle (Rohit 30 Nov): state, since when, SPX vs trigger, legs, past episodes.

    Lets the chatbot answer "Is G1/G2 live, since when, in what state?", "What has SPX done since
    the trigger?" and "What happened in past episodes?" from the engine's own block.
    """
    g_signals = data.get("g_signals")
    if not isinstance(g_signals, dict) or not g_signals:
        return []
    params = data.get("g_lifecycle_params") or {}
    lines = [
        "G signals (G1 fast credit jump, G2 slow credit deterioration) — a DIP WARNING, never a short call. "
        "Lifecycle: ACTIVE from the trigger; PLAYED OUT if SPX closes the set % below the trigger close before the "
        "same % above; DID NOT PLAY OUT the other way round; EXPIRED if neither. 'On screen until' is only when the card "
        "leaves the page, never a 'do not buy until' date. Use these words, never the engine codes CONFIRMED or "
        f"FAILED. A closed card shows for {params.get('resolved_weeks', 4)} more weeks. Quote state and dates exactly as below:"
    ]
    for variant in ("G1", "G2"):
        g = g_signals.get(variant)
        if not isinstance(g, dict):
            continue
        legs = "; ".join(
            f"{leg.get('leg')} {_leg_value(leg.get('value'))} vs gate {leg.get('gate')} ({'met' if leg.get('met') else 'not met'})"
            for leg in (g.get("legs") or []) if isinstance(leg, dict)
        )
        ev = g.get("evidence") or {}
        lines.append(
            f"- {variant} {_fmt(g.get('name'))} [{_fmt(g.get('label'))}]: state {_fmt(g.get('state_label') or _G_WORDS.get(str(g.get('state')), g.get('state')))}"
            f" since {_fmt(_state_since(g) or 'n/a (state start date not published)')}"
            f" | played out on {_fmt(g.get('confirmed_date'))}"
            f" | first trigger {_fmt(g.get('first_trigger_date'))}, last trigger {_fmt(g.get('last_trigger_date'))}"
            f", days since trigger {_fmt(g.get('days_since_trigger'))}"
            f" | SPX at trigger {_fmt(g.get('trigger_spx_close'))}, SPX now {_fmt(g.get('spx_now'))}"
            f", SPX vs trigger {_pct(g.get('spx_vs_trigger_pct'))}"
            f" | +{g.get('fail_pct') or params.get('fail_pct', 5)}% level {_fmt(g.get('up_level'))} (distance {_pct(g.get('dist_to_up_pct'))})"
            f", -{g.get('confirm_pct') or params.get('confirm_pct', 5)}% level {_fmt(g.get('down_level'))} (distance {_pct(g.get('dist_to_down_pct'))})"
            f" | largest fall so far {_pct(g.get('max_fall_pct'))} | re-fires {_fmt(g.get('refire_count'))}"
            f" | on screen until {_fmt(g.get('on_screen_until') or g.get('expiry_date'))} | card closed {_fmt(g.get('resolved_date'))}"
            f" outcome {_fmt(_G_WORDS.get(str(g.get('outcome')), g.get('outcome')))} | message {_fmt(g.get('message'))}"
            f" | event today {_fmt(g.get('event_today'))}"
        )
        if legs:
            lines.append(f"  legs today: {legs}")
        if ev:
            lines.append(
                f"  past record: {_fmt(ev.get('provisional_text'))}; measure '{_fmt(ev.get('measure'))}', "
                f"{_fmt(ev.get('hits'))} of {_fmt(ev.get('episodes'))} episodes vs base {_fmt(ev.get('base_rate'))}, "
                f"sample {_fmt(ev.get('sample_start'))} to {_fmt(ev.get('sample_end'))}, p={_fmt(ev.get('p_value'))}"
            )
        if g.get("wording"):
            lines.append(f"  card wording (use verbatim): {g.get('wording')}")
        history = [h for h in (g.get("history") or []) if isinstance(h, dict)]
        if history:
            lines.append(f"  past episodes ({len(history)}, graded out to 12M):")
            for h in history[-12:]:
                lines.append(
                    f"   · first fire {_fmt(h.get('first_fire'))}, last fire {_fmt(h.get('last_fire'))}"
                    f" | SPX 1M {_pct(h.get('spx_1m'))}, 3M {_pct(h.get('spx_3m'))}, 6M {_pct(h.get('spx_6m'))}"
                    f", 12M {_pct(h.get('spx_12m'))} | max fall 12M {_pct(h.get('max_fall_12m'))}"
                    f" | fell 5% before +5%: {_fmt(h.get('fell5_before_up5'))}"
                    f" | fell 10% before +5%: {_fmt(h.get('fell10_before_up5'))}"
                    f" | re-fired {_fmt(h.get('refired'))} | outcome {_fmt(_G_WORDS.get(str(h.get('state_outcome')), h.get('state_outcome')))}"
                )
    return lines


def _macro_watch_lines(data: Dict[str, Any]) -> List[str]:
    """Live / on-watch signals with since and until (same block the nightly reports carry)."""
    try:
        from api.services.macro_watch import build_macro_watch

        block = build_macro_watch(data, flash=False)
    except Exception:
        return []
    return [block["text"].rstrip()] if block.get("rows") else []


def _intraday_lines(banner: Optional[Dict[str, Any]]) -> List[str]:
    if not isinstance(banner, dict):
        return []
    out = []
    flash = banner.get("intraday_flash")
    if isinstance(flash, dict) and flash.get("active"):
        out.append(
            f"INTRADAY FLASH today ({_fmt(flash.get('date'))}): {_fmt(flash.get('reason'))}. "
            "Proactively mention this when discussing macro or risk."
        )
    for item in banner.get("items") or []:
        if isinstance(item, dict) and item.get("kind") != "INTRADAY_FLASH" and item.get("text"):
            out.append(f"Site banner today: {item.get('text')}")
    return out


class MacroContextBuilder:
    """Assembles the SOURCE D text block from the local MindWealth API."""

    def __init__(self, client: Optional[MindWealthAPIClient] = None):
        self.client = client or MindWealthAPIClient(
            base_url=MINDWEALTH_API_BASE_URL or None,
            timeout=CONVICTION_CONTEXT_TIMEOUT_SECONDS,
        )
        self.book_id = MACRO_CONTEXT_BOOK_ID

    def _regime(self) -> Optional[str]:
        data = self.client.get("/macro/runic/nightly")
        if not data:
            return None
        lines = [
            f"MindWealth macro regime (Runic nightly, as_of={_fmt(data.get('date'))}):",
            f"- dominant_signal: {_fmt(data.get('dominant_signal'))} "
            f"({_fmt(data.get('dominant_reason'))})",
            f"- regime: {_fmt(data.get('regime'))}",
            f"- brave_fearful: {_fmt(data.get('brave_fearful_display') or data.get('brave_fearful'))}",
            f"- system_recommendation: {_fmt(data.get('system_recommendation'))}",
            f"- ssi_multiplier: {_fmt(data.get('ssi_multiplier'))} | "
            f"layer2: {_fmt(data.get('ssi_layer2_status'))} | "
            f"vix_bypass: {_fmt(data.get('vix_bypass'))}",
        ]
        lines += _current_variable_lines(data)
        lines += _tier_flag_lines(data)
        try:
            lines += _intraday_lines(self.client.get("/macro/site-banner"))
        except Exception as exc:
            logger.warning(f"Macro site banner unavailable: {exc}")
        lines += _g_signal_lines(data)
        lines += _macro_watch_lines(data)
        active = data.get("active_combos") or []
        watch = data.get("watch_combos") or []
        if active:
            lines.append("ACTIVE combos:")
            lines += [_combo_line(c) for c in active if isinstance(c, dict)]
        if watch:
            lines.append("WATCH combos (legs partially met — NOT firing):")
            lines += [_combo_line(c) for c in watch if isinstance(c, dict)]
        narrative = data.get("narrative")
        if narrative:
            lines.append(f"Nightly narrative (first 1200 chars):\n{str(narrative)[:1200]}")
        return "\n".join(lines)

    def _ssi(self) -> Optional[str]:
        data = self.client.get("/macro/ssi/summary")
        if not data:
            return None
        return "\n".join([
            f"Super Sentiment Index (as_of={_fmt(data.get('date'))}):",
            f"- ssi_level: {_fmt(data.get('ssi_level'))} | "
            f"5y percentile: {_fmt(data.get('ssi_percentile_5y'))}",
            f"- multiplier: {_fmt(data.get('ssi_multiplier'))} "
            f"({_fmt(data.get('ssi_multiplier_label'))}), raw {_fmt(data.get('ssi_multiplier_raw'))}",
            f"- ceiling term: {_fmt(data.get('ssi_ceiling_term_label') or data.get('ssi_ceiling_term'))}",
            f"- layer2: {_fmt(data.get('layer2_status'))} "
            f"({_fmt(data.get('layer2_confirmed_count'))}/{_fmt(data.get('layer2_required'))} confirmed)",
        ])

    def _portfolio_risk(self) -> Optional[str]:
        data = self.client.get("/portfolio/risk", {"book_id": self.book_id})
        if not data:
            return None
        lines = [f"Portfolio risk posture (book={self.book_id}, as_of={_fmt(data.get('date'))}):"]
        weights = data.get("cluster_weights") or {}
        if isinstance(weights, dict) and weights:
            top = sorted(
                ((k, v) for k, v in weights.items() if isinstance(v, (int, float))),
                key=lambda kv: kv[1],
                reverse=True,
            )[:6]
            lines.append("- largest cluster weights: " + ", ".join(f"{k} {_fmt(v)}" for k, v in top))
        breaches = data.get("breaches") or []
        lines.append(f"- breaches: {len(breaches)}")
        for b in breaches[:5]:
            if isinstance(b, dict):
                lines.append(f"  · {_fmt(b.get('label') or b.get('cluster'))}: {_fmt(b.get('detail') or b.get('weight'))}")
        summary = data.get("conviction_summary")
        if isinstance(summary, dict) and summary:
            lines.append("- conviction summary: " + ", ".join(f"{k}={_fmt(v)}" for k, v in list(summary.items())[:8]))
        return "\n".join(lines)

    def build(self, user_message: str) -> Optional[str]:
        """Return the SOURCE D block, or ``None`` when disabled/irrelevant/empty."""
        if not ENABLE_MACRO_CONTEXT:
            return None
        history_block = None
        try:
            from .macro_history import build_history_block

            history_block = build_history_block(user_message)
        except Exception as exc:  # history is enrichment too
            logger.warning(f"Macro history section failed: {exc}")
        if not is_macro_relevant(user_message) and not history_block:
            return None

        sections: List[str] = []
        if history_block:
            sections.append(history_block)
        for name, builder in (
            ("regime", self._regime),
            ("ssi", self._ssi),
            ("portfolio_risk", self._portfolio_risk),
        ):
            try:
                block = builder()
            except Exception as exc:  # never break the answer over enrichment
                logger.warning(f"Macro context section '{name}' failed: {exc}")
                block = None
            if block:
                sections.append(block)

        if not sections:
            logger.warning("Macro context: every section failed or was empty")
            return None

        logger.info(f"Macro context: built {len(sections)} section(s)")
        focus = ""
        if history_block:
            from .macro_history import HISTORY_FOCUS

            focus = HISTORY_FOCUS + "\n\n"
        return (
            focus
            + "=== SOURCE D — MINDWEALTH MACRO REGIME & SENTIMENT (INTERNAL) ===\n"
            + "\n\n".join(sections)
            + "\n\n"
            + _MACRO_LEGEND
        )


def build_macro_context(user_message: str) -> Optional[str]:
    """Module-level convenience wrapper around :class:`MacroContextBuilder`."""
    try:
        return MacroContextBuilder().build(user_message)
    except Exception as exc:
        logger.warning(f"Macro context unavailable: {exc}")
        return None

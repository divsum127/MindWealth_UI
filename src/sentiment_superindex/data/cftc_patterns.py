"""CFTC positioning pattern flags (display/alert only — not sizing gates)."""

from __future__ import annotations

from typing import Any

from src.macro_intelligence.config import load_config
from src.macro_intelligence.data.cftc_pull import fetch_cftc_fast_money_net
from src.macro_intelligence.data.source_freshness import check_cftc_freshness


def _pattern_cfg() -> dict[str, Any]:
    return load_config().get("cftc", {})


def _detect_positioning_pattern(
    fm_pctile: float | None,
    rm_pctile: float | None,
) -> str:
    if fm_pctile is None or rm_pctile is None:
        return "none"
    patterns = _pattern_cfg().get("positioning_patterns", {})
    squeeze = patterns.get("squeeze", {})
    liq = patterns.get("liquidity_exit", {})
    # An absent leg means "not part of this rule", not "fall back to the old number". The code
    # defaulted rm_pctile_min to 45 and rm_pctile_max to 30, so deleting the RM leg from the
    # config would have quietly kept enforcing it (Rohit 13 Aug: no RM in SQUEEZE).
    if _pattern_matches(squeeze, fm_pctile, rm_pctile):
        return "squeeze"
    if _pattern_matches(liq, fm_pctile, rm_pctile):
        return "liquidity_exit"
    return "none"


def _pattern_matches(
    rule: dict[str, Any],
    fm_pctile: float,
    rm_pctile: float,
) -> bool:
    """True when every leg present in the rule holds. An empty rule never fires."""
    # Boundary convention, from how the cuts are written: "FM<10" is strict on the max legs,
    # "LIQUIDITY EXIT display >=80" is inclusive on the min legs.
    legs = (
        ("fm_pctile_max", fm_pctile, lambda v, t: v < t),
        ("fm_pctile_min", fm_pctile, lambda v, t: v >= t),
        ("rm_pctile_max", rm_pctile, lambda v, t: v < t),
        ("rm_pctile_min", rm_pctile, lambda v, t: v >= t),
    )
    present = [(value, float(rule[key]), test) for key, value, test in legs if rule.get(key) is not None]
    if not present:
        return False
    return all(test(value, threshold) for value, threshold, test in present)


def patterns_signed_off() -> bool:
    """Whether the two positioning patterns may be published as flags.

    Driven by `cftc.positioning_patterns_signoff` in CONFIG.yaml. Defaults to **held**, so a
    missing key never re-publishes a threshold nobody approved.
    """
    return str(_pattern_cfg().get("positioning_patterns_signoff", "held")).strip().lower() == "released"


def pattern_status(name: str) -> str:
    """RELEASED, PROVISIONAL or HELD for one pattern (``squeeze`` / ``liquidity_exit``)."""
    if patterns_signed_off():
        return "RELEASED"
    provisional = _pattern_cfg().get("positioning_patterns_provisional") or []
    return "PROVISIONAL" if name in provisional else "HELD"


def pattern_published(name: str) -> bool:
    return pattern_status(name) != "HELD"


def published_pattern(cftc: dict[str, Any]) -> tuple[str | None, str]:
    """(pattern, label) as published: a held pattern is never asserted; a provisional one says so.

    Nothing fired, or only a held pattern fired -> (None, "Not published - sign-off held").
    """
    if patterns_signed_off():
        return cftc.get("positioning_pattern"), str(cftc.get("pattern_label") or "None")
    pat = cftc.get("positioning_pattern")
    if pat and pattern_published(str(pat)):
        return str(pat), f"{cftc.get('pattern_label') or pat} (provisional)"
    return None, "Not published - sign-off held"


def pattern_signoff_block() -> dict[str, Any]:
    """The sign-off state, published beside the (suppressed) flags so the reason travels."""
    per_pattern = {name: pattern_status(name) for name in ("squeeze", "liquidity_exit")}
    if patterns_signed_off():
        return {"status": "RELEASED", "rules": pattern_rules(), "per_pattern": per_pattern}
    return {
        "per_pattern": per_pattern,
        "status": "HELD",
        "since": "2026-08-04",
        "reason": (
            "Rohit sir declined both patterns on 2026-08-04 and re-opened them on 2026-08-24 "
            "over the CFTC data break. On the corrected mean-median-gap ranking neither cell "
            "beats PAR, and no cell is statistically distinguishable from null. Flags are "
            "suppressed until he signs off; the cuts below are candidates, not production rules."
        ),
        "candidate_rules": pattern_rules(),
    }


def pattern_rules() -> dict[str, dict[str, float]]:
    """The active cuts, published so the UI can describe the rule it is actually showing.

    The Sentiment page used to hardcode "FM <20th - RM >45th pct" under the flag rows; when the
    cuts changed the page kept describing the old rule.
    """
    patterns = _pattern_cfg().get("positioning_patterns", {})
    out: dict[str, dict[str, float]] = {}
    for name in ("squeeze", "liquidity_exit"):
        rule = patterns.get(name) or {}
        out[name] = {k: float(v) for k, v in rule.items() if v is not None}
    return out


def evaluate_cftc_positioning(
    fm_pctile: float | None,
    rm_pctile: float | None,
    as_of: str,
    *,
    fm_net: float | None = None,
    rm_net: float | None = None,
) -> dict[str, Any]:
    """Freshness + Squeeze/Liquidity Exit pattern for Layer 3 COT display."""
    cfg = _pattern_cfg()
    templates = cfg.get("pattern_templates", {})
    pending_status = cfg.get("pending_status", "PENDING_CFTC_CONFIRM")
    # Only reports public at this close (release-calendar aware). Without the cut, a report
    # downloaded after the close but not yet due (14 Dec positions, due 18 Dec, in the zip on 16 Dec)
    # stamped the 16 Dec row "as of 2026-12-14 positions" (orc / Rohit 17 Dec).
    from src.macro_intelligence.data.cot_release import public_as_of

    freshness_row = check_cftc_freshness(as_of, public_as_of(fetch_cftc_fast_money_net(), as_of))
    stale = bool(freshness_row.stale)
    data_freshness = "waiting_for_friday_release" if stale else "current"
    status = pending_status if stale else "CONFIRMED"
    pattern = _detect_positioning_pattern(fm_pctile, rm_pctile)
    squeeze_setup = pattern == "squeeze"
    liquidity_exit = pattern == "liquidity_exit"
    pattern_label = {
        "squeeze": "Squeeze",
        "liquidity_exit": "Liquidity Exit",
        "none": "None",
    }.get(pattern, "None")
    plain_english = templates.get(pattern, "") if pattern != "none" else ""
    position_date = freshness_row.source_date
    expected_release = freshness_row.expected_source_date
    next_release: str | None = None
    release_date: str | None = None
    if position_date and expected_release:
        import pandas as pd

        from src.macro_intelligence.data.cot_release import release_date as _cot_release_date

        pos_ts = pd.Timestamp(position_date).normalize()
        # Holiday-aware release (Thanksgiving week -> Monday); position + 3 days showed the
        # 24 Nov 2026 report as released Fri 27 Nov when it came out Mon 30 Nov.
        release_date = _cot_release_date(pos_ts).strftime("%Y-%m-%d")
        # `next_release` used to be expected_release + 3 days. expected_release is the latest
        # Tuesday whose report is already due, so +3 lands on the Friday that has ALREADY
        # happened -- the tile advertised "next release Fri 14 Aug" on 18 Aug. CFTC publishes
        # weekly: walk the following position weeks to the first release not before the as-of
        # date. The nightly run is at 04:00 ET, so a release later that same day is still next.
        as_of_ts = pd.Timestamp(as_of).normalize()
        next_pos = pos_ts + pd.Timedelta(days=7)
        next_ts = _cot_release_date(next_pos)
        while next_ts < as_of_ts:
            next_pos += pd.Timedelta(days=7)
            next_ts = _cot_release_date(next_pos)
        next_release = next_ts.strftime("%Y-%m-%d")
    return {
        "fm_net": fm_net,
        "rm_net": rm_net,
        "fm_pctile": fm_pctile,
        "rm_pctile": rm_pctile,
        "status": status,
        "data_freshness": data_freshness,
        "positioning_pattern": None if pattern == "none" else pattern,
        "squeeze_setup": squeeze_setup,
        "liquidity_exit": liquidity_exit,
        "pattern_label": pattern_label,
        "plain_english": plain_english,
        "position_date": position_date,
        "release_date": release_date,
        "expected_release": expected_release,
        "next_release": next_release,
        "stale": stale,
    }

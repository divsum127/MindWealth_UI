"""Code-computed leg table for every named combo (Rohit 15 Oct items 5b, 5g).

The nightly brief used to receive only each combo's status row, so the LLM counted legs,
invented thresholds and guessed directions (C and G reported at 0 legs when each had 1).
This module evaluates every leg with the same gates as ``combo_detector`` and returns
plain numbers -- value, gate, met, legs met / required, and how far the nearest unmet
leg is from its gate -- so the brief and the page only ever quote computed facts.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.macro_intelligence.config import load_config
from src.macro_intelligence.engine.combo_detector import (
    _hy_4wk_change_bps,
    _hy_change_bps,
    _hy_oas_bps,
    _is_rare_or_extreme,
    nfci_reading_is_tight,
    spx_near_52w_high,
)
from src.macro_intelligence.engine.percentiles import combo_pctile_from_reading

DIRECTION = {
    "A": "EASY MONEY (bullish) or TIGHT MONEY (bearish), set by the leg vote",
    "B": "BULLISH (capitulation buy)",
    "C": "BEARISH (stagflation)",
    "D": "BEARISH TACTICAL",
    "E": "BEARISH (slow-burn valuation)",
    "F": "BULLISH (recovery)",
    "D_CONF": "BEARISH TACTICAL (second-leg warning, 2W-1M)",
    "G": "TIMING WARNING (no return hit rate)",
    "G1": "DIP WARNING, not a short call (fast credit jump)",
    "G2": "DIP WARNING, not a short call (slow credit deterioration)",
}


def _raw(readings: dict[str, dict[str, Any]], var: str) -> float | None:
    r = readings.get(var) or {}
    v = r.get("raw_value")
    return float(v) if v is not None else None


def _pct(readings: dict[str, dict[str, Any]], var: str) -> float | None:
    r = readings.get(var)
    p = combo_pctile_from_reading(r) if r else None
    return round(float(p), 1) if p is not None else None


def _leg(name: str, value: Any, gate: str, met: bool, gap: float | None = None, unit: str = "") -> dict[str, Any]:
    return {
        "leg": name,
        "value": value,
        "gate": gate,
        "met": bool(met),
        # Signed distance still to travel to meet the gate (0 when met, None when not numeric).
        "distance_to_gate": None if gap is None else (0.0 if met else round(abs(gap), 2)),
        "unit": unit,
    }


def _ge(v: float | None, g: float) -> tuple[bool, float | None]:
    return (v is not None and v >= g), (None if v is None else g - v)


def _le(v: float | None, g: float) -> tuple[bool, float | None]:
    return (v is not None and v <= g), (None if v is None else v - g)


def _lt(v: float | None, g: float) -> tuple[bool, float | None]:
    return (v is not None and v < g), (None if v is None else v - g)


def _spx_weekly_state(as_of: str) -> dict[str, Any] | None:
    """Latest weekly SPX state for the Combo F reclaim test (above 50WMA, prior week below, weekly gain)."""
    try:
        from src.macro_intelligence.data.pull_all import load_all_series

        spx_w = load_all_series().get("SPX_W")
        if spx_w is None or spx_w.empty:
            return None
        hist = spx_w.loc[: pd.Timestamp(as_of)]
        row = hist.iloc[-1]
        prior = hist.iloc[-2] if len(hist) >= 2 else None
        return {
            "above": bool(row["above_50wma"]),
            "was_below_prior_week": prior is not None and not bool(prior["above_50wma"]),
            "weekly_gain_pct": round(float(row["weekly_ret_pct"]), 2),
            "pct_vs_wma": round((float(row["close"]) / float(row["wma50"]) - 1.0) * 100.0, 2),
        }
    except Exception:
        return None


def build_combo_leg_table(
    as_of: str,
    readings: dict[str, dict[str, Any]],
    statuses: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """One row per combo A-G with every leg's value vs gate and the leg count."""
    cfg = load_config().get("named_combos", {})
    statuses = statuses or {}
    rows: list[dict[str, Any]] = []

    # A: 2 of 4 at RARE or EXTREME tier
    a = cfg.get("A", {})
    a_legs = [
        _leg(v, readings.get(v, {}).get("signal_tier") or "NORMAL", "tier RARE or EXTREME",
             _is_rare_or_extreme(readings.get(v)))
        for v in a.get("vars", ["NFCI", "HY", "WALCL", "CNH"])
    ]
    rows.append(("A", a_legs, int(a.get("min_of_four", 2))))

    # B: all three
    b = cfg.get("B", {})
    vix, vix_p = _raw(readings, "VIX"), _pct(readings, "VIX")
    hy_raw = _raw(readings, "HY")
    hy_bps = round(_hy_oas_bps(hy_raw), 0) if hy_raw is not None else None
    hy_p = _pct(readings, "HY")
    cftc_p = _pct(readings, "CFTC")
    vix_min, hy_min, cftc_max = b.get("vix_min", 25), b.get("hy_bps_min", 400), b.get("cftc_max_pctile", 15)
    ok, gap = _ge(vix, vix_min)
    b_legs = [
        _leg("VIX", vix, f">= {vix_min} AND >= 80th pctile", ok and (vix_p or 0) >= 80, gap),
    ]
    ok, gap = _ge(hy_bps, hy_min)
    b_legs.append(_leg("HY", hy_bps, f">= {hy_min}bps AND >= 80th pctile", ok and (hy_p or 0) >= 80, gap, "bps"))
    ok, gap = _le(cftc_p, cftc_max)
    b_cftc_leg = _leg("CFTC FM pctile", cftc_p, f"<= {cftc_max}th", ok, gap, "pctile pts")
    if str(b.get("cftc_mode", "gate")) == "flag":
        # Rohit 13 Dec point 2: live B without CFTC; CFTC <= 15th is a side flag.
        rows.append(("B", b_legs, 2, {**b_cftc_leg, "leg": "CFTC FM pctile (side flag: B with CFTC also met)"}))
    else:
        b_legs.append(b_cftc_leg)
        rows.append(("B", b_legs, 3))

    # C: all three (WALCL flat or shrinking)
    c = cfg.get("C", {})
    wti, cpi, walcl = _raw(readings, "WTI"), _raw(readings, "CPI"), _raw(readings, "WALCL")
    c_legs = []
    ok, gap = _ge(wti, c.get("wti_4wk_min", 10.0))
    c_legs.append(_leg("WTI 28-day change", wti, f">= +{c.get('wti_4wk_min', 10.0)}%", ok, gap, "%"))
    ok, gap = _ge(cpi, c.get("cpi_surprise_min", 0.2))
    c_legs.append(_leg("CPI surprise", cpi, f">= +{c.get('cpi_surprise_min', 0.2)}pp", ok, gap, "pp"))
    ok, gap = _lt(walcl, c.get("walcl_4wk_max", 0.8))
    c_legs.append(_leg("WALCL 4-week change", walcl, "< +0.8% (flat or shrinking)", ok, gap, "%"))
    rows.append(("C", c_legs, 3))

    # D: 2 of 3
    d = cfg.get("D", {})
    vxts = _raw(readings, "VXTS")
    d_legs = []
    ok, gap = _ge(vxts, d.get("vxts_min", 1.18))
    d_legs.append(_leg("VXTS", vxts, f">= {d.get('vxts_min', 1.18)}", ok, gap))
    ok, gap = _le(vix, d.get("vix_max", 15))
    d_legs.append(_leg("VIX", vix, f"<= {d.get('vix_max', 15)}", ok, gap))
    ok, gap = _ge(cftc_p, d.get("cftc_min_pctile", 95))
    d_legs.append(_leg("CFTC FM pctile", cftc_p, f">= {d.get('cftc_min_pctile', 95)}th", ok, gap, "pctile pts"))
    d_row = ("D", d_legs, int(d.get("min_of_three", 2)))
    if d.get("require_near_high"):
        near = spx_near_52w_high(as_of, float(d.get("near_high_pct", 2.0)), int(d.get("near_high_sessions", 252)))
        d_row = ("D", d_legs, int(d.get("min_of_three", 2)),
                 _leg("SPX within 2% of 52-week high (required filter)", near, "required", bool(near)))
    rows.append(d_row)

    # D-confirmed: 3 of 3 (Rohit 30 Nov decision 4)
    dc = cfg.get("D_CONF", {})
    if dc:
        dc_legs = []
        ok, gap = _ge(vxts, dc.get("vxts_min", 1.10))
        dc_legs.append(_leg("VXTS", vxts, f">= {dc.get('vxts_min', 1.10)}", ok, gap))
        ok, gap = _le(vix, dc.get("vix_max", 18))
        dc_legs.append(_leg("VIX", vix, f"<= {dc.get('vix_max', 18)}", ok, gap))
        ok, gap = _ge(cftc_p, dc.get("cftc_min_pctile", 95))
        dc_legs.append(_leg("CFTC FM pctile", cftc_p, f">= {dc.get('cftc_min_pctile', 95)}th", ok, gap, "pctile pts"))
        rows.append(("D_CONF", dc_legs, int(dc.get("min_of_three", 3))))

    # E: 3 of 3
    e = cfg.get("E", {})
    cape, nfci = _raw(readings, "CAPE"), _raw(readings, "NFCI")
    e_legs = []
    ok, gap = _ge(cape, e.get("cape_min", 32))
    e_legs.append(_leg("CAPE", cape, f">= {e.get('cape_min', 32)}", ok, gap))
    if str(e.get("nfci_leg", "not_tight")) == "level":
        ok, gap = _le(nfci, e.get("nfci_easy_max", -0.15))
        e_legs.append(_leg("NFCI", nfci, f"<= {e.get('nfci_easy_max', -0.15)}", ok, gap))
    else:
        tight = nfci_reading_is_tight(readings.get("NFCI"))
        e_legs.append(_leg("NFCI not tight", nfci, "not TIGHT RARE+ (pctile < 85th AND 4-wk change < +0.075)",
                           readings.get("NFCI") is not None and not tight))
    ok, gap = _ge(cftc_p, e.get("cftc_min_pctile", 85))
    cftc_leg = _leg("CFTC FM pctile", cftc_p, f">= {e.get('cftc_min_pctile', 85)}th", ok, gap, "pctile pts")
    if str(e.get("cftc_mode", "gate")) == "flag":
        # R2 test 5: CFTC is a side flag on E, not a gate.
        rows.append(("E", e_legs, 2, {**cftc_leg, "leg": "CFTC FM pctile (side flag: Fast Money least short in 3 years)"}))
    else:
        e_legs.append(cftc_leg)
        rows.append(("E", e_legs, int(e.get("min_of_three", 3))))

    # F: reclaim (Rohit 15 Oct 5e): first weekly close back above the 50WMA after >=1 weekly close
    # below it, weekly gain >= +3%, CFTC <= 50th.
    f = cfg.get("F", {})
    st = _spx_weekly_state(as_of) or {}
    gain_min = f.get("spx_50wma_reclaim_weekly_pct", 3.0)
    f_legs = [
        _leg("SPX weekly close back above 50WMA after a prior weekly close below",
             "reclaim week" if st.get("above") and st.get("was_below_prior_week")
             else ("above, no reclaim this week" if st.get("above") else "below 50WMA"),
             "close above 50WMA AND prior week closed below",
             bool(st.get("above") and st.get("was_below_prior_week"))),
    ]
    ok, gap = _ge(st.get("weekly_gain_pct"), gain_min)
    f_legs.append(_leg("SPX weekly gain", st.get("weekly_gain_pct"), f">= +{gain_min}%", ok, gap, "%"))
    ok, gap = _le(cftc_p, f.get("cftc_max_pctile", 50))
    f_legs.append(_leg("CFTC FM pctile", cftc_p, f"<= {f.get('cftc_max_pctile', 50)}th", ok, gap, "pctile pts"))
    rows.append(("F", f_legs, 3))

    # G1 / G2: all three (Rohit 30 Nov decision 5)
    for variant in ("G1", "G2"):
        g = cfg.get(variant, {})
        if not g:
            continue
        weeks = int(g.get("hy_change_weeks", 4 if variant == "G1" else 13))
        try:
            hy_chg = _hy_4wk_change_bps(as_of, variant) if weeks == 4 else _hy_change_bps(as_of, weeks * 7, variant)
        except Exception:
            hy_chg = None
        g_legs = []
        ok, gap = _lt(vxts, g.get("vxts_max", 1.0))
        g_legs.append(_leg("VXTS", vxts, f"< {g.get('vxts_max', 1.0)}", ok, gap))
        ok, gap = _ge(hy_chg, g.get("hy_widen_bps", 30))
        g_legs.append(_leg(f"HY {weeks}-week widening", None if hy_chg is None else round(hy_chg, 1),
                           f">= +{g.get('hy_widen_bps', 30)}bps", ok, gap, "bps"))
        ok, gap = _le(vix, g.get("vix_max", 20))
        g_legs.append(_leg("VIX", vix, f"<= {g.get('vix_max', 20)}", ok, gap))
        rows.append((variant, g_legs, 3))

    out = []
    for row in rows:
        combo, legs, required = row[0], row[1], row[2]
        extra = row[3] if len(row) > 3 else None
        met = sum(1 for leg in legs if leg["met"])
        unmet = [leg for leg in legs if not leg["met"] and leg["distance_to_gate"] is not None]
        nearest = min(unmet, key=lambda leg: leg["distance_to_gate"]) if unmet else None
        out.append(
            {
                "combo": combo,
                "status": statuses.get(combo, "INACTIVE"),
                "direction": DIRECTION[combo],
                "legs_met": met,
                "legs_required": required,
                "legs_total": len(legs),
                "legs": legs,
                "nearest_unmet_leg": (
                    {"leg": nearest["leg"], "value": nearest["value"], "gate": nearest["gate"],
                     "distance_to_gate": nearest["distance_to_gate"], "unit": nearest["unit"]}
                    if nearest else None
                ),
                **({"filter" if "filter" in extra["leg"] else "side_flag": extra} if extra else {}),
            }
        )
    return out


# ---------------------------------------------------------------------------------------------
# Flip conditions (Rohit 15 Oct 5e). Built in code so the model cannot invent durations, put a
# bullish combo under bearish flips, or say a NEUTRAL posture would "strengthen".
# ---------------------------------------------------------------------------------------------
_BULLISH = {"B", "F"}
_BEARISH = {"C", "D", "D_CONF", "E"}
_NAMES = {"A": "Liquidity", "B": "Capitulation", "C": "Stagflation/Energy Shock", "D": "Complacency (dip warning)",
          "E": "Valuation Extreme", "F": "Recovery", "G": "Hidden Stress",
          "D_CONF": "Complacency (dip warning) – confirmed", "G1": "Fast credit jump", "G2": "Slow credit deterioration"}


def posture_side(posture: str | None) -> str:
    """BULLISH / BEARISH / NEUTRAL from the tactical part of the posture code."""
    text = str(posture or "").upper().replace(" ", "_")
    tactical = text.split("STRATEGIC")[0]
    if any(k in tactical for k in ("BRAVE", "EASY")):
        return "BULLISH"
    if any(k in tactical for k in ("FEARFUL", "TIGHT")):
        return "BEARISH"
    return "NEUTRAL"


def _flip_item(row: dict[str, Any], side: str, note: str = "") -> dict[str, Any]:
    unmet = [
        {"leg": l["leg"], "value": l["value"], "gate": l["gate"],
         "distance_to_gate": l["distance_to_gate"], "unit": l["unit"]}
        for l in row["legs"] if not l["met"]
    ]
    return {
        "combo": row["combo"],
        "name": _NAMES[row["combo"]],
        "would_push": side,
        "legs_met": row["legs_met"],
        "legs_required": row["legs_required"],
        "legs_still_needed": max(0, row["legs_required"] - row["legs_met"]),
        "unmet_legs": unmet,
        "note": note,
    }


def build_flip_conditions(
    leg_table: list[dict[str, Any]],
    posture: str | None,
    a_vote: str | None = None,
) -> dict[str, Any]:
    """Code-built flip list. NEUTRAL has no ``strengthen`` list; A is two-way.

    ``flip`` = combos that would move the posture to the other side (or off NEUTRAL);
    ``strengthen`` = same-side combos not yet active (only for BULLISH / BEARISH).
    """
    side = posture_side(posture)
    by = {r["combo"]: r for r in leg_table}
    from src.macro_intelligence.engine.dominant import no_posture_set

    blocked = no_posture_set()  # no edge shown yet: cannot flip or strengthen the posture
    bearish, bullish = _BEARISH - blocked, _BULLISH - blocked
    a_bearish = "A_FEARFUL" not in blocked
    inactive = lambda c: by.get(c, {}).get("status") not in ("ACTIVE", "PARTIAL", "CONFIRMED", "CONFIRMED_3_OF_3")  # noqa: E731
    a_note = ("A fires on 2 of 4 variables at RARE or EXTREME; the side is set by the leg vote "
              f"(current vote: {a_vote or 'n/a'}). Easy money pushes bullish, "
              + ("tight money pushes bearish." if a_bearish else "tight money is on screen only and does not move the posture."))

    def items(combos: set[str], push: str, with_a: bool) -> list[dict[str, Any]]:
        out = [_flip_item(by[c], push) for c in sorted(combos) if c in by and inactive(c)]
        if with_a and "A" in by and inactive("A"):
            out.append(_flip_item(by["A"], push, a_note))
        out.sort(key=lambda i: (i["legs_still_needed"], min([u["distance_to_gate"] or 1e9 for u in i["unmet_legs"]] or [0])))
        return out

    flip: list[dict[str, Any]] = []
    strengthen: list[dict[str, Any]] = []
    if side == "BULLISH":
        flip = items(bearish, "BEARISH", a_bearish)
        strengthen = items(bullish, "BULLISH", True)
    elif side == "BEARISH":
        flip = items(bullish, "BULLISH", True)
        strengthen = items(bearish, "BEARISH", a_bearish)
    else:
        flip = items(bullish, "BULLISH", True) + items(bearish, "BEARISH", False)
    g = by.get("G2") or by.get("G")
    gk = "G2" if by.get("G2") else "G"
    warning = _flip_item(g, "WARNING") if g and inactive(gk) else None
    out: dict[str, Any] = {"posture_side": side, "flip": flip, "timing_warning_G": warning,
                           "rules": ["No duration rules except C's 4-Friday cancel and F's 26-week window.",
                                     "B is bullish. A is two-way. G is a timing warning, not a directional flip."]}
    if side != "NEUTRAL":
        out["strengthen"] = strengthen
    return out

"""Percentile rank engine with variable-specific history windows."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.macro_intelligence.models import SignalTier


def _window_slice(series: pd.Series, var_cfg: dict[str, Any], as_of: pd.Timestamp) -> pd.Series:
    hist = series.loc[:as_of].dropna()
    window = var_cfg.get("pctile_window", "rolling_3y")
    start = var_cfg.get("pctile_start")
    if start:
        hist = hist[hist.index >= pd.Timestamp(start)]
    if window == "rolling_3y":
        cutoff = as_of - pd.DateOffset(years=3)
        hist = hist[hist.index >= cutoff]
    return hist


def percentile_rank(value: float, history: pd.Series) -> float | None:
    """True percentile rank: share of history at or below ``value`` (0–100).

    This is **not** min–max range scaling ``(value - min) / (max - min) * 100``.
    Outliers in the window affect rank only through their count, not by compressing
    the scale between min and max.
    """
    if history.empty or np.isnan(value):
        return None
    arr = history.values.astype(float)
    return float((arr <= value).sum() / len(arr) * 100)


def compute_unconditional_pctile(
    series: pd.Series,
    var_cfg: dict[str, Any],
    as_of: pd.Timestamp,
) -> float | None:
    """Full-history percentile for combo detection (Layer 1)."""
    hist = series.loc[:as_of].dropna()
    start = var_cfg.get("pctile_start")
    if start:
        hist = hist[hist.index >= pd.Timestamp(start)]
    window = var_cfg.get("pctile_window", "rolling_3y")
    if window == "rolling_3y":
        cutoff = as_of - pd.DateOffset(years=3)
        hist = hist[hist.index >= cutoff]
    if hist.empty:
        return None
    val = float(hist.iloc[-1])
    return percentile_rank(val, hist)


def compute_sd_stats(
    series: pd.Series,
    as_of: pd.Timestamp,
    years: int = 3,
) -> dict[str, float] | None:
    """Rolling ``years``-year mean, sample SD and z-score of the latest value (Rohit 15 Oct 4.4).

    Used for the HY "+1.0 / +2.0 SD (3y)" gate, which is an OR leg beside the absolute bps gate.
    """
    hist = series.loc[:as_of].dropna()
    hist = hist[hist.index >= as_of - pd.DateOffset(years=years)]
    if len(hist) < 30:
        return None
    sd = float(hist.std())
    if not sd or np.isnan(sd):
        return None
    mean = float(hist.mean())
    last = float(hist.iloc[-1])
    return {"mean": mean, "sd": sd, "z": (last - mean) / sd}


def compute_regime_pctile(
    series: pd.Series,
    var_cfg: dict[str, Any],
    as_of: pd.Timestamp,
    fed_cycle: str | None,
) -> tuple[float | None, bool]:
    """Fed-cycle-conditioned percentile; fallback if < min regime days."""
    from src.macro_intelligence.config import load_config

    hist = series.loc[:as_of].dropna()
    if hist.empty or not fed_cycle:
        return compute_unconditional_pctile(series, var_cfg, as_of), True
    from src.macro_intelligence.engine.fed_cycle import fed_cycle_dates_matching

    regime_dates = fed_cycle_dates_matching(fed_cycle)
    if len(regime_dates) < 10:
        with __import__(
            "src.macro_intelligence.db.connection", fromlist=["get_connection"]
        ).get_connection() as conn:
            rows = conn.execute(
                """
                SELECT date FROM macro_regime_log
                WHERE json_extract(regime_json, '$.fed_cycle') = ?
                """,
                (fed_cycle,),
            ).fetchall()
        regime_dates = {pd.Timestamp(r["date"]) for r in rows}
    if len(regime_dates) < load_config().get("regime", {}).get("min_regime_days_for_pctile", 50):
        return compute_unconditional_pctile(series, var_cfg, as_of), True
    regime_hist = hist[hist.index.isin(regime_dates)]
    if len(regime_hist) < 10:
        return compute_unconditional_pctile(series, var_cfg, as_of), True
    val = float(hist.iloc[-1])
    return percentile_rank(val, regime_hist), False


def compute_pctile_for_series(
    series: pd.Series,
    var_cfg: dict[str, Any],
    as_of: pd.Timestamp,
) -> float | None:
    """Backward-compatible: unconditional for combo detection."""
    return compute_unconditional_pctile(series, var_cfg, as_of)


def combo_pctile_from_reading(reading: dict[str, Any] | None) -> float | None:
    if not reading:
        return None
    return reading.get("unconditional_pctile") or reading.get("pctile_rank_3yr")


def tier_basis(var_id: str, var_cfg: dict[str, Any]) -> str | None:
    """Which measure drives the tier, in words, built from the live CONFIG gates.

    Rohit 15 Oct 5c.2: VXTS shows RARE at the 38th percentile and WTI RARE at the 22nd because
    their tiers come from absolute gates; the percentile is context only. Shown next to the tier
    on the page and in the brief so the two measures are never read as contradicting each other.
    """
    r, e = var_cfg.get("rare", {}), var_cfg.get("extreme", {})
    if var_id == "VXTS":
        return (f"absolute gate (ratio): RARE ≥{r.get('high_ratio', 1.10):g} or ≤{r.get('low_ratio', 0.95):g}, "
                f"EXTREME ≥{e.get('high_ratio', 1.20):g} or ≤{e.get('low_ratio', 0.85):g}; percentile is context only")
    if var_id in ("WTI", "CNH", "GSR"):
        return (f"absolute gate (4-week change): RARE ≥{r.get('pct_4wk'):g}%, EXTREME ≥{e.get('pct_4wk'):g}% "
                f"either way; percentile is context only")
    if var_id == "WALCL":
        return (f"absolute gate (4-week change): RARE ≥{r.get('mom_pct'):g}%, EXTREME ≥{e.get('mom_pct'):g}% "
                f"either way; percentile is context only")
    if var_id == "CPI":
        return (f"absolute gate (surprise): RARE ≥{r.get('surprise_pp'):g}pp, EXTREME ≥{e.get('surprise_pp'):g}pp; "
                f"percentile is context only")
    if var_id == "CAPE":
        return (f"absolute gate (level): RARE ≥{r.get('high_level'):g}x or ≤{r.get('low_level'):g}x, "
                f"EXTREME ≥{e.get('high_level'):g}x or ≤{e.get('low_level'):g}x; percentile is context only")
    if var_id == "CURVE":
        return (f"absolute gate: RARE spread ≤{r.get('spread_bps'):g}bps or 4-week change ≥{r.get('steepen_4wk_bps'):g}bps, "
                f"EXTREME ≤{e.get('spread_bps'):g}bps or ≥{e.get('steepen_4wk_bps'):g}bps; percentile is context only")
    if var_id == "HY":
        return (f"absolute gate OR SD: RARE >{r.get('abs_bps'):g}bps or >+{r.get('sd_3y'):g} SD (3y), "
                f"EXTREME >{e.get('abs_bps'):g}bps or >+{e.get('sd_3y'):g} SD; percentile is context only")
    if var_id == "VIX":
        return (f"absolute level AND percentile: RARE ≥{r.get('abs_level'):g} and ≥{r.get('high_pctile'):g}th pctile, "
                f"EXTREME ≥{e.get('abs_level'):g} and ≥{e.get('high_pctile'):g}th; or a one-day spike")
    if var_id == "NFCI":
        return (f"full-history percentile since 1973, plus 4-week speed on the tight side: "
                f"TIGHT RARE ≥{r.get('high_pctile', 85):g}th or 4-wk change ≥+{r.get('tight_4wk_change', 0.075):g}, "
                f"EXTREME ≥{e.get('high_pctile', 95):g}th or ≥+{e.get('tight_4wk_change', 0.15):g}; "
                f"EASY RARE ≤{r.get('low_pctile', 15):g}th, EXTREME ≤{e.get('low_pctile', 5):g}th (display only, not validated)")
    if var_id == "USD":
        return (f"full-history percentile since 2006: RARE ≤{r.get('low_pctile', 15):g}th or ≥{r.get('high_pctile', 85):g}th, "
                f"EXTREME ≤{e.get('low_pctile', 5):g}th or ≥{e.get('high_pctile', 95):g}th; display only, not in any combo")
    if var_id == "CFTC":
        return (f"percentile: RARE ≤{r.get('low_pctile'):g}th or ≥{r.get('high_pctile'):g}th, "
                f"EXTREME ≤{e.get('low_pctile'):g}th or ≥{e.get('high_pctile'):g}th (rolling 3y)")
    return None


def nfci_tier(
    var_cfg: dict[str, Any], pctile: float | None, change_4wk: float | None
) -> tuple[SignalTier, str | None]:
    """NFCI tier (Rohit 30 Nov decision 1; file 09 section 4).

    TIGHT = full pctile >= high OR 4-week change >= +x (speed); EASY = full pctile <= low (level only).
    Compared on unrounded values. Returns direction "UP" for TIGHT, "DOWN" for EASY.
    """
    r, e = var_cfg.get("rare", {}) or {}, var_cfg.get("extreme", {}) or {}
    d4 = None if change_4wk is None or change_4wk != change_4wk else float(change_4wk)
    p = None if pctile is None or pctile != pctile else float(pctile)

    def tight(cfg: dict[str, Any], hi: float, chg: float) -> bool:
        return (p is not None and p >= float(cfg.get("high_pctile", hi))) or (
            d4 is not None and d4 >= float(cfg.get("tight_4wk_change", chg))
        )

    if tight(e, 95, 0.15):
        return SignalTier.EXTREME, "UP"
    if tight(r, 85, 0.075):
        return SignalTier.RARE, "UP"
    if p is not None and p <= float(e.get("low_pctile", 5)):
        return SignalTier.EXTREME, "DOWN"
    if p is not None and p <= float(r.get("low_pctile", 15)):
        return SignalTier.RARE, "DOWN"
    return SignalTier.NORMAL, None


def nfci_is_tight(var_cfg: dict[str, Any], pctile: float | None, change_4wk: float | None) -> bool:
    """True when NFCI is TIGHT RARE or TIGHT EXTREME (E's leg is "NFCI not tight")."""
    tier, direction = nfci_tier(var_cfg, pctile, change_4wk)
    return tier in (SignalTier.RARE, SignalTier.EXTREME) and direction == "UP"


_DIRECTION_LABELS = {
    # Rohit 30 Nov check 1: UP/DOWN read like a market call. Labels describe the reading only.
    "VXTS": {"UP": "STEEP", "DOWN": "INVERTED"},
    "NFCI": {"UP": "TIGHT", "DOWN": "EASY"},
    "CURVE": {"UP": "STEEP", "DOWN": "INVERTED"},
}


def direction_label(var_id: str, direction: str | None) -> str | None:
    """HIGH/LOW wording for a tier direction (VXTS STEEP/INVERTED, NFCI TIGHT/EASY); never UP/DOWN."""
    if not direction:
        return None
    d = str(direction).upper()
    special = _DIRECTION_LABELS.get(str(var_id).upper(), {})
    if d in special:
        return special[d]
    return {"UP": "HIGH", "DOWN": "LOW"}.get(d, d)


def distance_to_next_gate(
    var_id: str, var_cfg: dict[str, Any], raw: float | None, pctile: float | None,
    tier: str | None, meta: dict[str, Any] | None = None,
) -> str | None:
    """How far a RARE variable is from its EXTREME gate, in the gate's own unit (macro_tasks 5g.1).

    Rohit 15 Oct: flag RARE/EXTREME, and call out a RARE variable that sits close to EXTREME
    (GSR 7.93% vs 8%, VXTS 1.18 between 1.10 and 1.20). EXTREME rows return "top tier".
    """
    if raw is None or str(tier or "").upper() not in ("RARE", "EXTREME"):
        return None
    if str(tier).upper() == "EXTREME":
        return "already at EXTREME (top tier)"
    meta = meta or {}
    e = var_cfg.get("extreme", {})
    v = float(raw)
    try:
        if var_id == "VXTS":
            gate = e.get("high_ratio", 1.20) if v > 1 else e.get("low_ratio", 0.85)
            return f"{abs(gate - v):.3f} from the EXTREME ratio {gate:g}"
        if var_id in ("WTI", "CNH", "GSR"):
            gate = float(e.get("pct_4wk"))
            return f"{gate - abs(v):.2f} pts from the EXTREME {gate:g}% 4-week move"
        if var_id == "WALCL":
            gate = float(e.get("mom_pct"))
            return f"{gate - abs(v):.2f} pts from the EXTREME {gate:g}% 4-week move"
        if var_id == "CAPE":
            gate = e.get("high_level", 32) if v > 20 else e.get("low_level", 12)
            return f"{abs(gate - v):.2f}x from the EXTREME {gate:g}x level"
        if var_id == "HY":
            bps = v * 100 if v < 50 else v
            z = meta.get("sd_3y_z")
            parts = [f"{e.get('abs_bps', 500) - bps:.0f}bps from {e.get('abs_bps', 500):g}bps"]
            if z is not None:
                parts.append(f"{e.get('sd_3y', 2.0) - float(z):.2f} SD from +{e.get('sd_3y', 2.0):g} SD")
            return "EXTREME at " + " or ".join(parts)
        if var_id == "CURVE":
            return f"{v - e.get('spread_bps', -80):.0f}bps above the EXTREME {e.get('spread_bps', -80):g}bps spread" if v < 0 else (
                f"4-week change needs {e.get('steepen_4wk_bps', 40):g}bps for EXTREME")
        if var_id == "CPI":
            return f"{float(e.get('surprise_pp', 0.4)) - abs(v):.2f}pp from the EXTREME {e.get('surprise_pp', 0.4):g}pp surprise"
        if var_id == "VIX":
            return f"{e.get('abs_level', 35) - v:.1f} pts from VIX {e.get('abs_level', 35):g} (and the 95th pctile)"
        if pctile is not None and var_id in ("CFTC", "NFCI"):
            gate = 95 if pctile >= 50 else 5
            return f"{abs(gate - pctile):.1f} pctile pts from the EXTREME {gate}th"
    except (TypeError, ValueError):
        return None
    return None


def evaluate_variable_tier(
    var_id: str,
    var_cfg: dict[str, Any],
    raw: float,
    pctile: float | None,
    meta: dict[str, Any] | None = None,
) -> tuple[SignalTier, str | None]:
    meta = meta or {}
    rare = var_cfg.get("rare", {})
    extreme = var_cfg.get("extreme", {})
    paradigm = var_cfg.get("paradigm", "ROC")
    direction: str | None = None

    def _tier_from_pctile(p: float | None, low: float, high: float) -> SignalTier | None:
        if p is None:
            return None
        if p >= high:
            return SignalTier.EXTREME
        if p <= low:
            return SignalTier.EXTREME
        if p >= 80 or p <= 20:
            return SignalTier.RARE
        return None

    if var_id == "VIX":
        # The higher band of the two rules wins. Checking the level first made 5 Nov 2026 (+44% on the
        # day) EXTREME at 23.89 but only RARE once VIX passed 25.
        if raw >= extreme.get("abs_level", 35) and pctile and pctile >= extreme.get("high_pctile", 95):
            return SignalTier.EXTREME, "UP"
        # T-03 fix (2026-06-06 audit): escalate on single-day spike magnitude alone, regardless
        # of absolute level/percentile — e.g. a 40% one-day jump (15.40 -> 21.51) is historically
        # significant stress even though 21.51 sits below the RARE abs_level (25.0).
        day_chg = meta.get("single_day_pct_change")
        if day_chg is not None:
            if day_chg >= extreme.get("single_day_pct_change", 0.40):
                return SignalTier.EXTREME, "UP"
            if day_chg >= rare.get("single_day_pct_change", 0.25):
                return SignalTier.RARE, "UP"
        if raw >= rare.get("abs_level", 25) and pctile and pctile >= rare.get("high_pctile", 80):
            return SignalTier.RARE, "UP"
        return SignalTier.NORMAL, None

    if var_id == "HY":
        # FRED BAMLH0A0HYM2 is stored in percent (3.16 = 316bps); the gates are in bps.
        # Comparing the raw percent to 400/500 made the bps leg unreachable (Rohit 15 Oct 4.4).
        # Spec: RARE = >400bps OR >+1.0 SD (3y); EXTREME = >500bps OR >+2.0 SD (3y).
        bps = raw * 100.0 if raw < 50 else raw
        z = meta.get("sd_3y_z")
        if bps >= extreme.get("abs_bps", 500) or (z is not None and z >= extreme.get("sd_3y", 2.0)):
            return SignalTier.EXTREME, "UP"
        if bps >= rare.get("abs_bps", 400) or (z is not None and z >= rare.get("sd_3y", 1.0)):
            return SignalTier.RARE, "UP"
        return SignalTier.NORMAL, None

    if var_id == "VXTS":
        if raw >= extreme.get("high_ratio", 1.20) or raw <= extreme.get("low_ratio", 0.85):
            return SignalTier.EXTREME, "UP" if raw > 1 else "DOWN"
        if raw >= rare.get("high_ratio", 1.10) or raw <= rare.get("low_ratio", 0.95):
            return SignalTier.RARE, "UP" if raw > 1 else "DOWN"
        return SignalTier.NORMAL, None

    if var_id == "CAPE":
        if raw >= extreme.get("high_level", 32):
            return SignalTier.EXTREME, "UP"
        if raw <= extreme.get("low_level", 12):
            return SignalTier.EXTREME, "DOWN"
        if raw >= rare.get("high_level", 28):
            return SignalTier.RARE, "UP"
        if raw <= rare.get("low_level", 16):
            return SignalTier.RARE, "DOWN"
        return SignalTier.NORMAL, None

    if var_id == "CURVE":
        # pull_all passes the key as steepen_4wk_bps; this used to read "steepen_4wk" (always 0).
        steep = meta.get("steepen_4wk_bps")
        if steep is None:
            steep = meta.get("steepen_4wk", 0)
        steep = 0.0 if steep is None or steep != steep else float(steep)
        spread = raw
        if spread <= extreme.get("spread_bps", -80) or steep >= extreme.get("steepen_4wk_bps", 40):
            return SignalTier.EXTREME, "DOWN" if spread < 0 else "UP"
        if spread <= rare.get("spread_bps", -30) or steep >= rare.get("steepen_4wk_bps", 15):
            return SignalTier.RARE, "DOWN" if spread < 0 else "UP"
        return SignalTier.NORMAL, None

    if var_id == "CFTC":
        if pctile is not None:
            if pctile <= extreme.get("low_pctile", 5) or pctile >= extreme.get("high_pctile", 95):
                return SignalTier.EXTREME, "DOWN" if pctile <= 50 else "UP"
            if pctile <= rare.get("low_pctile", 15) or pctile >= rare.get("high_pctile", 85):
                return SignalTier.RARE, "DOWN" if pctile <= 50 else "UP"
        return SignalTier.NORMAL, None

    if var_id == "USD":
        # Rohit 17 Dec item 8: <=5th EXTREME LOW, <=15th RARE LOW, >=85th RARE HIGH, >=95th EXTREME HIGH.
        if pctile is not None:
            if pctile <= extreme.get("low_pctile", 5) or pctile >= extreme.get("high_pctile", 95):
                return SignalTier.EXTREME, "DOWN" if pctile <= 50 else "UP"
            if pctile <= rare.get("low_pctile", 15) or pctile >= rare.get("high_pctile", 85):
                return SignalTier.RARE, "DOWN" if pctile <= 50 else "UP"
        return SignalTier.NORMAL, None

    if var_id in ("WTI", "CNH", "GSR", "WALCL"):
        thresh_r = rare.get("pct_4wk") or rare.get("mom_pct", 0)
        thresh_e = extreme.get("pct_4wk") or extreme.get("mom_pct", 0)
        if abs(raw) >= thresh_e:
            return SignalTier.EXTREME, "UP" if raw > 0 else "DOWN"
        if abs(raw) >= thresh_r:
            return SignalTier.RARE, "UP" if raw > 0 else "DOWN"
        return SignalTier.NORMAL, None

    if var_id == "NFCI":
        return nfci_tier(var_cfg, pctile, meta.get("change_4wk"))

    if var_id == "CPI":
        if abs(raw) >= extreme.get("surprise_pp", 0.4):
            return SignalTier.EXTREME, "UP" if raw > 0 else "DOWN"
        if abs(raw) >= rare.get("surprise_pp", 0.2):
            return SignalTier.RARE, "UP" if raw > 0 else "DOWN"
        return SignalTier.NORMAL, None

    t = _tier_from_pctile(pctile, 20, 80)
    if t:
        direction = "UP" if pctile and pctile >= 50 else "DOWN"
        return t, direction
    return SignalTier.NORMAL, None

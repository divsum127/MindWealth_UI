"""298-combo detector and named combo A–G rules."""

from __future__ import annotations

import itertools
import json
from datetime import datetime
from typing import Any

import pandas as pd

from src.macro_intelligence.config import load_config
from src.macro_intelligence.data.pull_all import get_readings_as_of, load_all_series
from src.macro_intelligence.data.fred_pull import fetch_fred_series
from src.macro_intelligence.data.yahoo_pull import spx_with_50wma
from src.macro_intelligence.db.connection import get_connection
from src.macro_intelligence.engine.combo_cards import B_CFTC_ALSO_MET
from src.macro_intelligence.engine.evidence_wording import FM_HIGH
from src.macro_intelligence.engine.percentiles import combo_pctile_from_reading, compute_pctile_for_series
from src.macro_intelligence.models import ComboFire, DurationBucket, GateFlag, SignalTier

VAR_IDS = [
    "NFCI", "HY", "WALCL", "CNH", "WTI", "VIX", "VXTS", "CFTC", "CURVE", "CPI", "GSR", "CAPE"
]


def _hy_oas_bps(hy_raw: float | None) -> float:
    """FRED BAMLH0A0HYM2 is in percent (4.0 = 400bps)."""
    if hy_raw is None:
        return 0.0
    val = float(hy_raw)
    return val * 100.0 if val < 50 else val


def _is_rare_or_extreme(reading: dict[str, Any] | None) -> bool:
    """Former PROXY-era gap (audited 2026-07-29, closed 2026-08-02): for HY, pre-2023-07-13
    daily_readings rows used to carry signal_tier='PROXY' unconditionally (the 2026-06 backfill
    never ran the EXTREME/RARE tier classification against the proxy value), so this always
    returned False for HY during the entire proxy era, even on the recalibrated stress spikes.

    Closed 2026-08-02: scripts/backfill_hy_oas_from_wayback.py replaced 6,620 of 6,627 PROXY rows
    with real ICE OAS and computed real NORMAL/RARE/EXTREME tiers for them via
    evaluate_variable_tier(), so this function now correctly evaluates HY's real tier for
    virtually all of 1996-2026 (see docs/ssi_validation/hy_oas_wayback_backfill_2026-08-02.md).
    Combo A's HY leg can now fire on HY alone across nearly all of history -- this retroactively
    changes Combo A historical fire counts wherever HY was the deciding leg during 1997-2023-07-13
    (see the addendum in docs/ssi_validation/hy_proxy_consumer_audit_2026-07-29.md). Only the 7
    disclosed orphan-PROXY dates (bond-market holidays with no free real source) still return
    False for HY specifically -- negligible (~0.1% of the former proxy era).
    """
    if not reading:
        return False
    tier = reading.get("signal_tier", "NORMAL")
    return tier in (SignalTier.RARE.value, SignalTier.EXTREME.value, "RARE", "EXTREME")


def _reading_meta(reading: dict[str, Any] | None) -> dict[str, Any]:
    raw = (reading or {}).get("meta_json")
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        return {}


def nfci_reading_is_tight(nfci_r: dict[str, Any] | None) -> bool:
    """TIGHT RARE+ under the 30 Nov NFCI tiers (full pctile >= 85th OR 4-week change >= +0.075).

    Recomputed from the reading's full-history percentile and stored 4-week change so a row tiered
    under the old 20/80 rule cannot leak through; falls back to the stored tier when neither exists.
    """
    from src.macro_intelligence.engine.percentiles import nfci_is_tight

    if not nfci_r:
        return False
    var_cfg = next((v for v in load_config().get("variables", []) if v.get("id") == "NFCI"), {})
    pct = nfci_r.get("unconditional_pctile")
    if pct is None:
        pct = nfci_r.get("pctile_rank_3yr")
    chg = _reading_meta(nfci_r).get("change_4wk")
    if pct is None and chg is None:
        return str(nfci_r.get("signal_tier") or "").upper() in ("RARE", "EXTREME") and nfci_r.get("direction") == "UP"
    return nfci_is_tight(var_cfg, pct, chg)


def spx_near_52w_high(as_of: str, pct: float = 2.0, sessions: int = 252) -> bool | None:
    """SPX close within ``pct``% of its highest close over the last ``sessions`` sessions (D filter).

    None when no SPX history is available (treated as not met).
    """
    try:
        series = load_all_series()
        spx = series.get("SPX_D")
        if spx is None or len(spx) == 0:
            return None
        hist = spx.loc[: pd.Timestamp(as_of)].dropna()
        if len(hist) < 2:
            return None
        hi = float(hist.tail(int(sessions)).max())
        return float(hist.iloc[-1]) >= hi * (1.0 - float(pct) / 100.0)
    except Exception:
        return None


def evaluate_combo_g_legs(
    variant: str,
    vxts: float | None,
    hy_change_bps: float | None,
    vix: float | None,
    g_cfg: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """G1 / G2 leg rows (value, gate, met). Rohit 30 Nov decision 5; all three required."""
    g_cfg = g_cfg or load_config().get("named_combos", {}).get(variant, {})
    weeks = int(g_cfg.get("hy_change_weeks", 4 if variant == "G1" else 13))
    vxts_max = float(g_cfg.get("vxts_max", 1.0 if variant == "G1" else 1.05))
    hy_min = float(g_cfg.get("hy_widen_bps", 30 if variant == "G1" else 40))
    vix_max = float(g_cfg.get("vix_max", 20))
    return [
        {"leg": "VXTS", "value": None if vxts is None else round(float(vxts), 3),
         "gate": f"< {vxts_max:.2f}", "met": vxts is not None and float(vxts) < vxts_max},
        {"leg": f"HY {weeks}w", "value": None if hy_change_bps is None else round(float(hy_change_bps), 1),
         "gate": f">= +{hy_min:g}bps", "met": hy_change_bps is not None and float(hy_change_bps) >= hy_min,
         "unit": "bps"},
        {"leg": "VIX", "value": None if vix is None else round(float(vix), 2),
         "gate": f"<= {vix_max:g}", "met": vix is not None and float(vix) <= vix_max},
    ]


def evaluate_combo_b_legs(
    readings: dict[str, dict[str, Any]],
    b_cfg: dict[str, Any] | None = None,
) -> tuple[list[str], list[str]]:
    """Return (passed_legs, pending_legs) for Combo B gate."""
    b_cfg = b_cfg or load_config().get("named_combos", {}).get("B", {})
    order = ["VIX", "HY", "CFTC"]
    vix_r, hy_r, cftc_r = readings.get("VIX"), readings.get("HY"), readings.get("CFTC")
    if not (vix_r and hy_r and cftc_r):
        return [], order[:]
    vix_pct = combo_pctile_from_reading(vix_r) or 0
    vix_ok = (vix_r.get("raw_value") or 0) >= b_cfg.get("vix_min", 25) and vix_pct >= 80
    hy_bps = _hy_oas_bps(hy_r.get("raw_value"))
    hy_pct = combo_pctile_from_reading(hy_r) or 0
    hy_ok = hy_bps >= b_cfg.get("hy_bps_min", 400) and hy_pct >= 80
    # Explicit None check: `or 100` turned a genuine 0.0 percentile (most short) into a fail.
    b_cftc_pct = combo_pctile_from_reading(cftc_r)
    cftc_ok = b_cftc_pct is not None and b_cftc_pct <= b_cfg.get("cftc_max_pctile", 15)
    flags = {"VIX": vix_ok, "HY": hy_ok, "CFTC": cftc_ok}
    passed = [v for v in order if flags[v]]
    pending = [v for v in order if not flags[v]]
    return passed, pending


def _b_legs_without_cftc(readings: dict[str, dict[str, Any]], b_cfg: dict[str, Any]) -> list[str]:
    """B's VIX and HY legs alone (cftc_mode flag, when no CFTC reading exists for the date)."""
    stub = dict(readings)
    stub["CFTC"] = {"raw_value": None, "unconditional_pctile": None}
    passed, _ = evaluate_combo_b_legs(stub, b_cfg)
    return [v for v in passed if v != "CFTC"]


def evaluate_combo_d_legs(
    readings: dict[str, dict[str, Any]],
    d_cfg: dict[str, Any] | None = None,
) -> tuple[list[str], list[str]]:
    """Return (passed_legs, pending_legs) for the three Combo D / D-confirmed complacency legs.

    Same three legs for D and D_CONF; only the gates differ (pass ``named_combos.D_CONF``). The
    D "SPX within 2% of its 52-week high" filter is not a leg: see ``spx_near_52w_high``.
    CFTC compares the unrounded percentile (a 94.87 reading is below 95 and fails).
    """
    d_cfg = d_cfg or load_config().get("named_combos", {}).get("D", {})
    order = ["VXTS", "VIX", "CFTC"]
    vxts_r, vix_r, cftc_r = readings.get("VXTS"), readings.get("VIX"), readings.get("CFTC")
    if not (vxts_r and vix_r and cftc_r):
        return [], order[:]
    # VIX leg uses ≤ max (matches threshold-sweep / production-score validation)
    vxts_ok = (vxts_r.get("raw_value") or 0) >= d_cfg.get("vxts_min", 1.18)
    vix_ok = (vix_r.get("raw_value") or 99) <= d_cfg.get("vix_max", 15)
    cftc_ok = (combo_pctile_from_reading(cftc_r) or 0) >= d_cfg.get("cftc_min_pctile", 95)
    flags = {"VXTS": vxts_ok, "VIX": vix_ok, "CFTC": cftc_ok}
    passed = [v for v in order if flags[v]]
    pending = [v for v in order if not flags[v]]
    return passed, pending


def evaluate_combo_e_legs(
    readings: dict[str, dict[str, Any]],
    e_cfg: dict[str, Any] | None = None,
) -> tuple[list[str], list[str]]:
    """Return (passed_legs, pending_legs) for Combo E gate."""
    e_cfg = e_cfg or load_config().get("named_combos", {}).get("E", {})
    order = ["CAPE", "NFCI", "CFTC"]
    cape_r, nfci_r, cftc_r = readings.get("CAPE"), readings.get("NFCI"), readings.get("CFTC")
    if not (cape_r and nfci_r and cftc_r):
        return [], order[:]
    cape_ok = (cape_r.get("raw_value") or 0) >= e_cfg.get("cape_min", 32)
    if str(e_cfg.get("nfci_leg", "not_tight")) == "level":
        nfci_ok = (nfci_r.get("raw_value") or 0) <= e_cfg.get("nfci_easy_max", -0.15)
    else:
        # Rohit 30 Nov decision 1: "NFCI not tight" = not TIGHT RARE+ under the new NFCI tiers.
        nfci_ok = not nfci_reading_is_tight(nfci_r)
    cftc_ok = (combo_pctile_from_reading(cftc_r) or 0) >= e_cfg.get("cftc_min_pctile", 85)
    flags = {"CAPE": cape_ok, "NFCI": nfci_ok, "CFTC": cftc_ok}
    passed = [v for v in order if flags[v]]
    pending = [v for v in order if not flags[v]]
    return passed, pending


def evaluate_combo_f_window(
    *,
    above_50wma: bool,
    entry_gate_passes: bool,
    episode_weeks: int | None,
    max_weeks: int = 26,
) -> dict[str, Any]:
    """Resolve the lifecycle of one Combo F episode.

    ``episode_weeks`` is ``None`` only when no F fire exists after the most recent
    below-50WMA week.  Once an episode exists it may stay active through ``max_weeks``
    but cannot silently re-arm while SPX remains above the average.  A fresh episode
    therefore requires a later below-then-above cycle.
    """
    if not above_50wma:
        return {
            "status": "INVALIDATED",
            "active": False,
            "week": episode_weeks,
        }
    if episode_weeks is not None:
        if episode_weeks <= max_weeks:
            return {"status": "ACTIVE", "active": True, "week": episode_weeks}
        return {"status": "EXPIRED", "active": False, "week": episode_weeks}
    if entry_gate_passes:
        return {"status": "ACTIVE", "active": True, "week": 1}
    return {"status": "INACTIVE", "active": False, "week": None}


def _cftc_pctile_delta(
    as_of: str,
    current_pctile: float | None,
    lookback_weeks: int = 4,
) -> tuple[float | None, float | None]:
    """Return (prior_pctile, delta) from daily_readings CFTC row ~lookback_weeks ago."""
    if current_pctile is None:
        return None, None
    prior_date = (pd.Timestamp(as_of) - pd.Timedelta(weeks=lookback_weeks)).strftime("%Y-%m-%d")
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT unconditional_pctile, pctile_rank_3yr FROM daily_readings
            WHERE var_id = 'CFTC' AND date <= ?
            ORDER BY date DESC LIMIT 1
            """,
            (prior_date,),
        ).fetchone()
    if not row:
        return None, None
    prior = row["unconditional_pctile"] if row["unconditional_pctile"] is not None else row["pctile_rank_3yr"]
    if prior is None:
        return None, None
    prior_f = float(prior)
    return prior_f, float(current_pctile) - prior_f


def _combo_e_escalation(
    as_of: str,
    cftc_r: dict[str, Any] | None,
    e_cfg: dict[str, Any],
) -> dict[str, Any]:
    """Flag when CFTC FM percentile rises enough during an active Combo E episode."""
    if not e_cfg.get("cftc_escalation_alert", True) or not cftc_r:
        return {"escalation_alert": False}
    cur = combo_pctile_from_reading(cftc_r)
    lookback = int(e_cfg.get("cftc_escalation_lookback_weeks", 4))
    min_rise = float(e_cfg.get("cftc_escalation_min_pctile_rise", 5))
    prior, delta = _cftc_pctile_delta(as_of, cur, lookback)
    escalating = delta is not None and delta >= min_rise
    return {
        "escalation_alert": escalating,
        "cftc_pctile": cur,
        "cftc_pctile_prior": prior,
        "cftc_pctile_delta": round(delta, 2) if delta is not None else None,
        "cftc_escalation_lookback_weeks": lookback,
        "cftc_escalation_min_pctile_rise": min_rise,
    }


def _attach_macro_regime(fires: list[ComboFire], macro_regime: dict[str, Any] | None) -> list[ComboFire]:
    if not macro_regime:
        return fires
    for f in fires:
        merged = dict(macro_regime)
        if f.macro_regime:
            merged.update(f.macro_regime)
        f.macro_regime = merged
    return fires


def detect_named_combos(
    as_of: str,
    readings: dict[str, dict[str, Any]] | None = None,
    macro_regime: dict[str, Any] | None = None,
    persist_state: bool = True,
) -> list[ComboFire]:
    """Named combos A-G on ``as_of``.

    ``persist_state`` controls the one side effect: Combo C's live episode state
    (``combo_c_cancel``, a single row). Only the nightly for today may write or read it. A replay
    over past dates must pass False: on 4 Nov a replay activated C on 2024-03-01 and, since a
    replay never runs the 4-Friday cancel check, the live row stayed active and the 5 Nov nightly
    showed C ACTIVE for 140 weeks with no leg met. With False, C fires only on its entry weeks.
    """
    readings = readings or get_readings_as_of(as_of)
    cfg = load_config()
    named = cfg.get("named_combos", {})
    fires: list[ComboFire] = []

    # Combo B — ALL 3 required
    b_cfg = named.get("B", {})
    vix_r = readings.get("VIX")
    hy_r = readings.get("HY")
    cftc_r = readings.get("CFTC")
    b_passed, b_pending = evaluate_combo_b_legs(readings, b_cfg)
    b_flag_mode = str(b_cfg.get("cftc_mode", "gate")) == "flag"
    if b_flag_mode and vix_r and hy_r:
        # Rohit 13 Dec point 2: live B without CFTC = VIX + HY, 2 of 2. CFTC <= 15th is a side flag
        # ("B with CFTC also met" once B itself fires); a missing CFTC reading does not block B.
        b_cftc_flag = "CFTC" in b_passed
        b_passed = [v for v in b_passed if v != "CFTC"]
        if not cftc_r:
            b_passed = [v for v in ("VIX", "HY") if v in _b_legs_without_cftc(readings, b_cfg)]
        b_pending = [v for v in ("VIX", "HY") if v not in b_passed]
        flag_meta = {
            "cftc_mode": "flag",
            "cftc_flag": b_cftc_flag,
            "cftc_flag_text": B_CFTC_ALSO_MET if b_cftc_flag and len(b_passed) == 2 else None,
        }
        if len(b_passed) == 2:
            fires.append(ComboFire(
                date=as_of, runic_combo="B", var_ids=["VIX", "HY"],
                directions=[vix_r.get("direction"), hy_r.get("direction")], status="ACTIVE",
                macro_regime={"confirmed_legs": b_passed, **flag_meta},
            ))
        elif len(b_passed) == 1:
            fires.append(ComboFire(
                date=as_of, runic_combo="B", var_ids=b_passed, directions=[None], status="WATCH",
                macro_regime={"confirmed_legs": b_passed, "pending_legs": b_pending, **flag_meta},
            ))
    b_count = len(b_passed)
    b_fire = not b_flag_mode and b_count == 3
    b_watch = not b_flag_mode and not b_fire and b_count >= 2

    if b_fire:
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="B",
                var_ids=["VIX", "HY", "CFTC"],
                directions=[
                    vix_r.get("direction"),
                    hy_r.get("direction"),
                    cftc_r.get("direction"),
                ],
                status="ACTIVE",
                macro_regime={"confirmed_legs": b_passed},
            )
        )
    elif b_watch:
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="B",
                var_ids=["VIX", "HY", "CFTC"],
                directions=[None, None, None],
                status="WATCH",
                macro_regime={"confirmed_legs": b_passed, "pending_legs": b_pending},
            )
        )

    # Combo F — SPX 50WMA reclaim (v3 validation date 2020-06-08; 26-week active window)
    f_cfg = named.get("F", {})
    series = load_all_series()
    spx_w: pd.DataFrame = series.get("SPX_W")  # type: ignore[assignment]
    cftc_r = readings.get("CFTC")
    max_weeks = int(f_cfg.get("active_weeks", 26))
    if spx_w is not None and not spx_w.empty and cftc_r:
        as_of_ts = pd.Timestamp(as_of)
        row = spx_w.loc[:as_of_ts].iloc[-1]
        above = bool(row["above_50wma"])
        # Rohit 15 Oct 5e (Named Combos v2 F row): F is a RECLAIM, not a level test. The week SPX
        # closes back above the 50WMA after at least one weekly close below it (no minimum depth),
        # with a weekly gain of at least +3%, while CFTC is at or below the 50th percentile.
        # Mid-episode weeks do not re-test the gate; the 26-week window below carries them.
        prior = spx_w.loc[:as_of_ts].iloc[-2] if len(spx_w.loc[:as_of_ts]) >= 2 else None
        was_below_prior_week = prior is not None and not bool(prior["above_50wma"])
        hist_close = spx_w.loc[:as_of_ts, "close"]
        weekly_gain_pct = (
            float(hist_close.iloc[-1] / hist_close.iloc[-2] - 1.0) * 100.0 if len(hist_close) >= 2 else 0.0
        )
        cftc_pct = combo_pctile_from_reading(cftc_r)
        cftc_pct = 50 if cftc_pct is None else cftc_pct  # missing reading stays neutral; 0.0 is real
        entry_gate_passes = (
            above
            and was_below_prior_week
            and weekly_gain_pct >= f_cfg.get("spx_50wma_reclaim_weekly_pct", 3.0)
            and cftc_pct <= f_cfg.get("cftc_max_pctile", 50)
        )
        f_weeks = _combo_f_weeks(as_of)  # None if no prior fire in current above-MA cycle
        decision = evaluate_combo_f_window(
            above_50wma=above,
            entry_gate_passes=entry_gate_passes,
            episode_weeks=f_weeks,
            max_weeks=max_weeks,
        )
        if decision["active"]:
            fw = int(decision["week"])
            ep_start = _combo_f_episode_start(as_of)
            fires.append(
                ComboFire(
                    date=as_of,
                    runic_combo="F",
                    var_ids=["SPX", "CFTC"],
                    directions=["UP", cftc_r.get("direction")],
                    status="ACTIVE",
                    duration_weeks=fw,
                    duration_bucket=_duration_bucket(fw),
                    macro_regime={"episode_start": ep_start} if ep_start else None,
                )
            )

    # Combo C — entry OR persistence (stays active until 4-Friday cancel rule fires)
    c_cfg = named.get("C", {})
    wti_r = readings.get("WTI")
    cpi_r = readings.get("CPI")
    walcl_r = readings.get("WALCL")
    cpi_surprise = (cpi_r.get("raw_value") or 0) if cpi_r else 0
    c_new_entry = bool(
        wti_r
        and (wti_r.get("raw_value") or 0) >= c_cfg.get("wti_4wk_min", 10.0)
        and cpi_r
        and cpi_surprise >= c_cfg.get("cpi_surprise_min", 0.2)
        and walcl_r
        and walcl_r.get("raw_value") is not None
        # Rohit 17 Sep item 1c: WALCL flat (4-week change within +/-0.8%) OR shrinking
        # (below -0.8%). Only balance-sheet growth of +0.8% or more fails the leg.
        and walcl_r["raw_value"] < c_cfg.get("walcl_4wk_max", 0.8)
    )
    if c_new_entry and persist_state:
        _activate_combo_c_episode(as_of)
    # Persist: WTI has dropped below entry threshold but cancel rule hasn't triggered yet
    c_persist = persist_state and not c_new_entry and _combo_c_still_active()
    if c_new_entry or c_persist:
        weeks = _combo_c_weeks(as_of)
        bucket = _duration_bucket(weeks)
        ep_start = _combo_c_episode_start(as_of)
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="C",
                var_ids=["WTI", "CPI", "WALCL"],
                directions=[
                    wti_r.get("direction") if wti_r else None,
                    cpi_r.get("direction") if cpi_r else None,
                    walcl_r.get("direction") if walcl_r else None,
                ],
                status="ACTIVE",
                duration_weeks=weeks,
                duration_bucket=bucket,
                macro_regime={"episode_start": ep_start} if ep_start else None,
            )
        )

    # Combo D — BEST PRODUCTION SCORE 2-of-3; WATCH when 1 leg
    d_cfg = named.get("D", {})
    vxts_r = readings.get("VXTS")
    vix_r = readings.get("VIX")
    cftc_r = readings.get("CFTC")
    d_min = int(d_cfg.get("min_of_three", 2))
    d_passed, d_pending = evaluate_combo_d_legs(readings, d_cfg)
    d_hits = len(d_passed)
    # Rohit 30 Nov decision 4: recommended D also needs SPX within 2% of its 52-week high.
    d_near = None
    if d_cfg.get("require_near_high", False) and d_hits >= d_min:
        d_near = spx_near_52w_high(
            as_of, float(d_cfg.get("near_high_pct", 2.0)), int(d_cfg.get("near_high_sessions", 252))
        )
        if not d_near:
            d_pending = d_pending + ["SPX near 52w high"]
            d_hits = min(d_hits, d_min - 1) if d_min > 1 else 0
    _d_dir = {
        "VXTS": vxts_r.get("direction") if vxts_r else None,
        "VIX": vix_r.get("direction") if vix_r else None,
        "CFTC": cftc_r.get("direction") if cftc_r else None,
    }
    if d_hits >= d_min and vxts_r and vix_r and cftc_r:
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="D",
                var_ids=d_passed,
                directions=[_d_dir[v] for v in d_passed],
                status="ACTIVE",
                macro_regime={"confirmed_legs": d_passed, "pending_legs": d_pending},
            )
        )
    elif len(d_passed) >= 1 and vxts_r and vix_r and cftc_r:
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="D",
                var_ids=d_passed,
                directions=[_d_dir[v] for v in d_passed],
                status="WATCH",
                macro_regime={"confirmed_legs": d_passed, "pending_legs": d_pending,
                              "spx_near_52w_high": d_near},
            )
        )

    # D-confirmed (Rohit 30 Nov decision 4): 3 of 3 at VXTS>=1.10 / CFTC>=95 / VIX<=18. Provisional.
    dc_cfg = named.get("D_CONF") or {}
    if dc_cfg and vxts_r and vix_r and cftc_r:
        dc_passed, dc_pending = evaluate_combo_d_legs(readings, dc_cfg)
        if len(dc_passed) >= int(dc_cfg.get("min_of_three", 3)):
            fires.append(
                ComboFire(
                    date=as_of,
                    runic_combo="D_CONF",
                    var_ids=dc_passed,
                    directions=[_d_dir[v] for v in dc_passed],
                    status="ACTIVE",
                    macro_regime={"confirmed_legs": dc_passed, "pending_legs": dc_pending},
                )
            )
        elif len(dc_passed) >= 2:
            fires.append(
                ComboFire(
                    date=as_of,
                    runic_combo="D_CONF",
                    var_ids=dc_passed,
                    directions=[_d_dir[v] for v in dc_passed],
                    status="WATCH",
                    macro_regime={"confirmed_legs": dc_passed, "pending_legs": dc_pending},
                )
            )

    # Combo E — 3 of 3 (BEST PRODUCTION SCORE); WATCH when partial; ESCALATION when CFTC rises
    e_cfg = named.get("E", {})
    cape_r = readings.get("CAPE")
    nfci_r = readings.get("NFCI")
    cftc_r = readings.get("CFTC")
    e_min = int(e_cfg.get("min_of_three", 3))
    e_passed, e_pending = evaluate_combo_e_legs(readings, e_cfg)
    e_flag_mode = str(e_cfg.get("cftc_mode", "gate")) == "flag"
    e_cftc_flag = "CFTC" in e_passed
    if e_flag_mode:
        # R2 test 5: CFTC >= 85 is a side flag; E = CAPE + NFCI not tight (2 of 2).
        e_passed = [v for v in e_passed if v != "CFTC"]
        e_pending = [v for v in e_pending if v != "CFTC"]
        e_min = 2
    e_hits = len(e_passed)
    if e_flag_mode and e_hits >= e_min and cape_r and nfci_r:
        esc = _combo_e_escalation(as_of, cftc_r, e_cfg) if cftc_r else {"escalation_alert": False}
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="E",
                var_ids=e_passed,
                directions=[None] * len(e_passed),
                status="ESCALATION_ALERT" if esc.get("escalation_alert") else "ACTIVE",
                macro_regime={
                    "confirmed_legs": e_passed,
                    "pending_legs": e_pending,
                    "cftc_flag": e_cftc_flag,
                    "cftc_flag_text": f"{FM_HIGH} (CFTC >= 85th)" if e_cftc_flag else None,
                    "cftc_mode": "flag",
                    **esc,
                },
            )
        )
    elif e_flag_mode and e_hits >= 1 and cape_r and nfci_r:
        fires.append(
            ComboFire(
                date=as_of, runic_combo="E", var_ids=e_passed, directions=[None] * len(e_passed),
                status="WATCH",
                macro_regime={"confirmed_legs": e_passed, "pending_legs": e_pending,
                              "cftc_flag": e_cftc_flag, "cftc_mode": "flag"},
            )
        )
    elif e_flag_mode:
        pass
    elif e_hits >= e_min and cape_r and nfci_r and cftc_r:
        esc = _combo_e_escalation(as_of, cftc_r, e_cfg)
        e_status = "ESCALATION_ALERT" if esc.get("escalation_alert") else "CONFIRMED_3_OF_3"
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="E",
                var_ids=e_passed,
                directions=[None] * len(e_passed),
                status=e_status,
                macro_regime={
                    "confirmed_legs": e_passed,
                    "pending_legs": e_pending,
                    **esc,
                },
            )
        )
    elif e_hits >= 1 and cape_r and nfci_r and cftc_r:
        fires.append(
            ComboFire(
                date=as_of,
                runic_combo="E",
                var_ids=e_passed,
                directions=[None] * len(e_passed),
                status="WATCH",
                macro_regime={"confirmed_legs": e_passed, "pending_legs": e_pending},
            )
        )

    # G1 / G2 (Rohit 30 Nov decision 5) replace the old G. Checked on every nightly run (daily).
    # The lifecycle (ACTIVE/CONFIRMED/FAILED/...) lives in engine/g_lifecycle.py; this only says
    # whether today's close meets all three legs.
    vxts_r = readings.get("VXTS")
    hy_r = readings.get("HY")
    vix_r = readings.get("VIX")
    if vxts_r and hy_r and vix_r:
        for variant in ("G1", "G2"):
            g_cfg = named.get(variant) or {}
            if not g_cfg:
                continue
            weeks = int(g_cfg.get("hy_change_weeks", 4 if variant == "G1" else 13))
            hy_chg = _hy_4wk_change_bps(as_of, variant) if weeks == 4 else _hy_change_bps(as_of, weeks * 7, variant)
            legs = evaluate_combo_g_legs(
                variant, vxts_r.get("raw_value"), hy_chg, vix_r.get("raw_value"), g_cfg
            )
            if all(leg["met"] for leg in legs):
                fires.append(
                    ComboFire(
                        date=as_of,
                        runic_combo=variant,
                        var_ids=["VXTS", "HY", "VIX"],
                        directions=[vxts_r.get("direction"), hy_r.get("direction"), vix_r.get("direction")],
                        status="ACTIVE",
                        macro_regime={"confirmed_legs": ["VXTS", "HY", "VIX"], "legs": legs},
                    )
                )

    # Combo A — 2 of 4 rare+ with EASY_MONEY/TIGHT_MONEY direction vote (CONTESTED if tie)
    a_cfg = named.get("A", {})
    a_vars = a_cfg.get("vars", ["NFCI", "HY", "WALCL", "CNH"])
    rare_legs = [v for v in a_vars if _is_rare_or_extreme(readings.get(v))]
    if len(rare_legs) >= a_cfg.get("min_of_four", 2):
        vote = _combo_a_direction_vote(readings, a_vars)
        if vote == "CONTESTED":
            fires.append(
                ComboFire(
                    date=as_of,
                    runic_combo="A",
                    var_ids=rare_legs,
                    directions=[readings[v].get("direction") for v in rare_legs],
                    status="CONTESTED",
                )
            )
        elif vote in ("EASY_MONEY", "TIGHT_MONEY", "FEARFUL"):
            fires.append(
                ComboFire(
                    date=as_of,
                    runic_combo="A",
                    var_ids=rare_legs,
                    directions=[readings[v].get("direction") for v in rare_legs],
                    status="ACTIVE",
                    macro_regime={"a_vote": vote},
                )
            )

    return _attach_macro_regime(fires, macro_regime)


def _hy_change_bps(as_of: str, days: int, combo: str | None = None) -> float | None:
    """HY OAS change over the last ``days`` calendar days, in bps (G2 uses 13 weeks = 91 days)."""
    try:
        from src.macro_intelligence.data import hy_release

        if hy_release.known_at_close_enabled(combo):
            return hy_release.change_known_at_close(hy_release.stored_by_observation(), as_of, days)
        as_of_ts = pd.Timestamp(as_of)
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT date, raw_value FROM daily_readings WHERE var_id='HY' AND date <= ? "
                "AND date >= ? AND raw_value IS NOT NULL ORDER BY date",
                (as_of_ts.strftime("%Y-%m-%d"), (as_of_ts - pd.Timedelta(days=days + 40)).strftime("%Y-%m-%d")),
            ).fetchall()
        hy = pd.Series({pd.Timestamp(r["date"]): float(r["raw_value"]) for r in rows}).sort_index()
        if len(hy) < 2:
            return None
        cur = float(hy.loc[:as_of_ts].iloc[-1])
        prior_slice = hy.loc[: as_of_ts - pd.Timedelta(days=days)]
        if prior_slice.empty:
            return None
        to_bps = lambda v: v * 100.0 if v < 50 else v  # noqa: E731
        return to_bps(cur) - to_bps(float(prior_slice.iloc[-1]))
    except Exception:
        return None


def _hy_4wk_change_bps(as_of: str, combo: str | None = None) -> float | None:
    """HY OAS change over the last 28 calendar days, in bps (Combo G leg).

    macro_tasks 5f (25 Oct): reads the stored ``daily_readings.HY`` series (real ICE OAS back to 1996
    after the 2 Aug wayback backfill) instead of calling FRED live. The live FRED call only returns
    a rolling 3-year window, so on any older date the leg silently returned None and G could never
    fire historically. Falls back to FRED only if the store has nothing for the date.
    """
    try:
        from src.macro_intelligence.data import hy_release

        if hy_release.known_at_close_enabled(combo):
            return hy_release.change_known_at_close(hy_release.stored_by_observation(), as_of, 28)
        as_of_ts = pd.Timestamp(as_of)
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT date, raw_value FROM daily_readings WHERE var_id='HY' AND date <= ? "
                "AND date >= ? AND raw_value IS NOT NULL ORDER BY date",
                (as_of_ts.strftime("%Y-%m-%d"), (as_of_ts - pd.Timedelta(days=60)).strftime("%Y-%m-%d")),
            ).fetchall()
        hy = pd.Series({pd.Timestamp(r["date"]): float(r["raw_value"]) for r in rows}).sort_index()
        if hy.empty:
            hy = fetch_fred_series("BAMLH0A0HYM2", "2010-01-01")
        if hy is None or len(hy) < 2:
            return None
        cur = float(hy.loc[:as_of_ts].iloc[-1])
        prior_slice = hy.loc[: as_of_ts - pd.Timedelta(days=28)]
        if prior_slice.empty:
            return None
        prior = float(prior_slice.iloc[-1])
        # Stored HY is in percent (3.16 = 316bps); a few legacy rows are already bps.
        to_bps = lambda v: v * 100.0 if v < 50 else v  # noqa: E731
        return to_bps(cur) - to_bps(prior)
    except Exception:
        return None


def _combo_a_direction_vote(readings: dict[str, dict[str, Any]], a_vars: list[str]) -> str:
    """Returns EASY_MONEY, TIGHT_MONEY, or CONTESTED per Combo A vote rules."""
    easy_money = tight_money = 0
    nfci = readings.get("NFCI", {})
    a_cfg = load_config().get("named_combos", {}).get("A", {})
    if nfci and str(a_cfg.get("nfci_vote", "tier")) == "level":
        lvl = float(a_cfg.get("nfci_vote_level", 0.3))
        v = nfci.get("raw_value") or 0
        if v < -lvl:
            easy_money += 1
        elif v > lvl:
            tight_money += 1
    elif nfci:
        # Rohit 30 Nov decision 1: NFCI votes on its new tier (TIGHT RARE+ / EASY RARE+), else abstains.
        if nfci_reading_is_tight(nfci):
            tight_money += 1
        elif _is_rare_or_extreme(nfci) and nfci.get("direction") == "DOWN":
            easy_money += 1
    hy = readings.get("HY", {})
    if hy and hy.get("direction") == "UP":
        tight_money += 1
    elif hy and hy.get("direction") == "DOWN":
        easy_money += 1
    walcl = readings.get("WALCL", {})
    if walcl and walcl.get("direction") == "UP":
        easy_money += 1
    elif walcl and walcl.get("direction") == "DOWN":
        tight_money += 1
    cnh = readings.get("CNH", {})
    if cnh and cnh.get("direction") == "DOWN":
        easy_money += 1
    elif cnh and cnh.get("direction") == "UP":
        tight_money += 1
    if easy_money > tight_money:
        return "EASY_MONEY"
    if tight_money > easy_money:
        return "TIGHT_MONEY"
    return "CONTESTED"


def _combo_f_episode_start(as_of: str) -> str | None:
    """First F fire after the most recent SPX below-50WMA week."""
    as_of_ts = pd.Timestamp(as_of)
    spx_w = spx_with_50wma()
    history = spx_w.loc[:as_of_ts]
    below = history[~history["above_50wma"]]
    last_below_ts = below.index[-1] if not below.empty else pd.Timestamp("1900-01-01")
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT date FROM combo_fires WHERE runic_combo='F' AND date > ? AND date <= ? ORDER BY date ASC LIMIT 1",
            (last_below_ts.strftime("%Y-%m-%d"), as_of),
        ).fetchall()
    return rows[0]["date"] if rows else None


def _combo_f_weeks(as_of: str) -> int | None:
    """
    Weeks elapsed since the current Combo F episode started.

    Episode start = first F fire after the most recent week where SPX was below
    the 50-week WMA. This correctly counts weeks through the active window even
    though the nightly job writes a new DB row every Friday.
    """
    ep = _combo_f_episode_start(as_of)
    if not ep:
        return None
    as_of_ts = pd.Timestamp(as_of)
    episode_start = pd.Timestamp(ep)
    return max(1, int((as_of_ts - episode_start).days / 7) + 1)


def _combo_c_still_active() -> bool:
    """True only for an episode whose valid three-leg entry was recorded."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT active, entry_date FROM combo_c_cancel WHERE id=1"
        ).fetchone()
    return bool(row and row["active"] and row["entry_date"])


def _activate_combo_c_episode(as_of: str) -> None:
    """Record the start of a genuinely valid C episode and clear old cancel state."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT active, entry_date FROM combo_c_cancel WHERE id=1"
        ).fetchone()
        if not row or not row["active"] or not row["entry_date"]:
            conn.execute(
                """
                UPDATE combo_c_cancel
                SET active=1, entry_date=?, cancel_date=NULL, wti_potential_week=0,
                    last_check_date=NULL, cpi_leg_passed=0, updated_at=datetime('now')
                WHERE id=1
                """,
                (as_of,),
            )


def _combo_c_episode_start(as_of: str) -> str | None:
    """Recorded date on which all three Combo C entry legs passed."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT entry_date FROM combo_c_cancel WHERE id=1 AND active=1"
        ).fetchone()
    entry_date = row["entry_date"] if row else None
    return entry_date if entry_date and entry_date <= as_of else None


def _combo_c_weeks(as_of: str) -> int:
    """Weeks since current Combo C episode start (anchored like Combo F)."""
    ep = _combo_c_episode_start(as_of)
    if not ep:
        return 1
    return max(1, int((pd.Timestamp(as_of) - pd.Timestamp(ep)).days / 7) + 1)


def _duration_bucket(weeks: int) -> DurationBucket:
    if weeks < 6:
        return DurationBucket.SHORT
    if weeks <= 16:
        return DurationBucket.MEDIUM
    return DurationBucket.LONG


def detect_generic_combos(as_of: str, readings: dict[str, dict[str, Any]] | None = None) -> list[ComboFire]:
    readings = readings or get_readings_as_of(as_of)
    rare_vars = [v for v in VAR_IDS if _is_rare_or_extreme(readings.get(v))]
    fires: list[ComboFire] = []
    for r in itertools.combinations(rare_vars, 1):
        fires.append(_generic_fire(as_of, list(r), readings))
    for r in itertools.combinations(rare_vars, 2):
        fires.append(_generic_fire(as_of, list(r), readings))
    for r in itertools.combinations(rare_vars, 3):
        fires.append(_generic_fire(as_of, list(r), readings))
    return fires


def _generic_fire(as_of: str, var_ids: list[str], readings: dict[str, dict]) -> ComboFire:
    dirs = [readings[v].get("direction") if readings.get(v) else None for v in var_ids]
    return ComboFire(
        date=as_of,
        runic_combo=None,
        var_ids=var_ids,
        directions=dirs,
        status="ACTIVE",
        gate_flag=GateFlag.BELOW_GATE,
    )


def detect_all_combos(
    as_of: str | None = None,
    persist: bool = True,
    macro_regime: dict[str, Any] | None = None,
    persist_state: bool | None = None,
) -> list[ComboFire]:
    """``persist`` writes the fires; ``persist_state`` (default = ``persist``) lets Combo C touch its
    live episode row -- historical backfills must pass False (see ``detect_named_combos``)."""
    as_of = as_of or datetime.now().strftime("%Y-%m-%d")
    readings = get_readings_as_of(as_of)
    if macro_regime is None:
        from src.macro_intelligence.engine.regime_rules import build_python_regime

        macro_regime = build_python_regime(as_of, readings)
    named = detect_named_combos(
        as_of, readings, macro_regime, persist_state=persist if persist_state is None else persist_state
    )
    generic = detect_generic_combos(as_of, readings)

    # Dedupe: skip generic that match named var sets
    named_keys = {tuple(sorted(f.var_ids)) for f in named if f.runic_combo}
    filtered_generic = [g for g in generic if tuple(sorted(g.var_ids)) not in named_keys]

    all_fires = named + filtered_generic
    if persist:
        _persist_fires(all_fires)
    return all_fires


def replace_detector_fires(as_of: str) -> int:
    """Delete the detector's own rows (and their forward returns) for one date before a re-run.

    The hand-seeded 'documented_analog' rows are not detector output and are kept.
    """
    where = "date = ? AND COALESCE(macro_regime, '') NOT LIKE '%documented_analog%'"
    with get_connection() as conn:
        conn.execute(f"DELETE FROM forward_returns WHERE combo_id IN (SELECT combo_id FROM combo_fires WHERE {where})",
                     (as_of,))
        return conn.execute(f"DELETE FROM combo_fires WHERE {where}", (as_of,)).rowcount


def _persist_fires(fires: list[ComboFire]) -> None:
    with get_connection() as conn:
        for f in fires:
            conn.execute(
                """
                INSERT INTO combo_fires
                (date, var1_id, var2_id, var3_id, var1_direction, var2_direction, var3_direction,
                 runic_combo, status, duration_weeks, duration_bucket, gate_flag, macro_regime)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f.date,
                    f.var_ids[0] if len(f.var_ids) > 0 else None,
                    f.var_ids[1] if len(f.var_ids) > 1 else None,
                    f.var_ids[2] if len(f.var_ids) > 2 else None,
                    f.directions[0] if len(f.directions) > 0 else None,
                    f.directions[1] if len(f.directions) > 1 else None,
                    f.directions[2] if len(f.directions) > 2 else None,
                    f.runic_combo,
                    f.status,
                    f.duration_weeks,
                    f.duration_bucket.value if f.duration_bucket else None,
                    f.gate_flag.value,
                    json.dumps(f.macro_regime) if f.macro_regime else None,
                ),
            )


def evaluate_combo_b_at_date(
    as_of: str,
    vix: float,
    hy_bps: float,
    cftc_pctile: float,
    *,
    vix_pctile: float = 85.0,
    hy_pctile: float = 85.0,
) -> bool:
    """Direct evaluation for validation tests (hy_bps in basis points)."""
    return (
        vix >= 25
        and vix_pctile >= 80
        and hy_bps >= 400
        and hy_pctile >= 80
        and cftc_pctile <= 15
    )


def evaluate_combo_f_at_date(
    as_of: str,
    weekly_gain_pct: float,
    cftc_pctile: float,
    above_50wma: bool,
    was_below_prior_week: bool = False,
) -> bool:
    # Rohit 15 Oct 5e: reclaim AND a +3% weekly gain (the old OR let any >=3% week or any
    # reclaim week qualify on its own).
    reclaim = above_50wma and was_below_prior_week and weekly_gain_pct >= 3.0
    return reclaim and cftc_pctile <= 50

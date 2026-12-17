"""Nightly Mon-Fri job: dominant signal, Claude narrative, JSON output."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from src.macro_intelligence.jobs.stage_log import stage as _stage

import pandas as pd

from src.macro_intelligence.claude.nightly_briefing import generate_nightly_briefing
from src.macro_intelligence.claude.regime_classifier import classify_regime
from src.macro_intelligence.config import load_config
from src.macro_intelligence.data.pull_all import get_readings_as_of, pull_all_series
from src.macro_intelligence.data.source_freshness import get_last_freshness_audit
from src.macro_intelligence.db.connection import init_db
from src.macro_intelligence.engine.combo_detector import (
    _combo_f_episode_start,
    _combo_f_weeks,
    detect_all_combos,
    detect_named_combos,
)
from src.macro_intelligence.engine.prefilter import apply_prefilter
from src.macro_intelligence.models import GateFlag
from src.macro_intelligence.engine.dominant import find_analog_dates, find_analog_details, moves_posture, resolve_dominant
from src.macro_intelligence.engine.combo_c_cancel import run_combo_c_cancel_check
from src.macro_intelligence.engine.combo_cancel_probability import (
    combo_c_total_cancel_prob,
    combo_cancel_probability_wti,
    wti_weekly_history,
)
from src.macro_intelligence.engine.combo_metadata import combo_bullish, combo_hit_rate_stats, posture_display
from src.macro_intelligence.engine.post_event_transition import detect_post_event_transition
from src.macro_intelligence.engine.pre_catalyst_fragility import compute_pre_catalyst_fragility
from src.macro_intelligence.engine.percentiles import tier_basis
from src.macro_intelligence.engine.persistence import run_persistence_scan
from src.macro_intelligence.engine.vix_bypass import compute_vix_bypass
from src.macro_intelligence.engine.regime_rules import build_python_regime
from src.macro_intelligence.output.briefing_renderer import (
    build_combo_status_rows,
    build_regime_grid,
    build_system_recommendation,
    write_briefing,
)
from src.macro_intelligence.output.json_writer import (
    build_payload,
    read_ssi_layer2_status,
    write_runic_json,
)
from src.macro_intelligence.db.connection import get_connection
from src.macro_intelligence.output.json_writer import _combo_c_cancel_state


logger = logging.getLogger(__name__)

def _active_combo_dicts(fires) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    active: list[dict[str, Any]] = []
    watch: list[dict[str, Any]] = []
    total_legs = {"A": 4, "B": 3, "C": 3, "D": 3, "D_CONF": 3, "E": 3, "F": 2, "G": 3, "G1": 3, "G2": 3}
    for f in fires:
        meta = f.macro_regime or {}
        legs = meta.get("confirmed_legs") or []
        pending_list = meta.get("pending_legs") or []
        pending = pending_list[0] if len(pending_list) == 1 else (", ".join(pending_list) if pending_list else None)
        d: dict[str, Any] = {
            "combo": f.runic_combo,
            "status": f.status,
            "duration_weeks": f.duration_weeks,
            "duration_bucket": f.duration_bucket.value if f.duration_bucket else None,
            "episode_start": meta.get("episode_start"),
            "confirmed_legs": legs,
        }
        if meta.get("a_vote"):
            d["a_vote"] = meta["a_vote"]
        d["moves_posture"] = moves_posture(d)
        if meta.get("cftc_mode") == "flag":
            d["cftc_flag"] = bool(meta.get("cftc_flag"))
            d["cftc_flag_text"] = meta.get("cftc_flag_text")
        if meta.get("escalation_alert"):
            d["escalation_alert"] = True
            d["cftc_pctile_delta"] = meta.get("cftc_pctile_delta")
            d["cftc_pctile"] = meta.get("cftc_pctile")
            d["cftc_pctile_prior"] = meta.get("cftc_pctile_prior")
        if f.status in ("WATCH", "CONTESTED"):
            watch.append(
                {
                    "combo": f.runic_combo,
                    "status": f.status,
                    "legs_confirmed": len(legs),
                    # cftc_mode flag (E since 3 Dec, B per Rohit 13 Dec): CFTC is a side flag, not a leg.
                    "total_legs": (len(legs) + len(pending_list)) if meta.get("cftc_mode") == "flag"
                    else total_legs.get(f.runic_combo or "", 3),
                    "confirmed_legs": legs,
                    "pending": pending,
                    "unmet_legs": pending_list,
                }
            )
        elif f.status in ("ACTIVE", "PARTIAL", "CONFIRMED", "CONFIRMED_3_OF_3", "ESCALATION_ALERT"):
            stats = combo_hit_rate_stats(f.runic_combo or "C")
            d.update(stats)
            d["hit_rate_3m"] = stats.get("hit_rate_primary")
            d["avg_return_3m"] = stats.get("avg_return_primary")
            active.append(d)
    return active, watch


def _combo_f_mtm(episode_start: str | None, as_of: str, max_weeks: int) -> dict[str, Any]:
    """SPX mark-to-market from the F fire close (Rohit 17 Sep 5g/5j, 15 Oct 2c).

    While F is live the mark runs to as_of; after the 26-week window it is frozen at the
    expiry close, so an expired F shows its final result instead of +0%.
    """
    out: dict[str, Any] = {"mtm_pct": None, "mtm_start_date": None, "mtm_end_date": None}
    if not episode_start:
        return out
    try:
        from src.macro_intelligence.data.yahoo_pull import fetch_yahoo_close

        start_ts = pd.Timestamp(episode_start)
        end_ts = min(pd.Timestamp(as_of), start_ts + pd.Timedelta(weeks=max_weeks))
        spx = fetch_yahoo_close("^GSPC", (start_ts - pd.Timedelta(days=10)).strftime("%Y-%m-%d")).dropna()
        start_px = spx.loc[:start_ts]
        end_px = spx.loc[:end_ts]
        if start_px.empty or end_px.empty:
            return out
        out.update(
            mtm_pct=round((float(end_px.iloc[-1]) / float(start_px.iloc[-1]) - 1) * 100, 2),
            mtm_start_date=start_px.index[-1].strftime("%Y-%m-%d"),
            mtm_end_date=end_px.index[-1].strftime("%Y-%m-%d"),
        )
    except Exception as exc:  # pragma: no cover - network/data failure must not break the run
        logger.warning("Combo F MTM unavailable: %s", exc)
    return out


def _intraday_close_lines(as_of: str, *, persist: bool) -> list[str]:
    """HELD / FADED lines from the intraday store; [] when nothing flashed or the store is missing.

    For today the helper may run the closing scan itself, which can email, so a ``persist=False``
    replay of today asks for nothing.
    """
    if not persist and as_of == datetime.now().strftime("%Y-%m-%d"):
        return []
    try:
        from api.services.macro_intraday_scan import nightly_close_lines

        return [str(x) for x in nightly_close_lines(as_of) or []]
    except Exception as exc:
        logger.warning("intraday close lines unavailable: %s", exc)
        return []


def _base_rates(as_of: str, *, write_split: bool = True) -> dict[str, Any]:
    """Base rates next to every combo hit rate (MR-033 / Rohit 15 Oct 3b).

    Per combo: share of all Fridays in that combo's own fire-date range on which SPX moved in
    the combo's direction over its primary horizon, plus the average move. Also the plain
    3-month base rate since 1990 for the no-combo line in the brief (3b.3).
    """
    from src.macro_intelligence.data.pull_all import load_all_series
    from src.macro_intelligence.engine.combo_metadata import combo_primary_horizon
    from src.macro_intelligence.engine.hit_rates import combo_fire_window, spx_base_rate

    out: dict[str, Any] = {"base_rates": {}, "spx_base_rate_3m": None}
    try:
        spx_w = load_all_series().get("SPX_W")
        close = spx_w["close"].loc[: pd.Timestamp(as_of)]
    except Exception as exc:
        logger.warning("base rates unavailable: %s", exc)
        return out
    try:
        from src.macro_intelligence.engine.combo_a_split import write_combo_a_split

        if write_split:  # a persist=False replay must not replace the live split file
            write_combo_a_split(close)  # keeps the provisional BRAVE/FEARFUL split current
    except Exception as exc:
        logger.warning("combo A split not refreshed: %s", exc)
    for letter in "ABCDEF":
        horizon = combo_primary_horizon(letter) or "spx_3m"
        bullish = combo_bullish(letter)
        bullish = True if bullish is None else bool(bullish)
        start, end = combo_fire_window(letter, horizon)
        if not start:
            continue
        base = spx_base_rate(close, horizon, bullish, start, end)
        # Edge is computed here, never by the LLM (the 15 Oct brief miscomputed A, D and F).
        stats = combo_hit_rate_stats(letter)
        hit = stats.get("hit_rate_primary")
        edge = (
            round((float(hit) - float(base["base_rate"])) * 100, 1)
            if hit is not None and base.get("base_rate") is not None
            else None
        )
        out["base_rates"][letter] = {"horizon": horizon, **base, "hit_rate": hit, "edge_pp": edge}
    out["spx_base_rate_3m"] = spx_base_rate(close, "spx_3m", True, "1990-01-01", None)
    return out


def _similar_conditions(as_of: str) -> dict[str, Any] | None:
    """Closest past setups across the stored variables (Rohit 29 Oct on 5d), every day."""
    from src.macro_intelligence.data.pull_all import load_all_series
    from src.macro_intelligence.engine.analogs import similar_conditions

    try:
        spx_w = load_all_series().get("SPX_W")
        close = spx_w["close"] if spx_w is not None else None
        return similar_conditions(as_of, close)
    except Exception as exc:  # pragma: no cover - context block must not break the run
        logger.warning("similar conditions unavailable: %s", exc)
        return None


def _variables_dashboard(readings: dict[str, dict], as_of: str | None = None) -> list[dict[str, Any]]:
    # Rohit 17 Dec item 8: USD is the 13th row (display only, in no combo).
    order = ["NFCI", "HY", "WALCL", "CNH", "WTI", "VIX", "VXTS", "CFTC", "CURVE", "CPI", "GSR", "CAPE", "USD"]
    rows = []
    cftc_rm_pct = None
    with get_connection() as conn:
        cftc_row = conn.execute(
            "SELECT rm_pctile FROM cftc_positioning ORDER BY date DESC LIMIT 1"
        ).fetchone()
        if cftc_row:
            cftc_rm_pct = cftc_row["rm_pctile"]
    for i, vid in enumerate(order, 1):
        r = readings.get(vid, {})
        meta: dict = {}
        if r.get("meta_json"):
            try:
                meta = json.loads(r["meta_json"]) if isinstance(r["meta_json"], str) else r["meta_json"]
            except (json.JSONDecodeError, TypeError):
                meta = {}
        from src.macro_intelligence.engine.percentiles import direction_label

        row = {
            "num": i,
            "variable": vid,
            "current": r.get("raw_value"),
            "tier": r.get("signal_tier", "NORMAL"),
            "pctile_3yr": r.get("pctile_rank_3yr"),
            "unconditional_pctile": r.get("unconditional_pctile"),
            "regime_pctile": r.get("regime_pctile"),
            "direction": r.get("direction"),
            # Rohit 30 Nov check 1: HIGH/LOW (VXTS STEEP/INVERTED, NFCI TIGHT/EASY), never UP/DOWN.
            "direction_label": direction_label(vid, r.get("direction")),
            "source_date": meta.get("source_date"),
            "source_label": meta.get("source"),
            "lag_days": meta.get("lag_days"),
            "expected_source_date": meta.get("expected_source_date"),
        }
        basis = tier_basis(vid, next((v for v in load_config().get("variables", []) if v.get("id") == vid), {}))
        if basis:
            row["tier_basis"] = basis
        if vid == "NFCI":
            # File 09: level, full-history pctile, 4-week and 13-week change on the row.
            row["pctile_full"] = r.get("unconditional_pctile")
            row["pctile_window"] = "full history since 1973"
            for k in ("change_4wk", "change_13wk"):
                if meta.get(k) is not None:
                    row[k] = meta[k]
            row["easy_extreme_display_only"] = True
        if vid == "VXTS":
            # Rohit 30 Nov test 6 (R3): gates unchanged; edge labels per side.
            vcfg = next((v for v in load_config().get("variables", []) if v.get("id") == "VXTS"), {})
            labels = vcfg.get("edge_labels") or {}
            raw = r.get("raw_value")
            if raw is not None:
                ex, ra = vcfg.get("extreme", {}), vcfg.get("rare", {})
                if raw <= ex.get("low_ratio", 0.85):
                    row["edge_label"] = labels.get("inverted_extreme")
                elif raw <= ra.get("low_ratio", 0.95):
                    row["edge_label"] = labels.get("inverted_rare")
                elif raw >= ra.get("high_ratio", 1.10):
                    row["edge_label"] = labels.get("steep")
            if vcfg.get("edge_text"):
                row["edge_text"] = " ".join(str(vcfg["edge_text"]).split())
        if vid == "USD":
            row["pctile_full"] = r.get("unconditional_pctile")
            row["pctile_window"] = "full history since 2006"
            for k in ("change_4wk_pct", "change_4wk_from", "change_4wk_from_date"):
                if meta.get(k) is not None:
                    row[k] = meta[k]
            row["display_only"] = True
        if vid == "CURVE" and meta.get("steepen_4wk_bps") is not None:
            row["change_4wk_bps"] = round(float(meta["steepen_4wk_bps"]), 1)
        if vid == "HY" and meta.get("sd_3y_z") is not None:
            row["sd_3y_z"] = meta["sd_3y_z"]
            row["sd_3y_mean"] = meta.get("sd_3y_mean")
            row["sd_3y"] = meta.get("sd_3y")
        if vid == "CFTC":
            if cftc_rm_pct is not None:
                row["cftc_rm_pctile"] = cftc_rm_pct
            # Rohit 15 Oct item 1h: state positions date, release date and next release;
            # stale = a missed scheduled Friday release (11 Oct item 14), never a day-count lag.
            from src.macro_intelligence.data.source_freshness import cot_release_schedule

            sched = cot_release_schedule(
                as_of or meta.get("report_date") or datetime.now().strftime("%Y-%m-%d"),
                meta.get("source_date"),
            )
            row["source_note"] = sched["note"]
            row["cot_schedule"] = sched
            # Rohit 6 Aug: "COMPUTE says Lev_Money + Asset_Mgr, the NOTE says Lev Money net,
            # and the displayed value matches Lev Money alone — so tell me which series is
            # actually percentiled, and over what window. A4b says 2006-present; the page
            # says 3yr." Both answers are stated on the row itself now, so the three
            # descriptions cannot drift apart again.
            #
            # There are also TWO different CFTC percentiles in the system and they are not
            # interchangeable: this macro one, and the SSI Layer 3 FM/RM percentile shown on
            # the Sentiment page. They use different windows, so quoting one under the
            # other's label is what made the field look like it moved 26 points in two days.
            # Rohit 29 Oct (1d): "3Y RATIO PERCENTILE DECIDES THINGS, FULL HISTORY RATIO
            # PERCENTILE SHOWN FOR CONTEXT". Ratio = Lev Money net / open interest.
            by_ratio = meta.get("pctile_series") == "leveraged_money_net_over_open_interest"
            row["series_percentiled"] = meta.get("pctile_series") or "leveraged_money_net"
            row["series_label"] = (
                "Leveraged Money net ÷ open interest (NOT Lev Money + Asset Manager)"
                if by_ratio
                else "Leveraged Money net (NOT Lev Money + Asset Manager)"
            )
            for key in ("net_oi", "net_oi_pctile_3y", "net_oi_pctile_full", "raw_net_pctile_3y"):
                if meta.get(key) is not None:
                    row[key] = meta[key]
            row["pctile_window"] = "rolling_3y"
            row["pctile_window_label"] = "rank within trailing 156 weeks"
            cftc_cfg = load_config().get("cftc", {})
            first_report = str(cftc_cfg.get("first_report_date", "2006-06-13"))
            first_full = str(cftc_cfg.get("first_full_window_date", "2009-06-02"))
            row["pctile_source_history_start"] = first_report
            row["pctile_first_full_window"] = first_full
            ranked_on = "Leveraged Money net ÷ open interest" if by_ratio else "Leveraged Money net"
            context = ""
            if meta.get("net_oi_pctile_full") is not None:
                context = (
                    f" Full-history rank of the same ratio (context only, does not decide): "
                    f"{float(meta['net_oi_pctile_full']):.1f}th."
                )
            row["pctile_note"] = (
                f"Ranked on {ranked_on} over a rolling 3-year (156-week) window; that rank decides "
                f"tiers and combo legs.{context} "
                f"Source history starts {first_report} (first TFF report; stored from the Friday "
                f"after it); the first full 156-week rank is {first_full}. That is the data span, "
                "not the ranking window. Distinct from the SSI Layer 3 FM/RM percentile on the "
                "Sentiment page."
            )
        elif vid == "WTI" and meta.get("source"):
            # Rohit 29 Oct (4.6): FRED spot DCOILWTICO replaces CL=F; the row names the source.
            row["source"] = meta["source"]
            row["source_note"] = f"{meta['source']} · last print {meta.get('source_date') or '?'}"
        elif vid == "CAPE":
            src = meta.get("source_date") or "?"
            lag = meta.get("lag_days")
            lag_txt = f", {lag}d lag vs report" if lag is not None else ""
            row["source_note"] = f"multpl.com Shiller CAPE · data as of {src}{lag_txt}"
        rows.append(row)
    return rows


def run_nightly(
    as_of: str | None = None,
    use_claude: bool = True,
    persist: bool = True,
) -> dict[str, Any]:
    """Build the nightly runic payload.

    persist=False computes the payload without touching the live
    macro_intelligence/output/ snapshot (runic_output.json + briefing
    HTML/PDF). Callers that only want the payload — tests, ad-hoc
    backfills for a past as_of — must pass persist=False, otherwise the
    live file the API serves is overwritten with that date's data.
    """
    init_db()
    as_of = as_of or datetime.now().strftime("%Y-%m-%d")
    with _stage("data_pull", as_of=as_of):
        pull_all_series(as_of)
        readings = get_readings_as_of(as_of)
        try:
            # Rohit 17 Dec item 7: FRED publish dates for the row dates (read from cache by the API).
            from src.macro_intelligence.data.release_dates import refresh_release_cache

            refresh_release_cache(as_of)
        except Exception as exc:  # pragma: no cover - dates are display only
            logger.warning("FRED vintage refresh failed: %s", exc)
    with _stage("detect", as_of=as_of) as _info:
        persistence = run_persistence_scan(as_of)
        fires = detect_named_combos(as_of, readings)
        active, watch = _active_combo_dicts(fires)
        _info["active"] = [c.get("combo") for c in active]

        # Generic combos: detect + prefilter gate (v3); surface passed candidates in JSON
        all_fires = detect_all_combos(as_of, persist=False)
    generic_watch: list[dict[str, Any]] = []
    for g in all_fires:
        if g.runic_combo:
            continue
        sig = "+".join(sorted(g.var_ids))
        gate = apply_prefilter(None, sig if sig else "?")
        if gate == GateFlag.SIGNAL:
            generic_watch.append(
                {"vars": g.var_ids, "status": g.status, "gate": gate.value}
            )

    regime_base = build_python_regime(as_of, readings)
    with _stage("claude_regime", use_claude=use_claude) as _info:
        regime_obj = classify_regime(
            as_of, context=_regime_context(readings), use_claude=use_claude, readings=readings
        )
        _info["model"] = getattr(regime_obj, "model", None)
    regime_dict = {**regime_base, **regime_obj.to_dict()}
    dominant, reason, brave = resolve_dominant(active, regime_dict)
    analogs = find_analog_dates(dominant)
    analog_details = find_analog_details(dominant)
    # Rohit 15 Oct item 3c: with no dominant combo the forward fields used to fall back to
    # Combo C's stats, so the C++ model would receive a forecast no live combo supports.
    # No dominant combo -> null forward fields, with the reason stated.
    dom_stats = combo_hit_rate_stats(dominant) if dominant else {}
    wti_val = readings.get("WTI", {}).get("raw_value")
    c_active = any(c.runic_combo == "C" and c.status == "ACTIVE" for c in fires)
    cancel_result = run_combo_c_cancel_check(as_of, wti_val, c_active)
    # readings["WTI"] is the 4-WEEK % CHANGE (variables.WTI paradigm=ROC), not a price.
    # It used to be passed straight in as `current_wti`, so the model simulated a spot of
    # about -0.13 against a strike of -0.13/1.05 — the cancel probability was computed on a
    # percentage masquerading as a dollar price (Rohit 6 Aug: "isn't computing").
    wti_weekly = wti_weekly_history(weeks=5, as_of=as_of)
    wti_spot = wti_weekly[-1] if wti_weekly else None
    wti_mc = combo_cancel_probability_wti(
        float(wti_spot or 70.0),
        weeks_banked=int(cancel_result.get("wti_potential_week") or 0),
        weekly_history=wti_weekly or None,
        as_of=as_of,
    )
    cancel_model = combo_c_total_cancel_prob(
        wti_mc,
        cpi_leg_currently_ok=cancel_result.get("cpi_leg_ok"),
    )
    model_prob_visible = bool(c_active or cancel_result.get("active"))

    f_active = any(c.get("combo") == "F" and c.get("status") == "ACTIVE" for c in active)
    f_weeks = next((c.get("duration_weeks") for c in active if c.get("combo") == "F"), None)
    if f_weeks is None:
        f_weeks = _combo_f_weeks(as_of)
    f_max_weeks = int(load_config().get("named_combos", {}).get("F", {}).get("active_weeks", 26))
    f_status = "ACTIVE" if f_active else (
        "EXPIRED" if f_weeks is not None and f_weeks > f_max_weeks else "INACTIVE"
    )
    f_episode_start = _combo_f_episode_start(as_of)
    vix_bypass = compute_vix_bypass(active)
    pre_catalyst = compute_pre_catalyst_fragility(as_of, readings)
    post_event_regime = detect_post_event_transition(as_of)

    payload = build_payload(
        as_of=as_of,
        regime=regime_dict,
        dominant_signal=dominant,
        dominant_reason=reason,
        brave_fearful=brave,
        active_combos=active,
        watch_combos=watch,
        persistence_signals=persistence,
        analog_dates=analogs,
        analog_details=analog_details,
        spx_3m_forward_avg=dom_stats.get("avg_return_primary"),
        spx_3m_hit_rate=dom_stats.get("hit_rate_primary"),
        combo_f_active=f_active,
        combo_f_weeks_elapsed=f_weeks,
        narrative="",
        vix_bypass=vix_bypass,
        variables_dashboard=_variables_dashboard(readings, as_of),
        ssi_layer2_status=read_ssi_layer2_status(),
        pre_catalyst=pre_catalyst,
        post_event_regime=post_event_regime,
    )
    payload["generic_combo_watch"] = generic_watch[:10]
    payload["combo_f_status"] = f_status
    payload["combo_f_episode_start"] = f_episode_start
    # The spx_3m_* field names are kept for the C++ reader, but the value is the dominant
    # combo's PRIMARY horizon (6M for A/C/F, 1W for D, 12M for E), not always 3 months.
    payload["spx_forward_source"] = (
        {"combo": dominant, "horizon": dom_stats.get("primary_label"), "n": dom_stats.get("n_obs_primary")}
        if dominant
        else {"combo": None, "horizon": None, "n": None, "reason": "no combo is moving the posture, no directional forecast"}
    )
    f_mtm = _combo_f_mtm(f_episode_start, as_of, f_max_weeks)
    payload["combo_f_mtm_pct"] = f_mtm["mtm_pct"]
    payload["combo_f_mtm_end_date"] = f_mtm["mtm_end_date"]
    payload["source_freshness"] = get_last_freshness_audit()
    payload["combo_c_cancel"] = {
        **_combo_c_cancel_state(),
        **{k: v for k, v in cancel_result.items() if k not in ("governing_cpi",)},
        # Rohit 15 Oct 2c.2: no probability while C is inactive (nothing to cancel), and no
        # combined number until the CPI-given-WTI conditional has enough clean history.
        "model_cancel_prob": cancel_model.get("combined_cancel_prob") if model_prob_visible else None,
        "model_wti_leg_prob": wti_mc.get("monte_carlo_prob_all_4") if model_prob_visible else None,
        "model_cpi_leg_prob": cancel_model.get("cpi_leg_prob") if model_prob_visible else None,
        "model_prob_status": (
            cancel_model.get("prob_status") if model_prob_visible else "HIDDEN_COMBO_C_INACTIVE"
        ),
        "model_prob_note": (
            cancel_model.get("prob_note") if model_prob_visible
            else "Combo C is not active, so there is nothing to cancel and no cancel probability is shown."
        ),
        "model_cpi_conditional_n": cancel_model.get("cpi_n_obs"),
        "model_cpi_prints_with_consensus": cancel_model.get("cpi_n_prints"),
        # Surfaced so the page can answer "which sigma is this?" without reading code.
        "model_sigma": wti_mc.get("sigma"),
        "model_sigma_source": wti_mc.get("sigma_source"),
        "model_sigma_as_of": wti_mc.get("sigma_as_of"),
        "model_weeks_remaining": wti_mc.get("weeks_remaining"),
        "model_weeks_banked": wti_mc.get("weeks_banked"),
        "model_wti_spot": wti_mc.get("current_wti"),
        "model_barrier_basis": wti_mc.get("barrier_basis"),
        "model_cpi_prints_in_window": cancel_model.get("cpi_prints_in_window"),
        "model_cpi_n_obs": cancel_model.get("cpi_n_obs"),
    }
    payload["brave_fearful_display"] = posture_display(brave)
    # Rohit 30 Nov 2026: G1/G2 lifecycle (daily, closes), per-card evidence, CFTC card, D/D_CONF,
    # site banner. Built before combo_status_rows so the G rows show the lifecycle state.
    _add_30nov_blocks(payload, as_of, readings, active, persist=persist)
    dom_card = ((payload.get("combo_cards") or {}).get(dominant) or {}) if dominant else {}
    if dom_card.get("evidence_text"):
        # Rohit 11 Dec point 6: the reason quotes the card's grade and record, not the stored-fire stats.
        from src.macro_intelligence.engine.combo_metadata import format_reason_hit_rate

        payload["dominant_reason"] = str(payload.get("dominant_reason") or "").replace(
            format_reason_hit_rate(dominant), f"{dom_card['evidence_text']}."
        )
    # Build combo_status_rows BEFORE narrative so the briefing has all combo rows
    payload["combo_status_rows"] = build_combo_status_rows(payload)
    payload.update(_base_rates(as_of, write_split=persist))
    # Rohit 11 Dec point 7: at the close, say whether today's intraday flashes HELD or FADED.
    payload["intraday_close_lines"] = _intraday_close_lines(as_of, persist=persist)
    # Rohit 15 Oct 5b: leg counts, gates and distances are computed here and passed in;
    # the LLM never counts legs or infers direction.
    from src.macro_intelligence.engine.combo_legs import build_combo_leg_table

    try:
        payload["combo_leg_table"] = build_combo_leg_table(
            as_of,
            readings,
            {r.get("combo"): str(r.get("status") or "INACTIVE") for r in payload["combo_status_rows"]},
        )
    except Exception as exc:  # leg table is advisory; never block the nightly run
        logger.warning("combo leg table failed: %s", exc)
        payload["combo_leg_table"] = []
    try:
        from src.macro_intelligence.engine.combo_detector import _combo_a_direction_vote
        from src.macro_intelligence.engine.combo_legs import build_flip_conditions

        a_vars = load_config().get("named_combos", {}).get("A", {}).get("vars", ["NFCI", "HY", "WALCL", "CNH"])
        payload["flip_conditions"] = build_flip_conditions(
            payload["combo_leg_table"], brave, _combo_a_direction_vote(readings, a_vars)
        )
    except Exception as exc:
        logger.warning("flip conditions failed: %s", exc)
        payload["flip_conditions"] = {}
    # macro_tasks 5g.1 / 5d: the brief is five code-built parts; the model writes only the posture
    # line and a short comment. Analogs are past fires of the same combo from our DB, never model text.
    try:
        from src.macro_intelligence.engine.analogs import analog_table
        from src.macro_intelligence.output.structured_brief import (
            build_structured_brief,
            render_text,
            write_posture_comment,
        )

        payload["analog_table"] = analog_table(dominant, as_of) if dominant and active else None
        payload["similar_conditions"] = _similar_conditions(as_of)
        # W40 (Rohit 15 Nov): proactive scan of singles + pair ratios; cards stored in scan_findings
        # only when persist=True, so a past-date replay never marks anything published.
        try:
            from src.macro_intelligence.engine.proactive_scan import run_proactive_scan

            payload["proactive_findings"] = run_proactive_scan(as_of, write=persist)
        except Exception as exc:  # advisory; never block the nightly
            logger.warning("proactive scan failed: %s", exc)
            payload["proactive_findings"] = None
        try:
            from src.macro_intelligence.engine.early_warning import a_plus_status

            payload["early_warnings"] = {"A+": a_plus_status(as_of)}
        except Exception as exc:  # pragma: no cover - a flag must not break the run
            logger.warning("A+ early warning unavailable: %s", exc)
        brief = build_structured_brief(payload)
        with _stage("claude_posture_comment", use_claude=use_claude) as _info:
            line, comment, by_model = write_posture_comment(brief, use_claude=use_claude)
            _info["by_model"] = by_model
        brief["posture_line"], brief["comment"] = line, comment
        brief["model_written"] = ["posture_line", "comment"] if by_model else []
        payload["brief_structured"] = brief
        payload["narrative"] = render_text(brief)
    except Exception as exc:  # never lose the nightly over the brief; fall back to the old path
        logger.warning("structured brief failed, using legacy narrative: %s", exc)
        from src.macro_intelligence.jobs.stage_log import mark as _mark

        _mark("structured_brief", status="error", error=str(exc)[:500])
        with _stage("claude_legacy_narrative", use_claude=use_claude):
            payload["narrative"] = generate_nightly_briefing(payload, use_claude=use_claude)
    payload["regime_grid"] = build_regime_grid(payload)
    payload["system_recommendation"] = build_system_recommendation(payload)
    if persist:
        with _stage("write_outputs"):
            path = write_runic_json(payload)
            briefing_paths = write_briefing(payload)
        payload["output_path"] = str(path)
        payload["briefing_paths"] = {k: str(v) for k, v in briefing_paths.items()}
    else:
        payload["output_path"] = None
        payload["briefing_paths"] = {}
    return payload


def _add_30nov_blocks(
    payload: dict[str, Any], as_of: str, readings: dict[str, dict], active: list[dict[str, Any]],
    *, persist: bool,
) -> None:
    """g_signals, g_lifecycle_params, combo_cards, cftc_card, d_cards, site_banner (contract)."""
    from src.macro_intelligence.engine import combo_cards as cc

    g_signals: dict[str, Any] = {}
    try:
        g_signals, params = cc.build_g_signals(as_of, persist=persist)
        payload["g_signals"] = g_signals
        payload["g_lifecycle_params"] = params
    except Exception as exc:  # advisory block; never lose the nightly over it
        logger.warning("G1/G2 lifecycle failed: %s", exc)
        payload["g_signals"] = None
        payload["g_lifecycle_params"] = None
    try:
        payload["combo_cards"] = cc.build_combo_cards(g_signals)
    except Exception as exc:
        logger.warning("combo cards failed: %s", exc)
        payload["combo_cards"] = None
    try:
        payload["cftc_card"] = cc.build_cftc_card(readings, as_of)
    except Exception as exc:
        logger.warning("cftc card failed: %s", exc)
        payload["cftc_card"] = None
    statuses = {c.get("combo"): c.get("status") for c in active}
    watch = {w.get("combo"): w for w in payload.get("watch_combos") or []}
    cards = payload.get("combo_cards") or {}
    b_row = next((c for c in active if c.get("combo") == "B"), {})
    if cards.get("B") and b_row.get("cftc_flag_text"):
        # Rohit 13 Dec point 2: when CFTC <= 15th is also met, B's card says so, with its record.
        cards["B"]["evidence_note"] = f"{b_row['cftc_flag_text']} {cards['B'].get('evidence_note') or ''}".strip()
    d_cards = {}
    for k in ("D", "D_CONF"):
        card = cards.get(k) or {}
        st = statuses.get(k) or ("WATCH" if k in watch else "INACTIVE")
        d_cards[k] = {
            "status": st,
            "fired": st == "ACTIVE",
            "fired_text": card.get("fired_text") if st == "ACTIVE" else None,
            "card_text": card.get("card_text"),
            "provisional_text": card.get("provisional_text"),
            "legs_met": (watch.get(k) or {}).get("confirmed_legs") or next(
                (c.get("confirmed_legs") for c in active if c.get("combo") == k), []),
            "label": card.get("label"),
        }
    payload["d_cards"] = d_cards
    try:
        d_events = cc.d_fire_events(active, as_of, persist=persist)
    except Exception as exc:
        logger.warning("D fire events failed: %s", exc)
        d_events = []
    payload["site_banner"] = cc.build_site_banner(as_of, g_signals, d_events)


def _regime_context(readings: dict[str, dict]) -> dict[str, Any]:
    curve = readings.get("CURVE", {})
    nfci = readings.get("NFCI", {})
    cape = readings.get("CAPE", {})
    return {
        "curve": curve.get("raw_value", 0),
        "curve_dir": "steepening" if (curve.get("raw_value") or 0) > 0 else "flat",
        "nfci_sign": "tight" if (nfci.get("raw_value") or 0) > 0 else "loose",
        "cape_decile": "high" if (cape.get("raw_value") or 0) > 30 else "mid",
        "ffr": "unknown",
        "walcl_dir": "flat",
    }

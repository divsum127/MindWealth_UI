"""Runic Macro Intelligence REST routes — v1.3.0."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from api.dependencies import optional_api_key
from api.services import macro_service as msvc
from api.services import reports_service as svc

router = APIRouter(prefix="/macro", tags=["macro"], dependencies=[Depends(optional_api_key)])


# ─────────────────────────────────────────────────────────────────────────────
# Helper
# ─────────────────────────────────────────────────────────────────────────────

def _runic_or_404(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


# ─────────────────────────────────────────────────────────────────────────────
# Legacy endpoints (keep for backward compat)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/runic/nightly", operation_id="get_runic_nightly",
            summary="Full nightly Runic JSON output")
def get_runic_nightly() -> dict[str, Any]:
    """Complete runic_output.json payload — all fields."""
    return _runic_or_404(svc.load_runic_nightly)


@router.get("/runic/variables/current", operation_id="get_runic_variables_current",
            summary="Regime + 12-variable dashboard subset")
def get_runic_variables() -> dict[str, Any]:
    try:
        data = svc.load_runic_nightly()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {
        "date": data.get("date"),
        "regime": data.get("regime", {}),
        "variables_dashboard": data.get("variables_dashboard", []),
    }


@router.get("/combo/active", operation_id="get_active_combos",
            summary="Dominant signal + active and watch combo list")
def get_active_combos() -> dict[str, Any]:
    try:
        data = svc.load_runic_nightly()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {
        "date": data.get("date"),
        "dominant_signal": data.get("dominant_signal"),
        "active_combos": data.get("active_combos", []),
        "watch_combos": data.get("watch_combos", []),
    }


@router.get("/sentiment/positioning", operation_id="get_ssi_positioning",
            summary="SSI positioning JSON")
def get_positioning() -> dict[str, Any]:
    try:
        return svc.load_positioning()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Overview
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/status", operation_id="get_macro_status_bar",
            summary="Header status bar — dominant signal, brave/fearful, CFTC state")
def get_status_bar() -> dict[str, Any]:
    """
    Single endpoint for the top-strip status bar in the frontend.
    Returns dominant signal, brave/fearful display, active/watch combo IDs,
    CFTC status, VIX bypass flag, and Combo C cancel progress.
    """
    return _runic_or_404(msvc.get_status_bar)


@router.get("/site-banner", operation_id="get_macro_site_banner",
            summary="Site-wide banner for all pages: G/D event-day line + today's intraday flash")
def get_site_banner() -> dict[str, Any]:
    """
    Rohit 30 Nov 2026. Lightweight (no Yahoo call), safe to poll from the app layout:
    - `show`, `items[]` ({text, link, kind, event}) — the engine's `site_banner` (event day only)
      plus an `INTRADAY_FLASH` item while today's VIX > 25 / VXTS < 0.95 flash is active
    - `site_banner` (raw engine block), `intraday_flash` ({active, reason, value, time, kind, ...})
    - `g_chips` — G1/G2 while ACTIVE or CONFIRMED
    """
    return _runic_or_404(msvc.get_site_banner)


@router.get("/intraday/vol", operation_id="get_macro_intraday_vol",
            summary="VIX and VXTS: last close beside intraday, with times and the more extreme flagged")
def get_intraday_vol(
    refresh: bool = Query(False, description="Bypass the 5-minute cache"),
) -> dict[str, Any]:
    """
    Rohit WhatsApp 30 Nov: `vix_close`, `vix_close_date`, `vix_close_at`, `vix_intraday`,
    `vix_intraday_at`, `vix_intraday_extreme(_at)`, `vix_more_extreme` ("close" | "intraday"),
    the same `vxts_*` fields (VIX3M ÷ VIX; lower = more extreme), `session_open`, `flash`.
    """
    return _runic_or_404(msvc.get_intraday_vol, refresh)


@router.get("/watch", operation_id="get_macro_watch_block",
            summary="Live / on-watch Runic signals with since and until dates (report block)")
def get_macro_watch() -> dict[str, Any]:
    """`as_of`, `rows[]` ({combo, name, kind, state, since, days, until, until_basis, label, detail}),
    `flash`, `text`, `html` — the same block the Claude / new / outstanding / portfolio reports carry."""
    return _runic_or_404(msvc.get_macro_watch)


@router.get("/overview/kpis", operation_id="get_macro_overview_kpis",
            summary="Five KPI cards for the Overview tab")
def get_overview_kpis() -> dict[str, Any]:
    """
    Structured data for the 5 KPI cards shown in the Overview tab:
    - Dominant signal + posture
    - Combo C duration + bucket
    - Combo F window (weeks elapsed)
    - CAPE + Combo E status
    - WTI 4-week Δ + cancel gate
    """
    return _runic_or_404(msvc.get_overview_kpis)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Regime
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/regime", operation_id="get_macro_regime",
            summary="5-dimension regime classification + narrative")
def get_regime() -> dict[str, Any]:
    """
    Regime classification card:
    - 5 regime dimensions (fed_cycle, curve_regime, geo_overlay, val_regime, liquidity)
    - Brave/fearful posture + display label
    - Dominant signal + reason
    - Nightly narrative (Claude Sonnet generated)
    - System recommendation
    - VIX bypass state, SSI layer2 status
    """
    return _runic_or_404(msvc.get_regime)


@router.get("/regime/history", operation_id="get_macro_regime_history",
            summary="Daily 5-dimension regime history (backtest feed)")
def get_regime_history(
    start: str | None = Query(None, description="ISO start date (inclusive), e.g. 2010-01-01"),
    end: str | None = Query(None, description="ISO end date (inclusive)"),
) -> dict[str, Any]:
    """
    Historical daily 5-dimension regime feed for backtest/strategy-engine consumption
    (macro regime system fix-to-spec plan, work item 3) -- distinct from `GET /macro/regime`
    (today only) and `GET /portfolio/regime-history` (accumulates only from job start, never
    backfilled).

    Source: `macro_regime_log_v2` (real 5-dimension shadow regime table), Friday-evaluated and
    forward-filled to daily. See `src/macro_intelligence/output/regime_feed_export.py` for the
    full point-in-time / schema documentation.

    Caveats surfaced in every row so this can't be presented as more settled than it is:
    - `regime_source`: which table this came from. Designating this as *the* production regime
      source of truth is a pending decision, not yet signed off
      (`docs/plans/regime_source_of_truth_decision_2026-07-29.md`).
    - `multiplier_version`: the per-dimension multiplier table is v1 illustrative economic priors,
      **not production-signed** (`docs/plans/multiplier_signoff_request_2026-07-29.md`).
    - `is_forward_filled`: True on days carrying forward the prior Friday's evaluation.
    - `regime_source`: the producer-side table name. Not to be confused with the consumer-side
      label `regime_daily_v2` that downstream backtests are asked to stamp on their own output
      (see docs/plans/ahil_regime_integration_guide_2026-07-29.md) -- two different naming
      layers, deliberately.

    Currency: `macro_regime_log_v2` is refreshed by the Friday pull job
    (`jobs/friday_pull.run_friday_pull` -> `update_regime_v2_to_date`, wired 2026-08-18). Before
    that it had no scheduled writer at all and had frozen at 2026-06-05 while this endpoint kept
    serving it as current. `latest_evaluation_date` is returned so callers can assert freshness
    rather than assume it.

    Overlay columns (`vix_mult`, `trend_mult`, `hy_mult`, `chain_mult`) carry the daily
    VIX / SPX-trend / HY-OAS multipliers used by the live ceiling calculation. They start later
    than the dimensions -- see `overlay_history_start` in the response -- and are null, never
    1.0, before that date.
    """
    rows = _runic_or_404(_load_regime_history_rows, start, end)
    from src.macro_intelligence.output.regime_feed_export import overlay_history_start

    return {
        "start": start,
        "end": end,
        # Named explicitly because the two halves of a row have different coverage: the five
        # dimensions run from 1990, the VIX/trend/HY overlays only from the first HY OAS print.
        # Before this date the overlay columns are null, never 1.0.
        "overlay_history_start": overlay_history_start(),
        "latest_evaluation_date": rows[-1]["evaluation_date"] if rows else None,
        "row_count": len(rows),
        "rows": rows,
    }


def _load_regime_history_rows(start: str | None, end: str | None) -> list[dict[str, Any]]:
    from src.macro_intelligence.output.regime_feed_export import regime_feed_as_records

    return regime_feed_as_records(start=start, end=end)


# ─────────────────────────────────────────────────────────────────────────────
# Scheduled macro events (pre-catalyst + post-event regime)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/events/pre-catalyst", operation_id="get_macro_pre_catalyst",
            summary="Pre-catalyst fragility before CPI/FOMC/NFP")
def get_pre_catalyst() -> dict[str, Any]:
    """
    Pre-catalyst fragility intelligence from the latest nightly run:
    - Whether a CPI, FOMC, or NFP event is within the pre-event window (7 days)
    - Count of macro variables in the 60th–79th / 21st–40th percentile bands
    - fragility_score HIGH when 4+ variables are near-threshold
    """
    return _runic_or_404(msvc.get_pre_catalyst_intel)


@router.get("/events/post-regime", operation_id="get_macro_post_event_regime",
            summary="Post-event regime transition within 48h of CPI/FOMC/NFP")
def get_post_event_regime() -> dict[str, Any]:
    """
    Post-event regime reclassification from the latest nightly run:
    - Active when within 48 hours of a scheduled CPI/FOMC/NFP release
    - regime_transition true when 2+ variables crossed RARE thresholds
    - transition_type: LIQUIDITY_SHOCK, FISCAL_DOMINANCE_FEAR, CREDIBILITY_RESTORED,
      BEAR_FLATTEN, or BULL_STEEPEN
    - Event-window metrics (yields, HY, VIX, USD)
    """
    return _runic_or_404(msvc.get_post_event_regime_intel)


@router.get("/events/calendar", operation_id="get_macro_scheduled_events_calendar",
            summary="Upcoming CPI, FOMC, and NFP release dates")
def get_scheduled_events_calendar(
    days: int = Query(21, ge=1, le=90, description="Calendar horizon in days"),
) -> dict[str, Any]:
    """
    Scheduled macro event calendar from pending_releases (CPI, FOMC, NFP).
    FOMC/NFP dates sourced from FRED release calendars; CPI includes consensus
    when available from Trading Economics / BLS ingest.
    """
    return _runic_or_404(msvc.get_scheduled_events_calendar, days=days)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — 12 Variables
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/variables/heatmap", operation_id="get_variables_heatmap",
            summary="12-variable heatmap — tiers, thresholds, combo links")
def get_variables_heatmap() -> dict[str, Any]:
    """
    Enriched 12-variable list for the heatmap panel.
    Each variable includes:
    - current value, tier (NORMAL / RARE / EXTREME / PENDING)
    - pctile_3yr, direction
    - source, compute method, rare_gate, extreme_gate thresholds
    - list of combo letters that use this variable
    """
    return _runic_or_404(msvc.get_variables_heatmap)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Named Combos (A–G)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/combos", operation_id="list_named_combos",
            summary="All 7 named combos A–G with current status and hit rates")
def list_named_combos() -> dict[str, Any]:
    """
    Full list of all 7 named combos (A–G).
    Each entry includes: name, direction, horizon, legs required,
    current status (ACTIVE / WATCH / INACTIVE / RESOLVED),
    confirmed_legs, duration, hit_rate_primary, avg_return_primary.
    """
    return _runic_or_404(msvc.get_all_combos)


@router.get("/combos/{combo_id}", operation_id="get_named_combo_detail",
            summary="Full detail for one named combo (A–G)")
def get_combo_detail(combo_id: str) -> dict[str, Any]:
    """
    Full detail for a single named combo (A–G):
    - Static metadata (name, variables, thresholds, description)
    - Live status, confirmed legs, duration
    - Hit rate stats (primary + secondary horizons)
    - Historical analog fire dates with SPX forward returns (1m/3m/6m/9m/12m)
    """
    return _runic_or_404(msvc.get_combo_detail, combo_id)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Combo Trackers
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/combo-c/cancel", operation_id="get_combo_c_cancel_tracker",
            summary="Combo C cancel condition monitor — 0/4 Fridays, CPI, probability")
def get_combo_c_cancel_tracker() -> dict[str, Any]:
    """
    Combo C cancel tracker:
    - fridays_complete / fridays_required (0 of 4)
    - Current WTI 4-week Δ vs +5% cancel gate
    - Latest CPI print (not hot check)
    - Friday-by-Friday log of WTI leg and CPI leg pass/fail
    - Monte Carlo cancel probability model output
    - Upcoming CPI/PPI release dates
    - If-cancelled scenario (F becomes dominant)
    """
    return _runic_or_404(msvc.get_combo_c_cancel_tracker)


@router.get("/combo-f/window", operation_id="get_combo_f_window",
            summary="Combo F 26-week recovery window tracker")
def get_combo_f_window() -> dict[str, Any]:
    """
    Combo F window tracker:
    - fire_date, expiry_date, weeks_elapsed, weeks_remaining
    - progress_pct (0–100 for progress bar)
    - mtm_pct (current mark-to-market from fire date)
    - hit rate stats and historical avg returns
    - Cancel condition (Combo B only)
    - D+F tension explanation
    """
    return _runic_or_404(msvc.get_combo_f_window)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Analog Tables
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/analogs/{combo_id}", operation_id="get_combo_analog_table",
            summary="Historical analog fire dates with SPX forward returns for one combo")
def get_analog_table(combo_id: str) -> dict[str, Any]:
    """
    Historical analog table for a named combo (A–G):
    - All stored fire dates with context
    - SPX forward returns: 1m, 3m, 6m, 9m, 12m
    - Summary median returns across instances
    - Hit rate stats
    """
    return _runic_or_404(msvc.get_analog_table, combo_id)


@router.get("/similar-conditions", operation_id="get_macro_similar_conditions",
            summary="Closest past setups across the Runic variables, with SPX forward returns")
def get_similar_conditions() -> dict[str, Any]:
    """
    Nearest past Fridays to today's variable percentiles (combo or not):
    - Up to 5 dates from distinct episodes (26 weeks apart), 3M return matured
    - Per variable: percentile then vs now, value then, gap
    - Closest-on / most-different-on variables, SPX 1M / 3M / 6M, summary row
    """
    return _runic_or_404(msvc.get_similar_conditions)


@router.get("/findings", operation_id="get_macro_proactive_findings",
            summary="Runic proactive scan: rare conditions found without a pre-defined combo, with analogs")
def get_proactive_findings(
    history: int = Query(10, ge=0, le=50, description="How many past published findings to list"),
) -> dict[str, Any]:
    """
    W40 (Rohit 15 Nov 2026). The nightly scans every series and pair ratio in the universe, flags
    extremes (top/bottom 1% or most extreme in 5+ years), studies past episodes and returns up to 5
    finding cards:
    - headline, value, rarity ("most extreme since"), threshold, episode count, LOW-N / single-era flags
    - per-horizon stats (1M / 3M / 6M avg, median, base, t, hit) and the episode table
    - average path indexed to 100 at the event (-63..+84 trading days) and the current path to today
    - caveats, theme members, and whether the cadence rule published it in that run
    """
    return _runic_or_404(msvc.get_proactive_findings, history)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Narrative / Brief
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/narrative", operation_id="get_nightly_narrative",
            summary="Nightly narrative + system recommendation")
def get_narrative() -> dict[str, Any]:
    """
    Nightly brief tab data:
    - Full Claude-generated narrative (200–250 words)
    - System recommendation
    - Brave/fearful posture display
    - Dominant signal + reason
    - Current regime dimensions
    - CFTC status
    """
    return _runic_or_404(msvc.get_narrative)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Persistence signals
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/persistence", operation_id="get_persistence_signals",
            summary="Persistence signals and generic combo watch list")
def get_persistence_signals() -> dict[str, Any]:
    """
    Persistence signals (7-week grind, VIX suppression, etc.) and
    generic auto-discovered combo candidates passing the ≥80% gate.
    Also includes source freshness audit.
    """
    return _runic_or_404(msvc.get_persistence_signals)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Source freshness
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/data/freshness", operation_id="get_data_freshness",
            summary="Data source freshness audit for all 12 variables")
def get_data_freshness() -> dict[str, Any]:
    """
    Per-variable source freshness: last data date, lag vs report, CFTC status,
    pending CPI flag, and expected next source dates.
    """
    return _runic_or_404(msvc.get_source_freshness)


# ─────────────────────────────────────────────────────────────────────────────
# NEW — Trigger nightly run
# ─────────────────────────────────────────────────────────────────────────────

class NightlyRunRequest(BaseModel):
    as_of: str | None = None
    use_claude: bool = False


# ─────────────────────────────────────────────────────────────────────────────
# SSI  (Super Sentiment Index)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/ssi/summary", operation_id="get_ssi_summary",
            summary="Latest SSI snapshot — level, percentile, multiplier, layer2 status + votes")
def get_ssi_summary() -> dict[str, Any]:
    """
    Returns the latest day's SSI data from `ssi.db`:

    - ssi_level (composite sentiment score)
    - ssi_percentile_5y (rank vs last 5-years)
    - ssi_multiplier (1.0 / 1.2 / 0.8 sizing factor)
    - layer2_status (CONFIRMED / UNCONFIRMED)
    - layer2_confirmed_count (how many of the 6 Layer 2 inputs have active gates)
    - posture (RISK_ON / RISK_OFF / NEUTRAL)
    - per-input breakdown (the 6 Layer 2 gates, with a legacy fallback for old rows)
    """
    try:
        return msvc.get_ssi_summary()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/ssi/history", operation_id="get_ssi_history",
            summary="Daily SSI time series — level, multiplier, inputs (trailing window or full date range)")
def get_ssi_history(
    days: int = 30,
    start: str | None = Query(None, description="ISO start date (inclusive), e.g. 2015-01-01"),
    end: str | None = Query(None, description="ISO end date (inclusive)"),
) -> dict[str, Any]:
    """
    Returns the chronological daily SSI series.

    Two selection modes:

    - **Trailing window (charting):** `days` (default 30, max 90) returns the last N stored rows.
    - **Date range (backtests):** pass `start` and/or `end` as ISO dates and the full window is
      returned with **no cap** — `days` is then ignored. A strategy backtest needs the whole
      series, and clamping it to 90 rows silently truncates the study rather than erroring.

    Each row: date, ssi_level, ssi_percentile_5y, ssi_multiplier, layer2_status,
    layer2_confirmed_count, and the 4 raw input values.

    Coverage is whatever `ssi.db` holds. Rebuild it with `scripts/rebuild_ssi_history.py`
    after any change to SSI inputs or scoring, or the series mixes vintages.
    """
    if start or end:
        try:
            return msvc.get_ssi_history(start=start, end=end)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if days < 1:
        days = 1
    if days > 90:
        days = 90
    try:
        return msvc.get_ssi_history(days=days)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/ssi/multiplier", operation_id="get_ssi_multiplier",
            summary="Current SSI multiplier + sizing signals (lightweight)")
def get_ssi_multiplier() -> dict[str, Any]:
    """
    Lightweight endpoint for position-sizing checks.

    Returns the current multiplier (1.0 / 1.2 / 0.8), ssi_level,
    layer2 status, and the long/short signal flags + entry thresholds.
    Does NOT load the full SSI payload.
    """
    try:
        return msvc.get_ssi_multiplier()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


# ─────────────────────────────────────────────────────────────────────────────

@router.post("/run-nightly", operation_id="trigger_nightly_run",
             summary="Trigger a nightly Runic run (no Claude by default)")
def trigger_nightly_run(body: NightlyRunRequest | None = None) -> dict[str, Any]:
    """
    Trigger the full nightly data pull + combo detection + JSON write.
    use_claude=False (default) skips Claude API for speed and cost.
    Set use_claude=True to include geo overlay + narrative regeneration.

    Only a run for today writes the live snapshot. A backdated `as_of` computes
    and returns the payload with `persisted: false` and leaves
    `runic_output.json` (and the briefing files) untouched — without that guard
    a single backdated call rolls every macro/runic/sizer endpoint back to that
    date.

    Returns: status, date, dominant_signal, active_combos, output_path,
    persisted, persist_skipped_reason.
    """
    req = body or NightlyRunRequest()
    try:
        return msvc.trigger_nightly_run(as_of=req.as_of, use_claude=req.use_claude)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

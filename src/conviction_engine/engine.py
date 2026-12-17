"""Public Conviction Engine API."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import pandas as pd

from ..utils.atomic_io import write_dataframe_csv_atomic_guarded
from .models import PositionLayers, QuantSignal, SignalModification, default_record, utc_now_iso
from .agent_dims import run_agent_dimensions
from .fundamentals_enriched import compute_bq_components_auto
from .pe_history_core import pe_history_confidence
from .ceo_tenure import fetch_ceo_tenure_sec
from .segments import resolve_segment_mix, segment_tiebreak_type
from .fd_votes import compute_fd_votes
from .scoring import (
    apply_fs_cap,
    business_type_override_for,
    load_business_type_overrides,
    fundamental_anomaly_flags,
    apply_framework_coverage_cap,
    has_framework_coverage,
    calculate_bq_raw,
    classify_fs,
    clamp,
    compute_bq_components,
    detect_business_type,
    fs_score_breakdown,
    is_coverage_incomplete,
    is_equity_asset,
    is_hardware_or_semiconductor_sector,
    is_yield_trap,
    market_yield_threshold,
    valuation_tax_breakdown,
    verdict_for_buy,
    verdict_for_sell,
    yield_trap_breakdown,
)
from .signals import load_signal_file, normalize_signal_dataframe, normalize_signal_row
from .data_coverage import apply_coverage_to_record
from .store import load_or_create_record, load_record, overlay_path, save_record, sanitize_ticker

logger = logging.getLogger(__name__)


def _try_yfinance_ticker(ticker: str) -> Any | None:
    try:
        import yfinance as yf  # type: ignore

        return yf.Ticker(ticker)
    except Exception:
        return None


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _percentile_rank(values: list[float], current: float | None) -> float | None:
    if current is None or not values:
        return None
    clean = [float(value) for value in values if value is not None]
    if not clean:
        return None
    count = sum(1 for value in clean if value <= current)
    return round((count / len(clean)) * 100, 2)


def _copy_known_fields(record: dict[str, Any], values: dict[str, Any]) -> None:
    for key, value in values.items():
        if value is not None:
            record[key] = value


def _first_not_none(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def full_recalculation(
    ticker: str,
    overrides: dict[str, Any] | None = None,
    trigger: str = "manual",
    fundamentals: dict[str, Any] | None = None,
    info: dict[str, Any] | None = None,
    raw_fetch: dict[str, Any] | None = None,
    store_dir: Path | None = None,
) -> dict[str, Any]:
    """Create or refresh the static fundamentals record for a ticker."""
    symbol = sanitize_ticker(ticker)
    overrides = overrides or {}
    fundamentals = fundamentals or {}
    info = info or {}
    raw_fetch = raw_fetch or {}

    if not fundamentals or not info:
        from .fundamentals import fetch_yfinance_fundamentals

        payload = fetch_yfinance_fundamentals(symbol)
        info = {**info, **(payload.get("info") or {})}
        if not fundamentals:
            fundamentals = dict(payload.get("fundamentals") or {})
        raw_fetch = raw_fetch or payload.get("raw_fetch") or {}
        fundamentals["ticker"] = symbol

    existing = load_record(symbol, store_dir) or default_record(symbol)
    record = {**existing, "ticker": symbol}

    # Prior-record comparators for the dividend-cut policy_reset rule (Rohit 1 Sep, C3).
    # A cut with coverage improving and leverage falling is capital allocation, not
    # distress, and the comparison is against what was stored last time.
    for field_name in ("distribution_coverage_ratio", "net_debt_ebitda"):
        prior_value = existing.get(field_name)
        if prior_value is not None:
            fundamentals.setdefault(f"{field_name}_prior", prior_value)
    record["manual_overrides"] = {**record.get("manual_overrides", {}), **overrides}
    record["quote_type"] = info.get("quoteType") or fundamentals.get("quote_type") or record.get("quote_type")
    record["company_name"] = info.get("longName") or info.get("shortName") or record.get("company_name")
    quote_type = str(record.get("quote_type") or "").upper()
    record["asset_type"] = quote_type if quote_type else record.get("asset_type", "UNKNOWN")

    business_type, source = detect_business_type(info, record.get("manual_overrides"), ticker=symbol)
    record["business_type"] = business_type
    record["business_type_source"] = source
    override = business_type_override_for(symbol) if source == "config_override" else None
    record["business_type_label"] = (override or {}).get("label")
    # Issuer domicile from the feed, kept apart from the ticker suffix: a bare US-style
    # symbol (SONY, TCEHY) says where it trades, not where the company files.
    record["issuer_country"] = info.get("country") or record.get("issuer_country")

    # Operating-segment mix and the dominant-segment tie-break (Rohit 21 Sep, CE-06). SEC is
    # only queried on a live fetch (raw_fetch present), never from synthetic test inputs.
    segment_override = load_business_type_overrides().get(symbol)
    us_filer = bool(raw_fetch) and str(info.get("country") or "").lower() in ("united states", "")
    try:
        record["segment_mix"] = resolve_segment_mix(symbol, segment_override, us_filer=us_filer)
    except Exception:
        logger.debug("segment mix failed for %s", symbol, exc_info=True)
        record["segment_mix"] = record.get("segment_mix")
    tiebreak = segment_tiebreak_type(record.get("segment_mix"), segment_override)
    if tiebreak and source not in ("manual", "config_override"):
        record["business_type"] = business_type = str(tiebreak).lower()
        record["business_type_source"] = source = "segment_tiebreak"
    record["business_type_override"] = (
        {k: override.get(k) for k in ("label", "reason", "decided_by", "decided_on", "source")} if override else None
    )

    manual = dict(record.get("manual_overrides") or {})
    # Agentic dimension provenance (Rohit 1 Sep, E1). The five agentic dimensions used
    # to default to skipped, and a skipped dimension scored a silent 0 that looked
    # identical to "the search ran and found nothing". Every stored record in the
    # universe carried 0.00 on all five as a result. The switch still exists, because
    # each run costs API calls, but the record now always states which of the three
    # cases produced the number: the agent ran, it was skipped, or no API key was
    # available. A 0 is never again ambiguous.
    skip_agents = overrides.get("skip_agent_dims", True)
    if os.environ.get("CONVICTION_RUN_AGENT_DIMS") == "1":
        skip_agents = False
    # Never spend agent calls on something the engine will refuse to score anyway. The
    # conviction engine applies to individual equities; ETFs, indices, FX and crypto are
    # gated out downstream in daily_update() and modify_signal(). Without this check a
    # universe run fires five web-search agents at SPY, ^VIX and every FX pair — roughly
    # 60 of the 196 records, and about a third of the bill, for numbers that are then
    # discarded.
    if not skip_agents:
        is_equity, _asset_type, _reason = is_equity_asset(record, symbol)
        if not is_equity:
            skip_agents = True
    has_api_key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    if skip_agents:
        agent_status = "skipped"
    elif not has_api_key:
        agent_status = "no_api_key"
    else:
        agent_status = "ran"
    record["agent_dims_status"] = agent_status
    record["agent_dims_ran"] = agent_status == "ran"
    # Whether a purpose-built valuation module exists for this business type. Set here as
    # well as in modify_signal so the stored record — and therefore the API, the CSV and
    # the drawer — carries it without needing a signal to be evaluated first.
    record["framework_coverage"] = has_framework_coverage(business_type)
    if not skip_agents:
        company = str(info.get("longName") or info.get("shortName") or symbol)
        agent_out = run_agent_dimensions(
            symbol,
            company,
            business_type,
            revenue_ttm=_safe_float(fundamentals.get("revenue_ttm") or fundamentals.get("fwd_revenue_stored")),
            # Item 6: G2 exclusion keyed off raw sector/industry tokens, not the
            # `high_margin_hardware` business_type bucket — a 25%-margin chip name
            # still deserves Gartner/patent sourcing over G2, same as a 55%-margin one.
            is_hardware_sector=is_hardware_or_semiconductor_sector(info),
        )
        for key, val in agent_out.items():
            if val:
                manual[key] = val
        usage_rows = [
            val.get("_api_usage")
            for val in agent_out.values()
            if isinstance(val, dict) and isinstance(val.get("_api_usage"), dict)
        ]
        if usage_rows:
            usage_keys = (
                "input_tokens",
                "output_tokens",
                "cache_creation_input_tokens",
                "cache_read_input_tokens",
                "web_search_requests",
            )
            record["agent_run_usage"] = {
                "model": next(
                    (
                        val.get("_api_model")
                        for val in agent_out.values()
                        if isinstance(val, dict) and val.get("_api_model")
                    ),
                    None,
                ),
                "dimension_calls": len(usage_rows),
                **{
                    key: sum(int(row.get(key, 0) or 0) for row in usage_rows)
                    for key in usage_keys
                },
            }
        if isinstance(manual.get("reinvestment_runway_detail"), dict):
            tam_mult = manual["reinvestment_runway_detail"].get("tam_revenue_multiple")
            if tam_mult is not None:
                manual["reinvestment_runway"] = tam_mult
        # Deal-delay agent (item 20): auto-populates the two flags that used to require
        # a human to set manually — `deal_delay_flag` feeds the existing valuation-tax
        # `deal_delay_signal` component (scoring.py) and the BQ `deal_delay_risk` line
        # (fundamentals_enriched.py); `supply_constraint_flag` (item 9) is informational
        # only and lands in modify_signal()'s rationale. A confidence-gated agent result
        # (score already anchored to 0 by _apply_confidence_rules when confidence < 0.7)
        # never overrides an explicit human-set flag already present in manual_overrides.
        deal_delay_detail = manual.get("deal_delay_detail")
        if isinstance(deal_delay_detail, dict):
            signal = deal_delay_detail.get("signal")
            if signal == "deal_delay" and "deal_delay_flag" not in manual:
                manual["deal_delay_flag"] = True
            elif signal == "supply_constraint" and "supply_constraint_flag" not in manual:
                manual["supply_constraint_flag"] = deal_delay_detail.get("supply_constraint_detail") or "Supply-constrained per latest transcript scan"
        record["manual_overrides"] = manual

    # Per-dimension provenance, so the score drawer can distinguish a real 0 from an
    # absent one on each line rather than only at record level (Rohit 1 Sep, E1).
    AGENT_DIMENSION_DETAILS = {
        "macro_tailwind": "macro_tailwind_detail",
        "ceo_quality": "ceo_quality_detail",
        "competitive_moat": "competitive_moat_detail",
        "deal_delay_risk": "deal_delay_detail",
        "reinvestment_runway": "reinvestment_runway_detail",
    }
    provenance: dict[str, dict[str, Any]] = {}
    for dim, detail_key in AGENT_DIMENSION_DETAILS.items():
        detail = manual.get(detail_key)
        if isinstance(detail, dict) and detail.get("rationale") != "Agent unavailable":
            provenance[dim] = {
                "source": "agent",
                "reported_confidence": detail.get("reported_confidence"),
                "confidence": detail.get("confidence"),
                "confidence_caps_applied": detail.get("confidence_caps_applied") or [],
                "sources": detail.get("sources") or [],
                "evidence_for": detail.get("evidence_for"),
                "evidence_against": detail.get("evidence_against"),
                "rationale": detail.get("rationale"),
                "api_model": detail.get("_api_model"),
                "api_usage": detail.get("_api_usage"),
                # Set when a user asked for this dimension from the card (on_demand_research).
                "on_demand": detail.get("_on_demand"),
            }
        elif isinstance(detail, dict):
            # The agent was attempted and failed — distinct from never attempted.
            provenance[dim] = {
                "source": "agent_failed",
                "reported_confidence": None,
                "confidence": 0.0,
                "confidence_caps_applied": [],
                "sources": [],
                "evidence_for": None,
                "evidence_against": None,
                "rationale": detail.get("rationale"),
            }
        elif dim in manual or f"{dim}_score" in manual:
            provenance[dim] = {"source": "manual", "reported_confidence": None, "confidence": None, "confidence_caps_applied": [], "sources": [], "evidence_for": None, "evidence_against": None, "rationale": None}
        else:
            provenance[dim] = {
                "source": "not_run",
                "reported_confidence": None,
                "confidence": None,
                "confidence_caps_applied": [],
                "sources": [],
                "evidence_for": None,
                "evidence_against": None,
                "rationale": f"Agentic dimension did not run ({agent_status}); scored 0 by absence, not by evidence.",
            }
    record["agent_dim_provenance"] = provenance

    # Divergence counter — update before BQ so divergence_signal uses persisted days
    from .divergence import bootstrap_days_below_from_history, update_divergence_state

    price_hist = fundamentals.get("price_history_series")
    f52 = _safe_float(fundamentals.get("fifty_two_week_high"))
    px = _safe_float(fundamentals.get("price") or info.get("currentPrice"))
    state = dict(record.get("divergence_state") or {})
    if not state.get("bootstrapped_from_history") and price_hist is not None:
        boot = bootstrap_days_below_from_history(price_history=price_hist, fifty_two_week_high=f52, current_price=px)
        if boot > 0:
            record["days_below_high"] = boot
            state["days_below_high"] = boot
            state["bootstrapped_from_history"] = True
            record["divergence_state"] = state
    update_divergence_state(record, current_price=px, fifty_two_week_high=f52)
    fundamentals["days_below_high"] = record.get("days_below_high")
    fundamentals["fd_direction"] = record.get("fd_direction")

    # CEO start date from the proxy's Pay-versus-Performance table (CE-24): only a change
    # observed inside the window is used for scoring; a same-CEO window is a lower bound.
    if us_filer and not manual.get("ceo_start_date"):
        try:
            tenure = fetch_ceo_tenure_sec(symbol)
        except Exception:
            logger.debug("CEO tenure fetch failed for %s", symbol, exc_info=True)
            tenure = None
        record["ceo_tenure_source"] = tenure
        # Set both ways, so a date from an earlier run never outlives the evidence for it.
        record["ceo_start_date"] = (tenure or {}).get("ceo_start_date")
        record["ceo_tenure_at_least_since"] = (tenure or {}).get("at_least_since")
        if record["ceo_start_date"]:
            fundamentals["ceo_start_date"] = record["ceo_start_date"]
    bq_inputs = {**fundamentals, "roic": fundamentals.get("roic_proxy"), "ticker": symbol}
    bq_components = compute_bq_components_auto(bq_inputs, business_type, manual)
    # An all-neutral automatic result is still valid. Falling back only because
    # every numeric component is zero drops the automatic path's audit fields.
    if not bq_components:
        bq_components = compute_bq_components(fundamentals, manual)
    # `compute_bq_components_auto()` enriches its input with audit fields. It receives
    # a copy so aliases such as `roic` cannot mutate the fetched payload, therefore the
    # derived flags must be copied back explicitly before they are persisted. Without
    # this, the penalty changed BQ but the record carried no buyback/dividend flag and
    # no approval state to explain why.
    for derived_key in (
        "debt_purpose",
        "capital_allocation_detail",
        "buyback_suspension_flag",
        "dividend_cut_flag",
        "dividend_cut_penalty_applied",
        "dividend_cut_penalty_pending_approval",
    ):
        if derived_key in bq_inputs:
            fundamentals[derived_key] = bq_inputs[derived_key]
    record["bq_components"] = bq_components
    record["bq_raw"] = float(overrides.get("bq_raw", calculate_bq_raw(bq_components)))
    record["fs_quality_base"] = round(50 + (record["bq_raw"] * 2.5), 2)
    record["debt_purpose"] = fundamentals.get("debt_purpose")
    record["revenue_accelerating"] = fundamentals.get("revenue_accelerating")
    record["capital_return_penalty"] = float(bq_components.get("capital_return_flags", 0.0) or 0.0)

    # Buyback-suspension / dividend-cut / revenue-miss flags (items 7-8) — informational
    # `record["flags"]` entries; surfaced by run_daily_universe()'s alert_map the same
    # way yield_trap/fs_weak/pe_history_insufficient already are (see daily_run.py).
    new_flags: list[str] = []
    buyback_flag = fundamentals.get("buyback_suspension_flag")
    if isinstance(buyback_flag, dict) and buyback_flag.get("triggered"):
        new_flags.append("buyback_suspension")
    dividend_flag = fundamentals.get("dividend_cut_flag")
    if isinstance(dividend_flag, dict) and dividend_flag.get("triggered"):
        new_flags.append("dividend_cut")
    if fundamentals.get("revenue_miss_gt_10pct"):
        new_flags.append("revenue_miss_gt_10pct")
    if is_coverage_incomplete(business_type):
        new_flags.append("coverage_incomplete")
    if new_flags:
        existing_flags = [f for f in (record.get("flags") or []) if f not in new_flags]
        record["flags"] = existing_flags + new_flags
    else:
        record["flags"] = [f for f in (record.get("flags") or []) if f not in {"buyback_suspension", "dividend_cut", "revenue_miss_gt_10pct", "coverage_incomplete"}]

    fd_bundle = compute_fd_votes(fundamentals, record)
    record["fd_votes"] = fd_bundle.get("votes", {})
    record["fd_sizing_adj"] = fd_bundle.get("fd_sizing_adj", 0.0)
    record["fd_direction"] = overrides.get("fd_direction", fd_bundle.get("fd_direction", "stable"))

    _copy_known_fields(
        record,
        {
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "roic_5y_avg": _first_not_none(fundamentals.get("roic_proxy"), fundamentals.get("roic_5y_avg"), overrides.get("roic_5y_avg")),
            "pe_20y_array": _first_not_none(fundamentals.get("pe_20y_array"), overrides.get("pe_20y_array")),
            "pe_history_meta": _first_not_none(fundamentals.get("pe_history_meta"), overrides.get("pe_history_meta")),
            "eps_ttm": _first_not_none(fundamentals.get("eps_ttm"), info.get("trailingEps"), overrides.get("eps_ttm")),
            "eps_fwd": _first_not_none(fundamentals.get("eps_fwd"), info.get("forwardEps"), overrides.get("eps_fwd")),
            "fcf_ttm": _first_not_none(fundamentals.get("fcf_ttm"), overrides.get("fcf_ttm")),
            "net_debt_stored": _first_not_none(fundamentals.get("net_debt_stored"), overrides.get("net_debt_stored")),
            "fwd_revenue_stored": _first_not_none(fundamentals.get("fwd_revenue_stored"), overrides.get("fwd_revenue_stored")),
            "annual_div_per_share_stored": _first_not_none(
                fundamentals.get("annual_div_per_share_stored"), overrides.get("annual_div_per_share_stored")
            ),
            # Forward-declared and trailing-paid dividends are carried separately so the
            # yield-trap test can state which basis it used (Rohit 26 Aug, spec gap 4).
            "annual_div_per_share_forward": _first_not_none(
                fundamentals.get("annual_div_per_share_forward"), overrides.get("annual_div_per_share_forward")
            ),
            "annual_div_per_share_trailing": _first_not_none(
                fundamentals.get("annual_div_per_share_trailing"), overrides.get("annual_div_per_share_trailing")
            ),
            "dividend_basis": _first_not_none(
                fundamentals.get("dividend_basis"), overrides.get("dividend_basis")
            ),
            "fd_votes": overrides.get("fd_votes"),
            "fd_direction": overrides.get("fd_direction", record.get("fd_direction")),
            "dividend_yield_5y_mean": _first_not_none(
                fundamentals.get("dividend_yield_5y_mean"), overrides.get("dividend_yield_5y_mean")
            ),
            "dividend_yield_5y_std": _first_not_none(
                fundamentals.get("dividend_yield_5y_std"), overrides.get("dividend_yield_5y_std")
            ),
            "shares_outstanding_change_pct": fundamentals.get("shares_outstanding_change_pct"),
            "fifty_two_week_high": fundamentals.get("fifty_two_week_high"),
            "days_below_high": fundamentals.get("days_below_high"),
            "net_income_ttm": fundamentals.get("net_income_ttm"),
            "ebitda_ttm": fundamentals.get("ebitda_ttm"),
            "tangible_book_value": fundamentals.get("tangible_book_value"),
            "buyback_suspension_flag": fundamentals.get("buyback_suspension_flag"),
            "dividend_cut_flag": fundamentals.get("dividend_cut_flag"),
            "dividend_cut_penalty_applied": fundamentals.get("dividend_cut_penalty_applied"),
            "dividend_cut_penalty_pending_approval": fundamentals.get("dividend_cut_penalty_pending_approval"),
            "revenue_estimate_current": fundamentals.get("revenue_estimate_current"),
            "revenue_miss_pct": fundamentals.get("revenue_miss_pct"),
            "revenue_miss_gt_10pct": fundamentals.get("revenue_miss_gt_10pct"),
            "net_margin": fundamentals.get("net_margin"),
            "pe_history_thin": fundamentals.get("pe_history_thin"),
            "pe_history_years": fundamentals.get("pe_history_years"),
            "adjusted_eps_ttm": fundamentals.get("adjusted_eps_ttm"),
            # Basis + review flags travel with the number: an FY-based adjustment and
            # one with a material unclassified residual must not read like a clean TTM
            # figure (Rohit 26 Aug, conviction spec gap 1).
            "adjusted_eps_basis": fundamentals.get("adjusted_eps_basis"),
            "one_off_pct_of_ni": fundamentals.get("one_off_pct_of_ni"),
            "one_off_items_pretax": fundamentals.get("one_off_items_pretax"),
            "one_off_unclassified_pretax": fundamentals.get("one_off_unclassified_pretax"),
            "one_off_unclassified_pct_of_ni": fundamentals.get("one_off_unclassified_pct_of_ni"),
            "one_off_review_needed": fundamentals.get("one_off_review_needed"),
            "one_off_sizing_cap_pct": fundamentals.get("one_off_sizing_cap_pct"),
            "adjusted_eps_source": fundamentals.get("adjusted_eps_source"),
            "adjusted_eps_citation": fundamentals.get("adjusted_eps_citation"),
            "adjusted_eps_period": fundamentals.get("adjusted_eps_period"),
            "statement_coverage": fundamentals.get("statement_coverage"),
            "effective_tax_rate": fundamentals.get("effective_tax_rate"),
            "effective_tax_rate_is_fallback": fundamentals.get("effective_tax_rate_is_fallback"),
            "pe_ttm_adjusted": fundamentals.get("pe_ttm_adjusted"),
        },
    )

    # EPS revision tracking — store prior estimate for FD vote 4
    eps_est = _safe_float(fundamentals.get("eps_estimate_current") or fundamentals.get("eps_fwd"))
    if eps_est is not None:
        prior = record.get("eps_estimate_current")
        if prior is not None and record.get("eps_estimate_prior") is None:
            record["eps_estimate_prior"] = prior
        record["eps_estimate_current"] = eps_est

    if fundamentals.get("fetch_errors") is not None:
        record["fetch_errors"] = fundamentals.get("fetch_errors")
    record["last_full_calc"] = utc_now_iso()
    record["full_recalc_trigger"] = trigger
    record = daily_update(
        symbol,
        record=record,
        market_data={**info, **fundamentals, **overrides},
        info=info,
        raw_fetch=raw_fetch,
        store_dir=store_dir,
        save=False,
    )
    save_record(record, store_dir)
    return record


def derive_dividend_yield_basis(record: dict[str, Any], stored_price: float | None) -> None:
    """Fill the dividend-yield fields on `record`, on a stated basis.

    Rohit 26 Aug, conviction spec gap 4. The rule: where a dividend change has already
    been declared, the trap test runs on the FORWARD declared dividend. Using the
    trailing twelve months manufactures a false trap out of a cut the market has already
    absorbed -- SPK.NZ prices at 7.3% forward (z +0.8, no trap) and 9.4% trailing
    (z +2.6, trap fires), one basis choice away from a hard gate.

    The 5Y mean/std are trailing by construction, since they are built from dividends
    actually paid. So a forward yield is ranked against a trailing distribution. That is
    the honest reading of "how does today's declared yield compare with what this company
    has historically paid", but it is a mixed basis, so both z-scores are published and a
    disagreement is flagged rather than resolved silently.
    """
    annual_div = _safe_float(record.get("annual_div_per_share_stored"))
    div_forward = _safe_float(record.get("annual_div_per_share_forward"))
    div_trailing = _safe_float(record.get("annual_div_per_share_trailing"))
    mean = _safe_float(record.get("dividend_yield_5y_mean"))
    std = _safe_float(record.get("dividend_yield_5y_std"))

    def _zscore(dividend_yield: float | None) -> float | None:
        if dividend_yield is None or mean is None or not std or std <= 0:
            return None
        return round((dividend_yield - mean) / std, 4)

    if stored_price and stored_price > 0:
        if annual_div is not None:
            record["dividend_yield_current"] = round(annual_div / stored_price, 6)
            record["dividend_yield_zscore"] = _zscore(record["dividend_yield_current"])
        if div_forward is not None:
            record["dividend_yield_forward"] = round(div_forward / stored_price, 6)
        if div_trailing is not None:
            record["dividend_yield_trailing"] = round(div_trailing / stored_price, 6)
        record["dividend_yield_zscore_trailing"] = _zscore(record.get("dividend_yield_trailing"))

    record["dividend_yield_basis"] = record.get("dividend_basis") or (
        "forward_declared" if div_forward is not None
        else ("trailing_12m" if div_trailing is not None else None)
    )
    # True when the two bases fall on opposite sides of the z > 1.5 trap trigger, i.e.
    # the trap verdict is decided by the basis choice alone and a human should look.
    z_used = _safe_float(record.get("dividend_yield_zscore"))
    z_trailing = _safe_float(record.get("dividend_yield_zscore_trailing"))
    record["dividend_basis_conflict"] = bool(
        z_used is not None and z_trailing is not None and (z_used > 1.5) != (z_trailing > 1.5)
    )


def daily_update(
    ticker: str,
    record: dict[str, Any] | None = None,
    force: bool = False,
    market_data: dict[str, Any] | None = None,
    info: dict[str, Any] | None = None,
    raw_fetch: dict[str, Any] | None = None,
    store_dir: Path | None = None,
    save: bool = True,
) -> dict[str, Any]:
    """Refresh price-sensitive valuation and FS fields."""
    symbol = sanitize_ticker(ticker)
    record = record or load_or_create_record(symbol, store_dir)
    market_data = dict(market_data or {})
    if raw_fetch is None:
        raw_fetch = market_data.pop("_raw_fetch", None)
    coverage_info = info

    if not market_data and force:
        yf_ticker = _try_yfinance_ticker(ticker)
        if yf_ticker is not None:
            try:
                fast_info = getattr(yf_ticker, "fast_info", {}) or {}
                market_data = {
                    "price": fast_info.get("last_price") or fast_info.get("lastPrice"),
                    "market_cap": fast_info.get("market_cap") or fast_info.get("marketCap"),
                }
            except Exception:
                market_data = {}

    price = _safe_float(market_data.get("price") or market_data.get("currentPrice") or market_data.get("regularMarketPrice"))
    market_cap = _safe_float(market_data.get("market_cap") or market_data.get("marketCap"))
    if price is not None:
        record["price"] = price
    if market_cap is not None:
        record["market_cap"] = market_cap

    equity, asset_type, reason = is_equity_asset(record, symbol)
    record["asset_type"] = asset_type
    if not equity:
        record["business_type"] = "unknown"
        record["business_type_source"] = record.get("business_type_source", "auto")
        record["valuation_tax"] = None
        record["conviction_score"] = None
        record["fs_score"] = None
        record["fs_class"] = None
        record["yield_trap_warning"] = False
        record["not_applicable_reason"] = reason or "Conviction Engine applies only to individual equities"
        record["last_daily_update"] = utc_now_iso()
        apply_coverage_to_record(record, market_data, raw_fetch=raw_fetch, info=coverage_info)
        if save:
            save_record(record, store_dir)
        return record

    eps_ttm = _safe_float(record.get("eps_ttm"))
    stored_price = _safe_float(record.get("price"))
    if stored_price is not None and eps_ttm and eps_ttm > 0:
        record["pe_ttm"] = round(stored_price / eps_ttm, 4)
    else:
        record["pe_ttm"] = None
        record["pe_percentile_20y"] = None

    # Adjusted-PE materiality-gate substitution (item 11, Q10 answer): only the
    # *percentile ranking* input swaps to adjusted PE when one-off items exceed 5%
    # of trailing net income — the raw `pe_ttm` field itself is never overwritten.
    pe_for_percentile = _safe_float(record.get("pe_ttm_adjusted")) or record.get("pe_ttm")

    pe_history = record.get("pe_20y_array") or []
    if isinstance(pe_history, list) and pe_for_percentile and pe_for_percentile > 0:
        record["pe_percentile_20y"] = _percentile_rank(pe_history, _safe_float(pe_for_percentile))

    mcap = _safe_float(record.get("market_cap"))
    net_debt = _safe_float(record.get("net_debt_stored")) or 0.0
    fwd_revenue = _safe_float(record.get("fwd_revenue_stored"))
    business_type = str(record.get("business_type") or "")
    if mcap is not None:
        record["enterprise_value"] = mcap + net_debt
        if business_type == "bank":
            # OEY substitution (item 3): earnings yield = Net Income / Market Cap
            # (i.e. 1/PE) — FCF-based OEY doesn't apply to banks.
            net_income = _safe_float(record.get("net_income_ttm"))
            if net_income is not None and mcap > 0:
                record["owner_earnings_yield"] = round(net_income / mcap, 6)
        else:
            fcf = _safe_float(record.get("fcf_ttm"))
            if fcf is not None and mcap > 0:
                record["owner_earnings_yield"] = round(fcf / mcap, 6)
    if mcap is not None and fwd_revenue and fwd_revenue > 0:
        record["ev_fwd_rev"] = round((mcap + net_debt) / fwd_revenue, 4)
    ebitda_ttm = _safe_float(record.get("ebitda_ttm"))
    if mcap is not None and ebitda_ttm and ebitda_ttm > 0:
        # EV/forward-EBITDA driver (item 4) — computed generically (cheap) whenever
        # EBITDA is available; only actually consumed for `high_margin_hardware`.
        record["ev_fwd_ebitda"] = round((mcap + net_debt) / ebitda_ttm, 4)

    derive_dividend_yield_basis(record, stored_price)

    pe_meta = record.get("pe_history_meta") or {}
    if isinstance(pe_meta, dict) and pe_meta:
        # Tiered gate: 20y+ full, 10–20y provisional (scored, labelled), <10y neutral.
        # Set both ways so a record that has since gained history is not stuck excluded.
        confidence = pe_history_confidence(
            pe_meta.get("years_available"), bool(pe_meta.get("point_count", 1))
        )
        record["pe_history_confidence"] = confidence
        record["pe_history_years"] = pe_meta.get("years_available")
        record["pe_history_source"] = pe_meta.get("source") or "yfinance"
        record["pe_history_insufficient"] = confidence == "neutral"
        if confidence == "neutral":
            record["pe_percentile_20y"] = None
    else:
        # No history metadata means the depth behind any stored percentile is unknown
        # (SONY ranked 100 on a thin yfinance series this way), so it scores neutral.
        record["pe_history_confidence"] = "neutral"
        record["pe_history_years"] = None
        record["pe_history_source"] = None
        record["pe_history_insufficient"] = True
        record["pe_percentile_20y"] = None
    if not pe_for_percentile or (pe_for_percentile or 0) <= 0:
        record["pe_percentile_20y"] = None

    # Divergence state persistence (bootstrap from price history on first run)
    from .divergence import bootstrap_days_below_from_history, update_divergence_state

    fifty_two_week_high = _safe_float(market_data.get("fifty_two_week_high"))
    if fifty_two_week_high is None:
        fifty_two_week_high = _safe_float(record.get("fifty_two_week_high"))
    price_hist = market_data.get("price_history_series")
    if price_hist is None:
        price_hist = market_data.get("price_history")
    if int(record.get("days_below_high") or 0) == 0 and price_hist is not None:
        boot = bootstrap_days_below_from_history(
            price_history=price_hist,
            fifty_two_week_high=fifty_two_week_high,
            current_price=stored_price,
        )
        if boot > 0:
            record["days_below_high"] = boot
            state = dict(record.get("divergence_state") or {})
            state["days_below_high"] = boot
            state["bootstrapped_from_history"] = True
            record["divergence_state"] = state
    update_divergence_state(
        record,
        current_price=stored_price,
        fifty_two_week_high=fifty_two_week_high,
    )
    if market_data.get("days_below_high") is not None:
        record["days_below_high"] = int(market_data["days_below_high"])

    # M&A flags from auxiliary DB
    try:
        from .ma_activity import get_ma_flags

        ma_flags = get_ma_flags(symbol)
        record.update(ma_flags)
        if not ma_flags.get("m_and_a_activity"):
            record.pop("m_and_a_bid_price", None)
            record.pop("m_and_a_note", None)
            record.pop("m_and_a_board_response", None)
    except Exception:
        pass

    record["valuation_tax_breakdown"] = valuation_tax_breakdown(record)
    record["valuation_tax"] = record["valuation_tax_breakdown"]["total"]
    record["conviction_score"] = round((_safe_float(record.get("bq_raw")) or 0.0) + record["valuation_tax"], 2)
    record["yield_trap_mkt_threshold"] = market_yield_threshold(symbol, record.get("business_type"))
    # FS-score total always derived by summing fs_score_breakdown()'s rows (item 15) —
    # never a separately cached number. fs_cap_breakdown is stored for the Engine
    # Layers "FS Cap" click-through panel (item 19 — Parth hand-off data).
    record["fs_cap_breakdown"] = fs_score_breakdown(record)
    record["fs_score"] = record["fs_cap_breakdown"]["total"]
    record["fs_class"] = classify_fs(record["fs_score"])
    record["yield_trap_warning"] = is_yield_trap(record, symbol)
    record["yield_trap_breakdown"] = yield_trap_breakdown(record, symbol)
    record["last_daily_update"] = utc_now_iso()
    apply_coverage_to_record(record, market_data, raw_fetch=raw_fetch, info=coverage_info)

    # Drop non-serializable / transient enrichment fields before persist
    record.pop("price_history_series", None)

    if save:
        save_record(record, store_dir)
    return record


def modify_signal(
    ticker: str,
    technical_signal: str,
    signal_timeframe: str,
    signal_strength: float = 0.75,
    quant_model_name: str | None = None,
    long_position_near_stop: bool = False,
    signal_date: str | None = None,
    record: dict[str, Any] | None = None,
    store_dir: Path | None = None,
    persist: bool = True,
    update_layers: bool = True,
) -> SignalModification:
    symbol = sanitize_ticker(ticker)
    if record is None:
        record = load_record(symbol, store_dir)
    if record is None:
        placeholder = default_record(symbol)
        equity, asset_type, reason = is_equity_asset(placeholder, symbol)
        layers = PositionLayers()
        if not equity:
            return SignalModification(
                ticker=symbol,
                original_signal=technical_signal,
                signal_timeframe=signal_timeframe,
                verdict="NOT_APPLICABLE",
                sizing_pct=0.0,
                conviction_score=None,
                conviction_raw=None,
                fs_score=None,
                fs_class=None,
                yield_trap_warning=False,
                asset_type=asset_type,
                position_layers=layers,
                not_applicable_reason=reason,
                rationale=[reason or "Conviction Engine applies only to individual equities"],
            )
        return SignalModification(
            ticker=symbol,
            original_signal=str(technical_signal or "").upper(),
            signal_timeframe=signal_timeframe,
            verdict="NEEDS_FULL_RECALCULATION",
            sizing_pct=0.0,
            conviction_score=None,
            conviction_raw=None,
            fs_score=None,
            fs_class=None,
            yield_trap_warning=False,
            asset_type=asset_type,
            position_layers=layers,
            not_applicable_reason="No conviction record found",
            rationale=[f'Run full_recalculation("{symbol}") before scoring this signal'],
        )
    equity, asset_type, reason = is_equity_asset(record, symbol)
    layers = PositionLayers.from_dict(record.get("position_layers"))

    if not equity:
        return SignalModification(
            ticker=symbol,
            original_signal=technical_signal,
            signal_timeframe=signal_timeframe,
            verdict="NOT_APPLICABLE",
            sizing_pct=0.0,
            conviction_score=None,
            conviction_raw=None,
            fs_score=None,
            fs_class=None,
            yield_trap_warning=False,
            asset_type=asset_type,
            position_layers=layers,
            not_applicable_reason=reason,
            rationale=[reason or "Conviction Engine applies only to individual equities"],
        )

    record = daily_update(symbol, record=record, store_dir=store_dir, save=False)
    raw_score = float(record.get("conviction_score", 0.0) or 0.0)
    fs_class = str(record.get("fs_class") or classify_fs(record.get("fs_score")))
    final_score, cap_reason = apply_fs_cap(raw_score, fs_class, signal_timeframe)
    # Framework coverage cap (Rohit 1 Sep, section F): an unmodelled business type is
    # scored on machinery built for a different one, so it cannot present as a
    # high-conviction buy. Applied after the FS cap and never below it.
    final_score, coverage_cap_reason = apply_framework_coverage_cap(
        final_score, record.get("business_type")
    )
    record["framework_coverage"] = has_framework_coverage(record.get("business_type"))
    record["framework_coverage_capped"] = coverage_cap_reason is not None
    yield_trap = bool(record.get("yield_trap_warning"))
    coverage_incomplete = is_coverage_incomplete(record.get("business_type"))
    rationale = [
        f"BQ {record.get('bq_raw', 0)} + valuation tax {record.get('valuation_tax', 0)} = {raw_score}",
        f"FS class {fs_class}",
    ]
    if cap_reason:
        rationale.append(cap_reason)
    if coverage_cap_reason:
        rationale.append(coverage_cap_reason)
    supply_flag = (record.get("manual_overrides") or {}).get("supply_constraint_flag")
    if supply_flag:
        # Item 9 (Q8 answer): informational only, lands in rationale the same way TAM
        # sourcing citations do — never a score input. Set via manual_overrides until
        # the deal-delay agent (item 20, carried forward) can derive it from transcripts.
        rationale.append(f"Supply constraint noted: {supply_flag}")

    technical_signal = str(technical_signal or "").upper()
    if technical_signal == "BUY" and signal_timeframe == "short" and long_position_near_stop:
        verdict, sizing = "CANCEL BUY", 0.0
        rationale.append("TRAILING_STOP_WARNING: long position near stop")
    elif technical_signal == "BUY":
        verdict, sizing = verdict_for_buy(final_score, record.get("fd_direction"), yield_trap, coverage_incomplete)
        # fd_direction sizing is encoded in verdict_for_buy tiers — do not double-apply fd_sizing_adj
        if (
            verdict not in {"COVERAGE INCOMPLETE"}
            and signal_timeframe == "short"
            and technical_signal == "BUY"
            and layers.core_fraction
            and final_score < 2
            and not long_position_near_stop
        ):
            verdict, sizing = "CANCEL BUY", 0.0
            rationale.append("TACTICAL_ADD_WARNING: conviction deteriorated since core opened")
    elif technical_signal == "SELL":
        # bq_raw is passed separately from conviction so the ladder can tell a quality
        # collapse from a price that has simply run (Rohit 1 Sep, C4).
        dividend_flag = record.get("dividend_cut_flag") or {}
        coverage_ratio = _safe_float(record.get("distribution_coverage_ratio"))
        dividend_cut_uncovered = bool(
            isinstance(dividend_flag, dict)
            and dividend_flag.get("triggered")
            and record.get("dividend_cut_penalty_applied") is True
            and coverage_ratio is not None
            and coverage_ratio < 1.0
        )
        verdict, sizing, sell_reason_code = verdict_for_sell(
            final_score,
            signal_timeframe,
            yield_trap,
            coverage_incomplete,
            bq_raw=_safe_float(record.get("bq_raw")),
            fs_class=fs_class,
            dividend_cut_uncovered=dividend_cut_uncovered,
        )
        record["sell_reason_code"] = sell_reason_code
        rationale.append(f"Sell reason: {sell_reason_code} (bq_raw {record.get('bq_raw')}, conviction {final_score})")
    else:
        verdict, sizing = "NOT_APPLICABLE", 0.0
        rationale.append("Unknown technical signal")

    if coverage_incomplete:
        rationale.append(
            f"Coverage incomplete: business_type '{record.get('business_type')}' is not one of the 6 calibrated types"
        )
    elif yield_trap:
        rationale.append("Yield trap hard gate fired")

    # Unverified-earnings sizing cap (Rohit 1 Sep, section B). Where more than 20% of net
    # income sits in a line the engine cannot identify, the SCORE is left exactly where
    # it lands — missing data stays neutral, per the July rule — and what gets limited is
    # how much would be bought on a number nobody has verified.
    one_off_cap = _safe_float(record.get("one_off_sizing_cap_pct"))
    if one_off_cap is not None and sizing > one_off_cap:
        rationale.append(
            f"Unverified earnings: {(record.get('one_off_unclassified_pct_of_ni') or 0) * 100:.0f}% of net income "
            f"sits in an unidentified line; sizing capped {sizing:.0f}% -> {one_off_cap:.0f}% (score unchanged)"
        )
        sizing = one_off_cap
        record["one_off_sizing_capped"] = True

    if update_layers:
        _update_position_layers(layers, verdict, sizing, technical_signal, signal_timeframe, quant_model_name, signal_date)
        record["position_layers"] = layers.to_dict()

    if persist:
        save_record(record, store_dir)

    return SignalModification(
        ticker=symbol,
        original_signal=technical_signal,
        signal_timeframe=signal_timeframe,
        verdict=verdict,
        sizing_pct=sizing,
        sell_reason_code=record.get("sell_reason_code"),
        conviction_score=round(final_score, 2),
        conviction_raw=round(raw_score, 2),
        fs_score=record.get("fs_score"),
        fs_class=fs_class,
        yield_trap_warning=yield_trap,
        coverage_incomplete=coverage_incomplete,
        business_type=record.get("business_type"),
        bq_raw=record.get("bq_raw"),
        valuation_tax=record.get("valuation_tax"),
        fd_direction=str(record.get("fd_direction") or "stable"),
        asset_type=asset_type,
        rationale=rationale,
        position_layers=layers,
        **_payload_fields(record),
    )


def _payload_fields(record: dict[str, Any]) -> dict[str, Any]:
    """Record-level fields the nightly Claude payload reads from the overlay CSV."""
    anomalies = fundamental_anomaly_flags(record)
    review = record.get("one_off_review_needed")
    return {
        "market_cap": _safe_float(record.get("market_cap")),
        "pe_ttm": _safe_float(record.get("pe_ttm")),
        "pe_ttm_adjusted": _safe_float(record.get("pe_ttm_adjusted")),
        "adjusted_eps_basis": record.get("adjusted_eps_basis"),
        "one_off_pct_of_ni": _safe_float(record.get("one_off_pct_of_ni")),
        "one_off_review_needed": bool(review) if review is not None else None,
        "pe_history_confidence": record.get("pe_history_confidence"),
        "fundamental_anomaly_flag": bool(anomalies),
        "fundamental_anomaly_reasons": ";".join(anomalies) or None,
    }


def _update_position_layers(
    layers: PositionLayers,
    verdict: str,
    sizing_pct: float,
    technical_signal: str,
    signal_timeframe: str,
    quant_model_name: str | None,
    signal_date: str | None,
) -> None:
    if technical_signal == "BUY" and verdict != "CANCEL BUY":
        target_fraction = max(0.0, min(1.0, sizing_pct / 100.0))
        if signal_timeframe == "long":
            layers.core_fraction = target_fraction
            layers.core_model = quant_model_name
            layers.core_signal_date = signal_date
        else:
            layers.tactical_fraction = max(0.0, min(target_fraction, 1.0 - layers.core_fraction))
            layers.tactical_model = quant_model_name
            layers.tactical_signal_date = signal_date
        return

    if technical_signal == "SELL":
        if verdict == "HARD EXIT":
            layers.core_fraction = 0.0
            layers.tactical_fraction = 0.0
            return
        if signal_timeframe == "short":
            layers.tactical_fraction = 0.0
            return
        if verdict == "PAUSE SELL":
            layers.core_fraction *= 0.70
        elif verdict == "PARTIAL EXIT":
            layers.core_fraction *= 0.50
        elif verdict == "FULL EXIT":
            layers.core_fraction = 0.0
            layers.tactical_fraction = 0.0


def apply_to_signal(
    signal: QuantSignal | pd.Series | dict[str, Any],
    store_dir: Path | None = None,
    persist: bool = False,
    update_layers: bool = False,
) -> dict[str, Any]:
    quant_signal = signal if isinstance(signal, QuantSignal) else normalize_signal_row(signal)
    modification = modify_signal(
        ticker=quant_signal.symbol,
        technical_signal=quant_signal.technical_signal,
        signal_timeframe=quant_signal.signal_timeframe,
        signal_strength=quant_signal.signal_strength,
        quant_model_name=f"{quant_signal.function_name}_{quant_signal.interval}",
        signal_date=quant_signal.signal_date,
        store_dir=store_dir,
        persist=persist,
        update_layers=update_layers and str(quant_signal.status).lower() == "open",
    )
    return modification.to_dict()


def apply_to_signal_file(
    file_path: Path | str,
    store_dir: Path | None = None,
    save_output: bool = False,
    update_layers: bool = False,
) -> pd.DataFrame:
    path = Path(file_path)
    df = load_signal_file(path)
    if df.empty:
        return df

    signals = normalize_signal_dataframe(df, source_file=path)
    overlays = [
        apply_to_signal(signal, store_dir=store_dir, persist=update_layers, update_layers=update_layers)
        for signal in signals
    ]
    overlay_df = pd.DataFrame(overlays)
    result = pd.concat([df.reset_index(drop=True), overlay_df.reset_index(drop=True)], axis=1)

    if save_output:
        write_dataframe_csv_atomic_guarded(result, overlay_path(path))
    return result


def run_daily_universe(tickers: list[str], store_dir: Path | None = None) -> dict[str, list[str]]:
    alert_map: dict[str, list[str]] = {}
    for ticker in tickers:
        record = daily_update(ticker, store_dir=store_dir)
        flags: list[str] = []
        yield_breakdown = record.get("yield_trap_breakdown") or {}
        if record.get("yield_trap_warning"):
            flags.append("yield_trap")
        elif yield_breakdown.get("watching"):
            # Item 19 (Parth hand-off): distinguish confirmed-fired from
            # watching-but-not-fired so the Yield-Traps panel count matches its list.
            flags.append("yield_trap_watching")
        if yield_breakdown.get("basis_conflict"):
            # Trap verdict decided by forward-vs-trailing dividend alone (spec gap 4).
            flags.append("dividend_basis_conflict")
        if record.get("fs_class") in {"weak", "moderate_low"}:
            flags.append(f"fs_{record.get('fs_class')}")
        if (record.get("conviction_score") or 0) < 2:
            flags.append("low_conviction")
        if record.get("pe_history_insufficient"):
            flags.append("pe_history_insufficient")
        elif record.get("pe_history_confidence") == "provisional":
            flags.append("pe_history_provisional")
        if record.get("pe_history_thin"):
            flags.append("pe_history_thin")
        if is_coverage_incomplete(record.get("business_type")):
            flags.append("coverage_incomplete")
        # Recalc-worthy flags (items 7-8): surfaced here for manual review /
        # queueing rather than auto-triggering full_recalculation() from inside the
        # lightweight daily pass, matching how pe_history_insufficient is handled.
        buyback_flag = record.get("buyback_suspension_flag") or {}
        if isinstance(buyback_flag, dict) and buyback_flag.get("triggered"):
            flags.append("buyback_suspension_needs_recalc")
        dividend_flag = record.get("dividend_cut_flag") or {}
        if isinstance(dividend_flag, dict) and dividend_flag.get("triggered"):
            flags.append("dividend_cut_needs_recalc")
        if record.get("revenue_miss_gt_10pct"):
            flags.append("revenue_miss_needs_recalc")
        if flags:
            alert_map[sanitize_ticker(ticker)] = flags
    return alert_map


def generate_daily_report(alert_map: dict[str, list[str]] | None = None, records: list[dict[str, Any]] | None = None) -> str:
    alert_map = alert_map or {}
    records = records or []
    lines = ["Conviction Engine Daily Report", ""]
    if records:
        scored_records = [record for record in records if record.get("conviction_score") is not None]
        strong = sum(1 for record in scored_records if record.get("conviction_score", 0) >= 5)
        weak = sum(1 for record in scored_records if record.get("conviction_score", 0) < 2)
        lines.append(f"Universe size: {len(records)}")
        lines.append(f"Scored equities: {len(scored_records)}")
        lines.append(f"Strong conviction names: {strong}")
        lines.append(f"Weak / cancel-buy names: {weak}")
        lines.append("")
    if not alert_map:
        lines.append("No fundamental alerts.")
    else:
        lines.append("Alerts:")
        for ticker, flags in sorted(alert_map.items()):
            lines.append(f"- {ticker}: {', '.join(flags)}")
    return "\n".join(lines)


def update_overrides(
    ticker: str,
    updates: dict[str, Any],
    recompute: bool = True,
    store_dir: Path | None = None,
) -> dict[str, Any]:
    record = load_or_create_record(ticker, store_dir)
    record["manual_overrides"] = {**record.get("manual_overrides", {}), **updates}
    if recompute:
        components = compute_bq_components(record, record["manual_overrides"])
        record["bq_components"] = components
        record["bq_raw"] = float(record["manual_overrides"].get("bq_raw", calculate_bq_raw(components)))
        record["fs_quality_base"] = round(50 + (record["bq_raw"] * 2.5), 2)
        record = daily_update(ticker, record=record, store_dir=store_dir, save=False)
    save_record(record, store_dir)
    return record

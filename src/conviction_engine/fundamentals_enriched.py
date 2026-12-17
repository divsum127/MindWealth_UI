"""Enriched fundamentals extraction from yfinance financial statements."""

from __future__ import annotations

import logging
import time
from typing import Any

import pandas as pd

from .bq_scoring import (
    detect_divergence_signal,
    score_balance_sheet_v6,
    score_deal_delay_risk,
    score_debt_maturity_risk,
    score_macro_tailwind,
    score_margin_quality_cyclical,
)
from .dividend_series import declared_annual_dividends
from .dividend_yield import compute_dividend_yield_stats
from .fd_votes import compute_fd_votes
from .pe_history_core import (  # re-exported: existing `from .fundamentals_enriched import ...` callers keep working
    PE_HISTORY_MAX_STORED_POINTS,
    PE_HISTORY_TARGET_YEARS,
    compute_pe_history,
    reconstruct_quarterly_eps_from_net_income,
)
from .pe_history_fmp import fetch_pe_history_fmp, is_us_ticker
from .pe_history_sec import FOREIGN_PRIVATE_ISSUER_ALIASES, fetch_pe_history_sec
from .scoring import (
    BusinessType,
    _float_or_none,
    _normalise_dividend_yield,
    _score_insider,
    _score_reinvestment,
    score_manual,
    threshold_profile,
)

logger = logging.getLogger(__name__)

WACC_BY_TYPE = {
    BusinessType.INCOME.value: 0.055,
    BusinessType.COMPOUNDER.value: 0.075,
    BusinessType.CYCLICAL.value: 0.09,
    BusinessType.SAAS.value: 0.10,
    BusinessType.BANK.value: 0.09,  # item 3: cost-of-equity proxy for the roic_wacc_spread substitution
    BusinessType.HIGH_MARGIN_HARDWARE.value: 0.09,
    BusinessType.UNKNOWN.value: 0.08,
}

NET_DEBT_SAFE = {
    BusinessType.SAAS.value: 0.0,
    BusinessType.COMPOUNDER.value: 1.5,
    BusinessType.INCOME.value: 2.5,
    BusinessType.CYCLICAL.value: 1.0,
    BusinessType.UNKNOWN.value: 1.5,
}

NET_DEBT_CONCERN = {
    BusinessType.SAAS.value: 1.5,
    BusinessType.COMPOUNDER.value: 3.0,
    BusinessType.INCOME.value: 5.0,
    BusinessType.CYCLICAL.value: 3.5,
    BusinessType.UNKNOWN.value: 3.0,
}

NET_DEBT_DANGER = {
    BusinessType.SAAS.value: 5.0,
    BusinessType.COMPOUNDER.value: 5.0,
    BusinessType.INCOME.value: 7.0,
    BusinessType.CYCLICAL.value: 3.5,
    BusinessType.UNKNOWN.value: 5.0,
}


def _safe_dict(value: Any) -> dict[str, Any]:
    if not value:
        return {}
    try:
        return dict(value)
    except Exception:
        return {}


def _first_not_none(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def _df_row(df: pd.DataFrame | None, *row_labels: str) -> float | None:
    """Return the latest column value for the first matching income/balance/cashflow row.

    yfinance quarterly statement columns are newest-first — ``sort_index()`` before slicing
    so ``iloc[-1]`` is always the latest quarter regardless of raw column order (same bug class
    fixed for ``revenue_growth_yoy`` — see job-status 2026-07-22).
    """
    if df is None or df.empty:
        return None
    for label in row_labels:
        if label not in df.index:
            continue
        row = df.loc[label].dropna().sort_index()
        if row.empty:
            continue
        val = row.iloc[-1]
        if pd.isna(val):
            continue
        try:
            return float(val)
        except (TypeError, ValueError):
            continue
    return None


def _df_ttm_sum(df: pd.DataFrame | None, *row_labels: str, periods: int = 4) -> float | None:
    """Sum the most recent ``periods`` quarters. See ``_df_row`` for the sort-order rationale."""
    if df is None or df.empty:
        return None
    for label in row_labels:
        if label not in df.index:
            continue
        row = df.loc[label].dropna().sort_index()
        if len(row) < 1:
            continue
        chunk = row.iloc[-periods:]
        try:
            return float(chunk.sum())
        except (TypeError, ValueError):
            continue
    return None


def fetch_yfinance_enriched(ticker: str, max_attempts: int = 3) -> dict[str, Any]:
    import yfinance as yf

    symbol = ticker.upper().strip()
    result: dict[str, Any] = {
        "ticker": symbol,
        "info": {},
        "fast_info": {},
        "errors": [],
    }

    yt = None
    last_exc: str | None = None
    for attempt in range(max_attempts):
        try:
            yt = yf.Ticker(symbol)
            break
        except Exception as exc:
            last_exc = str(exc)
            time.sleep(0.6 * (attempt + 1))
    if yt is None:
        result["errors"].append(f"Ticker init failed after {max_attempts}: {last_exc}")
        return result

    for attempt in range(max_attempts):
        try:
            result["info"] = _safe_dict(getattr(yt, "info", {}) or {})
            if result["info"] and len(result["info"]) > 2:
                break
        except Exception as exc:
            result["errors"].append(f"info attempt {attempt + 1}: {exc}")
        time.sleep(0.5 * (attempt + 1))
    if not result["info"]:
        result["errors"].append("info: empty after retries")

    try:
        result["fast_info"] = _safe_dict(getattr(yt, "fast_info", {}) or {})
    except Exception as exc:
        result["errors"].append(f"fast_info: {exc}")

    try:
        hist = yt.history(period="max", auto_adjust=False)
        if not hist.empty and "Close" in hist.columns:
            close = hist["Close"].dropna()
            if close.index.tz is not None:
                close.index = close.index.tz_localize(None)
            result["price_history"] = close
            # Splits since listing: Yahoo prices are adjusted for them and SEC EPS is
            # not, so the SEC P/E history divides each EPS by the splits after it.
            if "Stock Splits" in hist.columns:
                splits = hist["Stock Splits"]
                splits = splits[splits.fillna(0) > 0]
                if splits.index.tz is not None:
                    splits.index = splits.index.tz_localize(None)
                result["splits"] = splits
    except Exception as exc:
        result["errors"].append(f"history: {exc}")

    try:
        divs = getattr(yt, "dividends", pd.Series(dtype=float))
        if divs is not None and not divs.empty:
            if divs.index.tz is not None:
                divs.index = divs.index.tz_localize(None)
            result["dividends"] = divs
    except Exception as exc:
        result["errors"].append(f"dividends: {exc}")

    for stmt_name, attr in [
        ("quarterly_income", "quarterly_income_stmt"),
        ("quarterly_balance", "quarterly_balance_sheet"),
        ("quarterly_cashflow", "quarterly_cashflow"),
        # Annual statements are the only income statement that exists for semi-annual
        # filers: NZX and ASX names report half-yearly, and yfinance returns an empty
        # `quarterly_income_stmt` for them. Without this the adjusted-EPS work simply
        # never ran on the very names it was built for -- SPK.NZ being Rohit's own
        # worked example (26 Aug, conviction spec gap 1).
        ("annual_income", "income_stmt"),
        # Annual cash flow: the only place a prior-year buyback comparator can come
        # from. yfinance returns about five quarterly columns, never the eight needed
        # to put a trailing year beside the year before it, so the buyback-suspension
        # trigger was structurally unable to fire for any ticker (Rohit 1 Sep, E4).
        ("annual_cashflow", "cashflow"),
    ]:
        try:
            df = getattr(yt, attr, None)
            if df is not None and not df.empty:
                result[stmt_name] = df
        except Exception as exc:
            result["errors"].append(f"{stmt_name}: {exc}")

    return result


def _normalize_ratio(value: float | None) -> float | None:
    """Normalize yfinance ratios that may be percent-like (>5) or decimal."""
    if value is None:
        return None
    v = float(value)
    if abs(v) > 5:
        return v / 100.0
    return v


def compute_fd_direction(
    revenue_growth: float | None,
    eps_growth: float | None,
    margin_trend: float | None,
) -> str:
    """Legacy 3-signal FD; prefer compute_fd_votes for v6."""
    positive = 0
    negative = 0
    if revenue_growth is not None:
        if revenue_growth > 0.02:
            positive += 1
        elif revenue_growth < -0.02:
            negative += 1
    if eps_growth is not None:
        if eps_growth > 0.05:
            positive += 1
        elif eps_growth < -0.05:
            negative += 1
    if margin_trend is not None:
        if margin_trend > 0.01:
            positive += 1
        elif margin_trend < -0.01:
            negative += 1
    if positive > negative:
        return "positive"
    if negative > positive:
        return "negative"
    return "stable"


def score_balance_sheet(net_debt_ebitda: float | None, business_type: str) -> float:
    if net_debt_ebitda is None:
        return 0.0
    safe = NET_DEBT_SAFE.get(threshold_profile(business_type), NET_DEBT_SAFE[BusinessType.UNKNOWN.value])
    concern = NET_DEBT_CONCERN.get(threshold_profile(business_type), NET_DEBT_CONCERN[BusinessType.UNKNOWN.value])
    danger = NET_DEBT_DANGER.get(threshold_profile(business_type), NET_DEBT_DANGER[BusinessType.UNKNOWN.value])
    if net_debt_ebitda <= safe:
        return 1.0
    if net_debt_ebitda <= concern:
        return 0.0
    if net_debt_ebitda <= danger:
        return -1.0
    return -2.0


def score_margin_quality(
    business_type: str,
    revenue_growth: float | None,
    fcf_margin: float | None,
    distribution_coverage: float | None,
    gross_margin: float | None,
    fundamentals: dict[str, Any] | None = None,
) -> float:
    if business_type == BusinessType.BANK.value:
        from .bank_valuation import score_bank_margin_quality

        return score_bank_margin_quality(fundamentals or {})
    if threshold_profile(business_type) == BusinessType.INCOME.value and distribution_coverage is not None:
        if distribution_coverage > 2.0:
            return 2.0
        if distribution_coverage >= 1.2:
            return 0.0
        return -1.0
    if business_type == BusinessType.CYCLICAL.value:
        return score_margin_quality_cyclical(fcf_margin, revenue_growth)
    rule_of_40 = ((revenue_growth or 0) + (fcf_margin or 0)) * 100
    if rule_of_40 >= 40:
        return 2.0
    if rule_of_40 >= 25:
        return 1.0
    if rule_of_40 >= 10:
        return 0.0
    if fcf_margin is not None and fcf_margin < 0:
        return -1.0
    if gross_margin is not None and gross_margin >= 0.40:
        return 0.5
    return 0.0


def score_revenue_quality(gross_margin: float | None, fcf_margin: float | None) -> float:
    if gross_margin is None and fcf_margin is None:
        return 0.0
    score = 0.0
    if gross_margin is not None:
        if gross_margin >= 0.50:
            score += 2.0
        elif gross_margin >= 0.35:
            score += 1.0
    if fcf_margin is not None:
        if fcf_margin >= 0.15:
            score += 1.0
        elif fcf_margin >= 0.05:
            score += 0.5
    return min(2.0, max(-2.0, score))


def score_growth_trajectory(revenue_growth: float | None, revenue_accel: bool | None) -> float:
    if revenue_growth is None:
        return 0.0
    if revenue_accel:
        if revenue_growth >= 0.20:
            return 2.0
        if revenue_growth >= 0.10:
            return 1.0
        if revenue_growth >= 0.03:
            return 0.0
        return -1.0
    if revenue_growth >= 0.15:
        return 2.0
    if revenue_growth >= 0.05:
        return 1.0
    if revenue_growth >= 0.0:
        return 0.0
    return -1.0


def score_roic_spread(roic: float | None, business_type: str) -> float:
    if roic is None:
        return 0.0
    wacc = WACC_BY_TYPE.get(threshold_profile(business_type), WACC_BY_TYPE[BusinessType.UNKNOWN.value])
    spread = roic - wacc
    if spread >= 0.05:
        return 2.0
    if spread >= 0.02:
        return 1.0
    if spread > 0:
        return 0.0
    if spread >= -0.02:
        return -1.0
    return -2.0


def score_gross_margin_trend(margin_trend: float | None) -> float:
    if margin_trend is None:
        return 0.0
    if margin_trend >= 0.02:
        return 1.0
    if margin_trend <= -0.02:
        return -1.0
    return 0.0


def compute_bq_components_auto(
    fundamentals: dict[str, Any],
    business_type: str,
    overrides: dict[str, Any] | None = None,
) -> dict[str, float]:
    overrides = overrides or {}
    if isinstance(overrides.get("bq_components"), dict):
        return {str(k): float(v) for k, v in overrides["bq_components"].items()}

    rev_g = _float_or_none(fundamentals.get("revenue_growth"))
    fcf_m = _float_or_none(fundamentals.get("fcf_margin"))
    gross_m = _float_or_none(fundamentals.get("gross_margin"))
    nd_ebitda = _float_or_none(fundamentals.get("net_debt_ebitda"))
    roic = _float_or_none(_first_not_none(fundamentals.get("roic"), fundamentals.get("roic_proxy")))
    dist_cov = _float_or_none(fundamentals.get("distribution_coverage_ratio"))
    margin_trend = _float_or_none(fundamentals.get("gross_margin_trend"))
    rev_accel = fundamentals.get("revenue_accelerating")

    insider_val = overrides.get("insider_ownership", fundamentals.get("insider_pct"))
    reinvest_val = overrides.get("reinvestment_runway", fundamentals.get("reinvestment_runway"))

    bs_score, debt_purpose = score_balance_sheet_v6(fundamentals, business_type, overrides)
    fundamentals["debt_purpose"] = debt_purpose

    ceo_score = score_manual("ceo_quality_score", overrides)
    if overrides.get("ceo_quality_score") is None:
        from .ceo_quality import compute_ceo_quality_score

        ceo_score, ceo_detail = compute_ceo_quality_score(
            {"ticker": fundamentals.get("ticker"), **fundamentals},
            overrides,
        )
        if ceo_detail:
            overrides.setdefault("ceo_quality_detail", ceo_detail)

    moat_score = score_manual("competitive_moat_score", overrides)
    if overrides.get("competitive_moat_score") is None and isinstance(overrides.get("competitive_moat_detail"), dict):
        from .agent_dims import analyst_score_to_bq

        moat_detail = overrides["competitive_moat_detail"]
        confidence = _float_or_none(moat_detail.get("confidence"))
        if confidence is None or confidence >= 0.7:
            moat_score = analyst_score_to_bq(_float_or_none(moat_detail.get("score_0_10")))

    cap_score = score_manual("mgmt_alloc_score", overrides)
    if overrides.get("mgmt_alloc_score") is None:
        from .capital_allocation import score_capital_allocation

        cap_score, cap_detail = score_capital_allocation(fundamentals, overrides)
        if cap_detail:
            fundamentals["capital_allocation_detail"] = cap_detail

    from .capital_allocation import (
        combined_capital_return_penalty,
        detect_buyback_suspension,
        detect_dividend_cut,
    )

    buyback_flag = detect_buyback_suspension(fundamentals)
    dividend_flag = detect_dividend_cut(fundamentals)

    # Rohit 1 Sep, C3: the corrected dividend-cut calculation must be shown as a
    # universe diff before the one-time scoring rollout is enabled. Keep calculating
    # and persisting candidates, but default their contribution to zero. The current
    # override is the controlled-run mechanism for that global rollout decision; it is
    # not intended to require Rohit to approve every verified cut individually.
    apply_dividend_cut_penalty = overrides.get("apply_dividend_cut_penalty") is True
    dividend_flag_for_scoring = (
        dividend_flag
        if apply_dividend_cut_penalty
        else {**dividend_flag, "penalty": 0.0}
    )
    capital_return_penalty = combined_capital_return_penalty(
        buyback_flag, dividend_flag_for_scoring
    )
    fundamentals["buyback_suspension_flag"] = buyback_flag
    fundamentals["dividend_cut_flag"] = dividend_flag
    fundamentals["dividend_cut_penalty_applied"] = apply_dividend_cut_penalty
    fundamentals["dividend_cut_penalty_pending_approval"] = bool(
        dividend_flag.get("triggered") and not apply_dividend_cut_penalty
    )

    div_flag = overrides.get("divergence_signal")
    if div_flag is None:
        div_flag = detect_divergence_signal(
            current_price=_float_or_none(fundamentals.get("price")),
            fifty_two_week_high=_float_or_none(fundamentals.get("fifty_two_week_high")),
            price_history=fundamentals.get("price_history_series"),
            days_below_high=fundamentals.get("days_below_high"),
            fd_direction=str(overrides.get("fd_direction") or fundamentals.get("fd_direction") or "stable"),
            ticker=str(fundamentals.get("ticker") or ""),
        )

    return {
        "revenue_quality": score_revenue_quality(gross_m, fcf_m),
        "growth_trajectory": score_growth_trajectory(rev_g, rev_accel if isinstance(rev_accel, bool) else None),
        "margin_quality": score_margin_quality(business_type, rev_g, fcf_m, dist_cov, gross_m, fundamentals),
        "balance_sheet": bs_score,
        "roic_wacc_spread": score_roic_spread(roic, business_type),
        "gross_margin_trend": score_gross_margin_trend(margin_trend),
        "debt_maturity_risk": score_debt_maturity_risk(fundamentals, business_type, overrides),
        "ceo_quality": ceo_score,
        "mgmt_capital_allocation": cap_score,
        "competitive_moat": moat_score,
        "macro_tailwind": score_macro_tailwind(overrides),
        "divergence_signal": 2.0 if div_flag else 0.0,
        "deal_delay_risk": score_deal_delay_risk(overrides),
        "insider_ownership": _score_insider(insider_val),
        "reinvestment_runway": _score_reinvestment(reinvest_val),
        "capital_return_flags": capital_return_penalty,
    }


def build_fundamentals_from_raw(raw: dict[str, Any]) -> dict[str, Any]:
    info = raw.get("info", {})
    fast = raw.get("fast_info", {})
    errors = list(raw.get("errors", []))

    price = _float_or_none(
        _first_not_none(
            fast.get("last_price"),
            fast.get("lastPrice"),
            info.get("currentPrice"),
            info.get("regularMarketPrice"),
            info.get("previousClose"),
        )
    )
    market_cap = _float_or_none(_first_not_none(fast.get("market_cap"), fast.get("marketCap"), info.get("marketCap")))

    q_inc = raw.get("quarterly_income")
    q_bal = raw.get("quarterly_balance")
    q_cf = raw.get("quarterly_cashflow")
    annual_inc = raw.get("annual_income")

    # Statement availability, recorded rather than inferred (Rohit 1 Sep, G2). An empty
    # quarterly income statement used to be indistinguishable from a statement with no
    # one-off items, so the adjusted-EPS work silently produced nothing for every
    # semi-annual filer for a year. Nothing raises here — a missing statement is a real
    # state for 78 of the 196 names in the universe, not an exception — but it is now
    # named, counted and reportable per ticker instead of being invisible.
    def _frame_cols(frame: Any) -> int:
        return 0 if frame is None or getattr(frame, "empty", True) else int(len(frame.columns))

    statement_coverage = {
        "quarterly_income_cols": _frame_cols(q_inc),
        "quarterly_balance_cols": _frame_cols(q_bal),
        "quarterly_cashflow_cols": _frame_cols(q_cf),
        "annual_income_cols": _frame_cols(annual_inc),
    }
    statement_coverage["quarterly_income_empty"] = statement_coverage["quarterly_income_cols"] == 0
    # Eight quarters are needed to compare a trailing year of buyback spend against the
    # year before it; yfinance commonly returns five, which is why that comparator was
    # null for half the universe and the buyback-suspension trigger could never fire.
    statement_coverage["cashflow_prior_year_available"] = statement_coverage["quarterly_cashflow_cols"] >= 8
    missing = [name for name, cols in statement_coverage.items() if name.endswith("_cols") and cols == 0]
    if missing:
        ticker_label = raw.get("ticker") or info.get("symbol") or "?"
        logger.warning(
            "[statement_coverage] %s: empty statements from the feed: %s",
            ticker_label, ", ".join(sorted(missing)),
        )
        errors.extend(f"empty_statement:{name[:-5]}" for name in sorted(missing))
    shares = _float_or_none(
        _first_not_none(info.get("sharesOutstanding"), info.get("impliedSharesOutstanding"))
    )

    fundamentals: dict[str, Any] = {
        "ticker": raw.get("ticker"),
        "quote_type": info.get("quoteType"),
        "price": price,
        "market_cap": market_cap,
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "payout_ratio": _float_or_none(info.get("payoutRatio")),
        "revenue_growth": _float_or_none(info.get("revenueGrowth")),
        "gross_margin": _float_or_none(info.get("grossMargins")),
    }

    revenue_ttm = _df_ttm_sum(q_inc, "Total Revenue", "Revenue", "Operating Revenue")
    gross_profit_ttm = _df_ttm_sum(q_inc, "Gross Profit")
    net_income_ttm = _df_ttm_sum(q_inc, "Net Income", "Net Income Common Stockholders")
    ebitda_ttm = _df_ttm_sum(q_inc, "EBITDA", "Normalized EBITDA")
    operating_cf_ttm = _df_ttm_sum(q_cf, "Operating Cash Flow", "Total Cash From Operating Activities")
    capex_ttm = _df_ttm_sum(q_cf, "Capital Expenditure")

    total_debt = _df_row(q_bal, "Total Debt", "Long Term Debt And Capital Lease Obligation", "Long Term Debt")
    total_cash = _df_row(q_bal, "Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments")

    # Stored for `net_income_ttm`-based OEY substitution (banks, item 3) and the
    # bank P/TBV valuation module (item 3) / hardware EV/EBITDA driver (item 4).
    fundamentals["net_income_ttm"] = net_income_ttm
    if ebitda_ttm and ebitda_ttm > 0:
        fundamentals["ebitda_ttm"] = ebitda_ttm
    elif _float_or_none(info.get("ebitda")):
        fundamentals["ebitda_ttm"] = _float_or_none(info.get("ebitda"))

    # Bank-specific balance-sheet fields (item 3): equity/assets ratio + tangible
    # book value. Harmless no-ops for non-bank tickers (fields just stay unused).
    stockholders_equity = _df_row(q_bal, "Stockholders Equity", "Total Stockholder Equity", "Common Stock Equity")
    total_assets = _df_row(q_bal, "Total Assets")
    goodwill = _df_row(q_bal, "Goodwill")
    other_intangibles = _df_row(q_bal, "Other Intangible Assets", "Intangible Assets Excluding Goodwill", "Intangible Assets")
    if stockholders_equity is not None:
        fundamentals["stockholders_equity"] = stockholders_equity
    if total_assets is not None:
        fundamentals["total_assets"] = total_assets
    if goodwill is not None:
        fundamentals["goodwill"] = goodwill
    if other_intangibles is not None:
        fundamentals["other_intangible_assets"] = other_intangibles
    book_value_per_share = _float_or_none(info.get("bookValue"))
    if book_value_per_share is not None:
        fundamentals["book_value_per_share"] = book_value_per_share

    # Bank income-statement substitutions (item 3): efficiency ratio inputs. yfinance
    # exposes these row labels only for bank-classified tickers' quarterly statements;
    # missing for everyone else, which is fine (score functions return neutral 0.0).
    noninterest_expense_ttm = _df_ttm_sum(q_inc, "Non Interest Expense", "Noninterest Expense", "Total Non Interest Expense")
    net_interest_income_ttm = _df_ttm_sum(q_inc, "Net Interest Income")
    noninterest_income_ttm = _df_ttm_sum(q_inc, "Non Interest Income", "Noninterest Income", "Total Non Interest Income")
    if noninterest_expense_ttm is not None:
        fundamentals["noninterest_expense_ttm"] = noninterest_expense_ttm
    if net_interest_income_ttm is not None:
        fundamentals["net_interest_income_ttm"] = net_interest_income_ttm
    if noninterest_income_ttm is not None:
        fundamentals["noninterest_income_ttm"] = noninterest_income_ttm

    # Revenue-miss full_recalculation trigger (item 8, Q7 answer): reuses the same
    # yfinance analyst estimate field already wired for the fd_direction EPS-revisions
    # vote — no new data source. Purely a flag; no new scoring dimension (growth_
    # trajectory / fd_direction already pick up the consequence once recalculated).
    analyst_revenue_estimate = _float_or_none(info.get("revenueEstimate"))
    if analyst_revenue_estimate and revenue_ttm and revenue_ttm > 0:
        miss_pct = (analyst_revenue_estimate - revenue_ttm) / abs(analyst_revenue_estimate)
        fundamentals["revenue_estimate_current"] = analyst_revenue_estimate
        fundamentals["revenue_miss_pct"] = round(miss_pct, 4)
        fundamentals["revenue_miss_gt_10pct"] = bool(miss_pct > 0.10)

    if revenue_ttm and revenue_ttm > 0:
        info_revenue = _float_or_none(info.get("totalRevenue"))
        estimate = _float_or_none(info.get("revenueEstimate"))
        candidates = [v for v in (estimate, revenue_ttm, info_revenue) if v and v > 0]
        fwd_revenue = max(candidates) if candidates else revenue_ttm
        if info_revenue and info_revenue > 0:
            ratio = revenue_ttm / info_revenue
            # Statement TTM can be wrong currency/units for ADRs; trust info when far off.
            if ratio > 3.0 or ratio < 0.33:
                fwd_revenue = info_revenue
        fundamentals["fwd_revenue_stored"] = fwd_revenue
        if gross_profit_ttm is not None:
            fundamentals["gross_margin_computed"] = round(gross_profit_ttm / revenue_ttm, 6)

    if total_debt is not None or total_cash is not None:
        fundamentals["total_debt"] = total_debt
        fundamentals["cash_and_equivalents"] = total_cash
        fundamentals["net_debt_stored"] = (total_debt or 0.0) - (total_cash or 0.0)

    st_debt = _df_row(
        q_bal,
        "Current Debt",
        "Short Long Term Debt",
        "Current Portion of Long Term Debt",
    )
    if st_debt is not None and total_debt and total_debt > 0:
        fundamentals["short_term_debt_pct"] = round(st_debt / total_debt, 4)

    if operating_cf_ttm is not None and capex_ttm is not None:
        fundamentals["fcf_ttm"] = operating_cf_ttm + capex_ttm
        fundamentals["capex_ttm"] = capex_ttm
    else:
        fcf = _float_or_none(_first_not_none(info.get("freeCashflow"), info.get("freeCashFlow")))
        if not fcf or fcf <= 0:
            if q_cf is not None and "Free Cash Flow" in getattr(q_cf, "index", []):
                fcf = _df_ttm_sum(q_cf, "Free Cash Flow")
            if (not fcf or fcf <= 0) and operating_cf_ttm is not None and capex_ttm is not None:
                fcf = operating_cf_ttm - abs(capex_ttm)
        fundamentals["fcf_ttm"] = fcf

    fundamentals["revenue_ttm"] = revenue_ttm
    if revenue_ttm and revenue_ttm > 0:
        fundamentals["capex_ttm"] = fundamentals.get("capex_ttm") or capex_ttm

    fcf = fundamentals.get("fcf_ttm")
    rev_base = revenue_ttm or _float_or_none(info.get("totalRevenue"))
    if fcf is not None and rev_base and rev_base > 0:
        fundamentals["fcf_margin"] = round(fcf / rev_base, 6)

    # Prior-year FCF for FD vote 3
    if q_cf is not None:
        ocf_prior = _df_ttm_sum(q_cf, "Operating Cash Flow", "Total Cash From Operating Activities", periods=4)
        capex_prior = _df_ttm_sum(q_cf, "Capital Expenditure", periods=4)
        if ocf_prior is not None and capex_prior is not None and len(q_cf.columns) >= 8:
            try:
                ocf_row = q_cf.loc["Operating Cash Flow"] if "Operating Cash Flow" in q_cf.index else q_cf.loc["Total Cash From Operating Activities"]
                capex_row = q_cf.loc["Capital Expenditure"]
                # yfinance columns are newest-first; sort ascending so iloc[-4:] is the current
                # TTM quarter set and iloc[-8:-4] is the same four quarters one year prior.
                ocf_sorted = ocf_row.dropna().sort_index()
                capex_sorted = capex_row.dropna().sort_index()
                if len(ocf_sorted) >= 8:
                    fcf_prior = float(ocf_sorted.iloc[-8:-4].sum() + capex_sorted.iloc[-8:-4].sum())
                    fundamentals["fcf_prior_year"] = fcf_prior
                    if fcf is not None and fcf_prior and fcf_prior > 0:
                        fundamentals["fcf_growth_yoy"] = (fcf - fcf_prior) / abs(fcf_prior)
                    rev_prior = None
                    if q_inc is not None:
                        for label in ("Total Revenue", "Revenue", "Operating Revenue"):
                            if label in q_inc.index and len(q_inc.loc[label].dropna()) >= 8:
                                rev_prior = float(q_inc.loc[label].dropna().sort_index().iloc[-8:-4].sum())
                                break
                    if rev_prior and rev_prior > 0 and fcf_prior:
                        fundamentals["fcf_margin_prior"] = round(fcf_prior / rev_prior, 6)
            except Exception:
                pass

    if ebitda_ttm and ebitda_ttm > 0 and fundamentals.get("net_debt_stored") is not None:
        fundamentals["net_debt_ebitda"] = round(fundamentals["net_debt_stored"] / ebitda_ttm, 4)
    elif info.get("ebitda"):
        ebitda_info = _float_or_none(info.get("ebitda"))
        if ebitda_info and ebitda_info > 0 and fundamentals.get("net_debt_stored") is not None:
            fundamentals["net_debt_ebitda"] = round(fundamentals["net_debt_stored"] / ebitda_info, 4)

    fundamentals["eps_ttm"] = _float_or_none(info.get("trailingEps"))
    if not fundamentals["eps_ttm"] or fundamentals["eps_ttm"] <= 0:
        if net_income_ttm and shares and shares > 0:
            fundamentals["eps_ttm"] = net_income_ttm / shares
    fundamentals["eps_fwd"] = _float_or_none(info.get("forwardEps"))
    fundamentals["eps_estimate_current"] = fundamentals["eps_fwd"]

    shares_now = shares
    shares_prior = None
    if q_bal is not None:
        for label in ("Ordinary Shares Number", "Share Issued", "Common Stock Shares Outstanding"):
            if label not in getattr(q_bal, "index", []):
                continue
            sh_series = q_bal.loc[label].dropna().sort_index()
            if len(sh_series) >= 1:
                shares_now = float(sh_series.iloc[-1])
            if len(sh_series) >= 5:
                shares_prior = float(sh_series.iloc[-5])
            elif len(sh_series) >= 4:
                shares_prior = float(sh_series.iloc[0])
            break
    fundamentals["shares_outstanding_now"] = shares_now
    fundamentals["shares_outstanding_12m_ago"] = shares_prior
    if shares_now and shares_prior and shares_prior > 0:
        fundamentals["shares_outstanding_change_pct"] = round((shares_now - shares_prior) / shares_prior, 4)

    from .bank_valuation import compute_tangible_book_value

    tbv = compute_tangible_book_value(fundamentals)
    if tbv is not None:
        fundamentals["tangible_book_value"] = tbv

    # Buyback-suspension flag inputs (item 7): dollar-spend TTM vs the TTM one year
    # prior, same 8-quarter windowing pattern already used for fcf_prior_year. This is
    # a *spend*-based signal, distinct from the existing share-count-based buyback
    # vote in fd_votes.py (that vote is unaffected and keeps running as-is).
    BUYBACK_ROWS = ("Repurchase Of Capital Stock", "Repurchase Of Common Stock")
    buyback_basis = None
    if q_cf is not None:
        for label in BUYBACK_ROWS:
            if label not in getattr(q_cf, "index", []):
                continue
            try:
                buyback_row = q_cf.loc[label].dropna().sort_index()
                if len(buyback_row) >= 4:
                    # Cash outflow is reported negative; buyback spend is the absolute value.
                    fundamentals["buyback_spend_ttm"] = abs(float(buyback_row.iloc[-4:].sum()))
                    buyback_basis = "quarterly_ttm"
                if len(buyback_row) >= 8:
                    fundamentals["buyback_spend_prior_year"] = abs(float(buyback_row.iloc[-8:-4].sum()))
            except Exception:
                pass
            break

    # The prior-year comparator needs eight quarters and yfinance returns about five for
    # roughly half the universe, so it was null everywhere and the suspension trigger
    # could never fire — including on GOOGL, the case Rohit flagged (Rohit 1 Sep, E4).
    # The annual statement carries the same figure with real year-on-year depth.
    annual_cf = raw.get("annual_cashflow")
    if fundamentals.get("buyback_spend_prior_year") is None and annual_cf is not None:
        for label in BUYBACK_ROWS:
            if label not in getattr(annual_cf, "index", []):
                continue
            try:
                annual_row = annual_cf.loc[label].dropna().sort_index()
                if len(annual_row) >= 2:
                    fundamentals["buyback_spend_prior_year"] = abs(float(annual_row.iloc[-2]))
                    if fundamentals.get("buyback_spend_ttm") is None:
                        fundamentals["buyback_spend_ttm"] = abs(float(annual_row.iloc[-1]))
                        buyback_basis = "annual_fy"
                    else:
                        # TTM spend from quarters against a prior FULL YEAR: comparable
                        # in size, but the two legs come from different statements.
                        buyback_basis = "quarterly_ttm_vs_annual_prior"
            except Exception:
                pass
            break
    if buyback_basis:
        fundamentals["buyback_spend_basis"] = buyback_basis

    # Net margin, for the margin-normalised EV/Revenue that replaced the hardware
    # margin cliff (Rohit 1 Sep, E2).
    fundamentals["net_margin"] = _normalize_ratio(_float_or_none(info.get("profitMargins")))

    roe = _normalize_ratio(_float_or_none(info.get("returnOnEquity")))
    roa = _normalize_ratio(_float_or_none(info.get("returnOnAssets")))
    if roe is not None:
        fundamentals["roic_proxy"] = roe
    elif roa is not None:
        fundamentals["roic_proxy"] = roa
    elif q_bal is not None and net_income_ttm is not None:
        equity = _df_row(q_bal, "Stockholders Equity", "Total Stockholder Equity", "Common Stock Equity")
        if equity and equity > 0:
            fundamentals["roic_proxy"] = net_income_ttm / equity

    # Forward declared vs trailing paid -- see fundamentals.py for why both are kept.
    div_rate_forward = _float_or_none(info.get("dividendRate"))
    div_rate_trailing = _float_or_none(info.get("trailingAnnualDividendRate"))
    div_rate = _first_not_none(div_rate_forward, div_rate_trailing)
    fundamentals["annual_div_per_share_stored"] = div_rate
    fundamentals["annual_div_per_share_forward"] = div_rate_forward
    fundamentals["annual_div_per_share_trailing"] = div_rate_trailing
    fundamentals["dividend_basis"] = (
        "forward_declared" if div_rate_forward is not None
        else ("trailing_12m" if div_rate_trailing is not None else None)
    )
    if fcf is not None and div_rate is not None and shares and shares > 0:
        obligation = div_rate * shares
        if obligation > 0:
            fundamentals["distribution_coverage_ratio"] = round(fcf / obligation, 4)

    if q_inc is not None and not q_inc.empty:
        for label in ("Total Revenue", "Revenue", "Operating Revenue"):
            if label not in q_inc.index:
                continue
            # yfinance quarterly columns are newest-first; sort ascending so
            # iloc[-1] is always the latest quarter and iloc[-5] is the same
            # quarter one year prior, regardless of the raw column order.
            rev_sorted = q_inc.loc[label].dropna().sort_index()
            if len(rev_sorted) >= 5:
                latest = float(rev_sorted.iloc[-1])
                prior = float(rev_sorted.iloc[-5])
                if prior > 0:
                    fundamentals["revenue_growth_yoy"] = (latest - prior) / prior
            growth_rates = rev_sorted.pct_change(periods=4).dropna()
            if len(growth_rates) >= 3:
                last3 = growth_rates.tail(3).values
                fundamentals["revenue_accelerating"] = bool(last3[-1] > last3[-2] > last3[-3])
            if "Gross Profit" in q_inc.index and len(rev_sorted) >= 5:
                gp_sorted = q_inc.loc["Gross Profit"].dropna().sort_index()
                common_idx = rev_sorted.index.intersection(gp_sorted.index)
                if len(common_idx) >= 5:
                    rev_common = rev_sorted.loc[common_idx].sort_index()
                    gp_common = gp_sorted.loc[common_idx].sort_index()
                    gm_recent = float(gp_common.iloc[-1] / rev_common.iloc[-1]) if rev_common.iloc[-1] else None
                    gm_older = float(gp_common.iloc[-5] / rev_common.iloc[-5]) if rev_common.iloc[-5] else None
                    # Absolute change in margin points (0.01 = 100bp), the unit the FD
                    # vote's "≥100bp" means. It used to be the relative change of the
                    # margin, so AMD's 40.0% → 53.8% read as "35.09% ≥ 100bp" (Rohit 21
                    # Oct). The SEC TTM-on-TTM figure replaces this when available.
                    if gm_recent is not None and gm_older is not None:
                        fundamentals["gross_margin_trend"] = gm_recent - gm_older
                        fundamentals["gross_margin_trend_basis"] = "yf_quarter_vs_year_ago_quarter"
            break

    held_pct = _float_or_none(info.get("heldPercentInsiders"))
    if held_pct is not None:
        # Match _score_insider / analyst overrides: percent on 0–100 scale (e.g. 6.5 not 0.065).
        fundamentals["insider_pct"] = held_pct * 100.0 if abs(held_pct) <= 1.0 else held_pct

    price_hist = raw.get("price_history")
    divs = raw.get("dividends")

    # Dividend-cut flag inputs (item 7): declared annual dividend-per-share, trailing
    # year vs the year before that, from the actual payment history — same tiered
    # penalty structure as buyback suspension, applied in capital_allocation.py.
    # Counted by payment cadence rather than a 365-day window: see
    # dividend_yield.annual_dividend_windows() for the SPK.NZ case that a calendar
    # window gets wrong.
    # Both years are built by covered period with specials excluded (Rohit 1 Sep, C2/C3),
    # the same basis as the yield series and scripts/dividend_cut_diff_report.py, so
    # the diff he approves is what the engine scores. Median-gap cadence is gone.
    if isinstance(divs, pd.Series) and not divs.empty:
        try:
            declared = declared_annual_dividends(divs, announcements=raw.get("dividend_announcements"))
            if declared.get("current") is not None:
                fundamentals["annual_div_declared_current"] = declared["current"]
            if declared.get("prior") is not None and declared.get("prior_complete"):
                fundamentals["annual_div_declared_prior"] = declared["prior"]
            if declared.get("payments_used_current"):
                fundamentals["dividend_payments_per_year"] = declared["payments_used_current"]
            fundamentals["dividend_annual_basis"] = declared.get("basis")
            fundamentals["dividend_excluded_specials"] = declared.get("excluded_specials") or []
            fundamentals["dividend_review_pending"] = declared.get("review_pending") or []
            fundamentals["dividend_data_gaps"] = declared.get("data_gaps") or []
        except Exception:
            logger.debug("fundamentals_enriched: declared annual dividends failed", exc_info=True)

    # The true trailing figure is the sum actually paid over the last twelve months, which
    # is what `annual_div_declared_current` already holds. yfinance's own
    # `trailingAnnualDividendRate` is not reliable for this: on SPK.NZ it reports 0.16,
    # the same as the forward rate, while the payment history shows 0.205 actually paid
    # (12.5c Sep 2025 + 8c Mar 2026). Using the payment history keeps the forward-vs-
    # trailing comparison honest (Rohit 26 Aug, conviction spec gap 4).
    declared_trailing = _float_or_none(fundamentals.get("annual_div_declared_current"))
    if declared_trailing is not None:
        fundamentals["annual_div_per_share_trailing"] = declared_trailing
    if fundamentals.get("annual_div_per_share_stored") is None:
        fundamentals["annual_div_per_share_stored"] = fundamentals.get("annual_div_per_share_trailing")
    fundamentals["dividend_basis"] = (
        "forward_declared" if fundamentals.get("annual_div_per_share_forward") is not None
        else ("trailing_12m" if fundamentals.get("annual_div_per_share_trailing") is not None else None)
    )

    fundamentals["fifty_two_week_high"] = _float_or_none(
        _first_not_none(fast.get("year_high"), fast.get("fiftyDayHigh"), info.get("fiftyTwoWeekHigh"))
    )
    if isinstance(price_hist, pd.Series) and not price_hist.empty:
        fundamentals["price_history_series"] = price_hist
        if fundamentals.get("fifty_two_week_high") is None:
            fundamentals["fifty_two_week_high"] = float(price_hist.tail(252).max() if len(price_hist) >= 252 else price_hist.max())
        fundamentals.update(compute_dividend_yield_stats(pd.DataFrame({"Close": price_hist}), divs))
    elif fundamentals.get("fifty_two_week_high") is None:
        fundamentals["fifty_two_week_high"] = _float_or_none(info.get("fiftyTwoWeekHigh"))

    if isinstance(price_hist, pd.Series) and q_inc is not None:
        quarterly_eps_series: pd.Series | None = None
        eps_source_label = None
        for label in ("Diluted EPS", "Basic EPS"):
            if label in q_inc.index:
                quarterly_eps_series = q_inc.loc[label]
                eps_source_label = label
                break
        if quarterly_eps_series is None:
            # Tier 2 (item 16): many non-US filers' quarterly_income_stmt has no
            # direct EPS row at all — reconstruct Net Income / Diluted-or-Basic
            # Average Shares per quarter across the full available window instead
            # of leaving this whole block (and pe_history_thin) unset.
            reconstructed = reconstruct_quarterly_eps_from_net_income(q_inc)
            if not reconstructed.empty:
                quarterly_eps_series = reconstructed
                eps_source_label = "reconstructed_net_income_over_shares"

        # The SEC/FMP attempt no longer depends on yfinance having an EPS row. Yahoo
        # dropped NVDA's quarterly EPS rows, so this whole block, SEC included, was
        # skipped and the stale unadjusted history survived a full recalc (15 Dec 2026).
        pe_bundle = compute_pe_history(price_hist, quarterly_eps_series if quarterly_eps_series is not None else pd.Series(dtype=float))
        if pe_bundle.get("values"):
            pe_bundle["meta"]["source"] = "yfinance"
            pe_bundle["meta"]["eps_source"] = eps_source_label
        ticker = fundamentals.get("ticker") or raw.get("ticker")
        is_fpi_alias = bool(ticker) and ticker.upper() in FOREIGN_PRIVATE_ISSUER_ALIASES
        if pe_bundle["meta"].get("insufficient_20y") and ticker and (is_us_ticker(ticker) or is_fpi_alias):
            # SEC EDGAR first: free, unlimited, deeper (~15-19y vs FMP's
            # free-tier 5y cap) — confirmed live 2026-07-24. FMP is only
            # tried when SEC has genuinely nothing for this ticker (e.g.
            # foreign private issuer filing 20-F, or not in SEC's CIK map).
            # ``is_fpi_alias`` (2026-07-29): a handful of Canadian ``.TO``
            # tickers fail ``is_us_ticker()`` but are explicitly allowlisted
            # in ``FOREIGN_PRIVATE_ISSUER_ALIASES`` — see pe_history_sec.py.
            sec_bundle = fetch_pe_history_sec(ticker, price_hist, splits=raw.get("splits"))
            if sec_bundle and sec_bundle["meta"]["point_count"] > pe_bundle["meta"]["point_count"]:
                pe_bundle = sec_bundle
            if sec_bundle is None:
                fmp_bundle = fetch_pe_history_fmp(ticker, target_years=PE_HISTORY_TARGET_YEARS)
                if fmp_bundle and fmp_bundle["meta"]["point_count"] > pe_bundle["meta"]["point_count"]:
                    pe_bundle = fmp_bundle
        if pe_bundle.get("values"):
            fundamentals["pe_20y_array"] = pe_bundle["values"]
            fundamentals["pe_history_meta"] = pe_bundle["meta"]

        # Tier 3 (item 16): non-US tickers never get the SEC/FMP deep-history
        # attempt above (US-only gate), so a thin yfinance-only bundle (whether
        # from a direct EPS row or the Tier 2 net-income/shares reconstruction
        # above) is the final result for them — flag it explicitly with a point
        # count rather than silently leaving `insufficient_20y` as the only
        # signal, or blocking the ticker / requiring a manual CSV entry.
        meta = pe_bundle["meta"]
        if meta.get("insufficient_20y") and meta.get("point_count", 0) < 8:
            fundamentals["pe_history_thin"] = True
            fundamentals["pe_history_years"] = meta.get("years_available", 0.0)

    if fundamentals.get("revenue_growth_yoy") is not None:
        fundamentals["revenue_growth"] = fundamentals["revenue_growth_yoy"]

    # Adjusted EPS / materiality-gated adjusted-PE substitution (items 10-11): only
    # affects `pe_percentile_20y` ranking, never the raw displayed `pe_ttm`.
    try:
        from .adjusted_eps import compute_adjusted_eps_bundle

        adj = compute_adjusted_eps_bundle(fundamentals, q_inc, raw.get("annual_income"))
        if adj:
            fundamentals.update(adj)
    except Exception:
        logger.debug("fundamentals_enriched: adjusted EPS computation failed", exc_info=True)

    fundamentals["statement_coverage"] = statement_coverage
    fundamentals["fetch_errors"] = errors
    return fundamentals


def map_to_engine_fundamentals(enriched: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "quote_type",
        "price",
        "market_cap",
        "sector",
        "industry",
        "eps_ttm",
        "eps_fwd",
        "eps_estimate_current",
        "fcf_ttm",
        "fcf_prior_year",
        "fcf_growth_yoy",
        "fcf_margin",
        "fcf_margin_prior",
        "net_debt_stored",
        "fwd_revenue_stored",
        "revenue_ttm",
        "annual_div_per_share_stored",
        "annual_div_per_share_forward",
        "annual_div_per_share_trailing",
        "dividend_basis",
        "revenue_growth",
        "gross_margin",
        "net_margin",
        "net_debt_ebitda",
        "distribution_coverage_ratio",
        "gross_margin_trend",
        "roic_proxy",
        "pe_20y_array",
        "pe_history_meta",
        "dividend_yield_5y_mean",
        "dividend_yield_5y_std",
        "revenue_accelerating",
        "insider_pct",
        "fifty_two_week_high",
        "shares_outstanding_change_pct",
        "shares_outstanding_now",
        "shares_outstanding_12m_ago",
        "days_below_high",
        "capital_allocation_detail",
        "net_income_ttm",
        "ebitda_ttm",
        "stockholders_equity",
        "total_assets",
        "goodwill",
        "other_intangible_assets",
        "book_value_per_share",
        "tangible_book_value",
        "noninterest_expense_ttm",
        "net_interest_income_ttm",
        "noninterest_income_ttm",
        "buyback_spend_ttm",
        "buyback_spend_prior_year",
        "buyback_spend_basis",
        "buyback_suspension_flag",
        "annual_div_declared_current",
        "annual_div_declared_prior",
        "dividend_payments_per_year",
        "dividend_annual_basis",
        "dividend_excluded_specials",
        "dividend_review_pending",
        "dividend_data_gaps",
        "dividend_cut_flag",
        "dividend_cut_penalty_applied",
        "dividend_cut_penalty_pending_approval",
        "revenue_estimate_current",
        "revenue_miss_pct",
        "revenue_miss_gt_10pct",
        "pe_history_thin",
        "pe_history_years",
        "statement_coverage",
        "adjusted_eps_ttm",
        "adjusted_eps_basis",
        "one_off_pct_of_ni",
        "one_off_items_pretax",
        "one_off_unclassified_pretax",
        "one_off_unclassified_pct_of_ni",
        "one_off_review_needed",
        "one_off_sizing_cap_pct",
        "adjusted_eps_source",
        "adjusted_eps_citation",
        "adjusted_eps_period",
        "effective_tax_rate",
        "effective_tax_rate_is_fallback",
        "effective_tax_rate",
        "pe_ttm_adjusted",
        "gross_margin_trend_basis",
        "gross_margin_ttm",
        "gross_margin_ttm_prior",
        "revenue_yoy_rates",
        "revenue_latest_quarter",
        "fcf_yoy_basis",
        "fcf_ttm_sec",
        "fcf_margin_sec",
        "fcf_latest_quarter",
        "shares_basis",
        "buyback_spend_ttm_sec",
        "buyback_spend_prior_year_sec",
        "rsu_tax_withholding_ttm",
        "sbc_ttm",
    ]
    out = {k: enriched[k] for k in keys if k in enriched and enriched[k] is not None}
    if enriched.get("gross_margin_computed") is not None and "gross_margin" not in out:
        out["gross_margin"] = enriched["gross_margin_computed"]
    return out


def merge_sec_fd_inputs(enriched: dict[str, Any], sec: dict[str, Any]) -> None:
    """Fill the FD-vote inputs yfinance's five quarters cannot reach (see sec_quarterly).

    SEC replaces the margin trend (TTM on TTM beats one quarter against one quarter, which
    a single inventory charge can swing by 1,000bp) and the share count (cover-page count
    on exact dates). Everything else only fills a gap, so yfinance-sourced scoring inputs
    such as ``fcf_ttm`` and ``buyback_spend_ttm`` are unchanged.
    """
    if not sec:
        return
    for key in ("gross_margin_trend", "gross_margin_trend_basis", "gross_margin_ttm", "gross_margin_ttm_prior",
                "shares_outstanding_now", "shares_outstanding_12m_ago", "shares_outstanding_change_pct", "shares_basis"):
        if sec.get(key) is not None:
            enriched[key] = sec[key]
    for key in ("revenue_accelerating", "revenue_yoy_rates", "revenue_latest_quarter",
                "fcf_prior_year", "fcf_growth_yoy", "fcf_margin_prior", "fcf_yoy_basis"):
        if enriched.get(key) is None and sec.get(key) is not None:
            enriched[key] = sec[key]
    if enriched.get("fcf_yoy_basis") == "sec_ttm_vs_prior_ttm":
        # Both legs of the FCF comparison from one source, so the vote compares like with like.
        for key in ("fcf_ttm_sec", "fcf_margin_sec", "fcf_latest_quarter"):
            if sec.get(key) is not None:
                enriched[key] = sec[key]
    for key in ("buyback_spend_ttm_sec", "buyback_spend_prior_year_sec", "rsu_tax_withholding_ttm", "sbc_ttm"):
        if sec.get(key) is not None:
            enriched[key] = sec[key]


def fetch_and_compute_fundamentals(ticker: str) -> dict[str, Any]:
    raw = fetch_yfinance_enriched(ticker)
    enriched = build_fundamentals_from_raw(raw)
    try:
        from .sec_quarterly import derive_fd_inputs, fetch_sec_quarterly

        merge_sec_fd_inputs(enriched, derive_fd_inputs(fetch_sec_quarterly(ticker)))
    except Exception:
        logger.debug("fundamentals_enriched: SEC quarterly fill failed for %s", ticker, exc_info=True)
    engine = map_to_engine_fundamentals(enriched)
    # Transient fields for divergence bootstrap (not persisted in JSON store)
    if enriched.get("price_history_series") is not None:
        engine["price_history_series"] = enriched["price_history_series"]
    if enriched.get("fifty_two_week_high") is not None:
        engine["fifty_two_week_high"] = enriched["fifty_two_week_high"]
    engine["fetch_errors"] = enriched.get("fetch_errors", [])
    raw_summary = {
        "info": raw.get("info", {}),
        "errors": list(raw.get("errors") or []),
        "quarterly_income": raw.get("quarterly_income"),
        "annual_income": raw.get("annual_income"),
        "quarterly_balance": raw.get("quarterly_balance"),
        "quarterly_cashflow": raw.get("quarterly_cashflow"),
    }
    return {"info": raw.get("info", {}), "fundamentals": engine, "raw": raw_summary}

"""Quarterly statement depth from SEC companyfacts for the Fundamental Direction votes.

yfinance returns five quarters of income statement and about seven of cash flow. Three of
the five FD votes need more than that: revenue acceleration compares three successive
year-on-year rates (seven quarters), FCF year-on-year needs eight, and a TTM-on-TTM gross
margin change needs eight. With five quarters each vote fell through to "unknown" for
every name, AMD included (Rohit 21 Oct: "how can FCF possibly be unknown").

SEC companyfacts carries the full 10-Q/10-K history for US filers in one request. The 28
July note already sources buybacks and cash flow from it (its Section 8), so this is the
same tier of mechanical sourcing — no search, no agent.

Cash-flow lines are filed year-to-date (Q1, H1, 9M, FY); income lines carry both the
three-month figure and the year-to-date one. Both are reduced here to discrete quarters.
Repurchases use ``PaymentsForRepurchaseOfCommonStock`` only: yfinance's "Repurchase Of
Capital Stock" adds the tax paid on net-settled RSUs, which for AMD in Q3 2026 was $1.5B
against $0 of open-market buying.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from .pe_history_fmp import is_us_ticker
from .pe_history_sec import SEC_BASE_URL, SEC_CACHE_DIR, _get_with_backoff, get_cik_for_ticker  # noqa: SLF001

logger = logging.getLogger(__name__)

# A new 10-Q lands quarterly; a week keeps the nightly run off SEC without going stale.
CACHE_MAX_AGE_DAYS = 7
_FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A"}
_QUARTER_DAYS = (80, 100)

# First concept with the most recent data wins — filers switch revenue tags over time
# (AMD used ``Revenues`` until 2018).
CONCEPTS: dict[str, tuple[str, ...]] = {
    "revenue": (
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenues",
        "SalesRevenueNet",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
    ),
    "gross_profit": ("GrossProfit",),
    "cost_of_revenue": ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"),
    "operating_cf": (
        "NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    ),
    "capex": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"),
    "buybacks": ("PaymentsForRepurchaseOfCommonStock",),
    "rsu_tax_withholding": ("PaymentsRelatedToTaxWithholdingForShareBasedCompensation",),
    "sbc": ("ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"),
}


def _days(start: str, end: str) -> int | None:
    try:
        return (date.fromisoformat(end) - date.fromisoformat(start)).days
    except (TypeError, ValueError):
        return None


def quarterly_from_facts(facts: list[dict[str, Any]]) -> dict[str, float]:
    """Discrete quarters {end: value} from a mix of three-month and year-to-date facts.

    Latest filing wins per period (restatements). A three-month fact is taken as is; a
    year-to-date fact becomes a quarter by differencing against the previous year-to-date
    fact with the same fiscal-year start, when the two ends are a quarter apart.
    """
    best: dict[tuple[str, str], dict[str, Any]] = {}
    for f in facts:
        if str(f.get("form") or "").upper() not in _FORMS or f.get("val") is None:
            continue
        key = (f.get("start"), f.get("end"))
        if not key[0] or not key[1]:
            continue
        if key not in best or str(f.get("filed") or "") > str(best[key].get("filed") or ""):
            best[key] = f

    quarters: dict[str, float] = {}
    by_start: dict[str, list[tuple[str, float]]] = {}
    for (start, end), f in best.items():
        days = _days(start, end)
        if days is None:
            continue
        val = float(f["val"])
        if _QUARTER_DAYS[0] <= days <= _QUARTER_DAYS[1]:
            quarters[end] = val
        by_start.setdefault(start, []).append((end, val))
    for rows in by_start.values():
        rows.sort()
        for (prev_end, prev_val), (end, val) in zip(rows, rows[1:]):
            gap = _days(prev_end, end)
            if gap is not None and _QUARTER_DAYS[0] <= gap <= _QUARTER_DAYS[1]:
                quarters.setdefault(end, val - prev_val)
    return dict(sorted(quarters.items()))


def _pick_concept(us_gaap: dict[str, Any], names: tuple[str, ...]) -> tuple[str | None, dict[str, float]]:
    chosen: tuple[str | None, dict[str, float]] = (None, {})
    for name in names:
        facts = ((us_gaap.get(name) or {}).get("units") or {}).get("USD")
        if not facts:
            continue
        series = quarterly_from_facts(facts)
        if series and (not chosen[1] or max(series) > max(chosen[1])):
            chosen = (name, series)
    return chosen


def extract_series(companyfacts: dict[str, Any]) -> dict[str, Any]:
    facts = (companyfacts or {}).get("facts") or {}
    us_gaap = facts.get("us-gaap") or {}
    series: dict[str, dict[str, float]] = {}
    concepts: dict[str, str] = {}
    for key, names in CONCEPTS.items():
        name, values = _pick_concept(us_gaap, names)
        if name:
            series[key] = values
            concepts[key] = name
    shares: dict[str, float] = {}
    for f in ((facts.get("dei") or {}).get("EntityCommonStockSharesOutstanding") or {}).get("units", {}).get("shares", []):
        if f.get("end") and f.get("val") is not None:
            shares[f["end"]] = float(f["val"])
    if shares:
        series["shares_outstanding"] = dict(sorted(shares.items()))
        concepts["shares_outstanding"] = "dei:EntityCommonStockSharesOutstanding"
    return {"series": series, "concepts": concepts}


def fetch_sec_quarterly(ticker: str, cache_dir: Path | None = None) -> dict[str, Any] | None:
    """Extracted quarterly series for a US filer, cached; None for non-filers or on failure."""
    if not ticker or not is_us_ticker(ticker):
        return None
    directory = cache_dir if cache_dir is not None else SEC_CACHE_DIR
    cache = directory / f"{ticker.upper()}_quarterly.json"
    if cache.exists():
        try:
            payload = json.loads(cache.read_text(encoding="utf-8"))
            if (time.time() - float(payload.get("fetched_at", 0))) / 86400.0 <= CACHE_MAX_AGE_DAYS:
                return payload.get("data")
        except (OSError, ValueError):
            pass
    cik = get_cik_for_ticker(ticker)
    if not cik:
        return None
    resp = _get_with_backoff(f"{SEC_BASE_URL}/api/xbrl/companyfacts/CIK{cik}.json", timeout=60)
    if resp is None or resp.status_code != 200:
        return None
    try:
        data = extract_series(resp.json())
    except Exception:
        logger.debug("sec_quarterly: parse failed for %s", ticker, exc_info=True)
        return None
    data["cik"] = cik
    try:
        directory.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"fetched_at": time.time(), "data": data}), encoding="utf-8")
    except OSError:
        pass
    return data


def _contiguous_tail(series: dict[str, float], n: int) -> list[tuple[str, float]] | None:
    """Last n quarters, only if no quarter is missing between them."""
    rows = sorted(series.items())[-n:]
    if len(rows) < n:
        return None
    for (a, _), (b, _) in zip(rows, rows[1:]):
        gap = _days(a, b)
        if gap is None or not (_QUARTER_DAYS[0] <= gap <= _QUARTER_DAYS[1]):
            return None
    return rows


def _ttm_pair(series: dict[str, float] | None) -> tuple[float, float, str] | None:
    """(TTM, prior-year TTM, latest quarter end) from eight contiguous quarters."""
    rows = _contiguous_tail(series or {}, 8)
    if not rows:
        return None
    return sum(v for _, v in rows[4:]), sum(v for _, v in rows[:4]), rows[-1][0]


def derive_fd_inputs(data: dict[str, Any] | None) -> dict[str, Any]:
    """FD-vote inputs from the extracted series. Keys are only set when computable."""
    out: dict[str, Any] = {}
    series = (data or {}).get("series") or {}

    revenue = series.get("revenue") or {}
    rev_rows = _contiguous_tail(revenue, 7)
    if rev_rows:
        vals = [v for _, v in rev_rows]
        rates = [(vals[i + 4] - vals[i]) / vals[i] for i in range(3) if vals[i] > 0]
        if len(rates) == 3:
            out["revenue_yoy_rates"] = [round(r, 4) for r in rates]
            out["revenue_growth_yoy"] = rates[-1]
            out["revenue_accelerating"] = bool(rates[2] > rates[1] > rates[0])
            out["revenue_latest_quarter"] = rev_rows[-1][0]

    rev_pair = _ttm_pair(revenue)
    gp = dict(series.get("gross_profit") or {})
    if not gp and series.get("cost_of_revenue"):
        gp = {e: revenue[e] - c for e, c in series["cost_of_revenue"].items() if e in revenue}
    gp_pair = _ttm_pair({e: v for e, v in gp.items() if e in revenue})
    if rev_pair and gp_pair and rev_pair[2] == gp_pair[2] and rev_pair[0] > 0 and rev_pair[1] > 0:
        gm_now, gm_prior = gp_pair[0] / rev_pair[0], gp_pair[1] / rev_pair[1]
        out["gross_margin_ttm"] = round(gm_now, 6)
        out["gross_margin_ttm_prior"] = round(gm_prior, 6)
        out["gross_margin_trend"] = round(gm_now - gm_prior, 6)
        out["gross_margin_trend_basis"] = "sec_ttm_vs_prior_ttm"

    ocf, capex = series.get("operating_cf") or {}, series.get("capex") or {}
    fcf = {e: v - abs(capex[e]) for e, v in ocf.items() if e in capex}
    fcf_pair = _ttm_pair(fcf)
    if fcf_pair:
        out["fcf_ttm_sec"], out["fcf_prior_year"], out["fcf_latest_quarter"] = fcf_pair
        if fcf_pair[1] > 0:
            out["fcf_growth_yoy"] = (fcf_pair[0] - fcf_pair[1]) / fcf_pair[1]
        if rev_pair and rev_pair[2] == fcf_pair[2] and rev_pair[0] > 0 and rev_pair[1] > 0:
            out["fcf_margin_sec"] = round(fcf_pair[0] / rev_pair[0], 6)
            out["fcf_margin_prior"] = round(fcf_pair[1] / rev_pair[1], 6)
        out["fcf_yoy_basis"] = "sec_ttm_vs_prior_ttm"

    for key, now_key, prior_key in (
        ("buybacks", "buyback_spend_ttm_sec", "buyback_spend_prior_year_sec"),
        ("rsu_tax_withholding", "rsu_tax_withholding_ttm", None),
        ("sbc", "sbc_ttm", None),
    ):
        pair = _ttm_pair(series.get(key))
        if pair:
            out[now_key] = pair[0]
            if prior_key:
                out[prior_key] = pair[1]

    shares = series.get("shares_outstanding") or {}
    if shares:
        latest_end = max(shares)
        target = date.fromisoformat(latest_end) - timedelta(days=365)
        older = [e for e in shares if abs((date.fromisoformat(e) - target).days) <= 45]
        if older:
            prior_end = min(older, key=lambda e: abs((date.fromisoformat(e) - target).days))
            now, prior = shares[latest_end], shares[prior_end]
            if prior > 0:
                out["shares_outstanding_now"] = now
                out["shares_outstanding_12m_ago"] = prior
                out["shares_outstanding_change_pct"] = round((now - prior) / prior, 4)
                out["shares_basis"] = f"sec_cover_page {prior_end}→{latest_end}"
    return out

"""Fundamental Direction — 5-vote majority (v6)."""

from __future__ import annotations

from typing import Any

from .scoring import _float_or_none


def _usd(value: float | None) -> str:
    if value is None:
        return "n/a"
    sign = "-" if value < 0 else ""
    v = abs(value)
    if v >= 1e9:
        return f"{sign}${v / 1e9:.2f}B"
    if v >= 1e6:
        return f"{sign}${v / 1e6:.0f}M"
    return f"{sign}${v:,.0f}"


def _vote_label(positive: bool, negative: bool) -> str:
    if positive and not negative:
        return "positive"
    if negative and not positive:
        return "negative"
    return "stable"


def compute_fd_votes(fundamentals: dict[str, Any], record: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Five independent votes; majority (>=3) wins. Returns votes dict + fd_direction + fd_sizing_adj.
    """
    record = record or {}
    votes: dict[str, dict[str, Any]] = {}

    # Vote 1 — Revenue acceleration (YoY quarterly sequence improving). Needs seven
    # quarters; SEC fills them when yfinance's five fall short (sec_quarterly.py).
    rev_accel = fundamentals.get("revenue_accelerating")
    rates = fundamentals.get("revenue_yoy_rates") or record.get("revenue_yoy_rates")
    rate_text = " → ".join(f"{r:+.1%}" for r in rates) if isinstance(rates, list) and rates else None
    if rev_accel is True:
        votes["revenue"] = {"vote": "positive", "rationale": f"YoY growth accelerating {rate_text}" if rate_text else "revenue accelerating"}
    elif rev_accel is False:
        votes["revenue"] = {
            "vote": "stable",
            "rationale": f"YoY growth {rate_text}, not three quarters of acceleration" if rate_text else "revenue not accelerating",
        }
    else:
        votes["revenue"] = {"vote": "stable", "rationale": "unknown: fewer than 7 quarters of revenue history"}

    # Vote 2 — Margins YoY: change in gross margin, in margin points (0.01 = 100bp).
    margin_trend = _float_or_none(fundamentals.get("gross_margin_trend"))
    basis = fundamentals.get("gross_margin_trend_basis") or record.get("gross_margin_trend_basis")
    gm_now = _float_or_none(fundamentals.get("gross_margin_ttm"))
    gm_prior = _float_or_none(fundamentals.get("gross_margin_ttm_prior"))
    if margin_trend is not None:
        bp = margin_trend * 10000
        if basis == "sec_ttm_vs_prior_ttm" and gm_now is not None and gm_prior is not None:
            detail = f"TTM gross margin {gm_prior:.1%} → {gm_now:.1%} ({bp:+.0f}bp vs prior year)"
        elif basis == "yf_quarter_vs_year_ago_quarter":
            detail = f"gross margin {bp:+.0f}bp vs year-ago quarter"
        else:
            detail = f"gross margin {bp:+.0f}bp YoY"
        if margin_trend >= 0.01:
            votes["margins"] = {"vote": "positive", "rationale": f"{detail}; threshold +100bp"}
        elif margin_trend <= -0.01:
            votes["margins"] = {"vote": "negative", "rationale": f"{detail}; threshold -100bp"}
        else:
            votes["margins"] = {"vote": "stable", "rationale": f"{detail}; within ±100bp"}
    else:
        votes["margins"] = {"vote": "stable", "rationale": "unknown: gross margin history missing"}

    # Vote 3 — FCF YoY + FCF margin expanding. When SEC supplied the prior year, both
    # legs come from SEC so the comparison is like for like.
    sec_basis = fundamentals.get("fcf_yoy_basis") == "sec_ttm_vs_prior_ttm"
    fcf_ttm = _float_or_none(
        (fundamentals.get("fcf_ttm_sec") if sec_basis else None) or fundamentals.get("fcf_ttm") or record.get("fcf_ttm")
    )
    fcf_prior = _float_or_none(fundamentals.get("fcf_prior_year"))
    fcf_margin = _float_or_none((fundamentals.get("fcf_margin_sec") if sec_basis else None) or fundamentals.get("fcf_margin"))
    fcf_margin_prior = _float_or_none(fundamentals.get("fcf_margin_prior"))
    margin_exp = (
        fcf_margin is not None
        and fcf_margin_prior is not None
        and fcf_margin > fcf_margin_prior
    )
    margin_text = (
        f"; FCF margin {fcf_margin_prior:.1%} → {fcf_margin:.1%}"
        if fcf_margin is not None and fcf_margin_prior is not None
        else ""
    )
    if fcf_ttm is not None and fcf_prior is not None:
        growth = (fcf_ttm - fcf_prior) / abs(fcf_prior) if fcf_prior else None
        move = f"FCF {_usd(fcf_prior)} → {_usd(fcf_ttm)} TTM" + (f" ({growth:+.0%})" if growth is not None else "")
        if fcf_ttm > fcf_prior and (margin_exp or fcf_margin is None):
            votes["fcf"] = {"vote": "positive", "rationale": f"{move}{margin_text}"}
        elif fcf_ttm < fcf_prior - abs(fcf_prior) * 0.05:
            votes["fcf"] = {"vote": "negative", "rationale": f"{move}{margin_text}; down >5%"}
        elif fcf_ttm > fcf_prior:
            votes["fcf"] = {"vote": "stable", "rationale": f"{move}{margin_text}; growing but margin not expanding"}
        else:
            votes["fcf"] = {"vote": "stable", "rationale": f"{move}{margin_text}; flat"}
    else:
        fcf_growth = _float_or_none(fundamentals.get("fcf_growth_yoy"))
        if fcf_growth is not None and fcf_growth > 0 and (margin_exp or fcf_margin is None):
            votes["fcf"] = {"vote": "positive", "rationale": f"FCF {fcf_growth:+.0%} YoY{margin_text}"}
        elif fcf_growth is not None and fcf_growth < -0.05:
            votes["fcf"] = {"vote": "negative", "rationale": f"FCF {fcf_growth:+.0%} YoY{margin_text}"}
        elif fcf_growth is not None:
            votes["fcf"] = {"vote": "stable", "rationale": f"FCF {fcf_growth:+.0%} YoY{margin_text}"}
        else:
            current = f"FCF {_usd(fcf_ttm)} TTM; " if fcf_ttm is not None else ""
            votes["fcf"] = {"vote": "stable", "rationale": f"{current}unknown: no prior-year FCF to compare"}

    # Vote 4 — EPS revisions vs stored prior
    eps_est = _float_or_none(fundamentals.get("eps_estimate_current") or record.get("eps_estimate_current"))
    eps_prior = _float_or_none(fundamentals.get("eps_estimate_prior") or record.get("eps_estimate_prior"))
    if eps_est is not None and eps_prior is not None and eps_prior > 0:
        change = (eps_est - eps_prior) / abs(eps_prior)
        if change >= 0.03:
            votes["eps_revisions"] = {"vote": "positive", "rationale": f"EPS estimate +{change:.1%}"}
        elif change <= -0.03:
            votes["eps_revisions"] = {"vote": "negative", "rationale": f"EPS estimate {change:.1%}"}
        else:
            votes["eps_revisions"] = {"vote": "stable", "rationale": "EPS estimate within ±3%"}
    else:
        votes["eps_revisions"] = {"vote": "stable", "rationale": "EPS revision data missing"}

    # Vote 5 — Buybacks: the vote is on the net share count, which is what a holder
    # owns. Repurchase cash and stock-comp are shown beside it because dilution can hide
    # real buying (Rohit 21 Oct, AMD).
    shares_change = _float_or_none(fundamentals.get("shares_outstanding_change_pct"))
    spend = _float_or_none(fundamentals.get("buyback_spend_ttm_sec"))
    spend_prior = _float_or_none(fundamentals.get("buyback_spend_prior_year_sec"))
    withholding = _float_or_none(fundamentals.get("rsu_tax_withholding_ttm"))
    sbc = _float_or_none(fundamentals.get("sbc_ttm"))
    cash_parts = []
    if spend is not None:
        cash_parts.append(
            f"repurchased {_usd(spend)} TTM" + (f" vs {_usd(spend_prior)} prior year" if spend_prior is not None else "")
        )
    if withholding:
        cash_parts.append(f"{_usd(withholding)} RSU tax withholding")
    if sbc:
        cash_parts.append(f"stock comp {_usd(sbc)}")
    cash_text = f" ({'; '.join(cash_parts)})" if cash_parts else ""
    if shares_change is not None:
        if shares_change <= -0.01:
            votes["buybacks"] = {"vote": "positive", "rationale": f"net shares {shares_change:+.1%} TTM{cash_text}"}
        elif shares_change >= 0.01:
            votes["buybacks"] = {"vote": "negative", "rationale": f"net shares {shares_change:+.1%} TTM{cash_text}"}
        else:
            votes["buybacks"] = {"vote": "stable", "rationale": f"net shares {shares_change:+.1%} TTM, within ±1%{cash_text}"}
    else:
        votes["buybacks"] = {"vote": "stable", "rationale": f"unknown: share count history missing{cash_text}"}

    pos = sum(1 for v in votes.values() if v["vote"] == "positive")
    neg = sum(1 for v in votes.values() if v["vote"] == "negative")

    if pos >= 3:
        direction = "positive"
        sizing_adj = 0.10
    elif neg >= 3:
        direction = "negative"
        sizing_adj = -0.15
    else:
        direction = "stable"
        sizing_adj = 0.0

    return {
        "votes": votes,
        "fd_direction": direction,
        "fd_sizing_adj": sizing_adj,
        "positive_count": pos,
        "negative_count": neg,
    }

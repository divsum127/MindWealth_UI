"""SEC quarterly depth for the Fundamental Direction votes (Rohit 21 Oct, AMD)."""

from src.conviction_engine.fd_votes import compute_fd_votes
from src.conviction_engine.sec_quarterly import derive_fd_inputs, quarterly_from_facts


def _f(start, end, val, form="10-Q", filed="2026-01-01"):
    return {"start": start, "end": end, "val": val, "form": form, "filed": filed}


def test_ytd_cash_flow_becomes_discrete_quarters():
    facts = [
        _f("2025-01-01", "2025-03-31", 100),
        _f("2025-01-01", "2025-06-30", 250),
        _f("2025-01-01", "2025-09-30", 450),
        _f("2025-01-01", "2025-12-31", 700, form="10-K"),
    ]
    assert quarterly_from_facts(facts) == {
        "2025-03-31": 100.0,
        "2025-06-30": 150.0,
        "2025-09-30": 200.0,
        "2025-12-31": 250.0,
    }


def test_three_month_fact_wins_and_latest_filing_wins():
    facts = [
        _f("2025-04-01", "2025-06-30", 160, filed="2025-08-01"),
        _f("2025-04-01", "2025-06-30", 170, filed="2026-08-01"),  # restated
        _f("2025-01-01", "2025-03-31", 100),
        _f("2025-01-01", "2025-06-30", 250),
    ]
    assert quarterly_from_facts(facts)["2025-06-30"] == 170.0


def _series(values, start="2024-03-31"):
    ends = ["2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"]
    return dict(zip(ends[ends.index(start):], values))


def test_derive_fd_inputs_margin_in_points_and_fcf_pair():
    data = {
        "series": {
            "revenue": _series([100, 100, 100, 100, 110, 120, 135, 150]),
            "gross_profit": _series([40, 40, 40, 40, 50, 55, 62, 70]),
            "operating_cf": _series([20] * 4 + [30] * 4),
            "capex": _series([5] * 8),
        }
    }
    out = derive_fd_inputs(data)
    assert out["revenue_accelerating"] is True  # +20% → +35% → +50%
    assert round(out["gross_margin_trend"], 4) == round(237 / 515 - 0.40, 4)
    assert out["fcf_prior_year"] == 60 and out["fcf_ttm_sec"] == 100


def test_margin_label_reads_in_basis_points():
    votes = compute_fd_votes(
        {
            "gross_margin_trend": 0.0545,
            "gross_margin_trend_basis": "sec_ttm_vs_prior_ttm",
            "gross_margin_ttm": 0.537,
            "gross_margin_ttm_prior": 0.483,
        }
    )["votes"]
    assert votes["margins"]["vote"] == "positive"
    assert "+545bp" in votes["margins"]["rationale"] and "35" not in votes["margins"]["rationale"]


def test_buyback_label_shows_repurchases_masked_by_dilution():
    votes = compute_fd_votes(
        {"shares_outstanding_change_pct": 0.007, "buyback_spend_ttm_sec": 221e6, "buyback_spend_prior_year_sec": 1.57e9, "sbc_ttm": 2e9}
    )["votes"]
    assert votes["buybacks"]["vote"] == "stable"
    assert "repurchased $221M TTM vs $1.57B prior year" in votes["buybacks"]["rationale"]

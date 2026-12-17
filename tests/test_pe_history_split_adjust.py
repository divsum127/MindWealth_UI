"""P/E history on one share basis and on public dates (Rohit 14 Dec 2026).

NVDA's P/E percentile read 93rd at a P/E of 16 because SEC EPS is as filed while Yahoo
prices are adjusted for every later split: its pre-2021 P/Es came out 0.07 to 7.
"""

import pandas as pd

from src.conviction_engine.pe_history_core import (
    _rolling_ttm_from_quarterly,
    compute_pe_history,
    split_factor_after,
)
from src.conviction_engine.pe_history_sec import build_quarterly_eps_series

SPLITS = pd.Series([4.0, 10.0], index=pd.DatetimeIndex(["2021-07-20", "2024-06-10"]))


def _q(start, end, val, filed, form="10-Q"):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": form}


def test_split_factor_counts_only_later_splits():
    assert split_factor_after(SPLITS, "2020-01-01") == 40.0
    assert split_factor_after(SPLITS, "2022-01-01") == 10.0
    assert split_factor_after(SPLITS, "2024-06-10") == 1.0  # same day: already reflected
    assert split_factor_after(None, "2020-01-01") == 1.0


def test_sec_eps_split_adjusted_before_q4_plug():
    # FY2024 (Feb 2023 - Jan 2024) as NVDA filed it: quarters pre-split, so is the 10-K.
    facts = [
        _q("2023-01-30", "2023-04-30", 0.82, "2023-05-26"),
        _q("2023-05-01", "2023-07-30", 2.48, "2023-08-25"),
        _q("2023-07-31", "2023-10-29", 3.71, "2023-11-21"),
        _q("2023-01-30", "2024-01-28", 11.93, "2024-02-21", form="10-K"),
    ]
    known = {}
    series = build_quarterly_eps_series(facts, splits=SPLITS, known_dates=known)
    assert round(series.sum(), 4) == round(11.93 / 10, 4)
    assert round(series[pd.Timestamp("2024-01-28")], 4) == round((11.93 - 0.82 - 2.48 - 3.71) / 10, 4)
    assert known["2024-01-28"] == pd.Timestamp("2024-02-21")  # Q4 known when the 10-K was filed


def test_known_date_falls_back_for_late_comparatives():
    facts = [_q("2007-01-01", "2007-03-31", 1.0, "2009-05-01")]
    known = {}
    build_quarterly_eps_series(facts, known_dates=known)
    assert known["2007-03-31"] == pd.Timestamp("2007-05-15")


def test_ttm_skips_windows_with_a_missing_quarter():
    eps = pd.Series(
        [1.0, 1.0, 1.0, 1.0, 1.0],
        index=pd.DatetimeIndex(["2020-03-31", "2020-06-30", "2020-09-30", "2021-03-31", "2021-06-30"]),
    )
    ttm = _rolling_ttm_from_quarterly(eps)
    assert ttm.empty  # every 4-quarter window spans the missing Dec-2020 quarter


def test_price_uses_eps_only_once_published_and_not_when_stale():
    prices = pd.Series(
        [100.0, 100.0, 100.0],
        index=pd.DatetimeIndex(["2024-02-01", "2024-03-01", "2026-01-01"]),
    )
    eps = pd.Series([1.0, 1.0, 1.0, 2.0], index=pd.DatetimeIndex(["2023-04-30", "2023-07-31", "2023-10-31", "2024-01-31"]))
    known = {"2024-01-31": pd.Timestamp("2024-02-21"), "2023-10-31": pd.Timestamp("2023-11-21")}
    bundle = compute_pe_history(prices, eps, known)
    # 1 Feb: the January quarter is not public yet, so no TTM (earlier window is
    # incomplete); 1 Mar: TTM 5.0 -> P/E 20; Jan 2026: TTM older than 460 days -> skipped.
    assert bundle["values"] == [20.0]

"""Load all SSI input series (Layers 1–3 per DATA_SOURCES.yaml)."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.macro_intelligence.data.cftc_pull import (
    fetch_cftc_asset_manager_net,
    fetch_cftc_fast_money_net,
    fetch_cftc_net_oi,
    refresh_cftc_zip_if_stale,
)
from src.sentiment_superindex.data.aaii_pull import fetch_aaii_spread
from src.sentiment_superindex.data.cftc_ssi import (
    cftc_layer3_snapshot,
    rm_fm_divergence_series,
)
from src.sentiment_superindex.data.cnn_fear_greed import load_cnn_series
from src.sentiment_superindex.data.margin_debt_pull import fetch_margin_debt
from src.sentiment_superindex.data.mcclellan_pull import fetch_mcclellan_oscillator
from src.sentiment_superindex.data.naaim_pull import fetch_naaim_exposure
from src.sentiment_superindex.data.nh_nl_pull import fetch_nh_nl_ratio
from src.sentiment_superindex.data.pct_200dma_pull import fetch_pct_above_200dma
from src.sentiment_superindex.data.put_call_pull import fetch_put_call_ema
from src.sentiment_superindex.data.skew_pull import fetch_skew
from src.sentiment_superindex.data.staleness import observation_as_of
from src.sentiment_superindex.data.yahoo_inputs import (
    hyg_lqd_4w_change_pct,
    rbsa_cta_equity_exposure,
    vix_ratio_series,
)

_CACHE: dict[str, pd.Series] = {}


def load_all_series(force: bool = False) -> dict[str, pd.Series]:
    if _CACHE and not force:
        return _CACHE

    # The SSI job had no way to obtain a newer COT file: only the *macro* pull path called
    # refresh, so SSI read whatever zip happened to be on disk. Combined with cron order --
    # SSI 04:00 ET against a CFTC release at Friday 15:30 ET -- Layer 3 ran up to 2.5 days
    # behind a release that had already published, then aged past its staleness cap and
    # dropped out entirely. Refreshing here is what closes that window.
    refresh_cftc_zip_if_stale()

    _CACHE.clear()
    _CACHE.update(
        {
            # Layer 2 scores and votes HYG/LQD on its 4-week % change, not the price-ratio level
            # (2026-11-24, user-approved Q1; Rohit's 12 Oct Q15 list). The level tracks bond
            # duration (daily changes corr -0.85 with TLT, 20 Aug-20 Nov) and sat at the 92nd pct
            # "risk on" during the Nov selloff. The 4-week change is stationary. Same key, so
            # weights, votes and ssi.db columns are unchanged; the raw value is now a % change.
            # Sign: a falling ratio (credit deteriorating) gives a negative z = fear = long.
            "hyg_lqd": hyg_lqd_4w_change_pct("2010-01-01").dropna().rename("hyg_lqd"),
            "rbsa_cta": rbsa_cta_equity_exposure(21, "2015-01-01"),
            "cnn_fg": load_cnn_series(),
            "vix_ratio": vix_ratio_series("2007-01-01"),
            "aaii_spread": fetch_aaii_spread(),
            "naaim_exposure": fetch_naaim_exposure(),
            "put_call_ema": fetch_put_call_ema(),
            "pct_above_200dma": fetch_pct_above_200dma("2015-01-01"),
            "mcclellan": fetch_mcclellan_oscillator("2010-01-01"),
            "skew": fetch_skew("1990-01-01"),
            "nh_nl_ratio": fetch_nh_nl_ratio("2010-01-01"),
            # Rohit 17 Dec 3b/3c: scored as net / open interest (the measure the CFTC card, Macro and
            # combos B/D rank), not raw net contracts. The page still shows the contracts.
            "cftc_fm_net": fetch_cftc_net_oi(),
            "cftc_rm_net": fetch_cftc_net_oi(asset_manager=True),
            "rm_fm_div": rm_fm_divergence_series(),
            "margin_debt": fetch_margin_debt(),
        }
    )
    return _CACHE


def values_as_of(series: dict[str, pd.Series], as_of: pd.Timestamp) -> dict[str, float | None]:
    """Point-in-time values with cadence-aware max-stale drop (see observation_as_of)."""
    out: dict[str, float | None] = {}
    for key, s in series.items():
        raw, _, _ = observation_as_of(s, as_of, series_key=key)
        out[key] = raw
    return out


def layer3_for_date(as_of: str) -> dict[str, Any]:
    return cftc_layer3_snapshot(as_of)

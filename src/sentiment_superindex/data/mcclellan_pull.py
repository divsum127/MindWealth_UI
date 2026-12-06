"""Classic McClellan oscillator: EMA(19) − EMA(39) of daily net advances (S&P 500)."""

from __future__ import annotations

import pandas as pd

from src.config_paths import SSI_DATA_DIR
from src.sentiment_superindex.data.scraper_utils import (
    filter_series_from,
    load_cached_series,
    merge_series,
    save_cached_series,
)
from src.sentiment_superindex.data.sp500_breadth import series_from_breadth

CACHE_CSV = SSI_DATA_DIR / "mcclellan_oscillator.csv"
# Rows to discard from the front of a freshly computed oscillator. The longer EMA has span 39, so
# roughly that many observations are needed before the difference reflects breadth rather than the
# seed value.
_EMA_WARMUP_ROWS = 40


def _classic_mcclellan(net_advances: pd.Series) -> pd.Series:
    """EMA(19) − EMA(39) of daily net advances.

    Missing days are **dropped, not zero-filled**. `fillna(0)` said "as many stocks fell as rose"
    on a day we simply had no data for — a fabricated neutral reading pushed through both EMAs,
    which then decay towards it for weeks. It also produced exact `0.0` oscillator values, which
    is how the artefacts were spotted: 16 of them on 2026-09-03, and another appearing at
    2021-09-03 as soon as the series was recomputed.

    Zero net advances is a real market state; no data is not. Conflating them is the bug.
    """
    net = net_advances.dropna()
    ema19 = net.ewm(span=19, adjust=False).mean()
    ema39 = net.ewm(span=39, adjust=False).mean()
    osc = (ema19 - ema39).dropna()
    # Discard the EMA warmup. With adjust=False both EMAs seed on the first observation, so their
    # difference is *exactly* 0.0 on row one and dominated by the seed for roughly a span after.
    # That is where the exact-zero artefacts came from: the daily pull recomputes over a rolling
    # 5-year window from a cold start, and `merge_series` prefers the new value, so every run
    # planted its window's cold-start zero over the warm cached value -- 2021-09-03 kept coming
    # back all through 2026-09-03 no matter how often the series was cleaned.
    osc = osc.iloc[_EMA_WARMUP_ROWS:]
    osc.name = "mcclellan"
    return osc.astype(float)


def fetch_mcclellan_oscillator(start: str = "2010-01-01") -> pd.Series:
    cached = load_cached_series(CACHE_CSV, value_col="oscillator")
    net = series_from_breadth("net_advances", start)
    live = _classic_mcclellan(net) if not net.empty else pd.Series(dtype=float)
    live = filter_series_from(live, start)
    # NOT filtered by `start`. The cache is our own accumulated history, and `start` is only
    # the floor this caller cares about -- pull_all passes "2015-01-01" here while the backfill
    # reaches 2014-01-02. Filtering the cache re-saved a truncated file on every daily run, which
    # is how the 2026-09-03 breadth backfill was silently reverted within the hour
    # (pct_above_200dma went 3,186 rows back to 1,677, starting 2020 again). Trimming the live
    # download is right; trimming our own history is data loss.
    merged = merge_series(cached, live)
    if not merged.empty:
        save_cached_series(merged, CACHE_CSV, value_col="oscillator")
    return merged

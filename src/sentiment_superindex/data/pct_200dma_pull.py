"""Percent of S&P 500 constituents above 200-day MA (full universe)."""

from __future__ import annotations

from src.config_paths import SSI_DATA_DIR
from src.sentiment_superindex.data.scraper_utils import (
    filter_series_from,
    load_cached_series,
    merge_series,
    save_cached_series,
)
from src.sentiment_superindex.data.sp500_breadth import series_from_breadth

CACHE_CSV = SSI_DATA_DIR / "pct_above_200dma.csv"


def fetch_pct_above_200dma(start: str = "2015-01-01") -> pd.Series:
    cached = load_cached_series(CACHE_CSV, value_col="pct")
    live = series_from_breadth("pct_above_200dma", start)
    live = filter_series_from(live, start)
    # NOT filtered by `start`. The cache is our own accumulated history, and `start` is only
    # the floor this caller cares about -- pull_all passes "2015-01-01" here while the backfill
    # reaches 2014-01-02. Filtering the cache re-saved a truncated file on every daily run, which
    # is how the 2026-09-03 breadth backfill was silently reverted within the hour
    # (pct_above_200dma went 3,186 rows back to 1,677, starting 2020 again). Trimming the live
    # download is right; trimming our own history is data loss.
    merged = merge_series(cached, live)
    if not merged.empty:
        save_cached_series(merged, CACHE_CSV, value_col="pct")
    return merged

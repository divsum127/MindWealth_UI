#!/usr/bin/env python3
"""Backfill the three S&P 500 breadth caches beyond the rolling 5-year download window.

Why this exists
---------------
``sp500_breadth.series_from_breadth(column, start)`` takes a ``start`` but only uses it to
*filter* the result -- it calls ``load_breadth_frame()`` with no arguments, which downloads
``period="5y"``. So the daily pull can never reach further back than five years, and the three
breadth caches only deepen by accretion:

* ``mcclellan_oscillator.csv`` and ``nh_nl_ratio.csv`` were backfilled by hand in Aug 2026 and
  start 2014.
* ``pct_above_200dma.csv`` never was, and starts 2020-01-02 -- so SSI Layer 2 runs on 5 of 6
  signals for every date before 2020, including the whole 2015-2019 stretch of the rebuilt
  ``ssi.db`` history.

This script downloads one long window explicitly, recomputes all three series from it, and
merges them into the caches. The daily path is untouched and stays on ``period="5y"``.

Caveats
-------
* The constituent list is today's S&P 500 (``sp500_constituents.csv``) applied backwards, so
  every breadth series here carries survivorship bias. That was already true of the existing
  cached history; this does not make it worse, but it is not point-in-time membership.
* ``DOWNLOAD_START`` sits a year before ``EMIT_FROM`` on purpose: ``pct_above_200dma`` needs 200
  trading days of warmup, the 52-week high/low counts need 252, and the McClellan oscillator is
  an EMA(19)-EMA(39) whose first weeks are biased by its own initialisation. Rows before
  ``EMIT_FROM`` are computed and then dropped.
* ``merge_series`` keeps the *new* value on a duplicate date, so re-running this recomputes
  overlapping recent dates from the same formula. That is intentional -- one formula, one series.

Usage
-----
    .venv/bin/python scripts/backfill_sp500_breadth.py --audit    # report only, writes nothing
    .venv/bin/python scripts/backfill_sp500_breadth.py --apply
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.sentiment_superindex.data.mcclellan_pull import (  # noqa: E402
    CACHE_CSV as MCCLELLAN_CSV,
    _classic_mcclellan,
)
from src.sentiment_superindex.data.nh_nl_pull import CACHE_CSV as NH_NL_CSV  # noqa: E402
from src.sentiment_superindex.data.pct_200dma_pull import CACHE_CSV as PCT_200DMA_CSV  # noqa: E402
from src.sentiment_superindex.data.scraper_utils import (  # noqa: E402
    filter_series_from,
    load_cached_series,
    merge_series,
    save_cached_series,
)
from src.sentiment_superindex.data.sp500_breadth import load_breadth_frame  # noqa: E402

DOWNLOAD_START = "2013-01-02"
EMIT_FROM = "2014-01-02"

# (label, breadth column, cache path, CSV value column, transform)
TARGETS = [
    ("pct_above_200dma", "pct_above_200dma", PCT_200DMA_CSV, "pct", None),
    ("nh_nl_ratio", "nh_nl_ratio", NH_NL_CSV, "ratio", None),
    ("mcclellan", "net_advances", MCCLELLAN_CSV, "oscillator", _classic_mcclellan),
]


def _describe(series: pd.Series) -> dict[str, object]:
    if series.empty:
        return {"rows": 0, "first": None, "last": None}
    return {
        "rows": int(len(series)),
        "first": str(series.index.min())[:10],
        "last": str(series.index.max())[:10],
    }


def backfill(*, apply_changes: bool, download_start: str, emit_from: str) -> dict[str, object]:
    frame = load_breadth_frame(force=True, start=download_start)
    if frame.empty:
        return {"error": "breadth download returned no rows", "download_start": download_start}

    report: dict[str, object] = {
        "download_start": download_start,
        "emit_from": emit_from,
        "breadth_frame": _describe(frame.iloc[:, 0].dropna()),
        "applied": apply_changes,
        "series": {},
    }

    for label, column, cache_path, value_col, transform in TARGETS:
        if column not in frame.columns:
            report["series"][label] = {"error": f"column {column} missing from breadth frame"}
            continue

        raw = frame[column].dropna().astype(float)
        computed = transform(raw) if transform else raw
        computed = filter_series_from(computed, emit_from)

        cached = load_cached_series(cache_path, value_col=value_col)
        merged = merge_series(cached, computed)

        report["series"][label] = {
            "cache": str(cache_path.relative_to(ROOT)),
            "before": _describe(cached),
            "computed": _describe(computed),
            "after": _describe(merged),
            "rows_added": int(len(merged) - len(cached)),
        }

        if apply_changes and not merged.empty:
            save_cached_series(merged, cache_path, value_col=value_col)

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write the merged series to the caches")
    parser.add_argument("--audit", action="store_true", help="report only (default)")
    parser.add_argument("--download-start", default=DOWNLOAD_START)
    parser.add_argument("--emit-from", default=EMIT_FROM)
    args = parser.parse_args()

    if args.apply and args.audit:
        parser.error("--apply and --audit are mutually exclusive")

    summary = backfill(
        apply_changes=args.apply,
        download_start=args.download_start,
        emit_from=args.emit_from,
    )
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()

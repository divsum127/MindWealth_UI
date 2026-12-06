"""Shared helpers for SSI / macro scrapers."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import pandas as pd
import requests

BROWSER_HEADERS: dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/html,application/xhtml+xml,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

CNN_HEADERS: dict[str, str] = {
    **BROWSER_HEADERS,
    "Referer": "https://www.cnn.com/markets/fear-and-greed",
    "Origin": "https://www.cnn.com",
}


def http_get(url: str, *, headers: dict[str, str] | None = None, timeout: int = 30) -> requests.Response:
    return requests.get(url, headers=headers or BROWSER_HEADERS, timeout=timeout)


def is_excel_content(content: bytes) -> bool:
    if len(content) < 4:
        return False
    if content[:2] == b"PK":  # xlsx/zip
        return True
    if content[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":  # legacy xls
        return True
    return False


def clamp_index_score(value: float, *, low: float = 0.0, high: float = 100.0) -> float | None:
    if value is None or pd.isna(value):
        return None
    v = float(value)
    if v < low or v > high:
        return None
    return v


def parse_cnn_historical_points(
    block: dict[str, Any] | None,
    *,
    clamp_0_100: bool = True,
) -> pd.Series:
    """Parse CNN graphdata sub-block with {data: [{x,y}, ...]}."""
    if not block or not isinstance(block, dict):
        return pd.Series(dtype=float)
    rows = []
    for pt in block.get("data") or []:
        if not isinstance(pt, dict):
            continue
        ts = pt.get("x")
        val = pt.get("y") if pt.get("y") is not None else pt.get("score")
        if val is None or ts is None:
            continue
        score = clamp_index_score(val) if clamp_0_100 else float(val)
        if score is None:
            continue
        try:
            dt = pd.to_datetime(ts, unit="ms" if isinstance(ts, (int, float)) else None)
            rows.append((dt, score))
        except Exception:
            continue
    if not rows:
        return pd.Series(dtype=float)
    s = pd.Series({d: v for d, v in rows}).sort_index()
    s.name = "score"
    return s.astype(float)


def load_cached_series(
    cache_path: Path,
    *,
    value_col: str = "value",
    date_col: str = "date",
    extra_col: str | None = None,
) -> pd.Series | tuple[pd.Series, pd.Series]:
    """Load a cached date-indexed series from CSV.

    If `extra_col` is given, also returns a second date-aligned Series with that column's raw
    (string) values -- used e.g. by the CNN F&G cache's `source` provenance tag
    (`real_cnn_api` / `wayback_reconstructed` / `crypto_proxy`). Omitting `extra_col` (the
    default) returns a single Series exactly as before -- fully backward compatible with every
    existing caller.
    """
    empty = pd.Series(dtype=float)
    if not cache_path.exists():
        return (empty, pd.Series(dtype=object)) if extra_col else empty
    df = pd.read_csv(cache_path, parse_dates=[date_col])
    if value_col not in df.columns:
        cols = [c for c in df.columns if c not in (date_col, extra_col)]
        if not cols:
            return (empty, pd.Series(dtype=object)) if extra_col else empty
        value_col = cols[0]
    df = df.set_index(date_col).sort_index()
    series = df[value_col].astype(float)
    if not extra_col:
        return series
    extra = df[extra_col] if extra_col in df.columns else pd.Series(index=series.index, dtype=object)
    return series, extra


def save_cached_series(
    series: pd.Series,
    cache_path: Path,
    *,
    value_col: str = "value",
    extra_col: str | None = None,
    extra_series: pd.Series | None = None,
) -> None:
    """Save a date-indexed series to CSV.

    If both `extra_col` and `extra_series` are given, writes a third column carrying
    `extra_series`'s values aligned to `series`'s (post-dropna) index -- used for provenance tags.
    Omitting them (the default) writes the original two-column `date,value_col` CSV -- fully
    backward compatible with every existing caller.
    """
    if series.empty:
        return
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    clean = series.dropna().sort_index()
    out = clean.reset_index()
    out.columns = ["date", value_col]
    if extra_col and extra_series is not None:
        out[extra_col] = out["date"].map(extra_series.to_dict())
    # Write to a per-process temp file and rename into place. Writing the cache in place let two
    # concurrent runs (the nightly job plus a backfill) interleave: on 2026-10-13 hyg.csv ended in
    # a torn "6-10-05,..." row, the date index came back as strings, and every SSI build died
    # with "'<' not supported between 'Timestamp' and 'str'". os.replace is atomic on POSIX.
    tmp = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
    out.to_csv(tmp, index=False)
    os.replace(tmp, cache_path)


def merge_series(existing: pd.Series, new: pd.Series) -> pd.Series:
    if existing.empty:
        return new.sort_index()
    if new.empty:
        return existing.sort_index()
    combined = pd.concat([existing, new])
    return combined[~combined.index.duplicated(keep="last")].sort_index()


def parse_html_table_dates(
    html: str,
    *,
    date_col_hint: str = "date",
    value_cols: list[str] | None = None,
) -> pd.DataFrame:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    table = soup.find("table")
    if table is None:
        return pd.DataFrame()
    rows = []
    headers: list[str] = []
    for tr in table.find_all("tr"):
        cells = [td.get_text(strip=True) for td in tr.find_all(["th", "td"])]
        if not cells:
            continue
        if not headers and any("date" in c.lower() for c in cells):
            headers = [c.lower().replace(" ", "_") for c in cells]
            continue
        if not headers:
            headers = [f"col{i}" for i in range(len(cells))]
        if len(cells) < len(headers):
            cells += [""] * (len(headers) - len(cells))
        rows.append(dict(zip(headers, cells[: len(headers)])))
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    date_col = next((c for c in df.columns if date_col_hint in c), df.columns[0])
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col])
    if value_cols:
        for c in value_cols:
            if c in df.columns:
                df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce")
    return df.set_index(date_col).sort_index()


def clean_numeric_series(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").dropna().astype(float)


def normalize_cnn_component(block: dict[str, Any] | None, window: int = 252) -> pd.Series:
    """Map CNN internal y-values to 0–100 via rolling percentile (for breadth/strength)."""
    raw = parse_cnn_historical_points(block, clamp_0_100=False)
    if raw.empty:
        return raw
    if raw.max() <= 100 and raw.min() >= 0:
        return raw.astype(float)
    out: list[float] = []
    for i in range(len(raw)):
        hist = raw.iloc[max(0, i - window + 1) : i + 1]
        out.append(float((hist <= raw.iloc[i]).sum() / len(hist) * 100))
    return pd.Series(out, index=raw.index, dtype=float)


def filter_series_from(series: pd.Series, start: str | None) -> pd.Series:
    if series.empty or not start:
        return series
    if not isinstance(series.index, pd.DatetimeIndex):
        return series
    return series.loc[series.index >= pd.Timestamp(start)]

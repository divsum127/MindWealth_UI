"""The trading date MindWealth's prices are "as of", for the chatbot's DATA AS-OF line.

``data_fetch_datetime.json`` stamps when the nightly fetch *ran*, not which close
it holds. A Sunday run (2026-11-22 17:00 ET) holds Friday 20 Nov prices, yet the
prompt said "prices and signals as of last close: 2026-11-22", a non-trading day
the model then repeated to Rohit beside "Current Price ... (as of 2026-11-20)".

The last close is the latest bar on or before the fetch date in the synced daily
price files (US index/ETF references). Holidays come out right because the file
has no bar for them. Weekend roll-back is the fallback when no file is readable.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, Optional

_REFERENCE_SYMBOLS = ("SPY", "^GSPC", "QQQ")


def _fetch_date() -> Optional[date]:
    try:
        from src.utils.helpers import get_data_fetch_datetime

        stamp = get_data_fetch_datetime()
    except Exception:  # noqa: BLE001 - header is advisory
        return None
    if isinstance(stamp, dict):
        value = stamp.get("date") or stamp.get("datetime")
    else:
        value = stamp
    match = re.search(r"(\d{4}-\d{2}-\d{2})", str(value or ""))
    return date.fromisoformat(match.group(1)) if match else None


def _last_bar_date(path: Path, not_after: date) -> Optional[date]:
    """Latest Date in a daily OHLC CSV on or before ``not_after`` (reads the tail only)."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - 4096))
            tail = fh.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return None
    best: Optional[date] = None
    for line in tail:
        m = re.match(r"(\d{4}-\d{2}-\d{2})", line)
        if not m:
            continue
        d = date.fromisoformat(m.group(1))
        if d <= not_after and (best is None or d > best):
            best = d
    return best


def _weekday_rollback(d: date) -> date:
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def last_close_date(
    fetch: Optional[date] = None,
    stock_dirs: Optional[Iterable[Path]] = None,
) -> Optional[str]:
    """YYYY-MM-DD of the last trading close held by the current data, or None."""
    fetch = fetch or _fetch_date()
    if fetch is None:
        return None
    if stock_dirs is None:
        try:
            from chatbot.config import STOCK_DATA_DIR

            stock_dirs = [Path(STOCK_DATA_DIR)]
        except Exception:  # noqa: BLE001
            stock_dirs = []
    for directory in stock_dirs:
        for sym in _REFERENCE_SYMBOLS:
            bar = _last_bar_date(Path(directory) / f"{sym}.csv", fetch)
            if bar is not None:
                return bar.isoformat()
    return _weekday_rollback(fetch).isoformat()

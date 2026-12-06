"""StockCharts.com latest-value reader for weekly sentiment surveys (NAAIM, AAII).

Rohit sir pointed us at StockCharts for AAII after the 29 Jul gap and asked three times whether
we could read it. Tested 2026-11-23 from this host, no login:

    GET https://stockcharts.com/j-sum/sum?cmd=symsum&symbol=!AAIIBULL  -> 33.30 ("AAII Bulls")
    GET https://stockcharts.com/j-sum/sum?cmd=symsum&symbol=!AAIIBEAR  -> 42.20 ("AAII Bears")
    GET https://stockcharts.com/j-sum/sum?cmd=symsum&symbol=!NAAIM     -> 51.22 ("NAAIM Exposure Index")

Bulls - bears = -8.90, identical to the aaii.com spreadsheet's 19 Nov spread (-8.8889), so the
two AAII sources agree. ``$AAIIBULL`` / ``$NAAIM`` (dollar prefix) answer "not found"; the
sentiment series use the ``!`` prefix.

The endpoint returns only the latest value (no history and no observation date: ``latestTrade``
is today's date for these series). The caller dates the print to the survey's own weekday and
refuses to re-date an unchanged value, so a pre-release read never becomes a new observation.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote

from src.sentiment_superindex.data.scraper_utils import BROWSER_HEADERS, http_get

logger = logging.getLogger(__name__)

SYMSUM_URL = "https://stockcharts.com/j-sum/sum?cmd=symsum&symbol={symbol}"


def fetch_latest(symbol: str, timeout: int = 20) -> float | None:
    """Latest close StockCharts publishes for ``symbol`` (e.g. ``!NAAIM``); None on any failure."""
    url = SYMSUM_URL.format(symbol=quote(symbol, safe=""))
    try:
        resp = http_get(url, headers=BROWSER_HEADERS, timeout=timeout)
        resp.raise_for_status()
        data: dict[str, Any] = resp.json()
    except Exception as exc:  # network, JSON, HTTP
        logger.warning("StockCharts %s read failed: %s", symbol, exc)
        return None
    raw = data.get("lastClose") or data.get("close")
    if raw in (None, "", 0):
        logger.warning("StockCharts %s: no value (%s)", symbol, str(data.get("perf"))[:120])
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def last_weekday_on_or_before(today: date, weekday: int) -> date:
    """Most recent ``weekday`` (Mon=0 .. Sun=6) on or before ``today``."""
    return today - timedelta(days=(today.weekday() - weekday) % 7)


def date_weekly_print(
    value: float,
    *,
    survey_weekday: int,
    today: date,
    last_cached_date: date | None,
    last_cached_value: float | None,
    tol: float = 1e-6,
) -> date | None:
    """Date to file a StockCharts weekly print under, or None when it is not a new observation.

    The print is filed on the latest survey weekday on or before ``today``. If the value equals
    the newest cached print and that print is from an earlier week, the new survey has not been
    published yet (we read before release) -- return None rather than copy last week forward.
    """
    survey_day = last_weekday_on_or_before(today, survey_weekday)
    if (
        last_cached_date is not None
        and last_cached_value is not None
        and abs(float(last_cached_value) - float(value)) <= tol
        and last_cached_date < survey_day
    ):
        return None
    return survey_day

"""NYSE full holidays and early (13:00 ET) closes, for settling Yahoo daily bars.

Hardcoded from the NYSE published calendar so the nightly needs no network call and the tests
are deterministic. Years outside the table fall back to a normal 16:00 close and a warning, so an
unlisted early close drops a settled bar (one session of lag) rather than storing an unsettled one.
Extend the tables each December from https://www.nyse.com/markets/hours-calendars.
"""

from __future__ import annotations

import logging
from datetime import date, time

logger = logging.getLogger(__name__)

NYSE_HOLIDAYS: frozenset[date] = frozenset(
    date.fromisoformat(d)
    for d in (
        # 2024
        "2024-01-01", "2024-01-15", "2024-02-19", "2024-03-29", "2024-05-27", "2024-06-19",
        "2024-07-04", "2024-09-02", "2024-11-28", "2024-12-25",
        # 2025 (9 Jan: national day of mourning, President Carter)
        "2025-01-01", "2025-01-09", "2025-01-20", "2025-02-17", "2025-04-18", "2025-05-26",
        "2025-06-19", "2025-07-04", "2025-09-01", "2025-11-27", "2025-12-25",
        # 2026
        "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
        "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
        # 2027
        "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18",
        "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
        # 2028 (1 Jan falls on a Saturday and is not observed)
        "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", "2028-07-04",
        "2028-09-04", "2028-11-23", "2028-12-25",
    )
)

NYSE_EARLY_CLOSES: frozenset[date] = frozenset(
    date.fromisoformat(d)
    for d in (
        "2024-07-03", "2024-11-29", "2024-12-24",
        "2025-07-03", "2025-11-28", "2025-12-24",
        "2026-11-27", "2026-12-24",
        "2027-11-26",
        "2028-07-03", "2028-11-24",
    )
)

_COVERED_YEARS = frozenset(d.year for d in NYSE_HOLIDAYS)
REGULAR_CLOSE = time(16, 0)
EARLY_CLOSE = time(13, 0)


def is_nyse_holiday(day: date) -> bool:
    return day in NYSE_HOLIDAYS


def nyse_close_time(day: date) -> time | None:
    """Cash-session close in ET for ``day``; None on weekends and NYSE holidays."""
    if day.weekday() >= 5 or day in NYSE_HOLIDAYS:
        return None
    if day.year not in _COVERED_YEARS:
        logger.warning("NYSE calendar has no %s entries; assuming a 16:00 ET close", day.year)
    return EARLY_CLOSE if day in NYSE_EARLY_CLOSES else REGULAR_CLOSE

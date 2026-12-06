"""Which COT report was public at a given close (Rohit 30 Nov 2026, decision 6).

"F: use only the COT report public at that week's close, and re-derive past fires and hit rates."
The rule applies to every combo with a CFTC leg (B, D, D-confirmed, E, F).

CFTC positions are dated Tuesday and released Friday at 15:30 ET, before the 16:00 cash close, so
position date T is usable on any close on or after T + ``cftc.release_lag_days`` (3). A US federal
holiday on one of ``cftc.release_holiday_weekdays`` (Wed/Thu/Fri by default) of the release week
pushes the release one business day per holiday: Thanksgiving week releases on Monday.

Live nightly runs never see an unreleased report (the CFTC zip only holds released ones). The rule
matters for historical replays, backfills and the daily card panel, which read the full history.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from src.macro_intelligence.config import load_config


def _cfg() -> tuple[int, tuple[int, ...]]:
    c = load_config().get("cftc", {}) or {}
    lag = int(c.get("release_lag_days", 3))
    days = tuple(int(d) for d in (c.get("release_holiday_weekdays") or [2, 3, 4]))
    return lag, days


def _overrides() -> dict[pd.Timestamp, pd.Timestamp]:
    """CONFIG ``cftc.release_date_overrides`` {position_date: release_date} (shutdown catch-ups)."""
    raw = (load_config().get("cftc", {}) or {}).get("release_date_overrides") or {}
    return {pd.Timestamp(k).normalize(): pd.Timestamp(v).normalize() for k, v in raw.items()}


@lru_cache(maxsize=1)
def _federal_holidays() -> frozenset[pd.Timestamp]:
    from pandas.tseries.holiday import USFederalHolidayCalendar

    hol = USFederalHolidayCalendar().holidays("2000-01-01", "2035-12-31")
    return frozenset(pd.Timestamp(d).normalize() for d in hol)


@lru_cache(maxsize=1)
def _nyse_holidays() -> frozenset[pd.Timestamp]:
    """NYSE full holidays: the hardcoded table where it exists, else federal holidays minus
    Columbus/Veterans Day plus Good Friday (close enough for history; no network)."""
    from pandas.tseries.holiday import GoodFriday, USFederalHolidayCalendar

    from src.macro_intelligence.data.us_market_calendar import NYSE_HOLIDAYS

    covered = {d.year for d in NYSE_HOLIDAYS}
    out = {pd.Timestamp(d) for d in NYSE_HOLIDAYS}
    for d in USFederalHolidayCalendar().holidays("2000-01-01", "2035-12-31"):
        ts = pd.Timestamp(d)
        if ts.year in covered or (ts.month == 10 and ts.weekday() == 0) or (ts.month == 11 and ts.day == 11) \
                or (ts.month == 11 and ts.weekday() == 4 and ts.day in (10, 12)):
            continue
        out.add(ts.normalize())
    for d in GoodFriday.dates("2000-01-01", "2035-12-31"):
        if pd.Timestamp(d).year not in covered:
            out.add(pd.Timestamp(d).normalize())
    return frozenset(out)


def last_session_on_or_before(as_of: pd.Timestamp | str) -> pd.Timestamp:
    """Last NYSE session on or before ``as_of`` (the close a stored reading belongs to)."""
    d = pd.Timestamp(as_of).normalize()
    hol = _nyse_holidays()
    while d.weekday() >= 5 or d in hol:
        d -= pd.Timedelta(days=1)
    return d


def release_date(position_date: pd.Timestamp | str) -> pd.Timestamp:
    """Public release date of the COT report for Tuesday ``position_date``.

    The Friday of the position week, moved one business day per federal holiday on Wed-Fri of
    that week (matches the 52 published 2026 dates, R3); CONFIG overrides win (shutdowns).
    """
    pos = pd.Timestamp(position_date).normalize()
    ov = _overrides()
    if pos in ov:
        return ov[pos]
    lag, weekdays = _cfg()
    # Friday of the position week (positions are Tuesday, or Monday/Wednesday in holiday weeks).
    friday = pos + pd.Timedelta(days=(4 - pos.weekday()) % 7)
    rel = friday if pos.weekday() <= 4 else pos + pd.Timedelta(days=lag)
    hol = _federal_holidays()
    week_start = friday - pd.Timedelta(days=4)
    delays = sum(
        1
        for k in range(5)
        if (week_start + pd.Timedelta(days=k)) in hol and (week_start + pd.Timedelta(days=k)).weekday() in weekdays
    )
    while delays > 0:
        rel += pd.Timedelta(days=1)
        if rel.weekday() < 5 and rel not in hol:
            delays -= 1
    while rel.weekday() >= 5 or rel in hol:
        rel += pd.Timedelta(days=1)
    return rel


def public_as_of(series: pd.Series, as_of: pd.Timestamp | str) -> pd.Series:
    """``series`` (indexed by position date) cut to reports public at the close ``as_of`` belongs to.

    Public = release date <= the last NYSE session on or before ``as_of`` (the 15:30 ET release
    precedes the 16:00 close, so a same-day release counts; on Good Friday the market is shut, so
    that day's release is not public for the Thursday close the reading carries).
    """
    if series is None or series.empty:
        return series
    ts = pd.Timestamp(as_of).normalize()
    session = last_session_on_or_before(ts)
    hist = series.loc[:ts]
    if hist.empty:
        return hist
    drop = [d for d in hist.index[-4:] if release_date(d) > session]
    return hist.drop(index=drop) if drop else hist


def public_cutoff(series: pd.Series, as_of: pd.Timestamp | str) -> pd.Timestamp | None:
    """Latest position date public at the ``as_of`` close (None when nothing is public)."""
    hist = public_as_of(series, as_of)
    if hist is None or hist.empty:
        return None
    return pd.Timestamp(hist.index[-1])


def release_indexed(series: pd.Series) -> pd.Series:
    """Re-index a position-dated series by release date, for as-of joins onto trading days."""
    if series is None or series.empty:
        return series
    out = series.copy()
    out.index = pd.DatetimeIndex([release_date(d) for d in series.index])
    return out[~out.index.duplicated(keep="last")].sort_index()

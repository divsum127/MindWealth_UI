"""Yahoo Finance pulls for Runic variables."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import yfinance as yf

from src.macro_intelligence.data.us_market_calendar import (
    REGULAR_CLOSE,
    is_nyse_holiday,
    nyse_close_time,
)

_ET = ZoneInfo("America/New_York")
# Time after the cash close for the final print to settle: VIX / VIX3M finalise at 16:15 ET on a
# normal day and 13:15 ET on an NYSE early-close day, so close + 20 min covers both.
_SETTLE_DELAY = timedelta(minutes=20)
# Futures and FX daily bars keep moving until the 17:00 ET session break, so the nightly (16:30 ET)
# stored a still-trading gold / silver bar as that day's close: on 30 Nov 2026 the GSR row read +7.9%
# against +9.1% on the final bars (Rohit 11 Dec point 15).
_ROUND_THE_CLOCK_CLOSE = time(17, 0)
_ROUND_THE_CLOCK_SUFFIXES = ("=F", "=X")


def _settled_at(day: date, round_the_clock: bool = False) -> datetime:
    close_t = _ROUND_THE_CLOCK_CLOSE if round_the_clock else (nyse_close_time(day) or REGULAR_CLOSE)
    return datetime.combine(day, close_t, tzinfo=_ET) + _SETTLE_DELAY


def session_settled(as_of: str, now: datetime | None = None) -> bool:
    """True when the US cash session dated ``as_of`` has a final close (a past date always has)."""
    day = pd.Timestamp(as_of).date()
    now_et = (now or datetime.now(_ET)).astimezone(_ET)
    return now_et.date() > day or (now_et.date() == day and now_et >= _settled_at(day))


def drop_unfinished_bar(
    close: pd.Series, now: datetime | None = None, round_the_clock: bool = False
) -> pd.Series:
    """Drop today's Yahoo bar while the US session is still settling (Rohit 7 Nov: "default
    everything at daily close"). yfinance returns a live partial bar for the current day, so a
    nightly run before the settle time stored the intraday VIX / VXTS / GSR level as the close.

    The settle time follows the NYSE calendar: 16:20 ET normally, 13:20 ET on early-close days
    (27 Nov 2026 closed at 13:00), so a run after a half-day close keeps that day's close.
    ``round_the_clock`` (futures, FX) waits for 17:20 ET instead.
    """
    if close.empty:
        return close
    now_et = (now or datetime.now(_ET)).astimezone(_ET)
    if now_et.weekday() >= 5:
        return close
    # On a weekday NYSE holiday futures / FX may still print a live bar; keep the 16:00 rule.
    if now_et < _settled_at(now_et.date(), round_the_clock):
        today = pd.Timestamp(now_et.date())
        close = close[close.index.normalize() < today]
    return close


def drop_holiday_bars(close: pd.Series) -> pd.Series:
    """Drop bars dated on NYSE full holidays. Since 2026 Yahoo prints a ^VIX bar from the
    Cboe global-trading-hours session on US holidays (25 May, 7 Sep, 26 Nov 2026); it is not a
    settled close and became the 27 Nov VIX reading (26.80) and the next day's prior close."""
    if close.empty:
        return close
    keep = [not is_nyse_holiday(ts.date()) for ts in close.index]
    return close[keep]


def fetch_yahoo_close(ticker: str, start: str = "1990-01-01") -> pd.Series:
    data = yf.download(ticker, start=start, progress=False, auto_adjust=True)
    if data.empty:
        return pd.Series(dtype=float)
    if isinstance(data.columns, pd.MultiIndex):
        close = data["Close"].iloc[:, 0] if "Close" in data.columns.get_level_values(0) else data.iloc[:, 0]
    else:
        close = data["Close"] if "Close" in data.columns else data.iloc[:, 0]
    close.index = pd.to_datetime(close.index).tz_localize(None)
    close = drop_unfinished_bar(close.dropna().astype(float), round_the_clock=ticker.endswith(_ROUND_THE_CLOCK_SUFFIXES))
    if ticker.startswith("^"):
        # US cash indices only; futures (GC=F, SI=F) and FX trade on some NYSE holidays.
        close = drop_holiday_bars(close)
    return close


def rolling_pct_change(series: pd.Series, periods: int = 20) -> pd.Series:
    s = series.sort_index()
    return ((s / s.shift(periods)) - 1) * 100


def calendar_pct_change(series: pd.Series, calendar_days: int = 28) -> pd.Series:
    """v3 ROC: percent change vs value N calendar days ago (not trading bars)."""
    s = series.sort_index()
    # Lookback is CALENDAR days (Timedelta). ffill on the shifted index is UNLIMITED and
    # fills from the last trading-day print on or before each calendar lookback date.
    prior = s.reindex(s.index - pd.Timedelta(days=calendar_days), method="ffill")
    prior.index = s.index
    return ((s / prior) - 1) * 100


def vix_term_structure(start: str = "2007-01-01") -> pd.Series:
    """VIX term structure ratio: ^VIX3M (93-day) ÷ ^VIX (30-day).

    Ratio > 1  → contango (calm, normal).  Threshold ≥ 1.10 = Combo D watch.
    Ratio < 1  → backwardation (near-term panic). Threshold ≤ 0.95 = Combo G watch.

    Primary ticker : ^VIX3M  (CBOE 93-day implied vol — available from ~2007)
    Fallback ticker: ^VXV    (equivalent 93-day series; now delisted, useful for
                              older historical research only)
    """
    vix3m = fetch_yahoo_close("^VIX3M", start=start)
    if vix3m.empty:
        # ^VXV was the predecessor 93-day series; delisted but may cover older history
        vix3m = fetch_yahoo_close("^VXV", start=start)
    vix = fetch_yahoo_close("^VIX", start=start)
    aligned = pd.DataFrame({"vix": vix, "vix3m": vix3m}).dropna()
    return (aligned["vix3m"] / aligned["vix"]).rename("vxts")


def gsr_ratio(start: str = "1990-01-01") -> pd.Series:
    gold = fetch_yahoo_close("GC=F", start=start)
    silver = fetch_yahoo_close("SI=F", start=start)
    df = pd.DataFrame({"gold": gold, "silver": silver}).dropna()
    return (df["gold"] / df["silver"]).rename("gsr")


def spx_weekly_returns(start: str = "1950-01-01") -> pd.Series:
    spx = fetch_yahoo_close("^GSPC", start=start)
    weekly = spx.resample("W-FRI").last().dropna()
    return weekly.pct_change() * 100


def spx_with_50wma(start: str = "1990-01-01") -> pd.DataFrame:
    spx = fetch_yahoo_close("^GSPC", start=start)
    if spx.empty:
        return pd.DataFrame(columns=["close", "wma50", "weekly_ret_pct", "above_50wma"])
    if not isinstance(spx.index, pd.DatetimeIndex):
        spx.index = pd.to_datetime(spx.index)
    weekly = spx.resample("W-FRI").last().dropna()
    wma50 = weekly.rolling(50).mean()
    weekly_ret = weekly.pct_change() * 100
    return pd.DataFrame(
        {
            "close": weekly,
            "wma50": wma50,
            "weekly_ret_pct": weekly_ret,
            "above_50wma": weekly > wma50,
        }
    ).dropna(subset=["close"])

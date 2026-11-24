"""FRED data pulls for Runic variables."""

from __future__ import annotations

import os
from datetime import datetime

import pandas as pd
import requests

FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"


def _fred_api_key() -> str | None:
    return os.environ.get("FRED_API_KEY") or None


def fetch_fred_series(series_id: str, start: str = "1990-01-01") -> pd.Series:
    key = _fred_api_key()
    if key:
        try:
            from fredapi import Fred

            fred = Fred(api_key=key)
            s = fred.get_series(series_id, observation_start=start)
            s.index = pd.to_datetime(s.index)
            return s.dropna().astype(float)
        except Exception:
            pass
    # Fallback: FRED public CSV
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}"
    df = pd.read_csv(url)
    date_col = "DATE" if "DATE" in df.columns else "observation_date"
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.set_index(date_col)
    col = series_id if series_id in df.columns else df.columns[0]
    s = pd.to_numeric(df[col], errors="coerce").dropna()
    s = s[s.index >= pd.Timestamp(start)]
    s.index = pd.to_datetime(s.index)
    return s.astype(float)


def fetch_dff(start: str = "1990-01-01") -> pd.Series:
    """Daily effective federal funds rate (FRED DFF)."""
    return fetch_fred_series("DFF", start=start)


WTI_SPOT_SERIES = "DCOILWTICO"
WTI_SPOT_SOURCE = "FRED: DCOILWTICO (WTI spot, Cushing)"
WTI_FUTURES_SOURCE = "Yahoo Finance: CL=F (front-month futures, fallback)"
WTI_SPOT_MAX_STALE_DAYS = 7


def fetch_wti_spot(start: str = "1985-01-01", as_of: str | None = None) -> tuple[pd.Series, str]:
    """WTI price series for the Runic 4-week change, and the source label it came from.

    Rohit 29 Oct (macro_tasks 4.6): "SHIFT TO FRED SPOT ASSUMING IT IS RELIABLE AND STABLE".
    CL=F rolls front month, so a 28-day change across a roll compares two contracts (6 Oct:
    -3.9% on CL=F vs +2.2% spot). Spot has no roll and publishes with a one-day lag.
    Non-positive prints (20 Apr 2020, -36.98) are dropped: a percent change off a negative
    base is meaningless. Falls back to CL=F only when FRED is unreachable or stale.
    """
    ref = pd.Timestamp(as_of) if as_of else pd.Timestamp.now().normalize()
    try:
        spot = fetch_fred_series(WTI_SPOT_SERIES, start)
        spot = spot[spot > 0]
        if len(spot) >= 100 and (ref - spot.index.max()).days <= WTI_SPOT_MAX_STALE_DAYS:
            return spot, WTI_SPOT_SOURCE
    except Exception:
        pass
    from src.macro_intelligence.data.yahoo_pull import fetch_yahoo_close

    return fetch_yahoo_close("CL=F", start), WTI_FUTURES_SOURCE


def walcl_mom_pct(walcl: pd.Series) -> pd.Series:
    walcl = walcl.sort_index().dropna()
    weekly = walcl.resample("W-FRI").last().dropna()
    mom = weekly.pct_change(4) * 100
    return mom.dropna()


def steepen_bps_post_inversion_trough(spread_bps: pd.Series) -> pd.Series:
    """
    Weekly steepening metric for curve regime labelling.

    After an inversion episode (spread < 0), track the trough and measure rise
    from trough. Also compute 4-week change. Use the larger of the two when a
    post-inversion trough exists — matches F4 steepening-short mechanism and
    fixes false NORMAL when simple diff(20) is negative but spread is recovering
    from a deep inversion trough.
    """
    weekly = spread_bps.resample("W-FRI").last().dropna()
    if weekly.empty:
        return pd.Series(dtype=float)

    trough: float | None = None
    was_positive = False
    steepen_weekly: list[float] = []
    for i, val in enumerate(weekly):
        if val < 0:
            if was_positive:
                trough = float(val)
                was_positive = False
            else:
                trough = min(trough, val) if trough is not None else float(val)
        elif val >= 0 and trough is not None:
            was_positive = True
        chg_4wk = float(val - weekly.iloc[i - 4]) if i >= 4 else float("nan")
        if trough is not None:
            from_trough = float(val - trough)
            if i >= 4 and chg_4wk == chg_4wk:
                steepen_weekly.append(max(from_trough, chg_4wk))
            else:
                steepen_weekly.append(from_trough)
        else:
            steepen_weekly.append(chg_4wk)

    steepen_w = pd.Series(steepen_weekly, index=weekly.index)
    # spread_bps.index is daily (FRED T10Y2Y). Unlimited ffill: each weekly steepen value
    # carries to every calendar/trading day until the next Friday evaluation.
    return steepen_w.reindex(spread_bps.index, method="ffill")  # limit=None


def fetch_dgs2(start: str = "1990-01-01") -> pd.Series:
    """Daily 2Y Treasury yield (FRED DGS2)."""
    return fetch_fred_series("DGS2", start=start)


def fetch_dgs10(start: str = "1990-01-01") -> pd.Series:
    """Daily 10Y Treasury yield (FRED DGS10)."""
    return fetch_fred_series("DGS10", start=start)


def fetch_dgs30(start: str = "1990-01-01") -> pd.Series:
    """Daily 30Y Treasury yield (FRED DGS30)."""
    return fetch_fred_series("DGS30", start=start)


def fetch_t10y2y(start: str = "1976-01-01") -> pd.Series:
    """Daily 10Y-2Y spread in percent (FRED T10Y2Y)."""
    return fetch_fred_series("T10Y2Y", start=start)


def curve_features(t10y2y: pd.Series) -> pd.DataFrame:
    t10y2y = t10y2y.sort_index()
    spread_bps = t10y2y * 100  # FRED T10Y2Y is in percent
    steepen_simple = spread_bps.diff(20)  # ~4 weeks daily (legacy)
    steepen_post_trough = steepen_bps_post_inversion_trough(spread_bps)
    # Rohit 15 Oct 4.10: STEEPENING follows F2a = plain 4-week change >= +15bps. The
    # from-inversion-trough rise belongs to F4 (parked) and must not drive the label or tier,
    # so it is kept in its own column and nothing in the label/tier path reads it.
    return pd.DataFrame(
        {
            "spread_bps": spread_bps,
            "steepen_4wk_bps": steepen_simple,
            "steepen_4wk_simple_bps": steepen_simple,
            "steepen_from_trough_bps": steepen_post_trough.combine_first(steepen_simple),
        }
    )

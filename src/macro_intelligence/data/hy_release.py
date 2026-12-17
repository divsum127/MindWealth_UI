"""HY OAS as known at the decision time (Rohit 11 Dec 2026 point 3).

FRED publishes the ICE HY spread for day t on the next morning, so a decision at the close of t can
only use the value for t-1 -- the rule decision 6 already applies to the COT report. Stored rows are
mixed: rows before 4 Nov 2026 (and any row re-pulled the next day) hold the SAME-day value, nightly
rows since then hold the previous day's value with ``meta_json.source_date`` saying which. This module
reads them by observation date, so no stored row has to be rewritten.

``CONFIG.yaml hy_timing.known_at_close`` switches it per combo (``default`` covers the rest). While a
combo is off, its behaviour is exactly what it was.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from src.macro_intelligence.config import load_config


def known_at_close_enabled(combo: str | None = None) -> bool:
    cfg = (load_config().get("hy_timing") or {}).get("known_at_close", False)
    if isinstance(cfg, dict):
        return bool(cfg.get(combo, cfg.get("default", False)))
    return bool(cfg)


def observation_date(date: str, meta_json: str | None) -> pd.Timestamp:
    try:
        src = (json.loads(meta_json) if meta_json else {}).get("source_date")
    except (TypeError, ValueError):
        src = None
    return pd.Timestamp(src or date)


def public_at_close(series: pd.Series, as_of: str | pd.Timestamp) -> pd.Series:
    """Part of an observation-dated HY series published by the close of ``as_of`` (dates before it)."""
    return series[series.index < pd.Timestamp(as_of).normalize()]


def stored_by_observation() -> pd.Series:
    """Stored HY OAS (percent) keyed by the day the spread is for, not the day it was stored."""
    from src.macro_intelligence.db.connection import get_connection

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT date, raw_value, meta_json FROM daily_readings WHERE var_id='HY' AND raw_value IS NOT NULL ORDER BY date"
        ).fetchall()
    s = pd.Series([float(r["raw_value"]) for r in rows],
                  index=pd.DatetimeIndex([observation_date(r["date"], r["meta_json"]) for r in rows]), dtype=float)
    s = s.where(s < 50, s / 100.0)  # a few legacy rows are in bps
    return s[~s.index.duplicated(keep="last")].sort_index()


def change_known_at_close(obs: pd.Series, as_of: str | pd.Timestamp, days: int) -> float | None:
    """Change in bps over ``days`` calendar days, ending at the last value public at the close."""
    known = public_at_close(obs, as_of)
    if len(known) < 2:
        return None
    prior = known.loc[: known.index[-1] - pd.Timedelta(days=days)]
    return None if prior.empty else round((float(known.iloc[-1]) - float(prior.iloc[-1])) * 100.0, 6)


def reading_known_at_close(conn: Any, as_of: str) -> dict[str, Any] | None:
    """Latest stored HY row whose spread was public at the close of ``as_of``."""
    for r in conn.execute(
        "SELECT * FROM daily_readings WHERE var_id='HY' AND date <= ? ORDER BY date DESC LIMIT 10", (as_of,)
    ).fetchall():
        if observation_date(r["date"], r["meta_json"]) < pd.Timestamp(as_of):
            return dict(r)
    return None

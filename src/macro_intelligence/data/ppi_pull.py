"""PPI final demand prints into ``pending_releases`` (Rohit 30 Nov outstanding 8; 11 Dec point 4).

Actual: FRED ``PPIFIS`` (final demand, SA index), headline m/m %, on the BLS release date (FRED
release 46). Consensus: Trading Economics' PPI MoM calendar, our CPI consensus feed ("If Trading
Economics carries PPI consensus, switch to the surprise and say so"). Where TE has a print, TE's
first-published actual is kept, because FRED later revises it (Sep 2026: 1.3 published, 1.4 revised)
and a surprise is measured on the published number. TE shows only the last two prints and the next
one, so older rows stay actual-only and are judged by the 3-month-average rule in combo_c_cancel.
"""

from __future__ import annotations

import logging
import os
from typing import Any

import pandas as pd
import requests

from src.macro_intelligence.config import load_config
from src.macro_intelligence.data.fred_pull import fetch_fred_series
from src.macro_intelligence.db.connection import get_connection

logger = logging.getLogger(__name__)


def _cfg() -> dict[str, Any]:
    return {
        "fred_series": "PPIFIS",
        "fred_release_id": 46,
        "consensus_proxy": "trailing_mean",
        "consensus_proxy_months": 3,
        **(load_config().get("ppi_release") or {}),
    }


def fetch_ppi_release_dates(release_id: int) -> list[pd.Timestamp]:
    """BLS PPI release dates from the FRED release calendar (needs FRED_API_KEY)."""
    key = os.environ.get("FRED_API_KEY")
    if not key:
        return []
    out: list[pd.Timestamp] = []
    offset = 0
    for _ in range(5):
        resp = requests.get(
            "https://api.stlouisfed.org/fred/release/dates",
            params={
                "release_id": release_id, "api_key": key, "file_type": "json", "limit": 1000,
                "offset": offset, "sort_order": "asc", "include_release_dates_with_no_data": "false",
            },
            timeout=30,
        )
        resp.raise_for_status()
        items = resp.json().get("release_dates", [])
        out += [pd.Timestamp(i["date"]) for i in items if i.get("date")]
        if len(items) < 1000:
            break
        offset += 1000
    return sorted(set(out))


def build_ppi_prints(
    index: pd.Series,
    release_dates: list[pd.Timestamp],
    *,
    proxy_months: int = 3,
) -> list[dict[str, Any]]:
    """Pair each monthly MoM print with its release date.

    The newest month takes the first release more than a week after its month end; each older month
    then takes the latest release before that one. Walking forward instead gave every print since the
    2025 shutdown (two months published on one day) the NEXT month's release date: 13 Nov 2026 stored
    September's +1.4 instead of October's +0.3. Months left without a release fall back to the 15th of
    the following month, flagged ``release_date_estimated``.
    """
    idx = index.dropna().sort_index()
    mom = (idx.pct_change() * 100.0).round(1).dropna()
    rels = sorted(pd.Timestamp(d).normalize() for d in release_dates)
    paired: dict[pd.Timestamp, pd.Timestamp] = {}
    cap: pd.Timestamp | None = None
    for month in reversed(mom.index):
        end = (pd.Timestamp(month) + pd.offsets.MonthEnd(0)).normalize()
        options = [d for d in rels if end + pd.Timedelta(days=7) < d <= end + pd.Timedelta(days=75)
                   and (cap is None or d < cap)]
        if options:
            paired[month] = options[0] if cap is None else options[-1]
            cap = paired[month]
    rows: list[dict[str, Any]] = []
    for month, val in mom.items():
        month_end = (pd.Timestamp(month) + pd.offsets.MonthEnd(0)).normalize()
        rel = paired.get(month)
        estimated = rel is None
        if rel is None:
            rel = month_end + pd.Timedelta(days=15)
        prior = mom.loc[: pd.Timestamp(month) - pd.Timedelta(days=1)].tail(proxy_months)
        consensus = round(float(prior.mean()), 2) if len(prior) == proxy_months else None
        rows.append({
            "obs_month": pd.Timestamp(month).strftime("%Y-%m"),
            "release_date": rel.strftime("%Y-%m-%d"),
            "actual": float(val),
            "consensus": consensus,
            "release_date_estimated": estimated,
        })
    return rows


TE_PPI_URL = "https://tradingeconomics.com/united-states/producer-price-inflation-mom"


def parse_te_ppi(html: str) -> list[dict[str, Any]]:
    """PPI MoM rows from Trading Economics: date, actual, consensus. Only the Consensus column counts;
    the site's own TEForecast is not a consensus and is never used as one."""
    from bs4 import BeautifulSoup

    from src.macro_intelligence.data.investing_cpi_consensus import _parse_numeric

    out = []
    for table in BeautifulSoup(html, "lxml").find_all("table"):
        if not any("Consensus" in th.get_text() for th in table.find_all("th")):
            continue
        for tr in table.find_all("tr"):
            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if len(tds) < 7 or tds[2].strip().lower() != "ppi mom":
                continue
            day = pd.to_datetime(tds[0], errors="coerce")
            if not pd.isna(day):
                out.append({"release_date": day.strftime("%Y-%m-%d"), "actual": _parse_numeric(tds[4]),
                            "consensus": _parse_numeric(tds[6])})
    return out


def fetch_te_ppi() -> list[dict[str, Any]]:
    from src.macro_intelligence.data.investing_cpi_consensus import _TE_HEADERS

    try:
        resp = requests.get(TE_PPI_URL, headers=_TE_HEADERS, timeout=30)
        return parse_te_ppi(resp.text) if resp.status_code == 200 else []
    except Exception as exc:
        logger.warning("Trading Economics PPI consensus unavailable: %s", exc)
        return []


def ingest_te_ppi(rows: list[dict[str, Any]]) -> int:
    from src.macro_intelligence.data.macro_calendar import ingest_macro_release_date

    n = 0
    for r in rows:
        if r["consensus"] is None:
            continue
        ingest_macro_release_date("PPI", r["release_date"], source="tradingeconomics.com",
                                  consensus=r["consensus"], actual=r["actual"], event_name="PPI MoM")
        n += 1
    return n


def ingest_ppi_releases(start: str = "2010-01-01") -> int:
    """Upsert PPI prints. A row that has a real consensus keeps its first-published actual."""
    cfg = _cfg()
    index = fetch_fred_series(str(cfg["fred_series"]), start)
    if index is None or index.empty:
        return 0
    try:
        rels = fetch_ppi_release_dates(int(cfg["fred_release_id"]))
    except Exception as exc:  # calendar is best effort; estimated dates still let the step run
        logger.warning("PPI release calendar unavailable: %s", exc)
        rels = []
    rows = build_ppi_prints(index, rels, proxy_months=int(cfg.get("consensus_proxy_months", 3)))
    source = f"FRED {cfg['fred_series']} (actual only, no consensus)"
    n = 0
    with get_connection() as conn:
        for r in rows:
            conn.execute(
                """
                INSERT INTO pending_releases (release_type, release_date, actual, consensus, surprise_pp, source, applied)
                VALUES ('PPI', ?, ?, NULL, NULL, ?, 0)
                ON CONFLICT(release_type, release_date) DO UPDATE SET
                  actual=CASE WHEN pending_releases.consensus IS NULL OR pending_releases.actual IS NULL
                              THEN excluded.actual ELSE pending_releases.actual END,
                  surprise_pp=CASE WHEN pending_releases.consensus IS NOT NULL AND pending_releases.actual IS NULL
                              THEN ROUND(excluded.actual - pending_releases.consensus, 10)
                              ELSE pending_releases.surprise_pp END,
                  source=CASE WHEN pending_releases.consensus IS NULL THEN excluded.source
                              ELSE pending_releases.source END
                """,
                (r["release_date"], r["actual"], source),
            )
            n += 1
        # Drop FRED-only rows on dates no print maps to any more (the old pairing's leftovers).
        keep = [r["release_date"] for r in rows]
        conn.execute(
            f"DELETE FROM pending_releases WHERE release_type='PPI' AND consensus IS NULL AND release_date >= ? "
            f"AND source LIKE 'FRED%' AND release_date NOT IN ({','.join('?' * len(keep))})",
            (keep[0], *keep),
        )
    ingest_te_ppi(fetch_te_ppi())
    return n

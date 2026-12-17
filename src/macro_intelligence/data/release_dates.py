"""Three dates for every Macro variable row (Rohit 17 Dec 2026 item 7).

    "On every row of the Sentiment and Macro pages show: the date the data refers to, the date
    the source published it, and the date our system picked it up, plus the gaps in days.
    Include anything entered by hand. (COT already shows the first two.)"

* **observed**  - the date the value is for (the series' own observation date).
* **released**  - the date the source published it:
    - FRED series: the first FRED vintage date after the observation (``fred/series/vintagedates``,
      i.e. the day that value first appeared on FRED), cached once a day;
    - Yahoo closes (VIX, VXTS, GSR, CNH, WTI futures): the session close itself, same day;
    - CFTC: the COT release day (Friday, holiday-delayed) from ``cot_release_schedule``;
    - CPI: the BLS release date;
    - CAPE: multpl.com gives no publish date, so it is left blank and the row says so.
* **picked_up** - the first nightly report that carried that observation (``daily_readings``).

Gaps: ``release_gap_days`` = released - observed, ``pickup_gap_days`` = picked_up - released
(or picked_up - observed when there is no release date).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_CACHE_PATH = Path(__file__).resolve().parents[3] / "macro_intelligence" / "cache" / "fred_vintage_dates.json"
_CACHE_MAX_AGE_HOURS = 20

# Runic variable -> FRED series whose vintage dates give the publish date.
FRED_SERIES = {
    "NFCI": "NFCI",
    "HY": "BAMLH0A0HYM2",
    "WALCL": "WALCL",
    "CURVE": "T10Y2Y",
    "USD": "DTWEXBGS",
}
# Used only when the row's own source says FRED (WTI spot is FRED, CNH falls back to FRED).
FRED_FALLBACK_SERIES = {"WTI": "DCOILWTICO", "CNH": "DEXCHUS"}
MARKET_CLOSE_VARS = {"VIX", "VXTS", "GSR", "CNH", "WTI"}

# When no vintage list is cached: the publishing schedule, labelled as an estimate.
#   NFCI   - week ending Friday, published the next Wednesday.
#   WALCL  - Wednesday level, H.4.1 published Thursday.
#   DTWEXBGS - H.10, daily values published the next Monday.
#   others - next business day.
_SCHEDULE_NOTE = "estimated from the release schedule (FRED vintage list not cached)"


def _d(x: Any) -> date | None:
    if x is None or x == "":
        return None
    if isinstance(x, datetime):
        return x.date()
    if isinstance(x, date):
        return x
    try:
        return datetime.strptime(str(x)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _load_cache() -> dict[str, Any]:
    try:
        return json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_cache(cache: dict[str, Any]) -> None:
    try:
        _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _CACHE_PATH.write_text(json.dumps(cache), encoding="utf-8")
    except OSError as exc:  # pragma: no cover - cache is best effort
        logger.warning("vintage cache write failed: %s", exc)


def vintage_dates(series_id: str, *, allow_fetch: bool = False) -> list[date]:
    """FRED vintage dates for ``series_id`` (oldest first). Network only when ``allow_fetch``."""
    cache = _load_cache()
    entry = cache.get(series_id) or {}
    fetched = entry.get("fetched_at")
    fresh = False
    if fetched:
        try:
            age = datetime.now(UTC) - datetime.fromisoformat(fetched)
            fresh = age < timedelta(hours=_CACHE_MAX_AGE_HOURS)
        except ValueError:
            fresh = False
    if allow_fetch and not fresh:
        try:
            from fredapi import Fred

            from src.macro_intelligence.data.fred_pull import _fred_api_key

            key = _fred_api_key()
            if key:
                raw = Fred(api_key=key).get_series_vintage_dates(series_id)
                # Only the last two years matter for "when was the latest value published".
                cutoff = (datetime.now(UTC) - timedelta(days=730)).date()
                dates = [d.date() if isinstance(d, datetime) else _d(d) for d in raw]
                entry = {
                    "fetched_at": datetime.now(UTC).isoformat(timespec="seconds"),
                    "dates": [d.isoformat() for d in dates if d and d >= cutoff],
                }
                cache[series_id] = entry
                _save_cache(cache)
        except Exception as exc:  # network / key problems never break the run
            logger.warning("FRED vintage dates for %s unavailable: %s", series_id, exc)
    return [d for d in (_d(x) for x in entry.get("dates") or []) if d]


def refresh_vintage_cache() -> dict[str, int]:
    """Refresh every series' vintage list. Returns {series: n dates}."""
    out = {}
    for sid in {*FRED_SERIES.values(), *FRED_FALLBACK_SERIES.values()}:
        out[sid] = len(vintage_dates(sid, allow_fetch=True))
    return out


def first_release(series_id: str, obs: date, *, allow_fetch: bool = False) -> date | None:
    """FRED's own first-release date (earliest ``realtime_start``) for one observation, cached."""
    cache = _load_cache()
    key = f"first_release:{series_id}"
    known = (cache.get(key) or {}).get(obs.isoformat())
    if known or not allow_fetch:
        return _d(known)
    try:
        import requests

        from src.macro_intelligence.data.fred_pull import _fred_api_key

        api_key = _fred_api_key()
        if not api_key:
            return None
        resp = requests.get(
            "https://api.stlouisfed.org/fred/series/observations",
            params={
                "series_id": series_id, "api_key": api_key, "file_type": "json",
                "realtime_start": (obs - timedelta(days=60)).isoformat(), "realtime_end": "9999-12-31",
                "observation_start": obs.isoformat(), "observation_end": obs.isoformat(),
            },
            timeout=30,
        )
        rows = (resp.json() or {}).get("observations") or []
        starts = sorted(_d(r.get("realtime_start")) for r in rows if r.get("value") not in (None, ".", ""))
        starts = [x for x in starts if x]
        if not starts:
            return None
        cache = _load_cache()
        cache.setdefault(key, {})[obs.isoformat()] = starts[0].isoformat()
        _save_cache(cache)
        return starts[0]
    except Exception as exc:  # network problems never break the run
        logger.warning("FRED first release for %s %s unavailable: %s", series_id, obs, exc)
        return None


def _fred_observation(var: str, observed: date) -> date:
    """The FRED observation behind a stored date. WALCL is resampled to Fridays; FRED dates it Wednesday."""
    if var == "WALCL":
        d = observed
        while d.weekday() != 2:
            d -= timedelta(days=1)
        return d
    return observed


def refresh_release_cache(as_of: str) -> dict[str, str | None]:
    """Nightly: fetch FRED's first-release date for every FRED-sourced row stored for ``as_of``."""
    from src.macro_intelligence.db.connection import get_connection

    refresh_vintage_cache()
    out: dict[str, str | None] = {}
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT var_id, meta_json FROM daily_readings WHERE date = ?", (as_of,)
        ).fetchall()
    for r in rows:
        var = r["var_id"]
        try:
            meta = json.loads(r["meta_json"] or "{}")
        except ValueError:
            meta = {}
        src = str(meta.get("source") or "")
        sid = FRED_SERIES.get(var)
        if sid is None and var in FRED_FALLBACK_SERIES and ("FRED" in src.upper() or (var == "WTI" and "YAHOO" not in src.upper())):
            sid = FRED_FALLBACK_SERIES[var]
        obs = _d(meta.get("source_date"))
        if sid and obs:
            rel = first_release(sid, _fred_observation(var, obs), allow_fetch=True)
            out[var] = rel.isoformat() if rel else None
    return out


def _next_business_day(d: date) -> date:
    n = d + timedelta(days=1)
    while n.weekday() >= 5:
        n += timedelta(days=1)
    return n


def _scheduled_release(series_id: str, obs: date) -> date:
    if series_id == "NFCI":
        n = obs + timedelta(days=1)
        while n.weekday() != 2:  # Wednesday
            n += timedelta(days=1)
        return n
    if series_id == "WALCL":
        return obs + timedelta(days=1)
    if series_id in ("DTWEXBGS", "DEXCHUS"):
        n = obs + timedelta(days=1)
        while n.weekday() != 0:  # Monday
            n += timedelta(days=1)
        return n
    return _next_business_day(obs)


def fred_release_date(series_id: str, obs: date, *, allow_fetch: bool = False) -> tuple[date | None, str]:
    """(publish date, basis) for one FRED observation.

    FRED's own first-release date when cached (nightly), else the first vintage date after ``obs``,
    else the publishing schedule (labelled an estimate).
    """
    exact = first_release(series_id, obs, allow_fetch=allow_fetch)
    if exact:
        return exact, f"first release on FRED ({series_id})"
    vint = vintage_dates(series_id, allow_fetch=allow_fetch)
    after = [v for v in vint if v > obs]
    if after:
        return after[0], f"first appeared on FRED ({series_id} vintage dates)"
    if vint and vint[-1] >= obs:
        return vint[-1], f"FRED {series_id} vintage date"
    return _scheduled_release(series_id, obs), _SCHEDULE_NOTE


def _gap(a: date | None, b: date | None) -> int | None:
    if a is None or b is None:
        return None
    return (b - a).days


def _first_pickup(conn: Any, var: str, obs: date, current: float | None, report_date: str | None) -> date | None:
    """First nightly report that carried this observation (its ``source_date`` in meta)."""
    row = conn.execute(
        "SELECT MIN(date) AS d FROM daily_readings WHERE var_id = ? "
        "AND json_extract(meta_json, '$.source_date') = ?",
        (var, obs.isoformat()),
    ).fetchone()
    if row and row["d"]:
        return _d(row["d"])
    # Rows without a source_date in meta (CURVE, older rows): the earliest report on or after the
    # observation whose stored value equals today's, walking back while the value is unchanged.
    if current is None:
        return None
    rows = conn.execute(
        "SELECT date, raw_value FROM daily_readings WHERE var_id = ? AND date >= ? AND date <= ? "
        "AND raw_value IS NOT NULL ORDER BY date DESC LIMIT 400",
        (var, obs.isoformat(), report_date or "9999-12-31"),
    ).fetchall()
    first = None
    for r in rows:
        if abs(float(r["raw_value"]) - float(current)) > 1e-9:
            break
        first = _d(r["date"])
    return first


def _cpi_reference_month_end(release: date) -> date:
    """CPI released in month M is for month M-1; the observation is that month's last day."""
    return release.replace(day=1) - timedelta(days=1)


def row_dates(
    row: dict[str, Any],
    report_date: str | None,
    conn: Any,
    *,
    cpi_print: dict[str, Any] | None = None,
    allow_fetch: bool = False,
) -> dict[str, Any] | None:
    """The three dates and two gaps for one ``variables_dashboard`` row (None when unknown)."""
    var = str(row.get("variable") or "").upper()
    cur = row.get("current")
    current = float(cur) if cur is not None else None
    report = _d(report_date)
    source = str(row.get("source") or row.get("source_label") or "")
    observed: date | None = _d(row.get("source_date"))
    released: date | None = None
    basis = ""
    notes: list[str] = []
    entered_by_hand = False
    observed_label: str | None = None
    pickup_key: date | None = None  # stored observation date when it differs from FRED's

    if var == "CFTC":
        from src.macro_intelligence.data.source_freshness import cot_release_schedule

        sched = row.get("cot_schedule") or (
            cot_release_schedule(report_date, row.get("source_date")) if report_date else {}
        )
        observed = observed or _d(sched.get("position_date"))
        released = _d(sched.get("release_date"))
        basis = "CFTC COT release (positions Tuesday, published Friday 15:30 ET)"
    elif var == "CPI":
        cpi_print = cpi_print or {}
        released = _d(cpi_print.get("release_date"))
        if released:
            observed = _cpi_reference_month_end(released)
            observed_label = observed.strftime("%b %Y") + " CPI"
        basis = "BLS release date"
        src = str(cpi_print.get("consensus_source") or cpi_print.get("source") or "")
        if src == "manual":
            entered_by_hand = True
            notes.append("consensus entered by hand")
    elif var == "CAPE":
        basis = "multpl.com gives no publish date"
        notes.append("monthly estimate scraped from multpl.com; no publish date")
    elif var in FRED_SERIES or (var in FRED_FALLBACK_SERIES and "FRED" in source.upper()) or (
        var == "WTI" and "YAHOO" not in source.upper()  # WTI is FRED spot since 29 Oct unless it fell back
    ):
        sid = FRED_SERIES.get(var) or FRED_FALLBACK_SERIES[var]
        if observed is None and var == "CURVE":
            observed = report  # older rows carry no observation date; FRED T10Y2Y is daily
        if observed:
            fred_obs = _fred_observation(var, observed)
            released, basis = fred_release_date(sid, fred_obs, allow_fetch=allow_fetch)
            if fred_obs != observed:
                notes.append(f"weekly level dated {fred_obs.day} {fred_obs.strftime('%b')} on FRED (Wednesday)")
                pickup_key = observed
                observed = fred_obs
    elif var in MARKET_CLOSE_VARS:
        observed = observed or report
        released = observed
        basis = "market close, same session"
    else:
        observed = observed or report

    if observed is None:
        return None
    stored_obs = pickup_key or observed
    picked = _first_pickup(conn, var, stored_obs, current, report_date) if var != "CPI" else None
    if var == "CPI" and released:
        r = conn.execute(
            "SELECT MIN(date) AS d FROM daily_readings WHERE var_id = 'CPI' AND date >= ?",
            (released.isoformat(),),
        ).fetchone()
        picked = _d(r["d"]) if r and r["d"] else None
    if picked is None:
        picked = report
    out = {
        "observed": observed.isoformat(),
        "observed_label": observed_label,
        "released": released.isoformat() if released else None,
        "picked_up": picked.isoformat() if picked else None,
        "release_gap_days": _gap(observed, released),
        "pickup_gap_days": _gap(released, picked),
        # Shared with the Sentiment rows (ssi-complete, 17 Dec): release_basis is a code,
        # release_basis_text says it in words.
        "release_basis": _basis_code(var, basis, released),
        "release_basis_text": basis or None,
        "pickup_basis": "first nightly report that carried this value",
        "entered_by_hand": entered_by_hand,
        "note": "; ".join(notes) or None,
    }
    out["display"] = dates_display(out)
    return out


def _basis_code(var: str, basis: str, released: date | None) -> str:
    """source_record (FRED first-release date), source_calendar (a release rule), same_day, unknown."""
    if released is None:
        return "unknown"
    if basis.startswith("estimated"):
        return "source_calendar"
    if basis.startswith("market close"):
        return "same_day"
    if "first release on FRED" in basis or "vintage" in basis:
        return "source_record"
    return "source_calendar"


def _fmt(d: str | None) -> str:
    x = _d(d)
    return f"{x.day} {x.strftime('%b')}" if x else "n/a"


def dates_display(d: dict[str, Any]) -> str:
    """'Data for 12 Dec · published 15 Dec (+3d) · picked up 15 Dec (+0d)'."""
    obs = d.get("observed_label") or _fmt(d.get("observed"))
    parts = [f"Data for {obs}"]
    if d.get("released"):
        parts.append(f"published {_fmt(d['released'])} (+{d['release_gap_days']}d)")
    else:
        parts.append("published: no date from source")
    gap = d.get("pickup_gap_days")
    parts.append(f"picked up {_fmt(d.get('picked_up'))}" + (f" (+{gap}d)" if gap is not None else ""))
    if d.get("entered_by_hand"):
        parts.append("entered by hand")
    return " · ".join(parts)

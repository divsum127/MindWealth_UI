"""Three dates on every Sentiment row (Rohit 17 Dec 2026, item 7).

"On every row of the Sentiment and Macro pages show: the date the data refers to, the date the
source published it, and the date our system picked it up, plus the gaps in days. Include anything
entered by hand."

Shape agreed with the Macro page (MW-43), one block per input:

    {"observed": "2026-12-08", "released": "2026-12-11", "picked_up": "2026-12-12",
     "release_gap_days": 3, "pickup_gap_days": 1, "release_basis": "source_calendar",
     "entered_by_hand": False}

* observed  -- the date the number describes (survey day, close, COT position date).
* released  -- when the source published it: the COT release calendar for the three COT inputs;
  the same day for daily closes and for the AAII (Thursday) and NAAIM (Wednesday) surveys.
* picked_up -- the first nightly run that carried that observation, from the stored rows'
  ``created_at`` (UTC date). Rows written by a backfill or rebuild long after their date are
  ignored, so an old observation reads "unknown" rather than a rebuild date.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any

COT_KEYS = ("cftc_fm_net", "cftc_rm_net", "rm_fm_div")
# A stored row counts as a nightly pickup only if it was written within this many days of its date.
_NIGHTLY_WRITE_MAX_DAYS = 4
_CALENDAR_RULES = {
    "aaii_spread": "AAII survey: published Thursday, the survey date",
    "naaim_exposure": "NAAIM: published Wednesday, the survey date",
}
_HAND_SOURCES = {"manual", "stockcharts_chart_read", "hand", "manual_csv"}


def _d(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _observed(key: str, payload: dict[str, Any]) -> date | None:
    """Observation date for ``key`` in one stored payload."""
    row_date = _d(payload.get("date"))
    inputs = payload.get("inputs") or {}
    if key in COT_KEYS:
        return _d((inputs.get("layer3_cftc") or {}).get("position_date"))
    meta = (payload.get("inputs_meta") or {}).get("layer1") or {}
    meta_key = "cnn_fg_raw" if key == "cnn_fg" else key
    if meta_key in meta and meta[meta_key].get("as_of"):
        return _d(meta[meta_key]["as_of"])
    for layer in ("layer1", "layer2", "layer3"):
        comp = ((payload.get("layers") or {}).get(layer) or {}).get("components", {}).get(key)
        if comp is not None:
            stale = comp.get("stale_days")
            if row_date is None or stale is None:
                return None
            return row_date - timedelta(days=int(stale))
    return None


def _released(key: str, observed: date | None, payload: dict[str, Any]) -> tuple[date | None, str]:
    if observed is None:
        return None, "unknown"
    if key in COT_KEYS:
        cftc = (payload.get("inputs") or {}).get("layer3_cftc") or {}
        rel = _d(cftc.get("release_date"))
        if rel is None:
            try:
                from src.macro_intelligence.data.cot_release import release_date

                rel = release_date(observed.isoformat()).date()
            except Exception:
                rel = None
        return rel, "source_calendar" if rel else "unknown"
    if key in _CALENDAR_RULES:
        return observed, "source_calendar"
    return observed, "same_day"


def _entered_by_hand(key: str, observed: date | None, payload: dict[str, Any]) -> bool:
    if observed is None:
        return False
    meta = ((payload.get("inputs_meta") or {}).get("layer1") or {}).get(key) or {}
    if str(meta.get("source") or "").lower() in _HAND_SOURCES:
        return True
    if key == "naaim_exposure":
        try:
            from src.sentiment_superindex.data.naaim_pull import CACHE_CSV as naaim_csv
        except Exception:
            return False
        path = Path(naaim_csv)
        if path.exists():
            for line in path.read_text().splitlines()[1:]:
                parts = line.split(",")
                if parts and parts[0][:10] == observed.isoformat():
                    return len(parts) > 2 and parts[2].strip().lower() in _HAND_SOURCES
    return False


def _first_pickup(key: str, observed: date, rows: list[tuple[str, str, str]]) -> date | None:
    for row_date, created_at, payload_json in rows:
        rd, created = _d(row_date), _d(created_at)
        if rd is None or created is None or rd < observed:
            continue
        if (created - rd).days > _NIGHTLY_WRITE_MAX_DAYS:
            continue  # written by a backfill / rebuild, not the night it happened
        try:
            payload = json.loads(payload_json)
        except Exception:
            continue
        if _observed(key, payload) == observed:
            return created
    return None


def row_dates(payload: dict[str, Any], db: Path | None = None) -> dict[str, dict[str, Any]]:
    """The three dates for every scored or displayed input of one positioning payload."""
    keys: list[str] = []
    for layer in ("layer1", "layer2", "layer3"):
        comps = ((payload.get("layers") or {}).get(layer) or {}).get("components") or {}
        keys.extend(k for k in comps if k not in keys)
    observed = {k: _observed(k, payload) for k in keys}
    rows: list[tuple[str, str, str]] = []
    oldest = min((d for d in observed.values() if d), default=None)
    if db is not None and db.exists() and oldest is not None:
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            try:
                rows = con.execute(
                    "SELECT date, created_at, payload_json FROM ssi_daily WHERE date >= ? AND date <= ? ORDER BY date",
                    (oldest.isoformat(), str(payload.get("date"))),
                ).fetchall()
            finally:
                con.close()
        except sqlite3.Error:
            rows = []
    out: dict[str, dict[str, Any]] = {}
    for key in keys:
        obs = observed[key]
        rel, basis = _released(key, obs, payload)
        picked = _first_pickup(key, obs, rows) if obs is not None else None
        out[key] = {
            "observed": obs.isoformat() if obs else None,
            "released": rel.isoformat() if rel else None,
            "picked_up": picked.isoformat() if picked else None,
            "release_gap_days": (rel - obs).days if rel and obs else None,
            "pickup_gap_days": (picked - rel).days if picked and rel else None,
            "release_basis": basis,
            "entered_by_hand": _entered_by_hand(key, obs, payload),
        }
    return out

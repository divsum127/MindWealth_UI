"""Recently Resolved combos (macro_tasks 2b; Rohit's audit workbook MR-053 / MR-069).

Rule: a combo whose active episode has ended is listed for the shorter of 4 weeks or until it
fires again, with the resolution date and the days since. Resolution events:

* C  CANCELLED  - ``combo_c_cancel.cancel_date`` (4-Friday cancel rule completed)
* F  EXPIRED    - 26-week window completed: episode start + 26 weeks
* F  INVALIDATED - weekly close back below the 50WMA before week 26 (MR-052)
* A, B, D, E, G ENDED - the last date the combo was active; it has not been active since

The page used to show any combo whose *current* status string was CANCELLED/RESOLVED, with no
time window, so F's 2 Oct expiry never appeared and nothing ever aged out.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

RETAIN_DAYS = 28
ACTIVE_STATES = {"ACTIVE", "CONFIRMED", "CONFIRMED_3_OF_3", "ESCALATION_ALERT", "PARTIAL"}


def _d(x: Any) -> date | None:
    if not x:
        return None
    try:
        return datetime.strptime(str(x)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def build_recently_resolved(
    as_of: str,
    statuses: dict[str, str],
    *,
    last_active: dict[str, str | None],
    f_episode_start: str | None = None,
    f_active_weeks: int = 26,
    c_cancel_date: str | None = None,
    retain_days: int = RETAIN_DAYS,
) -> list[dict[str, Any]]:
    """Return resolved combos still inside the retention window, newest first."""
    today = _d(as_of)
    if today is None:
        return []
    out: list[dict[str, Any]] = []
    # G1/G2 carry their own Recently Resolved state (engine/g_lifecycle.py, g_signals in the JSON).
    for combo in ("A", "B", "C", "D", "D_CONF", "E", "F"):
        status = str(statuses.get(combo) or "INACTIVE").upper()
        if status.split()[0] in ACTIVE_STATES:
            continue  # active again -> drops out ("until the combo re-fires")
        resolution, when = None, None
        if combo == "C" and _d(c_cancel_date):
            resolution, when = "CANCELLED", _d(c_cancel_date)
        elif combo == "F" and _d(f_episode_start):
            expiry = _d(f_episode_start) + timedelta(weeks=f_active_weeks)
            if status.startswith("EXPIRED") or today >= expiry:
                resolution, when = "EXPIRED", expiry
            else:
                resolution, when = "INVALIDATED", _d(last_active.get("F")) or _d(f_episode_start)
        elif _d(last_active.get(combo)):
            resolution, when = "ENDED", _d(last_active.get(combo))
        if when is None:
            continue
        days = (today - when).days
        if 0 <= days <= retain_days:
            out.append({
                "combo": combo,
                "resolution": resolution,
                "resolution_date": when.strftime("%Y-%m-%d"),
                "days_since": days,
                "retained_until": (when + timedelta(days=retain_days)).strftime("%Y-%m-%d"),
                "rule": f"listed for {retain_days // 7} weeks or until the combo fires again",
            })
    out.sort(key=lambda r: r["resolution_date"], reverse=True)
    return out


def last_active_dates() -> dict[str, str | None]:
    """Last date each combo was in an active state in ``combo_fires``."""
    from src.macro_intelligence.db.connection import get_connection

    states = ",".join(f"'{s}'" for s in ACTIVE_STATES)
    with get_connection() as conn:
        rows = conn.execute(
            f"SELECT runic_combo, MAX(date) AS d FROM combo_fires WHERE status IN ({states}) "
            "AND runic_combo IS NOT NULL GROUP BY runic_combo"
        ).fetchall()
    return {r["runic_combo"]: r["d"] for r in rows}

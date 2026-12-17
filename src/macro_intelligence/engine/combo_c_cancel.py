"""Combo C cancellation: 4 Fridays WTI < +5% and CPI not hot."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from src.macro_intelligence.config import load_config
from src.macro_intelligence.db.connection import get_connection


def _is_friday(date_str: str) -> bool:
    return pd.Timestamp(date_str).dayofweek == 4


def _release_in_window(release_type: str, as_of: str) -> dict[str, Any] | None:
    """Latest confirmed print of ``release_type`` released inside the week that ends on ``as_of``.

    Window = the six days before ``as_of`` plus ``as_of`` itself (Sat ... Fri for a Friday check).
    Rohit's Named Combos v2 data-leg steps (p.2):
      * Step 1/5: a print published Mon-Thu pairs with THAT week's Friday.
      * Step 6: a print published after Friday (Sat or early next week) pairs with the NEXT Friday,
        never retroactively with the prior one -- the window starts the day after the prior Friday.
      * Friday release (his 17 Sep 3d, left to us; macro_tasks 2d): a CPI released on a Friday at
        8:30 ET governs that same Friday's check, because the check runs at the NYMEX close
        (~14:30 ET) and the nightly at 18:00 UTC, both after the release.
    """
    end = pd.Timestamp(as_of)
    start = (end - pd.Timedelta(days=6)).strftime("%Y-%m-%d")
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT release_date, actual, consensus, surprise_pp
            FROM pending_releases
            WHERE release_type=? AND release_date BETWEEN ? AND ?
              AND actual IS NOT NULL AND consensus IS NOT NULL
            ORDER BY release_date DESC LIMIT 1
            """,
            (release_type, start, end.strftime("%Y-%m-%d")),
        ).fetchone()
    if not row:
        return None
    return {
        "release_type": release_type,
        "release_date": row["release_date"],
        "actual": float(row["actual"]),
        "consensus": float(row["consensus"]),
        "surprise_pp": row["surprise_pp"],
    }


def _governing_cpi_print(as_of: str) -> dict[str, Any] | None:
    """Most recent confirmed CPI print on or before as_of (display / probability model only)."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT release_date, actual, consensus, surprise_pp
            FROM pending_releases
            WHERE release_type='CPI' AND release_date <= ?
              AND actual IS NOT NULL AND consensus IS NOT NULL
            ORDER BY release_date DESC LIMIT 1
            """,
            (as_of,),
        ).fetchone()
    if not row:
        return None
    return {
        "release_date": row["release_date"],
        "actual": float(row["actual"]),
        "consensus": float(row["consensus"]),
        "surprise_pp": row["surprise_pp"],
    }


def _ppi_actual_only(as_of: str) -> dict[str, Any] | None:
    end = pd.Timestamp(as_of)
    start = (end - pd.Timedelta(days=6)).strftime("%Y-%m-%d")
    with get_connection() as conn:
        row = conn.execute(
            """SELECT release_date, actual FROM pending_releases
               WHERE release_type='PPI' AND release_date BETWEEN ? AND ? AND actual IS NOT NULL
               ORDER BY release_date DESC LIMIT 1""",
            (start, end.strftime("%Y-%m-%d")),
        ).fetchone()
        if not row:
            return None
        prior = [float(r["actual"]) for r in conn.execute(
            """SELECT actual FROM pending_releases WHERE release_type='PPI' AND actual IS NOT NULL
               AND release_date < ? ORDER BY release_date DESC LIMIT 3""", (row["release_date"],))]
    avg = round(sum(prior) / 3, 2) if len(prior) == 3 else None
    return {"release_type": "PPI", "release_date": row["release_date"], "actual": float(row["actual"]),
            "consensus": None, "surprise_pp": None, "prior_3m_avg": avg}


def data_leg_for_check(as_of: str) -> tuple[bool, dict[str, Any]]:
    """Cancel data leg for the check dated ``as_of`` (Named Combos v2 steps 1-6).

    CPI released in the check's week governs (not hot = actual <= consensus); else PPI released that
    week governs on the same rule; else the data leg passes by default and WTI alone decides.
    PPI (``data/ppi_pull.py``) is judged on the surprise against Trading Economics' consensus; without
    one, on the change against its own prior 3-month average (Rohit 11 Dec point 4).
    """
    cpi = _release_in_window("CPI", as_of)
    if cpi:
        return cpi["actual"] <= cpi["consensus"], {**cpi, "basis": "CPI released this week"}
    ppi = _release_in_window("PPI", as_of)
    if ppi:
        return ppi["actual"] <= ppi["consensus"], {**ppi, "basis": "no CPI this week; PPI surprise vs Trading Economics consensus"}
    ppi_only = _ppi_actual_only(as_of)
    if ppi_only:
        # Rohit 11 Dec point 4: with no forecast, PPI is hot when its m/m change is 0.2 points or more
        # above its own average of the prior 3 months.
        label = f"PPI m/m {ppi_only['actual']:+.1f}% (no forecast available, so this is the change, not a surprise)"
        avg, hot_pp = ppi_only["prior_3m_avg"], float(load_config().get("ppi_release", {}).get("hot_vs_3m_avg_pp", 0.2))
        hot = avg is not None and round(ppi_only["actual"] - avg, 4) >= hot_pp
        vs = f"{'hot' if hot else 'not hot'} vs the prior 3-month average {avg:+.2f}%" if avg is not None \
            else "no 3-month average yet, WTI leg governs"
        return not hot, {**ppi_only, "label": label, "basis": f"no CPI this week; {label}: {vs}"}
    return True, {
        "release_type": None,
        "basis": "no CPI or PPI released this week: data leg passes, WTI leg alone governs",
    }


def cpi_leg_passes(as_of: str) -> tuple[bool, dict[str, Any] | None]:
    """Data leg for the check on ``as_of``. Kept under its old name for callers."""
    ok, basis = data_leg_for_check(as_of)
    return ok, basis


def run_combo_c_cancel_check(as_of: str, wti_4wk_pct: float | None, combo_c_active: bool) -> dict[str, Any]:
    cfg = load_config().get("combo_c_cancel", {})
    wti_max = cfg.get("wti_4wk_max_pct", 5.0)
    need_weeks = cfg.get("consecutive_fridays", 4)

    with get_connection() as conn:
        row = conn.execute(
            """SELECT wti_potential_week, last_check_date, cancel_date, active, entry_date
               FROM combo_c_cancel WHERE id=1"""
        ).fetchone()
    week = int(row["wti_potential_week"]) if row else 0
    last_check = row["last_check_date"] if row else None
    cancel_date = row["cancel_date"] if row else None
    entry_date = row["entry_date"] if row else None

    # A detector-confirmed active signal is the only route into a new episode.
    # This also makes direct callers/tests record the invariant explicitly.
    if combo_c_active and not entry_date:
        entry_date = as_of
        cancel_date = None
        week = 0
        last_check = None
        with get_connection() as conn:
            conn.execute(
                """UPDATE combo_c_cancel
                   SET active=1, entry_date=?, cancel_date=NULL, wti_potential_week=0,
                       last_check_date=NULL, updated_at=datetime('now') WHERE id=1""",
                (as_of,),
            )

    if cancel_date:
        return {
            "wti_potential_week": week,
            "cancelled": True,
            "active": False,
            "cancel_date": cancel_date,
        }

    if not combo_c_active:
        if not (row and row["active"] and entry_date):
            with get_connection() as conn:
                # macro_tasks 2b: no episode, no check. Writing today's date here is what made the
                # page show a "last check" (often a weekday) for a combo that was never active.
                conn.execute(
                    """UPDATE combo_c_cancel
                       SET wti_potential_week=0, active=0, entry_date=NULL,
                           cancel_date=NULL, last_check_date=NULL, updated_at=datetime('now')
                       WHERE id=1"""
                )
            return {"wti_potential_week": 0, "cancelled": False, "active": False, "cancel_date": None}
        # Fall through — DB says active=1; advance cancel counter on Fridays.

    if not _is_friday(as_of):
        return {"wti_potential_week": week, "cancelled": False, "active": True, "cancel_date": None}

    if last_check == as_of:
        return {"wti_potential_week": week, "cancelled": False, "active": True, "cancel_date": None}

    wti_ok = wti_4wk_pct is not None and wti_4wk_pct < wti_max
    cpi_ok, cpi_gov = cpi_leg_passes(as_of)

    if wti_ok and cpi_ok:
        week = min(week + 1, need_weeks)
    else:
        week = 0

    cancelled = week >= need_weeks
    new_cancel_date = as_of if cancelled else None
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE combo_c_cancel SET wti_potential_week=?, last_check_date=?, cpi_leg_passed=?,
            active=?, entry_date=CASE WHEN ? THEN NULL ELSE entry_date END,
            cancel_date=COALESCE(?, cancel_date), updated_at=datetime('now') WHERE id=1
            """,
            (week, as_of, 1 if cpi_ok else 0, 0 if cancelled else 1,
             1 if cancelled else 0, new_cancel_date),
        )

    return {
        "wti_potential_week": week,
        "cancelled": cancelled,
        "active": not cancelled,
        "wti_leg_ok": wti_ok,
        "cpi_leg_ok": cpi_ok,
        "governing_cpi": cpi_gov,
        "cancel_date": new_cancel_date or cancel_date,
    }

"""Macro Intelligence service layer — reads runic_output.json and SQLite DB."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from src.config_paths import MACRO_INTEL_JSON_PATH
from src.macro_intelligence.engine.episodes import LOW_N_EPISODES, VALIDATED_MIN_EPISODES
from src.macro_intelligence.engine.vix_bypass import VIX_BYPASS_BANNER, combo_b_is_active

# ─────────────────────────────────────────────────────────────────────────────
# JSON helpers
# ─────────────────────────────────────────────────────────────────────────────

def _load_runic() -> dict[str, Any]:
    if not MACRO_INTEL_JSON_PATH.exists():
        raise FileNotFoundError(f"Runic output not found: {MACRO_INTEL_JSON_PATH}")
    data = json.loads(MACRO_INTEL_JSON_PATH.read_text(encoding="utf-8"))
    _apply_cftc_schedule(data)
    _apply_runic_stamp(data)
    try:
        _enrich_variable_display(data)
    except Exception:  # display enrichment must never take the page down
        pass
    return data


def _apply_runic_stamp(data: dict[str, Any]) -> None:
    """Runic's own data stamp (Rohit 15 Oct item 4.2).

    The page header used the global trading-report date with a fixed 4 PM ET, so the macro
    page read "Oct 13, 04:00 PM" while showing the 14 Oct CPI. The Runic run is stamped from
    its own report date and the time the nightly snapshot was written.
    """
    try:
        written = datetime.fromtimestamp(MACRO_INTEL_JSON_PATH.stat().st_mtime, UTC).astimezone(
            ZoneInfo("America/New_York")
        )
    except OSError:
        return
    data["runic_generated_at_et"] = written.isoformat(timespec="minutes")
    report = data.get("date")
    data["runic_stamp"] = (
        f"Runic data as of {_fmt_day(report)} · nightly run {written.strftime('%b')} {written.day}, "
        f"{written.strftime('%I:%M %p').lstrip('0')} ET"
    )


_WEEKLY_OR_SLOWER = {"NFCI": "weekly", "WALCL": "weekly"}


def _fmt_day(d: str | None) -> str | None:
    if not d:
        return None
    try:
        t = datetime.strptime(d[:10], "%Y-%m-%d")
        return f"{t.day} {t.strftime('%b %Y')}"
    except ValueError:
        return d


_CPI_CONSENSUS_SOURCE_LABELS = {
    "tradingeconomics.com": "Trading Economics",
    "manual": "manual entry",
    "csv": "CSV import",
    "investing.com": "Investing.com",
}


def _cpi_consensus_source_history(conn: Any) -> list[dict[str, Any]]:
    """Which source supplied CPI consensus, over which release dates (oldest first)."""
    rows = conn.execute(
        "SELECT COALESCE(source, 'unknown') AS source, MIN(release_date) AS first, "
        "MAX(release_date) AS last, COUNT(*) AS n FROM pending_releases "
        "WHERE release_type = 'CPI' AND consensus IS NOT NULL AND actual IS NOT NULL "
        "GROUP BY 1 ORDER BY 2"
    ).fetchall()
    return [
        {
            "source": r["source"],
            "label": _CPI_CONSENSUS_SOURCE_LABELS.get(r["source"], r["source"]),
            "first": r["first"],
            "last": r["last"],
            "n": r["n"],
        }
        for r in rows
    ]


def _hy_trigger_fields(row: dict[str, Any], hy_cfg: dict[str, Any]) -> dict[str, Any]:
    """Which leg(s) of the HY OR-gate put the row at its tier (Rohit 5 Nov).

    RARE = >400bps OR >+1.0 SD (3y); EXTREME = >500bps OR >+2.0 SD. ``trigger_legs`` lists the
    legs that clear the gate for the row's own tier, each with its value and threshold, and
    ``flag_display`` is the chip text: ``(1.15 SD)``, ``(410 bp)`` or ``(410 bp, 1.7 SD)``.
    NORMAL rows get no legs. Legacy snapshots without an SD value fall back to the bp leg.
    """
    tier = str(row.get("tier") or "")
    cur = row.get("current")
    if tier not in ("RARE", "EXTREME") or cur is None:
        return {"trigger_legs": [], "flag_display": None}
    gate = (hy_cfg.get("extreme") if tier == "EXTREME" else hy_cfg.get("rare")) or {}
    bps_gate = float(gate.get("abs_bps", 500 if tier == "EXTREME" else 400))
    sd_gate = float(gate.get("sd_3y", 2.0 if tier == "EXTREME" else 1.0))
    cur = float(cur)
    bps = cur * 100.0 if cur < 50 else cur
    z = row.get("sd_3y_z")
    legs: list[dict[str, Any]] = []
    parts: list[str] = []
    if bps >= bps_gate:
        legs.append({"leg": "bps", "value": round(bps, 1), "threshold": bps_gate})
        parts.append(f"{bps:.0f} bp")
    if z is not None and float(z) >= sd_gate:
        legs.append({"leg": "sd", "value": round(float(z), 2), "threshold": sd_gate})
        parts.append(f"{float(z):.2f} SD")
    if not legs:
        # Tier came from an older engine rule (e.g. the pre-fix 80th-percentile gate): no leg of
        # today's OR-gate is met, so show the raw values and say so rather than guess.
        parts = [f"{bps:.0f} bp"] + ([f"{float(z):.2f} SD"] if z is not None else [])
    return {"trigger_legs": legs, "flag_display": "(" + ", ".join(parts) + ")"}


def _enrich_variable_display(data: dict[str, Any]) -> None:
    """Ready-to-show text for each 12 Variables row (Rohit 15 Oct section 4, items 1b and 4.x).

    Adds ``current_display`` (value with units), ``change_display`` (what a direction word
    used to stand for), ``pctile_display`` (percentile with its real window), ``as_of`` and
    ``as_of_basis``. Raw fields are untouched, so nothing that reads them changes.
    """
    from src.macro_intelligence.config import load_config
    from src.macro_intelligence.db.connection import get_connection

    report_date = data.get("date")
    windows = {
        str(c.get("id")): (c.get("pctile_window"), c.get("pctile_start"))
        for c in load_config().get("variables", [])
        if isinstance(c, dict)
    }
    hy_cfg = next((c for c in load_config().get("variables", []) if isinstance(c, dict) and c.get("id") == "HY"), {})
    try:
        cpi_print = _db_latest_cpi_print() or {}
    except Exception:
        cpi_print = {}

    def history(conn: Any, var: str, days: int) -> list[tuple[str, float]]:
        rows = conn.execute(
            "SELECT date, raw_value FROM daily_readings WHERE var_id = ? AND date <= ? "
            "AND raw_value IS NOT NULL ORDER BY date DESC LIMIT ?",
            (var, report_date, days),
        ).fetchall()
        return [(r["date"], float(r["raw_value"])) for r in rows]

    def value_ago(hist: list[tuple[str, float]], cal_days: int) -> tuple[str, float] | None:
        if not hist:
            return None
        target = datetime.strptime(hist[0][0], "%Y-%m-%d") - timedelta(days=cal_days)
        for d, v in hist:
            if datetime.strptime(d, "%Y-%m-%d") <= target:
                return d, v
        return None

    with get_connection() as conn:
        for row in data.get("variables_dashboard") or []:
            if not isinstance(row, dict):
                continue
            var = str(row.get("variable") or "")
            cur = row.get("current")
            if cur is None:
                continue
            cur = float(cur)
            hist = history(conn, var, 200 if var == "NFCI" else 60)
            window, start = windows.get(var, (None, None))
            pct = row.get("pctile_3yr")
            if pct is not None:
                wlabel = "rolling 3y" if window == "rolling_3y" else (
                    f"full history since {str(start)[:4]}" if start else "full history"
                )
                row["pctile_window"] = window
                n = int(round(float(pct)))
                suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
                row["pctile_display"] = f"{n}{suffix} pctile ({wlabel})"
            change = None
            if var == "NFCI":
                disp = f"{cur:+.3f} (negative = easy)"
                # Rohit 29 Oct (4.3): show level and percentile, and look at 4-week / 13-week change.
                parts = []
                for weeks in (4, 13):
                    ago = value_ago(hist, weeks * 7)
                    if ago:
                        word = "tighter" if cur > ago[1] else "easier"
                        parts.append(f"{weeks}-week change {cur - ago[1]:+.3f} ({word})")
                if parts:
                    change = ", ".join(parts)
            elif var == "HY":
                disp = f"{cur:.2f}% ({cur * 100:.0f}bps)"
                z = row.get("sd_3y_z")
                if z is not None:
                    # Rohit 16 Oct call T065: spreads in whole bps; a decimal of a bp tells nothing.
                    row["sd_display"] = (
                        f"{float(z):+.2f} SD vs 3y mean "
                        f"{float(row.get('sd_3y_mean') or 0) * 100:.0f}bps (SD {float(row.get('sd_3y') or 0) * 100:.0f}bps)"
                    )
                    # Existing UI already renders pctile_display; carry the SD there too.
                    if row.get("pctile_display"):
                        row["pctile_display"] += f" · {float(z):+.2f} SD (3y)"
            if var == "HY":
                row.update(_hy_trigger_fields(row, hy_cfg))
            elif var in ("WALCL", "CNH"):
                disp = f"{cur:+.2f}% (4-week change)"
            elif var == "WTI":
                word = "lower" if cur < 0 else "higher"
                disp = f"4-week change {cur:+.1f}% (oil {word} than 28 days ago)"
            elif var == "VIX":
                disp = f"{cur:.2f}"
            elif var == "VXTS":
                shape = "contango" if cur > 1 else "backwardation"
                disp = f"{cur:.3f} (VIX3M ÷ VIX, {shape})"
                if len(hist) >= 2:
                    d0, v0 = hist[1]
                    change = f"prior {v0:.3f} on {_fmt_day(d0)} ({'up' if cur > v0 else 'down'} {abs(cur - v0):.3f})"
            elif var == "CFTC":
                disp = f"{cur:,.0f} contracts (Lev Money net, E-mini equivalent)"
                if row.get("net_oi") is not None:
                    disp += f" · {float(row['net_oi']) * 100:+.1f}% of open interest"
                if row.get("net_oi_pctile_full") is not None and row.get("pctile_display"):
                    full_n = int(round(float(row["net_oi_pctile_full"])))
                    row["pctile_display"] = (
                        f"{row['pctile_display'].replace('pctile', 'pctile net/OI', 1)} decides · "
                        f"full history {full_n}th (context)"
                    )
            elif var == "CURVE":
                disp = f"{cur:+.0f}bps (10Y minus 2Y)"
                ago = value_ago(hist, 28)
                if ago:
                    change = f"4-week change {cur - ago[1]:+.0f}bps (from {ago[1]:+.0f}bps on {_fmt_day(ago[0])})"
            elif var == "CPI":
                disp = f"{cur:+.1f}pp surprise"
                history_rows = _cpi_consensus_source_history(conn)
                if history_rows:
                    # Rohit 29 Oct (Part 3 Q4): "mention the source as always and note where/when
                    # it is changing".
                    row["consensus_source_history"] = history_rows
                    row["source_note"] = "CPI consensus: " + "; ".join(
                        f"{h['label']} {_fmt_day(h['first'])} to {_fmt_day(h['last'])} ({h['n']} prints)"
                        for h in history_rows
                    )
                if cpi_print.get("actual") is not None:
                    disp += (
                        f" (headline m/m actual {cpi_print.get('actual')} vs consensus "
                        f"{cpi_print.get('consensus')}, released {_fmt_day(cpi_print.get('release_date'))})"
                    )
            elif var == "GSR":
                word = "gold outperforming silver" if cur > 0 else "silver outperforming gold"
                disp = f"4-week change {cur:+.1f}% ({word})"
            elif var == "CAPE":
                disp = f"{cur:.2f}x"
            else:
                disp = f"{cur}"
            row["current_display"] = disp
            if var == "CFTC":
                from src.macro_intelligence.config import load_config as _lc

                _c = _lc().get("cftc", {})
                row["pctile_source_history_start"] = str(_c.get("first_report_date", "2006-06-13"))
                row["pctile_first_full_window"] = str(_c.get("first_full_window_date", "2009-06-02"))
            if not row.get("tier_basis"):
                from src.macro_intelligence.config import load_config
                from src.macro_intelligence.engine.percentiles import tier_basis

                vcfg = next((v for v in load_config().get("variables", []) if v.get("id") == var), {})
                basis = tier_basis(var, vcfg)
                if basis:
                    row["tier_basis"] = basis
            if change:
                row["change_display"] = change
            # As-of: the observation date where the source gives one, else when the current
            # value first appeared in our store (weekly series), else the report date.
            if row.get("source_date"):
                row["as_of"], row["as_of_basis"] = row["source_date"], "source observation date"
            elif var == "CPI" and cpi_print.get("release_date"):
                row["as_of"], row["as_of_basis"] = cpi_print["release_date"], "release date"
            elif var in _WEEKLY_OR_SLOWER and hist:
                first = hist[0][0]
                for d, v in hist:
                    if v != hist[0][1]:
                        break
                    first = d
                row["as_of"], row["as_of_basis"] = first, f"{_WEEKLY_OR_SLOWER[var]} series, value in store since"
            else:
                row["as_of"], row["as_of_basis"] = report_date, "daily close"


def _apply_cftc_schedule(data: dict[str, Any]) -> None:
    """Rewrite the CFTC freshness note from the release schedule and split data/signal status.

    Rohit 15 Oct item 1h: the note must read "positions as of Tue, released Fri, next release
    Fri" with no day-count lag, and "CFTC CONFIRMED" must not double as a signal label. Done at
    read time too, so snapshots written before the nightly job learnt the schedule still serve
    the corrected note.
    """
    from src.macro_intelligence.data.source_freshness import cot_release_schedule

    as_of = data.get("date")
    for row in data.get("variables_dashboard") or []:
        if not isinstance(row, dict) or row.get("variable") != "CFTC" or not as_of:
            continue
        sched = cot_release_schedule(as_of, row.get("source_date"))
        row["source_note"] = sched["note"]
        row["cot_schedule"] = sched
        row.pop("lag_days", None)
        data["cftc_data_status"] = sched["data_status"]
        data["cftc_release"] = {
            "position_date": sched.get("position_date"),
            "release_date": sched.get("release_date"),
            "next_release": sched.get("next_release"),
            "missed_releases": sched.get("missed_releases"),
        }
        pct = row.get("pctile_3yr")
        data["cftc_signal_status"] = {
            "tier": row.get("tier"),
            "fm_pctile": round(float(pct), 1) if pct is not None else None,
            "label": f"FM {float(pct):.0f}th pctile · {row.get('tier')}" if pct is not None else None,
        }


def _safe(d: dict[str, Any], key: str, default: Any = None) -> Any:
    return d.get(key, default)


def _today_et() -> str:
    return datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")


def _effective_vix_bypass(data: dict[str, Any]) -> bool:
    """Runtime guard: vix_bypass only when Combo B is ACTIVE (A6)."""
    if not _safe(data, "vix_bypass", False):
        return False
    active = _safe(data, "active_combos", [])
    return combo_b_is_active(active)


def _watch_combo_map(watch_list: list[Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for w in watch_list:
        if isinstance(w, dict) and w.get("combo"):
            out[w["combo"]] = w
        elif isinstance(w, str):
            out[w] = {"combo": w}
    return out


def _normalise_watch_detail(raw: dict[str, Any]) -> dict[str, Any]:
    """Keep unmet rule legs separate from genuinely pending data/publication."""
    detail = dict(raw)
    unmet = detail.get("unmet_legs") or []
    if not unmet and detail.get("pending"):
        unmet = [leg.strip() for leg in str(detail["pending"]).split(",") if leg.strip()]
    detail["unmet_legs"] = unmet
    detail["pending_data"] = []
    detail.pop("pending", None)
    return detail


def build_ssi_layer2_display(positioning: dict[str, Any]) -> dict[str, Any]:
    """Translate the legacy SSI status into an explicit directional vote summary."""
    inputs = positioning.get("inputs") or {}
    votes = inputs.get("layer2_gate_votes") or []
    long_votes = int(inputs.get("layer2_gate_conf_long") or 0)
    short_votes = int(inputs.get("layer2_gate_conf_short") or 0)
    confirmed_votes = int(
        positioning.get("layer2_confirmed_count")
        if positioning.get("layer2_confirmed_count") is not None
        else sum(1 for vote in votes if vote.get("vote"))
    )
    gate_total = len(votes)
    neutral_votes = max(0, gate_total - confirmed_votes)
    direction = positioning.get("layer2_gate_direction") or "UNCONFIRMED"
    status = positioning.get("layer2_status")
    multiplier = positioning.get("ssi_multiplier")

    if status == "COVERAGE_INCOMPLETE":
        display_status = "DATA COVERAGE INCOMPLETE"
        explanation = "SSI sizing stays neutral because the required input coverage is incomplete."
    elif direction == "CONTESTED":
        # Rohit 16 Oct call T248: "contested is not very clear" -- give the counts instead.
        display_status = f"{long_votes} LONG / {short_votes} SHORT"
        explanation = "Both bullish and bearish sides are confirmed, so sizing stays neutral at 1.00x."
    elif direction == "LONG_CONFIRMED":
        display_status = "LONG CONFIRMED"
        explanation = "The bullish side is confirmed."
    elif direction == "SHORT_CONFIRMED":
        display_status = "SHORT CONFIRMED"
        explanation = "The bearish side is confirmed."
    else:
        display_status = "UNCONFIRMED"
        explanation = "Neither direction has enough confirming votes."

    return {
        "date": positioning.get("date"),
        "status": status,
        "display_status": display_status,
        "direction": direction,
        "confirmed_votes": confirmed_votes,
        "gate_total": gate_total,
        "long_votes": long_votes,
        "short_votes": short_votes,
        "neutral_votes": neutral_votes,
        "multiplier": multiplier,
        "label": positioning.get("layer2_gate_label"),
        "explanation": explanation,
    }


def _current_ssi_layer2_display(runic: dict[str, Any]) -> dict[str, Any]:
    """Load the richer SSI vote payload, with a truthful legacy fallback."""
    try:
        from src.macro_intelligence.output.json_writer import read_positioning_data

        positioning = read_positioning_data() or {}
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        positioning = {}
    if positioning:
        return build_ssi_layer2_display(positioning)
    status = _safe(runic, "ssi_layer2_status")
    return {
        "status": status,
        "display_status": status,
        "multiplier": _safe(runic, "ssi_multiplier"),
        "explanation": "Directional vote detail is unavailable in the current positioning snapshot.",
    }


def _current_system_recommendation(runic: dict[str, Any]) -> str:
    """Derive recommendation copy from structured state, never cached prose."""
    from src.macro_intelligence.output.briefing_renderer import build_system_recommendation

    return build_system_recommendation(runic)


def _combo_confirmed_legs(
    letter: str,
    active_map: dict[str, dict[str, Any]],
    watch_map: dict[str, dict[str, Any]],
    status_row: dict[str, Any] | None,
) -> list[str]:
    live = active_map.get(letter, {})
    legs = live.get("confirmed_legs")
    if legs:
        return list(legs)
    watch = watch_map.get(letter, {})
    if watch.get("confirmed_legs"):
        return list(watch["confirmed_legs"])
    if status_row and status_row.get("confirmed_legs"):
        return list(status_row["confirmed_legs"])
    return []


# ─────────────────────────────────────────────────────────────────────────────
# DB helpers
# ─────────────────────────────────────────────────────────────────────────────

def _db_combo_c_cancel() -> dict[str, Any]:
    try:
        from src.macro_intelligence.db.connection import get_connection
        with get_connection() as conn:
            row = conn.execute(
                """SELECT wti_potential_week, active, entry_date, last_check_date, cancel_date,
                          cpi_leg_passed
                   FROM combo_c_cancel WHERE id=1"""
            ).fetchone()
        if not row:
            return {"wti_potential_week": 0, "active": False, "cancel_date": None, "cpi_leg_passed": None}
        return {
            "wti_potential_week": row["wti_potential_week"],
            "active": bool(row["active"]),
            "entry_date": row["entry_date"],
            "last_check_date": row["last_check_date"],
            "cancel_date": row["cancel_date"],
            "cancelled": bool(row["cancel_date"]),
            "cpi_leg_passed": bool(row["cpi_leg_passed"]) if row["cpi_leg_passed"] is not None else None,
        }
    except Exception:
        return {"wti_potential_week": 0, "active": False, "cancel_date": None}


def _db_friday_cancel_log() -> list[dict[str, Any]]:
    """Return the last 8 Friday cancel check rows."""
    try:
        from src.macro_intelligence.db.connection import get_connection
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT date, wti_4wk_pct, wti_leg_ok, cpi_leg_ok, week_counter, status
                   FROM combo_c_cancel_log
                   ORDER BY date DESC LIMIT 8"""
            ).fetchall()
        return [dict(r) for r in rows]
    except Exception:
        return []


def _db_latest_cpi_print() -> dict[str, Any] | None:
    try:
        from src.macro_intelligence.db.connection import get_connection
        from src.macro_intelligence.data.macro_calendar import sanitize_release_values

        today = _today_et()
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT release_date, actual, consensus, surprise_pp
                   FROM pending_releases
                   WHERE release_type='CPI' AND actual IS NOT NULL
                     AND release_date <= ?
                   ORDER BY release_date DESC LIMIT 6""",
                (today,),
            ).fetchall()
        for row in rows:
            values = sanitize_release_values(
                "CPI",
                str(row["release_date"]),
                consensus=row["consensus"],
                actual=row["actual"],
            )
            if values["actual"] is None or values["consensus"] is None:
                continue
            actual = float(values["actual"])
            consensus = float(values["consensus"])
            return {
                "release_date": row["release_date"],
                "actual": actual,
                "consensus": consensus,
                "surprise_pp": values["surprise_pp"],
                "not_hot": actual <= consensus,
            }
        return None
    except Exception:
        return None


def _db_upcoming_releases(days: int = 14) -> list[dict[str, Any]]:
    try:
        from src.macro_intelligence.db.connection import get_connection
        today = datetime.now().strftime("%Y-%m-%d")
        future = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT release_date, release_type, actual, consensus
                   FROM pending_releases
                   WHERE release_date > ? AND release_date <= ?
                     AND (actual IS NULL OR consensus IS NULL)
                   ORDER BY release_date ASC""",
                (today, future),
            ).fetchall()
        return [dict(r) for r in rows]
    except Exception:
        return []


def _analog_drawdown_stats(fire_dates: list[str], horizon_days: int = 189) -> dict[str, dict[str, Any]]:
    """Max drawdown and days-to-trough after each fire date, from the SPX daily series.

    These are the CONTEXT / MAX DD / BOTTOM TIMING columns the analog tab exists for and
    which read blank on the page (Rohit 2026-08-06). Computed once per call over a single
    ^GSPC fetch — never per row — and degrades to empty rather than blocking the endpoint
    when the series is unavailable.
    """
    if not fire_dates:
        return {}
    try:
        import pandas as pd

        from src.macro_intelligence.data.yahoo_pull import fetch_yahoo_close

        spx = fetch_yahoo_close("^GSPC", start="1990-01-01")
        if spx is None or spx.empty:
            return {}
        spx = spx.sort_index()
    except Exception:
        return {}

    out: dict[str, dict[str, Any]] = {}
    for raw_date in fire_dates:
        try:
            start = pd.Timestamp(str(raw_date)[:10])
            end = start + pd.Timedelta(days=horizon_days)
            window = spx.loc[start:end]
            if window.empty:
                continue
            # An un-elapsed window would report a 0% drawdown and a 0-day bottom, which
            # reads as "no drawdown" rather than "not yet known". Report nothing instead.
            if window.index[-1] < end - pd.Timedelta(days=5):
                continue
            # Peak-to-trough within the window (running max), not trough-vs-entry — a
            # drawdown measured from entry reads 0% for any window that only rose.
            drawdown = window / window.cummax() - 1.0
            trough_pos = int(drawdown.values.argmin())
            out[str(raw_date)] = {
                "max_dd_pct": round(float(drawdown.iloc[trough_pos]) * 100, 2),
                "bottom_timing_days": int((window.index[trough_pos] - window.index[0]).days),
                "horizon_days": horizon_days,
            }
        except Exception:
            continue
    return out


def _db_analog_details(combo_id: str, limit: int = 6) -> list[dict[str, Any]]:
    try:
        from src.macro_intelligence.db.connection import get_connection
        with get_connection() as conn:
            # The regime column is `macro_regime`, not `macro_regime_json`. The wrong name
            # made this query raise on every call, so the endpoint silently fell back to
            # the dominant-combo JSON block for all seven combos (Rohit 2026-08-06).
            # Only ACTIVE-class fires are analogs — a WATCH row is not a fire.
            # A fire is only an analog once its judging horizon has matured — otherwise the
            # row is a live fire with empty returns, which is what made 9M read TBD for a
            # 2008 fire on the page.
            primary = _combo_primary_horizon(combo_id)
            matured_before = (
                datetime.now(UTC).date() - timedelta(days=_HORIZON_DAYS.get(primary, 92))
            ).isoformat()
            rows = conn.execute(
                f"""SELECT cf.date, cf.status, cf.runic_combo,
                          fr.spx_1m, fr.spx_3m, fr.spx_6m, fr.spx_9m, fr.spx_12m,
                          cf.macro_regime
                   FROM combo_fires cf
                   JOIN forward_returns fr ON cf.combo_id = fr.combo_id
                   WHERE cf.runic_combo = ?
                     AND cf.status IN ('ACTIVE','PARTIAL','CONFIRMED','CONFIRMED_3_OF_3','ESCALATION_ALERT')
                     AND fr.{primary} IS NOT NULL
                     AND cf.date <= ?
                   ORDER BY cf.date DESC LIMIT ?""",
                (combo_id.upper(), matured_before, limit),
            ).fetchall()
        results = []
        for r in rows:
            regime = {}
            if r["macro_regime"]:
                try:
                    regime = json.loads(r["macro_regime"])
                except Exception:
                    pass
            results.append({
                "date": r["date"],
                "status": r["status"],
                "combo": r["runic_combo"],
                "primary_horizon": primary,
                # Each horizon is nulled on its OWN maturity, not the primary's. A Feb 2026
                # fire has a real 6M return but its 9M window has not closed, and the stored
                # placeholder would otherwise render as a realised outcome.
                "spx_1m_pct": _matured_pct(r["date"], "spx_1m", r["spx_1m"]),
                "spx_3m_pct": _matured_pct(r["date"], "spx_3m", r["spx_3m"]),
                "spx_6m_pct": _matured_pct(r["date"], "spx_6m", r["spx_6m"]),
                "spx_9m_pct": _matured_pct(r["date"], "spx_9m", r["spx_9m"]),
                "spx_12m_pct": _matured_pct(r["date"], "spx_12m", r["spx_12m"]),
                "regime": regime,
                "context": _analog_context(regime),
            })

        dd = _analog_drawdown_stats([str(row["date"]) for row in results])
        for row in results:
            stats = dd.get(str(row["date"])) or {}
            row["max_dd_pct"] = stats.get("max_dd_pct")
            row["bottom_timing_days"] = stats.get("bottom_timing_days")
        return results
    except Exception:
        return []


_ALLOWED_HORIZONS = frozenset({"spx_1w", "spx_2w", "spx_1m", "spx_3m", "spx_6m", "spx_9m", "spx_12m"})

# Calendar length of each forward-return horizon, used to decide whether a fire's judging
# window has actually elapsed. `forward_returns` stores 0.0 (not NULL) for horizons that
# have not matured yet, so a NULL check alone lets un-elapsed rows through as real 0.00%
# outcomes — which is how a July 2026 fire ended up displaying a realised 9M return.
_HORIZON_DAYS = {
    "spx_1w": 7,
    "spx_2w": 14,
    "spx_1m": 31,
    "spx_3m": 92,
    "spx_6m": 183,
    "spx_9m": 274,
    "spx_12m": 366,
}


def _horizon_matured(fire_date: str, horizon: str) -> bool:
    """True when `horizon` has fully elapsed since `fire_date`."""
    try:
        fired = datetime.strptime(str(fire_date)[:10], "%Y-%m-%d").date()
    except Exception:
        return False
    return (fired + timedelta(days=_HORIZON_DAYS.get(horizon, 92))) <= datetime.now(UTC).date()


def _matured_pct(fire_date: str, horizon: str, value: Any) -> float | None:
    """Forward return for a horizon, or None when that horizon has not matured yet."""
    if value is None or not _horizon_matured(fire_date, horizon):
        return None
    return round(float(value), 2)


def _combo_primary_horizon(combo_id: str, default: str = "spx_3m") -> str:
    """The forward-return column a combo is judged on, validated against the schema.

    Validated because the value is interpolated into SQL — never let an unexpected config
    value reach the query string.
    """
    try:
        from src.macro_intelligence.engine.combo_metadata import combo_primary_horizon

        horizon = combo_primary_horizon(combo_id.upper()) or default
    except Exception:
        horizon = default
    return horizon if horizon in _ALLOWED_HORIZONS else default


def _min_matured_episodes(default: int = 5) -> int:
    """Episode floor below which a combo's analog table is not a usable history."""
    try:
        from src.macro_intelligence.config import load_config

        return int(load_config().get("dominant", {}).get("min_matured_episodes", default))
    except Exception:
        return default


def _analog_context(regime: dict[str, Any]) -> str | None:
    """Short regime description for an analog row, from the fire's stored macro regime."""
    if not isinstance(regime, dict) or not regime:
        return None
    label = regime.get("label")
    if label:
        return str(label)
    parts = [
        str(regime[key])
        for key in ("fed_cycle", "curve_regime", "val_regime", "geo_overlay", "liquidity")
        if regime.get(key)
    ]
    return " · ".join(parts) if parts else None


def _db_combo_fire_detail(combo_id: str) -> dict[str, Any] | None:
    """Latest active/watch fire for a given named combo."""
    try:
        from src.macro_intelligence.db.connection import get_connection
        with get_connection() as conn:
            # Column names must match the live schema: `macro_regime`, and the leg vars are
            # three columns (var1_id/var2_id/var3_id), not a JSON blob. The previous names
            # (`macro_regime_json`, `var_ids_json`, `confirmed_legs_json`) do not exist, so
            # this query raised and the caller silently got None on every request.
            row = conn.execute(
                """SELECT cf.combo_id, cf.date, cf.status, cf.duration_weeks,
                          cf.duration_bucket, cf.macro_regime,
                          cf.var1_id, cf.var2_id, cf.var3_id
                   FROM combo_fires cf
                   WHERE cf.runic_combo = ?
                   ORDER BY cf.date DESC LIMIT 1""",
                (combo_id.upper(),),
            ).fetchone()
        if not row:
            return None
        meta = {}
        if row["macro_regime"]:
            try:
                meta = json.loads(row["macro_regime"])
            except Exception:
                pass
        # `combo_fires` stores the legs as three columns, and carries no separate
        # confirmed-legs list — that comes from the live watch payload, not this row.
        var_ids = [row[key] for key in ("var1_id", "var2_id", "var3_id") if row[key]]
        legs: list[str] = []
        return {
            "combo_id": row["combo_id"],
            "date": row["date"],
            "status": row["status"],
            "duration_weeks": row["duration_weeks"],
            "duration_bucket": row["duration_bucket"],
            "var_ids": var_ids,
            "confirmed_legs": legs,
            "episode_start": meta.get("episode_start"),
        }
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Public API service functions
# ─────────────────────────────────────────────────────────────────────────────

_COMBO_STATIC: dict[str, dict[str, Any]] = {
    "A": {
        "name": "Global Liquidity / FCI Regime",
        "direction": "EASY MONEY OR TIGHT MONEY",
        "horizon": "3–6m",
        "legs_required": 2,
        "total_legs": 4,
        "variables": ["NFCI", "HY", "WALCL", "CNH"],
        "description": (
            "NFCI + HY direction + WALCL + CNH · ≥2 of 4 required simultaneously. "
            "The resulting posture is labelled EASY MONEY or TIGHT MONEY."
        ),
    },
    "B": {
        "name": "Maximum Capitulation / Blood in Streets",
        "direction": "BULLISH CONTRARIAN",
        "horizon": "3m",
        "legs_required": 3,
        "total_legs": 3,
        "variables": ["VIX", "HY", "CFTC"],
        "description": (
            "VIX >25 AND >80th pctile AND HY >400bps AND CFTC <15th pctile. "
            "All 3 required."
        ),
    },
    "C": {
        "name": "Stagflation / Energy Shock",
        "direction": "BEARISH",
        "horizon": "1–6m",
        "legs_required": 3,
        "total_legs": 3,
        "variables": ["WTI", "CPI", "WALCL"],
        "description": (
            "Fires: WTI >+10% rolling 28-day AND CPI surprise >=+0.2pp AND WALCL flat/shrinking. "
            "Cancels after 4 consecutive Fridays on which BOTH WTI 28-day change < +5% "
            "AND CPI is not hot. 'Not hot' is used only in the cancel test, never to fire C."
        ),
    },
    "D": {
        "name": "FOMO Top / Euphoria Tactical",
        "direction": "BEARISH TACTICAL",
        "horizon": "1W primary (also 2W)",
        "legs_required": 2,
        "total_legs": 3,
        "variables": ["VXTS", "CFTC", "VIX"],
        "description": (
            "VXTS≥1.18 AND CFTC≥95th pctile AND VIX≤13. "
            "2 of 3 required."
        ),
    },
    "E": {
        "name": "Valuation Extreme / Slow Burn Top",
        "direction": "BEARISH STRUCTURAL",
        "horizon": "6–18m",
        "legs_required": 3,
        "total_legs": 3,
        "variables": ["CAPE", "NFCI", "CFTC"],
        "description": (
            "CAPE≥32 AND NFCI≤−0.15 AND CFTC≥85th pctile. "
            "3 of 3 required. CFTC escalation alert when FM pctile rises ≥5 pts over ~4 weeks. "
            "Structural slow-burn bear (12m primary)."
        ),
    },
    "F": {
        "name": "Recovery / Re-entry Signal",
        "direction": "BULLISH",
        "horizon": "3–6m (26-week window)",
        "legs_required": 3,
        "total_legs": 3,
        "variables": ["SPX50WMA", "CFTC", "PRIOR_BREAK"],
        "description": (
            "SPX closes back above its 50-week MA (after at least one weekly close below it) with a "
            "weekly gain of +3% or more, WHILE CFTC ≤50th pctile. Active for a 26-week window; "
            "invalidated only by a weekly close back below the 50-week MA. A Combo B fire does not "
            "cancel F."
        ),
    },
    "G": {
        "name": "Hidden Stress / Credit-Vol Divergence",
        "direction": "WARNING LEADING",
        "horizon": "3–6 week lead",
        "legs_required": 3,
        "total_legs": 3,
        "variables": ["VXTS", "HY", "VIX"],
        "description": (
            "VXTS <1.0 (backwardation) AND HY widening >+30bps in 4wks WHILE VIX <20. "
            "Timing warning, no return hit rate. Provisional: 3 Friday fires since 2007 (16 Mar 2007, "
            "1 Aug 2014, 31 Jan 2020); only the 2020 fire was followed by a volatility spike within "
            "6 weeks. Watch for G→B cascade."
        ),
    },
}


def _combo_evidence(stats: dict[str, Any]) -> dict[str, Any]:
    publication_status = str(stats.get("publication_status") or "").upper()
    if publication_status == "PENDING":
        return {
            "primary_horizon": str(stats.get("primary_label") or "3M"),
            "secondary_horizon": stats.get("secondary_label"),
            "n": None,
            "secondary_n": None,
            "minimum_n": int(stats.get("min_episodes_required") or _min_matured_episodes()),
            "status": "PENDING",
            "reason": stats.get("publication_reason"),
            "hit_rate": None,
            "avg_return": None,
            "secondary_hit_rate": None,
            "secondary_avg_return": None,
            "source": None,
        }
    if publication_status == "PROVISIONAL" and "split" in stats:
        from src.macro_intelligence.engine.combo_a_split import split_summary_text

        return {
            "primary_horizon": str(stats.get("primary_label") or "6M"),
            "secondary_horizon": stats.get("secondary_label"),
            "n": None,
            "secondary_n": None,
            "minimum_n": int(stats.get("min_episodes_required") or _min_matured_episodes()),
            "status": "PROVISIONAL",
            "reason": stats.get("publication_reason"),
            "hit_rate": None,
            "avg_return": None,
            "secondary_hit_rate": None,
            "secondary_avg_return": None,
            "source": None,
            "split": stats.get("split"),
            "summary": split_summary_text(stats.get("split")),
        }
    n = int(stats.get("n_obs_primary") or 0)
    minimum_n = int(stats.get("min_episodes_required") or _min_matured_episodes())
    insufficient = bool(stats.get("insufficient_episodes")) or n < minimum_n
    # macro_tasks 3a.1: VALIDATED only when the stats layer says so (>= 3 episodes and rules b-e,
    # Rohit 7 Nov; 3-7 episodes carry low_n_flag);
    # everything else that shows a number is PROVISIONAL.
    status = "INSUFFICIENT HISTORY" if insufficient else (
        "VALIDATED" if publication_status == "VALIDATED" else "PROVISIONAL"
    )
    return {
        "primary_horizon": str(stats.get("primary_label") or "3M"),
        "secondary_horizon": stats.get("secondary_label"),
        "n": n,
        "secondary_n": stats.get("n_obs_secondary"),
        "minimum_n": minimum_n,
        "validated_minimum_n": VALIDATED_MIN_EPISODES,
        "low_n_below": LOW_N_EPISODES,
        "low_n_flag": bool(stats.get("low_n_flag", VALIDATED_MIN_EPISODES <= n < LOW_N_EPISODES)),
        "n_episodes": stats.get("n_episodes"),
        "fire_rows": stats.get("fire_rows"),
        "episode_period": stats.get("episode_period"),
        "episode_rule": stats.get("episode_rule"),
        "episodes": stats.get("episodes"),
        "provisional_reason": stats.get("provisional_reason"),
        "status": status,
        "hit_rate": None if insufficient else stats.get("hit_rate_primary"),
        "avg_return": None if insufficient else stats.get("avg_return_primary"),
        "secondary_hit_rate": None if insufficient else stats.get("hit_rate_secondary"),
        "secondary_avg_return": None if insufficient else stats.get("avg_return_secondary"),
        "source": stats.get("validated_source"),
        "config_id": stats.get("validated_config_id"),
        # Frozen-panel combos (D): the same horizon on de-duplicated episodes (16 Oct call T368).
        "episode_check": stats.get("episode_check"),
    }


def _description_with_evidence(
    combo_id: str,
    description: str | None,
    evidence: dict[str, Any] | None,
) -> str | None:
    if evidence and evidence.get("status") == "PROVISIONAL" and evidence.get("summary"):
        return f"{description} Evidence: {evidence['summary']}"
    if not evidence or combo_id not in {"B", "C", "D", "E", "F"}:
        return description
    if evidence["status"] == "PENDING":
        return f"{description} Performance evidence: pending until MR-004 is resolved."
    if evidence["status"] == "INSUFFICIENT HISTORY":
        eps = evidence.get("episodes") or []
        listed = "; ".join(
            f"{e['start']}" + (f" to {e['end']}" if e.get("end") and e["end"] != e["start"] else "")
            for e in eps
        )
        return (
            f"{description} Primary evidence: {evidence['primary_horizon']}, "
            f"n={evidence['n']} episodes; insufficient history (minimum n={evidence['minimum_n']}). "
            "No hit-rate claim." + (f" Episodes: {listed}." if listed else "")
        )
    rate = evidence.get("hit_rate")
    label_word = "Validated" if evidence.get("status") == "VALIDATED" else "Provisional"
    rate_label = f"{float(rate):.1%} hit" if rate is not None else label_word.lower()
    avg = evidence.get("avg_return")
    avg_label = f", {float(avg):+.2f}% average" if avg is not None else ""
    secondary_rate = evidence.get("secondary_hit_rate")
    secondary_horizon = evidence.get("secondary_horizon")
    secondary_n = evidence.get("secondary_n")
    secondary = ""
    if secondary_rate is not None and secondary_horizon:
        secondary_avg = evidence.get("secondary_avg_return")
        secondary_avg_label = (
            f", {float(secondary_avg):+.2f}% average"
            if secondary_avg is not None
            else ""
        )
        secondary_n_label = f", n={int(secondary_n)}" if secondary_n is not None else ""
        secondary = (
            f" Secondary evidence: {float(secondary_rate):.1%} hit at {secondary_horizon}"
            f"{secondary_avg_label}{secondary_n_label}."
        )
    unit = " episodes" if evidence.get("n_episodes") is not None else ""
    reason = evidence.get("provisional_reason") or ""
    why = f" {reason[:1].upper()}{reason[1:]}." if reason else ""
    ep = evidence.get("episode_check") or {}
    episode_line = ""
    if ep.get("hit_rate") is not None and ep.get("n_episodes"):
        episode_line = (
            f" On stored fires grouped into episodes: {float(ep['hit_rate']):.0%} hit at "
            f"{ep.get('horizon_label') or evidence['primary_horizon']}, n={int(ep['n_episodes'])} episodes "
            f"from {int(ep.get('fire_rows') or 0)} fire weeks."
        )
    return (
        f"{description} {label_word} evidence: {rate_label} at {evidence['primary_horizon']}"
        f"{avg_label} (n={evidence['n']}{unit}).{secondary}{why}{episode_line}"
    )

_VARIABLE_META: dict[str, dict[str, Any]] = {
    "NFCI":  {"source": "FRED: NFCI", "compute": "Weekly level, full-history pctile rank (since 1973)", "rare_gate": ">+0.3 (tight) or <−0.3 (easy)", "extreme_gate": ">+0.8 or <−0.6", "combos": ["A", "E"]},
    "HY":    {"source": "FRED: BAMLH0A0HYM2", "compute": "Daily OAS bps, 3yr pctile rank", "rare_gate": ">400bps OR >+1.0 SD 3yr", "extreme_gate": ">500bps OR >+2.0 SD", "combos": ["A", "B", "F", "G"]},
    "WALCL": {"source": "FRED: WALCL", "compute": "4-week % change, flat=±0.8%", "rare_gate": "±0.8% in 4wks", "extreme_gate": "±2.0% in 4wks", "combos": ["A", "C"]},
    "CNH":   {"source": "Yahoo Finance: USDCNH=X", "compute": "4-week % change", "rare_gate": "±1.5% in 4wks", "extreme_gate": "±3.5% in 4wks", "combos": ["A", "C", "G"]},
    "WTI":   {"source": "FRED: DCOILWTICO (WTI spot, Cushing)", "compute": "(today − 28cd ago) ÷ 28cd ago, daily spot (no futures roll)", "rare_gate": "±6% in 4wks (fire: >+10%)", "extreme_gate": "±10% in 4wks", "combos": ["C"]},
    "VIX":   {"source": "Yahoo Finance: ^VIX", "compute": "Daily close, 3yr pctile rank", "rare_gate": ">25 AND >80th pctile 3yr", "extreme_gate": ">35 AND >95th pctile", "combos": ["B", "D", "G"]},
    "VXTS":  {"source": "Yahoo: ^VIX3M ÷ ^VIX", "compute": "Ratio daily, no pctile needed", "rare_gate": "<0.95 (backw.) or >1.10 (contango)", "extreme_gate": "<0.85 or >1.20", "combos": ["D", "G"]},
    "CFTC":  {"source": "CFTC.gov TFF report", "compute": "Leveraged Money (Fast Money) net ÷ open interest, rank in trailing 156 weeks decides; full-history rank shown for context", "rare_gate": "<15th or >85th pctile", "extreme_gate": "<5th or >95th pctile", "combos": ["B", "D", "E", "F"]},
    "CURVE": {"source": "FRED: T10Y2Y", "compute": "Spread bps + 4wk change rate", "rare_gate": "<−30bps OR steep >15bps/4wk", "extreme_gate": "<−80bps OR steep >40bps/4wk", "combos": ["A", "E"]},
    "CPI":   {"source": "BLS.gov / FRED (actual), Trading Economics (consensus, from Apr 2026)", "compute": "Actual minus consensus pp", "rare_gate": "±0.2pp single", "extreme_gate": "±0.4pp OR 2× consec hot", "combos": ["C"]},
    "GSR":   {"source": "Yahoo: GC=F ÷ SI=F", "compute": "4-week % change of ratio", "rare_gate": "4wk Δ >±5%", "extreme_gate": "4wk Δ >±8%", "combos": ["A+"]},
    "CAPE":  {"source": "multpl.com scrape / FRED CAPE", "compute": "Absolute level, monthly", "rare_gate": ">28× or <16×", "extreme_gate": ">32× or <12×", "combos": ["E"]},
}


def get_status_bar() -> dict[str, Any]:
    """Header status strip — dominant signal, brave/fearful, active/watch, CFTC."""
    data = _load_runic()
    active = _safe(data, "active_combos", [])
    watch = _safe(data, "watch_combos", [])
    c_cancel = _safe(data, "combo_c_cancel", {})
    watch_details = []
    for watch_entry in watch:
        detail = dict(watch_entry) if isinstance(watch_entry, dict) else {"combo": watch_entry}
        watch_details.append(_normalise_watch_detail(detail))
    return {
        "date": _safe(data, "date"),
        "dominant_signal": _safe(data, "dominant_signal"),
        "brave_fearful": _safe(data, "brave_fearful"),
        "brave_fearful_display": _safe(data, "brave_fearful_display"),
        "active_combos": [c.get("combo") for c in active if c.get("combo")],
        # Both ID lists are safe to interpolate or join in a frontend.  Detailed
        # WATCH metadata remains available under a separately named field.
        "watch_combos": [w.get("combo") for w in watch_details if w.get("combo")],
        "watch_combo_details": watch_details,
        "cftc_status": _safe(data, "cftc_status"),
        "cftc_data_status": _safe(data, "cftc_data_status"),
        "cftc_release": _safe(data, "cftc_release"),
        "cftc_signal_status": _safe(data, "cftc_signal_status"),
        "runic_stamp": _safe(data, "runic_stamp"),
        "runic_generated_at_et": _safe(data, "runic_generated_at_et"),
        "vix_bypass": _effective_vix_bypass(data),
        "vix_bypass_banner": VIX_BYPASS_BANNER if _effective_vix_bypass(data) else None,
        "combo_c_cancel_week": c_cancel.get("wti_potential_week", 0),
        "combo_c_cancelled": bool(c_cancel.get("cancelled")),
        "pending_cpi_release": _safe(data, "pending_cpi_release", False),
        "early_warnings_active": [
            k for k, v in _early_warnings(data).items() if isinstance(v, dict) and v.get("is_active")
        ],
    }


def _kpi_leg_facts(data: dict[str, Any], combo: str) -> dict[str, Any]:
    """Leg count and nearest unmet leg for a KPI card, from the code-computed leg table."""
    row = next(
        (r for r in (data.get("combo_leg_table") or []) if isinstance(r, dict) and r.get("combo") == combo),
        None,
    )
    if not row:
        return {"legs_met": None, "legs_required": None, "nearest_unmet_leg": None}
    return {
        "legs_met": row.get("legs_met"),
        "legs_required": row.get("legs_required"),
        "nearest_unmet_leg": row.get("nearest_unmet_leg"),
    }


def _combo_f_expiry(episode_start: str | None) -> str | None:
    if not episode_start:
        return None
    try:
        return (datetime.strptime(episode_start, "%Y-%m-%d") + timedelta(weeks=26)).strftime("%Y-%m-%d")
    except ValueError:
        return None


def get_overview_kpis() -> dict[str, Any]:
    """Five KPI cards for the overview tab."""
    data = _load_runic()
    active = _safe(data, "active_combos", [])
    watch = _safe(data, "watch_combos", [])
    watch_map = _watch_combo_map(watch if isinstance(watch, list) else [])
    status_rows = {
        row.get("combo"): row
        for row in (_safe(data, "combo_status_rows", []) or [])
        if isinstance(row, dict) and row.get("combo")
    }
    variables = _safe(data, "variables_dashboard", [])
    var_map = {v["variable"]: v for v in variables if isinstance(v, dict)}

    dominant = _safe(data, "dominant_signal")
    dom_combo = next((c for c in active if c.get("combo") == dominant), {})

    cape_var = var_map.get("CAPE", {})
    wti_var = var_map.get("WTI", {})

    f_combo = next((c for c in active if c.get("combo") == "F"), None)
    f_overview_weeks = _safe(data, "combo_f_weeks_elapsed")
    f_overview_status = _safe(data, "combo_f_status") or (
        "ACTIVE" if f_combo else "EXPIRED" if f_overview_weeks is not None and f_overview_weeks > 26 else "INACTIVE"
    )
    e_active = next((c for c in active if c.get("combo") == "E"), None)
    e_watch = watch_map.get("E")
    e_row = status_rows.get("E", {})
    e_confirmed = list(
        (e_active or {}).get("confirmed_legs")
        or (e_watch or {}).get("confirmed_legs")
        or e_row.get("confirmed_legs")
        or []
    )
    e_status = (
        (e_active or {}).get("status")
        or e_row.get("status")
        or ("WATCH" if e_watch else "INACTIVE")
    )
    e_total = int((e_watch or {}).get("total_legs") or e_row.get("total_legs") or 3)
    e_count = int((e_watch or {}).get("legs_confirmed") or e_row.get("legs_confirmed") or len(e_confirmed))
    e_variables = ["CAPE", "NFCI", "CFTC"]
    e_unmet = [leg for leg in e_variables if leg not in e_confirmed]
    nfci_var = var_map.get("NFCI", {})
    cftc_var = var_map.get("CFTC", {})
    cftc_pctile = cftc_var.get("pctile_3yr")
    simultaneous = [
        {
            "combo": combo.get("combo"),
            "status": combo.get("status"),
            "duration_weeks": combo.get("duration_weeks"),
            "duration_bucket": combo.get("duration_bucket"),
        }
        for combo in active
        if combo.get("combo") and combo.get("combo") != dominant
    ]
    ssi_detail = _current_ssi_layer2_display(data)

    return {
        "date": _safe(data, "date"),
        "dominant_signal": {
            "combo": dominant,
            "brave_fearful_display": _safe(data, "brave_fearful_display"),
            "hit_rate": dom_combo.get("hit_rate_3m"),
            "avg_return": dom_combo.get("avg_return_3m"),
            # A no-combo day is a normal state, not an error: say so plainly.
            "reason": _safe(data, "dominant_reason"),
            "no_active_combo": not active,
        },
        "simultaneous_active_combos": simultaneous,
        "ssi_layer2": ssi_detail,
        "combo_c_duration": {
            "combo": "C",
            "duration_weeks": dom_combo.get("duration_weeks") if dominant == "C" else next(
                (c.get("duration_weeks") for c in active if c.get("combo") == "C"), None
            ),
            "duration_bucket": dom_combo.get("duration_bucket") if dominant == "C" else next(
                (c.get("duration_bucket") for c in active if c.get("combo") == "C"), None
            ),
            "active": any(c.get("combo") == "C" for c in active),
            "status": (status_rows.get("C") or {}).get("status")
            or ("ACTIVE" if any(c.get("combo") == "C" for c in active) else "INACTIVE"),
            **_kpi_leg_facts(data, "C"),
        },
        "combo_f_window": {
            "combo": "F",
            # Capped at the 26-week window once F has expired (Rohit 15 Oct 2c).
            "weeks_elapsed": (
                min(f_overview_weeks, 26)
                if f_overview_status == "EXPIRED" and f_overview_weeks is not None
                else f_overview_weeks
            ),
            "weeks_since_fire": f_overview_weeks,
            "active": _safe(data, "combo_f_active", False),
            "lifecycle_status": f_overview_status,
            "mtm_pct": (f_combo.get("mtm_pct") if f_combo else None)
            if (f_combo or {}).get("mtm_pct") is not None
            else _safe(data, "combo_f_mtm_pct"),
            "expiry_date": _combo_f_expiry(_safe(data, "combo_f_episode_start")),
        },
        "cape": {
            "variable": "CAPE",
            "current": cape_var.get("current"),
            "tier": cape_var.get("tier"),
            "combo_e_status": e_status,
        },
        "combo_e": {
            "combo": "E",
            "status": e_status,
            "is_active": e_active is not None,
            "is_watch": e_watch is not None,
            "legs_confirmed": e_count,
            "total_legs": e_total,
            "confirmed_legs": e_confirmed,
            "unmet_legs": e_unmet,
            "leg_values": {
                "CAPE": {"value": cape_var.get("current"), "threshold": ">=32", "passes": "CAPE" in e_confirmed},
                "NFCI": {"value": nfci_var.get("current"), "threshold": "<=-0.15", "passes": "NFCI" in e_confirmed},
                "CFTC": {"value": cftc_pctile, "threshold": ">=85th percentile", "passes": "CFTC" in e_confirmed},
            },
        },
        "wti_4wk": {
            "variable": "WTI",
            "current": wti_var.get("current"),
            "tier": wti_var.get("tier"),
            "cancel_week": _safe(data, "combo_c_cancel", {}).get("wti_potential_week", 0),
        },
    }


def get_regime() -> dict[str, Any]:
    """Regime classification — 5 dimensions, brave/fearful posture, narrative."""
    data = _load_runic()
    ssi_detail = _current_ssi_layer2_display(data)
    return {
        "date": _safe(data, "date"),
        "regime": _safe(data, "regime", {}),
        "brave_fearful": _safe(data, "brave_fearful"),
        "brave_fearful_display": _safe(data, "brave_fearful_display"),
        "dominant_signal": _safe(data, "dominant_signal"),
        "dominant_reason": _safe(data, "dominant_reason"),
        "narrative": _safe(data, "narrative"),
        "system_recommendation": _current_system_recommendation(data),
        "vix_bypass": _effective_vix_bypass(data),
        "vix_bypass_banner": VIX_BYPASS_BANNER if _effective_vix_bypass(data) else None,
        "ssi_layer2_status": _safe(data, "ssi_layer2_status"),
        "ssi_multiplier": _safe(data, "ssi_multiplier"),
        "ssi_layer2_detail": ssi_detail,
        "regime_grid": _safe(data, "regime_grid"),
    }


def get_pre_catalyst_intel() -> dict[str, Any]:
    """Pre-catalyst fragility score before scheduled CPI/FOMC/NFP (nightly JSON)."""
    data = _load_runic()
    block = _safe(data, "pre_catalyst", {}) or {}
    return {"date": _safe(data, "date"), **block}


def get_post_event_regime_intel() -> dict[str, Any]:
    """Post-event regime transition within 48h of CPI/FOMC/NFP (nightly JSON)."""
    data = _load_runic()
    block = _safe(data, "post_event_regime", {}) or {}
    return {"date": _safe(data, "date"), **block}


def get_scheduled_events_calendar(*, days: int = 21) -> dict[str, Any]:
    """Upcoming CPI, FOMC, and NFP release dates from pending_releases."""
    from src.macro_intelligence.data.macro_calendar import list_scheduled_events

    days = max(1, min(int(days), 90))
    today = datetime.now().strftime("%Y-%m-%d")
    end = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")
    events = list_scheduled_events(today, start=today, end=end)
    return {
        "as_of": today,
        "days_forward": days,
        "event_types": ["CPI", "FOMC", "NFP"],
        "events": events,
    }


def get_variables_heatmap() -> dict[str, Any]:
    """12-variable heatmap — tiers, current values, thresholds, combo links."""
    data = _load_runic()
    variables = _safe(data, "variables_dashboard", [])
    enriched = []
    for v in variables:
        vid = v.get("variable", "")
        meta = _VARIABLE_META.get(vid, {})
        enriched.append({
            **v,
            "source": v.get("source") or meta.get("source"),
            "compute": meta.get("compute"),
            "tier_basis": v.get("tier_basis"),
            "rare_gate": meta.get("rare_gate"),
            "extreme_gate": meta.get("extreme_gate"),
            "combos": meta.get("combos", []),
        })
    return {
        "date": _safe(data, "date"),
        "variables": enriched,
        "pending_variables": [v["variable"] for v in enriched if v.get("tier") in ("PENDING", None) and v.get("variable")],
    }


def _base_rate_block(data: dict[str, Any], combo: str, hit_rate: float | None) -> dict[str, Any] | None:
    """Base rate and edge for a combo card (MR-033 / Rohit 15 Oct 3b.1)."""
    base = (data.get("base_rates") or {}).get(combo)
    if not base or base.get("base_rate") is None:
        return None
    edge = round((float(hit_rate) - float(base["base_rate"])) * 100, 1) if hit_rate is not None else None
    period = f"{_fmt_day(base.get('base_start'))} to {_fmt_day(base.get('base_end'))}"
    label = (
        f"Base rate: SPX {base.get('base_direction')} {float(base['base_rate']) * 100:.1f}% of Fridays at "
        f"{str(base.get('horizon', '')).replace('spx_', '').upper()}, avg {float(base['base_avg_return']):+.1f}% "
        f"(n={base.get('base_n')}, {period})"
    )
    if edge is not None:
        label += f" · edge {edge:+.1f}pp"
    return {**base, "edge_pp": edge, "label": label}


def get_all_combos() -> dict[str, Any]:
    """All 7 named combos A–G with status, legs, hit rates from latest nightly JSON."""
    data = _load_runic()
    active = _safe(data, "active_combos", [])
    watch_list = _safe(data, "watch_combos", [])
    watch_map = _watch_combo_map(watch_list if isinstance(watch_list, list) else [])
    watch_ids = list(watch_map.keys())

    active_map = {c.get("combo"): c for c in active if c.get("combo")}
    status_rows = {
        row.get("combo"): row
        for row in (_safe(data, "combo_status_rows", []) or [])
        if isinstance(row, dict) and row.get("combo")
    }

    combo_evidence: dict[str, dict[str, Any]] = {}
    try:
        from src.macro_intelligence.engine.combo_metadata import combo_hit_rate_stats

        combo_evidence = {
            letter: _combo_evidence(combo_hit_rate_stats(letter))
            for letter in "ABCDEFG"
        }
    except Exception:
        pass

    combos = []
    for letter in "ABCDEFG":
        static = _COMBO_STATIC.get(letter, {})
        live = active_map.get(letter, {})
        status_row = status_rows.get(letter)
        is_active = letter in active_map
        is_watch = letter in watch_ids
        confirmed_legs = _combo_confirmed_legs(letter, active_map, watch_map, status_row)
        watch_entry = watch_map.get(letter, {})
        normalised_watch = _normalise_watch_detail(watch_entry)
        evidence = combo_evidence.get(letter)
        combos.append({
            "combo": letter,
            "name": static.get("name"),
            "direction": static.get("direction"),
            "horizon": static.get("horizon"),
            "legs_required": static.get("legs_required"),
            "total_legs": static.get("total_legs"),
            "variables": static.get("variables", []),
            "description": _description_with_evidence(
                letter,
                static.get("description"),
                evidence,
            ),
            "evidence": evidence,
            "status": live.get("status") or (status_row or {}).get("status") or ("WATCH" if is_watch else "INACTIVE"),
            "is_active": is_active,
            "is_watch": is_watch,
            "duration_weeks": live.get("duration_weeks"),
            "duration_bucket": live.get("duration_bucket"),
            "confirmed_legs": confirmed_legs,
            "legs_confirmed": watch_entry.get("legs_confirmed", len(confirmed_legs)),
            "pending_data": normalised_watch.get("pending_data", []),
            "unmet_legs": normalised_watch.get("unmet_legs") or (
                (status_row or {}).get("unmet_legs")
                or ([(status_row or {}).get("pending")] if (status_row or {}).get("pending") else [])
            ),
            "episode_start": live.get("episode_start"),
            "hit_rate_primary": evidence.get("hit_rate") if evidence else None,
            "avg_return_primary": evidence.get("avg_return") if evidence else None,
            "base_rate": _base_rate_block(data, letter, evidence.get("hit_rate") if evidence else None),
            "incident_table": _incident_table(letter, evidence, _safe(data, "date")),
            "combo_status_row": status_row,
        })
    return {
        "date": _safe(data, "date"),
        "combos": combos,
        "active_count": len(active_map),
        "watch_count": len(watch_ids),
        "recently_resolved": _recently_resolved(data),
        # macro_tasks 5c.3: A+ is a flag beside the combos, never one of A-G.
        "early_warnings": _early_warnings(data),
    }


def _early_warnings(data: dict[str, Any]) -> dict[str, Any]:
    """A+ from the nightly JSON; computed live for snapshots written before it existed."""
    block = data.get("early_warnings")
    if isinstance(block, dict) and block:
        return block
    if not data.get("date"):
        return {}
    try:
        from src.macro_intelligence.engine.early_warning import a_plus_status

        return {"A+": a_plus_status(str(data["date"]))}
    except Exception:
        return {}


def _incident_table(letter: str, evidence: dict[str, Any] | None, as_of: str | None) -> dict[str, Any] | None:
    """Every past episode, with what SPX did, for a combo below the hit-rate floor.

    Rohit 29 Oct on B: "i dont want to invalidate the combo. i want it to still show a fire if it
    is active. and if below the 5 episode floor, from a statistics point of view we cant say 75%
    hit rate say but we should just draw attention to each incident and what happened - kind of
    like the analog table". The fire itself still shows through ``status`` / ``is_active``; this
    adds the incident list in place of a hit rate.
    """
    if not evidence or evidence.get("status") != "INSUFFICIENT HISTORY":
        return None
    try:
        from src.macro_intelligence.engine.analogs import analog_table

        table = analog_table(letter, as_of, limit=50)
    except Exception:
        return None
    if not table:
        return None
    rows = []
    for r in table.get("rows") or []:
        moves = [
            f"{h.upper()} {float(r[f'spx_{h}']):+.1f}%"
            for h in ("1m", "3m", "6m")
            if r.get(f"spx_{h}") is not None
        ]
        rows.append({**r, "what_happened": "SPX " + ", ".join(moves) if moves else "returns not matured"})
    return {
        "rows": rows,
        "n": len(rows),
        "minimum_n": evidence.get("minimum_n"),
        "label": (
            f"{len(rows)} past episode{'s' if len(rows) != 1 else ''}, below the "
            f"{evidence.get('minimum_n')}-episode floor: listed one by one, no hit rate claimed."
        ),
        "rule": table.get("rule"),
        "source": SOURCE_INCIDENTS,
    }


SOURCE_INCIDENTS = "runic.db combo_fires episodes + forward_returns (^GSPC) + daily_readings"


def _recently_resolved(data: dict[str, Any]) -> list[dict[str, Any]]:
    """macro_tasks 2b (MR-053/069): 4 weeks or until re-fire, with date and days since."""
    try:
        from src.macro_intelligence.config import load_config
        from src.macro_intelligence.engine.recently_resolved import build_recently_resolved, last_active_dates

        statuses = {
            r.get("combo"): str(r.get("status") or "INACTIVE")
            for r in (_safe(data, "combo_status_rows", []) or [])
            if isinstance(r, dict) and r.get("combo")
        }
        for c in _safe(data, "active_combos", []) or []:
            if c.get("combo"):
                statuses[c["combo"]] = "ACTIVE"
        rows = build_recently_resolved(
            str(_safe(data, "date") or _today_et()),
            statuses,
            last_active=last_active_dates(),
            f_episode_start=_safe(data, "combo_f_episode_start"),
            f_active_weeks=int(load_config().get("named_combos", {}).get("F", {}).get("active_weeks", 26)),
            c_cancel_date=_db_combo_c_cancel().get("cancel_date"),
        )
        names = {k: v.get("name") for k, v in _COMBO_STATIC.items()}
        for r in rows:
            r["name"] = names.get(r["combo"])
        return rows
    except Exception:
        return []


def get_combo_detail(combo_id: str) -> dict[str, Any]:
    """Full detail for one named combo — live status + hit rate stats + analog dates."""
    combo_id = combo_id.upper()
    if combo_id not in "ABCDEFG":
        raise ValueError(f"Invalid combo ID: {combo_id}")

    data = _load_runic()
    active = _safe(data, "active_combos", [])
    watch_list = _safe(data, "watch_combos", [])
    watch_map = _watch_combo_map(watch_list if isinstance(watch_list, list) else [])
    watch_ids = list(watch_map.keys())
    active_map = {c.get("combo"): c for c in active if c.get("combo")}
    status_row = next(
        (row for row in (_safe(data, "combo_status_rows", []) or [])
         if isinstance(row, dict) and row.get("combo") == combo_id),
        None,
    )

    static = _COMBO_STATIC.get(combo_id, {})
    live = active_map.get(combo_id, {})
    watch_entry = watch_map.get(combo_id, {})
    normalised_watch = _normalise_watch_detail(watch_entry)
    fire_detail = _db_combo_fire_detail(combo_id)
    confirmed_legs = _combo_confirmed_legs(combo_id, active_map, watch_map, status_row)
    if not confirmed_legs:
        confirmed_legs = (fire_detail or {}).get("confirmed_legs", [])

    try:
        from src.macro_intelligence.engine.combo_metadata import (
            combo_fed_cycle_slice_stats,
            combo_hit_rate_stats,
        )
        hr_stats = combo_hit_rate_stats(combo_id)
        fed_cycle_slices = combo_fed_cycle_slice_stats(combo_id)
    except Exception:
        hr_stats = {}
        fed_cycle_slices = None

    # Always resolve analogs per combo from the DB. The nightly JSON's `analog_details`
    # block is written for the DOMINANT combo only, so preferring it here served the same
    # three fire dates for all seven combos — seven different trigger conditions cannot
    # share a fire history (Rohit 2026-08-06).
    analog_details = _db_analog_details(combo_id)
    matured = len([a for a in analog_details if a.get("date")])
    min_episodes = _min_matured_episodes()
    evidence = _combo_evidence(hr_stats) if hr_stats else None

    return {
        "combo": combo_id,
        "name": static.get("name"),
        "direction": static.get("direction"),
        "horizon": static.get("horizon"),
        "legs_required": static.get("legs_required"),
        "total_legs": static.get("total_legs"),
        "variables": static.get("variables", []),
        "description": _description_with_evidence(combo_id, static.get("description"), evidence),
        "evidence": evidence,
        "status": live.get("status") or (status_row or {}).get("status") or ("WATCH" if combo_id in watch_ids else "INACTIVE"),
        "is_active": combo_id in active_map,
        "is_watch": combo_id in watch_ids,
        "duration_weeks": live.get("duration_weeks") or (fire_detail or {}).get("duration_weeks"),
        "duration_bucket": live.get("duration_bucket") or (fire_detail or {}).get("duration_bucket"),
        "confirmed_legs": confirmed_legs,
        "legs_confirmed": watch_entry.get("legs_confirmed", len(confirmed_legs)),
        "pending_data": normalised_watch.get("pending_data", []),
        "unmet_legs": normalised_watch.get("unmet_legs") or (
            (status_row or {}).get("unmet_legs")
            or ([(status_row or {}).get("pending")] if (status_row or {}).get("pending") else [])
        ),
        "episode_start": live.get("episode_start") or (fire_detail or {}).get("episode_start"),
        "hit_rate_stats": hr_stats,
        "hit_rate_primary": hr_stats.get("hit_rate_primary"),
        "avg_return_primary": hr_stats.get("avg_return_primary"),
        "primary_label": hr_stats.get("primary_label"),
        "fed_cycle_slices": fed_cycle_slices,
        "analog_dates": [a.get("date") for a in analog_details if a.get("date")],
        "analog_details": analog_details,
        "matured_episodes": matured,
        "min_matured_episodes": min_episodes,
        "insufficient_history": matured < min_episodes,
    }


def get_combo_c_cancel_tracker() -> dict[str, Any]:
    """Combo C cancel monitor — 0/4 Fridays, probabilities, CPI state."""
    data = _load_runic()
    cancel = _safe(data, "combo_c_cancel", {})
    db_cancel = _db_combo_c_cancel()
    friday_log = _db_friday_cancel_log()
    cpi_print = _db_latest_cpi_print()
    upcoming = _db_upcoming_releases(days=21)
    variables = _safe(data, "variables_dashboard", [])
    var_map = {v["variable"]: v for v in variables if isinstance(v, dict)}
    wti_var = var_map.get("WTI", {})
    cpi_var = var_map.get("CPI", {})

    wti_potential_week = (
        cancel.get("wti_potential_week")
        or db_cancel.get("wti_potential_week", 0)
    )
    cancelled = bool(cancel.get("cancelled") or db_cancel.get("cancelled"))

    c_active = any(c.get("combo") == "C" for c in _safe(data, "active_combos", []))
    # macro_tasks 2b: the monitor is shown only while a C episode exists (detector-confirmed entry).
    # With C inactive the page used to fabricate a row from the last nightly check date.
    monitor_visible = bool(c_active or (db_cancel.get("active") and db_cancel.get("entry_date")))
    return {
        "date": _safe(data, "date"),
        "combo_c_active": c_active,
        "monitor_visible": monitor_visible,
        "monitor_note": None if monitor_visible else (
            "Combo C is not active, so there is no cancel to monitor. The monitor appears when C fires."
        ),
        "cancel_status": {
            "fridays_complete": wti_potential_week,
            "fridays_required": 4,
            "cancelled": cancelled,
            "cancel_date": cancel.get("cancel_date") or db_cancel.get("cancel_date"),
            "last_check_date": db_cancel.get("last_check_date"),
        },
        "current_wti": {
            "value": wti_var.get("current"),
            "tier": wti_var.get("tier"),
            "cancel_gate_pct": 5.0,
            "leg_passes": (wti_var.get("current") is not None and float(wti_var.get("current") or 100) < 5.0),
        },
        "current_cpi": {
            "tier": cpi_var.get("tier"),
            "latest_print": cpi_print,
            "not_hot": cpi_print.get("not_hot") if cpi_print else None,
            "leg_passes": db_cancel.get("cpi_leg_passed"),
        },
        "probability_model": {
            "model_cancel_prob": cancel.get("model_cancel_prob"),
            "model_wti_leg_prob": cancel.get("model_wti_leg_prob"),
            "model_cpi_leg_prob": cancel.get("model_cpi_leg_prob"),
            "cancel_probability": cancel.get("model_cancel_prob"),
            "probability_status": cancel.get("model_prob_status"),
            "probability_note": cancel.get("model_prob_note"),
            "cpi_conditional_n": cancel.get("model_cpi_conditional_n"),
            "cpi_prints_with_consensus": cancel.get("model_cpi_prints_with_consensus"),
            "wti_leg_probability": cancel.get("model_wti_leg_prob"),
            "cpi_leg_probability": cancel.get("model_cpi_leg_prob"),
            "sigma": cancel.get("model_sigma"),
            "sigma_unit": "annualised_decimal",
            "sigma_display": (
                f"{float(cancel['model_sigma']):.0%}"
                if cancel.get("model_sigma") is not None
                else None
            ),
            "sigma_source": {
                "ovx_implied": "OVX WTI option-implied volatility",
                "realised_60d": "WTI trailing 60-day realised volatility",
                "config_default": "Configuration fallback, not measured",
            }.get(cancel.get("model_sigma_source"), cancel.get("model_sigma_source")),
            "sigma_source_code": cancel.get("model_sigma_source"),
            "sigma_as_of": cancel.get("model_sigma_as_of"),
            "weeks_remaining": cancel.get("model_weeks_remaining"),
            "weeks_banked": cancel.get("model_weeks_banked"),
            "cpi_prints_in_window": cancel.get("model_cpi_prints_in_window"),
            "cpi_sample_size": cancel.get("model_cpi_n_obs"),
            "explanation": (
                "Sigma is annualised WTI volatility used by the probability model; "
                "it is not the cancellation probability."
            ),
        },
        "friday_log": friday_log,
        "upcoming_releases": [r for r in upcoming if r.get("release_type") in ("CPI", "PPI")],
        "ppi_cooling": _safe(data, "ppi_cooling"),
        # Rohit 17 Sep 5a / 15 Oct 2c: the hardcoded "If C cancels -> F becomes dominant
        # (wk 8/26). D+F tension remains." scenario was stale (F expired 2 Oct, D inactive)
        # and is removed rather than recomputed.
        "if_cancelled": None,
    }


def get_combo_f_window() -> dict[str, Any]:
    """Combo F 26-week recovery window tracker."""
    data = _load_runic()
    active = _safe(data, "active_combos", [])
    f_combo = next((c for c in active if c.get("combo") == "F"), None)
    fire_detail = _db_combo_fire_detail("F")

    weeks_elapsed = (
        (f_combo.get("duration_weeks") if f_combo else None)
        or _safe(data, "combo_f_weeks_elapsed")
        or (fire_detail or {}).get("duration_weeks")
        or 0
    )
    from src.macro_intelligence.config import load_config

    total_weeks = int(load_config().get("named_combos", {}).get("F", {}).get("active_weeks", 26))
    progress_pct = min(100.0, round((weeks_elapsed / total_weeks) * 100, 1)) if weeks_elapsed else 0.0

    episode_start = (
        (f_combo.get("episode_start") if f_combo else None)
        or _safe(data, "combo_f_episode_start")
        or (fire_detail or {}).get("episode_start")
        or (fire_detail or {}).get("date")
    )

    expiry = None
    if episode_start:
        try:
            from datetime import timedelta
            fire_dt = datetime.strptime(episode_start, "%Y-%m-%d")
            expiry = (fire_dt + timedelta(weeks=26)).strftime("%Y-%m-%d")
        except Exception:
            pass

    try:
        from src.macro_intelligence.engine.combo_metadata import combo_hit_rate_stats
        hr_stats = combo_hit_rate_stats("F")
    except Exception:
        hr_stats = {}

    active_now = bool(_safe(data, "combo_f_active", False))
    lifecycle_status = _safe(data, "combo_f_status") or (
        "ACTIVE" if active_now else "EXPIRED" if weeks_elapsed > total_weeks else "INACTIVE"
    )
    # Rohit 15 Oct 2c: an expired F showed "WK 28 OF 26" and MTM +0%. The window counter is
    # capped at the window length and the mark is frozen at the expiry close by the nightly job.
    weeks_since_fire = weeks_elapsed
    if lifecycle_status == "EXPIRED":
        weeks_elapsed = min(weeks_elapsed or 0, total_weeks)
        progress_pct = 100.0
    mtm_pct = (f_combo.get("mtm_pct") if f_combo else None)
    if mtm_pct is None:
        mtm_pct = _safe(data, "combo_f_mtm_pct")
    mtm_end_date = _safe(data, "combo_f_mtm_end_date")
    final_txt = (
        f" Final SPX move over the window: {float(mtm_pct):+.1f}% (to {mtm_end_date})."
        if mtm_pct is not None and mtm_end_date
        else ""
    )
    window_message = {
        "ACTIVE": f"Combo F recovery window is active, week {weeks_elapsed} of {total_weeks}.",
        "EXPIRED": (
            f"Combo F window completed on {expiry or 'its 26-week end'}.{final_txt} "
            "It is no longer a fresh tactical tailwind; this is not an automatic portfolio exit."
        ),
        "INACTIVE": "Combo F is inactive.",
        "INVALIDATED": "Combo F was invalidated because SPX moved back below its 50-week average.",
    }.get(lifecycle_status, f"Combo F status: {lifecycle_status}.")

    invalidation_rule = (
        "F stays active for 26 weeks from the reclaim week and is invalidated only by a weekly close "
        "back below the 50-week MA (Rohit 28 May, MR-052). A Combo B fire or CFTC moving above the "
        "50th percentile does not cancel it."
    )
    return {
        "invalidation_rule": invalidation_rule,
        "date": _safe(data, "date"),
        "active": active_now,
        "lifecycle_status": lifecycle_status,
        "window_message": window_message,
        "fire_date": episode_start,
        "expiry_date": expiry,
        "weeks_elapsed": weeks_elapsed,
        "weeks_since_fire": weeks_since_fire,
        "weeks_remaining": max(0, total_weeks - (weeks_elapsed or 0)),
        "total_weeks": total_weeks,
        "progress_pct": progress_pct,
        "mtm_pct": mtm_pct,
        "mtm_end_date": mtm_end_date,
        "hit_rate_primary": hr_stats.get("hit_rate_primary"),
        "avg_return_6m": hr_stats.get("avg_return_primary"),
        # Rohit 15 Oct 2c: static F/D lines removed (they showed regardless of state).
        "cancel_condition": None,
        "d_f_tension": None,
        "analog_details": _db_analog_details("F"),
    }


def get_analog_table(combo_id: str) -> dict[str, Any]:
    """Historical analog fire dates with SPX forward returns for one combo."""
    combo_id = combo_id.upper()
    if combo_id not in "ABCDEFG":
        raise ValueError(f"Invalid combo ID: {combo_id}")

    data = _load_runic()
    static = _COMBO_STATIC.get(combo_id, {})
    analog_details = _db_analog_details(combo_id, limit=10)

    if not analog_details:
        analog_details = _safe(data, "analog_details", [])

    try:
        from src.macro_intelligence.engine.combo_metadata import combo_hit_rate_stats
        hr_stats = combo_hit_rate_stats(combo_id)
    except Exception:
        hr_stats = {}

    if analog_details:
        returns = {
            h: [r.get(f"spx_{h}_pct") for r in analog_details if r.get(f"spx_{h}_pct") is not None]
            for h in ["1m", "3m", "6m", "12m"]
        }
        summary = {
            f"median_{h}": round(sorted(v)[len(v) // 2], 2) if v else None
            for h, v in returns.items()
        }
    else:
        summary = {}

    try:
        from src.macro_intelligence.engine.analogs import analog_table as _analog_table

        engine_table = _analog_table(combo_id, _safe(data, "date"))
    except Exception:
        engine_table = None
    return {
        "combo": combo_id,
        "name": static.get("name"),
        "direction": static.get("direction"),
        # macro_tasks 5d: past episodes of this combo (shared episode rule), leg values on each date,
        # SPX 1M/3M/6M and a summary row; CFTC before 13 Jun 2006 is n/a.
        "analog_table": engine_table,
        "analog_details": analog_details,
        "instance_count": len(analog_details),
        "hit_rate_stats": hr_stats,
        "summary_returns": summary,
    }


def get_similar_conditions() -> dict[str, Any]:
    """Closest past setups across variables, from the nightly JSON (Rohit 29 Oct on 5d).

    Complements the combo analog table: that one lists past fires of the active combo, this one
    lists the past Fridays whose variable percentiles were nearest to today's, combo or not.
    """
    data = _load_runic()
    block = _safe(data, "similar_conditions")
    if not block:
        return {"date": _safe(data, "date"), "available": False, "rows": [], "summary": None,
                "note": "Not computed for this run yet; it is written by the next nightly."}
    return {"date": _safe(data, "date"), "available": True, **block}


def get_proactive_findings(history: int = 10) -> dict[str, Any]:
    """W40 (Rohit 15 Nov): finding cards from the proactive scan (runic.db scan_findings).

    Cards are code-built: headline, episode table, average path vs current path, caveats. ``published``
    marks the themes the cadence rule surfaced in that run (once per 28 days per theme, at most 2 a week).
    """
    from src.macro_intelligence.engine.proactive_scan import latest_findings

    out = latest_findings(limit_history=history)
    if not out.get("available"):
        out["note"] = "No proactive scan stored yet; the next nightly writes one."
    return out


def get_narrative() -> dict[str, Any]:
    """Latest nightly narrative, system recommendation, geo classification."""
    data = _load_runic()
    return {
        "date": _safe(data, "date"),
        "narrative": _safe(data, "narrative"),
        "system_recommendation": _current_system_recommendation(data),
        "brave_fearful_display": _safe(data, "brave_fearful_display"),
        "dominant_signal": _safe(data, "dominant_signal"),
        "dominant_reason": _safe(data, "dominant_reason"),
        "regime": _safe(data, "regime", {}),
        "cftc_status": _safe(data, "cftc_status"),
        # macro_tasks 5g.1: five code-built parts; null until the first nightly after the change.
        "brief_structured": _safe(data, "brief_structured"),
    }


def get_persistence_signals() -> dict[str, Any]:
    """Persistence / slow-grind signals from latest nightly run."""
    data = _load_runic()
    return {
        "date": _safe(data, "date"),
        "persistence_signals": _safe(data, "persistence_signals", []),
        "generic_combo_watch": _safe(data, "generic_combo_watch", []),
        "source_freshness": _safe(data, "source_freshness"),
    }


def get_source_freshness() -> dict[str, Any]:
    """Data source freshness audit from latest nightly run."""
    data = _load_runic()
    return {
        "date": _safe(data, "date"),
        "source_freshness": _safe(data, "source_freshness", {}),
        "cftc_status": _safe(data, "cftc_status"),
        "cftc_data_status": _safe(data, "cftc_data_status"),
        "cftc_release": _safe(data, "cftc_release"),
        "cftc_signal_status": _safe(data, "cftc_signal_status"),
        "pending_cpi_release": _safe(data, "pending_cpi_release", False),
        "variables_dashboard": [
            {
                "variable": v.get("variable"),
                "source_date": v.get("source_date"),
                "lag_days": v.get("lag_days"),
                "expected_source_date": v.get("expected_source_date"),
                "source_note": v.get("source_note"),
                "tier": v.get("tier"),
                "data_status": (v.get("cot_schedule") or {}).get("data_status"),
            }
            for v in _safe(data, "variables_dashboard", [])
            if isinstance(v, dict)
        ],
    }


# ─────────────────────────────────────────────────────────────────────────────
# SSI helpers (read from ssi.db directly)
# ─────────────────────────────────────────────────────────────────────────────

def _ssi_db_conn():
    """Return a sqlite3 connection to ssi.db (row_factory set)."""
    import sqlite3
    from src.config_paths import SSI_DB
    if not SSI_DB.exists():
        raise FileNotFoundError(f"SSI database not found: {SSI_DB}")
    conn = sqlite3.connect(SSI_DB)
    conn.row_factory = sqlite3.Row
    return conn


# Display rounding: 2 decimals for indicators (ratios, betas, oscillators, spreads).
# 4 decimals reserved for currency pairs (none of the SSI legacy inputs are FX).
def _round2(value: Any) -> float | None:
    """Round to 2dp, collapsing negative zero to 0.0.

    ``round(-0.001, 2)`` is ``-0.0``, which serialises to JSON as ``-0.0`` and renders as
    ``-0`` on the page. Sheet row 70 ("DBMF Beta no longer displays '-0'") was closed on a
    front-end fix only; the API was still emitting the sign, so any other consumer of these
    fields kept seeing it. Handled here so every caller gets the same answer.
    """
    if value is None:
        return None
    rounded = round(float(value), 2)
    return 0.0 if rounded == 0 else rounded


def _parse_payload_json(payload_json: str | None) -> dict[str, Any]:
    if not payload_json:
        return {}
    try:
        data = json.loads(payload_json)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _parse_layer2_votes(payload_json: str | None) -> list[dict[str, Any]]:
    """Extract layer2 gate votes from the stored payload_json column."""
    data = _parse_payload_json(payload_json)
    inputs = data.get("inputs", {})
    votes = inputs.get("layer2_gate_votes") or inputs.get("layer2_votes")
    if isinstance(votes, list):
        return votes
    return []


def get_ssi_summary() -> dict[str, Any]:
    """
    Latest SSI snapshot: level, percentile, multiplier, layer2 status,
    and the 4 input values with individual votes.
    """
    conn = _ssi_db_conn()
    try:
        row = conn.execute(
            """SELECT date, ssi_level, ssi_percentile_5y, layer2_status,
                      layer2_confirmed_count, ssi_multiplier,
                      hyg_lqd, dbmf_beta, cnn_fg, vix_ratio, payload_json
               FROM ssi_daily ORDER BY date DESC LIMIT 1"""
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise FileNotFoundError("No SSI data in database yet.")

    votes = _parse_layer2_votes(row["payload_json"])
    vote_map = {v["input"]: v for v in votes}
    payload = _parse_payload_json(row["payload_json"])
    gate_label = payload.get("layer2_gate_label")
    # Info-only rows (CBOE SKEW since Rohit's 19 Oct item 22) are listed but never vote.
    gate_total = len([v for v in votes if not v.get("info_only")]) if votes else 6
    min_confirmed = 2
    layer3_cftc = (payload.get("inputs") or {}).get("layer3_cftc") or {}

    def _vote(key: str) -> dict[str, Any]:
        v = vote_map.get(key, {})
        return {
            "raw": _round2(v.get("raw") if v.get("raw") is not None else row[key] if key in row.keys() else None),
            "vote": v.get("vote"),
            "signal": v.get("signal"),
            "pctile": v.get("pctile"),
            "norm": v.get("norm"),
        }

    gate_inputs: dict[str, dict[str, Any]] = {}
    for v in votes:
        key = v.get("input")
        if not key:
            continue
        gate_inputs[str(key)] = {
            "raw": _round2(v.get("raw")),
            "vote": v.get("vote"),
            "signal": v.get("signal"),
            "pctile": v.get("pctile"),
            "norm": _round2(v.get("norm")) if v.get("norm") is not None else None,
            **({"info_only": True, "reading": v.get("reading")} if v.get("info_only") else {}),
        }

    # The SSI multiplier appears twice on the Runic page with two different values (1.20 in
    # the SSI panels, 1.00 in the ceiling chain) because the ceiling caps the term at 1.0
    # while the position-sizing path uses it raw. Both are correct for their own purpose, so
    # each is now labelled instead of two numbers sharing one name (Rohit 6 Aug).
    ssi_mult_raw = row["ssi_multiplier"]
    ssi_ceiling_term = min(1.0, float(ssi_mult_raw)) if ssi_mult_raw is not None else None

    return {
        "date": row["date"],
        "ssi_level": row["ssi_level"],
        "ssi_percentile_5y": row["ssi_percentile_5y"],
        # Separate daily (Layer 2) / weekly (Layers 1+3) / total (composite) scores. Null on a
        # row stored before they existed.
        "ssi_daily_score": payload.get("ssi_daily_score"),
        "ssi_weekly_score": payload.get("ssi_weekly_score"),
        "ssi_total_score": payload.get("ssi_total_score"),
        "score_definitions": payload.get("score_definitions"),
        "ssi_multiplier": ssi_mult_raw,
        "ssi_multiplier_raw": ssi_mult_raw,
        "ssi_multiplier_label": "SSI size multiplier (uncapped)",
        "ssi_ceiling_term": ssi_ceiling_term,
        "ssi_ceiling_term_label": "SSI ceiling term (capped at 1.00)",
        "ssi_ceiling_term_note": (
            "The equity-ceiling chain caps the SSI term at 1.00, so an SSI above 1.00 never "
            "raises the ceiling. Position sizing uses the uncapped value."
        ),
        "layer2_status": row["layer2_status"],
        "layer2_confirmed_count": row["layer2_confirmed_count"],
        "layer2_required": min_confirmed,
        "layer2_gate_total": gate_total or 6,
        "layer2_gate_label": gate_label,
        "layer2_gate_direction": payload.get("layer2_gate_direction"),
        # Carried through so the Overwatch coverage alert and the Sentiment banner read the
        # same fields the scoring gate acted on, rather than re-deriving them.
        "coverage_ok": payload.get("coverage_ok", True),
        "coverage_unreliable_layers": payload.get("coverage_unreliable_layers") or {},
        "layer3_cftc": layer3_cftc,
        "posture": (
            "RISK_ON" if row["ssi_level"] < -0.6
            else "RISK_OFF" if row["ssi_level"] > 0.85
            else "NEUTRAL"
        ),
        "long_signal_active": row["ssi_level"] < -0.6,
        "short_signal_active": row["ssi_level"] > 0.85,
        "inputs": gate_inputs or {
            "hyg_lqd": _vote("hyg_lqd"),
            "rbsa_cta": {
                **_vote("dbmf_beta"),
                "label": "CTA equity exposure, normalized RBSA",
                "method": "21-day Lasso: DBMF returns ~ SPY + GC=F + CL=F + TLT",
            },
            "cnn_fg": _vote("cnn_fg"),
            "vix_ratio": _vote("vix_ratio"),
        },
    }


def get_ssi_history(
    days: int = 30,
    start: str | None = None,
    end: str | None = None,
) -> dict[str, Any]:
    """
    Daily SSI time series.

    Two mutually compatible ways to select rows:

    - ``days``: the last N rows (default 30). What the charting UI uses.
    - ``start`` / ``end``: an inclusive ISO date range, and then ``days`` is ignored.
      This is the backtest path -- it returns every stored row in the window with no cap,
      because a strategy backtest needs the whole series, not a trailing window.

    Returns each day's level, percentile, multiplier, layer2 status, and 4 inputs.
    """
    use_range = bool(start or end)
    conn = _ssi_db_conn()
    try:
        # The split-score columns arrive with the 5 Nov 2026 schema; an older ssi.db reads NULL.
        have = {c[1] for c in conn.execute("PRAGMA table_info(ssi_daily)").fetchall()}
        score_cols = "".join(
            f", {c}" if c in have else f", NULL AS {c}"
            for c in ("ssi_daily_score", "ssi_weekly_score", "ssi_total_score")
        )
        if use_range:
            clauses: list[str] = []
            params: list[Any] = []
            if start:
                clauses.append("date >= ?")
                params.append(start)
            if end:
                clauses.append("date <= ?")
                params.append(end)
            where = " WHERE " + " AND ".join(clauses) if clauses else ""
            rows = conn.execute(
                f"""SELECT date, ssi_level, ssi_percentile_5y, layer2_status,
                           layer2_confirmed_count, ssi_multiplier,
                           hyg_lqd, dbmf_beta, cnn_fg, vix_ratio{score_cols}
                    FROM ssi_daily{where}
                    ORDER BY date DESC""",
                params,
            ).fetchall()
        else:
            rows = conn.execute(
                f"""SELECT date, ssi_level, ssi_percentile_5y, layer2_status,
                          layer2_confirmed_count, ssi_multiplier,
                          hyg_lqd, dbmf_beta, cnn_fg, vix_ratio{score_cols}
                   FROM ssi_daily
                   ORDER BY date DESC LIMIT ?""",
                (days,),
            ).fetchall()
    finally:
        conn.close()

    series = [
        {
            "date": r["date"],
            "ssi_level": r["ssi_level"],
            "ssi_percentile_5y": r["ssi_percentile_5y"],
            "ssi_daily_score": r["ssi_daily_score"],
            "ssi_weekly_score": r["ssi_weekly_score"],
            "ssi_total_score": r["ssi_total_score"],
            "ssi_multiplier": r["ssi_multiplier"],
            "layer2_status": r["layer2_status"],
            "layer2_confirmed_count": r["layer2_confirmed_count"],
            "inputs": {
                "hyg_lqd":   _round2(r["hyg_lqd"]),
                "rbsa_cta": _round2(r["dbmf_beta"]),
                "cnn_fg":    _round2(r["cnn_fg"]),
                "vix_ratio": _round2(r["vix_ratio"]),
            },
        }
        for r in rows
    ]
    # Return in chronological order for charting
    series.reverse()

    latest = series[-1] if series else {}
    return {
        "days_requested": None if use_range else days,
        "days_available": len(series),
        "start": series[0]["date"] if series else None,
        "end": latest.get("date"),
        "latest_date": latest.get("date"),
        "latest_level": latest.get("ssi_level"),
        "latest_multiplier": latest.get("ssi_multiplier"),
        "series": series,
    }


def get_ssi_multiplier() -> dict[str, Any]:
    """
    Lightweight endpoint — just the current multiplier and sizing signals.
    Suitable for position-sizing checks without loading the full SSI payload.
    """
    conn = _ssi_db_conn()
    try:
        row = conn.execute(
            """SELECT date, ssi_level, ssi_multiplier, layer2_status,
                      layer2_confirmed_count
               FROM ssi_daily ORDER BY date DESC LIMIT 1"""
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise FileNotFoundError("No SSI data in database yet.")

    # Also pull from positioning.json for the signal thresholds
    pos_data: dict[str, Any] = {}
    try:
        from src.macro_intelligence.output.json_writer import read_positioning_data
        pos_data = read_positioning_data() or {}
    except Exception:
        pass

    signals = pos_data.get("signals", {})
    return {
        "date": row["date"],
        "ssi_multiplier": row["ssi_multiplier"],
        "ssi_level": row["ssi_level"],
        "layer2_status": row["layer2_status"],
        "layer2_confirmed_count": row["layer2_confirmed_count"],
        "long_size_mult": signals.get("long", {}).get("size_mult", 1.0),
        "short_size_mult": signals.get("short", {}).get("size_mult", 1.0),
        "long_active": signals.get("long", {}).get("active", False),
        "short_active": signals.get("short", {}).get("active", False),
        "long_entry_threshold": signals.get("long", {}).get("entry_threshold", -0.6),
        "short_entry_threshold": signals.get("short", {}).get("entry_threshold", 0.85),
    }


def trigger_nightly_run(as_of: str | None = None, use_claude: bool = False) -> dict[str, Any]:
    """Trigger the nightly run. use_claude=False by default for API calls (faster, no LLM cost).

    Only a run for today persists to the live snapshot. A backdated ``as_of``
    computes and returns the payload but leaves ``runic_output.json`` and the
    briefing files alone — otherwise one call with an old date replaces the
    data every macro, runic and sizer endpoint serves.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    persist = as_of is None or as_of == today
    try:
        from src.macro_intelligence.jobs.nightly_run import run_nightly
        payload = run_nightly(as_of=as_of, use_claude=use_claude, persist=persist)
        return {
            "status": "completed",
            "date": payload.get("date"),
            "dominant_signal": payload.get("dominant_signal"),
            "active_combos": [c.get("combo") for c in payload.get("active_combos", [])],
            "watch_combos": payload.get("watch_combos", []),
            "output_path": payload.get("output_path"),
            "persisted": persist,
            "persist_skipped_reason": (
                None if persist
                else f"as_of={as_of} is not today ({today}); live snapshot left untouched"
            ),
        }
    except Exception as exc:
        raise RuntimeError(f"Nightly run failed: {exc}") from exc

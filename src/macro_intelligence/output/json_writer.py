"""Write runic_output.json for C++ consumption."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from src.config_paths import SSI_POSITIONING_JSON
from src.macro_intelligence.config import json_output_path
from src.macro_intelligence.data.bls_pull import fetch_ppi_cooling_flag
from src.macro_intelligence.db.connection import get_connection
from src.macro_intelligence.engine.vix_bypass import assert_vix_bypass_consistency


def read_positioning_data() -> dict[str, Any] | None:
    path = os.environ.get("SSI_POSITIONING_JSON") or str(SSI_POSITIONING_JSON)
    if path and Path(path).exists():
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def read_ssi_multiplier() -> float:
    """The SSI size multiplier the SSI card and the Sentiment page show (Layer 2 gate value).

    Until 2026-11-23 this returned ``signals.long.size_mult`` -- the long *leg's* size, which is
    1.00 whenever no long leg is active -- and the Regime Grid then labelled it with the Layer 2
    gate status. The phone audit caught the result: "SSI 1.00x (UNCONFIRMED)" on /macro while the
    SSI card and /sentiment showed 0.80x for the same day. One number, one meaning, every page:
    the gate multiplier ``ssi_multiplier``. Per-leg sizes stay in ``signals.{long,short}``.
    """
    data = read_positioning_data()
    if not data:
        return 1.0
    try:
        return float(data.get("ssi_multiplier", data.get("multiplier", 1.0)))
    except Exception:
        return 1.0


def read_ssi_layer2_status() -> str | None:
    data = read_positioning_data()
    if data:
        return data.get("layer2_status")
    return None


def ssi_confirmed_for_combo_f() -> bool:
    return read_ssi_layer2_status() == "CONFIRMED"


def _combo_c_cancel_state() -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute(
            """SELECT wti_potential_week, active, entry_date, last_check_date, cancel_date
               FROM combo_c_cancel WHERE id=1"""
        ).fetchone()
    if not row:
        return {"wti_potential_week": 0, "active": False, "cancel_date": None}
    return {
        "wti_potential_week": row["wti_potential_week"],
        "active": bool(row["active"]),
        "entry_date": row["entry_date"],
        "last_check_date": row["last_check_date"],
        "cancel_date": row["cancel_date"],
        "cancelled": bool(row["cancel_date"]),
    }


def _pending_cpi_release(as_of: str | None = None) -> bool:
    """
    True when a CPI release is still ahead of us inside the next 7 days.

    This used to scan the **trailing** 7 days (``release_date >= as_of - 7``
    ``AND release_date <= as_of``), so a CPI that had already printed kept the
    flag true for a further week. The briefing renders that flag as "A CPI
    release is pending this week — a hot surprise above +0.2pp would
    re-activate the Combo C inflation leg", which is why the nightly report
    read as a week out of date after the August print landed.

    Two things made it permanent rather than merely late: the window looked
    backwards, and ``bls_pull.try_bls_cpi_pull`` writes an observation row
    stamped ``release_date = today`` on every nightly run, so the trailing
    window always contained at least one row. The window is now strictly
    forward — today's own observation row cannot satisfy it — which keeps the
    flag correct even while that ingestion defect stands.
    """
    from datetime import datetime, timedelta

    as_of = as_of or datetime.now().strftime("%Y-%m-%d")
    week_ahead = (datetime.strptime(as_of, "%Y-%m-%d") + timedelta(days=7)).strftime("%Y-%m-%d")
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS n FROM pending_releases
            WHERE release_type='CPI' AND release_date > ? AND release_date <= ?
            """,
            (as_of, week_ahead),
        ).fetchone()
    return bool(row and row["n"] > 0)


def _cftc_status() -> str | None:
    with get_connection() as conn:
        row = conn.execute("SELECT status FROM cftc_positioning ORDER BY date DESC LIMIT 1").fetchone()
    return row["status"] if row else "PENDING_CFTC_CONFIRM"


def build_historical_analogs_block(combo_id: str | None, limit: int = 5) -> dict[str, Any] | None:
    """Build historical_analogs block for AI Analyst Analog Finder."""
    if not combo_id:
        return None
    combo_id = combo_id.upper()
    try:
        with get_connection() as conn:
            rows = conn.execute(
                # Column is `macro_regime` and only ACTIVE-class rows are fires — the old
                # `macro_regime_json` name raised, so this block never populated.
                """SELECT cf.date, fr.spx_3m, cf.macro_regime
                   FROM combo_fires cf
                   LEFT JOIN forward_returns fr ON cf.combo_id = fr.combo_id
                   WHERE cf.runic_combo = ?
                     AND cf.status IN ('ACTIVE','PARTIAL','CONFIRMED','CONFIRMED_3_OF_3','ESCALATION_ALERT')
                   ORDER BY cf.date DESC LIMIT ?""",
                (combo_id, limit),
            ).fetchall()
    except Exception:
        return None

    if not rows:
        return None

    instances: list[dict[str, Any]] = []
    returns_3m: list[float] = []
    for row in rows:
        spx_3m = row["spx_3m"]
        description = ""
        if row["macro_regime"]:
            try:
                regime = json.loads(row["macro_regime"])
                description = regime.get("label") or regime.get("geo_overlay") or ""
            except Exception:
                description = ""
        date_raw = str(row["date"])
        instances.append({
            "date": date_raw[:7] if len(date_raw) >= 7 else date_raw,
            "description": description or f"Combo {combo_id} historical match",
            "spx_3m": round(float(spx_3m), 2) if spx_3m is not None else None,
        })
        if spx_3m is not None:
            returns_3m.append(float(spx_3m))

    summary: dict[str, Any] = {}
    if returns_3m:
        sorted_r = sorted(returns_3m)
        summary = {
            "median_3m": round(sorted_r[len(sorted_r) // 2], 2),
            "worst": round(min(returns_3m), 2),
            "best": round(max(returns_3m), 2),
            "hit_rate": round(sum(1 for v in returns_3m if v < 0) / len(returns_3m), 2),
        }

    return {"combo": combo_id, "instances": instances, "summary": summary}


def write_runic_json(payload: dict[str, Any], path: Path | None = None) -> Path:
    out = path or json_output_path()
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, suffix=".json.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, default=str)
        os.replace(tmp, out)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return out


def _combo_priority_order() -> list[dict[str, Any]]:
    """Configured dominance order after the low-n demotion rule, most dominant first."""
    try:
        from src.macro_intelligence.engine.dominant import priority_ranking

        return priority_ranking()
    except Exception:
        return []


def build_payload(
    *,
    as_of: str,
    regime: dict[str, str],
    dominant_signal: str | None,
    dominant_reason: str,
    brave_fearful: str,
    active_combos: list[dict[str, Any]],
    watch_combos: list[dict[str, Any]] | list[str],
    persistence_signals: list[dict[str, Any]],
    analog_dates: list[str],
    analog_details: list[dict[str, Any]] | None = None,
    spx_3m_forward_avg: float | None,
    spx_3m_hit_rate: float | None,
    combo_f_active: bool,
    combo_f_weeks_elapsed: int | None,
    narrative: str,
    vix_bypass: bool,
    variables_dashboard: list[dict[str, Any]] | None = None,
    ssi_layer2_status: str | None = None,
    system_recommendation: str | None = None,
    pre_catalyst: dict[str, Any] | None = None,
    post_event_regime: dict[str, Any] | None = None,
) -> dict[str, Any]:
    assert_vix_bypass_consistency(active_combos, vix_bypass)
    pos = read_positioning_data()
    historical_analogs = build_historical_analogs_block(dominant_signal)
    payload = {
        "date": as_of,
        "regime": regime,
        "dominant_signal": dominant_signal,
        "dominant_reason": dominant_reason,
        "brave_fearful": brave_fearful,
        "active_combos": active_combos,
        "watch_combos": watch_combos,
        "persistence_signals": persistence_signals,
        "ssi_multiplier": read_ssi_multiplier(),
        "ssi_layer2_status": ssi_layer2_status or read_ssi_layer2_status(),
        "ssi_layer2_gate_label": pos.get("layer2_gate_label") if pos else None,
        "ssi_positioning_date": pos.get("date") if pos else None,
        "vix_bypass": vix_bypass,
        "analog_dates": analog_dates,
        "analog_details": analog_details or [],
        "spx_3m_forward_avg": spx_3m_forward_avg,
        "spx_3m_hit_rate": spx_3m_hit_rate,
        "combo_f_active": combo_f_active,
        "combo_f_weeks_elapsed": combo_f_weeks_elapsed,
        "narrative": narrative,
        "variables_dashboard": variables_dashboard or [],
        "ppi_cooling": fetch_ppi_cooling_flag(as_of),
        "combo_c_cancel": _combo_c_cancel_state(),
        "cftc_status": _cftc_status(),
        "pending_cpi_release": _pending_cpi_release(as_of),
        "pre_catalyst": pre_catalyst or {},
        "post_event_regime": post_event_regime or {},
        "system_recommendation": system_recommendation,
        # The priority order decides house posture on any day with multiple fires and
        # previously appeared on no tab (Rohit 2026-08-06). Emitted so the page can show it.
        "combo_priority_order": _combo_priority_order(),
    }
    if historical_analogs:
        payload["historical_analogs"] = historical_analogs
    return payload

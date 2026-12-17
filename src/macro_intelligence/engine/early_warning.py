"""A+ Early Warning: a labelled stress flag, not a scored combo (macro_tasks 5c.3).

Rohit 29 Oct: "YOU TEST AND RECOMMEND DUDE! I WOULD IMAGINE WE GO WITH A+ AND GSR BASED. EG GSR
4-week change >= +8% AND HY 4-week widening >= +30bps." The test
(docs/ssi_validation/rohit_29oct_runic/a_plus/README.md, 48 cells, Oct 2000 to Oct 2026) found no
bearish edge in any cell: after his rule's 19 matured episodes SPX was lower 3 months later 21% of
the time against 31% on all Fridays. Drawdowns inside 3 months were deeper (-6.1% vs -5.3%). So
it ships as his rule, flag only: "stress confirmed, expect a rougher ride", never a short call,
never in dominant ranking or sizing.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.macro_intelligence.config import load_config
from src.macro_intelligence.db.connection import get_connection
from src.macro_intelligence.engine.combo_detector import _hy_4wk_change_bps

DEFAULTS = {"gsr_4wk_min": 8.0, "hy_widen_4wk_bps": 30.0}
LOOKBACK_DAYS = 120


def _cfg() -> dict[str, Any]:
    return {**DEFAULTS, **(load_config().get("early_warnings", {}).get("A_PLUS") or {})}


def _gsr_4wk(as_of: str) -> float | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT raw_value FROM daily_readings WHERE var_id='GSR' AND date <= ? "
            "AND raw_value IS NOT NULL ORDER BY date DESC LIMIT 1",
            (as_of,),
        ).fetchone()
    return float(row["raw_value"]) if row else None


def _legs(as_of: str, cfg: dict[str, Any]) -> tuple[float | None, float | None, bool]:
    gsr = _gsr_4wk(as_of)
    hy = _hy_4wk_change_bps(as_of, "A_PLUS")
    on = (
        gsr is not None and hy is not None
        and gsr >= float(cfg["gsr_4wk_min"]) and hy >= float(cfg["hy_widen_4wk_bps"])
    )
    return gsr, hy, on


EPISODE_GAP_DAYS = 28  # same 4-week rule as combo episodes (engine/episodes.py)


def _active_since(as_of: str, cfg: dict[str, Any]) -> str | None:
    """First on-date of the current episode: on-dates closer than 4 weeks join one episode."""
    start = (pd.Timestamp(as_of) - pd.Timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    with get_connection() as conn:
        dates = [
            r["date"]
            for r in conn.execute(
                "SELECT DISTINCT date FROM daily_readings WHERE var_id='GSR' AND date BETWEEN ? AND ? "
                "ORDER BY date DESC",
                (start, as_of),
            ).fetchall()
        ]
    since = None
    for d in dates:
        if _legs(d, cfg)[2]:
            since = d
        elif since and (pd.Timestamp(since) - pd.Timestamp(d)).days >= EPISODE_GAP_DAYS:
            break
    return since


def a_plus_status(as_of: str) -> dict[str, Any]:
    cfg = _cfg()
    gsr, hy, on = _legs(as_of, cfg)
    evidence = cfg.get("evidence") or {}
    legs = [
        {
            "leg": "GSR 4-week change",
            "value": None if gsr is None else round(gsr, 2),
            "gate": f">= +{cfg['gsr_4wk_min']:g}%",
            "met": gsr is not None and gsr >= float(cfg["gsr_4wk_min"]),
            "unit": "%",
        },
        {
            "leg": "HY 4-week widening",
            "value": None if hy is None else round(hy, 1),
            "gate": f">= +{cfg['hy_widen_4wk_bps']:g}bps",
            "met": hy is not None and hy >= float(cfg["hy_widen_4wk_bps"]),
            "unit": "bps",
        },
    ]
    return {
        "id": "A+",
        "name": "Early Warning (GSR + HY)",
        "status": "ACTIVE" if on else "INACTIVE",
        "is_active": on,
        "active_since": _active_since(as_of, cfg) if on else None,
        "legs": legs,
        "legs_met": sum(1 for leg in legs if leg["met"]),
        "legs_required": 2,
        "publication_status": "FLAG ONLY",
        "meaning": cfg.get(
            "meaning",
            "Stress confirmed in credit and in gold over silver: expect a rougher ride. Not a short "
            "signal: history shows no bearish edge after past fires.",
        ),
        "evidence": evidence,
        "affects_dominant": False,
    }

"""Friday EOD job: pull all variables, run combos, persistence, forward returns."""

from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from src.macro_intelligence.data.pull_all import pull_all_series
from src.macro_intelligence.db.connection import init_db
from src.macro_intelligence.engine.combo_detector import detect_all_combos, replace_detector_fires
from src.macro_intelligence.engine.forward_returns import backfill_forward_returns, fill_matured_returns
from src.macro_intelligence.engine.combo_c_cancel import run_combo_c_cancel_check
from src.macro_intelligence.engine.persistence import run_persistence_scan
from src.macro_intelligence.data.pull_all import get_readings_as_of
from src.macro_intelligence.data.yahoo_pull import session_settled
from src.macro_intelligence.analysis.regime_experiments.shadow_backfill import (
    update_regime_v2_to_date,
)

logger = logging.getLogger(__name__)
_ET = ZoneInfo("America/New_York")


def run_friday_pull(as_of: str | None = None, now: datetime | None = None) -> dict:
    """Weekly combo record, written only from settled closes.

    Until 18 Dec 2026 the cron ran at 17:30 UTC (12:30 PM New York), so each Friday's combo_fires row
    was decided on mid-session prices, or on Thursday's close after the 24 Nov unfinished-bar fix:
    11 Dec stored a B WATCH from Thursday's VIX 26.23 although Friday closed at 23.25. A run before
    the close now writes nothing, and a re-run replaces that date's rows instead of adding a second
    set (Rohit 11 Dec point 15).
    """
    as_of = as_of or datetime.now(_ET).strftime("%Y-%m-%d")
    if not session_settled(as_of, now):
        logger.error("Friday pull for %s skipped: the US session has not settled; nothing written", as_of)
        return {"date": as_of, "status": "SKIPPED_SESSION_NOT_SETTLED", "combo_fires": 0}
    init_db()
    readings = pull_all_series(as_of)
    persistence = run_persistence_scan(as_of)
    replace_detector_fires(as_of)
    combos = detect_all_combos(as_of, persist=True)
    filled = fill_matured_returns(as_of)
    backfilled = backfill_forward_returns()
    r = get_readings_as_of(as_of)
    wti = r.get("WTI", {}).get("raw_value")
    c_active = any(c.runic_combo == "C" and c.status == "ACTIVE" for c in combos)
    cancel = run_combo_c_cancel_check(as_of, wti, c_active)

    # macro_regime_log_v2 backs GET /macro/regime/history, the feed Ahil's backtest reads. It
    # had no scheduled writer -- only the manual experiment entrypoint run_all.py -- so it
    # froze at 2026-06-05 while the endpoint kept serving it as current. The table is
    # Friday-evaluated, so this job is where it belongs (2026-08-18).
    regime_rows = update_regime_v2_to_date(as_of)

    return {
        "date": as_of,
        "readings_count": len(readings),
        "persistence_count": len(persistence),
        "combo_fires": len(combos),
        "returns_updated": filled + backfilled,
        "combo_c_cancel": cancel,
        "regime_v2_rows": regime_rows,
    }

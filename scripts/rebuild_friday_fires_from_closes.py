#!/usr/bin/env python3
"""Rebuild the Friday ``combo_fires`` rows that the 12:30-13:30 ET Friday job decided before the close.

Rohit 11 Dec 2026 point 15. The stored ``daily_readings`` for those Fridays are already official
closes (``backfill_runic_yahoo_closes.py``), so each date is re-detected from them under the current
rules. Only rows whose legs read a same-day market price are replaced (B, D, D_CONF, F, G1, G2 and the
unnamed pairs). A, C and E use FRED / COT / CAPE inputs that a mid-session run does not change, so
their rows stay exactly as stored. ``emission_vectors`` (a copy of the stored percentiles) is then
re-synced from ``daily_readings``.

Dry run by default. ``--apply`` first copies runic.db with the SQLite backup API.

    .venv/bin/python scripts/rebuild_friday_fires_from_closes.py --start 2026-06-12 --end 2026-12-11 [--apply]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PRICE_COMBOS = {"B", "D", "D_CONF", "F", "G", "G1", "G2", None}
_PRICED = ("(runic_combo IS NULL OR runic_combo IN ('B','D','D_CONF','F','G','G1','G2')) "
           "AND COALESCE(macro_regime,'') NOT LIKE '%documented_analog%'")


def _rows(conn: sqlite3.Connection, day: str) -> list[str]:
    out = []
    for r in conn.execute(
        f"SELECT runic_combo, status, var1_id, var2_id, var3_id, macro_regime FROM combo_fires WHERE date=? AND {_PRICED}", (day,)
    ):
        legs = (json.loads(r[5]) if r[5] else {}).get("confirmed_legs") or []
        out.append(f"{r[0]}:{r[1]}:{'+'.join(legs)}" if r[0] else "pair:" + "+".join(sorted(x for x in r[2:5] if x)))
    return sorted(out)


def rebuild(db: Path, days: list[str]) -> list[dict]:
    os.environ["MACRO_INTEL_DB"] = str(db)
    from src.macro_intelligence.db.connection import get_connection
    from src.macro_intelligence.engine import combo_detector as cd
    from src.macro_intelligence.engine.forward_returns import backfill_forward_returns

    report = []
    for day in days:
        with get_connection() as conn:
            before = _rows(conn, day)
            conn.execute(f"DELETE FROM forward_returns WHERE combo_id IN (SELECT combo_id FROM combo_fires WHERE date=? AND {_PRICED})", (day,))
            conn.execute(f"DELETE FROM combo_fires WHERE date=? AND {_PRICED}", (day,))
        fires = cd.detect_all_combos(day, persist=False)
        cd._persist_fires([f for f in fires if f.runic_combo in PRICE_COMBOS])
        with get_connection() as conn:
            report.append({"date": day, "before": before, "after": _rows(conn, day)})
    backfill_forward_returns(log_every=0)
    with get_connection() as conn:
        report.append({"emission_vectors_resynced": conn.execute(
            """UPDATE emission_vectors SET
                 unconditional_pctile=(SELECT unconditional_pctile FROM daily_readings d WHERE d.date=emission_vectors.date AND d.var_id=emission_vectors.var_id),
                 regime_pctile=(SELECT regime_pctile FROM daily_readings d WHERE d.date=emission_vectors.date AND d.var_id=emission_vectors.var_id),
                 fallback_used=(SELECT CASE WHEN d.regime_pctile IS NULL AND d.unconditional_pctile IS NOT NULL THEN 1 ELSE 0 END
                                FROM daily_readings d WHERE d.date=emission_vectors.date AND d.var_id=emission_vectors.var_id)
               WHERE EXISTS (SELECT 1 FROM daily_readings d WHERE d.date=emission_vectors.date AND d.var_id=emission_vectors.var_id
                 AND ABS(COALESCE(d.unconditional_pctile,-1)-COALESCE(emission_vectors.unconditional_pctile,-1))>0.0001)""").rowcount})
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--start", default="2026-06-12")
    ap.add_argument("--end", required=True)
    ap.add_argument("--db", default=None)
    ap.add_argument("--apply", action="store_true", help="back up the db, then write")
    a = ap.parse_args()
    from src.macro_intelligence.config import db_path

    db = Path(a.db or db_path()).resolve()
    if "/uiv2/prod/" in str(db):
        sys.exit(f"refusing to touch the prod tree: {db}")
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as c:
        days = [r[0] for r in c.execute(
            "SELECT DISTINCT date FROM combo_fires WHERE date BETWEEN ? AND ? AND strftime('%w', date)='5' ORDER BY date", (a.start, a.end))]
    if a.apply:
        bak = db.with_name(f"{db.stem}.bak-{datetime.now():%Y%m%d_%H%M%S}-friday-fires{db.suffix}")
        with sqlite3.connect(db) as src, sqlite3.connect(bak) as dst:
            src.backup(dst)
        print("backup:", bak)
        target, tmp = db, None
    else:
        tmp = tempfile.mkdtemp()
        target = Path(tmp) / "runic.db"
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as src, sqlite3.connect(target) as dst:
            src.backup(dst)
    for r in rebuild(target, days):
        if "date" not in r:
            print(r)
            continue
        b, n = Counter(r["before"]), Counter(r["after"])
        print(r["date"], "rows", len(r["before"]), "->", len(r["after"]), "| removed", sorted((b - n).elements()), "| added", sorted((n - b).elements()))
    if tmp:
        shutil.rmtree(tmp)
        print("dry run: nothing written to", db)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

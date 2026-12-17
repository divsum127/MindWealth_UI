#!/usr/bin/env python3
"""Replace stored Combo F history with the reclaim-rule episodes (macro_tasks 5e, MR-052).

The stored F rows (679 weekly rows, the source of the published 79.6%) matched neither the old level
test nor Rohit's reclaim rule. This rebuilds them with exactly the live detector's rule:
entry = the week SPX closes back above its 50WMA after a weekly close below it, weekly gain >= +3%,
CFTC <= 50th pctile (stored ``unconditional_pctile``); then one row per Friday while SPX stays above
the 50WMA, up to 26 weeks. Invalidation (MR-052): only a weekly close back below the 50WMA.

Dry run by default. ``--apply`` backs up runic.db, deletes F rows and their forward_returns, inserts
the new rows and computes their forward returns. Other combos are not touched.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from combo_f_reclaim_rule_compare import simulate  # noqa: E402

from src.macro_intelligence.data.yahoo_pull import fetch_yahoo_close, spx_with_50wma  # noqa: E402
from src.macro_intelligence.engine.combo_detector import _duration_bucket  # noqa: E402
from src.macro_intelligence.engine.forward_returns import _nyse_sessions, compute_forward_returns_for_combo  # noqa: E402

DB = ROOT / "macro_intelligence" / "data" / "runic.db"
RULE_TAG = "reclaim_v2_2026-10-25"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--add-missing", nargs=2, metavar=("START", "END"),
                    help="only insert rule rows missing between two dates; delete nothing (Rohit 11 Dec "
                         "point 10: the 17 Jul 2009 episode, a backfill gap)")
    args = ap.parse_args()
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cftc = pd.read_sql("SELECT date, unconditional_pctile p FROM daily_readings WHERE var_id='CFTC' ORDER BY date",
                       con, parse_dates=["date"]).set_index("date")["p"]
    spx_w = spx_with_50wma()
    fires = simulate(spx_w, cftc, "new")
    starts, rows = [], []
    for t in fires:
        if not starts or (t - starts[-1]).days >= 26 * 7 or (rows and (t - rows[-1]["date"]).days > 10):
            starts.append(t)
        start = starts[-1]
        rows.append({"date": t, "start": start, "week": int((t - start).days / 7) + 1})
    old = con.execute("SELECT COUNT(*) n, MIN(date) a, MAX(date) b FROM combo_fires WHERE runic_combo='F'").fetchone()
    print(f"stored F rows: {old['n']} ({old['a']} -> {old['b']})")
    print(f"reclaim-rule F rows: {len(rows)} in {len(starts)} episodes: {[s.date().isoformat() for s in starts]}")
    if args.add_missing:
        a, b = args.add_missing
        have = {x[0] for x in con.execute("SELECT date FROM combo_fires WHERE runic_combo='F'")}
        rows = [x for x in rows if a <= x["date"].strftime("%Y-%m-%d") <= b and x["date"].strftime("%Y-%m-%d") not in have]
        print("rows to add:", [(x["date"].date().isoformat(), x["week"]) for x in rows])
    if not args.apply:
        print("DRY RUN - nothing written.")
        return
    backup = DB.with_suffix(f".pre_f_reclaim_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
    shutil.copy2(DB, backup)
    print("backup:", backup)
    regime_by_date = {}
    for r in con.execute("SELECT date, macro_regime FROM combo_fires WHERE macro_regime IS NOT NULL"):
        regime_by_date.setdefault(r["date"], r["macro_regime"])
    spx = fetch_yahoo_close("^GSPC", "1990-01-01")
    sessions = _nyse_sessions()
    with con:
        ids = []
        if not args.add_missing:
            ids = [r[0] for r in con.execute("SELECT combo_id FROM combo_fires WHERE runic_combo='F'")]
            con.executemany("DELETE FROM forward_returns WHERE combo_id=?", [(i,) for i in ids])
            con.execute("DELETE FROM combo_fires WHERE runic_combo='F'")
        for r in rows:
            d = r["date"].strftime("%Y-%m-%d")
            try:
                regime = json.loads(regime_by_date.get(d) or "{}")
            except ValueError:
                regime = {}
            regime.update({"episode_start": r["start"].strftime("%Y-%m-%d"), "rule": RULE_TAG})
            cur = con.execute(
                """INSERT INTO combo_fires (date, var1_id, var2_id, var1_direction, runic_combo, status,
                   duration_weeks, duration_bucket, gate_flag, macro_regime)
                   VALUES (?, 'SPX', 'CFTC', 'UP', 'F', 'ACTIVE', ?, ?, 'SIGNAL', ?)""",
                (d, r["week"], _duration_bucket(r["week"]).value, json.dumps(regime)),
            )
            rets = compute_forward_returns_for_combo(cur.lastrowid, d, spx, sessions=sessions)
            con.execute(
                """INSERT INTO forward_returns (combo_id, spx_1w, spx_2w, spx_1m, spx_3m, spx_6m, spx_9m, spx_12m)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (cur.lastrowid, *(rets.get(k) for k in ("spx_1w", "spx_2w", "spx_1m", "spx_3m", "spx_6m", "spx_9m", "spx_12m"))),
            )
    print(f"replaced: deleted {len(ids)} F rows, inserted {len(rows)}")


if __name__ == "__main__":
    main()

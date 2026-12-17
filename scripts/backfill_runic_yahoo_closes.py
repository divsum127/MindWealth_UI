#!/usr/bin/env python3
"""Rewrite Runic VIX / VXTS / GSR daily_readings rows that hold an intraday or stale value.

Before the 24 Nov 2026 unfinished-bar fix the nightly ran at 13:00 ET and stored today's live
Yahoo bar as the close; 27 Nov (half day) kept the 25 Nov VXTS and a Thanksgiving holiday VIX bar.
Each row for run date D is recomputed the way the fixed nightly (16:30 ET) stores it: the settled
close of session D, or of the last session before D on a weekend / holiday. Percentile, tier,
direction and meta are recomputed by the same ``_reading_for_var`` the nightly uses.

Dry run by default: prints and writes a CSV of old -> new. ``--apply`` first copies runic.db with
the SQLite backup API, then upserts only the rows that changed.

    .venv/bin/python scripts/backfill_runic_yahoo_closes.py --start 2026-07-01 --end 2026-11-27
    .venv/bin/python scripts/backfill_runic_yahoo_closes.py --start 2026-07-01 --end 2026-11-27 --apply
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_intelligence.config import db_path, load_config  # noqa: E402
from src.macro_intelligence.data import pull_all  # noqa: E402
from src.macro_intelligence.data.yahoo_pull import (  # noqa: E402
    calendar_pct_change,
    fetch_yahoo_close,
    gsr_ratio,
    vix_term_structure,
)

VARS = ("VIX", "VXTS", "GSR")
VALUE_TOL = {"VIX": 0.005, "VXTS": 0.0005, "GSR": 0.01}


def _load_series() -> dict:
    # Run after today's settle (or pass --end before today) so no live bar is in the series.
    return {
        "VIX": fetch_yahoo_close("^VIX", "1990-01-01"),
        "VXTS": vix_term_structure("2007-01-01"),
        "GSR": calendar_pct_change(gsr_ratio("1990-01-01"), 28),
    }


def _fed_cycle(as_of: str, cache: dict) -> str | None:
    if as_of not in cache:
        from src.macro_intelligence.engine.regime_rules import build_python_regime

        cache[as_of] = build_python_regime(as_of).get("fed_cycle")
    return cache[as_of]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--vars", default=",".join(VARS))
    ap.add_argument("--db", default=None, help="runic.db path (default: config db_path)")
    ap.add_argument("--out", default=None, help="CSV of old -> new (default: next to the db)")
    ap.add_argument("--apply", action="store_true", help="back up the db, then write changed rows")
    args = ap.parse_args()

    db = Path(args.db) if args.db else db_path()
    if "/uiv2/prod/" in str(db.resolve()):
        sys.exit(f"refusing to touch the prod tree: {db}")
    wanted = [v.strip().upper() for v in args.vars.split(",") if v.strip()]
    cfg_by_id = {v["id"]: v for v in load_config()["variables"]}
    series = _load_series()

    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        f"SELECT * FROM daily_readings WHERE date BETWEEN ? AND ? AND var_id IN ({','.join('?' * len(wanted))})"
        " ORDER BY date, var_id",
        (args.start, args.end, *wanted),
    ).fetchall()

    fed_cache: dict = {}
    changes: list[tuple[dict, dict]] = []
    for old in rows:
        vid, d = old["var_id"], old["date"]
        new = pull_all._reading_for_var(vid, cfg_by_id[vid], series, d, _fed_cycle(d, fed_cache))
        if not new:
            continue
        same_val = old["raw_value"] is not None and abs(old["raw_value"] - new["raw_value"]) <= VALUE_TOL[vid]
        if same_val and old["signal_tier"] == new["signal_tier"] and old["direction"] == new["direction"]:
            continue
        changes.append((dict(old), new))

    out = Path(args.out) if args.out else db.with_name(f"yahoo_backfill_{datetime.now():%Y%m%d_%H%M}.csv")
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "var_id", "old_value", "new_value", "source_date", "old_tier", "new_tier",
                    "old_dir", "new_dir", "old_pctile", "new_pctile"])
        for old, new in changes:
            src = json.loads(new["meta_json"]).get("source_date")
            w.writerow([old["date"], old["var_id"], old["raw_value"], new["raw_value"], src,
                        old["signal_tier"], new["signal_tier"], old["direction"], new["direction"],
                        old["pctile_rank_3yr"], new["pctile_rank_3yr"]])
    tier_flips = sum(1 for o, n in changes if o["signal_tier"] != n["signal_tier"])
    print(f"{len(rows)} rows checked, {len(changes)} differ ({tier_flips} tier changes) -> {out}")

    if not args.apply:
        print("dry run: nothing written (pass --apply after review)")
        return 0
    backup = db.with_name(f"{db.stem}.bak-{datetime.now():%Y%m%d_%H%M%S}-yahoo-backfill{db.suffix}")
    with sqlite3.connect(backup) as dst:
        con.backup(dst)
    print(f"backup: {backup}")
    with con:
        con.executemany(
            "UPDATE daily_readings SET raw_value=?, pctile_rank_3yr=?, unconditional_pctile=?,"
            " regime_pctile=?, signal_tier=?, direction=?, meta_json=? WHERE date=? AND var_id=?",
            [
                (n["raw_value"], n["pctile_rank_3yr"], n.get("unconditional_pctile"), n.get("regime_pctile"),
                 n["signal_tier"], n["direction"], n["meta_json"], n["date"], n["var_id"])
                for _, n in changes
            ],
        )
    con.close()
    print(f"applied {len(changes)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

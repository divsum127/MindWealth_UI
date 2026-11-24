#!/usr/bin/env python3
"""Back-fill the stored Runic CFTC history (runic.db) from 2006-06-13 (macro_tasks 1g.2).

The Aug 2026 rebuild (``rebuild_cftc_stored_history.py``) re-united existing rows but never added the
2006-2010 weeks, so ``daily_readings.CFTC`` / ``cftc_positioning`` still began 2010-06-18 while the
live pull, the CSV export and the CONFIG all say 2006. This adds the missing weeks from the same
restated E-mini-equivalent series the rebuild used (``fetch_cftc_fast_money_net`` / asset manager).

Row convention (checked against the existing rows before writing): the stored row for a Tuesday
position date T is dated the Friday after it, T + 3 days (2010-06-15 print -> 2010-06-18 row).

No partial-window ranks (Rohit 24 Aug / 15 Oct 1g): ``pctile_rank_3yr`` and ``unconditional_pctile``
are left NULL until the 156-week window is full (first full window 2009-06-02), exactly like the
rebuild. Existing rows are never touched (INSERT OR IGNORE). ``emission_vectors`` is not extended:
every variable there starts 2010-01, by design of that table.

    python scripts/backfill_runic_cftc_2006.py              # dry run, prints the plan
    python scripts/backfill_runic_cftc_2006.py --apply      # timestamped backup, then writes
"""

from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from rebuild_cftc_stored_history import build_reference  # noqa: E402

from src.macro_intelligence.config import load_config  # noqa: E402
from src.macro_intelligence.engine.percentiles import evaluate_variable_tier  # noqa: E402


def plan(db: Path) -> tuple[pd.DataFrame, dict]:
    ref = build_reference()
    ref = ref.copy()
    ref["row_date"] = ref.index + pd.Timedelta(days=3)
    con = sqlite3.connect(db)
    stored = pd.read_sql("SELECT date, raw_value, pctile_rank_3yr FROM daily_readings WHERE var_id='CFTC'", con,
                         parse_dates=["date"]).set_index("date")
    first_stored = stored.index.min()
    # Convention check against rows that already exist.
    chk = ref.set_index("row_date").join(stored, how="inner")
    ok_raw = int(((chk["fm"] - chk["raw_value"]).abs() <= 1).sum())
    new = ref[ref["row_date"] < first_stored].copy()
    stats = {
        "first_stored": first_stored.date(), "stored_rows": len(stored),
        "convention_rows_compared": len(chk), "convention_raw_matches": ok_raw,
        "new_rows": len(new), "new_first": new["row_date"].min().date(), "new_last": new["row_date"].max().date(),
        "new_with_pctile": int(new["fm_p"].notna().sum()),
    }
    return new, stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=ROOT / "macro_intelligence" / "data" / "runic.db")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    new, stats = plan(args.db)
    for k, v in stats.items():
        print(f"{k}: {v}")
    gaps = new["row_date"].diff().dt.days.dropna()
    print(f"max gap between new rows (days): {int(gaps.max()) if len(gaps) else 0}")
    if not args.apply:
        print("DRY RUN - nothing written.")
        return
    backup = args.db.with_suffix(f".pre_cftc_backfill2006_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
    shutil.copy2(args.db, backup)
    print("backup:", backup)
    cfg = next(v for v in load_config()["variables"] if v["id"] == "CFTC")
    con = sqlite3.connect(args.db)
    n_daily = n_pos = 0
    with con:
        for _, r in new.iterrows():
            d = r["row_date"].strftime("%Y-%m-%d")
            p = None if pd.isna(r["fm_p"]) else float(r["fm_p"])
            u = None if (p is None or pd.isna(r["fm_uncond"])) else float(r["fm_uncond"])
            tier, direction = evaluate_variable_tier("CFTC", cfg, float(r["fm"]), p)
            c1 = con.execute(
                "INSERT OR IGNORE INTO daily_readings (date, var_id, raw_value, pctile_rank_3yr, signal_tier, direction, "
                "meta_json, unconditional_pctile, regime_pctile) VALUES (?, 'CFTC', ?, ?, ?, ?, '{}', ?, ?)",
                (d, float(r["fm"]), p, tier.value, direction, u, u),
            )
            c2 = con.execute(
                "INSERT OR IGNORE INTO cftc_positioning (date, fm_net, rm_net, fm_pctile, rm_pctile, status) "
                "VALUES (?, ?, ?, ?, ?, 'CONFIRMED')",
                (d, float(r["fm"]), None if pd.isna(r["rm"]) else float(r["rm"]), p,
                 None if pd.isna(r["rm_p"]) else float(r["rm_p"])),
            )
            n_daily += c1.rowcount
            n_pos += c2.rowcount
    print(f"inserted daily_readings: {n_daily}, cftc_positioning: {n_pos}")


if __name__ == "__main__":
    main()

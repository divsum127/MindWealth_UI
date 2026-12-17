#!/usr/bin/env python3
"""Re-rank stored CFTC history on net / open interest (Rohit 29 Oct, macro_tasks 1d).

Rohit's decision: "3Y RATIO PERCENTILE DECIDES THINGS, FULL HISTORY RATIO PERCENTILE SHOWN FOR
CONTEXT". The live pull now ranks Lev Money net / OI over a rolling 3 years. Rows already in
``daily_readings`` (CFTC) and ``cftc_positioning`` were ranked on raw net, so every stored decision
would disagree with today's. This re-ranks each stored date point in time (only data up to that
date), recomputes the tier, and records the ratio, its full-history rank and the old raw-net rank in
``meta_json``.

Combo fires are stored decisions; re-derive them afterwards with
``scripts/replay_cftc_combo_fires.py``.

Default is a dry run that prints the diff and writes nothing.

    python scripts/rebuild_cftc_netoi_pctiles.py --db macro_intelligence/data/runic.db
    python scripts/rebuild_cftc_netoi_pctiles.py --db ... --apply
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

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_intelligence.config import load_config  # noqa: E402
from src.macro_intelligence.data.cftc_pull import _rolling_pctile, fetch_cftc_net_oi  # noqa: E402
from src.macro_intelligence.engine.percentiles import (  # noqa: E402
    compute_unconditional_pctile,
    evaluate_variable_tier,
)


def _ratio_on_or_before(ratio: pd.Series, ts: pd.Timestamp) -> pd.Series:
    return ratio.loc[:ts].dropna()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default="macro_intelligence/data/runic.db")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    var_cfg = next(v for v in cfg["variables"] if v["id"] == "CFTC")
    full_cfg = {**var_cfg, "pctile_window": "full"}
    warmup = int(cfg.get("cftc", {}).get("full_history_warmup_weeks", 52))
    weeks = int(cfg.get("cftc", {}).get("pctile_window_weeks", 156))

    fm_ratio = fetch_cftc_net_oi()
    rm_ratio = fetch_cftc_net_oi(asset_manager=True)
    if fm_ratio.empty:
        print("no net/OI series (CFTC cache missing?) — nothing done")
        return 1

    conn = sqlite3.connect(args.db)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT date, raw_value, unconditional_pctile, signal_tier, meta_json FROM daily_readings "
        "WHERE var_id='CFTC' ORDER BY date"
    ).fetchall()

    updates = []
    tier_flips = 0
    moved_10 = 0
    for r in rows:
        ts = pd.Timestamp(r["date"])
        hist = _ratio_on_or_before(fm_ratio, ts)
        if hist.empty:
            continue
        pct_3y = compute_unconditional_pctile(fm_ratio, var_cfg, ts)
        if pct_3y is None:
            continue
        full = compute_unconditional_pctile(fm_ratio, full_cfg, ts) if len(hist) >= warmup else None
        tier, direction = evaluate_variable_tier("CFTC", var_cfg, r["raw_value"], pct_3y, meta={})
        tier = tier.value if hasattr(tier, "value") else tier
        try:
            meta = json.loads(r["meta_json"] or "{}")
        except (TypeError, json.JSONDecodeError):
            meta = {}
        meta.update(
            {
                "pctile_series": "leveraged_money_net_over_open_interest",
                "net_oi": float(hist.iloc[-1]),
                "net_oi_pctile_3y": pct_3y,
                "net_oi_pctile_full": full,
                "raw_net_pctile_3y": r["unconditional_pctile"],
            }
        )
        old = r["unconditional_pctile"]
        if old is not None and abs(float(old) - pct_3y) > 10:
            moved_10 += 1
        if tier != r["signal_tier"]:
            tier_flips += 1
        updates.append((pct_3y, pct_3y, tier, direction, json.dumps(meta), r["date"]))

    pos_rows = conn.execute("SELECT date FROM cftc_positioning ORDER BY date").fetchall()
    pos_updates = []
    for r in pos_rows:
        ts = pd.Timestamp(r["date"])
        fm_p = _rolling_pctile(fm_ratio, ts, weeks)
        rm_p = _rolling_pctile(rm_ratio, ts, weeks) if not rm_ratio.empty else None
        if fm_p is not None:
            pos_updates.append((fm_p, rm_p, r["date"]))

    print(f"daily_readings CFTC rows: {len(rows)}, re-ranked: {len(updates)}")
    print(f"  moved more than 10 pctile points: {moved_10}; tier changed: {tier_flips}")
    print(f"cftc_positioning rows re-ranked: {len(pos_updates)} of {len(pos_rows)}")
    if not args.apply:
        print("dry run — pass --apply to write")
        return 0

    backup = Path(args.db).with_name(
        f"runic.pre_cftc_netoi_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    )
    shutil.copy2(args.db, backup)
    print(f"backup: {backup}")
    with conn:
        conn.executemany(
            "UPDATE daily_readings SET unconditional_pctile=?, pctile_rank_3yr=?, signal_tier=?, "
            "direction=?, meta_json=? WHERE var_id='CFTC' AND date=?",
            updates,
        )
        conn.executemany(
            "UPDATE cftc_positioning SET fm_pctile=?, rm_pctile=? WHERE date=?", pos_updates
        )
    print("applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

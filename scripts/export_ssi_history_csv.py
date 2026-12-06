#!/usr/bin/env python3
"""Export the daily SSI series from ssi.db to CSV, for an offline consumer.

Written for the Ahil SBI-vs-SSI handoff. The API is the better route for a live
integration, but a CSV needs no key, no network and no uptime, so it is the
right artifact to attach to a mail.

The export deliberately carries `coverage_ok` and `layer_count` alongside the
score. A consumer that cannot see when the score was computed on a partial layer
set will read a thin number as a confident one.

Usage::

    .venv/bin/python scripts/export_ssi_history_csv.py
    .venv/bin/python scripts/export_ssi_history_csv.py --out /tmp/ssi.csv --start 2015-01-01
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DB = REPO_ROOT / "macro_intelligence" / "data" / "ssi" / "ssi.db"

COLUMNS = [
    "date", "ssi_level", "ssi_percentile_5y", "ssi_multiplier",
    "layer2_status", "layer2_confirmed_count",
    "hyg_lqd", "dbmf_beta", "cnn_fg", "vix_ratio",
    "coverage_ok", "layers_scored",
    # Separate variables (5 Nov 2026): daily = Layer 2, weekly = Layers 1+3, total = composite.
    "ssi_daily_score", "ssi_weekly_score", "ssi_total_score",
]


def _payload_flags(raw: str | None) -> tuple[str, str]:
    """coverage_ok and how many layers actually scored, from the stored payload."""
    if not raw:
        return "", ""
    try:
        p = json.loads(raw)
    except (ValueError, TypeError):
        return "", ""
    coverage = p.get("coverage_ok")
    layers = p.get("layers") or {}
    scored = sum(
        1 for k in ("layer1", "layer2", "layer3")
        if isinstance(layers.get(k), dict) and layers[k].get("score") is not None
    )
    return ("" if coverage is None else str(bool(coverage)).lower()), str(scored) if layers else ""


def gaps(dates: list[dt.date], min_business_days: int = 3) -> list[tuple[str, str, int]]:
    out = []
    for a, b in zip(dates, dates[1:]):
        missing = sum(1 for n in range((b - a).days)
                      if (a + dt.timedelta(n + 1)).weekday() < 5)
        if missing > min_business_days:
            out.append((a.isoformat(), b.isoformat(), missing))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path,
                    default=REPO_ROOT / "docs" / "ssi_validation"
                    / "AHIL_SSI_HANDOFF_20260903" / "ssi_daily_2015_2026.csv")
    ap.add_argument("--start", default=None)
    ap.add_argument("--end", default=None)
    ap.add_argument("--db", type=Path, default=DB)
    args = ap.parse_args()

    if not args.db.is_file():
        print(f"no ssi.db at {args.db}", file=sys.stderr)
        return 2

    where, params = [], []
    if args.start:
        where.append("date >= ?")
        params.append(args.start)
    if args.end:
        where.append("date <= ?")
        params.append(args.end)
    clause = f"WHERE {' AND '.join(where)}" if where else ""

    conn = sqlite3.connect(args.db)
    rows = conn.execute(
        f"SELECT date, ssi_level, ssi_percentile_5y, ssi_multiplier, layer2_status,"
        f" layer2_confirmed_count, hyg_lqd, dbmf_beta, cnn_fg, vix_ratio, payload_json"
        f" FROM ssi_daily {clause} ORDER BY date", params
    ).fetchall()
    if not rows:
        print("no rows matched", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        for r in rows:
            coverage, layers = _payload_flags(r[10])
            payload = json.loads(r[10]) if r[10] else {}
            scores = [payload.get(f"ssi_{n}_score") for n in ("daily", "weekly", "total")]
            w.writerow(list(r[:10]) + [coverage, layers] + scores)

    dates = [dt.date.fromisoformat(r[0]) for r in rows]
    found = gaps(dates)

    print(f"wrote {len(rows)} rows -> {args.out}")
    print(f"range: {dates[0]} -> {dates[-1]}")
    print(f"gaps over 3 business days: {len(found)}")
    for a, b, n in found:
        print(f"  {a} -> {b}  ({n} business days missing)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

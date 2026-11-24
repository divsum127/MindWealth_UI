#!/usr/bin/env python3
"""W40 Runic proactive scan, standalone. The nightly (run_macro_nightly.py) runs it too.

Usage:
  python scripts/run_proactive_scan.py                 # today, store cards in runic.db scan_findings
  python scripts/run_proactive_scan.py --date 2026-11-05 --dry-run   # replay, print only
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_intelligence.engine.proactive_scan import run_proactive_scan  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Runic proactive scan (W40)")
    p.add_argument("--date", help="As-of date YYYY-MM-DD (default today)")
    p.add_argument("--dry-run", action="store_true", help="Do not write scan_findings")
    p.add_argument("--json", action="store_true", help="Print the full JSON")
    a = p.parse_args(argv)
    warnings.filterwarnings("ignore")
    r = run_proactive_scan(a.date, write=not a.dry_run)
    if a.json:
        print(json.dumps(r, indent=2, default=str))
        return
    print(f"as_of {r['as_of']}  data {r['data_date']}  {r['universe']}")
    for c in r["findings"]:
        flag = c.get("published_status", "dry-run")
        print(f"\n#{c['rank']} {c['series']} [{flag}] theme of {c['theme_n']}: {', '.join(c['theme_members'][:6])}")
        print("  " + c["headline"])
        for cv in c["caveats"]:
            print("  - " + cv)


if __name__ == "__main__":
    main()

"""G fire detail tables at VXTS < 0.95 / 1.00 / 1.05 / 1.10 (HY 4w >= +30bps, VIX <= 20 held fixed).

Reads results.json (written by combos_dg_study.py) and the frozen inputs; writes g_fire_tables.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import combos_dg_study as S  # noqa: E402

res = json.loads((HERE / "results.json").read_text())
d = S.load()
events = S.snap_events(d)
win = [(int(d.index.searchsorted(e["peak"] - pd.Timedelta(days=42))),
        int(d.index.searchsorted(e["peak"] + pd.Timedelta(days=14), side="right"))) for e in events]

md = []
for key, block in res["G_fire_detail_hy30_vix20"].items():
    cut = key.split("_")[-1]
    f = S.g_fire(d, float(cut), "hy_4w_bps", 30, 20)
    caught = [events[i]["name"] for i, c in enumerate(S.event_catch(f, d.index, win)) if c]
    eps = block["episodes"]
    vals = [e["1M"] for e in eps if e["1M"] is not None]
    dd = [e["maxdd_3m"] for e in eps if e["maxdd_3m"] is not None]
    md.append(f"### VXTS < {cut} (HY 4w >= +30bps, VIX <= 20)\n")
    md.append(f"{block['fire_days']} fire days ({block['friday_fire_days']} on Fridays) in {len(eps)} episodes. "
              f"Named events caught: {', '.join(caught) or 'none'}. "
              + (f"1M SPX down after {sum(v < 0 for v in vals)} of {len(vals)}; "
                 f"maxDD 3M <= -5% after {sum(x <= -5 for x in dd)} of {len(dd)}." if vals else "") + "\n")
    md.append("| first fire | last fire | days | VXTS | HY 4w bps | HY OAS % | VIX | SPX 2W | 1M | 3M | 6M | max DD in 3M |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for e in eps:
        md.append("| " + " | ".join("" if e[k] is None else str(e[k]) for k in
                                    ("first_fire", "last_fire", "fire_days", "vxts", "hy_4w_bps", "hy_oas_pct", "vix",
                                     "2W", "1M", "3M", "6M", "maxdd_3m")) + " |")
    md.append("")
(HERE / "g_fire_tables.md").write_text("\n".join(md) + "\n")
print("\n".join(md[:3]))

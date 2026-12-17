"""G1 and G2 card records after Rohit's 11 Dec point 1 and 13 Dec point 21. Writes evidence.json, which
CONFIG g_lifecycle.research_file reads.

G1: his adopted record, the decision-time HY run of 30 Nov (g/results/sensitivity.json, hy_lagged_1d):
    12 episodes, 6 fell 5% before rising 5% within 12M, normal 36.6%.
G2: 7% / 6 months. A card is one trigger; it plays out if SPX closes 7% below the trigger close before
    7% above it within 6 calendar months. Normal = the same measure from every trading day since
    3 Jan 2007 with a full 6 months ahead. The card still lit (16 Oct 2026) is listed, not counted.
Run: .venv/bin/python docs/ssi_validation/rohit_11dec_runic/g/build_g_evidence.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from src.macro_intelligence.engine import combo_cards as cc  # noqa: E402
from src.macro_intelligence.engine import g_lifecycle as gl  # noqa: E402

PCT, MONTHS = 7.0, 6
p = cc.load_close_panel().loc[:"2026-12-02"]
dates, px = p.index, p.spx.to_numpy()


def outcome(i):
    end = dates[i] + pd.DateOffset(months=MONTHS)
    for j in range(i + 1, len(px)):
        if dates[j] > end:
            return "neither", None
        r = px[j] / px[i] * 100 - 100
        if abs(r) >= PCT:
            return ("fell" if r < 0 else "rose"), j
    return "open", None


days = [outcome(i)[0] for i in range(len(px)) if dates[i] + pd.DateOffset(months=MONTHS) <= dates[-1]]
base = days.count("fell") / len(days)
params = gl.LifecycleParams(PCT, PCT, MONTHS, outcome_months=MONTHS)
cards, _ = gl.simulate(dates, px, cc.g_fire_series(p, "G2"), params)
rows = []
for c in cards:
    o, j = outcome(c.start)
    rows.append({"trigger": str(dates[c.start].date()), "result": o, "date": str(dates[j].date()) if j else None,
                 "days": (dates[j] - dates[c.start]).days if j else None, "card_outcome": c.outcome or "STILL LIT"})
done = [r for r in rows if r["card_outcome"] != "STILL LIT"]
hits = sum(r["result"] == "fell" for r in done)
R = ROOT / "docs/ssi_validation/rohit_30nov_runic/g/results"
g1 = json.loads((R / "sensitivity.json").read_text())["hy_lagged_1d"]["G1"]
b1 = json.loads((R / "decisions.json").read_text())["g1_evidence"]["base_rate"]
common = {"sample_start": "2007-01-03", "sample_end": "2026-12-02"}
out = {
    "g1_evidence": {"episodes": g1["episodes"], "hits": g1["hits"], "hit_rate": g1["hits"] / g1["episodes"], "base_rate": b1,
                    "p_value": float(binomtest(g1["hits"], g1["episodes"], b1, alternative="greater").pvalue),
                    "measure": "SPX fell 5% before rising 5% within 12M", "hy_timing": "known at decision time",
                    "first_fires": g1["first_fires"], **common},
    "g2_evidence": {"episodes": len(done), "hits": hits, "hit_rate": hits / len(done), "base_rate": base,
                    "p_value": float(binomtest(hits, len(done), base, alternative="greater").pvalue),
                    "measure": "SPX fell 7% before rising 7% within 6M", "base_days": len(days),
                    "unmatured_episodes": len(rows) - len(done), **common},
    "g2_cards": rows,
}
(Path(__file__).parent / "evidence.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

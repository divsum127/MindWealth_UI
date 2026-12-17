"""Robustness checks on the test 1 label (run after g_study.py; reads results/inputs_snapshot.csv).

(a) HY lagged one trading day: FRED publishes the ICE HY OAS for day t on the morning of t+1, so a
    run at the close of t only knows t-1. The main study (like the 29 Oct study and the engine's
    stored series) uses same-date values.
(b) Without the live 2026 episode.
(c) 2 Nov 2026 as the nightly JSON saw it at 13:01 ET (VIX 19.96, VXTS 1.046) instead of the close.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import g_study as S  # noqa: E402
import pandas as pd  # noqa: E402

d0 = S.load()
base = S.base_rates(d0)
out = {}


def run(d, tag, drop_after=None):
    res = {}
    for g, rule in S.RULES.items():
        rows = S.episode_table(d, S.fire_series(d, rule), rule)
        if drop_after:
            rows = [r for r in rows if r["first_fire"] < drop_after]
        ev = S.evidence(rows, base)
        res[g] = {"episodes": ev["episodes"], "hits": ev["hits"], "hit_rate": round(ev["hit_rate"], 3),
                  "edge_pp": round(ev["edge_pp"], 1), "p_value": round(ev["p_value"], 3),
                  "label": "provisional" if round(ev["edge_pp"], 1) >= S.EDGE_PP else "context only, no edge shown",
                  "first_fires": [r["first_fire"] for r in rows]}
    out[tag] = res


run(d0, "main")
d1 = d0.copy()
for c in ("hy_4w_bps", "hy_13w_bps"):
    d1[c] = d1[c].shift(1)
run(d1, "hy_lagged_1d")
run(d0, "without_live_2026_episode", drop_after="2026-01-01")
d2 = d0.copy()
d2.loc[pd.Timestamp("2026-11-02"), ["vix", "vxts"]] = [19.959999084472656, 1.0460921903052407]
run(d2, "nov2_as_seen_by_nightly_json")
(HERE / "results/sensitivity.json").write_text(json.dumps(out, indent=2))
for k, v in out.items():
    print(k, {g: {kk: vv for kk, vv in x.items() if kk != "first_fires"} for g, x in v.items()})
print("lagged G2 first fires", out["hy_lagged_1d"]["G2"]["first_fires"][-4:], "G1", out["hy_lagged_1d"]["G1"]["first_fires"])

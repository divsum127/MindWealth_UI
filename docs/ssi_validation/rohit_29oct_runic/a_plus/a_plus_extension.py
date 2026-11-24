"""Follow-ups to a_plus_grid.py (run it first; reads its weekly frame + cache).

1. 'Early' variant (labelled POST-HOC, defined after the main grid showed no bearish edge):
   GSR/HY condition AND SPX within X% of its 52-week high at the fire (cross-asset stress while equities
   have not yet reacted) -- the literal meaning of 'early warning', and the state SPX is in now.
2. Daily state Sep-Nov 2026 for Rohit's rule (GSR 4w >= +8% AND HY 4w >= +30bps), 28-calendar-day changes.
3. HY in DB vs live FRED overlap (first print vs revised).
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import a_plus_grid as G

HERE = Path(__file__).resolve().parent


def main():
    hy, gsr_db, spx, ratio = G.load()
    w = pd.read_csv(HERE / "a_plus_weekly_frame.csv", index_col=0, parse_dates=True)
    base = G.base_rates(w)
    base_sub = {k: G.base_rates(w, a, b) for k, (a, b) in G.SUBPERIODS.items()}
    hi52 = spx.rolling(252, min_periods=200).max()
    w["dd_52w"] = (spx / hi52 - 1).reindex(w.index, method="ffill").values
    out = {"early_variant_posthoc": [], "base": base}
    for gthr in (6.0, 8.0, 10.0):
        for hthr in (20, 30, 40):
            for ddmax in (0.03, 0.05):
                g, h = G.leg_masks(w, gsr_thr=gthr, hy_thr=hthr)
                m = g & h & (w.dd_52w >= -ddmax)
                res = G.evaluate(w, base, base_sub, m, f"AND GSR4w>={gthr:g}% & HY4w>=+{hthr}bps & SPX within {ddmax*100:g}% of 52w high")
                out["early_variant_posthoc"].append(res)
    # daily state
    days = pd.date_range("2026-09-01", min(spx.index[-1], hy.index[-1]), freq="B")
    hy_s = hy.raw_value.astype(float)
    d = pd.DataFrame(index=days)
    d["gsr_4w"] = G.asof_change(ratio, days, 28, True).values
    d["gsr_4w_db"] = gsr_db.reindex(days, method="ffill").values
    d["hy"] = hy_s.reindex(days, method="ffill").values
    d["hy_4w_bps"] = (G.asof_change(hy_s, days, 28, False) * 100).values
    d["spx"] = spx.reindex(days, method="ffill").values
    d["spx_dd_52w_pct"] = ((spx / hi52 - 1) * 100).reindex(days, method="ffill").values
    d["rohit_rule"] = (d.gsr_4w_db >= 8) & (d.hy_4w_bps >= 30)
    # DB HY rows written by the nightly run carry the latest FRED print (observation T-1) under the run date.
    # Re-align to ICE observation dates using the live FRED CSV (last 3y only, which is all FRED serves now).
    try:
        fr = pd.read_csv("https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2")
        fr = pd.to_numeric(fr.set_index(pd.to_datetime(fr.iloc[:, 0])).iloc[:, 1], errors="coerce").dropna()
        d["hy_fred_obs"] = fr.reindex(days, method="ffill").values
        d["hy_fred_4w_bps"] = (G.asof_change(fr, days, 28, False) * 100).values
        d["rohit_rule_fred_dates"] = (d.gsr_4w >= 8) & (d.hy_fred_4w_bps >= 30)
    except Exception:
        pass
    d.round(3).to_csv(HERE / "a_plus_daily_state_2026.csv")
    out["daily_state"] = {i.strftime("%Y-%m-%d"): {k: (bool(v) if isinstance(v, (bool, np.bool_)) else round(float(v), 3)) for k, v in r.items()} for i, r in d.iterrows()}
    # FRED overlap
    try:
        f = pd.read_csv("https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2")
        f = f.set_index(pd.to_datetime(f.iloc[:, 0])).iloc[:, 1]
        f = pd.to_numeric(f, errors="coerce").dropna()
        j = pd.concat([hy_s, f], axis=1, join="inner").dropna()
        j.columns = ["db", "fred"]
        diff = (j.db - j.fred).abs()
        out["fred_live_overlap"] = {"fred_first_date": f.index[0].strftime("%Y-%m-%d"), "fred_last_date": f.index[-1].strftime("%Y-%m-%d"),
                                    "fred_rows": len(f), "overlap_rows": len(j), "rows_diff_gt_0.5bp": int((diff > 0.005).sum()),
                                    "max_abs_diff_bps": float(diff.max() * 100),
                                    "diffs": {i.strftime("%Y-%m-%d"): [float(r.db), float(r.fred)] for i, r in j[diff > 0.005].iterrows()}}
    except Exception as e:
        out["fred_live_overlap"] = {"error": str(e)}
    con = sqlite3.connect(f"file:{G.DB}?mode=ro", uri=True)
    out["hy_db_coverage"] = [list(r) for r in con.execute("SELECT signal_tier, COUNT(*), MIN(date), MAX(date) FROM daily_readings WHERE var_id='HY' GROUP BY signal_tier")]
    out["hy_db_anchor_values"] = {dt: con.execute("SELECT raw_value FROM daily_readings WHERE var_id='HY' AND date=?", (dt,)).fetchone()[0] for dt in ("2008-12-15", "2020-03-23", "2022-06-13", "2025-04-08")}
    con.close()
    (HERE / "a_plus_extension.json").write_text(json.dumps(out, indent=1, default=str))
    print("ok")


if __name__ == "__main__":
    main()

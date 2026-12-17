"""Round 2 of B fix versions (16 Dec 2026). Tested ONCE, every version reported, same scoring as round 1.

WHY A ROUND 2: round 1 (b_fix_versions.py) found staged buying (V7) the only version that helped in every
sample. Its known weak spots, seen in round 1's per-episode output:
  (a) unfilled thirds were bought at the LAST fire, which in Aug 2011 and Dec 2018 was higher (averaging up);
  (b) it still buys every pre-2009 bear-market episode (2000-02, 2007-08);
  (c) Mar 2022 is still WRONG; 2020 is still TOO EARLY.

GUARD AGAINST FITTING: more versions = more chance one looks good by luck. So (1) the logic is written
here before the run; (2) only round numbers or numbers already used elsewhere in the engine; (3) a version
only counts as better than V7 if it is better on ALL of: live 1997-2009 (the pre-2009 history acts as an
out-of-sample check for ideas drawn from post-2009 episodes), live 2009-2026, and Rohit's Test 4 rule;
(4) every version is reported, including the ones that fail.
One disclosure: before writing W6 I looked at how far below its 52-week high SPX was at each first fire
(wrong episodes ranged from -2.6% to -26%, so it did not look like it would separate). It is kept because
it is the most common analyst rule of thumb ("buy panics only after real damage"); it is not tuned.

PORTFOLIO MATHS for staged versions: returns are on the WHOLE intended position. Money not yet deployed
earns 0 (cash). Labels (TIMELY/EARLY/...) use the average price actually paid.

VERSIONS (V0 and V7 repeated from round 1 as references):
  V0   Buy all at the first fire.
  V7   Thirds at first fire / first later fire >=5% lower / >=10% lower; unfilled thirds at the last fire.
  W1 STAGED-CASH   As V7, but unfilled thirds are NEVER bought (stay in cash). Fixes (a): never average up.
  W2 STAGED-TIME   Thirds at the first fire, 21 and 42 sessions later (1 and 2 months). Logic: panic
                   bottoms usually take weeks; spread the buy over time, not price (dollar-cost averaging).
  W3 STAGED+GUARD  V7, but skip the episode when round 1's V3 guard is on (new fire >5% below a B fire of
                   the last 12 months, or NFCI > 0). Fixes (b).
  W4 STAGED-CASH+GUARD  W1 and the V3 guard together.
  W5 HALF+HALF     1/2 at the first fire, 1/2 at the first later fire >=10% lower, else at the last fire.
                   Logic: simpler two-step version; tests whether thirds matter.
  W6 DEPTH10       Buy at the first fire only if SPX is >=10% below its 52-week high (a real correction).
                   Logic: a fear spike after little damage may be the start of the fall, not the end.
  W7 FEAR-EASING   Buy on the first B fire day on which VIX closes below the previous day's close.
                   Logic: buy the day panic stops rising, not the day it is still climbing.
  W8 CURVE-NORMAL  After arming, buy on the first close where VIX3M/VIX (VXTS) is back at or above 1.0
                   (the VIX curve has stopped being inverted), within 6 months. Logic: an inverted VIX
                   curve means acute panic; its end marks the panic passing. VXTS exists from 2007 only, so
                   earlier episodes fall back to the first fire (reported).
  W9 STAGED-TIME+GUARD  W2 with the V3 guard.

SCORING: as round 1 (WRONG / LATE / TIMELY / EARLY / TOO EARLY from the entry, 12M horizon), SPX up at 3M,
plus size: average and median 3M and 12M return, average worst drop within 3M, worst 3M result.
Normal = every trading day of the same sample.

Run from repo root:  .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/b_fix_versions_round2.py
Writes results/fix_versions_round2/*.csv and summary.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.macro_intelligence.engine.episodes import collapse  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "fix_versions_round2"
PANEL = ROOT / "docs/ssi_validation/rohit_30nov_runic/bed_cards/data/daily_panel.csv"
H3, H12, LB, WIN = 63, 252, 63, 126

d = pd.read_csv(PANEL, parse_dates=["date"]).set_index("date").sort_index()
px = d.spx.to_numpy()
n = len(px)
hi252 = d.spx.rolling(252, min_periods=1).max().to_numpy()
vix = d.vix.to_numpy()
vxts = d.vxts.to_numpy()
nfci = d.nfci.to_numpy()
idx = {t: k for k, t in enumerate(d.index)}


def evaluate(tr):
    """tr = list of (index, weight); weights sum <= 1, rest is cash. Returns a dict of scores."""
    i0 = tr[0][0]
    if i0 + H12 >= n or any(i + H3 >= n for i, _ in tr):
        return {"label": "not matured"}
    w_inv = sum(w for _, w in tr)
    avg = sum(px[i] * w for i, w in tr) / w_inv
    r3 = sum(w * (px[min(i + H3, n - 1)] / px[i] - 1) for i, w in tr)       # on whole position, cash = 0
    r12 = sum(w * (px[i0 + H12] / px[i] - 1) for i, w in tr)                 # all valued at first-fire + 12M
    dd3 = sum(w * (px[i:i + H3 + 1].min() / px[i] - 1) for i, w in tr)
    win = px[i0:i0 + H12 + 1]
    dip = win.min() / avg - 1
    off = avg / px[max(0, i0 - LB):i0 + 1].min() - 1
    gain12 = px[i0 + H12] / avg - 1
    if gain12 <= 0:
        lab = "WRONG"
    elif off > 0.05:
        lab = "LATE"
    elif dip >= -0.05:
        lab = "TIMELY"
    elif dip >= -0.10:
        lab = "EARLY"
    else:
        lab = "TOO EARLY"
    return {"label": lab, "up3": r3 > 0, "r3": r3, "r12": r12, "dd3": dd3, "invested": w_inv,
            "avg_vs_first": avg / px[i0] - 1}


def base(lo, hi):
    days = [i for i in range(idx[d.loc[lo:].index[0]], min(n - H12, idx[d.loc[:hi].index[-1]] + 1))]
    s = [evaluate([(i, 1.0)]) for i in days]
    return {"timely": float(np.mean([x["label"] == "TIMELY" for x in s])),
            "up3": float(np.mean([x["up3"] for x in s])),
            "avg_r3": float(np.mean([x["r3"] for x in s]) * 100),
            "med_r3": float(np.median([x["r3"] for x in s]) * 100)}


def first_after(i0, cond):
    for i in range(i0 + 1, min(n, i0 + WIN + 1)):
        if cond(i):
            return i
    return None


def plan(version, i0, fdays, guard):
    last = fdays[-1]
    a5 = next((i for i in fdays[1:] if px[i] <= px[i0] * 0.95), None)
    a10 = next((i for i in fdays[1:] if px[i] <= px[i0] * 0.90), None)
    t = 1 / 3
    if version == "V0":
        return [(i0, 1.0)]
    if version == "V7":
        return [(i0, t), (a5 if a5 is not None else last, t), (a10 if a10 is not None else last, t)]
    if version in ("W1_STAGED_CASH", "W4_STAGED_CASH_GUARD"):
        if version.startswith("W4") and guard:
            return []
        return [(i0, t)] + [(i, t) for i in (a5, a10) if i is not None]
    if version in ("W2_STAGED_TIME", "W9_STAGED_TIME_GUARD"):
        if version.startswith("W9") and guard:
            return []
        return [(i0, t), (min(i0 + 21, n - 1), t), (min(i0 + 42, n - 1), t)]
    if version == "W3_STAGED_GUARD":
        return [] if guard else plan("V7", i0, fdays, False)
    if version == "W5_HALF_HALF":
        return [(i0, 0.5), (a10 if a10 is not None else last, 0.5)]
    if version == "W6_DEPTH10":
        return [(i0, 1.0)] if px[i0] <= hi252[i0] * 0.90 else []
    if version == "W7_FEAR_EASING":
        k = next((i for i in fdays if vix[i] < vix[i - 1]), None)
        return [(k, 1.0)] if k is not None else []
    if version == "W8_CURVE_NORMAL":
        if np.isnan(vxts[i0]):
            return [(i0, 1.0)]
        if vxts[i0] >= 1.0:
            return [(i0, 1.0)]
        k = first_after(i0, lambda i: vxts[i] >= 1.0)
        return [(k, 1.0)] if k is not None else []
    raise ValueError(version)


VERSIONS = ["V0", "V7", "W1_STAGED_CASH", "W2_STAGED_TIME", "W3_STAGED_GUARD", "W4_STAGED_CASH_GUARD",
            "W5_HALF_HALF", "W6_DEPTH10", "W7_FEAR_EASING", "W8_CURVE_NORMAL", "W9_STAGED_TIME_GUARD"]
LIVE = ((d.vix >= 25) & (d.vix_pct >= 80)) & ((d.hy_bps >= 400) & (d.hy_pct >= 80))
WRITTEN = ((d.vix >= 28) & (d.vix_pct >= 80)) & ((d.hy_bps >= 400) | (d.hy_pct >= 80))
SAMPLES = {
    "live_1997_2009": (LIVE, "1997-01-02", "2009-06-11"),
    "live_2009_2026": (LIVE, "2009-06-12", "2026-12-31"),
    "test4_2009_2026": (WRITTEN, "2009-06-12", "2026-12-31"),
    "live_1997_2026": (LIVE, "1997-01-02", "2026-12-31"),
}


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for sname, (mask, lo, hi) in SAMPLES.items():
        fire = mask.loc[lo:hi].fillna(False)
        eps = collapse(list(fire.index[fire.values]))
        b = base(lo, hi)
        summary[sname] = {"normal": {k: round(v, 3) for k, v in b.items()}, "versions": {}}
        for v in VERSIONS:
            rows, prev = [], []
            for e in eps:
                i0 = idx[e[0]]
                fdays = [idx[t] for t in fire.loc[e[0]:e[-1]].index[fire.loc[e[0]:e[-1]].values]]
                fall = any((e[0] - p).days <= 365 and px[i0] < pp * 0.95 for p, pp in prev)
                prev.append((e[0], px[i0]))
                guard = fall or bool(nfci[i0] > 0)
                tr = plan(v, i0, fdays, guard)
                row = {"first_fire": e[0].date(), "fire_days": len(fdays), "guard": guard}
                if not tr:
                    row["label"] = "SKIPPED"
                else:
                    s = evaluate(tr)
                    row.update({"entries": ";".join(f"{d.index[i].date()}x{w:.2f}" for i, w in tr), **{
                        k: (round(x * 100, 1) if isinstance(x, float) and k not in ("invested",) else x)
                        for k, x in s.items()}})
                rows.append(row)
            df = pd.DataFrame(rows)
            df.to_csv(OUT / f"{sname}__{v}.csv", index=False)
            m = df[~df.label.isin(["SKIPPED", "not matured"])]
            k = len(m)
            res = {"bought": k, "skipped": int((df.label == "SKIPPED").sum()),
                   "labels": m.label.value_counts().to_dict()}
            if k:
                res.update({
                    "timely": round(float((m.label == "TIMELY").mean()), 3),
                    "bad": int(m.label.isin(["WRONG", "TOO EARLY"]).sum()),
                    "late": int((m.label == "LATE").sum()),
                    "up3": round(float(m.up3.astype(bool).mean()), 3),
                    "up3_edge_pts": round((float(m.up3.astype(bool).mean()) - b["up3"]) * 100, 1),
                    "avg_r3": round(float(m.r3.mean()), 1), "med_r3": round(float(m.r3.median()), 1),
                    "avg_r12": round(float(m.r12.mean()), 1), "avg_dd3": round(float(m.dd3.mean()), 1),
                    "worst_r3": round(float(m.r3.min()), 1),
                    "avg_invested": round(float(m.invested.mean()), 2),
                    "bar": ("Few episodes (%d), not yet judged" % k) if k < 8 else
                    ("10+ pts over normal" if (float(m.up3.astype(bool).mean()) - b["up3"]) * 100 >= 10
                     else "under 10 pts"),
                })
            summary[sname]["versions"][v] = res
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    return summary


if __name__ == "__main__":
    s = run()
    for sn, x in s.items():
        print(f"\n== {sn}  normal: up3 {x['normal']['up3']:.3f}  avg3M {x['normal']['avg_r3']:.1f}  "
              f"med3M {x['normal']['med_r3']:.1f}  timely {x['normal']['timely']:.3f}")
        for v, r in x["versions"].items():
            if not r.get("bought"):
                print(f"{v:22s} bought 0"); continue
            print(f"{v:22s} n={r['bought']:2d} skip={r['skipped']:2d} timely={r['timely']:.2f} bad={r['bad']} "
                  f"late={r['late']} up3={r['up3']:.2f}({r['up3_edge_pts']:+.1f}) avg3M={r['avg_r3']:+.1f} "
                  f"med3M={r['med_r3']:+.1f} avg12M={r['avg_r12']:+.1f} dd3={r['avg_dd3']:.1f} "
                  f"worst3M={r['worst_r3']:+.1f} inv={r['avg_invested']} | {r['bar']}")

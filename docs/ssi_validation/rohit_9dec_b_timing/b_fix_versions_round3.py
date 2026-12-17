"""Round 3 of B fix versions (16 Dec 2026): making B timely in BEAR markets. Tested ONCE, all reported.

WHAT THE DATA SAID BEFORE THIS ROUND (analysis run first, numbers in the chat log):
  - B did not miss the bear-market bottoms. It fired 17-21 times within two weeks of 21 Sep 2001,
    23 Jul 2002, 9 Oct 2002, 20 Nov 2008 and 9 Mar 2009. The problem is that it ALSO fires for months
    before them, and the episode is scored from its FIRST fire.
  - Pre-2009 fire days split by VIX: VIX < 30 -> SPX -10.8% a year later; VIX 35-40 -> +19.6%;
    VIX > 40 -> +29.3%. After 2009 every VIX bucket is positive. So in a bear market ordinary fear is
    not the bottom; capitulation-level fear is.
  - The round-1 guard (new fire >5% below a B fire of the last 12 months, or NFCI > 0) misses the FIRST
    leg of a bear (Apr 2000, Aug 2007), because there is no earlier failed B fire yet.

IDEA: keep B as is in normal markets (staged V7), but when the market is in a falling regime, do not
buy ordinary fear: wait for a B fire day with EXTREME fear, using the engine's existing VIX EXTREME tier
(VIX >= 35 and >= 95th percentile, CONFIG.yaml variables VIX extreme). No new threshold is invented for
that. The only new number is in Y4 (10% / 20% steps), disclosed below.

REGIMES:
  GUARD  = round-1 guard: new first fire >5% below a B first fire of the previous 12 months, or NFCI > 0.
  TREND  = GUARD, or the 200-day average of SPX is lower than it was 63 sessions ago (long trend falling;
           same 200-day / 63-session rule as the S7 B-TREND filter, used here as a switch, not a skip).

VERSIONS:
  Y1 GUARD-CAPIT   GUARD off: buy all at the first fire. GUARD on: buy all on the first B fire day in the
                   episode with VIX EXTREME; if none, skip.
  Y2 GUARD-CAPIT+STAGED  As Y1 but GUARD off uses V7 staged thirds.
  Y3 TREND-CAPIT+STAGED  TREND off: V7. TREND on: buy all on the first B fire day with VIX EXTREME; else skip.
  Y4 TREND-CAPIT-STEPS   TREND off: V7. TREND on: thirds at the first VIX-EXTREME fire, then at later fires
                   >=10% and >=20% below it; unfilled thirds stay in cash (round 2 showed buying the rest at
                   the last fire averages up). 10/20 is V7's 5/10 doubled because bear-market falls after
                   capitulation are about twice as deep; this is a judgement, not a search.
  Y5 TREND-DEEP+STAGED   TREND off: V7. TREND on: buy all on the first B fire day with SPX >= 30% below its
                   52-week high (30% is the usual size of a US bear market); else skip.
  Y6 GUARD-DIVERGENCE (ROUND 3b: added AFTER seeing Y1-Y5, which left bear-market timely at 1 of 7)
                   GUARD off: V7. GUARD on: arm at the first B fire day with VIX EXTREME; buy all on the first
                   LATER B fire day where SPX closes below its close on the arming day AND VIX is at least 20%
                   below its highest close since arming; else skip. Logic: the classic bear-market bottom is a
                   lower low in price with LESS fear than the earlier panic (sellers exhausted). 20% is the
                   same "fear has eased" step as the S7 B-VOLTURN test, not a new number.
  References: V0 (first fire) and V7 (staged thirds), same code as round 2.

Scoring, samples and normal are identical to round 2 (b_fix_versions_round2.py). The pre-2009 sample is
where this round's evidence came from, so it is NOT an outside check this time; the post-2009 samples
are the check that the switch does no harm in normal markets.

Run from repo root:  .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/b_fix_versions_round3.py
Writes results/fix_versions_round3/*.csv and summary.json.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("r2", HERE / "b_fix_versions_round2.py")
r2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r2)
d, px, n, idx, nfci, hi252 = r2.d, r2.px, r2.n, r2.idx, r2.nfci, r2.hi252
OUT = HERE / "results" / "fix_versions_round3"

vix = d.vix.to_numpy()
vixp = d.vix_pct.to_numpy()
sma200 = d.spx.rolling(200).mean().to_numpy()
extreme = (vix >= 35) & (vixp >= 95)


def trend_down(i):
    return i >= 263 and not np.isnan(sma200[i - 63]) and sma200[i] < sma200[i - 63]


def plan(version, i0, fdays, guard):
    trend = guard or trend_down(i0)
    v7 = r2.plan("V7", i0, fdays, False)
    capit = next((i for i in fdays if extreme[i]), None)
    if version == "V0":
        return [(i0, 1.0)]
    if version == "V7":
        return v7
    if version == "Y1_GUARD_CAPIT":
        return [(i0, 1.0)] if not guard else ([(capit, 1.0)] if capit is not None else [])
    if version == "Y2_GUARD_CAPIT_STAGED":
        return v7 if not guard else ([(capit, 1.0)] if capit is not None else [])
    if version == "Y3_TREND_CAPIT_STAGED":
        return v7 if not trend else ([(capit, 1.0)] if capit is not None else [])
    if version == "Y4_TREND_CAPIT_STEPS":
        if not trend:
            return v7
        if capit is None:
            return []
        b10 = next((i for i in fdays if i > capit and px[i] <= px[capit] * 0.90), None)
        b20 = next((i for i in fdays if i > capit and px[i] <= px[capit] * 0.80), None)
        return [(capit, 1 / 3)] + [(i, 1 / 3) for i in (b10, b20) if i is not None]
    if version == "Y5_TREND_DEEP_STAGED":
        if not trend:
            return v7
        k = next((i for i in fdays if px[i] <= hi252[i] * 0.70), None)
        return [(k, 1.0)] if k is not None else []
    if version == "Y6_GUARD_DIVERGENCE":
        if not guard:
            return v7
        if capit is None:
            return []
        k = None
        for i in fdays:
            if i > capit and px[i] < px[capit] and vix[i] <= 0.8 * vix[capit:i + 1].max():
                k = i
                break
        return [(k, 1.0)] if k is not None else []
    raise ValueError(version)


VERSIONS = ["V0", "V7", "Y1_GUARD_CAPIT", "Y2_GUARD_CAPIT_STAGED", "Y3_TREND_CAPIT_STAGED",
            "Y4_TREND_CAPIT_STEPS", "Y5_TREND_DEEP_STAGED", "Y6_GUARD_DIVERGENCE"]


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for sname, (mask, lo, hi) in r2.SAMPLES.items():
        fire = mask.loc[lo:hi].fillna(False)
        eps = r2.collapse(list(fire.index[fire.values]))
        b = r2.base(lo, hi)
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
                row = {"first_fire": e[0].date(), "fire_days": len(fdays), "guard": guard,
                       "trend_down": bool(trend_down(i0))}
                if not tr:
                    row["label"] = "SKIPPED"
                else:
                    s = r2.evaluate(tr)
                    row.update({"entries": ";".join(f"{d.index[i].date()}x{w:.2f}" for i, w in tr),
                                **{k: (round(x * 100, 1) if isinstance(x, float) and k != "invested" else x)
                                   for k, x in s.items()}})
                rows.append(row)
            df = pd.DataFrame(rows)
            df.to_csv(OUT / f"{sname}__{v}.csv", index=False)
            m = df[~df.label.isin(["SKIPPED", "not matured"])]
            k = len(m)
            res = {"episodes": len(df), "bought": k, "skipped": int((df.label == "SKIPPED").sum()),
                   "labels": m.label.value_counts().to_dict()}
            if k:
                up3 = float(m.up3.astype(bool).mean())
                res.update({"timely": int((m.label == "TIMELY").sum()),
                            "bad": int(m.label.isin(["WRONG", "TOO EARLY"]).sum()),
                            "late": int((m.label == "LATE").sum()), "up3": round(up3, 3),
                            "up3_edge_pts": round((up3 - b["up3"]) * 100, 1),
                            "avg_r3": round(float(m.r3.mean()), 1), "med_r3": round(float(m.r3.median()), 1),
                            "avg_r12": round(float(m.r12.mean()), 1), "avg_dd3": round(float(m.dd3.mean()), 1),
                            "worst_r3": round(float(m.r3.min()), 1),
                            "avg_invested": round(float(m.invested.mean()), 2),
                            "bar": ("Few episodes (%d), not yet judged" % k) if k < 8 else
                            ("10+ pts over normal" if (up3 - b["up3"]) * 100 >= 10 else "under 10 pts")})
            summary[sname]["versions"][v] = res
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    return summary


if __name__ == "__main__":
    s = run()
    for sn, x in s.items():
        print(f"\n== {sn}  normal up3 {x['normal']['up3']:.3f} avg3M {x['normal']['avg_r3']:.1f}")
        for v, r in x["versions"].items():
            if not r.get("bought"):
                print(f"{v:24s} bought 0 of {r['episodes']}"); continue
            print(f"{v:24s} eps={r['episodes']} bought={r['bought']} skip={r['skipped']} timely={r['timely']} "
                  f"bad={r['bad']} late={r['late']} up3={r['up3']:.2f}({r['up3_edge_pts']:+.1f}) "
                  f"avg3M={r['avg_r3']:+.1f} med3M={r['med_r3']:+.1f} avg12M={r['avg_r12']:+.1f} "
                  f"dd3={r['avg_dd3']:.1f} worst3M={r['worst_r3']:+.1f} inv={r['avg_invested']} | {r['bar']}")

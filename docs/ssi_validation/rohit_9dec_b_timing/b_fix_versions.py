"""Rohit point 23 (11 Dec email) + Slack 9 Dec: B fix versions, tested ONCE, every version reported.

AIM (Rohit, 9 Dec): "ok being early to an important bottom but not too early. An important bottom is one
where the first episode fires and the price thereafter - albeit with ups and downs - sustainably rises.
The 3m test is a guardrail; what we want is to buy in a timely way, not too early and not too late."

WHAT WE KNOW BEFORE THIS RUN (from b_timing_test.py, s7_legs_test.py and the 15/16 Dec study):
  B fires on peak fear. It fails two ways: (a) too early inside a crash (2020: low 17-19 days and
  25-28% below the first fire); (b) inside a real bear market (2000-02, 2007-08, Mar/May 2022) where
  fear stays high for months while SPX keeps falling. Already tested and REJECTED on 10 Dec (S7):
  200-day trend filter, wait for VIX 20% off its peak, wait for HY 10% off its widest.

PRE-REGISTERED VERSIONS (logic written before the run; every number is a round/standard value, none
searched; all versions are reported whatever they show):

  V0 BASE      Buy at the first fire of each episode (today's B).
  V1 FALLING   Skip the episode if SPX at its first fire is >5% below the first-fire price of a B episode
               that started within the previous 12 months. Logic: a fresh panic BELOW the last panic
               means the last buy already failed, so the market is in a falling regime.
  V2 NFCI      Skip the episode if the Chicago Fed NFCI is above 0 at the first fire. Logic: NFCI > 0
               means the financial system itself is tighter than average (a credit crisis), not just a
               scare in stock prices.
  V3 V1|V2     Skip if either guard is on.
  V4 TURN10    After the first fire (arming), buy on the first close above the highest close of the
               previous 10 sessions, within 6 months; else no buy. Logic: panic marks the area, but the
               turn is confirmed when buyers lift price above its 2-week range.
  V5 MA20      Same arming; buy on the first close above the 20-day moving average, within 6 months.
               Logic: same as V4 with the standard 1-month average.
  V6 CREDIT5   Buy on the first B fire day in the episode on which HY spread is not wider than 5 sessions
               earlier. Logic: lenders' fear has stopped growing, while stock fear is still extreme.
  V7 STAGED    Thirds: 1/3 at the first fire; 1/3 at the first later fire >=5% below the first-fire
               price; 1/3 at the first later fire >=10% below. Unfilled thirds go in at the last fire of
               the episode. Logic: average down only if the panic keeps deepening.
  V8 FALL+TURN Use V0 normally, but when the V1 guard is on, use the V4 turn entry instead of skipping.
               Logic: in a falling market wait for price to confirm; otherwise buy the panic.

SCORING (unchanged from the 15 Dec study, measured from the ENTRY date):
  WRONG = SPX lower 12M later; LATE = entry >5% above the prior-3M low; TIMELY = never >5% below the
  entry price over 12M and higher at 12M; EARLY = worst dip 5-10%; TOO EARLY = worst dip >10%.
  Also: SPX up at 3M (the card's guardrail measure), local bottom (no further fall >5% in 3M and up at
  3M), days from entry to the 12M low. Base rates use every trading day of the same sample.
  Rohit's bar (11 Dec): 10+ points over normal on 8+ episodes. Under 8: "Few episodes (n), not yet judged".

Samples: live rule (VIX>=25 & >=80th pctile, HY>=400bps AND >=80th) from 1997 and from Jun 2009;
Rohit's written Test 4 rule (VIX>=28 & >=80th, HY>=400bps OR >=80th) from Jun 2009. No CFTC.

Run from repo root:  .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/b_fix_versions.py
Reads docs/ssi_validation/rohit_30nov_runic/bed_cards/data/daily_panel.csv (data to 2 Dec 2026).
Writes results/fix_versions/*.csv and summary.json.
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

OUT = Path(__file__).resolve().parent / "results" / "fix_versions"
PANEL = ROOT / "docs/ssi_validation/rohit_30nov_runic/bed_cards/data/daily_panel.csv"
H3, H12, LB, WIN = 63, 252, 63, 126

d = pd.read_csv(PANEL, parse_dates=["date"]).set_index("date").sort_index()
px = d.spx.to_numpy()
n = len(px)
ma20 = d.spx.rolling(20).mean().to_numpy()
hy = d.hy_bps.to_numpy()
nfci = d.nfci.to_numpy()
idx = {t: k for k, t in enumerate(d.index)}


def score(i: int) -> dict:
    """Score an entry at index i."""
    if i + H12 >= n:
        return {"label": "not matured", "up3": None if i + H3 >= n else px[i + H3] > px[i]}
    w = px[i:i + H12 + 1]
    j = int(w.argmin())
    dip = w[j] / px[i] - 1
    off = px[i] / px[max(0, i - LB):i + 1].min() - 1
    r12 = px[i + H12] / px[i] - 1
    if r12 <= 0:
        lab = "WRONG"
    elif off > 0.05:
        lab = "LATE"
    elif dip >= -0.05:
        lab = "TIMELY"
    elif dip >= -0.10:
        lab = "EARLY"
    else:
        lab = "TOO EARLY"
    lb = px[i:i + H3 + 1].min() / px[i] - 1 >= -0.05 and px[i + H3] > px[i]
    return {"label": lab, "up3": px[i + H3] > px[i], "r3": px[i + H3] / px[i] - 1, "r12": r12,
            "dip": dip, "days_to_low": j, "off_low": off, "local_bottom": lb}


def base(start: str) -> dict:
    s = [score(i) for i in range(idx[d.loc[start:].index[0]], n - H12)]
    return {"timely": np.mean([x["label"] == "TIMELY" for x in s]),
            "up3": np.mean([x["up3"] for x in s]),
            "bad": np.mean([x["label"] in ("WRONG", "TOO EARLY") for x in s])}


def first_after(i0: int, cond) -> int | None:
    for i in range(i0 + 1, min(n, i0 + WIN + 1)):
        if cond(i):
            return i
    return None


def entries(eps, fire, version):
    """Return list of (episode, entry_index or None, weights) for one version."""
    out, prev = [], []
    for e in eps:
        i0 = idx[e[0]]
        fdays = [idx[t] for t in fire.loc[e[0]:e[-1]].index[fire.loc[e[0]:e[-1]].values]]
        fall = any((e[0] - p).days <= 365 and px[i0] < pp * 0.95 for p, pp in prev)
        prev.append((e[0], px[i0]))
        crisis = bool(nfci[i0] > 0)
        turn10 = lambda: first_after(i0, lambda i: px[i] > px[i - 10:i].max())
        if version == "V0_BASE":
            ent = [i0]
        elif version == "V1_FALLING":
            ent = [] if fall else [i0]
        elif version == "V2_NFCI":
            ent = [] if crisis else [i0]
        elif version == "V3_FALL_OR_NFCI":
            ent = [] if (fall or crisis) else [i0]
        elif version == "V4_TURN10":
            k = turn10(); ent = [k] if k is not None else []
        elif version == "V5_MA20":
            k = first_after(i0, lambda i: px[i] > ma20[i]); ent = [k] if k is not None else []
        elif version == "V6_CREDIT5":
            k = next((i for i in fdays if i >= 5 and hy[i] <= hy[i - 5]), None); ent = [k] if k is not None else []
        elif version == "V7_STAGED":
            a = next((i for i in fdays[1:] if px[i] <= px[i0] * 0.95), fdays[-1])
            b = next((i for i in fdays[1:] if px[i] <= px[i0] * 0.90), fdays[-1])
            ent = [i0, a, b]
        elif version == "V8_FALL_THEN_TURN":
            if fall:
                k = turn10(); ent = [k] if k is not None else []
            else:
                ent = [i0]
        out.append((e, ent, fdays, fall, crisis))
    return out


VERSIONS = ["V0_BASE", "V1_FALLING", "V2_NFCI", "V3_FALL_OR_NFCI", "V4_TURN10", "V5_MA20",
            "V6_CREDIT5", "V7_STAGED", "V8_FALL_THEN_TURN"]
RULES = {
    "live_1997": (((d.vix >= 25) & (d.vix_pct >= 80)) & ((d.hy_bps >= 400) & (d.hy_pct >= 80)), "1997-01-02"),
    "live_2009": (((d.vix >= 25) & (d.vix_pct >= 80)) & ((d.hy_bps >= 400) & (d.hy_pct >= 80)), "2009-06-12"),
    "test4_written_2009": (((d.vix >= 28) & (d.vix_pct >= 80)) & ((d.hy_bps >= 400) | (d.hy_pct >= 80)), "2009-06-12"),
}


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for rname, (mask, start) in RULES.items():
        fire = mask.loc[start:].fillna(False)
        eps = collapse(list(fire.index[fire.values]))
        b = base(start)
        summary[rname] = {"base": {k: round(float(v), 3) for k, v in b.items()}, "versions": {}}
        for v in VERSIONS:
            rows = []
            for e, ent, fdays, fall, crisis in entries(eps, fire, v):
                row = {"first_fire": e[0].date(), "last_fire": e[-1].date(), "fire_days": len(fdays),
                       "guard_falling": fall, "guard_nfci": crisis}
                if not ent:
                    row.update({"entry": "SKIPPED", "label": "SKIPPED"})
                elif v == "V7_STAGED":
                    sc = [score(i) for i in ent]
                    avg = np.mean([px[i] for i in ent])
                    row.update({"entry": ";".join(str(d.index[i].date()) for i in ent),
                                "avg_entry_vs_first_pct": round((avg / px[ent[0]] - 1) * 100, 1),
                                "label": sc[0]["label"] if sc[0]["label"] == "not matured" else
                                ("TIMELY" if min(px[ent[0]:ent[0] + H12 + 1]) / avg - 1 >= -0.05
                                 and px[ent[0] + H12] > avg else
                                 "WRONG" if px[ent[0] + H12] <= avg else
                                 "EARLY" if min(px[ent[0]:ent[0] + H12 + 1]) / avg - 1 >= -0.10 else "TOO EARLY"),
                                "up3": None if any(s["up3"] is None for s in sc) else
                                np.mean([px[i + H3] / px[i] - 1 for i in ent]) > 0,
                                "r12_blended_pct": None if any(s["label"] == "not matured" for s in sc) else
                                round(np.mean([s["r12"] for s in sc]) * 100, 1)})
                else:
                    s = score(ent[0])
                    row.update({"entry": d.index[ent[0]].date(),
                                "entry_vs_first_pct": round((px[ent[0]] / px[idx[e[0]]] - 1) * 100, 1),
                                "label": s["label"], "up3": s["up3"],
                                "r3_pct": None if "r3" not in s else round(s["r3"] * 100, 1),
                                "r12_pct": None if "r12" not in s else round(s["r12"] * 100, 1),
                                "dip_pct": None if "dip" not in s else round(s["dip"] * 100, 1),
                                "days_to_low": s.get("days_to_low"), "local_bottom": s.get("local_bottom")})
                rows.append(row)
            df = pd.DataFrame(rows)
            df.to_csv(OUT / f"{rname}__{v}.csv", index=False)
            m = df[~df.label.isin(["SKIPPED", "not matured"])]
            nm = len(m)
            labs = m.label.value_counts().to_dict()
            up3 = m.up3.astype(bool).mean() if nm else np.nan
            timely = (m.label == "TIMELY").mean() if nm else np.nan
            summary[rname]["versions"][v] = {
                "episodes_bought": nm, "skipped": int((df.label == "SKIPPED").sum()),
                "labels": labs, "timely_rate": None if nm == 0 else round(float(timely), 3),
                "timely_edge_pts": None if nm == 0 else round((timely - b["timely"]) * 100, 1),
                "up3_rate": None if nm == 0 else round(float(up3), 3),
                "up3_edge_pts": None if nm == 0 else round((up3 - b["up3"]) * 100, 1),
                "wrong_or_too_early": int(m.label.isin(["WRONG", "TOO EARLY"]).sum()),
                "late": int((m.label == "LATE").sum()),
                "median_r12_pct": None if nm == 0 or "r12_pct" not in m else round(float(m.r12_pct.median()), 1),
                "verdict": ("Few episodes (%d), not yet judged" % nm) if nm < 8 else
                ("timing 10+ pts over normal" if (timely - b["timely"]) * 100 >= 10 else "timing under 10 pts over normal"),
            }
            v0 = summary[rname]["versions"]["V0_BASE"]
            if nm and v0.get("timely_rate") is not None:
                summary[rname]["versions"][v]["timely_vs_V0_pts"] = round((timely - v0["timely_rate"]) * 100, 1)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    return summary


if __name__ == "__main__":
    s = run()
    for r, v in s.items():
        print("\n==", r, "base", v["base"])
        for k, x in v["versions"].items():
            print(f"{k:20s} n={x['episodes_bought']:2d} skip={x['skipped']:2d} timely={x['timely_rate']} "
                  f"(+{x['timely_edge_pts']}) up3={x['up3_rate']} (+{x['up3_edge_pts']}) bad={x['wrong_or_too_early']} "
                  f"late={x['late']} {x['labels']} | {x['verdict']}")

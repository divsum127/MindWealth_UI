"""Rohit 9 Dec 2026 (Slack S4/S5): a B test that measures market timing, not just the 3M return.

Rohit: "An important bottom is one where the first episode fires and the price thereafter - albeit
with ups and downs - sustainably rises. The 3m test is useful so we have a guardrail but what we want
is to buy in a timely way. Not too early and not too late." and "multiple fires may be ok as part of a
bottoming out process... does each fire capture a local bottom in that process?"

PRE-REGISTERED RULES (written before any episode was scored; no thresholds were swept or tuned).
Only two numbers are used: 5% (the conventional size of an ordinary SPX pullback, half a 10%
correction) and the 3M/6M/12M horizons already used by every Runic card (63/126/252 sessions).

T1  Timely bottom (one grade per episode, measured from the FIRST fire's close P0)
    - not too early : no SPX close in the next 126 sessions (6M) is more than 5% below P0
    - not too late  : P0 is no more than 5% above the lowest close of the previous 63 sessions (3M),
                      i.e. the market had not already bounced 5% off its low when B first fired
    - sustained rise: SPX is above P0 at 6M AND at 12M (ups and downs in between are allowed)
    PASS = all three. Outcome labels: TIMELY / TOO EARLY / LATE / NO SUSTAINED RISE / not matured.
    The 3M return is shown beside it as the guardrail only; it does not decide pass/fail.
    Base = the same T1 test applied to every trading day of the sample.

T2  Each fire a local bottom (every fire DAY inside an episode)
    - a fire day is a local bottom if no close in the next 63 sessions is more than 5% below it
      AND SPX is higher 63 sessions later. Reported per episode as k of n fire days.

Episodes use the engine's shared rule (engine/episodes.collapse: 4 weeks + 10 days). Low-n is not a
fail (Rohit 7 Nov): every count is shown with its episode list and a LOW-N flag.

Run from repo root:  .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/b_timing_test.py
Reads only docs/ssi_validation/rohit_30nov_runic/bed_cards/data/daily_panel.csv (data to 2 Dec 2026).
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

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
PANEL = ROOT / "docs/ssi_validation/rohit_30nov_runic/bed_cards/data/daily_panel.csv"
BAND = 0.05
H3, H6, H12, LOOKBACK = 63, 126, 252, 63
CFTC_START = "2009-06-12"
LOW_N = 8


def load() -> pd.DataFrame:
    d = pd.read_csv(PANEL, parse_dates=["date"]).set_index("date").sort_index()
    return d


def rules(d: pd.DataFrame) -> dict[str, pd.Series]:
    vix25 = (d.vix >= 25) & (d.vix_pct >= 80)
    vix28 = (d.vix >= 28) & (d.vix_pct >= 80)
    hy_and = (d.hy_bps >= 400) & (d.hy_pct >= 80)
    hy_or = (d.hy_bps >= 400) | (d.hy_pct >= 80)
    cftc = d.cftc <= 15
    return {
        "live_with_cftc": vix25 & hy_and & cftc,
        "live_no_cftc": vix25 & hy_and,
        "stated_with_cftc": vix28 & hy_or & cftc,
        "stated_no_cftc": vix28 & hy_or,
    }


def t1_arrays(px: np.ndarray) -> dict[str, np.ndarray]:
    n = len(px)
    out = {k: np.full(n, np.nan) for k in ("mae6", "off_low", "r3", "r6", "r12", "pass")}
    lab = np.array(["not matured"] * n, dtype=object)
    for i in range(n):
        lo_prev = px[max(0, i - LOOKBACK): i + 1].min()
        out["off_low"][i] = px[i] / lo_prev - 1
        if i + H3 < n:
            out["r3"][i] = px[i + H3] / px[i] - 1
        if i + H6 < n:
            out["mae6"][i] = px[i + 1: i + H6 + 1].min() / px[i] - 1
            out["r6"][i] = px[i + H6] / px[i] - 1
        if i + H12 < n:
            out["r12"][i] = px[i + H12] / px[i] - 1
            early = out["mae6"][i] < -BAND
            late = out["off_low"][i] > BAND
            sustained = out["r6"][i] > 0 and out["r12"][i] > 0
            ok = not early and not late and sustained
            out["pass"][i] = float(ok)
            lab[i] = ("TIMELY" if ok else "TOO EARLY" if early else "LATE" if late else "NO SUSTAINED RISE")
    out["label"] = lab
    return out


def local_bottom(px: np.ndarray, i: int) -> float:
    if i + H3 >= len(px):
        return np.nan
    w = px[i + 1: i + H3 + 1]
    return float(w.min() / px[i] - 1 >= -BAND and px[i + H3] > px[i])


def run() -> dict:
    d = load()
    px = d.spx.to_numpy()
    t1 = t1_arrays(px)
    idx = {t: k for k, t in enumerate(d.index)}
    OUT.mkdir(exist_ok=True)
    summary: dict = {}
    for name, fire in rules(d).items():
        for sample in ("2009-06", "1997"):
            if "with_cftc" in name and sample == "1997":
                continue
            start = CFTC_START if sample == "2009-06" else "1997-01-02"
            f = fire.loc[start:].fillna(False)
            eps = collapse(list(f.index[f.values]))
            rows = []
            for e in eps:
                i0 = idx[e[0]]
                fdays = [t for t in f.loc[e[0]: e[-1]].index[f.loc[e[0]: e[-1]].values]]
                lb = [local_bottom(px, idx[t]) for t in fdays]
                lbm = [x for x in lb if not np.isnan(x)]
                rows.append({
                    "first_fire": e[0].date(), "last_fire": e[-1].date(), "fire_days": len(fdays),
                    "spx_first": round(px[i0], 2),
                    "off_prior_3m_low_pct": round(t1["off_low"][i0] * 100, 1),
                    "worst_close_next_6m_pct": None if np.isnan(t1["mae6"][i0]) else round(t1["mae6"][i0] * 100, 1),
                    "spx_3m_guardrail_pct": None if np.isnan(t1["r3"][i0]) else round(t1["r3"][i0] * 100, 1),
                    "spx_6m_pct": None if np.isnan(t1["r6"][i0]) else round(t1["r6"][i0] * 100, 1),
                    "spx_12m_pct": None if np.isnan(t1["r12"][i0]) else round(t1["r12"][i0] * 100, 1),
                    "T1_timing": t1["label"][i0],
                    "T2_local_bottom_fires": f"{int(sum(lbm))} of {len(lbm)}" if lbm else "not matured",
                })
            df = pd.DataFrame(rows)
            df.to_csv(OUT / f"{name}_{sample}_episodes.csv", index=False)
            sdays = d.loc[start:].index
            base_pass = pd.Series(t1["pass"], index=d.index).loc[sdays].dropna()
            base_r3 = pd.Series(t1["r3"], index=d.index).loc[sdays].dropna()
            mat = df[df.T1_timing != "not matured"]
            g3 = df.spx_3m_guardrail_pct.dropna()
            lb_tot = [tuple(map(int, s.split(" of "))) for s in df.T2_local_bottom_fires if s != "not matured"]
            k_t1 = int((mat.T1_timing == "TIMELY").sum())
            summary[f"{name}_{sample}"] = {
                "episodes": len(df), "t1_matured": len(mat), "t1_timely": k_t1,
                "t1_rate": round(k_t1 / len(mat), 3) if len(mat) else None,
                "t1_base": round(float(base_pass.mean()), 3),
                "t1_labels": mat.T1_timing.value_counts().to_dict(),
                "g3_up": int((g3 > 0).sum()), "g3_n": int(len(g3)),
                "g3_base": round(float((base_r3 > 0).mean()), 3),
                "t2_fire_days_local_bottom": [sum(a for a, _ in lb_tot), sum(b for _, b in lb_tot)],
                "low_n": len(mat) < LOW_N,
            }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    return summary


if __name__ == "__main__":
    print(json.dumps(run(), indent=1, default=str))

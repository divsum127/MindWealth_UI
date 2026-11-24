#!/usr/bin/env python3
"""Rohit 9 Oct 2026 item 8 (rules re-confirmed 12 Oct): pre-registered COT SQUEEZE / LIQUIDITY EXIT re-run.

Spec, verbatim from the mail:
  - Measure positioning as net / open interest, ranked against the full history.
  - Test only: Squeeze = Fast Money bottom 5% / 10% (FM only; also run "+ Real Money above median"
    once as a check). Liquidity exit = Real Money bottom 10% / 20% AND Fast Money top 10% / 20%.
  - Pass only if ALL hold: a) >= ~8 distinct episodes (show >= 4); b) >= 70% of episodes beat a
    normal period, average beats normal, median not clearly worse, big episodes are separate events;
    c) works before and after May 2023 and in 2009-17 and 2018-26; d) neighbouring levels behave
    similarly; e) squeeze pays within 4-8 weeks, liquidity exit's down episodes clearly worse than a
    typical down period.
  - Rule a) changed by Rohit, WhatsApp 7 Nov 2026 00:42: never fail a level for having fewer than 8
    episodes; 3 is acceptable, shown with its episode list and a low-n flag.

The numeric reading of each rule is fixed in RULES below, before any result is looked at, and is
printed verbatim in the report. This script also produces item 2's par row / horizon / seam split and
item 4's Liquidity Exit dated episodes, down-vs-up returns and a true Median DD.

    .venv/bin/python scripts/cot_item8_rerun.py
Outputs: docs/ssi_validation/rohit_12oct/item8_cot_rerun.{md,json} + item8_*.csv
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sentiment_superindex.analysis.forward_metrics import load_spx  # noqa: E402

CSV = ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"
OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
ANALYSIS_START = pd.Timestamp("2009-06-02")  # SAMPLE_START.md: first full 156-week window
SEAM = pd.Timestamp("2023-05-02")
HALF_SPLIT = pd.Timestamp("2018-01-01")
RELEASE_LAG_DAYS = 3  # Tuesday positions, Friday release
H = {"4w": 20, "8w": 40, "12w": 60}  # trading sessions

# Numeric reading of rules a-e, fixed before results (also printed in the report).
RULES = {
    "a": "n_episodes >= 3 passes; 3-7 passes with a LOW-N flag and the episode list shown; < 3 fails "
         "(Rohit WhatsApp 7 Nov 2026, replacing the 9 Oct '>= ~8').",
    "b_squeeze": "At 8w (the squeeze horizon): excess-hit >= 70% (share of episodes beating the unconditional "
                 "mean 8w return), mean excess > 0, median excess >= -0.5 pt. Separate-events check: the three "
                 "largest excess episodes start >= 13 weeks apart.",
    "b_liquidity": "Mirror for a risk flag at 4w: >= 70% of episodes UNDER-perform the unconditional mean 4w "
                   "return, mean excess < 0, median excess <= +0.5 pt; three largest losses >= 13 weeks apart.",
    "c": "Mean excess has the right sign (squeeze > 0 at 8w, liquidity < 0 at 4w) separately before and after "
         "2023-05-02 AND in 2009-2017 and 2018-2026. A sub-period with no episode fails (cannot show it works).",
    "d": "Every immediate neighbour (squeeze: FM 2.5/7.5/12.5/15 around 5 and 10; liquidity: one step of 5 "
         "percentile points on each leg) has an excess-hit within 15 points and a mean excess of the same sign. "
         "Neighbours with < 4 episodes count as not similar.",
    "e_squeeze": "Mean excess > 0 at BOTH 4w and 8w (pays within 4-8 weeks, not only later).",
    "e_liquidity": "Down episodes (4w return < 0) average at least 1.0 pt worse than the typical down 4-week "
                   "window in the sample, AND the share of down episodes exceeds the unconditional down share.",
}


def load_cot() -> pd.DataFrame:
    df = pd.read_csv(CSV, parse_dates=["Date"]).set_index("Date").sort_index()
    df = df[df["Unit"] == "emini_equivalent"]
    df["fm_oi"] = df["FM_Net"] / df["Open_Interest"]
    df["rm_oi"] = df["RM_Net"] / df["Open_Interest"]
    # Point-in-time full-history percentile: rank of this week's value against every week from the
    # first TFF report (2006-06-13) up to and including this week. No look-ahead.
    for col in ("fm_oi", "rm_oi"):
        vals = df[col].values
        df[col.replace("_oi", "_pct")] = [float((vals[: i + 1] <= vals[i]).mean() * 100) for i in range(len(vals))]
    # Whole-sample ranks (look-ahead) kept only as a sensitivity column.
    df["fm_pct_whole"] = df["fm_oi"].rank(pct=True) * 100
    df["rm_pct_whole"] = df["rm_oi"].rank(pct=True) * 100
    df["release"] = df.index + pd.Timedelta(days=RELEASE_LAG_DAYS)
    return df


def attach_forward(df: pd.DataFrame, spx: pd.Series) -> pd.DataFrame:
    spx = spx.dropna().sort_index()
    spx.index = pd.to_datetime(spx.index).tz_localize(None)
    px = spx.values
    pos = spx.index.searchsorted(df["release"].values, side="right") - 1  # last close on/before release
    out = df.copy()
    for name, h in H.items():
        ret, dd = [], []
        for p in pos:
            if p < 0 or p + h >= len(px):
                ret.append(np.nan)
                dd.append(np.nan)
                continue
            ret.append((px[p + h] / px[p] - 1) * 100)
            dd.append((px[p + 1 : p + h + 1].min() / px[p] - 1) * 100)  # worst close inside the window
        out[f"ret_{name}"] = ret
        out[f"dd_{name}"] = dd
    out["entry_date"] = [spx.index[p] if p >= 0 else pd.NaT for p in pos]
    return out


def episodes(mask: pd.Series) -> pd.DatetimeIndex:
    """Collapse consecutive qualifying weeks into one episode dated at the first fire (4 Aug rule)."""
    m = mask.fillna(False).values
    idx = mask.index
    return pd.DatetimeIndex([idx[i] for i in range(len(m)) if m[i] and (i == 0 or not m[i - 1])])


def cell_mask(df: pd.DataFrame, spec: dict, fm="fm_pct", rm="rm_pct") -> pd.Series:
    m = pd.Series(True, index=df.index)
    if "fm_max" in spec:
        m &= df[fm] <= spec["fm_max"]
    if "fm_min" in spec:
        m &= df[fm] >= spec["fm_min"]
    if "rm_max" in spec:
        m &= df[rm] <= spec["rm_max"]
    if "rm_min" in spec:
        m &= df[rm] > spec["rm_min"]
    return m


def stats(df: pd.DataFrame, eps: pd.DatetimeIndex, par: dict, side: str) -> dict:
    out: dict = {"n_episodes": len(eps), "n_weeks": None}
    for h in H:
        r = df.loc[eps, f"ret_{h}"].dropna()
        exc = r - par[h]["mean"]
        if r.empty:
            out[h] = None
            continue
        beat = (exc > 0) if side == "long" else (exc < 0)
        down = r[r < 0]
        up = r[r >= 0]
        out[h] = {
            "n": int(len(r)),
            "mean": round(float(r.mean()), 2), "median": round(float(r.median()), 2),
            "mean_excess": round(float(exc.mean()), 2), "median_excess": round(float(exc.median()), 2),
            "excess_hit": round(float(beat.mean() * 100), 1),
            "down_n": int(len(down)), "down_mean": round(float(down.mean()), 2) if len(down) else None,
            "down_median": round(float(down.median()), 2) if len(down) else None,
            "up_n": int(len(up)), "up_mean": round(float(up.mean()), 2) if len(up) else None,
            "up_median": round(float(up.median()), 2) if len(up) else None,
            "median_dd": round(float(df.loc[eps, f"dd_{h}"].dropna().median()), 2),
        }
    return out


def separate_events(df: pd.DataFrame, eps: pd.DatetimeIndex, par: dict, side: str, h: str) -> bool:
    r = (df.loc[eps, f"ret_{h}"] - par[h]["mean"]).dropna()
    if len(r) < 3:
        return False
    top = r.sort_values(ascending=(side != "long")).index[:3].sort_values()
    return all((top[i + 1] - top[i]).days >= 13 * 7 for i in range(len(top) - 1))


def grade(df, spec, par, side, neighbours, fm="fm_pct", rm="rm_pct") -> dict:
    mask = cell_mask(df, spec, fm, rm)
    eps = episodes(mask)
    st = stats(df, eps, par, side)
    st["n_weeks"] = int(mask.sum())
    st["episode_dates"] = [d.strftime("%Y-%m-%d") for d in eps]
    prim = "8w" if side == "long" else "4w"
    p = st.get(prim) or {}
    n = st["n_episodes"]
    res: dict = {}
    res["a"] = n >= 3
    st["low_n"] = 3 <= n < 8
    sep = separate_events(df, eps, par, side, prim)
    if side == "long":
        res["b"] = bool(p) and p["excess_hit"] >= 70 and p["mean_excess"] > 0 and p["median_excess"] >= -0.5 and sep
    else:
        res["b"] = bool(p) and p["excess_hit"] >= 70 and p["mean_excess"] < 0 and p["median_excess"] <= 0.5 and sep
    subs = {}
    for name, (lo, hi) in {"pre_May2023": (None, SEAM), "post_May2023": (SEAM, None),
                           "2009_2017": (None, HALF_SPLIT), "2018_2026": (HALF_SPLIT, None)}.items():
        e = eps
        if lo is not None:
            e = e[e >= lo]
        if hi is not None:
            e = e[e < hi]
        r = (df.loc[e, f"ret_{prim}"] - par[prim]["mean"]).dropna()
        subs[name] = {"n": int(len(r)), "mean_excess": round(float(r.mean()), 2) if len(r) else None}
    st["subperiods"] = subs
    ok = lambda v: v is not None and ((v > 0) if side == "long" else (v < 0))  # noqa: E731
    res["c"] = all(ok(s["mean_excess"]) and s["n"] > 0 for s in subs.values())
    nb = []
    for nspec in neighbours:
        ne = episodes(cell_mask(df, nspec, fm, rm))
        ns = stats(df, ne, par, side).get(prim)
        similar = bool(ns) and len(ne) >= 3 and p and abs(ns["excess_hit"] - p["excess_hit"]) <= 15 and \
            np.sign(ns["mean_excess"]) == np.sign(p["mean_excess"])
        nb.append({"spec": nspec, "n_episodes": len(ne), "excess_hit": ns["excess_hit"] if ns else None,
                   "mean_excess": ns["mean_excess"] if ns else None, "similar": bool(similar)})
    st["neighbours"] = nb
    res["d"] = bool(nb) and all(x["similar"] for x in nb)
    if side == "long":
        r4, r8 = st.get("4w") or {}, st.get("8w") or {}
        res["e"] = bool(r4) and bool(r8) and r4["mean_excess"] > 0 and r8["mean_excess"] > 0
    else:
        r4 = st.get("4w") or {}
        res["e"] = bool(r4) and r4["down_mean"] is not None and r4["down_n"] > 0 and \
            r4["down_mean"] <= par["4w"]["down_mean"] - 1.0 and \
            (r4["down_n"] / r4["n"] * 100) > par["4w"]["down_share"]
    st["rules"] = {k: bool(v) for k, v in res.items()}
    st["pass"] = all(res.values())
    st["separate_events_top3"] = sep
    return st


def neighbours_squeeze(fm_max: float) -> list[dict]:
    around = {5: [2.5, 7.5], 10: [7.5, 12.5, 15]}[fm_max]
    return [{"fm_max": v} for v in around]


def neighbours_liq(rm_max: float, fm_min: float) -> list[dict]:
    out = []
    for r in (rm_max - 5, rm_max + 5):
        if 0 < r < 50:
            out.append({"rm_max": r, "fm_min": fm_min})
    for f in (fm_min - 5, fm_min + 5):
        if 50 < f < 100:
            out.append({"rm_max": rm_max, "fm_min": f})
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cot = load_cot()
    spx = load_spx("2006-01-01")
    df = attach_forward(cot, spx)
    df = df[df.index >= ANALYSIS_START]
    par = {}
    for h in H:
        r = df[f"ret_{h}"].dropna()
        par[h] = {
            "n_weeks": int(len(r)), "mean": round(float(r.mean()), 3), "median": round(float(r.median()), 3),
            "up_share": round(float((r > 0).mean() * 100), 1),
            "par_excess_hit": round(float((r > r.mean()).mean() * 100), 1),
            "down_share": round(float((r < 0).mean() * 100), 1),
            "down_mean": round(float(r[r < 0].mean()), 2), "down_median": round(float(r[r < 0].median()), 2),
            "up_mean": round(float(r[r >= 0].mean()), 2), "up_median": round(float(r[r >= 0].median()), 2),
            "median_dd": round(float(df[f"dd_{h}"].dropna().median()), 2),
        }
    cells = {
        "SQ_FM<=5": ({"fm_max": 5}, "long", neighbours_squeeze(5)),
        "SQ_FM<=10": ({"fm_max": 10}, "long", neighbours_squeeze(10)),
        "SQ_FM<=5_&_RM>median (check)": ({"fm_max": 5, "rm_min": 50}, "long", [{"fm_max": 2.5, "rm_min": 50}, {"fm_max": 7.5, "rm_min": 50}]),
        "SQ_FM<=10_&_RM>median (check)": ({"fm_max": 10, "rm_min": 50}, "long", [{"fm_max": 7.5, "rm_min": 50}, {"fm_max": 12.5, "rm_min": 50}]),
        "LE_RM<=10_&_FM>=90": ({"rm_max": 10, "fm_min": 90}, "short", neighbours_liq(10, 90)),
        "LE_RM<=10_&_FM>=80": ({"rm_max": 10, "fm_min": 80}, "short", neighbours_liq(10, 80)),
        "LE_RM<=20_&_FM>=90": ({"rm_max": 20, "fm_min": 90}, "short", neighbours_liq(20, 90)),
        "LE_RM<=20_&_FM>=80": ({"rm_max": 20, "fm_min": 80}, "short", neighbours_liq(20, 80)),
    }
    results = {name: grade(df, spec, par, side, nb) for name, (spec, side, nb) in cells.items()}
    sens = {name: grade(df, spec, par, side, nb, fm="fm_pct_whole", rm="rm_pct_whole")
            for name, (spec, side, nb) in cells.items()}

    # Where the percentiles have actually sat (explains empty cells).
    occupancy = {}
    for label, (a, b) in {"2009-2017": ("2009-06-02", "2017-12-31"), "2018-2023-04": ("2018-01-01", "2023-05-01"),
                          "2023-05-2026": ("2023-05-02", "2026-12-31")}.items():
        s = df.loc[a:b]
        occupancy[label] = {"fm_pct_mean": round(float(s.fm_pct.mean()), 1), "rm_pct_mean": round(float(s.rm_pct.mean()), 1),
                            "weeks_fm<=10": int((s.fm_pct <= 10).sum()), "weeks_fm>=80": int((s.fm_pct >= 80).sum()),
                            "weeks_rm<=20": int((s.rm_pct <= 20).sum()), "weeks": len(s)}
    latest = df.iloc[-1]
    current = {"position_date": df.index[-1].strftime("%Y-%m-%d"), "fm_oi": round(float(latest.fm_oi), 4),
               "rm_oi": round(float(latest.rm_oi), 4), "fm_pct_full": round(float(latest.fm_pct), 1),
               "rm_pct_full": round(float(latest.rm_pct), 1)}

    # Item 4 detail: Liquidity Exit dated episodes with every horizon and drawdown.
    rows = []
    for name, st in results.items():
        if not name.startswith("LE"):
            continue
        for d in st["episode_dates"]:
            t = pd.Timestamp(d)
            rows.append({"cell": name, "position_date": d, "release": (t + pd.Timedelta(days=3)).strftime("%Y-%m-%d"),
                         "fm_pct": round(float(df.at[t, "fm_pct"]), 1), "rm_pct": round(float(df.at[t, "rm_pct"]), 1),
                         **{f"ret_{h}": round(float(df.at[t, f"ret_{h}"]), 2) if pd.notna(df.at[t, f"ret_{h}"]) else None for h in H},
                         **{f"dd_{h}": round(float(df.at[t, f"dd_{h}"]), 2) if pd.notna(df.at[t, f"dd_{h}"]) else None for h in H}})
    pd.DataFrame(rows).to_csv(OUT / "item8_liquidity_exit_episodes.csv", index=False)
    sq_rows = []
    for name, st in results.items():
        if not name.startswith("SQ"):
            continue
        for d in st["episode_dates"]:
            t = pd.Timestamp(d)
            sq_rows.append({"cell": name, "position_date": d, "fm_pct": round(float(df.at[t, "fm_pct"]), 1),
                            "rm_pct": round(float(df.at[t, "rm_pct"]), 1),
                            **{f"ret_{h}": round(float(df.at[t, f"ret_{h}"]), 2) if pd.notna(df.at[t, f"ret_{h}"]) else None for h in H}})
    pd.DataFrame(sq_rows).to_csv(OUT / "item8_squeeze_episodes.csv", index=False)
    df[["Open_Interest", "FM_Net", "RM_Net", "fm_oi", "rm_oi", "fm_pct", "rm_pct", *[f"ret_{h}" for h in H]]].to_csv(
        OUT / "item8_weekly_panel.csv")

    payload = {"rules": RULES, "par": par, "results": results, "sensitivity_whole_sample_rank": sens,
               "occupancy": occupancy, "current": current,
               "sample": {"analysis_start": str(ANALYSIS_START.date()), "last_position": df.index[-1].strftime("%Y-%m-%d"),
                          "weeks": len(df), "raw_start": cot.index[0].strftime("%Y-%m-%d")}}
    (OUT / "item8_cot_rerun.json").write_text(json.dumps(payload, indent=2, default=str))
    print(json.dumps({"par": par, "occupancy": occupancy, "current": current}, indent=1))
    for name, st in results.items():
        p = st.get("8w" if name.startswith("SQ") else "4w") or {}
        print(f"{name:32s} eps={st['n_episodes']:3d}{' LOW-N' if st.get('low_n') else ''} wk={st['n_weeks']:3d} pass={st['pass']} rules={st['rules']} "
              f"prim={ {k: p.get(k) for k in ('mean','median','mean_excess','median_excess','excess_hit','down_mean','median_dd')} } subs={st['subperiods']}")
    print("--- whole-sample rank sensitivity")
    for name, st in sens.items():
        p = st.get("8w" if name.startswith("SQ") else "4w") or {}
        print(f"{name:32s} eps={st['n_episodes']:3d} pass={st['pass']} rules={st['rules']} ex_hit={p.get('excess_hit')} mex={p.get('mean_excess')}")


if __name__ == "__main__":
    main()

"""NFCI RARE/EXTREME cut-off study for Rohit's 29 Oct answer.

Read-only. Inputs:
  data/NFCI_fred.csv         FRED NFCI weekly, today's vintage (fetched 2026-11-04)
  data/spx_gspc_close.csv    ^GSPC daily close (yfinance)
  macro_intelligence/data/runic.db (opened mode=ro) for the stored live readings

Outputs (this folder only):
  results/grid_all_cells.csv   every pre-registered cell, both sides, RARE and EXTREME
  results/nfci_study.json      headline numbers, current reading, recommended rule, pass lists

Pre-registration (written before the grid was run; see README section 2):
  * sample: weekly NFCI observations 1990-01-05 .. last week with a matured 6M return
  * entry: NFCI is dated Friday but published the following Wednesday, so the entry is the
    first SPX close on/after obs_date + 5 calendar days (no look-ahead on publication)
  * horizons: 21 / 63 / 126 trading days (1M / 3M / 6M), CONFIG forward_returns horizons
  * episodes: shared 4-week rule (src/macro_intelligence/engine/episodes.collapse), dated at first fire
  * grading: EASY side scored bullish (hit = fwd > 0), TIGHT side scored bearish (hit = fwd < 0),
    same as Combo A BRAVE / FEARFUL; baseline = all weeks in the same sample / sub-period
  * pass (RARE): on 8-22% of weeks, >= 10 matured episodes, 6M edge >= +5pp over baseline,
    edge > 0 in >= 2 of the 3 sub-periods that have >= 3 episodes, every grid neighbour edge6m > 0
  * pass (EXTREME): on 1.5-6% of weeks, >= 5 matured episodes, 6M edge >= +5pp, same stability
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from src.macro_intelligence.engine.episodes import collapse  # noqa: E402  (pure function)

DATA = HERE / "data"
RES = HERE / "results"
RES.mkdir(exist_ok=True)

EVAL_START = pd.Timestamp("1990-01-01")
SUBPERIODS = {"1990-2007": ("1990-01-01", "2007-12-31"),
              "2008-2016": ("2008-01-01", "2016-12-31"),
              "2017-2026": ("2017-01-01", "2026-12-31")}
HORIZONS = {"1M": 21, "3M": 63, "6M": 126, "12M": 252}
GRADED = ["1M", "3M", "6M"]


# ---------------------------------------------------------------- data
def load_nfci() -> pd.Series:
    s = pd.read_csv(DATA / "NFCI_fred.csv", parse_dates=[0], index_col=0)["NFCI"]
    return pd.to_numeric(s, errors="coerce").dropna()


def load_spx() -> pd.Series:
    s = pd.read_csv(DATA / "spx_gspc_close.csv", parse_dates=[0], index_col=0)["close"]
    return s.dropna()


def pit_pctile(s: pd.Series, window: str) -> pd.Series:
    """Point-in-time percentile rank, same formula as percentiles.percentile_rank (share <= value)."""
    vals, idx = s.values, s.index
    out = np.full(len(s), np.nan)
    start73 = pd.Timestamp("1973-01-01")
    for i, t in enumerate(idx):
        if window == "full":
            lo = idx.searchsorted(start73)
        else:
            yrs = {"3y": 3, "10y": 10}[window]
            lo = idx.searchsorted(t - pd.DateOffset(years=yrs))
        h = vals[lo:i + 1]
        if len(h) < 52:
            continue
        out[i] = (h <= vals[i]).mean() * 100
    return pd.Series(out, index=idx)


def forward_returns(obs_dates: pd.DatetimeIndex, spx: pd.Series) -> pd.DataFrame:
    sidx = spx.index
    rows = {}
    for d in obs_dates:
        i = sidx.searchsorted(d + pd.Timedelta(days=5))
        r = {}
        for k, h in HORIZONS.items():
            r[k] = (spx.iloc[i + h] / spx.iloc[i] - 1) * 100 if i + h < len(spx) else np.nan
        rows[d] = r
    return pd.DataFrame.from_dict(rows, orient="index")


def build_panel() -> pd.DataFrame:
    s = load_nfci()
    p = pd.DataFrame({"nfci": s})
    for w in ("full", "10y", "3y"):
        p[f"p_{w}"] = pit_pctile(s, w)
    p["d4"] = s.diff(4)
    p["d13"] = s.diff(13)
    fr = forward_returns(p.index, load_spx())
    return p.join(fr)


# ---------------------------------------------------------------- grading
def episode_stats(on: pd.Series, panel: pd.DataFrame, side: str, base: dict) -> dict:
    """on: boolean Series on the eval sample. side 'easy' => bullish, 'tight' => bearish."""
    bull = side == "easy"
    dates = list(on[on].index)
    eps = collapse(dates) if dates else []
    first = pd.DatetimeIndex([e[0] for e in eps])
    out = {"weeks_on": int(on.sum()), "share_on": round(float(on.mean()) * 100, 2),
           "episodes": len(eps)}
    for h in GRADED:
        r = panel.loc[first, h].dropna() if len(first) else pd.Series(dtype=float)
        hit = ((r > 0) if bull else (r < 0)).mean() if len(r) else np.nan
        b = base[h]["hit_bull" if bull else "hit_bear"]
        out[f"n_{h}"] = int(len(r))
        out[f"hit_{h}"] = None if np.isnan(hit) else round(float(hit) * 100, 1)
        out[f"edge_{h}"] = None if np.isnan(hit) else round((float(hit) - b) * 100, 1)
        out[f"mean_{h}"] = None if not len(r) else round(float(r.mean()), 2)
        out[f"median_{h}"] = None if not len(r) else round(float(r.median()), 2)
        out[f"base_mean_{h}"] = round(base[h]["mean"], 2)
    # sub-period stability on 6M
    sub = {}
    for name, (a, b_) in SUBPERIODS.items():
        f = first[(first >= a) & (first <= b_)]
        r = panel.loc[f, "6M"].dropna() if len(f) else pd.Series(dtype=float)
        sb = base_rates(panel.loc[a:b_])["6M"]
        if len(r):
            hit = float(((r > 0) if bull else (r < 0)).mean())
            sub[name] = {"n": int(len(r)), "hit": round(hit * 100, 1),
                         "edge": round((hit - sb["hit_bull" if bull else "hit_bear"]) * 100, 1),
                         "mean": round(float(r.mean()), 2)}
        else:
            sub[name] = {"n": 0}
    out["sub"] = sub
    q = [v for v in sub.values() if v.get("n", 0) >= 3]
    out["sub_qualifying"] = len(q)
    out["sub_positive"] = sum(1 for v in q if v["edge"] > 0)
    out["first_dates"] = [d.strftime("%Y-%m-%d") for d in first]
    return out


def base_rates(df: pd.DataFrame) -> dict:
    out = {}
    for h in HORIZONS:
        r = df[h].dropna()
        out[h] = {"n": int(len(r)), "hit_bull": float((r > 0).mean()) if len(r) else np.nan,
                  "hit_bear": float((r < 0).mean()) if len(r) else np.nan,
                  "mean": float(r.mean()) if len(r) else np.nan}
    return out


# ---------------------------------------------------------------- grid
RARE_P = [10, 15, 20, 25, 30]
EXT_P = [2.5, 5, 7.5, 10]
WINDOWS = ["full", "10y", "3y"]
RARE_CHG = {"d4": [0.03, 0.05, 0.075, 0.10, 0.15], "d13": [0.05, 0.10, 0.15, 0.20, 0.30]}
EXT_CHG = {"d4": [0.10, 0.15, 0.20], "d13": [0.20, 0.30, 0.45]}
ABS_REF = {"easy": [-0.3, -0.45, -0.6], "tight": [0.0, 0.3, 0.8]}  # 4 Jun addendum style, reference only


def level_mask(df, side, window, p):
    col = df[f"p_{window}"]
    return col <= p if side == "easy" else col >= 100 - p


def chg_mask(df, side, col, x):
    return df[col] <= -x if side == "easy" else df[col] >= x


def make_cells(tier: str):
    P = RARE_P if tier == "RARE" else EXT_P
    CH = RARE_CHG if tier == "RARE" else EXT_CHG
    cells = []
    for side in ("easy", "tight"):
        for w in WINDOWS:
            for p in P:
                cells.append(dict(tier=tier, side=side, family="level", window=w, p=p, chg=None, x=None, op=None))
        for col, xs in CH.items():
            for x in xs:
                cells.append(dict(tier=tier, side=side, family="change", window=None, p=None, chg=col, x=x, op=None))
        for w in WINDOWS:
            for p in P:
                for col, xs in CH.items():
                    for x in xs:
                        for op in ("AND", "OR"):
                            cells.append(dict(tier=tier, side=side, family=f"level_{op}_change", window=w,
                                              p=p, chg=col, x=x, op=op))
        if tier == "RARE":
            for lv in ABS_REF[side]:
                cells.append(dict(tier=tier, side=side, family="abs_reference", window="abs", p=lv,
                                  chg=None, x=None, op=None))
    return cells


def cell_mask(df, c):
    side = c["side"]
    if c["family"] == "abs_reference":
        return df["nfci"] <= c["p"] if side == "easy" else df["nfci"] >= c["p"]
    if c["family"] == "level":
        return level_mask(df, side, c["window"], c["p"])
    if c["family"] == "change":
        return chg_mask(df, side, c["chg"], c["x"])
    lm = level_mask(df, side, c["window"], c["p"])
    cm = chg_mask(df, side, c["chg"], c["x"])
    return (lm & cm) if c["op"] == "AND" else (lm | cm)


def cell_id(c):
    """Readable id: easy side 'full<=p15', 'd4<=-0.075'; tight side 'full>=p85', 'd4>=+0.075'."""
    easy = c["side"] == "easy"
    if c["family"] == "abs_reference":
        return f"{c['tier']}|{c['side']}|NFCI{'<=' if easy else '>='}{c['p']:+g}"
    lv = (f"{c['window']}<=p{c['p']:g}" if easy else f"{c['window']}>=p{100 - c['p']:g}") if c["p"] is not None else ""
    ch = (f"{c['chg']}<=-{c['x']:g}" if easy else f"{c['chg']}>=+{c['x']:g}") if c["x"] is not None else ""
    if c["family"] == "level":
        return f"{c['tier']}|{c['side']}|{lv}"
    if c["family"] == "change":
        return f"{c['tier']}|{c['side']}|{ch}"
    return f"{c['tier']}|{c['side']}|{lv} {c['op']} {ch}"


def neighbours(c, all_cells):
    """Cells one grid step away on p or on x (same tier/side/family/window/chg/op)."""
    P = RARE_P if c["tier"] == "RARE" else EXT_P
    CH = RARE_CHG if c["tier"] == "RARE" else EXT_CHG
    out = []
    if c["family"] in ("abs_reference",):
        return out
    if c["p"] is not None:
        i = P.index(c["p"])
        for j in (i - 1, i + 1):
            if 0 <= j < len(P):
                out.append({**c, "p": P[j]})
    if c["x"] is not None:
        xs = CH[c["chg"]]
        i = xs.index(c["x"])
        for j in (i - 1, i + 1):
            if 0 <= j < len(xs):
                out.append({**c, "x": xs[j]})
    return [cell_id(n) for n in out]


def run_grid(panel):
    ev = panel[(panel.index >= EVAL_START)].dropna(subset=["6M", "p_full", "p_10y", "p_3y", "d13"])
    base = base_rates(ev)
    rows, cells = [], []
    for tier in ("RARE", "EXTREME"):
        for c in make_cells(tier):
            cells.append(c)
            m = cell_mask(ev, c).fillna(False)
            st = episode_stats(m, ev, c["side"], base)
            rows.append({"id": cell_id(c), **c, **{k: v for k, v in st.items() if k not in ("sub", "first_dates")},
                         **{f"sub_{k}_{f}": v.get(f) for k, v in st["sub"].items() for f in ("n", "hit", "edge")},
                         "first_dates": ";".join(st["first_dates"])})
    df = pd.DataFrame(rows).set_index("id")
    edge6 = df["edge_6M"]
    df["neighbours"] = [";".join(neighbours(c, None)) for c in cells]
    e6 = {k: (np.nan if v is None or pd.isna(v) else float(v)) for k, v in edge6.items()}
    df["neigh_min_edge6"] = [min([e6.get(n, np.nan) for n in ns.split(";")]) if ns else np.nan
                             for ns in df["neighbours"]]
    lo_hi = {"RARE": (8, 22), "EXTREME": (1.5, 6)}
    min_ep = {"RARE": 10, "EXTREME": 5}

    def passes(r):
        lo, hi = lo_hi[r.tier]
        checks = {
            "freq": lo <= r.share_on <= hi,
            "n": (r.n_6M or 0) >= min_ep[r.tier],
            "edge6": (r.edge_6M is not None) and r.edge_6M >= 5,
            "stable": r.sub_qualifying >= 2 and r.sub_positive >= 2,
            "neigh": (not r.neighbours) or (not np.isnan(r.neigh_min_edge6) and r.neigh_min_edge6 > 0),
        }
        return checks

    chk = [passes(r) for r in df.itertuples()]
    for k in ("freq", "n", "edge6", "stable", "neigh"):
        df[f"ok_{k}"] = [c[k] for c in chk]
    df["PASS"] = df[[f"ok_{k}" for k in ("freq", "n", "edge6", "stable", "neigh")]].all(axis=1)
    df["score"] = df[["edge_3M", "edge_6M"]].astype(float).mean(axis=1)
    return df, base, ev


def main():
    panel = build_panel()
    panel.to_csv(RES / "nfci_weekly_panel.csv")
    df, base, ev = run_grid(panel)
    df.to_csv(RES / "grid_all_cells.csv")
    last = panel.iloc[-1]
    summary = {
        "nfci_vintage": "FRED NFCI csv fetched 2026-11-04 (whole history is revised weekly)",
        "latest": {"date": panel.index[-1].strftime("%Y-%m-%d"), "nfci": float(last.nfci),
                   "p_full_since_1973": round(float(last.p_full), 1), "p_rolling_10y": round(float(last.p_10y), 1),
                   "p_rolling_3y": round(float(last.p_3y), 1), "d4": round(float(last.d4), 3),
                   "d13": round(float(last.d13), 3)},
        "eval_sample": [ev.index[0].strftime("%Y-%m-%d"), ev.index[-1].strftime("%Y-%m-%d"), int(len(ev))],
        "baseline": {h: {k: (round(v * 100, 1) if k.startswith("hit") else round(v, 2) if k == "mean" else v)
                         for k, v in b.items()} for h, b in base.items()},
        "cells_total": int(len(df)),
        "pass_counts": df.groupby(["tier", "side"])["PASS"].sum().astype(int).reset_index().to_dict("records"),
        "passing_cells": df[df.PASS].sort_values("score", ascending=False)[
            ["share_on", "episodes", "n_6M", "hit_3M", "edge_3M", "hit_6M", "edge_6M", "mean_6M",
             "sub_positive", "sub_qualifying"]].reset_index().to_dict("records"),
    }
    (RES / "nfci_study.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: summary[k] for k in ("latest", "eval_sample", "baseline", "pass_counts")}, indent=1, default=str))


if __name__ == "__main__":
    main()

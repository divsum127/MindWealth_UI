"""A+ Early Warning test (Rohit 29 Oct): GSR 4w change x HY 4w widening, weekly Friday evaluation.

Read-only on macro_intelligence/data/runic.db. Writes only into this folder.
Run:  .venv/bin/python docs/ssi_validation/rohit_29oct_runic/a_plus/a_plus_grid.py
"""
from __future__ import annotations

import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
DB = REPO / "macro_intelligence" / "data" / "runic.db"
CACHE = HERE / "_cache"
CACHE.mkdir(exist_ok=True)

GAP_WEEKS = 4  # src/macro_intelligence/engine/episodes.py GAP_WEEKS
HORIZONS = {"2W": 10, "1M": 21, "3M": 63, "6M": 126}
GSR_GRID = [5.0, 6.0, 8.0, 10.0]
HY_GRID = [20, 30, 40, 50]
GSR_Z_GRID = [1.5, 2.0]
STRESS = {
    "2001 9/11": ("2001-08-15", "2001-10-15"),
    "2002 bear": ("2002-05-15", "2002-10-15"),
    "2008 GFC": ("2008-08-15", "2008-11-30"),
    "Aug 2011": ("2011-07-15", "2011-10-10"),
    "Aug 2015": ("2015-07-20", "2015-09-30"),
    "Jan 2016": ("2015-12-15", "2016-02-15"),
    "Q4 2018": ("2018-09-20", "2018-12-31"),
    "Mar 2020": ("2020-02-10", "2020-04-10"),
    "2022": ("2022-01-01", "2022-10-15"),
    "Aug 2024": ("2024-07-10", "2024-08-20"),
    "Mar-Apr 2025": ("2025-02-20", "2025-04-30"),
}
LEAD_DAYS = 28  # a fire up to 4 weeks before the window start counts as catching it


def collapse(dates, gap_weeks=GAP_WEEKS):
    """Same rule as src/macro_intelligence/engine/episodes.py::collapse (gap*7+10 days)."""
    limit = gap_weeks * 7 + 10
    out = []
    for t in sorted(pd.Timestamp(d) for d in dates):
        if out and (t - out[-1][-1]).days <= limit:
            out[-1].append(t)
        else:
            out.append([t])
    return out


def yclose(tk, start):
    p = CACHE / f"{tk.replace('^', '').replace('=', '')}.csv"
    if p.exists() and (pd.Timestamp.now() - pd.Timestamp(p.stat().st_mtime, unit="s")).days < 1:
        s = pd.read_csv(p, index_col=0, parse_dates=True).iloc[:, 0]
    else:
        d = yf.download(tk, start=start, progress=False, auto_adjust=False)
        s = d["Close"].iloc[:, 0] if isinstance(d.columns, pd.MultiIndex) else d["Close"]
        s.to_csv(p)
    s.index = pd.to_datetime(s.index).tz_localize(None)
    return s.dropna().astype(float)


def asof_change(s: pd.Series, dates: pd.DatetimeIndex, days: int, pct: bool):
    now = s.reindex(dates, method="ffill")
    prev = s.reindex(dates - pd.Timedelta(days=days), method="ffill").values
    return (now / prev - 1) * 100 if pct else (now - prev)


def load():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    hy = pd.read_sql("SELECT date, raw_value, signal_tier FROM daily_readings WHERE var_id='HY' ORDER BY date", con, parse_dates=["date"]).set_index("date")
    gsr_db = pd.read_sql("SELECT date, raw_value FROM daily_readings WHERE var_id='GSR' ORDER BY date", con, parse_dates=["date"]).set_index("date").raw_value.dropna()
    con.close()
    spx = yclose("^GSPC", "1996-01-01")
    gold, silver = yclose("GC=F", "2000-01-01"), yclose("SI=F", "2000-01-01")
    ratio = (gold / silver).dropna()
    return hy, gsr_db, spx, ratio


def build_weekly(hy, gsr_db, spx, ratio):
    fri = pd.date_range("2000-10-06", spx.index[-1], freq="W-FRI")
    hy_s = hy.raw_value.astype(float)
    w = pd.DataFrame(index=fri)
    w["gsr_level"] = ratio.reindex(fri, method="ffill")
    w["gsr_4w"] = asof_change(ratio, fri, 28, pct=True).values   # same 28-calendar-day rule as pull_all.calendar_pct_change
    w["gsr_4w_db"] = gsr_db.reindex(fri, method="ffill", tolerance=pd.Timedelta(days=6)).values
    w["hy"] = hy_s.reindex(fri, method="ffill").values
    w["hy_4w_bps"] = (asof_change(hy_s, fri, 28, pct=False) * 100).values
    # GSR z of the 4w change vs trailing 156 weeks (3y, matches GSR pctile_window rolling_3y)
    m = w.gsr_4w.rolling(156, min_periods=104).mean().shift(1)
    sd = w.gsr_4w.rolling(156, min_periods=104).std().shift(1)
    w["gsr_z"] = (w.gsr_4w - m) / sd
    # SPX entry = last close on/before Friday; forward = N trading days later
    pos = spx.index.searchsorted(fri, side="right") - 1
    w["spx"] = spx.values[pos]
    px = spx.values
    for h, n in HORIZONS.items():
        fwd = [px[p + n] / px[p] - 1 if p + n < len(px) else np.nan for p in pos]
        w[f"fwd_{h}"] = fwd
    w["mdd_3m"] = [px[p + 1:p + 64].min() / px[p] - 1 if p + 63 < len(px) else np.nan for p in pos]
    return w


def leg_masks(w, gsr_thr=None, gsr_z=None, hy_thr=30):
    g = (w.gsr_z >= gsr_z) if gsr_z is not None else (w.gsr_4w >= gsr_thr)
    h = w.hy_4w_bps >= hy_thr
    return g.fillna(False), h.fillna(False)


def fire_mask(g, h, mode):
    if mode == "AND":
        return g & h
    # 2-of-2 within a 2-week window: each leg true on at least one of Fridays t-2..t (14 days) and one leg true at t
    gw = g.rolling(3, min_periods=1).max().astype(bool)
    hw = h.rolling(3, min_periods=1).max().astype(bool)
    return gw & hw & (g | h)


def binom_p_ge(k, n, p):
    if n == 0:
        return float("nan")
    return float(sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def stats_for(dates, w, base):
    rows = w.loc[dates]
    out = {}
    for h in HORIZONS:
        r = rows[f"fwd_{h}"].dropna()
        n = len(r)
        k = int((r < 0).sum())
        out[h] = {
            "n": n, "down_rate": (k / n) if n else None, "base_down": base[h],
            "edge_pp": ((k / n) - base[h]) * 100 if n else None,
            "mean_pct": float(r.mean() * 100) if n else None, "median_pct": float(r.median() * 100) if n else None,
            "p_binom": binom_p_ge(k, n, base[h]) if n else None,
        }
    md = rows.mdd_3m.dropna()
    out["mdd_3m_mean_pct"] = float(md.mean() * 100) if len(md) else None
    out["mdd_3m_worst_pct"] = float(md.min() * 100) if len(md) else None
    out["mdd_3m_share_le_minus5"] = float((md <= -0.05).mean()) if len(md) else None
    return out


def stress_caught(fire_dates):
    caught = {}
    for name, (a, b) in STRESS.items():
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        hits = [d for d in fire_dates if a - pd.Timedelta(days=LEAD_DAYS) <= d <= b]
        caught[name] = hits[0].strftime("%Y-%m-%d") if hits else None
    return caught


def evaluate(w, base, base_sub, mask, label):
    fires = list(w.index[mask])
    eps = collapse(fires)
    starts = [e[0] for e in eps]
    years = (w.index[-1] - w.index[0]).days / 365.25
    res = {
        "cell": label, "fire_weeks": len(fires), "episodes": len(eps),
        "episodes_per_year": len(eps) / years, "fire_weeks_per_year": len(fires) / years,
        "episode_starts": [d.strftime("%Y-%m-%d") for d in starts],
        "episode_stats": stats_for(starts, w, base),
        "fire_week_stats": stats_for(fires, w, base),
        "stress_caught": stress_caught(fires),
    }
    sub = {}
    for name, (a, b) in SUBPERIODS.items():
        s2 = [d for d in starts if pd.Timestamp(a) <= d <= pd.Timestamp(b)]
        st = stats_for(s2, w, base_sub[name])
        sub[name] = {"episodes": len(s2), "3M_down": st["3M"]["down_rate"], "3M_base": base_sub[name]["3M"],
                     "1M_down": st["1M"]["down_rate"], "1M_base": base_sub[name]["1M"]}
    res["subperiods"] = sub
    return res


SUBPERIODS = {"2000-2009": ("2000-01-01", "2009-12-31"), "2010-2019": ("2010-01-01", "2019-12-31"), "2020-2026": ("2020-01-01", "2026-12-31")}


def base_rates(w, a=None, b=None):
    x = w if a is None else w.loc[a:b]
    return {h: float((x[f"fwd_{h}"].dropna() < 0).mean()) for h in HORIZONS}


def dbmf_check(w, spx):
    """Overwatch-spec A+ secondary check: HY widening AND DBMF 'short equity'.
    DBMF positions are not public as a series; proxy = rolling 63-trading-day beta of DBMF daily returns on SPX < 0
    (and a stricter z<0 of that beta vs its own 1y history). 2019-05+ only."""
    try:
        dbmf = yclose("DBMF", "2019-05-01")
    except Exception as e:  # pragma: no cover
        return {"error": str(e)}
    r = pd.concat([dbmf.pct_change(), spx.pct_change()], axis=1, join="inner").dropna()
    r.columns = ["d", "s"]
    beta = r.d.rolling(63).cov(r.s) / r.s.rolling(63).var()
    bz = (beta - beta.rolling(252, min_periods=126).mean()) / beta.rolling(252, min_periods=126).std()
    wk = w.loc["2019-08-01":].copy()
    wk["dbmf_beta"] = beta.reindex(wk.index, method="ffill").values
    wk["dbmf_beta_z"] = bz.reindex(wk.index, method="ffill").values
    out = {}
    for hy_thr in (20, 30):
        for lbl, m in {"beta<0": wk.dbmf_beta < 0, "beta<0 & beta_z<0": (wk.dbmf_beta < 0) & (wk.dbmf_beta_z < 0)}.items():
            mask = m & (wk.hy_4w_bps >= hy_thr)
            fires = list(wk.index[mask.fillna(False)])
            eps = collapse(fires)
            starts = [e[0] for e in eps]
            st = stats_for(starts, w, base_rates(w, "2019-08-01", None))
            out[f"HY>={hy_thr}bps & DBMF {lbl}"] = {
                "fire_weeks": len(fires), "episodes": len(eps), "episode_starts": [d.strftime("%Y-%m-%d") for d in starts],
                "1M_down": st["1M"]["down_rate"], "3M_down": st["3M"]["down_rate"], "1M_n": st["1M"]["n"], "3M_n": st["3M"]["n"],
                "stress_caught": stress_caught(fires)}
    recent = wk.loc["2026-09-01":, ["dbmf_beta", "dbmf_beta_z", "hy_4w_bps"]].round(3)
    out["recent_weeks"] = {d.strftime("%Y-%m-%d"): row.to_dict() for d, row in recent.iterrows()}
    return out


def main():
    hy, gsr_db, spx, ratio = load()
    w = build_weekly(hy, gsr_db, spx, ratio)
    ok = w.dropna(subset=["gsr_4w", "hy_4w_bps"])
    w = w.loc[ok.index[0]:]
    base = base_rates(w)
    base_sub = {k: base_rates(w, a, b) for k, (a, b) in SUBPERIODS.items()}
    chk = w[["gsr_4w", "gsr_4w_db"]].dropna()
    gsr_check = {"n": len(chk), "corr": float(chk.corr().iloc[0, 1]), "median_abs_diff_pp": float((chk.gsr_4w - chk.gsr_4w_db).abs().median()),
                 "share_same_side_of_8pct": float(((chk.gsr_4w >= 8) == (chk.gsr_4w_db >= 8)).mean())}

    cells = []
    for mode in ("AND", "WIN2W"):
        for gthr in GSR_GRID:
            for hthr in HY_GRID:
                g, h = leg_masks(w, gsr_thr=gthr, hy_thr=hthr)
                cells.append(evaluate(w, base, base_sub, fire_mask(g, h, mode), f"{mode} GSR4w>={gthr:g}% & HY4w>=+{hthr}bps"))
                cells[-1].update({"mode": mode, "gsr": gthr, "hy": hthr, "gsr_kind": "pct"})
        for z in GSR_Z_GRID:
            for hthr in HY_GRID:
                g, h = leg_masks(w, gsr_z=z, hy_thr=hthr)
                cells.append(evaluate(w, base, base_sub, fire_mask(g, h, mode), f"{mode} GSRz>={z:g} & HY4w>=+{hthr}bps"))
                cells[-1].update({"mode": mode, "gsr": z, "hy": hthr, "gsr_kind": "z"})
    # single legs for context
    singles = []
    for gthr in GSR_GRID:
        g, _ = leg_masks(w, gsr_thr=gthr)
        singles.append(evaluate(w, base, base_sub, g, f"GSR4w>={gthr:g}% alone"))
    for hthr in HY_GRID:
        _, h = leg_masks(w, gsr_thr=0, hy_thr=hthr)
        singles.append(evaluate(w, base, base_sub, h, f"HY4w>=+{hthr}bps alone"))

    # neighbour stability: mean 3M edge (episodes) of grid neighbours (+-1 step on either axis, same mode/kind)
    def key(c):
        return (c["mode"], c["gsr_kind"])
    for c in cells:
        gl = GSR_GRID if c["gsr_kind"] == "pct" else GSR_Z_GRID
        gi, hi = gl.index(c["gsr"]), HY_GRID.index(c["hy"])
        nb = [d for d in cells if key(d) == key(c) and abs(gl.index(d["gsr"]) - gi) + abs(HY_GRID.index(d["hy"]) - hi) == 1]
        e = [d["episode_stats"]["3M"]["edge_pp"] for d in nb if d["episode_stats"]["3M"]["edge_pp"] is not None]
        e1 = [d["episode_stats"]["1M"]["edge_pp"] for d in nb if d["episode_stats"]["1M"]["edge_pp"] is not None]
        c["neighbour_mean_edge_3M_pp"] = float(np.mean(e)) if e else None
        c["neighbour_mean_edge_1M_pp"] = float(np.mean(e1)) if e1 else None

    # current state
    cur = w.loc["2026-08-28":, ["gsr_level", "gsr_4w", "gsr_4w_db", "hy", "hy_4w_bps", "spx"]].copy()
    # latest daily print (mid-week) too
    last_day = min(spx.index[-1], hy.index[-1])
    ld = pd.DatetimeIndex([last_day])
    latest = {"date": last_day.strftime("%Y-%m-%d"),
              "gsr_4w": float(asof_change(ratio, ld, 28, True).iloc[0]), "gsr_4w_db": float(gsr_db.iloc[-1]),
              "hy": float(hy.raw_value.iloc[-1]), "hy_4w_bps": float(asof_change(hy.raw_value.astype(float), ld, 28, False).iloc[0] * 100)}

    out = {
        "generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
        "sample": {"start": w.index[0].strftime("%Y-%m-%d"), "end": w.index[-1].strftime("%Y-%m-%d"), "fridays": len(w)},
        "base_down_rates_all_fridays": base, "base_down_rates_subperiods": base_sub,
        "base_mdd_3m": {"mean_pct": float(w.mdd_3m.mean() * 100), "share_le_minus5": float((w.mdd_3m <= -0.05).mean())},
        "gsr_recompute_vs_db": gsr_check,
        "cells": cells, "single_legs": singles, "dbmf_secondary": dbmf_check(w, spx),
        "current_weeks": {d.strftime("%Y-%m-%d"): {k: (None if pd.isna(v) else round(float(v), 3)) for k, v in r.items()} for d, r in cur.iterrows()},
        "latest_daily": latest,
        "weekly_frame_tail": None,
    }
    w.to_csv(HERE / "a_plus_weekly_frame.csv", float_format="%.5f")
    (HERE / "a_plus_results.json").write_text(json.dumps(out, indent=1, default=str))
    print("wrote", HERE / "a_plus_results.json")


if __name__ == "__main__":
    main()

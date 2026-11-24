"""Combo D (FOMO Top) and Combo G (Hidden Stress) threshold study -- Rohit 29 Oct.

Read-only: opens macro_intelligence/data/runic.db with ?mode=ro, reads the SPX cache CSV and the
restated CFTC TFF CSV. Writes only into this folder.

Run from the repo root:
    .venv/bin/python docs/ssi_validation/rohit_29oct_runic/combos_dg/combos_dg_study.py

Everything in PREREG is fixed before the grid is scored and is written to prereg.json first.
"""

from __future__ import annotations

import itertools
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
DB = ROOT / "macro_intelligence/data/runic.db"
SPX_CSV = ROOT / "macro_intelligence/data/ssi/yahoo/gspc.csv"
CFTC_CSV = ROOT / "macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv"

H = {"1W": 5, "2W": 10, "1M": 21, "3M": 63, "6M": 126}
GAP_DAYS = 4 * 7 + 10  # same as src/macro_intelligence/engine/episodes.collapse (4-week tolerance)
N_SHIFTS = 300
D_START = "2009-06-05"  # first stored CFTC percentile

PREREG = {
    "written_before_scoring": True,
    "sample_D": "2009-06-05 on (first stored CFTC 3y percentile); baseline and events recomputed on that sample",
    "data_freeze": "inputs frozen to inputs_snapshot.csv on first read (DB read-only, 2026-11-04 ~19:25 UTC)",
    "sample": "trading days 2007-01-03 (first VXTS) to latest; signals evaluated every trading day at the close",
    "episodes": "fire days within 4 weeks (+10d slack) of the previous fire day join one episode, dated at first fire (same rule as engine/episodes.py)",
    "returns": "SPX close-to-close from episode first fire; 1W=5, 2W=10, 1M=21, 3M=63, 6M=126 trading days; maxDD3M = worst close in next 63 days vs fire close",
    "baseline": "all trading days in the same sample with the horizon matured (down-rate, mean, median, P(maxDD3M<=-5%))",
    "bearish_hit": "forward return < 0; excess-hit = forward return below the all-day mean (par)",
    "catch_window": "a named stress event is caught if any fire day lies from 42 calendar days before the SPX peak to 14 days after it",
    "chance_control": f"{N_SHIFTS} circular shifts of the daily fire series (offset >= 1 year); catches above the shifted mean, and one-sided p",
    "rohit_9oct_rules": {
        "a": ">= 8 episodes",
        "b": "excess-hit >= 70% at graded horizon, mean and median not worse than par, mean excess still right-signed without the best episode",
        "c": "mean excess right-signed in 2007-2016 and 2017-2026 (each half needs >= 2 episodes, else n/a)",
        "d": "every one-step neighbour with >= 4 episodes within 20pp hit rate at the graded horizon",
        "e": "right-signed mean excess at 1M and at the graded horizon",
    },
    "D": {
        "graded_horizon": "1M (1W and 2W also shown; prod config grades 1W)",
        "grid": {
            "vxts_min": [1.05, 1.08, 1.10, 1.12, 1.15, 1.18, 1.20],
            "cftc_measure": ["stored_pctile", "netoi_3y_pctile"],
            "cftc_min": [80, 85, 90, 95],
            "vix_max": [13, 14, 15, 16, 17, 18],
            "k_of_3": [2, 3],
            "spx_near_high": [False, True],
        },
        "spx_near_high": "optional 'otherwise' filter: SPX close within 2% of its 252-day high (a FOMO top happens at highs)",
        "sensitivity_band": "0.3 to 2.5 episodes per year",
        "selection": "among cells inside the band passing rules a, c, d, e: most named events caught (above chance), tie-break 1M down-rate excess vs base",
    },
    "G": {
        "graded_horizon": "1M, plus P(maxDD3M <= -5%) vs base",
        "grid": {
            "vxts_max": [0.95, 0.97, 1.00, 1.02, 1.05, 1.10],
            "hy_measure": ["hy_4w_bps", "hy_13w_bps"],
            "hy_min": {"hy_4w_bps": [20, 25, 30, 40, 50], "hy_13w_bps": [40, 50, 75, 100]},
            "vix_max": [18, 20, 22, 25],
            "k_of_3": [3],
        },
        "jump_family": "VXTS leg replaced by VIX 1-day jump: max 1-day VIX % change over last 5 sessions >= j (j in 15,20,25,30), with HY 4w >= h and VIX <= v",
        "sensitivity_band": "0.1 to 1.5 episodes per year",
        "selection": "among cells inside the band with >= 5 episodes (flag-only below 8): most named events caught (above chance), tie-break P(maxDD3M<=-5%) excess vs base",
    },
    "named_events_peak_hint": None,  # filled below
}

# Named stress events (approximate peak; the script snaps to the highest SPX close within +-15 sessions).
EVENTS = [
    ("2007-02-20", "Feb 2007 Shanghai / subprime crack"),
    ("2007-07-19", "Jul-Aug 2007 quant + credit crunch"),
    ("2007-10-09", "Oct 2007 GFC top"),
    ("2008-05-19", "May 2008 post-Bear rally top"),
    ("2010-04-23", "Apr-May 2010 flash crash / euro"),
    ("2011-07-07", "Jul-Aug 2011 US downgrade"),
    ("2012-04-02", "Apr-Jun 2012 euro crisis"),
    ("2014-09-18", "Sep-Oct 2014 growth scare"),
    ("2015-07-20", "Aug 2015 China devaluation"),
    ("2015-11-03", "Dec 2015-Feb 2016 oil / China"),
    ("2018-01-26", "Feb 2018 Volmageddon"),
    ("2018-09-20", "Q4 2018 Fed / trade"),
    ("2019-07-26", "Aug 2019 trade war"),
    ("2020-02-19", "Feb-Mar 2020 COVID"),
    ("2020-09-02", "Sep 2020 tech unwind"),
    ("2022-01-03", "Jan 2022 bear market start"),
    ("2023-07-31", "Aug-Oct 2023 rates"),
    ("2024-07-16", "Jul-Aug 2024 yen carry"),
    ("2025-02-19", "Feb-Apr 2025 tariffs"),
]
PREREG["named_events_peak_hint"] = EVENTS


# ----------------------------------------------------------------------------------------- data
SNAPSHOT = OUT / "inputs_snapshot.csv"


def load() -> pd.DataFrame:
    """Frozen input frame. The live DB was being rewritten by the dev API during this study
    (CFTC re-pull at 19:20 UTC 4 Nov), so the first full read is frozen to inputs_snapshot.csv and
    every later run reads that file. Delete it (or pass --refresh) to re-read the DB."""
    import sys
    if SNAPSHOT.exists() and "--refresh" not in sys.argv:
        d = pd.read_csv(SNAPSHOT, parse_dates=["date"], index_col="date")
        d["near_high"] = d["near_high"].astype(bool)
        return d
    d = load_live()
    d.to_csv(SNAPSHOT, index_label="date")
    return d


def load_live() -> pd.DataFrame:
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    q = "SELECT date, raw_value, unconditional_pctile, pctile_rank_3yr FROM daily_readings WHERE var_id=? ORDER BY date"
    ser = {}
    for v in ("VIX", "VXTS", "HY", "CFTC"):
        df = pd.read_sql(q, conn, params=(v,), parse_dates=["date"]).set_index("date")
        ser[v] = df
    conn.close()

    spx = pd.read_csv(SPX_CSV, parse_dates=["date"]).set_index("date")["close"].astype(float)
    spx = spx[~spx.index.duplicated(keep="last")].sort_index()
    idx = spx.index[spx.index >= "2006-01-01"]
    d = pd.DataFrame(index=idx)
    d["spx"] = spx.reindex(idx)
    d["vix"] = ser["VIX"]["raw_value"].reindex(idx).ffill(limit=3)
    d["vxts"] = ser["VXTS"]["raw_value"].reindex(idx).ffill(limit=3)

    hy = ser["HY"]["raw_value"].dropna()
    hy = hy.where(hy < 50, hy / 100.0)  # a few legacy rows stored in bps
    hy_daily = hy.reindex(hy.index.union(idx)).ffill()
    for name, days in (("hy_4w_bps", 28), ("hy_13w_bps", 91)):
        lag = hy_daily.reindex(idx - pd.Timedelta(days=days), method="ffill").to_numpy()
        d[name] = (hy_daily.reindex(idx).to_numpy() - lag) * 100.0
    d["hy"] = hy_daily.reindex(idx)

    c = ser["CFTC"]
    stored = c["unconditional_pctile"].fillna(c["pctile_rank_3yr"]).dropna()
    d["cftc_stored_pctile"] = stored.reindex(stored.index.union(idx)).ffill().reindex(idx)

    t = pd.read_csv(CFTC_CSV, parse_dates=["Date"]).set_index("Date").sort_index()
    netoi = (t["FM_Net"] / t["Open_Interest"]).dropna()
    vals = netoi.to_numpy()
    pct = np.full(len(vals), np.nan)
    for i in range(len(vals)):
        lo = netoi.index[i] - pd.DateOffset(weeks=156)
        w = vals[(netoi.index >= lo) & (netoi.index <= netoi.index[i])]
        if len(w) >= 100:
            pct[i] = 100.0 * (w <= vals[i]).mean()
    netoi_pct = pd.Series(pct, index=netoi.index + pd.Timedelta(days=3))  # Tue as-of -> Fri release
    d["cftc_netoi_3y_pctile"] = netoi_pct.reindex(netoi_pct.index.union(idx)).ffill().reindex(idx)
    d["vix_jump5"] = d["vix"].pct_change().rolling(5).max() * 100.0
    d["near_high"] = d["spx"] >= 0.98 * d["spx"].rolling(252, min_periods=200).max()

    px = d["spx"].to_numpy()
    n = len(px)
    for k, h in H.items():
        f = np.full(n, np.nan)
        f[: n - h] = px[h:] / px[: n - h] * 100 - 100
        d[f"r{k}"] = f
    dd = np.full(n, np.nan)
    for i in range(n - 63):
        dd[i] = px[i + 1 : i + 64].min() / px[i] * 100 - 100
    d["dd3m"] = dd
    d = d[d.index >= "2007-01-03"]
    d = d[d["vxts"].notna() & d["vix"].notna()]
    return d


def snap_events(d: pd.DataFrame) -> list[dict]:
    out = []
    px = d["spx"]
    for hint, name in EVENTS:
        t = pd.Timestamp(hint)
        win = px.loc[t - pd.Timedelta(days=21): t + pd.Timedelta(days=21)]
        peak = win.idxmax()
        after = px.loc[peak: peak + pd.Timedelta(days=200)]
        trough = after.idxmin()
        out.append({"name": name, "peak": peak, "trough": trough,
                    "dd_pct": round(float(after.min() / px[peak] * 100 - 100), 1)})
    return out


# ---------------------------------------------------------------------------------- evaluation
def episodes(fire: np.ndarray, dates: pd.DatetimeIndex) -> list[tuple[int, int, int]]:
    """(first_idx, last_idx, n_fire_days)."""
    eps = []
    for i in np.flatnonzero(fire):
        if eps and (dates[i] - dates[eps[-1][1]]).days <= GAP_DAYS:
            eps[-1][1] = i
            eps[-1][2] += 1
        else:
            eps.append([i, i, 1])
    return [tuple(e) for e in eps]


def event_catch(fire: np.ndarray, dates: pd.DatetimeIndex, ev_windows: list[tuple[int, int]]) -> list[bool]:
    cs = np.concatenate([[0], np.cumsum(fire)])
    return [bool(cs[b] - cs[a] > 0) for a, b in ev_windows]


def chance_catches(fire: np.ndarray, ev_windows, rng) -> tuple[float, float, int]:
    n = len(fire)
    obs = sum(event_catch(fire, None, ev_windows))
    if fire.sum() == 0:
        return 0.0, 1.0, obs
    res = []
    for s in rng.integers(252, n - 252, N_SHIFTS):
        res.append(sum(event_catch(np.roll(fire, s), None, ev_windows)))
    res = np.array(res)
    return float(res.mean()), float((res >= obs).mean()), obs


def score(d: pd.DataFrame, fire: np.ndarray, base: dict, ev_windows, events, graded="r1M", rng=None) -> dict:
    dates = d.index
    eps = episodes(fire, dates)
    years = (dates[-1] - dates[0]).days / 365.25
    rec = {"fire_days": int(fire.sum()), "episodes": len(eps), "eps_per_year": round(len(eps) / years, 2),
           "pct_days_firing": round(100 * fire.mean(), 2)}
    first = [e[0] for e in eps]
    for k in list(H) + ["dd3m"]:
        col = "r" + k if k in H else k
        v = d[col].to_numpy()[first]
        v = v[~np.isnan(v)]
        rec[f"n_{k}"] = len(v)
        if k == "dd3m":
            rec["p_dd5"] = round(100 * (v <= -5).mean(), 1) if len(v) else None
            rec["p_dd10"] = round(100 * (v <= -10).mean(), 1) if len(v) else None
            rec["med_dd3m"] = round(float(np.median(v)), 2) if len(v) else None
            rec["p_dd5_excess"] = round(rec["p_dd5"] - base["p_dd5"], 1) if len(v) else None
            continue
        if len(v):
            rec[f"down_{k}"] = round(100 * (v < 0).mean(), 1)
            rec[f"down_ex_{k}"] = round(rec[f"down_{k}"] - base[f"down_{k}"], 1)
            rec[f"mean_{k}"] = round(float(v.mean()), 2)
            rec[f"med_{k}"] = round(float(np.median(v)), 2)
            rec[f"mean_ex_{k}"] = round(float(v.mean()) - base[f"mean_{k}"], 2)
            rec[f"exhit_{k}"] = round(100 * (v < base[f"mean_{k}"]).mean(), 1)
        else:
            for p in ("down", "down_ex", "mean", "med", "mean_ex", "exhit"):
                rec[f"{p}_{k}"] = None
    # rules
    g = graded[1:]
    gv = d[graded].to_numpy()[first]
    gv = gv[~np.isnan(gv)]
    rec["rule_a"] = len(eps) >= 8
    if len(gv) >= 2:
        ex = gv - base[f"mean_{g}"]
        wo_best = np.sort(ex)[1:]  # remove most negative (best for a bearish call)
        rec["rule_b"] = bool(rec[f"exhit_{g}"] >= 70 and rec[f"mean_{g}"] <= base[f"mean_{g}"]
                             and rec[f"med_{g}"] <= base[f"med_{g}"] and wo_best.mean() < 0)
    else:
        rec["rule_b"] = False
    halves = []
    for lo, hi in (("2007-01-01", "2016-12-31"), ("2017-01-01", "2026-12-31")):
        sel = [i for i in first if lo <= str(dates[i].date()) <= hi and not np.isnan(d[graded].iat[i])]
        if len(sel) >= 2:
            halves.append(float(np.mean(d[graded].to_numpy()[sel]) - base[f"mean_{g}"]))
        else:
            halves.append(None)
    rec["half_mean_ex"] = [None if h is None else round(h, 2) for h in halves]
    rec["rule_c"] = all(h is not None and h < 0 for h in halves)
    rec["rule_e"] = bool(rec.get("mean_ex_1M") is not None and rec["mean_ex_1M"] < 0
                         and rec.get(f"mean_ex_{g}") is not None and rec[f"mean_ex_{g}"] < 0)
    caught = event_catch(fire, dates, ev_windows)
    rec["caught"] = [events[i]["name"] for i, c in enumerate(caught) if c]
    rec["n_caught"] = int(sum(caught))
    if rng is not None:
        m, p, _ = chance_catches(fire, ev_windows, rng)
        rec["chance_caught_mean"] = round(m, 2)
        rec["chance_p"] = round(p, 3)
        rec["caught_above_chance"] = round(rec["n_caught"] - m, 2)
    rec["episode_starts"] = [str(dates[e[0]].date()) for e in eps]
    return rec


def baseline(d: pd.DataFrame) -> dict:
    b = {}
    for k in H:
        v = d["r" + k].dropna().to_numpy()
        b[f"down_{k}"] = round(100 * (v < 0).mean(), 1)
        b[f"mean_{k}"] = round(float(v.mean()), 3)
        b[f"med_{k}"] = round(float(np.median(v)), 3)
    v = d["dd3m"].dropna().to_numpy()
    b["p_dd5"] = round(100 * (v <= -5).mean(), 1)
    b["p_dd10"] = round(100 * (v <= -10).mean(), 1)
    b["med_dd3m"] = round(float(np.median(v)), 2)
    return b


# ---------------------------------------------------------------------------------------- grids
def d_fire(d, vxts_min, measure, cftc_min, vix_max, k, near):
    c = d[f"cftc_{measure}"].to_numpy()
    legs = (d["vxts"].to_numpy() >= vxts_min).astype(int) + (d["vix"].to_numpy() <= vix_max).astype(int) \
        + (np.nan_to_num(c, nan=-1) >= cftc_min).astype(int)
    f = legs >= k
    f &= ~np.isnan(c)
    if near:
        f &= d["near_high"].to_numpy()
    return f


def g_fire(d, vxts_max, measure, hy_min, vix_max):
    hy = np.nan_to_num(d[measure].to_numpy(), nan=-999)
    return (d["vxts"].to_numpy() < vxts_max) & (hy >= hy_min) & (d["vix"].to_numpy() <= vix_max)


def g_jump_fire(d, jump, hy_min, vix_max):
    return (np.nan_to_num(d["vix_jump5"].to_numpy(), nan=0) >= jump) \
        & (np.nan_to_num(d["hy_4w_bps"].to_numpy(), nan=-999) >= hy_min) & (d["vix"].to_numpy() <= vix_max)


def main() -> None:
    (OUT / "prereg.json").write_text(json.dumps(PREREG, indent=2, default=str))
    d = load()
    base = baseline(d)
    events = snap_events(d)
    dates = d.index
    ev_windows = [(int(dates.searchsorted(e["peak"] - pd.Timedelta(days=42))),
                   int(dates.searchsorted(e["peak"] + pd.Timedelta(days=14), side="right"))) for e in events]
    rng = np.random.default_rng(29)

    # D needs CFTC: the stored percentile starts 2009-06 (3y window), so D is scored on its own sample.
    dD = d[d.index >= D_START]
    baseD = baseline(dD)
    eventsD = [e for e in events if e["peak"] >= dD.index[0] + pd.Timedelta(days=42)]
    datesD = dD.index
    ev_windowsD = [(int(datesD.searchsorted(e["peak"] - pd.Timedelta(days=42))),
                    int(datesD.searchsorted(e["peak"] + pd.Timedelta(days=14), side="right"))) for e in eventsD]

    # ---------------- D grid
    gD = PREREG["D"]["grid"]
    d_rows = []
    for vx, meas, cm, vm, k, near in itertools.product(gD["vxts_min"], gD["cftc_measure"], gD["cftc_min"],
                                                      gD["vix_max"], gD["k_of_3"], gD["spx_near_high"]):
        f = d_fire(dD, vx, meas, cm, vm, k, near)
        r = {"vxts_min": vx, "cftc_measure": meas, "cftc_min": cm, "vix_max": vm, "k": k, "near_high": near}
        r.update(score(dD, f, baseD, ev_windowsD, eventsD, "r1M", rng))
        d_rows.append(r)
    neighbour_check_thresholds(d_rows, ["vxts_min", "cftc_min", "vix_max"], ["cftc_measure", "k", "near_high"],
                               {"vxts_min": gD["vxts_min"], "cftc_min": gD["cftc_min"], "vix_max": gD["vix_max"]}, "1M")

    # ---------------- G grid
    gG = PREREG["G"]["grid"]
    g_rows = []
    for meas in gG["hy_measure"]:
        for vx, hm, vm in itertools.product(gG["vxts_max"], gG["hy_min"][meas], gG["vix_max"]):
            f = g_fire(d, vx, meas, hm, vm)
            r = {"family": "VXTS", "vxts_max": vx, "hy_measure": meas, "hy_min": hm, "vix_max": vm, "jump": None}
            r.update(score(d, f, base, ev_windows, events, "r1M", rng))
            g_rows.append(r)
    for j, hm, vm in itertools.product([15, 20, 25, 30], [20, 30, 40], [18, 20, 22, 25]):
        f = g_jump_fire(d, j, hm, vm)
        r = {"family": "VIXJUMP", "vxts_max": None, "hy_measure": "hy_4w_bps", "hy_min": hm, "vix_max": vm, "jump": j}
        r.update(score(d, f, base, ev_windows, events, "r1M", rng))
        g_rows.append(r)
    for fam in ("VXTS", "VIXJUMP"):
        sub = [r for r in g_rows if r["family"] == fam]
        if fam == "VXTS":
            for meas in gG["hy_measure"]:
                s2 = [r for r in sub if r["hy_measure"] == meas]
                neighbour_check_thresholds(s2, ["vxts_max", "hy_min", "vix_max"], [],
                                           {"vxts_max": gG["vxts_max"], "hy_min": gG["hy_min"][meas], "vix_max": gG["vix_max"]}, "1M")
        else:
            neighbour_check_thresholds(sub, ["jump", "hy_min", "vix_max"], [],
                                       {"jump": [15, 20, 25, 30], "hy_min": [20, 30, 40], "vix_max": [18, 20, 22, 25]}, "1M")

    # ---------------- G fire detail tables (what Rohit is awaiting)
    g_detail = {}
    for vx in (0.95, 1.00, 1.05, 1.10):
        f = g_fire(d, vx, "hy_4w_bps", 30, 20)
        eps = episodes(f, dates)
        rows = []
        for a, b, nd in eps:
            rr = d.iloc[a]
            rows.append({"first_fire": str(dates[a].date()), "last_fire": str(dates[b].date()), "fire_days": nd,
                         "friday": dates[a].dayofweek == 4,
                         "vxts": round(rr.vxts, 3), "hy_4w_bps": round(rr.hy_4w_bps, 0), "hy_oas_pct": round(rr.hy, 2),
                         "vix": round(rr.vix, 2),
                         **{k: (None if np.isnan(rr["r" + k]) else round(rr["r" + k], 2)) for k in ("2W", "1M", "3M", "6M")},
                         "maxdd_3m": None if np.isnan(rr.dd3m) else round(rr.dd3m, 2)})
        fri = f & (dates.dayofweek == 4)
        g_detail[f"vxts_lt_{vx:.2f}"] = {"fire_days": int(f.sum()), "friday_fire_days": int(fri.sum()),
                                         "episodes": rows}

    # current prod rules for reference
    ref = {
        "D_prod_dev_config": score(dD, d_fire(dD, 1.18, "stored_pctile", 95, 13, 2, False), baseD, ev_windowsD, eventsD, "r1M", rng),
        "D_rohit_original_3of3": score(dD, d_fire(dD, 1.10, "stored_pctile", 85, 18, 3, False), baseD, ev_windowsD, eventsD, "r1M", rng),
        "G_current": score(d, g_fire(d, 1.0, "hy_4w_bps", 30, 20), base, ev_windows, events, "r1M", rng),
    }

    # ---------------- selection (pre-registered)
    def d_ok(r):
        return 0.3 <= r["eps_per_year"] <= 2.5 and r["rule_a"] and r["rule_c"] and r["rule_d"] and r["rule_e"]
    d_pass = sorted([r for r in d_rows if d_ok(r)],
                    key=lambda r: (-r["caught_above_chance"], -(r["down_ex_1M"] or -99)))

    def g_ok(r):
        return 0.1 <= r["eps_per_year"] <= 1.5 and r["episodes"] >= 5 and (r["mean_ex_1M"] or 1) < 0
    g_pass = sorted([r for r in g_rows if g_ok(r)],
                    key=lambda r: (-r["caught_above_chance"], -(r["p_dd5_excess"] or -99)))

    res = {"baseline": base, "baseline_D_sample": baseD, "D_sample_start": str(dD.index[0].date()), "events": [{**e, "peak": str(e["peak"].date()), "trough": str(e["trough"].date())} for e in events],
           "reference_rules": ref, "G_fire_detail_hy30_vix20": g_detail,
           "D_top": d_pass[:25], "G_top": g_pass[:25],
           "D_cells": len(d_rows), "G_cells": len(g_rows),
           "D_pass_count": len(d_pass), "G_pass_count": len(g_pass)}
    (OUT / "results.json").write_text(json.dumps(res, indent=2, default=str))
    slim = lambda rows: pd.DataFrame([{k: v for k, v in r.items() if k not in ("episode_starts",)} for r in rows])
    slim(d_rows).to_csv(OUT / "D_grid_all_cells.csv", index=False)
    slim(g_rows).to_csv(OUT / "G_grid_all_cells.csv", index=False)
    print("baseline", base)
    print("D pass", len(d_pass), "G pass", len(g_pass))


def neighbour_check_thresholds(rows, thr_keys, fixed_keys, grid, graded):
    keys = thr_keys + fixed_keys
    lookup = {tuple(r[k] for k in keys): r for r in rows}
    for r in rows:
        diffs, vals = [], []
        for j, k in enumerate(thr_keys):
            vk = grid[k]
            pos = vk.index(r[k])
            for q in (pos - 1, pos + 1):
                if 0 <= q < len(vk):
                    key = [r[kk] for kk in keys]
                    key[j] = vk[q]
                    nb = lookup.get(tuple(key))
                    if nb and nb["episodes"] >= 4 and nb.get(f"down_{graded}") is not None and r.get(f"down_{graded}") is not None:
                        diffs.append(abs(nb[f"down_{graded}"] - r[f"down_{graded}"]))
                        vals.append(nb[f"down_ex_{graded}"])
        r["nb_n"] = len(diffs)
        r["nb_max_diff_pp"] = round(max(diffs), 1) if diffs else None
        r["rule_d"] = bool(diffs) and bool(max(diffs) <= 20)
        own = r.get(f"down_ex_{graded}")
        r["nb_avg_down_ex"] = round(float(np.mean(vals + [own])), 1) if vals and own is not None else None


if __name__ == "__main__":
    main()

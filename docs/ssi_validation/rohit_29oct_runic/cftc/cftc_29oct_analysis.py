"""Rohit 29 Oct 2026 -- CFTC (COT S&P 500 TFF) questions for Macro Runic combos B, D, E, F.

Decision being applied (Rohit 29 Oct): "3Y RATIO PERCENTILE DECIDES THINGS, FULL HISTORY RATIO
PERCENTILE SHOWN FOR CONTEXT". Ratio = net position / open interest, deciding rank = rolling
156-week percentile (published only once the window is full), analysis start 2009-06-02.

Three tasks, all read-only (no CONFIG / engine / DB writes):

1. Hedge / mirror test: does Leveraged Money (FM) net/OI mirror Asset Manager (RM) net/OI?
   Pre-registered verdict rule (fixed before running):
     MIRROR / HEDGE  if level corr <= -0.80 AND weekly-change corr <= -0.60 AND the rolling 3y
                     weekly-change corr is <= -0.50 in at least 75% of windows.
     INDEPENDENT     if |level corr| < 0.30 AND |change corr| < 0.30.
     otherwise       PARTIAL MIRROR (largely offsetting, with an independent part).
   Information test: does FM add forward-SPX information beyond RM? Quintiles of FM pct, RM pct and
   FM-residual pct (FM net/OI after regressing on RM net/OI inside the same 156-week window), at
   4w / 13w / 26w; Spearman IC with a 13-week block bootstrap; joint OLS with Newey-West errors.

2. Threshold search for the CFTC leg of B (long, 13w), D (short, 1w), E (short, 52w) on the
   rolling-3y net/OI rank. Every cell is listed. Grading = rules a-e (Q16 tolerances, reused from
   cftc_runic_bde_retest.grade) + Rohit's bar (16 Oct call): raw hit on the signal side >= 60% AND
   above the unconditional (par) rate at the graded horizon. Episodes are de-duplicated with the
   4-week gap rule (src/macro_intelligence/engine/episodes.py), not the 15 Oct consecutive-week one.

3. Combo F: FM percentile on the 3 Apr 2026 reclaim week under raw rolling (stored), net/OI
   rolling 3y and net/OI full history.

Run (from repo root):
    .venv/bin/python docs/ssi_validation/rohit_29oct_runic/cftc/cftc_29oct_analysis.py
Writes results_29oct_cftc.json and grid_cells.csv next to this file. Needs network for ^GSPC.
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))

import statsmodels.api as sm  # noqa: E402

from src.macro_intelligence.config import load_config  # noqa: E402
from src.macro_intelligence.data import cftc_pull  # noqa: E402
from src.macro_intelligence.data.yahoo_pull import spx_with_50wma  # noqa: E402
from src.macro_intelligence.engine import episodes as ep  # noqa: E402
from src.macro_intelligence.engine.forward_returns import _nyse_sessions, forward_return_pct  # noqa: E402
from src.macro_intelligence.engine.percentiles import percentile_rank  # noqa: E402
from src.sentiment_superindex.analysis import cftc_netoi_rerun as q16  # noqa: E402
from src.sentiment_superindex.analysis import cftc_runic_bde_retest as bde  # noqa: E402
from src.sentiment_superindex.analysis.cftc_episode_metrics import (  # noqa: E402
    analyze_par_row,
    build_market_benchmark,
    weekly_pctile_series,
)
from src.sentiment_superindex.analysis.forward_metrics import load_spx  # noqa: E402

START = q16.ANALYSIS_START
W = 156
CATS = {
    "FM": ("Lev_Money_Positions_Long_All", "Lev_Money_Positions_Short_All"),
    "RM": ("Asset_Mgr_Positions_Long_All", "Asset_Mgr_Positions_Short_All"),
    "DL": ("Dealer_Positions_Long_All", "Dealer_Positions_Short_All"),
    "OT": ("Other_Rept_Positions_Long_All", "Other_Rept_Positions_Short_All"),
    "NR": ("NonRept_Positions_Long_All", "NonRept_Positions_Short_All"),
}

# --------------------------------------------------------------------------- 4-week episode rule
_orig_analyze_cell = bde.analyze_cell


def analyze_cell_gap4(week_dates, spx, **kw):
    """Same as analyze_cell, but episodes use the 4-week gap rule from engine/episodes.py."""
    collapse = kw.pop("collapse", True)
    if collapse and len(week_dates):
        groups = ep.collapse(list(week_dates), gap_weeks=ep.GAP_WEEKS)
        week_dates = pd.DatetimeIndex([g[0] for g in groups])
    return _orig_analyze_cell(week_dates, spx, collapse=False, **kw)


bde.analyze_cell = analyze_cell_gap4  # runtime only; the module file is not modified


# --------------------------------------------------------------------------- data
def build_panel() -> pd.DataFrame:
    """All five TFF categories, long and short, restated to E-mini equivalents exactly as cftc_pull
    does it (component contract lines at cftc.contract_weights), from the local zip cache only."""
    weights = load_config()["cftc"]["contract_weights"]
    paths = sorted(Path(ROOT / "macro_intelligence/data_cache/cftc").glob("f*_f*_txt*.zip"))
    df = pd.concat(cftc_pull._read_zip_frames(paths), ignore_index=True)
    names = df["Market_and_Exchange_Names"].astype(str).str.strip().str.lower()
    dates = cftc_pull._parse_report_dates(df["Report_Date_as_YYYY-MM-DD"])
    cols = {"OI": "Open_Interest_All"}
    for k, (lo, sh) in CATS.items():
        cols[f"{k}_L"], cols[f"{k}_S"] = lo, sh
    for k in ("DL", "RM", "FM", "OT"):
        cols[f"{k}_SP"] = CATS[k][0].replace("_Long_All", "_Spread_All")
    out = {}
    for key, col in cols.items():
        total = None
        for label, wt in weights.items():
            m = names == label.strip().lower()
            if not m.any():
                continue
            v = pd.Series(pd.to_numeric(df.loc[m, col], errors="coerce").values,
                          index=pd.DatetimeIndex(dates.loc[m])).dropna()
            v = v.groupby(level=0).last() * float(wt)
            total = v if total is None else total.add(v, fill_value=0.0)
        out[key] = total
    p = pd.DataFrame(out).sort_index()
    for k in CATS:
        p[f"{k}_net"] = p[f"{k}_L"] - p[f"{k}_S"]
        p[f"{k}_oi"] = p[f"{k}_net"] / p["OI"]
    return p


def rolling_residual_pct(fm: pd.Series, rm: pd.Series, w: int = W) -> tuple[pd.Series, pd.Series]:
    """Inside each trailing 156-week window: OLS fm ~ a + b*rm, rank of this week's residual among the
    window's residuals. No look-ahead; starts when the window is full (same as the deciding rank)."""
    pct, beta = {}, {}
    x, y = rm.values, fm.values
    for i in range(w - 1, len(fm)):
        xs, ys = x[i - w + 1: i + 1], y[i - w + 1: i + 1]
        b, a = np.polyfit(xs, ys, 1)
        res = ys - (a + b * xs)
        pct[fm.index[i]] = float((res <= res[-1]).sum() / len(res) * 100)
        beta[fm.index[i]] = float(b)
    return pd.Series(pct), pd.Series(beta)


# --------------------------------------------------------------------------- task 1
def block_boot_ic(x: pd.Series, y: pd.Series, block: int = 13, reps: int = 1000, seed: int = 7):
    d = pd.concat([x, y], axis=1).dropna()
    ic = d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank())
    rng = np.random.default_rng(seed)
    n = len(d)
    vals = d.values
    stats = []
    for _ in range(reps):
        starts = rng.integers(0, n - block, size=n // block + 1)
        idx = np.concatenate([np.arange(s, s + block) for s in starts])[:n]
        s = pd.DataFrame(vals[idx])
        stats.append(s[0].rank().corr(s[1].rank()))
    lo, hi = np.percentile(stats, [5, 95])
    return round(float(ic), 4), round(float(lo), 4), round(float(hi), 4), int(n)


def task1(p: pd.DataFrame, pcts: dict[str, pd.Series], fwd: pd.DataFrame, par_up: dict[str, float]) -> dict[str, Any]:
    s = p.loc[p.index >= START]
    fm, rm, dl = s["FM_oi"], s["RM_oi"], s["DL_oi"]
    dfm, drm, ddl = fm.diff(), rm.diff(), dl.diff()
    out: dict[str, Any] = {"sample": [str(s.index[0].date()), str(s.index[-1].date()), int(len(s))]}
    ols_lvl = sm.OLS(fm, sm.add_constant(rm)).fit()
    chg = pd.concat([dfm, drm], axis=1).dropna()
    ols_chg = sm.OLS(chg.iloc[:, 0], sm.add_constant(chg.iloc[:, 1])).fit()
    out["level_corr_fm_rm"] = round(float(fm.corr(rm)), 4)
    out["change_corr_fm_rm"] = round(float(dfm.corr(drm)), 4)
    out["level_slope_fm_on_rm"] = round(float(ols_lvl.params.iloc[1]), 4)
    out["level_r2"] = round(float(ols_lvl.rsquared), 4)
    out["change_slope_fm_on_rm"] = round(float(ols_chg.params.iloc[1]), 4)
    out["change_r2"] = round(float(ols_chg.rsquared), 4)
    out["pctile_corr_fm_rm_rolling3y"] = round(float(pcts["fm_r"].corr(pcts["rm_r"])), 4)
    out["pctile_corr_fm_rm_full"] = round(float(pcts["fm_f"].loc[pcts["fm_f"].index >= START].corr(
        pcts["rm_f"].loc[pcts["rm_f"].index >= START])), 4)
    # 13-week changes (slower moves)
    out["chg13_corr_fm_rm"] = round(float(fm.diff(13).corr(rm.diff(13))), 4)
    # rolling 3y correlations (computed on full series, reported from START)
    roll_lvl = p["FM_oi"].rolling(W).corr(p["RM_oi"]).loc[START:]
    roll_chg = p["FM_oi"].diff().rolling(W).corr(p["RM_oi"].diff()).loc[START:]
    out["rolling3y_level_corr"] = {k: round(float(v), 3) for k, v in roll_lvl.describe()[["min", "25%", "50%", "75%", "max"]].items()}
    out["rolling3y_change_corr"] = {k: round(float(v), 3) for k, v in roll_chg.describe()[["min", "25%", "50%", "75%", "max"]].items()}
    out["rolling3y_change_corr_share_le_-0.5"] = round(float((roll_chg <= -0.5).mean() * 100), 1)
    yearly = []
    for y in range(2010, 2027):
        dt = roll_chg.loc[:f"{y}-12-31"]
        dl_ = roll_lvl.loc[:f"{y}-12-31"]
        if len(dt):
            yearly.append({"year_end": y, "roll3y_level_corr": round(float(dl_.iloc[-1]), 3),
                           "roll3y_change_corr": round(float(dt.iloc[-1]), 3)})
    out["rolling3y_by_year_end"] = yearly
    # share of OI
    shares = {}
    for k in CATS:
        shares[k] = {"mean_net_over_oi_pct": round(float(s[f"{k}_oi"].mean() * 100), 2),
                     "mean_abs_net_over_oi_pct": round(float(s[f"{k}_oi"].abs().mean() * 100), 2),
                     "gross_long_share_pct": round(float((s[f"{k}_L"] / s["OI"]).mean() * 100), 2),
                     "gross_short_share_pct": round(float((s[f"{k}_S"] / s["OI"]).mean() * 100), 2),
                     "sd_weekly_change_pp": round(float(s[f"{k}_oi"].diff().std() * 100), 3)}
    out["oi_shares"] = shares
    latest = s.iloc[-1]
    out["oi_shares_latest"] = {k: {"net_over_oi_pct": round(float(latest[f"{k}_oi"] * 100), 2),
                                   "long_pct": round(float(latest[f"{k}_L"] / latest["OI"] * 100), 2),
                                   "short_pct": round(float(latest[f"{k}_S"] / latest["OI"] * 100), 2)}
                               for k in CATS}
    # offsetting: identity + who takes the other side of FM
    ssum = sum(s[f"{k}_net"] for k in CATS)
    out["identity_sum_all_nets_max_abs_over_oi_pct"] = round(float((ssum / s["OI"]).abs().max() * 100), 4)
    trio = s["FM_oi"] + s["RM_oi"] + s["DL_oi"]
    out["fm_rm_dl_sum_over_oi"] = {"mean_pct": round(float(trio.mean() * 100), 2),
                                   "sd_pct": round(float(trio.std() * 100), 2),
                                   "sd_fm_pct": round(float(fm.std() * 100), 2),
                                   "sd_rm_pct": round(float(rm.std() * 100), 2)}
    X = pd.concat([drm, ddl, s["OT_oi"].diff(), s["NR_oi"].diff()], axis=1, keys=["dRM", "dDL", "dOT", "dNR"]).dropna()
    y = dfm.loc[X.index]
    var_share = {}
    for k in X.columns:
        var_share[k] = round(float(-np.cov(y, X[k])[0, 1] / y.var() * 100), 1)
    out["who_offsets_fm_weekly_change_pct_of_var"] = var_share  # sums to 100 by identity
    out["change_corr_fm_dl"] = round(float(dfm.corr(ddl)), 4)
    out["change_corr_rm_dl"] = round(float(drm.corr(ddl)), 4)
    # verdict
    lc, cc, sh = out["level_corr_fm_rm"], out["change_corr_fm_rm"], out["rolling3y_change_corr_share_le_-0.5"]
    if lc <= -0.8 and cc <= -0.6 and sh >= 75:
        verdict = "MIRROR / HEDGE"
    elif abs(lc) < 0.3 and abs(cc) < 0.3:
        verdict = "INDEPENDENT"
    else:
        verdict = "PARTIAL MIRROR"
    out["verdict_rule"] = "MIRROR if level<=-0.80 & change<=-0.60 & roll3y change<=-0.50 in >=75% of windows; INDEPENDENT if both |corr|<0.30; else PARTIAL"
    out["verdict"] = verdict
    # information test
    info: dict[str, Any] = {"quintiles": {}, "ic": {}, "joint_ols": {}}
    for name in ("fm_r", "rm_r", "fmres_r"):
        x = pcts[name].loc[pcts[name].index >= START]
        q = pd.cut(x, [-0.1, 20, 40, 60, 80, 100.1], labels=["Q1 0-20", "Q2 20-40", "Q3 40-60", "Q4 60-80", "Q5 80-100"])
        rows = []
        for lab in q.cat.categories:
            dts = q.index[q == lab]
            row = {"bucket": lab, "n_weeks": int(len(dts))}
            for h in ("4w", "13w", "26w"):
                r = fwd.loc[fwd.index.intersection(dts), h].dropna()
                row[f"mean_{h}"] = round(float(r.mean()), 3) if len(r) else None
                row[f"up_{h}"] = round(float((r > 0).mean() * 100), 1) if len(r) else None
            rows.append(row)
        info["quintiles"][name] = rows
        for h in ("4w", "13w", "26w"):
            info["ic"][f"{name}_{h}"] = block_boot_ic(x, fwd[h])
    for h, lag in (("4w", 4), ("13w", 13), ("26w", 26)):
        d = pd.concat([fwd[h], pcts["fm_r"], pcts["rm_r"], pcts["fmres_r"]], axis=1,
                      keys=["y", "fm", "rm", "fmres"]).dropna()
        d = d.loc[d.index >= START]
        r_rm = sm.OLS(d["y"], sm.add_constant(d[["rm"]])).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
        r_fm = sm.OLS(d["y"], sm.add_constant(d[["fm"]])).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
        r_both = sm.OLS(d["y"], sm.add_constant(d[["fm", "rm"]])).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
        r_res = sm.OLS(d["y"], sm.add_constant(d[["fmres", "rm"]])).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
        info["joint_ols"][h] = {
            "n": int(len(d)),
            "fm_alone_coef_per_10pct": round(float(r_fm.params["fm"] * 10), 4), "fm_alone_t": round(float(r_fm.tvalues["fm"]), 2),
            "rm_alone_coef_per_10pct": round(float(r_rm.params["rm"] * 10), 4), "rm_alone_t": round(float(r_rm.tvalues["rm"]), 2),
            "fm_given_rm_coef_per_10pct": round(float(r_both.params["fm"] * 10), 4), "fm_given_rm_t": round(float(r_both.tvalues["fm"]), 2),
            "rm_given_fm_t": round(float(r_both.tvalues["rm"]), 2),
            "fmres_given_rm_t": round(float(r_res.tvalues["fmres"]), 2),
            "r2_rm_alone": round(float(r_rm.rsquared), 4), "r2_fm_plus_rm": round(float(r_both.rsquared), 4),
        }
    info["par_up_rate"] = par_up
    out["information"] = info
    return out


# --------------------------------------------------------------------------- task 2
def grid_specs() -> list[dict[str, Any]]:
    specs = []
    combos = {"B": (True, "13w", "lt", [5, 10, 15, 20, 25], 15),
              "D": (False, "1w", "ge", [75, 80, 85, 90, 95], 95),
              "E": (False, "52w", "ge", [75, 80, 85, 90, 95], 85)}
    for c, (long_, h, cmp, cuts, live) in combos.items():
        for series in ("fm_r", "fmres_r", "fm_f"):
            for i, cut in enumerate(cuts):
                nb = tuple(x for x in (cuts[i - 1] if i else None, cuts[i + 1] if i + 1 < len(cuts) else None) if x is not None)
                specs.append({"combo": c, "series": series, "long": long_, "h": h, "cmp": cmp, "cut": cut, "nb": nb,
                              "live": cut == live and series == "fm_r",
                              "key": f"{c}_{series}_{cmp}{cut}", "label": f"{c} {series} {'<' if cmp == 'lt' else '>='} {cut}"})
        # change variant: 13-week change in rolling-3y percentile
        dcuts = [-50, -40, -30, -20] if long_ else [20, 30, 40, 50]
        for i, cut in enumerate(dcuts):
            nb = tuple(x for x in (dcuts[i - 1] if i else None, dcuts[i + 1] if i + 1 < len(dcuts) else None) if x is not None)
            specs.append({"combo": c, "series": "dfm13_r", "long": long_, "h": h, "cmp": "lt" if long_ else "ge",
                          "cut": cut if not long_ else cut + 1e-9, "cut_shown": cut, "nb": nb, "live": False,
                          "key": f"{c}_dfm13_r_{cut}", "label": f"{c} 13w change in FM pct {'<=' if long_ else '>='} {cut}"})
    return specs


def grade_cell(ctx, pct, spec, par) -> dict[str, Any]:
    g = bde.grade(ctx, pct, spec)
    cell = bde.analyze_cell(bde._dates(pct, spec["cmp"], spec["cut"]), ctx["spx"], benchmark=ctx["benchmark"],
                            horizons=bde.HORIZONS, sessions=ctx["sessions"], long_side=spec["long"])
    h = spec["h"]
    m = cell["metrics"][h]
    par_up = par["metrics"][h]["hit_pct"]
    par_side = par_up if spec["long"] else round(100 - par_up, 2)
    raw_hit = m["hit_pct"]
    g["rohit_bar"] = {"raw_hit_side": raw_hit, "par_side": par_side,
                      "pass": raw_hit is not None and raw_hit >= 60 and raw_hit > par_side}
    g["m4w"] = {"n": cell["metrics"]["4w"]["n"], "hit": cell["metrics"]["4w"]["hit_pct"],
                "mean_excess": cell["metrics"]["4w"]["mean_excess"]}
    g["episode_dates"] = [e["date"] for e in cell["all_episodes"]]
    g["spec"] = {k: spec[k] for k in ("combo", "series", "cmp", "h", "long", "live")} | {"cut": spec.get("cut_shown", spec["cut"])}
    g["validated"] = bool(g["overall"] and g["rohit_bar"]["pass"])
    return g


def combo_context(p: pd.DataFrame, pcts: dict[str, pd.Series], spx, sessions) -> dict[str, Any]:
    """Does the CFTC leg improve the combo, given its other legs? Weekly Friday grid from 2009-06-05;
    other legs read from runic.db daily_readings (last reading on or before the Friday), CFTC = rolling
    3y net/OI rank of the latest Tuesday report on or before the Friday (published Friday)."""
    con = sqlite3.connect(f"file:{ROOT}/macro_intelligence/data/runic.db?mode=ro", uri=True)
    dr = pd.read_sql("select date, var_id, raw_value, coalesce(unconditional_pctile, pctile_rank_3yr) pct from daily_readings "
                     "where var_id in ('VIX','HY','VXTS','CAPE','NFCI')", con, parse_dates=["date"])
    con.close()
    fri = pd.date_range("2009-06-05", p.index[-1] + pd.Timedelta(days=3), freq="W-FRI")
    def leg(v, col):
        s = dr.loc[dr.var_id == v].set_index("date")[col].sort_index()
        return s.reindex(s.index.union(fri)).ffill().reindex(fri)
    cf = pcts["fm_r"].copy()
    cf = cf.reindex(cf.index.union(fri)).ffill().reindex(fri)
    hy_bps = leg("HY", "raw_value").map(lambda x: x * 100 if x < 50 else x)
    other = {
        "B": (leg("VIX", "raw_value") >= 25) & (leg("VIX", "pct") >= 80) & (hy_bps >= 400) & (leg("HY", "pct") >= 80),
        "D_vxts": leg("VXTS", "raw_value") >= 1.18, "D_vix": leg("VIX", "raw_value") <= 13,
        "E": (leg("CAPE", "raw_value") >= 32) & (leg("NFCI", "raw_value") <= -0.15),
    }
    bench = build_market_benchmark(spx, fri, bde.HORIZONS, sessions=sessions)
    par = analyze_par_row(fri, spx, benchmark=bench, horizons=bde.HORIZONS, sessions=sessions)
    ctx = {"spx": spx, "sessions": sessions, "benchmark": bench, "par": par}
    out: dict[str, Any] = {}
    plan = {"B": (True, "13w", [None, 5, 10, 15, 20, 25, 30, 40, 50]),
            "D": (False, "1w", [None, 75, 80, 85, 90, 95]),
            "E": (False, "52w", [None, 75, 80, 85, 90, 95])}
    for c, (long_, h, cuts) in plan.items():
        rows = []
        for cut in cuts:
            if c == "B":
                ind = other["B"] if cut is None else other["B"] & (cf < cut)
            elif c == "E":
                ind = other["E"] if cut is None else other["E"] & (cf >= cut)
            else:  # D is 2-of-3
                legs = [other["D_vxts"].astype(int), other["D_vix"].astype(int)]
                if cut is not None:
                    legs.append((cf >= cut).astype(int))
                ind = sum(legs) >= 2
            s = ind.astype(float)
            spec = {"key": f"{c}_ctx_{cut}", "label": f"{c} other legs + CFTC {cut}", "long": long_, "h": h,
                    "cmp": "ge", "cut": 0.5, "nb": ()}
            g = bde.grade(ctx, s, spec)
            cell = bde.analyze_cell(bde._dates(s, "ge", 0.5), spx, benchmark=bench, horizons=bde.HORIZONS,
                                    sessions=sessions, long_side=long_)
            m = cell["metrics"][h]
            par_up = par["metrics"][h]["hit_pct"]
            rows.append({"cftc_cut": cut if cut is not None else ("none (2-of-2 VXTS+VIX)" if c == "D" else "none (other legs only)"),
                         "weeks": int(s.loc[s.index >= START].sum()), "episodes": g["a"]["n_episodes"], "graded": m["n"],
                         "raw_hit_side": m["hit_pct"], "par_side": par_up if long_ else round(100 - par_up, 2),
                         "mean": m["mean"], "par_mean": par["metrics"][h]["mean"], "mean_excess": m["mean_excess"],
                         "excess_hit": m["hit_excess_pct"], "rule_a": g["a"]["pass"], "low_n": g["a"]["low_n"], "rule_b": g["b"]["pass"],
                         "rule_c": g["c"]["pass"], "rule_e": g["e"]["pass"],
                         "episode_dates": [e["date"] for e in cell["all_episodes"]],
                         "episode_returns": [e.get(f"ret_{h}") for e in cell["all_episodes"]]})
        out[c] = {"horizon": h, "rows": rows}
    return out


# --------------------------------------------------------------------------- task 3
def task3(p: pd.DataFrame, pcts: dict[str, pd.Series]) -> dict[str, Any]:
    spxw = spx_with_50wma("2024-01-01")
    win = spxw.loc["2026-02-20":"2026-05-01"].copy()
    win["prior_above"] = spxw["above_50wma"].shift(1).loc[win.index]
    con = sqlite3.connect(f"file:{ROOT}/macro_intelligence/data/runic.db?mode=ro", uri=True)
    dr = pd.read_sql("select date, raw_value, pctile_rank_3yr, unconditional_pctile, signal_tier from daily_readings "
                     "where var_id='CFTC' and date between '2026-03-13' and '2026-04-24' order by date", con)
    cp = pd.read_sql("select date, fm_net, fm_pctile from cftc_positioning where date between '2026-03-13' and '2026-04-24' "
                     "and status='CONFIRMED' order by date", con)
    fires = pd.read_sql("select date, status from combo_fires where runic_combo='F' and date between '2026-01-01' and '2026-12-31' order by date", con)
    con.close()
    raw_roll = weekly_pctile_series(p["FM_net"], W)
    rep = {}
    for d in ("2026-03-17", "2026-03-24", "2026-03-31", "2026-04-07", "2026-04-14"):
        t = pd.Timestamp(d)
        rep[d] = {"fm_net": round(float(p.loc[t, "FM_net"]), 1), "fm_oi_pct": round(float(p.loc[t, "FM_oi"] * 100), 3),
                  "raw_rolling3y": round(float(raw_roll.loc[t]), 1),
                  "netoi_rolling3y": round(float(pcts["fm_r"].loc[t]), 1),
                  "netoi_full_history": round(float(pcts["fm_f"].loc[t]), 1),
                  "fmres_rolling3y": round(float(pcts["fmres_r"].loc[t]), 1)}
    return {"spx_weekly": [{"week": str(i.date()), "close": round(float(r.close), 2), "wma50": round(float(r.wma50), 2),
                            "weekly_ret_pct": round(float(r.weekly_ret_pct), 2), "above": bool(r.above_50wma),
                            "prior_above": bool(r.prior_above)} for i, r in win.iterrows()],
            "stored_daily_readings": dr.to_dict("records"),
            "stored_cftc_positioning_confirmed": cp.drop_duplicates("fm_net").to_dict("records"),
            "stored_combo_fires_F_2026": fires.to_dict("records"),
            "fm_percentile_by_report": rep}


# --------------------------------------------------------------------------- main
def main() -> None:
    p = build_panel()
    csv = pd.read_csv(q16.CFTC_CSV, parse_dates=["Date"]).set_index("Date")
    j = csv.index.intersection(p.index)
    check = {"weeks_compared": int(len(j)),
             "max_abs_diff_FM_net": float((csv.loc[j, "FM_Net"] - p.loc[j, "FM_net"]).abs().max()),
             "max_abs_diff_RM_net": float((csv.loc[j, "RM_Net"] - p.loc[j, "RM_net"]).abs().max()),
             "max_abs_diff_OI": float((csv.loc[j, "Open_Interest"] - p.loc[j, "OI"]).abs().max()),
             "panel_last_report": str(p.index[-1].date()), "csv_last_report": str(csv.index[-1].date())}
    pcts = {"fm_r": weekly_pctile_series(p["FM_oi"], W), "rm_r": weekly_pctile_series(p["RM_oi"], W),
            "fm_f": q16.full_history_pctile(p["FM_oi"]), "rm_f": q16.full_history_pctile(p["RM_oi"])}
    pcts["fmres_r"], beta = rolling_residual_pct(p["FM_oi"], p["RM_oi"])
    pcts["dfm13_r"] = pcts["fm_r"] - pcts["fm_r"].shift(13)

    spx, sessions = load_spx("2009-01-01"), _nyse_sessions()
    idx = p.index[p.index >= START]
    bench = build_market_benchmark(spx, idx, bde.HORIZONS, sessions=sessions)
    par = analyze_par_row(idx, spx, benchmark=bench, horizons=bde.HORIZONS, sessions=sessions)
    ctx = {"spx": spx, "sessions": sessions, "benchmark": bench, "par": par}
    fwd = pd.DataFrame({h: [forward_return_pct(spx, d, n, sessions=sessions) for d in idx] for h, n in
                        (("4w", 20), ("13w", 63), ("26w", 126))}, index=idx).astype(float)
    par_up = {h: round(float((fwd[h].dropna() > 0).mean() * 100), 1) for h in fwd}

    t1 = task1(p, pcts, fwd, par_up)
    t1["rolling_beta_fm_on_rm"] = {k: round(float(v), 3) for k, v in beta.loc[START:].describe()[["min", "50%", "max"]].items()}

    cells = [grade_cell(ctx, pcts[s["series"]], s, par) for s in grid_specs()]
    # release-lag sensitivity for every cell that clears everything (enter on the Friday release)
    for c in cells:
        if c["validated"]:
            s = next(x for x in grid_specs() if x["key"] == c["key"])
            lagged = pcts[s["series"]].copy()
            lagged.index = lagged.index + pd.Timedelta(days=3)
            c["friday_release_overall"] = bde.grade(ctx, lagged, s)["overall"]

    last = p.index[-1]
    live = {"report_date": str(last.date()), "fm_net": round(float(p.loc[last, "FM_net"]), 1),
            "open_interest": round(float(p.loc[last, "OI"]), 1), "fm_net_over_oi_pct": round(float(p.loc[last, "FM_oi"] * 100), 3),
            "fm_netoi_rolling3y_pct": round(float(pcts["fm_r"].iloc[-1]), 1),
            "fm_netoi_full_history_pct": round(float(pcts["fm_f"].iloc[-1]), 1),
            "fm_residual_rolling3y_pct": round(float(pcts["fmres_r"].iloc[-1]), 1),
            "fm_13w_change_in_rolling_pct": round(float(pcts["dfm13_r"].iloc[-1]), 1),
            "rm_netoi_rolling3y_pct": round(float(pcts["rm_r"].iloc[-1]), 1),
            "rm_netoi_full_history_pct": round(float(pcts["rm_f"].iloc[-1]), 1),
            "fm_raw_net_rolling3y_pct": round(float(weekly_pctile_series(p["FM_net"], W).iloc[-1]), 1)}
    t3 = task3(p, pcts)
    ctxc = combo_context(p, pcts, spx, sessions)
    res = {"data_check": check, "task2_combo_context": ctxc, "par": {h: {"mean": par["metrics"][h]["mean"], "up_rate": par["metrics"][h]["hit_pct"]}
                                         for h in bde.HORIZONS},
           "task1_hedge_mirror": t1, "task2_grid": cells, "live_latest_week": live, "task3_combo_F": t3}
    (HERE / "results_29oct_cftc.json").write_text(json.dumps(res, indent=2, default=str))
    rows = []
    for c in cells:
        b = c["b"]
        rows.append({"key": c["key"], "combo": c["spec"]["combo"], "series": c["spec"]["series"], "cut": c["spec"]["cut"],
                     "horizon": c["spec"]["h"], "live_cut": c["spec"]["live"], "weeks": c["n_weeks"],
                     "episodes": c["a"]["n_episodes"], "graded": c["a"]["n_with_return"],
                     "raw_hit_side": c["rohit_bar"]["raw_hit_side"], "par_side": c["rohit_bar"]["par_side"],
                     "excess_hit": b["excess_hit"], "mean": b["mean"], "par_mean": b["par_mean"], "median": b["median"],
                     "a": c["a"]["pass"], "low_n": c["a"]["low_n"], "b": b["pass"], "c": c["c"]["pass"], "d": c["d"]["pass"], "e": c["e"]["pass"],
                     "rules_a_e": c["overall"], "rohit_bar": c["rohit_bar"]["pass"], "validated": c["validated"],
                     "c_split_means": ";".join(f"{s['period']}:{s['n']}:{s['mean_excess']}" for s in c["c"]["splits"]),
                     "mean_excess_4w": c["e"]["mean_excess_4w"], "first_dates": ",".join(c["episode_dates"][:40])})
    pd.DataFrame(rows).to_csv(HERE / "grid_cells.csv", index=False)
    print(json.dumps({"check": check, "t1_verdict": t1["verdict"], "live": live}, indent=1))


if __name__ == "__main__":
    main()

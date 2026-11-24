"""Rohit 29 Oct Runic follow-ups: Combo C 2-leg replay, CPI print table, base rates, low-n fact patterns.

Read-only: opens macro_intelligence/data/runic.db with mode=ro and imports only pure functions
(evaluate_variable_tier, collapse). Inputs fetched by fetch_data.py into ./data/.
All outputs go to this folder (./out/).

Run:  .venv/bin/python docs/ssi_validation/rohit_29oct_runic/c_replay_and_bases/run_analysis.py
"""
from __future__ import annotations

import json
import math
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))

from src.macro_intelligence.engine.episodes import collapse  # noqa: E402  (pure function)
from src.macro_intelligence.engine.percentiles import evaluate_variable_tier  # noqa: E402

DATA = HERE / "data"
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
DB = REPO / "macro_intelligence" / "data" / "runic.db"
CFG = yaml.safe_load((REPO / "macro_intelligence" / "CONFIG.yaml").read_text())
VARS = {v["id"]: v for v in CFG["variables"]}
H = {"1M": 4, "3M": 13, "6M": 26}  # weekly steps, same as hit_rates._HORIZON_WEEKS


def ro() -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def daily(name: str) -> pd.Series:
    d = pd.read_csv(DATA / name, parse_dates=["date"])
    return d.set_index("date")["value"].sort_index()


def cal28(s: pd.Series) -> pd.Series:
    """Copy of yahoo_pull.calendar_pct_change(series, 28)."""
    s = s.sort_index()
    prior = s.reindex(s.index - pd.Timedelta(days=28), method="ffill")
    prior.index = s.index
    return (s / prior - 1) * 100


def on_friday(s: pd.Series, fridays: pd.DatetimeIndex, max_stale_days: int = 5) -> pd.Series:
    """Value at last observation on/before each Friday (Good Friday etc. take Thursday)."""
    s = s.dropna().sort_index()
    idx = s.index.searchsorted(fridays, side="right") - 1
    vals, out = s.values, []
    for f, i in zip(fridays, idx):
        out.append(vals[i] if i >= 0 and (f - s.index[i]).days <= max_stale_days else np.nan)
    return pd.Series(out, index=fridays)


SPX_D = daily("spx_yahoo.csv")
SPX_W = SPX_D.resample("W-FRI").last().dropna()          # same as yahoo_pull.spx_with_50wma
FWD = pd.DataFrame({k: (SPX_W.shift(-w) / SPX_W - 1) * 100 for k, w in H.items()})
FRIDAYS = SPX_W.index
LAST_SPX = SPX_W.index[-1]


def base(h: str, start, end, bullish: bool) -> dict:
    """Copy of hit_rates.spx_base_rate on our weekly close."""
    f = FWD[h].loc[pd.Timestamp(start): pd.Timestamp(end) if end else None].dropna()
    if f.empty:
        return {"base_rate": None, "base_n": 0}
    hit = (f > 0) if bullish else (f < 0)
    return {"base_rate": round(float(hit.mean()), 4), "base_avg": round(float(f.mean()), 2), "base_n": int(len(f)),
            "base_start": f.index.min().strftime("%Y-%m-%d"), "base_end": f.index.max().strftime("%Y-%m-%d")}


def binom_tail(k: int, n: int, p: float) -> float:
    """P(X >= k) for X ~ Bin(n, p)."""
    return float(sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def fwd_at(d: pd.Timestamp) -> dict:
    r = FWD.loc[d] if d in FWD.index else None
    return {f"spx_fwd_{k}": (None if r is None or pd.isna(r[k]) else round(float(r[k]), 2)) for k in H}


# ---------------------------------------------------------------- Task 1: Combo C two-leg replay
def task1() -> dict:
    spot, clf = daily("wti_spot_fred.csv"), daily("wti_clf_yahoo.csv")
    fr = FRIDAYS[FRIDAYS >= "2002-12-06"]
    wti_spot = on_friday(cal28(spot), fr)
    wti_clf = on_friday(cal28(clf), fr)
    with ro() as c:
        w = pd.DataFrame([dict(r) for r in c.execute(
            "SELECT date, raw_value FROM daily_readings WHERE var_id='WALCL' AND strftime('%w',date)='5'")])
    walcl = w.assign(date=pd.to_datetime(w["date"])).set_index("date")["raw_value"].reindex(fr)

    cpi = pd.read_csv(DATA / "cpi_fred.csv", parse_dates=["date", "first_release_date"])
    cpi["mom"] = cpi["value"].pct_change() * 100
    cpi = cpi.dropna(subset=["first_release_date"]).sort_values("first_release_date")

    gate_w, gate_b = CFG["named_combos"]["C"]["wti_4wk_min"], 0.8
    df = pd.DataFrame({"wti_spot_4w": wti_spot, "wti_clf_4w": wti_clf, "walcl_4w": walcl})
    df["walcl_leg"] = df["walcl_4w"] < gate_b               # flat (|x|<=0.8) or shrinking -> x < +0.8
    df["fire_spot"] = (df["wti_spot_4w"] >= gate_w) & df["walcl_leg"]
    df["fire_clf"] = (df["wti_clf_4w"] >= gate_w) & df["walcl_leg"]
    evaluable = df.dropna(subset=["wti_spot_4w", "walcl_4w"])

    rows = []
    for d, r in df[df["fire_spot"] | df["fire_clf"]].iterrows():
        prev = cpi[cpi["first_release_date"] <= d].tail(1)
        nxt = cpi[cpi["first_release_date"] > d].head(1)
        rows.append({
            "friday": d.strftime("%Y-%m-%d"),
            "wti_spot_4w_pct": round(r.wti_spot_4w, 2), "wti_clf_4w_pct": round(r.wti_clf_4w, 2),
            "walcl_4w_pct": round(r.walcl_4w, 3),
            "fires_on_spot": bool(r.fire_spot), "fires_on_clf": bool(r.fire_clf),
            "cpi_prev_release": prev["first_release_date"].iloc[0].strftime("%Y-%m-%d") if len(prev) else None,
            "cpi_prev_month": prev["date"].iloc[0].strftime("%Y-%m") if len(prev) else None,
            "cpi_prev_mom_actual": round(float(prev["mom"].iloc[0]), 2) if len(prev) else None,
            "cpi_next_release": nxt["first_release_date"].iloc[0].strftime("%Y-%m-%d") if len(nxt) else None,
            "cpi_next_month": nxt["date"].iloc[0].strftime("%Y-%m") if len(nxt) else None,
            "cpi_next_mom_actual": round(float(nxt["mom"].iloc[0]), 2) if len(nxt) else None,
            "cpi_consensus": "MISSING (Bloomberg pending)",
            **fwd_at(d),
        })
    cand = pd.DataFrame(rows)

    def episodes(mask_col: str) -> pd.DataFrame:
        dates = list(df.index[df[mask_col]])
        eps = []
        for g in collapse(dates):
            r0 = df.loc[g[0]]
            eps.append({"start": g[0].strftime("%Y-%m-%d"), "end": g[-1].strftime("%Y-%m-%d"), "fire_fridays": len(g),
                        "wti_spot_4w_pct": round(r0.wti_spot_4w, 2), "wti_clf_4w_pct": round(r0.wti_clf_4w, 2),
                        "walcl_4w_pct": round(r0.walcl_4w, 3), **fwd_at(g[0])})
        return pd.DataFrame(eps)

    ep_spot, ep_clf = episodes("fire_spot"), episodes("fire_clf")
    cand.to_csv(OUT / "t1_combo_c_2leg_candidate_fridays.csv", index=False)
    ep_spot.to_csv(OUT / "t1_combo_c_2leg_episodes_spot.csv", index=False)
    ep_clf.to_csv(OUT / "t1_combo_c_2leg_episodes_clf.csv", index=False)

    def stats(ep: pd.DataFrame) -> dict:
        out = {"episodes": int(len(ep))}
        s0, s1 = evaluable.index.min(), evaluable.index.max()
        for k in H:
            v = ep[f"spx_fwd_{k}"].dropna()
            b_all = base(k, s0, None, bullish=False)
            b_win = base(k, ep["start"].min(), ep["start"].max(), bullish=False)
            hit = int((v < 0).sum())
            out[k] = {"n_matured": int(len(v)), "spx_down": hit,
                      "hit_rate_down": round(hit / len(v), 4) if len(v) else None,
                      "median": round(float(v.median()), 2) if len(v) else None,
                      "mean": round(float(v.mean()), 2) if len(v) else None,
                      "base_all_evaluable_fridays": b_all, "base_fire_window": b_win,
                      "binom_p_vs_all_base": round(binom_tail(hit, len(v), b_all["base_rate"]), 4) if len(v) else None}
        return out

    # Crude look only, NOT the CPI leg: the leg needs actual - consensus >= +0.2pp and consensus is missing.
    # Here we flag episodes whose nearest CPI print (previous or next) had an ACTUAL m/m >= 0.4%.
    cm = cand.set_index("friday")
    ep_spot["cpi_prev_mom_actual"] = ep_spot["start"].map(cm["cpi_prev_mom_actual"])
    ep_spot["cpi_next_mom_actual"] = ep_spot["start"].map(cm["cpi_next_mom_actual"])
    ep_spot["actual_cpi_ge_0p4_proxy"] = (ep_spot[["cpi_prev_mom_actual", "cpi_next_mom_actual"]].max(axis=1) >= 0.4)
    ep_spot.to_csv(OUT / "t1_combo_c_2leg_episodes_spot.csv", index=False)
    proxy = {}
    for flag, g in ep_spot.groupby("actual_cpi_ge_0p4_proxy"):
        proxy[str(bool(flag))] = {k: {"n": int(g[f"spx_fwd_{k}"].notna().sum()),
                                      "down": int((g[f"spx_fwd_{k}"] < 0).sum()),
                                      "median": round(float(g[f"spx_fwd_{k}"].median()), 2)} for k in H}
    spot_only = sorted(set(df.index[df.fire_spot]) - set(df.index[df.fire_clf]))
    clf_only = sorted(set(df.index[df.fire_clf]) - set(df.index[df.fire_spot]))
    diff = df[["wti_spot_4w", "wti_clf_4w"]].dropna()
    res = {
        "label": "2 of 3 legs - CPI leg pending Bloomberg consensus",
        "rule": f"Friday close: WTI 28-day change >= +{gate_w}% AND WALCL 4-week change < +{gate_b}% (flat or shrinking)",
        "evaluable_fridays": int(len(evaluable)),
        "evaluable_range": [evaluable.index.min().strftime("%Y-%m-%d"), evaluable.index.max().strftime("%Y-%m-%d")],
        "candidate_fridays_spot": int(df.fire_spot.sum()), "candidate_fridays_clf": int(df.fire_clf.sum()),
        "fridays_fire_spot_only": [d.strftime("%Y-%m-%d") for d in spot_only],
        "fridays_fire_clf_only": [d.strftime("%Y-%m-%d") for d in clf_only],
        "spot_vs_clf_4w_diff_pp": {"median_abs": round(float((diff.wti_spot_4w - diff.wti_clf_4w).abs().median()), 3),
                                   "p95_abs": round(float((diff.wti_spot_4w - diff.wti_clf_4w).abs().quantile(.95)), 3),
                                   "corr": round(float(diff.corr().iloc[0, 1]), 4)},
        "spot": stats(ep_spot), "clf": stats(ep_clf),
        "crude_actual_cpi_proxy_not_the_leg": proxy,
        "existing_db_c_rows": None,
    }
    with ro() as c:
        res["existing_db_c_rows"] = [dict(r) for r in c.execute(
            "SELECT date, status, substr(COALESCE(macro_regime,''),1,80) AS regime FROM combo_fires WHERE runic_combo='C'")]
    return res


# ---------------------------------------------------------------- Task 2: CPI prints in the cancel probability
def task2() -> dict:
    clf, spot = daily("wti_clf_yahoo.csv"), daily("wti_spot_fred.csv")
    with ro() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT release_date, actual, consensus, surprise_pp, source, created_at FROM pending_releases "
            "WHERE release_type='CPI' ORDER BY release_date")]

    def chg(s, d):  # mirrors cpi_not_hot_given_wti
        cur, prior = s.loc[:d], s.loc[: d - pd.Timedelta(days=28)]
        if cur.empty or prior.empty or d - cur.index[-1] > pd.Timedelta(days=5):
            return None
        return round((float(cur.iloc[-1]) / float(prior.iloc[-1]) - 1) * 100, 2)

    cpi = pd.read_csv(DATA / "cpi_fred.csv", parse_dates=["date", "first_release_date"])
    cpi["mom"] = (cpi["value"].pct_change() * 100).round(2)
    rel = cpi.dropna(subset=["first_release_date"]).set_index("first_release_date")
    notes = {
        "2024-01-10": "Not a BLS release date (Dec-2023 CPI came out 11 Jan 2024); same print as the 2024-01-11 row",
        "2024-01-11": "Year-on-year figure (3.4 vs 3.1), not m/m; second row for the Dec-2023 print",
        "2024-02-10": "Not a BLS release date (Jan-2024 CPI came out 13 Feb 2024); actual 0.4 matches Feb-2024 m/m (0.41), not Jan (0.31)",
        "2026-05-20": "Not a BLS release date; duplicate of the Apr-2026 print released 12 May (bls_manual CSV row, consensus 0.3 vs TE 0.6)",
    }
    out = []
    for r in rows:
        d = pd.Timestamp(r["release_date"])
        if d in rel.index:
            r["fred_ref_month"] = rel.loc[d, "date"].strftime("%Y-%m")
            r["fred_mom_current_vintage"] = float(rel.loc[d, "mom"])
        else:
            r["fred_ref_month"], r["fred_mom_current_vintage"] = None, None
        r["data_note"] = notes.get(r["release_date"], "")
        clean = r["actual"] is not None and r["consensus"] is not None
        w = chg(clf, d) if clean else None
        out.append({**r, "wti_clf_4w_pct": w, "wti_spot_4w_pct": chg(spot, d) if clean else None,
                    "in_paired_sample": clean and w is not None,
                    "wti_below_5": (w is not None and w < 5.0),
                    "not_hot": (float(r["actual"]) <= float(r["consensus"])) if clean else None})
    t = pd.DataFrame(out)
    t.to_csv(OUT / "t2_cpi_prints_cancel_probability.csv", index=False)
    cond = t[t.in_paired_sample & t.wti_below_5]
    return {"n_rows": len(t), "n_prints_with_actual_and_consensus": int(t.in_paired_sample.sum()),
            "n_wti_below_5": int(len(cond)), "not_hot_in_conditional": int(cond.not_hot.sum()),
            "rate_if_shown": round(float(cond.not_hot.mean()), 4) if len(cond) else None,
            "rows": out}


# ---------------------------------------------------------------- Task 3: base rates
def _combo_a_fearful() -> dict:
    with ro() as c:
        fires = [r["date"] for r in c.execute("SELECT date FROM combo_fires WHERE runic_combo='A'")]
        sides = {}
        for d in fires:
            rd = {r["var_id"]: dict(r) for r in c.execute(
                "SELECT * FROM daily_readings WHERE date=? AND var_id IN ('NFCI','HY','WALCL','CNH')", (d,))}
            e = t_ = 0
            v = (rd.get("NFCI") or {}).get("raw_value") or 0
            e += v < -0.3; t_ += v > 0.3
            for k, up_is_tight in (("HY", True), ("WALCL", False), ("CNH", True)):
                di = (rd.get(k) or {}).get("direction")
                if di == "UP":
                    t_ += up_is_tight; e += not up_is_tight
                elif di == "DOWN":
                    e += up_is_tight; t_ += not up_is_tight
            sides[d] = "TIGHT" if t_ > e else "EASY" if e > t_ else "CONTESTED"
    tight = sorted(pd.Timestamp(d) for d, s in sides.items() if s == "TIGHT")
    res = {"fearful_rows": len(tight), "period": [tight[0].strftime("%Y-%m-%d"), tight[-1].strftime("%Y-%m-%d")]}
    with ro() as c:
        stored = {r["date"]: r["spx_6m"] for r in c.execute(
            "SELECT cf.date, fr.spx_6m FROM combo_fires cf JOIN forward_returns fr ON cf.combo_id=fr.combo_id "
            "WHERE cf.runic_combo='A' AND fr.spx_6m IS NOT NULL")}
    rows = []
    for name, gap in (("old_rule_gap_le_10d", 0), ("current_4wk_rule", 4)):
        firsts = [g[0] for g in collapse(tight, gap_weeks=gap)]
        v = pd.Series([FWD["6M"].get(d) for d in firsts], index=firsts).dropna()
        st = pd.Series([stored.get(d.strftime("%Y-%m-%d")) for d in firsts], index=firsts).dropna()
        res[name] = {"episodes": len(firsts),
                     "weekly_26w": {"n": int(len(v)), "down": int((v < 0).sum()), "hit": round(float((v < 0).mean()), 4)},
                     "stored_126_trading_days": {"n": int(len(st)), "down": int((st < 0).sum()),
                                                 "hit": round(float((st < 0).mean()), 4)},
                     "first_dates": [d.strftime("%Y-%m-%d") for d in firsts]}
        for d in firsts:
            rows.append({"rule": name, "episode_start": d.strftime("%Y-%m-%d"),
                         "spx_6m_weekly_26w": None if pd.isna(FWD["6M"].get(d)) else round(float(FWD["6M"][d]), 2),
                         "spx_6m_stored_126td": stored.get(d.strftime("%Y-%m-%d"))})
    pd.DataFrame(rows).to_csv(OUT / "t3_combo_a_fearful_episodes.csv", index=False)
    return res


def task3() -> dict:
    a = _combo_a_fearful()
    p0, p1 = a["period"]
    cur = base("6M", p0, p1, bullish=False)
    f6 = FWD["6M"].dropna()
    # daily (trading-day) version, 126 trading days
    dd = (SPX_D.shift(-126) / SPX_D - 1).dropna()
    # month starts: first trading day of each month
    ms = SPX_D.groupby(SPX_D.index.to_period("M")).head(1)
    ms_f = (SPX_D.shift(-126) / SPX_D - 1).reindex(ms.index).dropna()
    # calendar years
    yr = SPX_D.groupby(SPX_D.index.year).last()
    yr_ret = yr.pct_change().dropna()
    yr_ret = yr_ret[yr_ret.index < LAST_SPX.year]
    # non-overlapping 26-week blocks, averaged over the 26 phase offsets
    win = f6.loc[p0:p1]
    nono = [float((win.iloc[o::26] < 0).mean()) for o in range(26)]
    # rolling 5-year windows on the Friday grid (all matured Fridays since 1990)
    roll = (f6 < 0).astype(float).rolling(260).mean().dropna()
    roll_win = roll.loc[p0:p1]
    # the dates the combo could fire: A needs 2 of NFCI/HY/WALCL/CNH; replay rows begin 2007-02-02
    with ro() as c:
        first_a = c.execute("SELECT MIN(date) FROM combo_fires WHERE runic_combo='A'").fetchone()[0]
    alt = {
        "current_fire_window_fridays": cur,
        "all_matured_fridays_since_1990": base("6M", "1990-01-01", None, False),
        "all_matured_fridays_since_replay_start": base("6M", first_a, None, False),
        "all_matured_fridays_2003_on (WALCL start)": base("6M", "2003-01-31", None, False),
        "daily_126_trading_days_fire_window": {"base_rate": round(float((dd.loc[p0:p1] < 0).mean()), 4),
                                               "base_n": int(len(dd.loc[p0:p1]))},
        "daily_126_trading_days_since_replay_start": {"base_rate": round(float((dd.loc[first_a:] < 0).mean()), 4),
                                                      "base_n": int(len(dd.loc[first_a:]))},
        "month_start_6m_fire_window": {"base_rate": round(float((ms_f.loc[p0:p1] < 0).mean()), 4), "base_n": int(len(ms_f.loc[p0:p1]))},
        "month_start_6m_since_1990": {"base_rate": round(float((ms_f.loc["1990":] < 0).mean()), 4), "base_n": int(len(ms_f.loc["1990":]))},
        "calendar_year_down_since_1990": {"base_rate": round(float((yr_ret.loc[1990:] < 0).mean()), 4), "base_n": int(len(yr_ret.loc[1990:]))},
        "non_overlapping_26w_blocks_fire_window": {"base_rate_mean_over_phases": round(float(np.mean(nono)), 4),
                                                   "min": round(min(nono), 4), "max": round(max(nono), 4),
                                                   "blocks_per_phase": int(len(win.iloc[0::26]))},
        "rolling_5y_windows_since_1990": {"median": round(float(roll.median()), 4), "p10": round(float(roll.quantile(.1)), 4),
                                          "p90": round(float(roll.quantile(.9)), 4), "min": round(float(roll.min()), 4),
                                          "max": round(float(roll.max()), 4)},
        "rolling_5y_windows_ending_in_fire_window": {"median": round(float(roll_win.median()), 4),
                                                     "min": round(float(roll_win.min()), 4), "max": round(float(roll_win.max()), 4)},
    }
    # significance of FEARFUL against the bases
    sig = {}
    for rule in ("old_rule_gap_le_10d", "current_4wk_rule"):
        k, n = a[rule]["stored_126_trading_days"]["down"], a[rule]["stored_126_trading_days"]["n"]
        sig[rule] = {f"p_vs_{p}": round(binom_tail(k, n, p), 4) for p in (0.20, 0.25, 0.30)}

    # MR-033: 3M base as computed by the nightly on 16 Jul 2026 (spx_base_rate(close,'spx_3m',True,'1990-01-01',None))
    run = pd.Timestamp("2026-07-16")
    s = SPX_W.loc[:run]
    f3 = (s.shift(-13) / s - 1).dropna().loc["1990-01-01":]
    first_unmatured = s.index[-13]
    mr033 = {"run_date": "2026-07-16", "n_fridays": int(len(f3)),
             "first": f3.index.min().strftime("%Y-%m-%d"), "last": f3.index.max().strftime("%Y-%m-%d"),
             "spx_up_share": round(float((f3 > 0).mean()), 4), "spx_down_share": round(float((f3 < 0).mean()), 4),
             "flat_count": int((f3 == 0).sum()), "avg_3m_pct": round(float(f3.mean() * 100), 2),
             "last_friday_with_close_on_run_date": s.index[-1].strftime("%Y-%m-%d"),
             "first_friday_excluded": first_unmatured.strftime("%Y-%m-%d"),
             "today_recompute": base("3M", "1990-01-01", None, True)}
    # The 29.4% / 1,893 figure itself came from scripts/f4_v2_steepening_driver_split.py::unconditional_down_rate:
    # every W-FRI date since 1990, SPX close 63 NYSE trading days later (engine.forward_returns.forward_return_pct).
    for cutoff in ("2026-07-15", "2026-07-16"):
        d = SPX_D.loc["1990-01-01":cutoff]
        sess = d.index
        res_ = []
        for f in d.resample("W-FRI").last().dropna().index:
            i = sess.searchsorted(f, side="left")
            if i + 63 >= len(sess):
                continue
            p0_ = float(d.loc[:f].iloc[-1]); p1_ = float(d.iloc[i + 63])
            res_.append((f, (p1_ / p0_ - 1) * 100))
        r_ = pd.Series(dict(res_))
        mr033[f"f4_method_63td_data_to_{cutoff}"] = {
            "n_fridays": int(len(r_)), "first": r_.index.min().strftime("%Y-%m-%d"), "last": r_.index.max().strftime("%Y-%m-%d"),
            "spx_down_share": round(float((r_ < 0).mean()), 4), "avg_3m_pct": round(float(r_.mean()), 2)}
    return {"combo_a_fearful": a, "base_alternatives_6m_down": alt, "fearful_binomial": sig, "mr033": mr033}


# ---------------------------------------------------------------- Task 4: low-n EXTREME fact patterns
def task4() -> dict:
    with ro() as c:
        dr = pd.DataFrame([dict(r) for r in c.execute(
            "SELECT date, var_id, raw_value, unconditional_pctile, pctile_rank_3yr, signal_tier, direction, meta_json "
            "FROM daily_readings")])
    dr["date"] = pd.to_datetime(dr["date"])
    # HY 3y z on daily rows; VIX one-day % change on daily rows
    hy = dr[dr.var_id == "HY"].set_index("date")["raw_value"].sort_index()
    hy_z = {}
    for d in hy.index[hy.index.dayofweek == 4]:
        h = hy.loc[d - pd.DateOffset(years=3): d]
        if len(h) >= 30 and h.std():
            hy_z[d] = (h.iloc[-1] - h.mean()) / h.std()
    vix = dr[dr.var_id == "VIX"].set_index("date")["raw_value"].sort_index()
    vix_chg = (vix / vix.shift(1) - 1)

    fri = dr[dr.date.dt.dayofweek == 4].copy()
    # NFCI: CONFIG says full-history percentile from 1973, but runic.db only holds NFCI from 1990, so stored
    # early-1990s percentiles rank against a few months of data (e.g. -0.86 scored 98.7th in May 1992).
    # Recompute an expanding full-history percentile from FRED (1973-01-01 on) for every Friday.
    nf = daily("nfci_fred.csv")
    nf = nf[nf.index >= pd.Timestamp(VARS["NFCI"]["pctile_start"])]
    nf_rank = {}
    arr = nf.values
    for i, d in enumerate(nf.index):
        nf_rank[d] = float((arr[: i + 1] <= arr[i]).sum() / (i + 1) * 100)
    nf_s = pd.Series(nf_rank).sort_index()
    m = fri.var_id == "NFCI"
    fri.loc[m, "unconditional_pctile"] = on_friday(nf_s, pd.DatetimeIndex(fri.loc[m, "date"]), 6).values
    recs, agree = [], {}
    for _, r in fri.iterrows():
        vid = r.var_id
        if vid not in VARS or r.raw_value is None or pd.isna(r.raw_value):
            continue
        meta = json.loads(r.meta_json or "{}")
        if vid == "HY":
            meta["sd_3y_z"] = hy_z.get(r.date)
        if vid == "VIX":
            meta["single_day_pct_change"] = None if pd.isna(vix_chg.get(r.date, np.nan)) else float(vix_chg[r.date])
        p = r.unconditional_pctile if not pd.isna(r.unconditional_pctile) else r.pctile_rank_3yr
        p = None if p is None or pd.isna(p) else float(p)
        tier, direction = evaluate_variable_tier(vid, VARS[vid], float(r.raw_value), p, meta)
        tier = tier.value if hasattr(tier, "value") else str(tier)
        a = agree.setdefault(vid, [0, 0])
        a[0] += 1; a[1] += (str(tier).upper() == str(r.signal_tier).upper())
        if str(tier).upper().endswith("EXTREME"):
            recs.append({"var": vid, "side": direction, "date": r.date, "value": float(r.raw_value), "pctile": p})
    # CURVE variant: the stored steepen_4wk_bps meta is the larger of the 4-week change and the rise from the
    # post-inversion trough (fred_pull.steepen_bps_post_inversion_trough), so EXTREME-UP persists for years after
    # an inversion. Add a plain 4-Friday change >= +40bps variant so the "fast steepening" fact pattern is visible.
    cv = fri[fri.var_id == "CURVE"].set_index("date")["raw_value"].sort_index()
    c4 = cv.diff(4)
    gate = VARS["CURVE"]["extreme"]["steepen_4wk_bps"]
    for d, v in c4[c4 >= gate].items():
        recs.append({"var": "CURVE_4WK_ONLY", "side": "UP", "date": d, "value": float(v), "pctile": None})
    ex = pd.DataFrame(recs)

    ep_rows, summ = [], []
    for (vid, side), g in ex.groupby(["var", "side"]):
        by = g.set_index("date")
        span = fri[fri.var_id == vid.replace("_4WK_ONLY", "")].date
        b = {k: base(k, span.min(), None, True) for k in H}
        eps = collapse(list(by.index))
        vals = {k: [] for k in H}
        for grp in eps:
            d0 = grp[0]
            f = fwd_at(d0)
            ep_rows.append({"var": vid, "side": side, "entry": d0.strftime("%Y-%m-%d"), "last": grp[-1].strftime("%Y-%m-%d"),
                            "fire_fridays": len(grp), "value": round(by.loc[d0, "value"], 4),
                            "pctile": None if by.loc[d0, "pctile"] is None or pd.isna(by.loc[d0, "pctile"]) else round(by.loc[d0, "pctile"], 1),
                            **f})
            for k in H:
                if f[f"spx_fwd_{k}"] is not None:
                    vals[k].append(f[f"spx_fwd_{k}"])
        s = {"var": vid, "side": side, "data_start": span.min().strftime("%Y-%m-%d"), "episodes": len(eps),
             "fire_fridays": int(len(g)), "label": "validated-size (n>=8)" if len(eps) >= 8 else "fact pattern, not validated (n<8)"}
        for k in H:
            v = np.array(vals[k])
            s[f"n_{k}"] = int(len(v))
            s[f"median_{k}"] = round(float(np.median(v)), 2) if len(v) else None
            s[f"up_{k}"] = round(float((v > 0).mean()), 3) if len(v) else None
            s[f"base_up_{k}"] = b[k]["base_rate"]
            s[f"edge_up_pp_{k}"] = round((s[f"up_{k}"] - b[k]["base_rate"]) * 100, 1) if len(v) else None
            if len(v):
                k_up = int((v > 0).sum())
                # two-sided-ish: probability of a result at least this lopsided in the observed direction
                p_up = binom_tail(k_up, len(v), b[k]["base_rate"])
                p_dn = binom_tail(len(v) - k_up, len(v), 1 - b[k]["base_rate"])
                s[f"binom_p_{k}"] = round(min(p_up, p_dn), 4)
        summ.append(s)
    ep = pd.DataFrame(ep_rows)
    sm = pd.DataFrame(summ)
    ep.to_csv(OUT / "t4_extreme_episodes.csv", index=False)
    sm.to_csv(OUT / "t4_extreme_summary.csv", index=False)
    return {"tier_agreement_with_stored": {k: {"fridays": v[0], "same_tier": v[1]} for k, v in agree.items()},
            "summary": summ}


if __name__ == "__main__":
    res = {"spx_last_weekly_close": LAST_SPX.strftime("%Y-%m-%d"),
           "task1": task1(), "task2": task2(), "task3": task3(), "task4": task4()}
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: (v if k != "task4" else {"agree": v["tier_agreement_with_stored"]}) for k, v in res.items()},
                     indent=1, default=str)[:20000])

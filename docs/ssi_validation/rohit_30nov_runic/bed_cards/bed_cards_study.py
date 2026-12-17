"""Rohit 30 Nov 2026 -- tests 4 (CFTC in B), 5 (CFTC in E), outstanding 1 (D lists) and decisions 9+10
(per-card episodes / hit rate / own-horizon base / binomial p).

Read-only on the repo: runic.db opened with mode=ro, CFTC zips read through the engine loader (no
download: every zip is already cached), FRED NFCI / WTI spot / WALCL csvs saved in ./data. Writes only
into this folder.

Run from the repo root:
    .venv/bin/python docs/ssi_validation/rohit_30nov_runic/bed_cards/bed_cards_study.py

Conventions (fixed before scoring):
  * Daily cards (B, D, D_CONF, E, G1, G2) are checked every trading day at the SPX close.
    A, C and F are weekly by construction (Friday close).
  * Episodes: the shared 4-week rule (engine/episodes.collapse: a fire within 4 weeks + 10 days of the
    previous fire day joins it), dated at the first fire. F also keeps its 26-week window.
  * Forward SPX returns from the first-fire close: 1W=5, 2W=10, 1M=21, 3M=63, 6M=126, 12M=252 sessions.
  * Base = the same measure on every trading day of the card's own sample (matured only).
  * p = one-sided binomial (scipy binomtest, alternative='greater') of hits vs the base rate.
  * CFTC = Leveraged Money ("fast money") net / open interest, rolling 3-year rank (156 weeks, engine
    percentile_rank formula), valid once 3 full years of reports exist (from 2009-06-12).
    Point in time (decision 6): the Tuesday report is usable from the Friday close of the same week
    (15:30 ET release, before the 16:00 close). Holiday weeks (a federal holiday Mon-Fri) release the
    next Monday. Shutdown backlogs (2013, 2018-19, 2025) are released one report every 3.5 days from
    the shutdown's end (approximation of CFTC's catch-up schedule).
  * NFCI (decision 1, file 09 tiers): full-history percentile since 1973 (expanding), 4-week change;
    obs Friday F usable from F+5 (Wednesday release).
  * HY: FRED BAMLH0A0HYM2 as stored in runic.db; VIX / HY percentiles = stored rolling-3y
    unconditional_pctile (what the live detector reads).
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from src.macro_intelligence.engine.episodes import collapse  # noqa: E402

DB = REPO / "macro_intelligence/data/runic.db"
SPX_CSV = REPO / "macro_intelligence/data/ssi/yahoo/gspc.csv"
DATA = HERE / "data"
RES = HERE / "results"
RES.mkdir(exist_ok=True)

H = {"1W": 5, "2W": 10, "1M": 21, "3M": 63, "6M": 126, "12M": 252}
GAP_DAYS = 4 * 7 + 10
CFTC_START = "2009-06-12"          # 156 weekly reports after the first TFF report (2006-06-13)
SHUTDOWNS = [("2013-10-01", "2013-10-17"), ("2018-12-22", "2019-01-25"), ("2025-10-01", "2025-11-12")]
LOW_N = 8
P10 = 10.0                          # Rohit's "beats base by 10 points"


def ro():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def stored(var: str, fields=("raw_value", "unconditional_pctile", "signal_tier", "direction")) -> pd.DataFrame:
    with ro() as c:
        df = pd.read_sql(f"SELECT date, {', '.join(fields)} FROM daily_readings WHERE var_id=? ORDER BY date",
                         c, params=(var,), parse_dates=["date"])
    return df.drop_duplicates("date", keep="last").set_index("date")


def fred(name: str) -> pd.Series:
    s = pd.read_csv(DATA / f"{name}.csv", parse_dates=["observation_date"], na_values=".")
    return s.set_index("observation_date")[name].astype(float).dropna()


# ------------------------------------------------------------------ CFTC, point in time
def cftc_panel() -> pd.DataFrame:
    from src.macro_intelligence.data import cftc_pull as cp
    net = cp.fetch_cftc_fast_money_net(2006)
    oi = cp.fetch_cftc_open_interest(2006)
    df = pd.concat([net.rename("fm_net"), oi.rename("open_interest")], axis=1, join="inner").dropna()
    df = df[df.open_interest > 0].sort_index()
    df.index = pd.to_datetime(df.index)
    df["net_oi"] = df.fm_net / df.open_interest
    vals = df.net_oi.to_numpy()
    p3, pf = [], []
    for i, t in enumerate(df.index):
        w = vals[(df.index >= t - pd.DateOffset(years=3)) & (df.index <= t)]
        p3.append(100.0 * (w <= vals[i]).sum() / len(w) if t >= pd.Timestamp(CFTC_START) else np.nan)
        pf.append(100.0 * (vals[: i + 1] <= vals[i]).sum() / (i + 1) if i >= 51 else np.nan)
    df["pctile_3y"], df["pctile_full"] = p3, pf
    # release dates
    from pandas.tseries.holiday import USFederalHolidayCalendar
    hol = set(USFederalHolidayCalendar().holidays("2006-01-01", "2027-12-31"))
    rel = []
    for t in df.index:
        fri = t + pd.Timedelta(days=3)
        week = [t - pd.Timedelta(days=1) + pd.Timedelta(days=k) for k in range(5)]  # Mon..Fri
        r = fri + pd.Timedelta(days=3) if any(d in hol for d in week) else fri
        for a, b in SHUTDOWNS:
            a, b = pd.Timestamp(a), pd.Timestamp(b)
            if a - pd.Timedelta(days=3) < t <= b:
                k = int(((t - a).days) // 7) + 1
                r = max(r, b + pd.Timedelta(days=round(3.5 * k)))
        rel.append(r)
    df["release_date"] = rel
    df.index.name = "report_date"
    df.to_csv(DATA / "cftc_fm_netoi_point_in_time.csv")
    return df


def cftc_on(days: pd.DatetimeIndex, cf: pd.DataFrame, col="pctile_3y") -> pd.Series:
    # On any day use the newest report (by report date) released by then: shutdown backlogs are
    # released out of order relative to the reports that resume on schedule.
    r = cf.reset_index().sort_values(["release_date", "report_date"])
    r = r[r.report_date >= r.report_date.cummax()]
    s = r.set_index("release_date")[col]
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return s.reindex(s.index.union(days)).ffill().reindex(days)


# ------------------------------------------------------------------ NFCI file-09 tiers
def nfci_panel() -> pd.DataFrame:
    s = fred("NFCI")
    s = s[s.index >= "1973-01-01"]
    v = s.to_numpy()
    p_full = np.array([100.0 * (v[: i + 1] <= v[i]).sum() / (i + 1) for i in range(len(v))])
    p = pd.DataFrame({"nfci": s, "p_full": p_full, "d4": s.diff(4)}, index=s.index)
    p["tight"] = (p.p_full >= 85) | (p.d4 >= 0.075)           # TIGHT RARE+
    p["easy"] = p.p_full <= 15                                 # EASY RARE+
    p["tier"] = np.where((p.p_full >= 95) | (p.d4 >= 0.15), "EXTREME", np.where(p.tight, "RARE",
                np.where(p.p_full <= 5, "EXTREME", np.where(p.easy, "RARE", "NORMAL"))))
    p["dirn"] = np.where(p.tight, "UP", np.where(p.easy, "DOWN", None))
    p.index = p.index + pd.Timedelta(days=5)                   # usable from the Wednesday release
    return p


def ffill_on(s: pd.Series, days: pd.DatetimeIndex, limit_days: int | None = None) -> pd.Series:
    s = s[~s.index.duplicated(keep="last")].sort_index()
    out = s.reindex(s.index.union(days)).ffill().reindex(days)
    if limit_days is not None:
        src = pd.Series(s.index, index=s.index).reindex(s.index.union(days)).ffill().reindex(days)
        out[(days - pd.DatetimeIndex(src)).days > limit_days] = np.nan
    return out


# ------------------------------------------------------------------ daily panel
def daily_panel(cf: pd.DataFrame, nf: pd.DataFrame) -> pd.DataFrame:
    spx = pd.read_csv(SPX_CSV, parse_dates=["date"]).set_index("date")["close"].astype(float)
    spx = spx[~spx.index.duplicated(keep="last")].sort_index()
    days = spx.index[spx.index >= "1997-01-02"]
    d = pd.DataFrame(index=days)
    d["spx"] = spx.reindex(days)
    vix, vxts, hy, cape = stored("VIX"), stored("VXTS"), stored("HY"), stored("CAPE")
    d["vix"] = ffill_on(vix.raw_value, days, 5)
    d["vix_pct"] = ffill_on(vix.unconditional_pctile, days, 5)
    d["vxts"] = ffill_on(vxts.raw_value, days, 5)
    h = hy.raw_value.where(hy.raw_value < 50, hy.raw_value / 100.0)
    d["hy_bps"] = ffill_on(h, days, 7) * 100
    d["hy_pct"] = ffill_on(hy.unconditional_pctile, days, 7)
    hyd = h.reindex(h.index.union(days)).ffill()
    for name, lag in (("hy_4w_bps", 28), ("hy_13w_bps", 91)):
        prev = hyd.reindex(days - pd.Timedelta(days=lag), method="ffill").to_numpy()
        d[name] = (hyd.reindex(days).to_numpy() - prev) * 100
    d["cape"] = ffill_on(cape.raw_value, days, 40)
    d["cftc"] = cftc_on(days, cf)
    d["cftc_full"] = cftc_on(days, cf, "pctile_full")
    for c in ("nfci", "p_full", "d4", "tight"):
        d[f"nfci_{c}" if c != "nfci" else "nfci"] = ffill_on(nf[c], days, 12)
    d["near_high"] = d.spx >= 0.98 * d.spx.rolling(252, min_periods=200).max()
    px = d.spx.to_numpy()
    n = len(px)
    for k, hz in H.items():
        f = np.full(n, np.nan)
        f[: n - hz] = px[hz:] / px[: n - hz] * 100 - 100
        d[f"r{k}"] = f
    # G measure: fell 5% (and 10%) before rising 5% within 12M; NaN while unresolved and immature
    f5, f10, mx = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    for i in range(n):
        w = px[i + 1: i + 253] / px[i] - 1
        up = np.flatnonzero(w >= 0.05)
        for lvl, arr in ((-0.05, f5), (-0.10, f10)):
            dn = np.flatnonzero(w <= lvl)
            iu = up[0] if len(up) else None
            idn = dn[0] if len(dn) else None
            if idn is not None and (iu is None or idn < iu):
                arr[i] = 1
            elif iu is not None or len(w) == 252:
                arr[i] = 0
        if len(w) == 252:
            mx[i] = w.min() * 100
    d["fell5_first"], d["fell10_first"], d["maxfall12m"] = f5, f10, mx
    return d


# ------------------------------------------------------------------ helpers
def episodes(fire: pd.Series, window_weeks: int | None = None) -> list[list[pd.Timestamp]]:
    return collapse(list(fire.index[fire.fillna(False).astype(bool).values]), window_weeks=window_weeks)


def grade(first: list[pd.Timestamp], d: pd.DataFrame, col: str, bull: bool | None, sample: pd.DatetimeIndex):
    """bull True: hit = col > 0; False: hit = col < 0; None: col is already 0/1."""
    def hit(x):
        x = x.dropna()
        if bull is None:
            return x.astype(bool)
        return x > 0 if bull else x < 0
    v = d.loc[first, col] if len(first) else pd.Series(dtype=float)
    hv = hit(v)
    base = hit(d.loc[sample, col])
    n, k = len(hv), int(hv.sum())
    br = float(base.mean())
    p = float(binomtest(k, n, br, alternative="greater").pvalue) if n else None
    return {"episodes": n, "hits": k, "hit_rate": round(k / n, 4) if n else None, "base_rate": round(br, 4),
            "base_days": int(len(base)), "p_value": round(p, 4) if p is not None else None,
            "episodes_total": len(first)}


def fmt(v, nd=1, pct=True):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "not matured"
    v = round(float(v), nd) + 0.0
    return f"{v:+.{nd}f}%" if pct else f"{v:.{nd}f}"


def ep_table(eps, d, fire, extra_cols):
    rows = []
    for e in eps:
        a, b = e[0], e[-1]
        r = d.loc[a]
        row = {"first_fire": a.date(), "last_fire": b.date(), "fire_days": int(fire.loc[a:b].sum())}
        for c in extra_cols:
            row[c] = r[c]
        for k in H:
            row[f"spx_{k}"] = r[f"r{k}"]
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ cards
def b_rules(d):
    vix28 = (d.vix >= 28) & (d.vix_pct >= 80)
    vix25 = (d.vix >= 25) & (d.vix_pct >= 80)
    hy_or = (d.hy_bps >= 400) | (d.hy_pct >= 80)
    hy_and = (d.hy_bps >= 400) & (d.hy_pct >= 80)
    cftc = d.cftc <= 15
    return {
        "rohit_stated_with_cftc": vix28 & hy_or & cftc,
        "rohit_stated_no_cftc": vix28 & hy_or,
        "live_detector_with_cftc": vix25 & hy_and & cftc,
        "live_detector_no_cftc": vix25 & hy_and,
    }


def d_rules(d):
    vx, cf, vix = d.vxts >= 1.18, d.cftc >= 95, d.vix <= 15
    two = (vx.astype(int) + cf.astype(int) + vix.astype(int)) >= 2
    rec = two & d.near_high & d.cftc.notna()
    conf = (d.vxts >= 1.10) & (d.cftc >= 95) & (d.vix <= 18)
    return rec, conf


def e_rules(d):
    base = (d.cape >= 32) & (d.nfci_tight == False) & d.nfci_p_full.notna()  # noqa: E712
    return base & (d.cftc >= 85), base


def g_rules(d):
    g1 = (d.vxts < 1.00) & (d.hy_4w_bps >= 30) & (d.vix <= 20)
    g2 = (d.vxts < 1.05) & (d.hy_13w_bps >= 40) & (d.vix <= 20)
    return g1, g2


def weekly_frame(d: pd.DataFrame) -> pd.DataFrame:
    """Friday-close grid (last trading day of each W-FRI week)."""
    g = d.groupby(pd.Grouper(freq="W-FRI"))
    last_day = g.apply(lambda x: x.index.max() if len(x) else pd.NaT).dropna()
    w = d.loc[pd.DatetimeIndex(last_day.values)].copy()
    w["week"] = last_day.index
    return w


def combo_a(d: pd.DataFrame, nf: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    from src.macro_intelligence.engine.combo_detector import _is_rare_or_extreme
    w = weekly_frame(d)
    w = w[w.index >= "2007-01-05"]
    st = {v: stored(v) for v in ("NFCI", "HY", "WALCL", "CNH")}
    tier = ffill_on(pd.Series(nf.tier.values, index=nf.index), w.index, 12)
    rows = []
    for t in w.index:
        rd = {}
        for v, df in st.items():
            j = df.index.searchsorted(t, side="right") - 1
            if j >= 0 and (t - df.index[j]).days <= 14:
                rd[v] = df.iloc[j].to_dict()
        legs = (["NFCI"] if tier.loc[t] in ("RARE", "EXTREME") else []) + \
               [v for v in ("HY", "WALCL", "CNH") if _is_rare_or_extreme(rd.get(v))]
        vote = None
        if len(legs) >= 2:
            easy = tight = 0
            raw = (rd.get("NFCI") or {}).get("raw_value") or 0     # NFCI vote kept on +/-0.3 (file 09)
            easy += raw < -0.3
            tight += raw > 0.3
            for v, up_is in (("HY", "tight"), ("WALCL", "easy"), ("CNH", "tight")):
                dd = (rd.get(v) or {}).get("direction")
                if dd == "UP":
                    easy += up_is == "easy"
                    tight += up_is == "tight"
                elif dd == "DOWN":
                    easy += up_is == "tight"
                    tight += up_is == "easy"
            vote = "BRAVE" if easy > tight else "FEARFUL" if tight > easy else "CONTESTED"
        rows.append({"date": t, "legs": "+".join(legs), "vote": vote})
    a = pd.DataFrame(rows).set_index("date")
    return a, {}


def combo_c(d: pd.DataFrame) -> pd.Series:
    w = weekly_frame(d)
    wti = fred("DCOILWTICO")
    wti_chg = (wti / wti.reindex(wti.index - pd.Timedelta(days=28), method="ffill").set_axis(wti.index) - 1) * 100
    walcl = fred("WALCL")
    walcl_w = walcl.resample("W-FRI").last().dropna()
    mom = walcl_w.pct_change(4) * 100     # Wed obs, Thu release: usable at the Friday close
    w["wti_4w"] = ffill_on(wti_chg, w.index, 5)
    w["walcl_4w"] = ffill_on(mom, w.index, 10)
    w = w[w.index >= "2003-01-31"]
    return w, (w.wti_4w >= 10) & (w.walcl_4w < 0.8)


def combo_f(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """SPX weekly close back above its 50-week MA after >= 1 weekly close below, weekly gain >= +3%,
    CFTC 3y rank <= 50 (report public at that week's close). 26-week episode window."""
    last = d.groupby(pd.Grouper(freq="W-FRI")).apply(lambda x: x.index.max() if len(x) else pd.NaT).dropna()
    idx = pd.DatetimeIndex(last.values)
    w = pd.DataFrame({"close": d.spx.loc[idx].values, "cftc": d.cftc.loc[idx].values}, index=idx)
    w["wma50"] = w.close.rolling(50).mean()
    w["above"] = w.close > w.wma50
    w["prev_above"] = w.above.shift(1)
    w["gain"] = w.close.pct_change() * 100
    w = w[w.index >= CFTC_START]
    fire = w.above & (w.prev_above == False) & (w.gain >= 3.0) & (w.cftc <= 50)  # noqa: E712
    return w, fire


def card(name, first, d, col, bull, sample, measure, horizon, extra=None):
    g = grade(first, d, col, bull, sample)
    g.update({"measure": measure, "horizon": horizon,
              "sample_start": str(sample.min().date()), "sample_end": str(sample.max().date()),
              "low_n": g["episodes"] < LOW_N})
    if g["episodes"]:
        g["provisional_text"] = (f"Provisional ({g['episodes']} episodes, {round(100 * g['hit_rate'])}% vs "
                                 f"{round(100 * g['base_rate'])}% base)")
    else:
        g["provisional_text"] = "No matured episodes"
    if extra:
        g.update(extra)
    return g


def main():
    cf = cftc_panel()
    nf = nfci_panel()
    d = daily_panel(cf, nf)
    d.to_csv(DATA / "daily_panel.csv", index_label="date")
    out = {"run_date": pd.Timestamp.now().strftime("%Y-%m-%d"), "latest_spx": str(d.index.max().date()),
           "latest_cftc_report": str(cf.index.max().date()), "latest_cftc_release": str(cf.release_date.max().date()),
           "latest_nfci_obs": str((nf.index.max() - pd.Timedelta(days=5)).date())}
    cards, conflicts = {}, []
    cs = d.index[d.index >= CFTC_START]
    dc = d.loc[cs]

    # ---------------- TEST 4: B with / without CFTC
    rules = b_rules(dc)
    b_res, b_eps = {}, {}
    for k, m in rules.items():
        eps = episodes(m)
        first = [e[0] for e in eps]
        b_eps[k] = eps
        b_res[k] = card(k, first, d, "r3M", True, cs, "SPX up at 3M", "3M")
        b_res[k]["fire_days"] = int(m.sum())
        b_res[k]["first_dates"] = [str(x.date()) for x in first]
    # full-sample context for the no-CFTC rules (1997 on; CFTC rank unavailable before 2009-06)
    full = d.index[d.vix_pct.notna() & d.hy_pct.notna()]
    rf = b_rules(d.loc[full])
    for k in ("rohit_stated_no_cftc", "live_detector_no_cftc"):
        eps = episodes(rf[k])
        b_res[k + "_since_1997"] = card(k, [e[0] for e in eps], d, "r3M", True, full, "SPX up at 3M", "3M")
        b_res[k + "_since_1997"]["first_dates"] = [str(e[0].date()) for e in eps]
    # adds / removes: no-CFTC episodes that the CFTC leg removes (no with-CFTC fire inside them), and
    # with-CFTC episodes that start on a different date than the no-CFTC episode that contains them
    def add_remove(with_k, without_k):
        mw = rules[with_k]
        rows = []
        for e in b_eps[without_k]:
            a, b = e[0], e[-1]
            inside = mw.loc[a:b]
            fw = inside[inside].index
            r = d.loc[a]
            rows.append({"no_cftc_first": str(a.date()), "no_cftc_last": str(b.date()),
                         "vix": round(r.vix, 1), "vix_pct": round(r.vix_pct, 0), "hy_bps": round(r.hy_bps),
                         "hy_pct": round(r.hy_pct, 0), "cftc_pct_3y": None if np.isnan(r.cftc) else round(r.cftc, 1),
                         "min_cftc_in_episode": round(float(d.loc[a:b, "cftc"].min()), 1),
                         "with_cftc_fires_inside": len(fw),
                         "with_cftc_first": str(fw[0].date()) if len(fw) else "",
                         "cftc_leg_effect": "kept (same first date)" if len(fw) and fw[0] == a else
                         ("kept, later entry" if len(fw) else "REMOVED by CFTC leg"),
                         "spx_3m_from_no_cftc_first": r.r3M,
                         "spx_3m_from_with_cftc_first": d.loc[fw[0], "r3M"] if len(fw) else np.nan})
        return pd.DataFrame(rows)
    ar_rohit = add_remove("rohit_stated_with_cftc", "rohit_stated_no_cftc")
    ar_live = add_remove("live_detector_with_cftc", "live_detector_no_cftc")
    ar_rohit.to_csv(RES / "test4_B_rohit_stated_add_remove.csv", index=False)
    ar_live.to_csv(RES / "test4_B_live_detector_add_remove.csv", index=False)
    for k, eps in b_eps.items():
        ep_table(eps, d, rules[k], ["vix", "vix_pct", "hy_bps", "hy_pct", "cftc"]).to_csv(
            RES / f"test4_B_{k}_episodes.csv", index=False)

    def b_decide(nc):
        r = b_res[nc]
        edge = (r["hit_rate"] - r["base_rate"]) * 100 if r["episodes"] else -99
        return {"episodes": r["episodes"], "edge_pp": round(edge, 1),
                "pass_8": r["episodes"] >= 8 and edge >= P10, "pass_3_lown": r["episodes"] >= 3 and edge >= P10}
    dec_b = {k: b_decide(k) for k in ("rohit_stated_no_cftc", "live_detector_no_cftc")}
    br = dec_b["rohit_stated_no_cftc"]
    if br["pass_8"] and br["pass_3_lown"]:
        b_variant = "no_cftc"
    elif not br["pass_8"] and not br["pass_3_lown"]:
        b_variant = "as_is"
    else:
        b_variant = "as_is"
        conflicts.append("Test 4 (B): >=8 rule and >=3 LOW-N rule disagree on adopting B without CFTC "
                         f"({br}); default kept (B as is) -- question for Rohit.")
    out["test4_B"] = {"results": b_res, "decision_inputs": dec_b, "b_variant": b_variant}

    # ---------------- TEST 5: E with / without CFTC
    e_with, e_without = e_rules(d)
    e_res = {}
    e_eps = {}
    for k, m, start in (("with_cftc", e_with, CFTC_START), ("without_cftc", e_without, "2007-01-01"),
                        ("without_cftc_since_2009_06", e_without, CFTC_START),
                        ("without_cftc_since_1997", e_without, "1997-01-02")):
        smp = d.index[(d.index >= start) & d.cape.notna() & d.nfci_p_full.notna()]
        eps = episodes(m.loc[smp])
        e_eps[k] = eps
        first = [x[0] for x in eps]
        r = card(k, first, d, "r12M", False, smp, "SPX down at 12M", "12M")
        r["fire_days"] = int(m.loc[smp].sum())
        r["first_dates"] = [str(x.date()) for x in first]
        r["avg_12m_all_matured"] = round(float(d.loc[first, "r12M"].dropna().mean()), 2) if first else None
        r["base_avg_12m"] = round(float(d.loc[smp, "r12M"].dropna().mean()), 2)
        for lo, hi in (("2007-01-01", "2016-12-31"), ("2017-01-01", "2026-12-31"), ("1997-01-01", "2006-12-31")):
            f = [x for x in first if pd.Timestamp(lo) <= x <= pd.Timestamp(hi)]
            v = d.loc[f, "r12M"].dropna() if f else pd.Series(dtype=float)
            r[f"avg_12m_{lo[:4]}_{hi[2:4]}"] = {"episodes": len(f), "matured": int(len(v)),
                                                 "avg_12m": round(float(v.mean()), 2) if len(v) else None}
        e_res[k] = r
        ep_table(eps, d, m, ["cape", "nfci", "nfci_p_full", "nfci_d4", "cftc"]).to_csv(
            RES / f"test5_E_{k}_episodes.csv", index=False)
    # add / remove table on the common sample (2009-06 on): every no-CFTC episode, with CFTC effect
    rows = []
    for e in e_eps["without_cftc_since_2009_06"]:
        a, b = e[0], e[-1]
        inside = e_with.loc[a:b]
        fw = inside[inside].index
        rows.append({"no_cftc_first": str(a.date()), "no_cftc_last": str(b.date()),
                     "no_cftc_fire_days": int(e_without.loc[a:b].sum()),
                     "cape": round(d.loc[a, "cape"], 1), "cftc_pct_3y_on_first": round(d.loc[a, "cftc"], 1),
                     "with_cftc_episode_starts_inside": ", ".join(
                         str(x[0].date()) for x in e_eps["with_cftc"] if a <= x[0] <= b),
                     "cftc_leg_effect": "REMOVED by CFTC leg" if not len(fw) else
                     ("kept (same first date)" if fw[0] == a else "kept, later entry / split"),
                     "spx_12m_from_no_cftc_first": d.loc[a, "r12M"]})
    pd.DataFrame(rows).to_csv(RES / "test5_E_add_remove.csv", index=False)
    pw = {}
    for per in ("2007_16", "2017_26"):
        key = f"avg_12m_{per}"
        w_, wo = e_res["with_cftc"][key], e_res["without_cftc"][key]
        diff = (w_["avg_12m"] - wo["avg_12m"]) if (w_["avg_12m"] is not None and wo["avg_12m"] is not None) else None
        pw[per] = {"with_cftc": w_, "without_cftc": wo, "with_minus_without": None if diff is None else round(diff, 2),
                   "lowers_by_5": diff is not None and diff <= -5}
    e_cftc = "gate" if all(v["lowers_by_5"] for v in pw.values()) else "flag"
    out["test5_E"] = {"results": e_res, "periods": pw, "e_cftc": e_cftc}

    # ---------------- OUTSTANDING 1: D lists
    rec, conf = d_rules(dc)
    eps_d, eps_c = episodes(rec), episodes(conf)
    def d_rows(eps, fire, other_fire, other_eps):
        rr = []
        for e in eps:
            a, b = e[0], e[-1]
            r = d.loc[a]
            near = [x for x in other_eps if x[0] <= b + pd.Timedelta(days=GAP_DAYS) and x[-1] >= a - pd.Timedelta(days=GAP_DAYS)]
            rr.append({"first_fire": str(a.date()), "last_fire": str(b.date()), "fire_days": int(fire.loc[a:b].sum()),
                       "vxts": round(r.vxts, 3), "vix": round(r.vix, 2), "cftc_pct_3y": round(r.cftc, 1),
                       "spx_vs_52w_high_pct": round((r.spx / d.spx.loc[:a].tail(252).max() - 1) * 100, 2),
                       "legs_met": "+".join(n for n, ok in (("VXTS", r.vxts >= 1.18), ("CFTC", r.cftc >= 95),
                                                           ("VIX", r.vix <= 15)) if ok),
                       "spx_1W": r.r1W, "spx_2W": r.r2W, "spx_1M": r.r1M, "spx_3M": r.r3M,
                       "other_active_on_first": bool(other_fire.loc[a]),
                       "other_fire_days_inside": int(other_fire.loc[a:b].sum()),
                       "other_episode_within_4w": ", ".join(str(x[0].date()) for x in near)})
        return pd.DataFrame(rr)
    td = d_rows(eps_d, rec, conf, eps_c)
    tc = d_rows(eps_c, conf, rec, eps_d)
    tc["legs_met"] = "VXTS+CFTC+VIX"
    td.to_csv(RES / "outstanding1_D_recommended_episodes.csv", index=False)
    tc.to_csv(RES / "outstanding1_D_confirmed_episodes.csv", index=False)
    out["outstanding1_D"] = {"D_episodes": len(eps_d), "D_CONF_episodes": len(eps_c),
                             "D_active_on_first_D_CONF_day": int(tc.other_active_on_first.sum()),
                             "D_active_any_day_inside_D_CONF": int((tc.other_fire_days_inside > 0).sum()),
                             "D_fire_days": int(rec.sum()), "D_CONF_fire_days": int(conf.sum()),
                             "D_live_today": bool(rec.iloc[-1]), "D_CONF_live_today": bool(conf.iloc[-1]),
                             "today_legs": {"date": str(dc.index[-1].date()), "vxts": round(dc.vxts.iloc[-1], 3),
                                            "vix": round(dc.vix.iloc[-1], 2), "cftc": round(dc.cftc.iloc[-1], 1),
                                            "near_high": bool(dc.near_high.iloc[-1])}}

    # ---------------- DECISIONS 9 + 10: per-card stats
    # A
    a, _ = combo_a(d, nf)
    a.to_csv(RES / "card_A_weekly_fires.csv")
    a_smp = d.index[(d.index >= a.index.min())]
    for side, bull in (("BRAVE", True), ("FEARFUL", False)):
        eps = episodes(a.vote == side)
        first = [e[0] for e in eps]
        cards[f"A_{side}"] = card(side, first, d, "r6M", bull, a_smp,
                                  f"SPX {'up' if bull else 'down'} at 6M", "6M",
                                  {"first_dates": [str(x.date()) for x in first], "fire_weeks": int((a.vote == side).sum())})
    # B (as decided by test 4: Rohit-stated definition, variant chosen)
    bk = "rohit_stated_no_cftc" if b_variant == "no_cftc" else "rohit_stated_with_cftc"
    cards["B"] = {k: v for k, v in b_res[bk].items()}
    cards["B"]["definition"] = bk
    # C (2 of 3 legs: CPI consensus exists for 12 prints only)
    cw, cfire = combo_c(d)
    eps = episodes(cfire)
    c_smp = d.index[d.index >= cw.index.min()]
    first = [e[0] for e in eps]
    cards["C"] = card("C", first, d, "r6M", False, c_smp, "SPX down at 6M", "6M",
                      {"note": "2 of 3 legs (WTI spot 4w >= +10%, WALCL 4w < +0.8%); CPI-surprise leg not applied: "
                               "consensus stored for 12 prints only (2024 on)", "first_dates": [str(x.date()) for x in first]})
    pd.DataFrame({"first_fire": [e[0].date() for e in eps], "last_fire": [e[-1].date() for e in eps],
                  "wti_4w": [cw.loc[e[0], "wti_4w"] for e in eps], "walcl_4w": [cw.loc[e[0], "walcl_4w"] for e in eps],
                  "spx_6M": [d.loc[e[0], "r6M"] for e in eps]}).to_csv(RES / "card_C_2leg_episodes.csv", index=False)
    # D, D_CONF
    for nm, eps in (("D", eps_d), ("D_CONF", eps_c)):
        first = [e[0] for e in eps]
        cards[nm] = card(nm, first, d, "r1M", False, cs, "SPX down at 1M", "1M",
                         {"first_dates": [str(x.date()) for x in first]})
    # E (with CFTC leg, as the card stands; e_cftc says whether it gates)
    ek = "with_cftc" if e_cftc == "gate" else "without_cftc_since_1997"   # flag only: card = CAPE + NFCI
    cards["E"] = {k: v for k, v in e_res[ek].items() if not k.startswith("avg_12m_")}
    cards["E"]["e_cftc"] = e_cftc
    # F
    fw, ffire = combo_f(d)
    eps = episodes(ffire, window_weeks=26)
    first = [e[0] for e in eps]
    cards["F"] = card("F", first, d, "r6M", True, cs, "SPX up at 6M", "6M",
                      {"first_dates": [str(x.date()) for x in first],
                       "note": "R3 (vxts_cot) owns the decision-6 F re-derive; this is the same rule for the card"})
    # G1, G2
    g1, g2 = g_rules(d)
    gs = d.index[(d.index >= "2007-01-03") & d.vxts.notna()]
    for nm, m in (("G1", g1), ("G2", g2)):
        eps = episodes(m.loc[gs])
        first = [e[0] for e in eps]
        cards[nm] = card(nm, first, d, "fell5_first", None, gs, "SPX fell 5% before rising 5% within 12M", "12M",
                         {"first_dates": [str(x.date()) for x in first],
                          "note": "R1 (g/) decisions.json is authoritative for G"})
        ep_table(eps, d, m, ["vxts", "hy_4w_bps", "hy_13w_bps", "vix", "fell5_first", "fell10_first", "maxfall12m"]).to_csv(
            RES / f"card_{nm}_episodes.csv", index=False)

    keys = ["episodes", "hits", "hit_rate", "base_rate", "measure", "horizon", "sample_start", "sample_end",
            "p_value", "low_n", "provisional_text"]
    combo_cards = {k: {kk: cards[k].get(kk) for kk in keys} for k in
                   ("A_BRAVE", "A_FEARFUL", "B", "C", "D", "D_CONF", "E", "F", "G1", "G2")}
    pd.DataFrame(combo_cards).T.to_csv(RES / "combo_cards.csv", index_label="card")
    out["cards_full"] = cards

    bl = dec_b["live_detector_no_cftc"]
    if (bl["pass_8"] and bl["pass_3_lown"]) != (b_variant == "no_cftc"):
        conflicts.append(
            "Test 4 (B) depends on the definition. Rohit's stated B (VIX>=28 & >=80th, HY>=400bps OR >=80th): "
            f"B without CFTC {br['episodes']} episodes, 3M up edge {br['edge_pp']:+.1f}pp -> keep B as is. Live detector B "
            f"(VIX>=25 & >=80th, HY>=400bps AND >=80th): {bl['episodes']} episodes, edge {bl['edge_pp']:+.1f}pp -> would adopt "
            "no-CFTC. b_variant follows Rohit's stated definition (as_is); confirm which B definition is meant.")
    w7 = pw["2007_16"]
    if w7["with_cftc"]["episodes"] == 0 and w7["without_cftc"]["episodes"] == 0:
        on_days = int(e_without.loc["2024-01-01":].sum())
        conflicts.append(
            "Test 5 (E): the 2007-16 half has no E episodes with or without the CFTC leg (CAPE never reached 32 in "
            f"2007-16; max {d.loc['2007':'2016', 'cape'].max():.1f}), so 'lowers by 5 pts in BOTH periods' cannot be met "
            f"and the rule returns flag only. In 2017-26 the CFTC leg lowers the avg 12M return by "
            f"{-pw['2017_26']['with_minus_without']:.1f} pts. Without the CFTC gate E is on {on_days} of "
            f"{int((d.index >= '2024-01-01').sum())} trading days since Jan 2024 (one episode since 2024-02-02). "
            "Rule applied as written (flag); worth Rohit's confirmation.")
    decisions = {
        "b_variant": b_variant,
        "b_live_definition": "Live detector (combo_detector.evaluate_combo_b_legs + CONFIG named_combos.B): "
                             "VIX >= 25 AND VIX rolling-3y pctile >= 80; HY OAS >= 400bps AND HY rolling-3y pctile >= 80; "
                             "CFTC (Leveraged Money net/OI rolling-3y rank) <= 15. Rohit's 30 Nov text says VIX >= 28 and "
                             "HY >= 400bps OR >= 80th: two discrepancies (VIX 25 vs 28; HY AND vs OR).",
        "e_cftc": e_cftc,
        "combo_cards": combo_cards,
        "conflicts": conflicts,
        "reference": {
            "B_live_detector_definition_with_cftc": {k: b_res["live_detector_with_cftc"].get(k) for k in keys},
            "B_rohit_stated_no_cftc": {k: b_res["rohit_stated_no_cftc"].get(k) for k in keys},
            "E_with_cftc_gate": {k: e_res["with_cftc"].get(k) for k in keys},
            "E_card_definition_used": ek,
            "cftc_point_in_time": "Tuesday report usable from that week's Friday close; holiday week -> next Monday; "
                                  "3y rank of Leveraged Money net/OI from 2009-06-12",
        },
    }
    out["decisions"] = decisions
    (RES / "decisions.json").write_text(json.dumps(decisions, indent=2, default=str))
    (RES / "full_results.json").write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps({k: v for k, v in out.items() if k != "cards_full"}, indent=1, default=str)[:20000])


if __name__ == "__main__":
    main()

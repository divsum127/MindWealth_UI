#!/usr/bin/env python3
"""Rohit 12 Oct item 11 -- RBSA (CTA equity exposure) vs COT Fast Money.

Offline and point-in-time:
* RBSA is rebuilt with the production function ``rbsa_cta_equity_exposure`` but with the Yahoo
  loader pinned to the local cache (``macro_intelligence/data/ssi/yahoo``) -- no live fetch, no
  cache write.
* COT Fast Money is the restated E-mini-equivalent series, rebuilt in memory from the local TFF
  zip cache (same function the canonical CSV is exported from; checked identical to the CSV over
  the overlap). Positions dated Tuesday are stamped on the Friday release (+3 days).
* RBSA and ^GSPC are sampled at the Friday close (last trading day <= Friday).
* Forward SPX returns are close-to-close from that Friday, 1/4/12 weeks.

Outputs to docs/ssi_validation/rohit_12oct/ (Q6_*). Usage:
  .venv/bin/python scripts/ssi_rohit12oct_rbsa_vs_cot_fm.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from scipy import stats as st  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_intelligence.data import cftc_pull as C  # noqa: E402
from src.sentiment_superindex.data import yahoo_inputs as YI  # noqa: E402
from src.sentiment_superindex.data.scraper_utils import load_cached_series  # noqa: E402
from src.sentiment_superindex.data.yahoo_cache import cache_path_for  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
CSV_RESTATED = ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"
ASKED_START = pd.Timestamp("2009-06-02")
HORIZONS = (1, 4, 12)
BUCKETS = [
    ("z<=-1.5", -np.inf, -1.5, True),
    ("-1.5<z<=-1", -1.5, -1.0, True),
    ("-1<z<1", -1.0, 1.0, False),
    ("1<=z<1.5", 1.0, 1.5, False),
    ("z>=1.5", 1.5, np.inf, False),
]


def cache_only_close(ticker: str, start: str = "1990-01-01") -> pd.Series:
    s = load_cached_series(cache_path_for(ticker), value_col="close")
    return s.loc[s.index >= pd.Timestamp(start)]


def bucket_mask(z: pd.Series, lo: float, hi: float, hi_inclusive: bool) -> pd.Series:
    if np.isinf(lo) and lo < 0:  # z <= -1.5
        return z <= hi
    if np.isinf(hi):  # z >= 1.5
        return z >= lo
    if hi_inclusive:  # -1.5 < z <= -1
        return (z > lo) & (z <= hi)
    if lo == -1.0 and hi == 1.0:
        return (z > lo) & (z < hi)
    return (z >= lo) & (z < hi)  # 1 <= z < 1.5


def episodes(mask: pd.Series, gap: int) -> tuple[int, int]:
    """(runs of consecutive in-bucket weeks, greedy non-overlapping picks spaced >= gap weeks)."""
    idx = np.flatnonzero(mask.to_numpy())
    if idx.size == 0:
        return 0, 0
    runs = 1 + int(np.sum(np.diff(idx) > 1))
    picks, last = 0, -10**9
    for i in idx:
        if i - last >= gap:
            picks, last = picks + 1, i
    return runs, picks


def bucket_table(z: pd.Series, fwd: pd.DataFrame, label: str) -> list[dict]:
    rows = []
    for h in HORIZONS:
        col = f"fwd_{h}w"
        valid = fwd[col].notna() & z.notna()
        uncond = fwd.loc[valid, col].mean()
        uncond_hit = (fwd.loc[valid, col] > 0).mean()
        for name, lo, hi, inc in BUCKETS:
            m = bucket_mask(z, lo, hi, inc) & valid
            r = fwd.loc[m, col]
            runs, nonov = episodes(m, h)
            rows.append(
                {
                    "series": label, "horizon_w": h, "bucket": name, "n": int(m.sum()),
                    "episodes_runs": runs, "non_overlapping_n": nonov,
                    "mean_pct": 100 * r.mean() if len(r) else np.nan,
                    "median_pct": 100 * r.median() if len(r) else np.nan,
                    "hit_rate_pct": 100 * (r > 0).mean() if len(r) else np.nan,
                    "excess_mean_pct": 100 * (r.mean() - uncond) if len(r) else np.nan,
                    "excess_hit_pp": 100 * ((r > 0).mean() - uncond_hit) if len(r) else np.nan,
                    "uncond_mean_pct": 100 * uncond, "uncond_hit_pct": 100 * uncond_hit,
                }
            )
    return rows


def ols_hac(y: pd.Series, X: pd.DataFrame, lags: int) -> dict:
    d = pd.concat([y, X], axis=1).dropna()
    res = sm.OLS(d.iloc[:, 0], sm.add_constant(d.iloc[:, 1:])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    out = {"n": int(res.nobs), "r2": float(res.rsquared), "adj_r2": float(res.rsquared_adj), "hac_lags": lags}
    for k in res.params.index:
        out[k] = {"coef": float(res.params[k]), "t_hac": float(res.tvalues[k]), "p_hac": float(res.pvalues[k])}
    return out


def corr(a: pd.Series, b: pd.Series) -> dict:
    d = pd.concat([a, b], axis=1).dropna()
    p = st.pearsonr(d.iloc[:, 0], d.iloc[:, 1])
    s = st.spearmanr(d.iloc[:, 0], d.iloc[:, 1])
    return {"n": len(d), "pearson": float(p[0]), "pearson_p_iid": float(p[1]),
            "spearman": float(s[0]), "spearman_p_iid": float(s[1])}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    # ---- RBSA (daily, production function, cache-only prices) ----
    YI.cached_yahoo_close = cache_only_close
    rbsa_daily = YI.rbsa_cta_equity_exposure(21, "2015-01-01")
    raw_coef_start = rbsa_daily.index.min()

    # ---- COT FM, restated, from local zips (no network: every zip is already cached) ----
    raw = C._download_frames(2006)
    fm = C._emini_equivalent_series(raw, asset_manager=False)
    oi = C._emini_equivalent_series(raw, open_interest=True)
    csv = pd.read_csv(CSV_RESTATED, parse_dates=["Date"], index_col="Date")
    ov = csv.index.intersection(fm.index)
    max_diff = float((fm.reindex(ov) - csv.loc[ov, "FM_Net"]).abs().max())
    cot = pd.DataFrame({"fm_net": fm, "fm_oi": fm / oi}).dropna()
    cot.index = cot.index + pd.Timedelta(days=3)  # Tuesday positions -> Friday release
    cot = cot[cot.index.dayofweek == 4]

    # ---- SPX and RBSA at the Friday close ----
    spx = cache_only_close("^GSPC", "2005-01-01")
    fridays = pd.date_range("2009-06-05", spx.index.max(), freq="W-FRI")
    spx_f = spx.reindex(spx.index.union(fridays)).ffill().reindex(fridays)
    rbsa_f = rbsa_daily.reindex(rbsa_daily.index.union(fridays)).ffill().reindex(fridays)
    # do not carry RBSA forward into Fridays before it existed
    rbsa_f[fridays < rbsa_daily.index.min()] = np.nan
    fwd = pd.DataFrame({f"fwd_{h}w": spx_f.shift(-h) / spx_f - 1 for h in HORIZONS}, index=fridays)
    # a forward window must close on/before the last real SPX print
    for h in HORIZONS:
        fwd.loc[fridays + pd.Timedelta(weeks=h) > spx.index.max(), f"fwd_{h}w"] = np.nan

    w = pd.DataFrame({"rbsa": rbsa_f, "fm_net": cot["fm_net"].reindex(fridays),
                      "fm_oi": cot["fm_oi"].reindex(fridays), "spx": spx_f}).join(fwd)
    w.index.name = "friday_release"

    full_fm = w.loc[w.index >= ASKED_START].dropna(subset=["fm_net"]).copy()  # FM-only, 2009+
    common = w.dropna(subset=["rbsa", "fm_net"]).copy()
    sample_start = common.index.min()

    # z vs the FULL common sample (in-sample standardisation, stated in the report)
    for c in ("rbsa", "fm_net", "fm_oi"):
        common[f"z_{c}"] = (common[c] - common[c].mean()) / common[c].std()
        full_fm[f"z_{c}"] = (full_fm[c] - full_fm[c].mean()) / full_fm[c].std() if c != "rbsa" else np.nan

    res: dict = {
        "rbsa_daily_first": str(raw_coef_start.date()),
        "dbmf_first_price": str(cache_only_close("DBMF").index.min().date()),
        "asked_start": str(ASKED_START.date()), "common_sample_start": str(sample_start.date()),
        "common_sample_end": str(common.index.max().date()), "n_weeks_common": int(len(common)),
        "fm_restated_rebuild_vs_csv_max_abs_diff": max_diff,
        "fm_last_position_date": str((cot.index.max() - pd.Timedelta(days=3)).date()),
        "spx_last": str(spx.index.max().date()),
    }

    # ---- Q1: correlation and OLS RBSA ~ FM ----
    res["levels_corr_rbsa_fm_net"] = corr(common["rbsa"], common["fm_net"])
    res["levels_corr_rbsa_fm_oi"] = corr(common["rbsa"], common["fm_oi"])
    d = common[["rbsa", "fm_net", "fm_oi"]].diff()
    res["changes_corr_rbsa_fm_net"] = corr(d["rbsa"], d["fm_net"])
    res["changes_corr_rbsa_fm_oi"] = corr(d["rbsa"], d["fm_oi"])
    res["ols_levels_zrbsa_on_zfm_net"] = ols_hac(common["z_rbsa"], common[["z_fm_net"]], lags=12)
    res["ols_levels_zrbsa_on_zfm_oi"] = ols_hac(common["z_rbsa"], common[["z_fm_oi"]], lags=12)
    dz = common[["z_rbsa", "z_fm_net"]].diff()
    res["ols_changes_dzrbsa_on_dzfm_net"] = ols_hac(dz["z_rbsa"], dz[["z_fm_net"]], lags=4)
    # lead/lag on changes: does FM change lead RBSA change, or vice versa?
    res["changes_leadlag_pearson"] = {
        str(k): float(d["rbsa"].corr(d["fm_net"].shift(k))) for k in (-4, -2, -1, 0, 1, 2, 4)
    }
    # robustness: drop RBSA's first 252 trading days (trailing-max normaliser still warming up)
    warm = common.loc[common.index >= rbsa_daily.index[min(252, len(rbsa_daily) - 1)]]
    res["levels_corr_rbsa_fm_net_after_warmup"] = corr(warm["rbsa"], warm["fm_net"])
    # by year
    res["levels_corr_by_year"] = {
        str(y): float(g["rbsa"].corr(g["fm_net"])) for y, g in common.groupby(common.index.year) if len(g) > 20
    }

    # ---- Q2: forward SPX by z bucket ----
    rows = []
    rows += bucket_table(common["z_rbsa"], common, "RBSA (common sample)")
    rows += bucket_table(common["z_fm_net"], common, "COT FM net (common sample)")
    rows += bucket_table(common["z_fm_oi"], common, "COT FM/OI (common sample)")
    rows += bucket_table(full_fm["z_fm_net"], full_fm, "COT FM net (2009-06+ FM-only)")
    rows += bucket_table(full_fm["z_fm_oi"], full_fm, "COT FM/OI (2009-06+ FM-only)")
    buckets = pd.DataFrame(rows)
    buckets.round(3).to_csv(OUT / "Q6_forward_spx_by_bucket.csv", index=False)

    # ---- Q3: incremental value, fwd SPX on RBSA and FM jointly (and alone) ----
    inc = {}
    for h in (1, 4, 12):
        y = common[f"fwd_{h}w"] * 100
        lags = max(h, 4)
        inc[f"fwd_{h}w"] = {
            "rbsa_only": ols_hac(y, common[["z_rbsa"]], lags),
            "fm_only": ols_hac(y, common[["z_fm_net"]], lags),
            "joint_rbsa_fm": ols_hac(y, common[["z_rbsa", "z_fm_net"]], lags),
            "joint_rbsa_fm_oi": ols_hac(y, common[["z_rbsa", "z_fm_oi"]], lags),
        }
    res["forward_regressions_pct"] = inc
    for h in (4, 12):
        y = full_fm[f"fwd_{h}w"] * 100
        res["forward_regressions_pct"][f"fwd_{h}w"]["fm_only_2009plus"] = ols_hac(y, full_fm[["z_fm_net"]], h)

    common.round(6).to_csv(OUT / "Q6_weekly_panel.csv")
    (OUT / "Q6_results.json").write_text(json.dumps(res, indent=2, default=float))

    # ---- chart: both standardised series on one axis ----
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.plot(common.index, common["z_rbsa"], color="#7d3c98", lw=1.2, label="RBSA CTA equity exposure (z)")
    ax.plot(common.index, common["z_fm_net"], color="#c0392b", lw=1.6, label="COT Fast Money net, restated (z)")
    for lvl, ls in ((1, ":"), (1.5, "--")):
        for sgn in (1, -1):
            ax.axhline(sgn * lvl, color="grey", lw=0.7, ls=ls)
    ax.axhline(0, color="black", lw=0.6)
    lc = res["levels_corr_rbsa_fm_net"]
    cc = res["changes_corr_rbsa_fm_net"]
    ax.set_title(
        f"RBSA vs COT Fast Money, weekly at Friday COT release, {sample_start.date()} to {common.index.max().date()}\n"
        f"z vs full sample. Levels r = {lc['pearson']:.2f} (Spearman {lc['spearman']:.2f}); "
        f"weekly changes r = {cc['pearson']:.2f}; n = {lc['n']}",
        fontsize=11,
    )
    ax.set_ylabel("z-score (full-sample mean/sd)")
    ax.legend(loc="lower left", frameon=False, fontsize=9)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "Q6_rbsa_vs_cot_fm_z.png", dpi=140)

    print(json.dumps({k: v for k, v in res.items() if k != "forward_regressions_pct"}, indent=2, default=float))
    print(buckets.round(2).to_string())
    for h, v in inc.items():
        for k, m in v.items():
            coefs = {kk: (round(vv["coef"], 3), round(vv["t_hac"], 2)) for kk, vv in m.items() if isinstance(vv, dict)}
            print(h, k, "n", m["n"], "R2", round(m["r2"], 4), coefs)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Rohit 9 Oct item 9 -- rolling vs full-history normalisation for every SSI / COT input.

For each series:
  1. Drift diagnostics (whole sample, descriptive): rolling 5y mean/SD path, shift of the
     last-5y mean vs the first-5y mean in full-sample SD units, SD ratio, ADF / KPSS p-values on
     the weekly series, and "pinning" = the largest share of any non-overlapping 3-year block
     spent in the top or bottom decile of the full-sample percentile.
  2. Predictive comparison (point-in-time, no look-ahead): at every Friday t the input's
     percentile is computed against (a) rolling 5y, (b) rolling 3y (= COT 156w), (c) expanding
     "full history" using data up to t only, min 3 years. All three are scored on the SAME dates
     (series start + 5y onward). Forward SPX 4w / 12w from Friday closes. Metric: Spearman IC
     of the *signed* percentile (sign flipped where the engine flips it, so low = long side)
     vs forward return -> reported as skill = -IC (positive = works as a contrarian/long
     signal the way the engine reads it). Bucket spread = mean fwd return when signed pct <= 20
     minus when >= 80 (expected positive). Moving-block bootstrap (13-week blocks, 500 reps)
     gives a 90% CI on skill(rolling 5y) - skill(expanding).
  3. Verdict: drift class + IC difference -> recommendation vs Rohit's suggestion.

Read-only: loads series through the production loaders; writes only to
docs/ssi_validation/rohit_12oct/.

Usage: .venv/bin/python scripts/ssi_rohit12oct_rolling_vs_full.py
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

warnings.filterwarnings("ignore")

from src.macro_intelligence.data.fred_pull import fetch_fred_series  # noqa: E402
from src.sentiment_superindex.data.pull_all import load_all_series  # noqa: E402
from src.sentiment_superindex.data.yahoo_cache import cached_yahoo_close  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
COT_CSV = ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"
HORIZONS = (4, 12)
BOOT_REPS = 500
BOOT_BLOCK = 13
RNG = np.random.default_rng(20261013)

# key -> (label, sign, rohit suggestion, group). sign=-1 where the engine flips the z
# (high value = fear = long side), so that for every series "low signed value = long side".
SPEC: dict[str, tuple[str, int, str, str]] = {
    "fm_net_oi": ("COT Fast Money net / OI", 1, "FULL", "COT"),
    "rm_net_oi": ("COT Real Money net / OI", -1, "FULL", "COT"),
    "cftc_fm_net": ("COT Fast Money net (contracts, engine input)", 1, "FULL", "COT"),
    "cftc_rm_net": ("COT Real Money net (contracts, engine input)", -1, "FULL", "COT"),
    "rm_fm_div": ("COT RM-FM divergence (engine input)", -1, "FULL", "COT"),
    "vix": ("VIX level", -1, "FULL", "Vol"),
    "vix_ratio": ("VXTS (VIX3M / VIX)", 1, "FULL", "Vol"),
    "hy_spread": ("HY OAS (FRED BAMLH0A0HYM2)", -1, "FULL", "Credit"),
    "hyg_lqd": ("HYG / LQD price ratio (engine input)", 1, "FULL", "Credit"),
    "hyg_lqd_4w": ("HYG / LQD 4-week % change", 1, "FULL", "Credit"),
    "mcclellan": ("McClellan Oscillator", 1, "FULL", "Breadth"),
    "pct_above_200dma": ("% above 200DMA", 1, "FULL", "Breadth"),
    "nh_nl_ratio": ("New-high share (NH / (NH+NL))", 1, "FULL", "Breadth"),
    "aaii_spread": ("AAII bull-bear spread", 1, "FULL", "Survey"),
    "naaim_exposure": ("NAAIM exposure", 1, "FULL", "Survey"),
    "cnn_fg": ("CNN Fear & Greed", 1, "FULL", "Survey"),
    "put_call_ema": ("Put/Call ratio (EMA)", -1, "ROLLING", "Options"),
    "skew": ("CBOE SKEW", -1, "ROLLING", "Options"),
    "rbsa_cta": ("RBSA CTA equity exposure", 1, "ROLLING", "Positioning"),
}


# ----------------------------------------------------------------------------- data
def load_series() -> tuple[dict[str, pd.Series], dict[str, str]]:
    notes: dict[str, str] = {}
    raw = load_all_series()
    s: dict[str, pd.Series] = {}
    for k in SPEC:
        if k in raw and raw[k] is not None and len(raw[k]):
            s[k] = raw[k].dropna().astype(float).sort_index()

    cot = pd.read_csv(COT_CSV, parse_dates=["Date"]).set_index("Date").sort_index()
    s["fm_net_oi"] = (cot["FM_Net"] / cot["Open_Interest"]).dropna()
    s["rm_net_oi"] = (cot["RM_Net"] / cot["Open_Interest"]).dropna()
    # COT is as-of Tuesday, published Friday 15:30 ET -> usable from that Friday's close.
    for k in ("fm_net_oi", "rm_net_oi", "cftc_fm_net", "cftc_rm_net", "rm_fm_div"):
        if k in s:
            s[k] = s[k].copy()
            s[k].index = s[k].index + pd.Timedelta(days=3)

    s["vix"] = cached_yahoo_close("^VIX", "1990-01-01").dropna()
    hy = fetch_fred_series("BAMLH0A0HYM2", "1996-01-01").dropna()
    s["hy_spread"] = hy
    if len(hy) and hy.index.min() > pd.Timestamp("2020-01-01"):
        notes["hy_spread"] = (
            f"FRED returns only {hy.index.min():%Y-%m} onward (ICE licence now limits FRED to a "
            "rolling ~3 years). Too short for any drift or window test; not scored."
        )
    hl = s["hyg_lqd"]
    wk = hl.resample("W-FRI").last().dropna()
    s["hyg_lqd_4w"] = (wk / wk.shift(4) - 1.0).dropna()
    return s, notes


def weekly_spx() -> pd.Series:
    spx = cached_yahoo_close("^GSPC", "1990-01-01").dropna()
    return spx.resample("W-FRI").last().dropna()


# ----------------------------------------------------------------------------- drift
def weekly(series: pd.Series) -> pd.Series:
    return series.resample("W-FRI").last().dropna()


def drift_diagnostics(series: pd.Series) -> dict:
    from statsmodels.tsa.stattools import adfuller, kpss

    w = weekly(series)
    start, end = w.index.min(), w.index.max()
    sd_full = float(w.std())
    first = w.loc[: start + pd.DateOffset(years=5)]
    last = w.loc[end - pd.DateOffset(years=5):]
    shift = (float(last.mean()) - float(first.mean())) / sd_full if sd_full > 0 else np.nan
    sd_ratio = float(last.std()) / float(first.std()) if float(first.std()) > 0 else np.nan
    try:
        adf_p = float(adfuller(w.values, autolag="AIC")[1])
    except Exception:
        adf_p = np.nan
    try:
        warnings.simplefilter("ignore")
        kpss_p = float(kpss(w.values, regression="c", nlags="auto")[1])
    except Exception:
        kpss_p = np.nan
    # Pinning: full-sample percentile, worst non-overlapping 3-year block.
    pct = w.rank(pct=True)
    blocks = []
    b0 = start
    while b0 + pd.DateOffset(years=3) <= end + pd.Timedelta(days=7):
        blk = pct.loc[b0: b0 + pd.DateOffset(years=3)]
        blocks.append((b0, float((blk >= 0.9).mean()), float((blk <= 0.1).mean())))
        b0 = b0 + pd.DateOffset(years=3)
    tail = pct.loc[b0:]
    if len(tail) >= 52:
        blocks.append((b0, float((tail >= 0.9).mean()), float((tail <= 0.1).mean())))
    worst = max(blocks, key=lambda x: max(x[1], x[2])) if blocks else (start, np.nan, np.nan)
    max_pin = max(worst[1], worst[2]) if blocks else np.nan
    pin_side = "top" if blocks and worst[1] >= worst[2] else "bottom"
    years = (end - start).days / 365.25
    if years < 8:
        cls = "TOO SHORT"
    elif abs(shift) >= 1.0 or max_pin >= 0.5 or not (0.5 <= sd_ratio <= 2.0):
        cls = "DRIFT"
    elif abs(shift) < 0.5 and max_pin < 0.35 and 0.67 <= sd_ratio <= 1.5:
        cls = "STABLE"
    else:
        cls = "UNCLEAR"
    return {
        "start": f"{start:%Y-%m}",
        "end": f"{end:%Y-%m}",
        "years": round(years, 1),
        "n_weeks": int(len(w)),
        "mean_first5y": round(float(first.mean()), 4),
        "mean_last5y": round(float(last.mean()), 4),
        "shift_sd": round(shift, 2),
        "sd_ratio_last_vs_first": round(sd_ratio, 2),
        "adf_p": round(adf_p, 3),
        "kpss_p": round(kpss_p, 3),
        "max_pin_share": round(max_pin, 2),
        "max_pin_block": f"{worst[0]:%Y}-{(worst[0] + pd.DateOffset(years=3)):%Y} ({pin_side} decile)",
        "drift_class": cls,
    }


def rolling_path(series: pd.Series) -> pd.DataFrame:
    w = weekly(series)
    return pd.DataFrame(
        {"value": w, "roll5y_mean": w.rolling(260, min_periods=156).mean(),
         "roll5y_sd": w.rolling(260, min_periods=156).std()}
    )


# ----------------------------------------------------------------------------- predictive
def pit_percentile(series: pd.Series, dates: pd.DatetimeIndex, years: float | None) -> pd.Series:
    """Percentile (0-100, mid-rank) of the last value at each date within its window."""
    vals = series.values
    idx = series.index
    out = np.full(len(dates), np.nan)
    first = idx[0]
    for i, t in enumerate(dates):
        hi = idx.searchsorted(t, side="right")
        if hi == 0:
            continue
        if years is None:
            if t - first < pd.Timedelta(days=int(365.25 * 3)):
                continue
            lo = 0
        else:
            lo = idx.searchsorted(t - pd.Timedelta(days=int(365.25 * years)), side="left")
        win = vals[lo:hi]
        if len(win) < 30:
            continue
        x = vals[hi - 1]
        # staleness guard: skip if the last print is > 45 days old
        if (t - idx[hi - 1]).days > 45:
            continue
        out[i] = 100.0 * ((win < x).sum() + 0.5 * (win == x).sum()) / len(win)
    return pd.Series(out, index=dates)


def skill(sig: np.ndarray, fwd: np.ndarray) -> float:
    if len(sig) < 30:
        return np.nan
    return float(-spearmanr(sig, fwd).correlation)


def block_boot_diff(a: np.ndarray, b: np.ndarray, fwd: np.ndarray) -> tuple[float, float]:
    n = len(fwd)
    nb = int(np.ceil(n / BOOT_BLOCK))
    diffs = []
    for _ in range(BOOT_REPS):
        starts = RNG.integers(0, n - BOOT_BLOCK + 1, size=nb)
        ix = np.concatenate([np.arange(s0, s0 + BOOT_BLOCK) for s0 in starts])[:n]
        diffs.append(skill(a[ix], fwd[ix]) - skill(b[ix], fwd[ix]))
    return float(np.nanpercentile(diffs, 5)), float(np.nanpercentile(diffs, 95))


def predictive(series: pd.Series, sign: int, spx_w: pd.Series) -> tuple[list[dict], pd.DataFrame]:
    start = series.index.min() + pd.DateOffset(years=5)
    dates = spx_w.loc[start:].index
    pct = {
        "roll5y": pit_percentile(series, dates, 5),
        "roll3y": pit_percentile(series, dates, 3),
        "expanding": pit_percentile(series, dates, None),
    }
    frame = pd.DataFrame(pct)
    if sign < 0:
        frame = 100.0 - frame
    rows = []
    for h in HORIZONS:
        fwd = (spx_w.shift(-h) / spx_w - 1.0).reindex(dates)
        df = frame.assign(fwd=fwd).dropna()
        n = len(df)
        row = {"horizon_w": h, "n": n, "n_eff_approx": n // h,
               "sample": f"{df.index.min():%Y-%m} -> {df.index.max():%Y-%m}" if n else ""}
        for c in ("roll5y", "roll3y", "expanding"):
            if n < 52:
                row[f"skill_{c}"] = np.nan
                row[f"spread_{c}"] = np.nan
                continue
            row[f"skill_{c}"] = round(skill(df[c].values, df["fwd"].values), 3)
            lo_b = df.loc[df[c] <= 20, "fwd"]
            hi_b = df.loc[df[c] >= 80, "fwd"]
            row[f"n_long_{c}"] = int(len(lo_b))
            row[f"n_short_{c}"] = int(len(hi_b))
            row[f"spread_{c}"] = (round(100 * (lo_b.mean() - hi_b.mean()), 2)
                                  if len(lo_b) >= 10 and len(hi_b) >= 10 else np.nan)
        if n >= 52:
            lo, hi = block_boot_diff(df["roll5y"].values, df["expanding"].values, df["fwd"].values)
            row["diff_roll5_minus_exp"] = round(row["skill_roll5y"] - row["skill_expanding"], 3)
            row["diff_ci90_lo"], row["diff_ci90_hi"] = round(lo, 3), round(hi, 3)
            row["corr_roll5_vs_exp"] = round(float(df["roll5y"].corr(df["expanding"])), 2)
        rows.append(row)
    return rows, frame


# ----------------------------------------------------------------------------- verdict
def verdict(key: str, d: dict, p: list[dict]) -> dict:
    rohit = SPEC[key][2]
    if key == "rbsa_cta":
        # Only 2019-06 onward and already normalised by a trailing 3-year max |beta| upstream.
        return {"rec": "ROLLING", "agree": "AGREE", "ic_call": "no test (7y history)"}
    if key == "hy_spread":
        return {"rec": "ROLLING", "agree": "CHANGE (forced)", "ic_call": "no test (FRED 3y only)"}
    if not p or any(np.isnan(r.get("skill_roll5y", np.nan)) for r in p):
        return {"rec": "N/A", "agree": "N/A", "ic_call": "no test"}
    diffs = [r["diff_roll5_minus_exp"] for r in p]
    sig_roll = all(r["diff_ci90_lo"] > 0 for r in p) or (
        any(r["diff_ci90_lo"] > 0 for r in p) and all(x > 0 for x in diffs))
    sig_exp = all(r["diff_ci90_hi"] < 0 for r in p) or (
        any(r["diff_ci90_hi"] < 0 for r in p) and all(x < 0 for x in diffs))
    ic_call = "ROLLING better" if sig_roll else "FULL better" if sig_exp else "no clear edge"
    cls = d["drift_class"]
    if sig_roll:
        rec = "ROLLING"
    elif sig_exp:
        rec = "FULL"
    elif cls == "DRIFT":
        rec = "ROLLING"
    elif cls == "STABLE":
        rec = "FULL"
    else:
        rec = rohit  # unclear drift and no IC edge: no evidence to move off the suggestion
    return {"rec": rec, "agree": "AGREE" if rec == rohit else "CHANGE", "ic_call": ic_call}


def label(rec: str, s: pd.Series, key: str, asof: pd.Timestamp) -> str:
    end = min(s.index.max(), asof)
    if key == "hy_spread":
        return f"3-year rolling percentile, FRED limit ({s.index.min():%Y-%m} -> {end:%Y-%m})"
    if rec == "ROLLING":
        yrs = 3 if key in ("fm_net_oi", "rm_net_oi", "cftc_fm_net", "cftc_rm_net", "rm_fm_div") else 5
        st = end - pd.DateOffset(years=yrs)
        return f"{yrs}-year rolling percentile ({st:%Y-%m} -> {end:%Y-%m})"
    return f"full-history percentile ({s.index.min():%Y-%m} -> {end:%Y-%m})"


# ----------------------------------------------------------------------------- main
def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    series, notes = load_series()
    spx_w = weekly_spx()
    asof = spx_w.index.max()

    drift_rows, pred_rows, summary, paths = [], [], [], {}
    for key, (lab, sign, rohit, group) in SPEC.items():
        s = series.get(key)
        if s is None or len(s) < 100:
            notes.setdefault(key, "series unavailable from loaders")
            continue
        d = drift_diagnostics(s)
        d.update({"series": key, "label": lab, "group": group})
        drift_rows.append(d)
        paths[key] = rolling_path(s)
        if d["years"] < 8:
            p = []
        else:
            p, _ = predictive(s, sign, spx_w)
        for r in p:
            pred_rows.append({"series": key, **r})
        v = verdict(key, d, p)

        def fmt(h: int) -> str:
            r = next((x for x in p if x["horizon_w"] == h), None)
            if not r:
                return "-"
            return (f"{r['skill_roll5y']:+.3f} / {r['skill_roll3y']:+.3f} / {r['skill_expanding']:+.3f}"
                    f" (n={r['n']}, Δ CI [{r['diff_ci90_lo']:+.2f},{r['diff_ci90_hi']:+.2f}])")

        summary.append({
            "series": key, "label": lab, "rohit": rohit, "drift_class": d["drift_class"],
            "shift_sd": d["shift_sd"], "sd_ratio": d["sd_ratio_last_vs_first"],
            "max_pin": d["max_pin_share"], "adf_p": d["adf_p"], "kpss_p": d["kpss_p"],
            "skill_4w_r5_r3_exp": fmt(4), "skill_12w_r5_r3_exp": fmt(12),
            "ic_call": v["ic_call"], "recommendation": v["rec"], "agree": v["agree"],
            "page_label": label(v["rec"], s, key, asof) if v["rec"] != "N/A" else "",
            "note": notes.get(key, ""),
        })

    pd.DataFrame(drift_rows).to_csv(OUT / "Q15_drift_diagnostics.csv", index=False)
    pd.DataFrame(pred_rows).to_csv(OUT / "Q15_predictive_ic.csv", index=False)
    pd.DataFrame(summary).to_csv(OUT / "Q15_summary.csv", index=False)
    long = pd.concat({k: v for k, v in paths.items()}, names=["series", "date"]).round(5)
    long.to_csv(OUT / "Q15_rolling5y_mean_sd_paths.csv")
    (OUT / "Q15_notes.json").write_text(json.dumps(
        {"as_of": f"{asof:%Y-%m-%d}", "notes": notes, "boot_reps": BOOT_REPS,
         "boot_block_weeks": BOOT_BLOCK}, indent=2))

    keys = list(paths)
    ncol = 4
    nrow = int(np.ceil(len(keys) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(18, 3.2 * nrow))
    for ax, k in zip(axes.flat, keys):
        df = paths[k]
        ax.plot(df.index, df["value"], color="0.75", lw=0.6)
        ax.plot(df.index, df["roll5y_mean"], color="C0", lw=1.4)
        ax.fill_between(df.index, df["roll5y_mean"] - df["roll5y_sd"],
                        df["roll5y_mean"] + df["roll5y_sd"], color="C0", alpha=0.15)
        ax.axhline(df["value"].mean(), color="C3", lw=0.8, ls="--")
        dc = next(r["drift_class"] for r in drift_rows if r["series"] == k)
        ax.set_title(f"{k}  [{dc}]", fontsize=9)
        ax.tick_params(labelsize=7)
    for ax in list(axes.flat)[len(keys):]:
        ax.axis("off")
    fig.suptitle("Rolling 5y mean ±1 SD (blue) vs full-sample mean (red dashed), weekly", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "Q15_rolling_mean_sd.png", dpi=110)

    print(pd.DataFrame(summary)[["series", "rohit", "drift_class", "shift_sd", "sd_ratio", "max_pin",
                                 "ic_call", "recommendation", "agree"]].to_string(index=False))
    print(pd.DataFrame(pred_rows).to_string(index=False))
    print(json.dumps(notes, indent=1))


if __name__ == "__main__":
    main()

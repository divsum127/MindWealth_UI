#!/usr/bin/env python3
"""Rohit 12 Oct 2026, item 12 -- NAAIM: pay / replace / drop. What happens to Layer 1 calibration.

Rebuilds the SSI composite on weekly (W-FRI) dates under four Layer 1 treatments, using the live
engine (`build_superindex`) and the live config, and compares them over the window where NAAIM
history exists (to 2026-07-29):

  a_naaim        NAAIM included (the "pay" case -- history as we have it)
  b_drop_capped  NAAIM removed, current rule: its 35% offered pro rata to eligible receivers with
                 a 1.5x nominal cap. AAII and CNN F&G may not receive, so Put/Call 20%->30% and
                 25% is unplaced (Layer 1 share 1.0 -> 0.75). This is what runs live today.
  c_drop_renorm  NAAIM removed, old rule: survivors renormalised to 1.0 in Layer 1 only
                 (AAII 46%, Put/Call 31%, CNN 23%). Shown because it is what "drop" used to mean.
  d_proxy        NAAIM's slot filled by a free price proxy: SPY / 50-day SMA - 1, sampled
                 Wednesdays (NAAIM's survey day). Fund-beta proxies were tested first and failed
                 (r <= 0.24 with NAAIM); see the doc.

Nothing in the engine, config or caches is written. Scenario c patches the weight function
in-process only.

Outputs: docs/ssi_validation/rohit_12oct/Q7_*.csv
Run:     .venv/bin/python scripts/ssi_rohit12oct_naaim_options.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.sentiment_superindex.data import staleness as _stal  # noqa: E402
from src.sentiment_superindex.data.pull_all import load_all_series  # noqa: E402
from src.sentiment_superindex.engine import superindex as si  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
NAAIM_END = pd.Timestamp("2026-07-29")
START = "2015-01-01"
YEARS = 5
LONG_LEVEL, SHORT_LEVEL = -0.6, 0.85
LONG_PCT, SHORT_PCT = 20.0, 85.0
FWD_WEEKS = 12

logging.disable(logging.WARNING)
_ORIG_EIW = _stal.effective_input_weights


def _renorm_layer1(input_keys, components, nominal_weights, *, layer_key=None):
    """Old rule for Layer 1 only: surviving inputs renormalised to sum to 1.0."""
    if layer_key != "layer1":
        return _ORIG_EIW(input_keys, components, nominal_weights, layer_key=layer_key)
    base = _stal._base_weights(input_keys, components, nominal_weights)
    total = sum(base.values())
    return {k: (base.get(k, 0.0) / total if total > 0 else 0.0) for k in input_keys}


def _spy_close() -> pd.Series:
    import yfinance as yf

    px = yf.download(["SPY", "^GSPC"], start="2008-01-01", auto_adjust=True, progress=False)
    return px["Close"]


def _proxy(spy: pd.Series) -> pd.Series:
    p = (spy / spy.rolling(50).mean() - 1.0) * 100.0
    return p.dropna().resample("W-WED").last().dropna().rename("naaim_proxy")


def _run(series: dict[str, pd.Series], dates: pd.DatetimeIndex, renorm: bool) -> pd.DataFrame:
    si.effective_input_weights = _renorm_layer1 if renorm else _ORIG_EIW
    rows = []
    try:
        for dt in dates:
            r = si.build_superindex(dt, series=series)
            L = r["layers"]
            cov1 = L["layer1"]["signal_coverage"]
            rows.append(
                {
                    "date": dt,
                    "ssi_level": r["ssi_level"],
                    "all_layers_scored": all(L[k]["score"] is not None for k in L),
                    "l1_score": L["layer1"]["score"],
                    "l2_score": L["layer2"]["score"],
                    "l3_score": L["layer3"]["score"],
                    "l1_share": cov1["layer_share"],
                    "l1_inputs": cov1["available_count"],
                    "w_aaii": cov1["effective_weights"].get("aaii_spread"),
                    "w_naaim": cov1["effective_weights"].get("naaim_exposure"),
                    "w_putcall": cov1["effective_weights"].get("put_call_ema"),
                    "w_cnn": cov1["effective_weights"].get("cnn_fg"),
                }
            )
    finally:
        si.effective_input_weights = _ORIG_EIW
    return pd.DataFrame(rows).set_index("date")


def _pctile(levels: pd.Series) -> pd.Series:
    """Same rule as ssi_score.compute_ssi_at_date, on the weekly history of this scenario."""
    out = {}
    for dt, lv in levels.items():
        h = levels.loc[dt - pd.DateOffset(years=YEARS) : dt]
        if len(h) < 20:
            h = levels.loc[:dt]
        out[dt] = float((h <= lv).sum() / len(h) * 100) if len(h) >= 10 else np.nan
    return pd.Series(out)


def _entries(flag: pd.Series) -> pd.Series:
    f = flag.fillna(False).astype(bool)
    return f & ~f.shift(1, fill_value=False)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print("loading series ...", flush=True)
    base = load_all_series()
    px = _spy_close()
    spx = px["^GSPC"].dropna()

    no_naaim = {k: v for k, v in base.items() if k != "naaim_exposure"}
    proxy = dict(no_naaim)
    proxy["naaim_exposure"] = _proxy(px["SPY"].dropna())

    # Proxy validation against real NAAIM (weekly, overlapping dates).
    n = base["naaim_exposure"].loc["2010":]
    pv = pd.concat([n, proxy["naaim_exposure"].reindex(n.index, method="ffill")], axis=1).dropna()
    proxy_r = pv.corr().iloc[0, 1]
    proxy_rd = pv.diff().corr().iloc[0, 1]

    dates = pd.date_range(START, "2026-10-09", freq="W-FRI")
    scen = {
        "a_naaim": (base, False),
        "b_drop_capped": (no_naaim, False),
        "c_drop_renorm": (no_naaim, True),
        "d_proxy": (proxy, False),
    }
    frames = {}
    for name, (ser, renorm) in scen.items():
        print(f"building {name} ...", flush=True)
        df = _run(ser, dates, renorm)
        df = df[df["all_layers_scored"]].copy()  # same exclusion as build_ssi_history
        df["pctile_5y"] = _pctile(df["ssi_level"])
        frames[name] = df

    fwd = (spx.shift(-FWD_WEEKS * 5) / spx - 1.0) * 100.0  # ~12 weeks of trading days
    fwd_w = fwd.reindex(dates, method="ffill")

    # Long-format weekly history.
    hist = pd.concat({k: v for k, v in frames.items()}, names=["scenario", "date"]).reset_index()
    hist.to_csv(OUT / "Q7_naaim_weekly_composite.csv", index=False)

    # Comparison window: dates scored in every scenario and <= NAAIM_END, from 2016 so the
    # percentile has a year of history behind it.
    common = None
    for df in frames.values():
        idx = df.index[(df.index <= NAAIM_END) & (df.index >= "2016-01-01")]
        common = idx if common is None else common.intersection(idx)
    a = frames["a_naaim"].loc[common]
    yrs = (common[-1] - common[0]).days / 365.25

    summary = []
    for name, df in frames.items():
        d = df.loc[common]
        lvl, pct = d["ssi_level"], d["pctile_5y"]
        long_lvl = lvl <= LONG_LEVEL
        long_pct = pct <= LONG_PCT
        short_lvl = lvl >= SHORT_LEVEL
        short_pct = pct >= SHORT_PCT
        long_any = long_lvl | long_pct
        short_any = short_lvl | short_pct
        ent = _entries(long_any)
        f_ent = fwd_w.reindex(d.index)[ent].dropna()
        f_all = fwd_w.reindex(d.index)[long_any].dropna()
        f_ent_lvl = fwd_w.reindex(d.index)[_entries(long_lvl)].dropna()
        a_long = (a["ssi_level"] <= LONG_LEVEL) | (a["pctile_5y"] <= LONG_PCT)
        a_short = (a["ssi_level"] >= SHORT_LEVEL) | (a["pctile_5y"] >= SHORT_PCT)
        # Level that would give this scenario the same long-week frequency as a's -0.6.
        freq_a = float(((a["ssi_level"] <= LONG_LEVEL)).mean())
        freq_a_s = float(((a["ssi_level"] >= SHORT_LEVEL)).mean())
        summary.append(
            {
                "scenario": name,
                "weeks": len(d),
                "years": round(yrs, 2),
                "corr_level_vs_a": round(lvl.corr(a["ssi_level"]), 3),
                "corr_l1_vs_a": round(d["l1_score"].corr(a["l1_score"]), 3),
                "mean": round(lvl.mean(), 3),
                "sd": round(lvl.std(), 3),
                "p20_level": round(lvl.quantile(0.20), 3),
                "p85_level": round(lvl.quantile(0.85), 3),
                "min": round(lvl.min(), 3),
                "max": round(lvl.max(), 3),
                "mean_l1_share": round(d["l1_share"].mean(), 3),
                "long_level_weeks_per_yr": round(long_lvl.sum() / yrs, 2),
                "long_level_entries_per_yr": round(_entries(long_lvl).sum() / yrs, 2),
                "long_pct_entries_per_yr": round(_entries(long_pct).sum() / yrs, 2),
                "long_any_entries_per_yr": round(ent.sum() / yrs, 2),
                "short_level_weeks_per_yr": round(short_lvl.sum() / yrs, 2),
                "short_level_entries_per_yr": round(_entries(short_lvl).sum() / yrs, 2),
                "short_pct_entries_per_yr": round(_entries(short_pct).sum() / yrs, 2),
                "short_any_entries_per_yr": round(_entries(short_any).sum() / yrs, 2),
                "long_state_agree_vs_a_pct": round(float((long_any == a_long).mean() * 100), 1),
                "short_state_agree_vs_a_pct": round(float((short_any == a_short).mean() * 100), 1),
                "equiv_long_level_for_a_freq": round(lvl.quantile(freq_a), 3),
                "equiv_short_level_for_a_freq": round(lvl.quantile(1 - freq_a_s), 3),
                "fwd12w_long_entry_n": len(f_ent),
                "fwd12w_long_entry_mean": round(f_ent.mean(), 2) if len(f_ent) else None,
                "fwd12w_long_entry_median": round(f_ent.median(), 2) if len(f_ent) else None,
                "fwd12w_long_entry_win_pct": round(float((f_ent > 0).mean() * 100), 1)
                if len(f_ent)
                else None,
                "fwd12w_long_level_entry_n": len(f_ent_lvl),
                "fwd12w_long_level_entry_mean": round(f_ent_lvl.mean(), 2) if len(f_ent_lvl) else None,
                "fwd12w_all_long_weeks_n": len(f_all),
                "fwd12w_all_long_weeks_mean": round(f_all.mean(), 2) if len(f_all) else None,
                "fwd12w_all_long_weeks_win_pct": round(float((f_all > 0).mean() * 100), 1)
                if len(f_all)
                else None,
            }
        )
    s = pd.DataFrame(summary)
    s.to_csv(OUT / "Q7_naaim_scenario_summary.csv", index=False)

    # Per-year trigger counts (entries) for the level and percentile rules.
    per_year = []
    for name, df in frames.items():
        d = df.loc[common]
        for col, flag in {
            "long_level": d["ssi_level"] <= LONG_LEVEL,
            "long_pct": d["pctile_5y"] <= LONG_PCT,
            "short_level": d["ssi_level"] >= SHORT_LEVEL,
            "short_pct": d["pctile_5y"] >= SHORT_PCT,
        }.items():
            e = _entries(flag)
            for y, c in e.groupby(e.index.year).sum().items():
                per_year.append({"scenario": name, "rule": col, "year": y, "entries": int(c)})
    pd.DataFrame(per_year).pivot_table(
        index=["rule", "year"], columns="scenario", values="entries", fill_value=0
    ).to_csv(OUT / "Q7_naaim_triggers_per_year.csv")

    # Live tail after NAAIM ends (what each option would show now).
    tail = pd.concat(
        {k: v.loc[v.index > NAAIM_END, ["ssi_level", "pctile_5y", "l1_score", "l1_share"]]
         for k, v in frames.items()},
        axis=1,
    )
    tail.to_csv(OUT / "Q7_naaim_post_jul29_tail.csv")

    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 50)
    print(f"\nwindow {common[0].date()} -> {common[-1].date()}, {len(common)} weeks")
    print(f"proxy vs NAAIM: r(level)={proxy_r:.3f} r(weekly change)={proxy_rd:.3f} n={len(pv)}")
    print(s.T.to_string())
    print("\npost-2026-07-29 tail (last 6):")
    print(tail.tail(6).round(3).to_string())


if __name__ == "__main__":
    main()

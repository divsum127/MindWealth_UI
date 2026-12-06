#!/usr/bin/env python3
"""Supporting statistics for docs/ssi_validation/rohit_12oct/Q4_ssi_performance.md.

Adds, on top of scripts/ssi_performance_eval.py: confidence intervals for trigger means, a
random-entry test for each trigger (could the same number of random dates do as well?), the
within-episode decomposition, dated detail for 2020 and 2022, the overlay drawdown anatomy and the
noise floor for an n-episode mean. Writes Q4_ssi_performance_evidence.json.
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

from scripts.ssi_performance_eval import (  # noqa: E402
    attach_forward,
    episodes,
    load_history,
)
from src.sentiment_superindex.analysis.forward_metrics import load_spx  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
RNG = np.random.default_rng(11)
N_DRAWS = 10_000


def boot_ci(x: pd.Series, n: int = N_DRAWS) -> list[float]:
    a = x.dropna().values
    if len(a) < 2:
        return [np.nan, np.nan]
    sims = RNG.choice(a, (n, len(a)), replace=True).mean(axis=1)
    return [round(float(v), 2) for v in np.percentile(sims, [5, 95])]


def random_entry_p(df: pd.DataFrame, col: str, k: int, observed: float, side: str) -> float:
    """Share of random k-date draws (from every sample date with a forward return) whose mean is
    at least as good as the trigger's. 'Good' = higher for longs, lower for shorts."""
    pool = df[col].dropna().values
    sims = RNG.choice(pool, (N_DRAWS, k), replace=True).mean(axis=1)
    if side == "long":
        return round(float((sims >= observed).mean()), 4)
    return round(float((sims <= observed).mean()), 4)


def trig(df: pd.DataFrame, mask: pd.Series, side: str, base3: float) -> dict:
    eps = episodes(mask.fillna(False))
    r3 = df.loc[eps, "fwd_3m"].dropna()
    r1 = df.loc[eps, "fwd_1m"].dropna()
    return {
        "episodes": len(r3),
        "mean_3m": round(float(r3.mean()), 2),
        "ci90_mean_3m": boot_ci(r3),
        "excess_3m": round(float(r3.mean() - base3), 2),
        "p_random_entry_3m": random_entry_p(df, "fwd_3m", len(r3), float(r3.mean()), side),
        "mean_1m": round(float(r1.mean()), 2),
        "ci90_mean_1m": boot_ci(r1),
        "p_random_entry_1m": random_entry_p(df, "fwd_1m", len(r1), float(r1.mean()), side),
        "per_episode": {d.strftime("%Y-%m-%d"): {"1m": round(float(df.at[d, "fwd_1m"]), 2) if pd.notna(df.at[d, "fwd_1m"]) else None,
                                                "3m": round(float(df.at[d, "fwd_3m"]), 2) if pd.notna(df.at[d, "fwd_3m"]) else None,
                                                "level": round(float(df.at[d, "level"]), 3),
                                                "pct": round(float(df.at[d, "pct"]), 1)} for d in eps},
    }


def main() -> None:
    hist = load_history()
    spx = load_spx("2014-01-01")
    df = attach_forward(hist, spx)
    base3 = float(df["fwd_3m"].mean())
    base1 = float(df["fwd_1m"].mean())
    ev: dict = {"baseline": {"3m": round(base3, 2), "1m": round(base1, 2),
                             "sd_3m": round(float(df["fwd_3m"].std()), 2), "sd_1m": round(float(df["fwd_1m"].std()), 2)}}

    # Noise floor: 90% half-width of a mean of n independent 3m returns.
    sd3 = float(df["fwd_3m"].std())
    ev["noise_floor_3m_halfwidth"] = {n: round(1.645 * sd3 / np.sqrt(n), 2) for n in (5, 10, 15, 20, 25)}

    # Variance explained by the level (rank IC squared, and plain Pearson R^2).
    d = df[["level", "fwd_1m", "fwd_3m"]].dropna()
    ev["variance_explained"] = {
        "pearson_r2_1m": round(float(d["level"].corr(d["fwd_1m"]) ** 2), 4),
        "pearson_r2_3m": round(float(d["level"].corr(d["fwd_3m"]) ** 2), 4),
    }

    # Bucket difference vs baseline with a block bootstrap (63-day blocks).
    def bucket_ci(mask: pd.Series) -> dict:
        sub = df.loc[mask, "fwd_3m"].dropna()
        diff = float(sub.mean() - base3)
        idx = np.arange(len(df))
        sims = []
        m = len(df)
        nb = int(np.ceil(m / 63))
        vals = df["fwd_3m"].values
        msk = mask.values
        for _ in range(2000):
            st = RNG.integers(0, m - 63, nb)
            sel = np.concatenate([idx[s:s + 63] for s in st])[:m]
            v, mk = vals[sel], msk[sel]
            ok = ~np.isnan(v)
            if mk[ok].sum() == 0:
                continue
            sims.append(np.nanmean(v[mk & ok]) - np.nanmean(v[ok]))
        return {"days": int(mask.sum()), "mean_3m": round(float(sub.mean()), 2), "diff_vs_base": round(diff, 2),
                "ci90_diff": [round(float(x), 2) for x in np.percentile(sims, [5, 95])]}
    ev["bucket_bottom_fifth"] = bucket_ci(df["pct"] <= 20)
    ev["bucket_top_fifth"] = bucket_ci(df["pct"] > 80)

    # Live and swept triggers with CIs and random-entry p-values.
    t = {
        "long_pct<=20": (df["pct"] <= 20, "long"),
        "long_level<=-0.6": (df["level"] <= -0.6, "long"),
        "long_level<=-0.7": (df["level"] <= -0.7, "long"),
        "long_level<=-0.8": (df["level"] <= -0.8, "long"),
        "short_pct>=85": (df["pct"] >= 85, "short"),
        "short_level>=0.6": (df["level"] >= 0.6, "short"),
        "short_level>=0.85": (df["level"] >= 0.85, "short"),
        "L2_long_confirmed": ((df["pct"] <= 20) & (df["l2_dir"] == "LONG_CONFIRMED"), "long"),
        "L2_long_not_confirmed": ((df["pct"] <= 20) & (df["l2_dir"] != "LONG_CONFIRMED"), "long"),
    }
    ev["triggers"] = {k: trig(df, m, s, base3) for k, (m, s) in t.items()}

    # Within-episode decomposition for the long percentile trigger.
    m = (df["pct"] <= 20).fillna(False)
    first = set(episodes(m))
    later = [d for d in m[m].index if d not in first]
    ev["long_pct_episode_decomposition"] = {
        "first_fire_days": len(first),
        "first_fire_mean_3m": round(float(df.loc[list(first), "fwd_3m"].mean()), 2),
        "later_days": len(later),
        "later_days_mean_3m": round(float(df.loc[later, "fwd_3m"].mean()), 2),
    }

    # Short side: how often SSI was in the top fifth while the S&P kept rising.
    top = df["pct"] > 80
    ev["top_fifth_up_pct_3m"] = round(float((df.loc[top, "fwd_3m"] > 0).mean() * 100), 1)
    ev["baseline_up_pct_3m"] = round(float((df["fwd_3m"] > 0).mean() * 100), 1)

    # Rank IC without 2023-2026.
    pre = df.loc[:"2022-12-31", ["pct", "level", "fwd_3m", "fwd_1m"]].dropna()
    ev["ic_2015_2022"] = {
        "level_1m": round(float(pre["level"].rank().corr(pre["fwd_1m"].rank())), 3),
        "level_3m": round(float(pre["level"].rank().corr(pre["fwd_3m"].rank())), 3),
    }

    # 2020 and 2022 detail: SSI and the S&P path.
    def path(a: str, b: str) -> list[dict]:
        sub = df.loc[a:b]
        pick = sub.resample("2W").last().dropna(subset=["level"])
        return [{"date": d.strftime("%Y-%m-%d"), "level": round(float(r.level), 2), "pct": round(float(r.pct), 1),
                 "fwd_1m": round(float(r.fwd_1m), 2) if pd.notna(r.fwd_1m) else None} for d, r in pick.iterrows()]
    ev["covid_path"] = path("2020-01-15", "2020-05-15")
    ev["bear_2022_path"] = path("2021-12-15", "2022-12-31")
    spx_d = spx.loc["2020-01-01":"2020-06-30"]
    ev["covid_spx"] = {"peak": str(spx_d.loc[:"2020-03-01"].idxmax().date()), "trough": str(spx_d.idxmin().date()),
                       "peak_to_trough_pct": round(float(spx_d.min() / spx_d.loc[:"2020-03-01"].max() - 1) * 100, 1)}

    # Overlay anatomy for the "150% when pct <= 20" rule.
    px = spx.reindex(df.index).ffill()
    ret = px.pct_change().fillna(0.0)
    expo = pd.Series(np.where(df["pct"].shift(1) <= 20, 1.5, 1.0), index=df.index)
    eq = (1 + ret * expo).cumprod()
    dd = eq / eq.cummax() - 1
    trough = dd.idxmin()
    peak = eq.loc[:trough].idxmax()
    bh = (1 + ret).cumprod()
    bh_dd = bh / bh.cummax() - 1
    ev["overlay_150_drawdown"] = {
        "peak": str(peak.date()), "trough": str(trough.date()), "max_dd_pct": round(float(dd.min()) * 100, 1),
        "days_at_150pct_in_drawdown": int((expo.loc[peak:trough] > 1).sum()),
        "days_in_drawdown": int(len(expo.loc[peak:trough])),
        "buy_hold_dd_same_window_pct": round(float(bh.loc[trough] / bh.loc[peak] - 1) * 100, 1),
        "buy_hold_max_dd_pct": round(float(bh_dd.min()) * 100, 1),
    }
    cut = pd.Series(np.where(df["pct"].shift(1) >= 85, 0.5, 1.0), index=df.index)
    ev["overlay_cut_50"] = {
        "days_cut": int((cut < 1).sum()),
        "spx_return_on_cut_days_annualised_pct": round(float(ret[cut < 1].mean() * 252 * 100), 1),
        "spx_return_other_days_annualised_pct": round(float(ret[cut >= 1].mean() * 252 * 100), 1),
    }

    # Percentile window depth: how many prior SSI rows each early percentile was ranked against.
    ev["early_pct_window_rows"] = {d: int((df.index <= pd.Timestamp(d)).sum()) for d in ("2015-03-31", "2015-12-31", "2016-12-31", "2019-12-31")}

    (OUT / "Q4_ssi_performance_evidence.json").write_text(json.dumps(ev, indent=2, default=str))
    slim = {k: v for k, v in ev.items() if k != "triggers"}
    print(json.dumps(slim, indent=1, default=str))
    for k, v in ev["triggers"].items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "per_episode"})


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Is the SSI good enough? Forward-SPX evaluation of the stored SSI history (ssi.db).

Reads every stored daily row (level, 5y percentile, layer scores, Layer 2 gate) and measures what
the S&P 500 did afterwards. Entry is the close of the SSI date (every input in a historical row is
dated on or before that day). Everything is compared with the unconditional forward return over
the same sample, because a positive 3-month return is the normal state of the market.

Outputs docs/ssi_validation/rohit_12oct/Q4_ssi_performance.{md,json} + CSVs.

    .venv/bin/python scripts/ssi_performance_eval.py
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sentiment_superindex.analysis.forward_metrics import load_spx  # noqa: E402
from src.sentiment_superindex.config import db_path  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
H = {"1m": 21, "3m": 63, "6m": 126}
EPISODE_GAP = 21  # trading days between fires before a new episode starts
RNG = np.random.default_rng(7)


def load_history() -> pd.DataFrame:
    conn = sqlite3.connect(db_path())
    rows = conn.execute(
        "SELECT date, ssi_level, ssi_percentile_5y, layer2_status, payload_json FROM ssi_daily ORDER BY date"
    ).fetchall()
    conn.close()
    recs = []
    for date, level, pct, l2, payload in rows:
        p = json.loads(payload)
        layers = p.get("layers", {})
        recs.append({
            "date": pd.Timestamp(date),
            "level": level,
            "pct": pct,
            "l2_status": l2,
            "l2_dir": p.get("layer2_gate_direction"),
            "layer1": (layers.get("layer1") or {}).get("score"),
            "layer2": (layers.get("layer2") or {}).get("score"),
            "layer3": (layers.get("layer3") or {}).get("score"),
        })
    return pd.DataFrame(recs).set_index("date")


def attach_forward(df: pd.DataFrame, spx: pd.Series) -> pd.DataFrame:
    spx = spx.dropna()
    pos = spx.index.searchsorted(df.index, side="right") - 1  # last close on/before the date
    out = df.copy()
    valid = pos >= 0
    for name, h in H.items():
        vals = np.full(len(df), np.nan)
        for i, p in enumerate(pos):
            if p >= 0 and p + h < len(spx):
                vals[i] = (spx.iloc[p + h] / spx.iloc[p] - 1) * 100
        out[f"fwd_{name}"] = vals
    out["spx"] = np.where(valid, spx.iloc[np.clip(pos, 0, None)].values, np.nan)
    return out


def episodes(mask: pd.Series) -> pd.DatetimeIndex:
    """First date of each run of fires, a new run needing EPISODE_GAP days without a fire."""
    dates = mask[mask].index
    firsts, last_i = [], None
    idx = {d: i for i, d in enumerate(mask.index)}
    for d in dates:
        i = idx[d]
        if last_i is None or i - last_i > EPISODE_GAP:
            firsts.append(d)
        last_i = i
    return pd.DatetimeIndex(firsts)


def block_bootstrap_ic(x: pd.Series, y: pd.Series, block: int = 63, n: int = 2000) -> tuple[float, float, float]:
    d = pd.concat([x, y], axis=1).dropna()
    ic = d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank())
    m = len(d)
    if m < block * 3:
        return ic, np.nan, np.nan
    sims = []
    nb = int(np.ceil(m / block))
    arr = d.values
    for _ in range(n):
        starts = RNG.integers(0, m - block, nb)
        s = np.concatenate([arr[st:st + block] for st in starts])[:m]
        sims.append(pd.Series(s[:, 0]).rank().corr(pd.Series(s[:, 1]).rank()))
    lo, hi = np.percentile(sims, [5, 95])
    return ic, lo, hi


def trigger_stats(df: pd.DataFrame, mask: pd.Series, side: str, base: dict) -> dict:
    eps = episodes(mask.fillna(False))
    res: dict = {"days": int(mask.sum()), "episodes": len(eps)}
    for name in H:
        r = df.loc[eps, f"fwd_{name}"].dropna()
        b = base[name]
        if r.empty:
            res[name] = None
            continue
        exc = r - b
        win = (r > 0) if side == "long" else (r < 0)
        res[name] = {
            "n": int(len(r)),
            "mean": round(float(r.mean()), 2),
            "median": round(float(r.median()), 2),
            "hit": round(float(win.mean() * 100), 1),
            "mean_excess": round(float(exc.mean()), 2),
            "excess_hit": round(float(((exc > 0) if side == "long" else (exc < 0)).mean() * 100), 1),
            "worst": round(float(r.min()), 2),
        }
    res["episode_dates"] = [d.strftime("%Y-%m-%d") for d in eps]
    return res


def overlay_backtest(df: pd.DataFrame, spx: pd.Series) -> dict:
    """Daily SPX exposure driven by the SSI, decided on yesterday's reading (no look-ahead)."""
    px = spx.reindex(df.index).ffill()
    ret = px.pct_change().fillna(0.0)
    pct = df["pct"].shift(1)
    lvl = df["level"].shift(1)
    rules = {
        "buy_and_hold": pd.Series(1.0, index=df.index),
        "cut_to_50pct_when_pct>=85": np.where(pct >= 85, 0.5, 1.0),
        "add_to_150pct_when_pct<=20": np.where(pct <= 20, 1.5, 1.0),
        "both_pct_rules": np.where(pct >= 85, 0.5, np.where(pct <= 20, 1.5, 1.0)),
        "both_level_rules_(-0.6/+0.6)": np.where(lvl >= 0.6, 0.5, np.where(lvl <= -0.6, 1.5, 1.0)),
    }
    out = {}
    years = (df.index[-1] - df.index[0]).days / 365.25
    for name, expo in rules.items():
        r = ret * pd.Series(expo, index=df.index)
        eq = (1 + r).cumprod()
        dd = (eq / eq.cummax() - 1).min()
        cagr = eq.iloc[-1] ** (1 / years) - 1
        vol = r.std() * np.sqrt(252)
        out[name] = {
            "cagr_pct": round(cagr * 100, 2),
            "vol_pct": round(vol * 100, 2),
            "sharpe_rf0": round((r.mean() * 252) / vol, 2) if vol else None,
            "max_dd_pct": round(dd * 100, 2),
            "avg_exposure": round(float(pd.Series(expo).mean()), 3),
        }
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    hist = load_history()
    spx = load_spx("2014-01-01")
    df = attach_forward(hist, spx)
    base = {k: float(df[f"fwd_{k}"].mean()) for k in H}
    base_hit = {k: float((df[f"fwd_{k}"] > 0).mean() * 100) for k in H}
    res: dict = {
        "sample": {"start": str(df.index[0].date()), "end": str(df.index[-1].date()), "rows": len(df)},
        "unconditional": {k: {"mean": round(base[k], 2), "up_pct": round(base_hit[k], 1)} for k in H},
    }

    # 1. Rank skill: does a lower SSI mean better forward returns? (expected IC < 0)
    ic = {}
    for col in ["level", "pct", "layer1", "layer2", "layer3"]:
        ic[col] = {}
        for k in ("1m", "3m"):
            v, lo, hi = block_bootstrap_ic(df[col], df[f"fwd_{k}"])
            ic[col][k] = {"ic": round(v, 3), "ci90": [round(lo, 3), round(hi, 3)]}
    res["rank_ic"] = ic

    # 2. Quintiles of the 5y percentile
    q = pd.cut(df["pct"], [0, 20, 40, 60, 80, 100.01], labels=["0-20", "20-40", "40-60", "60-80", "80-100"], include_lowest=True)
    quint = df.groupby(q, observed=True).agg(
        days=("fwd_3m", "size"),
        fwd1m=("fwd_1m", "mean"), fwd3m=("fwd_3m", "mean"), up3m=("fwd_3m", lambda s: (s > 0).mean() * 100),
        fwd6m=("fwd_6m", "mean"),
    ).round(2)
    quint.to_csv(OUT / "Q4_ssi_percentile_quintiles.csv")
    res["quintiles"] = quint.reset_index().to_dict(orient="records")

    # 3. Live triggers
    trig = {
        "long_pct<=20 (live)": (df["pct"] <= 20, "long"),
        "long_level<=-0.6 (live)": (df["level"] <= -0.6, "long"),
        "short_pct>=85 (live)": (df["pct"] >= 85, "short"),
        "short_level>=0.85 (live)": (df["level"] >= 0.85, "short"),
        "short_level>=0.6 (Rohit's +0.6)": (df["level"] >= 0.6, "short"),
    }
    res["triggers"] = {k: trigger_stats(df, m, side, base) for k, (m, side) in trig.items()}

    # 4. Level sweeps (Open Questions #1 / #2)
    sweep = []
    for th in [-0.3, -0.4, -0.5, -0.6, -0.7, -0.8, -0.9]:
        s = trigger_stats(df, df["level"] <= th, "long", base)
        sweep.append({"side": "long", "threshold": th, "days": s["days"], "episodes": s["episodes"], **{f"3m_{k}": (s["3m"] or {}).get(k) for k in ("mean", "median", "hit", "mean_excess", "excess_hit")}})
    for th in [0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
        s = trigger_stats(df, df["level"] >= th, "short", base)
        sweep.append({"side": "short", "threshold": th, "days": s["days"], "episodes": s["episodes"], **{f"3m_{k}": (s["3m"] or {}).get(k) for k in ("mean", "median", "hit", "mean_excess", "excess_hit")}})
    sweep_df = pd.DataFrame(sweep)
    sweep_df.to_csv(OUT / "Q4_ssi_level_sweep.csv", index=False)
    res["level_sweep"] = sweep

    # 5. Does Layer 2 confirmation help a live long signal?
    long_on = df["pct"] <= 20
    l2 = {}
    for label, m in {
        "long_pct<=20 & L2 LONG_CONFIRMED": long_on & (df["l2_dir"] == "LONG_CONFIRMED"),
        "long_pct<=20 & L2 not confirmed": long_on & (df["l2_dir"] != "LONG_CONFIRMED"),
    }.items():
        l2[label] = trigger_stats(df, m, "long", base)
    short_on = df["pct"] >= 85
    for label, m in {
        "short_pct>=85 & L2 SHORT_CONFIRMED": short_on & (df["l2_dir"] == "SHORT_CONFIRMED"),
        "short_pct>=85 & L2 not confirmed": short_on & (df["l2_dir"] != "SHORT_CONFIRMED"),
    }.items():
        l2[label] = trigger_stats(df, m, "short", base)
    res["layer2_gate"] = l2

    # 6. Sub-periods
    per = {}
    for name, (a, b) in {"2015-2019": ("2015", "2019"), "2020-2022": ("2020", "2022"), "2023-2026": ("2023", "2026")}.items():
        sub = df.loc[a:b]
        bsub = {k: float(sub[f"fwd_{k}"].mean()) for k in H}
        v, lo, hi = block_bootstrap_ic(sub["pct"], sub["fwd_3m"], n=500)
        per[name] = {
            "ic_pct_3m": round(v, 3),
            "base_3m": round(bsub["3m"], 2),
            "long_pct<=20": trigger_stats(sub, sub["pct"] <= 20, "long", bsub)["3m"],
            "short_pct>=85": trigger_stats(sub, sub["pct"] >= 85, "short", bsub)["3m"],
        }
    res["sub_periods"] = per

    # 7. Simple SPX overlay
    res["overlay"] = overlay_backtest(df, spx)

    (OUT / "Q4_ssi_performance.json").write_text(json.dumps(res, indent=2, default=str))
    print(json.dumps({k: v for k, v in res.items() if k not in ("triggers",)}, indent=1, default=str)[:6000])
    for k, v in res["triggers"].items():
        print(k, v["days"], v["episodes"], v["3m"], v["1m"])


if __name__ == "__main__":
    main()

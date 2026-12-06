#!/usr/bin/env python3
"""Open Question #10 (Rohit 12 Oct 2026, item 15): sweep the Layer 2 vote threshold 0.3 -> 0.8.

`layer2.gate_z_min` (live 0.5) decides when the four z-scored Layer 2 inputs (McClellan, NH share,
SKEW, % above 200DMA) cast a vote; HYG/LQD and VIX/VIX3M vote on their own percentile / band rules
and are held fixed. With `min_confirmed` (live 2) the votes give Layer 2's direction
(LONG_CONFIRMED / SHORT_CONFIRMED / CONTESTED / UNCONFIRMED), which sets the SSI size multiplier.
The threshold does not move the SSI level, so "best composite" is judged by what the gate adds:

  1. Does the confirmed direction predict the S&P on its own? (fwd return when long- vs short-confirmed,
     spread, and rank IC of +1/0/-1 direction with block-bootstrap CI)
  2. Does it improve the live SSI long signal? (percentile <= 20 episodes, confirmed vs not)
  3. The sized SSI signal: -level x multiplier, rank IC vs forward S&P, against the unsized level.

Re-scores the stored daily payloads in ssi.db (rebuilt 2026-10-13); nothing in the engine changes.
Outputs docs/ssi_validation/rohit_12oct/Q10_layer2_vote_threshold_sweep.{md,json,csv}.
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

from scripts.ssi_performance_eval import attach_forward, episodes  # noqa: E402
from src.sentiment_superindex.analysis.forward_metrics import load_spx  # noqa: E402
from src.sentiment_superindex.config import db_path  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
Z_KEYS = ("mcclellan", "nh_nl_ratio", "skew", "pct_above_200dma")
THRESHOLDS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
MULT = {"CONFIRMED": 1.2, "PARTIAL": 1.0, "UNCONFIRMED": 0.8}
RNG = np.random.default_rng(5)


def load() -> pd.DataFrame:
    conn = sqlite3.connect(db_path())
    rows = conn.execute("SELECT date, ssi_level, ssi_percentile_5y, payload_json FROM ssi_daily ORDER BY date").fetchall()
    conn.close()
    recs = []
    for date, level, pct, payload in rows:
        p = json.loads(payload)
        inputs = p.get("inputs", {})
        comps = inputs.get("layer2_components") or {}
        fixed = {v["input"]: v for v in inputs.get("layer2_gate_votes") or [] if v.get("input") in ("hyg_lqd", "vix_ratio")}
        rec = {"date": pd.Timestamp(date), "level": level, "pct": pct}
        for k in Z_KEYS:
            rec[k] = (comps.get(k) or {}).get("norm")
        for k in ("hyg_lqd", "vix_ratio"):
            v = fixed.get(k) or {}
            rec[f"{k}_side"] = v.get("side") if v.get("vote") else None
        # Signed z for the two rule-voting inputs, for the "all six on z" variant. HYG/LQD's norm is its
        # plain z (high = risk-on = short). VXTS (VIX3M/VIX since 2026-12-02): low = stress = long, so its
        # plain z already carries the sign. Needs history rebuilt on VXTS.
        rec["hyg_lqd_z"] = (comps.get("hyg_lqd") or {}).get("norm")
        zr = (comps.get("vix_ratio") or {}).get("z_raw")
        rec["vix_ratio_z"] = zr
        recs.append(rec)
    return pd.DataFrame(recs).set_index("date")


def direction(df: pd.DataFrame, z: float, min_conf: int, all_z: bool = False) -> pd.Series:
    long_n = pd.Series(0, index=df.index)
    short_n = pd.Series(0, index=df.index)
    keys = list(Z_KEYS) + (["hyg_lqd_z", "vix_ratio_z"] if all_z else [])
    for k in keys:
        v = df[k]
        long_n += (v <= -z).fillna(False).astype(int)
        short_n += (v >= z).fillna(False).astype(int)
    if not all_z:
        for k in ("hyg_lqd", "vix_ratio"):
            long_n += (df[f"{k}_side"] == "long").astype(int)
            short_n += (df[f"{k}_side"] == "short").astype(int)
    out = pd.Series("UNCONFIRMED", index=df.index)
    out[(long_n >= min_conf)] = "LONG_CONFIRMED"
    out[(short_n >= min_conf)] = "SHORT_CONFIRMED"
    out[(long_n >= min_conf) & (short_n >= min_conf)] = "CONTESTED"
    return out


def boot_ic(x: pd.Series, y: pd.Series, n: int = 1000, block: int = 63) -> tuple[float, float, float]:
    d = pd.concat([x, y], axis=1).dropna()
    ic = float(d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank()))
    m = len(d)
    arr = d.values
    nb = int(np.ceil(m / block))
    sims = []
    for _ in range(n):
        st = RNG.integers(0, m - block, nb)
        s = np.concatenate([arr[i:i + block] for i in st])[:m]
        sims.append(pd.Series(s[:, 0]).rank().corr(pd.Series(s[:, 1]).rank()))
    lo, hi = np.percentile(sims, [5, 95])
    return round(ic, 3), round(float(lo), 3), round(float(hi), 3)


def main() -> None:
    df = load()
    spx = load_spx("2014-01-01")
    df = attach_forward(df, spx)
    base = {h: float(df[f"fwd_{h}"].mean()) for h in ("1m", "3m")}
    rows, detail = [], {}
    for variant, all_z, mc in [("live_rules", False, 2), ("live_rules", False, 3), ("all_six_on_z", True, 2), ("all_six_on_z", True, 3)]:
        for z in THRESHOLDS:
            d = direction(df, z, mc, all_z)
            dirnum = d.map({"LONG_CONFIRMED": 1, "SHORT_CONFIRMED": -1}).fillna(0)
            mult = d.map(lambda s: MULT["CONFIRMED"] if s in ("LONG_CONFIRMED", "SHORT_CONFIRMED")
                         else MULT["PARTIAL"] if s == "CONTESTED" else MULT["UNCONFIRMED"])
            rec = {"variant": variant, "min_confirmed": mc, "z": z}
            share = d.value_counts(normalize=True) * 100
            for s in ("LONG_CONFIRMED", "SHORT_CONFIRMED", "CONTESTED", "UNCONFIRMED"):
                rec[f"pct_days_{s}"] = round(float(share.get(s, 0.0)), 1)
            for h in ("1m", "3m"):
                lc = df.loc[d == "LONG_CONFIRMED", f"fwd_{h}"].dropna()
                sc = df.loc[d == "SHORT_CONFIRMED", f"fwd_{h}"].dropna()
                rec[f"{h}_long_conf_mean"] = round(float(lc.mean()), 2) if len(lc) else None
                rec[f"{h}_short_conf_mean"] = round(float(sc.mean()), 2) if len(sc) else None
                rec[f"{h}_spread_long_minus_short"] = round(float(lc.mean() - sc.mean()), 2) if len(lc) and len(sc) else None
                ic, lo, hi = boot_ic(dirnum, df[f"fwd_{h}"])
                rec[f"{h}_direction_ic"] = ic
                rec[f"{h}_direction_ic_ci90"] = f"{lo}..{hi}"
            # Live SSI long signal, confirmed vs not (episodes).
            live = (df["pct"] <= 20)
            conf_eps = episodes(live & (d == "LONG_CONFIRMED"))
            not_eps = episodes(live & (d != "LONG_CONFIRMED"))
            for lab, eps in (("long_sig_confirmed", conf_eps), ("long_sig_not_confirmed", not_eps)):
                r = df.loc[eps, "fwd_3m"].dropna()
                r1 = df.loc[eps, "fwd_1m"].dropna()
                rec[f"{lab}_eps"] = len(r)
                rec[f"{lab}_3m"] = round(float(r.mean()), 2) if len(r) else None
                rec[f"{lab}_1m"] = round(float(r1.mean()), 2) if len(r1) else None
            # Sized signal: higher = more bullish. Unsized = -level.
            sized = -df["level"] * mult
            ic3, lo3, hi3 = boot_ic(sized, df["fwd_3m"])
            ic1, lo1, hi1 = boot_ic(sized, df["fwd_1m"])
            rec["sized_ic_1m"], rec["sized_ic_3m"] = ic1, ic3
            rows.append(rec)
            print(f"{variant} mc={mc} z={z}: days L/S {rec['pct_days_LONG_CONFIRMED']}/{rec['pct_days_SHORT_CONFIRMED']} "
                  f"3m L {rec['3m_long_conf_mean']} S {rec['3m_short_conf_mean']} spread {rec['3m_spread_long_minus_short']} "
                  f"dirIC1m {rec['1m_direction_ic']} [{rec['1m_direction_ic_ci90']}] dirIC3m {rec['3m_direction_ic']} [{rec['3m_direction_ic_ci90']}] "
                  f"longsig conf {rec['long_sig_confirmed_eps']}/{rec['long_sig_confirmed_3m']} not {rec['long_sig_not_confirmed_eps']}/{rec['long_sig_not_confirmed_3m']} "
                  f"sizedIC {ic1}/{ic3}")
    unsized = {h: boot_ic(-df["level"], df[f"fwd_{h}"]) for h in ("1m", "3m")}
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "Q10_layer2_vote_threshold_sweep.csv", index=False)
    payload = {"baseline": {k: round(v, 2) for k, v in base.items()}, "unsized_level_ic": unsized,
               "sample": {"start": str(df.index[0].date()), "end": str(df.index[-1].date()), "rows": len(df)},
               "rows": rows}
    (OUT / "Q10_layer2_vote_threshold_sweep.json").write_text(json.dumps(payload, indent=2, default=str))
    print("baseline", payload["baseline"], "unsized IC", unsized)


if __name__ == "__main__":
    main()

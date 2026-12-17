#!/usr/bin/env python3
"""Rohit 30 Nov 2026, TEST 6 -- VXTS card gates (fixed ratio levels, full history since 2007).

VXTS = ^VIX3M close / ^VIX close (daily, Yahoo), the definition now used everywhere.

Inverted side: VXTS <= 1.00 / 0.95 / 0.90 / 0.85. Measures "SPX down at 1M" and "SPX up at 3M".
Steep side:    VXTS >= full-history 85th and 95th percentile level (quoted as ratios), plus the
               current 1.10 / 1.20 colour bands for reference. Measures "SPX down at 1M" and "SPX down at 3M".

Episodes: every trading day the gate is met is a fire day; fire days within 4 weeks of the previous
one are one episode dated at its first fire (src/macro_intelligence/engine/episodes.py collapse()).
Each episode is graded on its first fire day. 1M = 21 trading days, 3M = 63 trading days.
Base: the same measure over every trading day in the same sample (2007-01-03 .. last matured day).
Significance: one-sided binomial p-value of hits vs base (scipy binomtest, alternative='greater').

Decision rule (30 Nov): adopt a level only with >= 8 episodes and a >= 10pp beat over base on one
measure. Per the 7 Nov WhatsApp (contract), the >= 3 episode LOW-N reading is reported too; a level
is adopted only when both readings agree.

    .venv/bin/python docs/ssi_validation/rohit_30nov_runic/vxts_cot/test6_vxts_gates.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from src.macro_intelligence.engine.episodes import GAP_WEEKS, collapse  # noqa: E402

RES = HERE / "results"
RES.mkdir(exist_ok=True)
START = "2007-01-01"
H = {"1M": 21, "3M": 63}
BAR_N, LOWN_N, BAR_PP = 8, 3, 10.0


def load() -> pd.DataFrame:
    vv = pd.read_csv(HERE / "data" / "vix_vix3m_daily.csv", index_col=0, parse_dates=True)
    spx = pd.read_csv(HERE / "data" / "spx_daily.csv", index_col=0, parse_dates=True)["spx"]
    d = vv.join(spx, how="inner").dropna()
    d = d.loc[START:]
    d["vxts"] = d["vix3m"] / d["vix"]
    for k, n in H.items():
        d[f"r{k}"] = (d["spx"].shift(-n) / d["spx"] - 1) * 100
    return d


def measure_hits(series: pd.Series, kind: str) -> pd.Series:
    return series < 0 if kind == "down" else series > 0


def evaluate(d: pd.DataFrame, name: str, mask: pd.Series, measures: list[tuple[str, str]], base: dict) -> tuple[dict, list[dict]]:
    fire_days = list(d.index[mask])
    groups = collapse(fire_days, GAP_WEEKS)
    eps = []
    for g in groups:
        first = g[0]
        row = d.loc[first]
        e = {"gate": name, "first_fire": first.date().isoformat(), "last_fire": g[-1].date().isoformat(),
             "fire_days": len(g), "vxts_first": round(float(row["vxts"]), 4),
             "vxts_extreme_in_episode": round(float(d.loc[g, "vxts"].min() if "<=" in name else d.loc[g, "vxts"].max()), 4),
             "vix_first": round(float(row["vix"]), 2), "spx_first": round(float(row["spx"]), 2),
             "spx_1m_pct": None if pd.isna(row["r1M"]) else round(float(row["r1M"]), 2),
             "spx_3m_pct": None if pd.isna(row["r3M"]) else round(float(row["r3M"]), 2)}
        eps.append(e)
    out = {"gate": name, "episodes": len(eps), "fire_days": len(fire_days),
           "first_episode": eps[0]["first_fire"] if eps else None, "last_episode": eps[-1]["first_fire"] if eps else None}
    for hz, kind in measures:
        key = f"spx_{kind}_{hz}"
        vals = [e[f"spx_{hz.lower()}_pct"] for e in eps if e[f"spx_{hz.lower()}_pct"] is not None]
        hits = int(sum((v < 0) if kind == "down" else (v > 0) for v in vals))
        n = len(vals)
        b = base[key]
        rate = hits / n if n else None
        edge = (rate - b) * 100 if n else None
        p = binomtest(hits, n, b, alternative="greater").pvalue if n else None
        out[key] = {"n_graded": n, "hits": hits, "hit_rate": None if rate is None else round(rate, 4),
                    "base_rate": round(b, 4), "edge_pp": None if edge is None else round(edge, 1),
                    "p_value": None if p is None else round(float(p), 4),
                    "avg_return": None if not vals else round(float(np.mean(vals)), 2),
                    "passes_8": bool(n >= BAR_N and edge is not None and edge >= BAR_PP),
                    "passes_3_lown": bool(n >= LOWN_N and edge is not None and edge >= BAR_PP),
                    "low_n": bool(n < BAR_N)}
    # Day-level reading (every fire day, not episodes) for context only.
    for hz, kind in measures:
        key = f"spx_{kind}_{hz}"
        vals = d.loc[mask, f"r{hz}"].dropna()
        out[key]["day_level_hit_rate"] = None if vals.empty else round(float(measure_hits(vals, kind).mean()), 4)
    return out, eps


def main() -> None:
    d = load()
    # Base: every trading day in the same sample with a matured return at that horizon.
    base = {}
    for hz in H:
        r = d[f"r{hz}"].dropna()
        base[f"spx_down_{hz}"] = float((r < 0).mean())
        base[f"spx_up_{hz}"] = float((r > 0).mean())
    p85, p95 = float(d["vxts"].quantile(0.85)), float(d["vxts"].quantile(0.95))
    p05, p15 = float(d["vxts"].quantile(0.05)), float(d["vxts"].quantile(0.15))
    share = {lvl: float((d["vxts"] <= lvl).mean()) for lvl in (1.00, 0.95, 0.90, 0.85)}
    share.update({f">={lvl}": float((d["vxts"] >= lvl).mean()) for lvl in (1.10, 1.18, 1.20)})

    inv_measures = [("1M", "down"), ("3M", "up")]
    steep_measures = [("1M", "down"), ("3M", "down")]
    gates = []
    for lvl in (1.00, 0.95, 0.90, 0.85):
        gates.append((f"<= {lvl:.2f}", d["vxts"] <= lvl + 1e-12, inv_measures, "inverted", lvl))
    gates.append((f">= {p85:.3f} (p85)", d["vxts"] >= p85, steep_measures, "steep", round(p85, 3)))
    gates.append((f">= {p95:.3f} (p95)", d["vxts"] >= p95, steep_measures, "steep", round(p95, 3)))
    gates.append((">= 1.10 (current RARE)", d["vxts"] >= 1.10, steep_measures, "steep_ref", 1.10))
    gates.append((">= 1.20 (current EXTREME)", d["vxts"] >= 1.20, steep_measures, "steep_ref", 1.20))

    summary, all_eps = [], []
    for name, mask, meas, side, lvl in gates:
        s, eps = evaluate(d, name, mask, meas, base)
        s["side"], s["level"] = side, lvl
        summary.append(s)
        all_eps.extend(eps)

    rows = []
    for s in summary:
        for k, v in s.items():
            if isinstance(v, dict):
                rows.append({"gate": s["gate"], "side": s["side"], "level": s["level"], "episodes": s["episodes"],
                             "fire_days": s["fire_days"], "measure": k, **v})
    pd.DataFrame(rows).to_csv(RES / "test6_summary.csv", index=False)
    pd.DataFrame(all_eps).to_csv(RES / "test6_episodes.csv", index=False)

    # Neighbour check (context only, not a decision input): is a passing level a knife edge?
    grid = []
    for lvl in np.round(np.arange(0.80, 1.0001, 0.01), 2):
        g, _ = evaluate(d, f"<= {lvl:.2f}", d["vxts"] <= lvl + 1e-12, inv_measures, base)
        grid.append({"side": "inverted", "level": lvl, "episodes": g["episodes"],
                     **{f"{k}_{f}": g[k][f] for k in ("spx_down_1M", "spx_up_3M") for f in ("hit_rate", "edge_pp", "p_value")}})
    for lvl in np.round(np.arange(1.15, 1.3001, 0.01), 2):
        g, _ = evaluate(d, f">= {lvl:.2f}", d["vxts"] >= lvl, steep_measures, base)
        grid.append({"side": "steep", "level": lvl, "episodes": g["episodes"],
                     **{f"{k}_{f}": g[k][f] for k in ("spx_down_1M", "spx_down_3M") for f in ("hit_rate", "edge_pp", "p_value")}})
    pd.DataFrame(grid).to_csv(RES / "test6_neighbour_grid.csv", index=False)

    meta = {"sample_start": d.index[0].date().isoformat(), "sample_end": d.index[-1].date().isoformat(),
            "last_graded_1m": d["r1M"].dropna().index[-1].date().isoformat(),
            "last_graded_3m": d["r3M"].dropna().index[-1].date().isoformat(),
            "trading_days": len(d), "base": {k: round(v, 4) for k, v in base.items()},
            "vxts_full_history_pctiles": {"p05": round(p05, 4), "p15": round(p15, 4), "p85": round(p85, 4), "p95": round(p95, 4),
                                          "median": round(float(d["vxts"].median()), 4)},
            "share_of_days": {str(k): round(v, 4) for k, v in share.items()},
            "episode_rule": f"collapse() gap {GAP_WEEKS} weeks (+10d slack) from episodes.py; graded on first fire day",
            "rule": "adopt if >=8 episodes and >=10pp over base on one measure; >=3 LOW-N reading reported alongside"}
    (RES / "test6_results.json").write_text(json.dumps({"meta": meta, "gates": summary}, indent=2))
    print(json.dumps(meta, indent=2))
    print(pd.DataFrame(rows)[["gate", "episodes", "measure", "n_graded", "hits", "hit_rate", "base_rate", "edge_pp", "p_value", "passes_8", "passes_3_lown", "day_level_hit_rate"]].to_string())


if __name__ == "__main__":
    main()

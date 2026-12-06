"""Rohit 15 Oct 1e: re-test the Runic CFTC gates for Combo B / D / E on the restated net/OI series.

Gates tested (the CFTC leg on its own, as the mail words it):
  B  FM net/OI percentile  < 15th   -> long  (capitulation buy), graded 13w (3M primary)
  D  FM net/OI percentile >= 95th   -> short (tactical bearish), graded 1w (primary) with 4w shown
  E  FM net/OI percentile >= 85th   -> short (slow-burn bear),  graded 52w (12M primary) with 4w shown

Two percentile windows, because 1d (full history vs rolling 3y) is still open with Rohit:
  FULL     rank against every week of the restated series (his 9 Oct item 8 wording)
  ROLLING  rank against the trailing 156 weeks, published only once the window is full (Runic today)

Rules a-e are the numeric translation already used for Q16 (`cftc_netoi_rerun.py`, same tolerances),
fixed before running. Rule e for a short pattern is the mirror of the SQUEEZE one: mean excess return
on the right side at 4w and at the graded horizon. Reports only; touches no CONFIG.

Run: .venv/bin/python -m src.sentiment_superindex.analysis.cftc_runic_bde_retest
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.macro_intelligence.engine.forward_returns import _nyse_sessions
from src.sentiment_superindex.analysis import cftc_netoi_rerun as q16
from src.sentiment_superindex.analysis.cftc_episode_metrics import (
    analyze_cell,
    analyze_par_row,
    build_market_benchmark,
    weekly_pctile_series,
)
from src.sentiment_superindex.analysis.forward_metrics import load_spx

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "docs" / "ssi_validation" / "rohit_15oct_runic"
HORIZONS = {"1w": 5, "4w": 20, "13w": 63, "26w": 126, "52w": 252}

LEVELS = [
    {"key": "B_FM_lt15", "combo": "B", "long": True, "h": "13w", "cmp": "lt", "cut": 15,
     "label": "B: FM < 15th pct (long, graded 13w)", "nb": (10, 20)},
    {"key": "D_FM_ge95", "combo": "D", "long": False, "h": "1w", "cmp": "ge", "cut": 95,
     "label": "D: FM >= 95th pct (short, graded 1w)", "nb": (92.5, 97.5)},
    {"key": "E_FM_ge85", "combo": "E", "long": False, "h": "52w", "cmp": "ge", "cut": 85,
     "label": "E: FM >= 85th pct (short, graded 52w)", "nb": (80, 90)},
]


def _dates(pct: pd.Series, cmp: str, cut: float) -> pd.DatetimeIndex:
    p = pct.loc[pct.index >= q16.ANALYSIS_START]
    m = (p < cut) if cmp == "lt" else (p >= cut)
    return p.index[m.fillna(False)]


def _fav(x: float, long_side: bool) -> bool:
    return x > 0 if long_side else x < 0


def grade(ctx: dict[str, Any], pct: pd.Series, spec: dict[str, Any]) -> dict[str, Any]:
    long_side, h = spec["long"], spec["h"]
    spx, sessions, bench, par = ctx["spx"], ctx["sessions"], ctx["benchmark"], ctx["par"]
    cell = analyze_cell(_dates(pct, spec["cmp"], spec["cut"]), spx, benchmark=bench, horizons=HORIZONS,
                        sessions=sessions, long_side=long_side)
    m, pm = cell["metrics"][h], par["metrics"][h]
    n = m["n"]
    excess = [(e["date"], e[f"excess_{h}"]) for e in cell["all_episodes"] if e.get(f"excess_{h}") is not None]
    a = q16.rule_a(cell["n_episodes"], n)
    par_hit = pm["hit_excess_pct"] if long_side else round(100.0 - pm["hit_excess_pct"], 2)
    b: dict[str, Any] = {"horizon": h, "excess_hit": m["hit_excess_pct"], "par_excess_hit": par_hit, "mean": m["mean"],
                         "par_mean": pm["mean"], "median": m["median"], "par_median": pm["median"], "pass": False}
    if n:
        ex = sorted(excess, key=lambda t: t[1], reverse=long_side)
        top = [pd.Timestamp(d) for d, _ in ex[:3]]
        gaps = [abs((x - y).days) / 7 for i, x in enumerate(top) for y in top[i + 1:]]
        rest = [v for _, v in ex[1:]]
        b["hit_ok"] = m["hit_excess_pct"] >= q16.MIN_EXCESS_HIT
        b["mean_ok"] = _fav(m["mean"] - pm["mean"], long_side)
        b["median_ok"] = (m["median"] >= pm["median"] - q16.MEDIAN_TOL_PP) if long_side else (
            m["median"] <= pm["median"] + q16.MEDIAN_TOL_PP)
        b["top3_dates"] = [str(d.date()) for d in top]
        b["big_eps_ok"] = bool(len(top) >= 2 and gaps and min(gaps) >= q16.DISTINCT_WEEKS and rest
                               and _fav(float(np.mean(rest)), long_side))
        b["pass"] = all([b["hit_ok"], b["mean_ok"], b["median_ok"], b["big_eps_ok"]])
    c: dict[str, Any] = {"splits": []}
    for name, lo, hi in (("pre 2023-05-02", q16.ANALYSIS_START, q16.SEAM_DATE),
                         ("post 2023-05-02", q16.SEAM_DATE, pd.Timestamp("2100-01-01")),
                         ("2009-2017", q16.ANALYSIS_START, q16.DECADE_SPLIT),
                         ("2018-2026", q16.DECADE_SPLIT, pd.Timestamp("2100-01-01"))):
        vals = [v for d, v in excess if lo <= pd.Timestamp(d) < hi]
        mean_ex = round(float(np.mean(vals)), 4) if vals else None
        c["splits"].append({"period": name, "n": len(vals), "mean_excess": mean_ex,
                            "ok": bool(vals) and _fav(mean_ex, long_side)})
    c["pass"] = all(s["ok"] for s in c["splits"])
    d: dict[str, Any] = {"neighbours": []}
    oks = []
    for cut in spec["nb"]:
        nc = analyze_cell(_dates(pct, spec["cmp"], cut), spx, benchmark=bench, horizons=HORIZONS,
                          sessions=sessions, long_side=long_side)
        nm = nc["metrics"][h]
        row = {"cut": cut, "n_episodes": nm["n"], "mean_excess": nm["mean_excess"],
               "excess_hit": nm["hit_excess_pct"], "graded": nm["n"] >= q16.NEIGHBOUR_MIN_EP}
        if row["graded"] and n:
            row["ok"] = (_fav(nm["mean_excess"], long_side) == _fav(m["mean_excess"], long_side)
                         and abs(nm["hit_excess_pct"] - m["hit_excess_pct"]) <= q16.NEIGHBOUR_HIT_TOL)
            oks.append(row["ok"])
        d["neighbours"].append(row)
    d["pass"] = bool(oks) and all(oks)
    e = {"mean_excess_4w": cell["metrics"]["4w"]["mean_excess"], f"mean_excess_{h}": m["mean_excess"]}
    e["pass"] = bool(n) and all(v is not None and _fav(v, long_side) for v in e.values())
    overall = a["pass"] and b["pass"] and c["pass"] and d["pass"] and e["pass"]
    return {"key": spec["key"], "label": spec["label"], "n_weeks": int(len(_dates(pct, spec["cmp"], spec["cut"]))),
            "a": a, "b": b, "c": c, "d": d, "e": e, "overall": overall}


def main() -> None:
    raw = pd.read_csv(q16.CFTC_CSV, parse_dates=["Date"]).set_index("Date").sort_index()
    fm_oi = raw["FM_Net"] / raw["Open_Interest"]
    windows = {
        "FULL history (all weeks 2006-2026)": q16.full_history_pctile(fm_oi),
        "ROLLING 3y (156 weeks, full window only)": weekly_pctile_series(fm_oi, 156),
    }
    spx, sessions = load_spx("2009-01-01"), _nyse_sessions()
    idx = fm_oi.index[fm_oi.index >= q16.ANALYSIS_START]
    bench = build_market_benchmark(spx, idx, HORIZONS, sessions=sessions)
    par = analyze_par_row(idx, spx, benchmark=bench, horizons=HORIZONS, sessions=sessions)
    ctx = {"spx": spx, "sessions": sessions, "benchmark": bench, "par": par}
    results = {w: [grade(ctx, pct, s) for s in LEVELS] for w, pct in windows.items()}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "bde_cftc_retest_results.json").write_text(json.dumps(results, indent=2, default=str))
    yn = lambda x: "PASS" if x else "FAIL"  # noqa: E731
    L = ["# Runic Combo B / D / E CFTC gates re-tested on the restated net/OI series (Rohit 15 Oct, 1e)", "",
         "Generated by `src/sentiment_superindex/analysis/cftc_runic_bde_retest.py`. Series: restated E-mini FM net / open interest "
         f"(`{q16.CFTC_CSV.relative_to(ROOT)}`), analysis start 2009-06-02, episodes = consecutive qualifying weeks collapsed to the "
         "first week, excess = return minus the all-week average at the same horizon (par). Rules a-e and tolerances are the Q16 ones, "
         "fixed before running (a: >=3 episodes, 3-7 pass with a low-n flag, Rohit 7 Nov; b: excess-hit >=70%, mean and median not worse than par, top-3 episodes >=13 weeks apart "
         "and mean excess still right-signed without the best; c: right-signed in pre/post 2023-05-02 and 2009-17/2018-26; d: neighbouring "
         "cut-offs with >=3 episodes agree within 20pp; e: right-signed mean excess at 4w and at the graded horizon). "
         "The window question (1d: full history or rolling 3y) is open with Rohit, so both are reported.", ""]
    for w, rs in results.items():
        L += [f"## {w}", "", "| Gate | Episodes (graded) | a | b | c | d | e | Overall | excess-hit (par) | mean vs par | top-3 dates |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rs:
            b = r["b"]
            L.append(f"| {r['label']} | {r['a']['n_episodes']} ({r['a']['n_with_return']}) | {yn(r['a']['pass'])}{' (low n)' if r['a']['low_n'] else ''} | {yn(b['pass'])} | "
                     f"{yn(r['c']['pass'])} | {yn(r['d']['pass'])} | {yn(r['e']['pass'])} | **{yn(r['overall'])}** | "
                     f"{b['excess_hit']}% ({b['par_excess_hit']}%) | {b['mean']} vs {b['par_mean']} | {', '.join(b.get('top3_dates', []))} |")
        L.append("")
        for r in rs:
            L.append(f"- {r['key']} (c) {[ (s['period'], s['n'], s['mean_excess']) for s in r['c']['splits']]}; "
                     f"(d) {[ (n['cut'], n['n_episodes'], n['excess_hit']) for n in r['d']['neighbours']]}")
        L.append("")
    (OUT_DIR / "bde_cftc_retest.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

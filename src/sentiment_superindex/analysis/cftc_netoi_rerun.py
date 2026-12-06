"""Rohit 9 Oct 2026 item 8 / item 4 re-run: COT SQUEEZE and LIQUIDITY EXIT on net / open interest.

Spec (thread 19fcc2348df1e5ca, msg 1a11f7d25ce16782; held by 12 Oct msg 1a12ed628ba6e490):

* Positioning = net / open interest, ranked against the full history (restated E-mini series).
* Analysis start 2009-06-02 (docs/ssi_validation/SAMPLE_START.md).
* Test only: SQUEEZE = FM bottom 5% / 10% (FM only), plus one check with RM above median;
  LIQUIDITY EXIT = RM bottom 10% / 20% AND FM top 10% / 20%.
* Pass/fail per level on rules a-e; if no level passes, no flag is published.
* Rule (a), Rohit WhatsApp 7 Nov 2026 00:42: a level is never failed for having fewer than 8
  distinct episodes. 3 or more passes (a); 3-7 passes with a LOW-N flag and its episode-by-episode
  analog list is shown. The 9 Oct "at least ~8" reading is retired.

This module only reports. It does not touch CONFIG ``cftc.positioning_patterns`` or the signoff gate.

Run:  .venv/bin/python -m src.sentiment_superindex.analysis.cftc_netoi_rerun
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.macro_intelligence.engine.forward_returns import _nyse_sessions
from src.sentiment_superindex.analysis.cftc_episode_metrics import (
    analyze_cell,
    analyze_par_row,
    build_market_benchmark,
    max_drawdown_pct,
)
from src.sentiment_superindex.analysis.forward_metrics import load_spx

ROOT = Path(__file__).resolve().parents[3]
CFTC_CSV = ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"
OUT_DIR = ROOT / "docs" / "ssi_validation" / "rohit_12oct"

ANALYSIS_START = pd.Timestamp("2009-06-02")
SEAM_DATE = pd.Timestamp("2023-05-02")
DECADE_SPLIT = pd.Timestamp("2018-01-01")
HORIZONS = {"4w": 20, "8w": 40, "12w": 60}

# Graded horizon per pattern. SQUEEZE is graded at 8w because rule (e) asks that it pays within
# 4-8 weeks; LIQUIDITY EXIT at 4w, the horizon its earlier grids used.
GRADE_H = {"SQUEEZE": "8w", "LIQUIDITY_EXIT": "4w"}

# Tolerances that turn Rohit's words into numbers. Stated in the report.
# Rule (a), Rohit 7 Nov 2026: "i dont want to fail if its <8. even 3 ill take it and would like to see
# analog output and flag it." Under 3 fails (a); 3-7 passes with a low-n flag; 8+ is unflagged.
MIN_EPISODES = 3
LOW_N_EPISODES = 8
MIN_EXCESS_HIT = 70.0
MEDIAN_TOL_PP = 0.5          # "median not clearly worse": within 0.5pp of par median
DISTINCT_WEEKS = 13          # top-3 episodes must be >= 13 weeks apart
NEIGHBOUR_HIT_TOL = 20.0     # neighbour excess-hit within 20pp
NEIGHBOUR_MIN_EP = MIN_EPISODES  # neighbours below this are reported but not graded
DOWN_WORSE_PP = 1.0          # liquidity-exit down episodes >= 1pp worse than typical down 4w


# --------------------------------------------------------------------------- data


def full_history_warmup_weeks() -> int:
    """Warm-up for full-history ranking (CONFIG cftc.full_history_warmup_weeks, 52 -> first ranked
    week 2007-06-12). Rohit left the length to us (15 Oct item 1g); stated in SAMPLE_START.md."""
    from src.macro_intelligence.config import load_config

    return int(load_config().get("cftc", {}).get("full_history_warmup_weeks", 52))


def full_history_pctile(s: pd.Series, warmup_weeks: int | None = None) -> pd.Series:
    """Percentile of each week against every week in the series (Rohit: full history).

    The first ``warmup_weeks`` weeks get no rank (NaN): a week with under a year of history behind
    it is not a percentile. The analysis start (2009-06-02) is later than the warm-up, so the
    published Q16 / B-D-E results do not change.
    """
    warmup = full_history_warmup_weeks() if warmup_weeks is None else int(warmup_weeks)
    out = s.rank(pct=True, method="average") * 100.0
    if warmup > 0:
        out.iloc[:warmup] = np.nan
    return out


def expanding_pctile(s: pd.Series, min_obs: int = 156) -> pd.Series:
    """Sensitivity only: rank against history known at the time (no look-ahead)."""
    vals = s.values
    out = np.full(len(vals), np.nan)
    for i in range(min_obs - 1, len(vals)):
        window = vals[: i + 1]
        out[i] = ((window < vals[i]).sum() + 0.5 * (window == vals[i]).sum()) / len(window) * 100.0
    return pd.Series(out, index=s.index)


def load_netoi() -> pd.DataFrame:
    df = pd.read_csv(CFTC_CSV, parse_dates=["Date"]).set_index("Date").sort_index()
    if set(df["Unit"].unique()) != {"emini_equivalent"}:
        raise ValueError(f"expected restated E-mini series, got units {df['Unit'].unique()}")
    out = pd.DataFrame(index=df.index)
    out["fm_oi"] = df["FM_Net"] / df["Open_Interest"]
    out["rm_oi"] = df["RM_Net"] / df["Open_Interest"]
    out["fm_pct"] = full_history_pctile(out["fm_oi"])
    out["rm_pct"] = full_history_pctile(out["rm_oi"])
    out["fm_pct_exp"] = expanding_pctile(out["fm_oi"])
    out["rm_pct_exp"] = expanding_pctile(out["rm_oi"])
    return out


# --------------------------------------------------------------------------- levels


def squeeze_levels() -> list[dict[str, Any]]:
    tested = [
        {"key": "SQ_FM5", "label": "FM < 5th pct", "fm_max": 5},
        {"key": "SQ_FM10", "label": "FM < 10th pct", "fm_max": 10},
        {"key": "SQ_FM5_RM50", "label": "FM < 5th pct AND RM > 50th (check)", "fm_max": 5, "rm_min": 50},
        {"key": "SQ_FM10_RM50", "label": "FM < 10th pct AND RM > 50th (check)", "fm_max": 10, "rm_min": 50},
    ]
    for t in tested:
        t["pattern"] = "SQUEEZE"
        base = t["fm_max"]
        t["neighbours"] = [
            {**{k: v for k, v in t.items() if k in ("rm_min",)}, "fm_max": n, "label": f"FM < {n}"
             + (" AND RM > 50" if "rm_min" in t else "")}
            for n in ((2.5, 7.5) if base == 5 else (7.5, 12.5))
        ]
    return tested


def liquidity_levels() -> list[dict[str, Any]]:
    tested = []
    for rm in (10, 20):
        for fm in (90, 80):
            tested.append(
                {
                    "key": f"LX_RM{rm}_FM{100 - fm}",
                    "label": f"RM < {rm}th pct AND FM > {fm}th pct (RM bottom {rm}%, FM top {100 - fm}%)",
                    "pattern": "LIQUIDITY_EXIT",
                    "rm_max": rm,
                    "fm_min": fm,
                    "neighbours": [
                        {"rm_max": r, "fm_min": f, "label": f"RM < {r} AND FM > {f}"}
                        for r, f in ((rm - 5, fm), (rm + 5, fm), (rm, fm - 5), (rm, fm + 5))
                    ],
                }
            )
    return tested


def qualifying(panel: pd.DataFrame, spec: dict[str, Any], *, suffix: str = "") -> pd.DatetimeIndex:
    p = panel.loc[panel.index >= ANALYSIS_START]
    fm, rm = p[f"fm_pct{suffix}"], p[f"rm_pct{suffix}"]
    m = pd.Series(True, index=p.index)
    if "fm_max" in spec:
        m &= fm < spec["fm_max"]
    if "fm_min" in spec:
        m &= fm > spec["fm_min"]
    if "rm_max" in spec:
        m &= rm < spec["rm_max"]
    if "rm_min" in spec:
        m &= rm > spec["rm_min"]
    return p.index[m.fillna(False)]


# --------------------------------------------------------------------------- grading


def _favourable(x: float, long_side: bool) -> bool:
    return x > 0 if long_side else x < 0


def _excess(cell: dict, h: str) -> list[tuple[str, float]]:
    return [(e["date"], e[f"excess_{h}"]) for e in cell["all_episodes"] if e.get(f"excess_{h}") is not None]


def grade(
    ctx: dict[str, Any],
    spec: dict[str, Any],
    dates: pd.DatetimeIndex,
    *,
    suffix: str = "",
) -> dict[str, Any]:
    long_side = spec["pattern"] == "SQUEEZE"
    h = GRADE_H[spec["pattern"]]
    spx, sessions, bench, par = ctx["spx"], ctx["sessions"], ctx["benchmark"], ctx["par"]
    cell = analyze_cell(dates, spx, benchmark=bench, horizons=HORIZONS, sessions=sessions, long_side=long_side)
    m = cell["metrics"][h]
    pm = par["metrics"][h]
    n_ep = cell["n_episodes"]
    n_graded = m["n"]

    # a) episode count
    a = rule_a(n_ep, n_graded)

    # b) beats a normal period
    # Par is computed long-side; for a short pattern the normal period's hit rate is the complement.
    par_hit = pm["hit_excess_pct"] if long_side else round(100.0 - pm["hit_excess_pct"], 2)
    b: dict[str, Any] = {"horizon": h, "excess_hit": m["hit_excess_pct"], "par_excess_hit": par_hit,
                         "mean": m["mean"], "par_mean": pm["mean"], "median": m["median"], "par_median": pm["median"]}
    if n_graded:
        b["hit_ok"] = m["hit_excess_pct"] >= MIN_EXCESS_HIT
        b["mean_ok"] = _favourable(m["mean"] - pm["mean"], long_side)
        b["median_ok"] = (m["median"] >= pm["median"] - MEDIAN_TOL_PP) if long_side else (
            m["median"] <= pm["median"] + MEDIAN_TOL_PP)
        ex = sorted(_excess(cell, h), key=lambda t: t[1], reverse=long_side)
        top = [pd.Timestamp(d) for d, _ in ex[:3]]
        gaps = [abs((x - y).days) / 7 for i, x in enumerate(top) for y in top[i + 1:]]
        b["top3_dates"] = [str(d.date()) for d in top]
        b["top3_distinct"] = bool(len(top) >= 2 and min(gaps) >= DISTINCT_WEEKS) if gaps else False
        rest = [v for _, v in ex[1:]]
        b["mean_excess_ex_best"] = round(float(np.mean(rest)), 4) if rest else None
        b["ex_best_ok"] = bool(rest) and _favourable(float(np.mean(rest)), long_side)
        b["big_eps_ok"] = b["top3_distinct"] and b["ex_best_ok"]
        b["pass"] = all([b["hit_ok"], b["mean_ok"], b["median_ok"], b["big_eps_ok"]])
    else:
        b["pass"] = False

    # c) sub-period stability
    c: dict[str, Any] = {"horizon": h, "splits": []}
    for name, lo, hi in (
        ("pre 2023-05-02", ANALYSIS_START, SEAM_DATE),
        ("post 2023-05-02", SEAM_DATE, pd.Timestamp("2100-01-01")),
        ("2009-2017", ANALYSIS_START, DECADE_SPLIT),
        ("2018-2026", DECADE_SPLIT, pd.Timestamp("2100-01-01")),
    ):
        vals = [v for d, v in _excess(cell, h) if lo <= pd.Timestamp(d) < hi]
        mean_ex = round(float(np.mean(vals)), 4) if vals else None
        hit = round(sum(_favourable(v, long_side) for v in vals) / len(vals) * 100, 1) if vals else None
        c["splits"].append({"period": name, "n": len(vals), "mean_excess": mean_ex, "excess_hit": hit,
                            "ok": bool(vals) and _favourable(mean_ex, long_side)})
    c["pass"] = all(s["ok"] for s in c["splits"])

    # d) neighbours
    d: dict[str, Any] = {"horizon": h, "neighbours": []}
    oks = []
    for nb in spec["neighbours"]:
        nb_spec = {**nb, "pattern": spec["pattern"]}
        nd = qualifying(ctx["panel"], nb_spec, suffix=suffix)
        nc = analyze_cell(nd, spx, benchmark=bench, horizons=HORIZONS, sessions=sessions, long_side=long_side)
        nm = nc["metrics"][h]
        row = {"level": nb["label"], "n_episodes": nm["n"], "mean_excess": nm["mean_excess"],
               "excess_hit": nm["hit_excess_pct"], "graded": nm["n"] >= NEIGHBOUR_MIN_EP}
        if row["graded"] and n_graded:
            row["ok"] = (_favourable(nm["mean_excess"], long_side) == _favourable(m["mean_excess"], long_side)
                         and abs(nm["hit_excess_pct"] - m["hit_excess_pct"]) <= NEIGHBOUR_HIT_TOL)
            oks.append(row["ok"])
        d["neighbours"].append(row)
    d["pass"] = bool(oks) and all(oks)

    # e) timing / down-episode severity
    e: dict[str, Any] = {}
    if long_side:
        e["mean_excess_4w"] = cell["metrics"]["4w"]["mean_excess"]
        e["mean_excess_8w"] = cell["metrics"]["8w"]["mean_excess"]
        e["excess_hit_4w"] = cell["metrics"]["4w"]["hit_excess_pct"]
        e["excess_hit_8w"] = cell["metrics"]["8w"]["hit_excess_pct"]
        e["pass"] = bool(n_graded) and all(
            v is not None and v > 0 for v in (e["mean_excess_4w"], e["mean_excess_8w"]))
    else:
        rets = [x["ret_4w"] for x in cell["all_episodes"] if x.get("ret_4w") is not None]
        down = [r for r in rets if r < 0]
        up = [r for r in rets if r >= 0]
        td = ctx["typical_down_4w"]
        e.update({
            "n_down": len(down), "n_up": len(up),
            "down_mean": round(float(np.mean(down)), 4) if down else None,
            "down_median": round(float(np.median(down)), 4) if down else None,
            "up_mean": round(float(np.mean(up)), 4) if up else None,
            "up_median": round(float(np.median(up)), 4) if up else None,
            "typical_down_mean": td["mean"], "typical_down_median": td["median"],
            "typical_down_n": td["n"],
        })
        e["pass"] = bool(down) and (e["down_mean"] <= td["mean"] - DOWN_WORSE_PP) and (
            e["down_median"] <= td["median"] - DOWN_WORSE_PP)

    overall = a["pass"] and b["pass"] and c["pass"] and d["pass"] and e["pass"]
    return {"key": spec["key"], "label": spec["label"], "pattern": spec["pattern"], "n_weeks": len(dates),
            "cell": cell, "a": a, "b": b, "c": c, "d": d, "e": e, "overall": overall}


def rule_a(n_episodes: int, n_graded: int) -> dict[str, Any]:
    """Rule (a) on graded (matured) episodes: pass at >= MIN_EPISODES, low-n flag below LOW_N_EPISODES."""
    ok = n_graded >= MIN_EPISODES
    return {"n_episodes": n_episodes, "n_with_return": n_graded, "pass": ok,
            "low_n": ok and n_graded < LOW_N_EPISODES, "min_episodes": MIN_EPISODES,
            "low_n_below": LOW_N_EPISODES}


def verdict(g: dict[str, Any]) -> str:
    """PASS / PASS (low n) / FAIL, the label the summary and the analog table print."""
    if not g["overall"]:
        return "FAIL"
    return "PASS (low n, flag)" if g["a"]["low_n"] else "PASS"


# --------------------------------------------------------------------------- liquidity-exit extras


def liquidity_episode_rows(ctx: dict[str, Any], g: dict[str, Any], *, suffix: str = "") -> list[dict[str, Any]]:
    panel = ctx["panel"]
    rows = []
    for ep in sorted(g["cell"]["all_episodes"], key=lambda r: r["date"]):
        dt = pd.Timestamp(ep["date"])
        rows.append({
            "level": g["key"],
            "date": ep["date"],
            "fm_pct": round(float(panel.at[dt, f"fm_pct{suffix}"]), 1),
            "rm_pct": round(float(panel.at[dt, f"rm_pct{suffix}"]), 1),
            "ret_4w": ep.get("ret_4w"),
            "excess_4w": ep.get("excess_4w"),
            "max_dd_4w": max_drawdown_pct(ctx["spx"], dt, 20, sessions=ctx["sessions"]),
            "ret_8w": ep.get("ret_8w"),
            "excess_8w": ep.get("excess_8w"),
            "ret_12w": ep.get("ret_12w"),
        })
    return rows


# --------------------------------------------------------------------------- driver


def build_context(*, entry_lag_days: int = 0) -> dict[str, Any]:
    panel = load_netoi()
    spx = load_spx("2009-01-01")
    sessions = _nyse_sessions()
    if entry_lag_days:
        # Sensitivity: enter on the Friday release instead of the Tuesday position date.
        panel = panel.copy()
        panel.index = panel.index + pd.Timedelta(days=entry_lag_days)
    idx = panel.index[panel.index >= ANALYSIS_START]
    bench = build_market_benchmark(spx, idx, HORIZONS, sessions=sessions)
    par = analyze_par_row(idx, spx, benchmark=bench, horizons=HORIZONS, sessions=sessions)
    all4 = [r["ret_4w"] for r in par["all_episodes"] if r.get("ret_4w") is not None]
    down4 = [r for r in all4 if r < 0]
    return {
        "panel": panel, "spx": spx, "sessions": sessions, "weekly_index": idx, "benchmark": bench, "par": par,
        "typical_down_4w": {"n": len(down4), "mean": round(float(np.mean(down4)), 4),
                            "median": round(float(np.median(down4)), 4)},
    }


def run_variant(ctx: dict[str, Any], *, suffix: str = "") -> list[dict[str, Any]]:
    out = []
    for spec in squeeze_levels() + liquidity_levels():
        dates = qualifying(ctx["panel"], spec, suffix=suffix)
        out.append(grade(ctx, spec, dates, suffix=suffix))
    return out


def _yn(x: bool | None) -> str:
    return "PASS" if x else "FAIL"


def write_outputs(ctx: dict, graded: list[dict], sens: dict[str, list[dict]]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # summary CSV
    srows = []
    for g in graded:
        h = GRADE_H[g["pattern"]]
        srows.append({
            "level": g["key"], "label": g["label"], "graded_horizon": h, "n_weeks": g["n_weeks"],
            "n_episodes": g["a"]["n_with_return"],
            "a": _yn(g["a"]["pass"]), "low_n_flag": "LOW N" if g["a"]["low_n"] else "",
            "excess_hit": g["b"]["excess_hit"], "par_excess_hit": g["b"]["par_excess_hit"],
            "mean": g["b"]["mean"], "par_mean": g["b"]["par_mean"],
            "median": g["b"]["median"], "par_median": g["b"]["par_median"],
            "top3_dates": ";".join(g["b"].get("top3_dates", [])),
            "b": _yn(g["b"]["pass"]), "c": _yn(g["c"]["pass"]), "d": _yn(g["d"]["pass"]), "e": _yn(g["e"]["pass"]),
            "overall": verdict(g),
            **{f"sens_{k}": _yn(next(x for x in v if x["key"] == g["key"])["overall"]) for k, v in sens.items()},
        })
    pd.DataFrame(srows).to_csv(OUT_DIR / "Q16_cot_netoi_summary.csv", index=False)

    # per-horizon excess-hit tables
    hrows = []
    par = ctx["par"]["metrics"]
    for hz in HORIZONS:
        hrows.append({"level": "PAR (every week)", "horizon": hz, "n": par[hz]["n"], "mean": par[hz]["mean"],
                      "median": par[hz]["median"], "mean_excess": par[hz]["mean_excess"],
                      "excess_hit": par[hz]["hit_excess_pct"], "side": "long"})
        hrows.append({"level": "PAR (every week)", "horizon": hz, "n": par[hz]["n"], "mean": par[hz]["mean"],
                      "median": par[hz]["median"], "mean_excess": par[hz]["mean_excess"],
                      "excess_hit": round(100.0 - par[hz]["hit_excess_pct"], 2), "side": "short"})
    for g in graded:
        for hz in HORIZONS:
            m = g["cell"]["metrics"][hz]
            hrows.append({"level": g["key"], "horizon": hz, "n": m["n"], "mean": m["mean"], "median": m["median"],
                          "mean_excess": m["mean_excess"], "excess_hit": m["hit_excess_pct"],
                          "side": "long" if g["pattern"] == "SQUEEZE" else "short"})
    pd.DataFrame(hrows).to_csv(OUT_DIR / "Q16_cot_netoi_horizons.csv", index=False)

    # all episodes
    erows = []
    for g in graded:
        if g["pattern"] == "LIQUIDITY_EXIT":
            erows += liquidity_episode_rows(ctx, g)
        else:
            for ep in sorted(g["cell"]["all_episodes"], key=lambda r: r["date"]):
                dt = pd.Timestamp(ep["date"])
                erows.append({"level": g["key"], "date": ep["date"],
                              "fm_pct": round(float(ctx["panel"].at[dt, "fm_pct"]), 1),
                              "rm_pct": round(float(ctx["panel"].at[dt, "rm_pct"]), 1),
                              "ret_4w": ep.get("ret_4w"), "excess_4w": ep.get("excess_4w"),
                              "max_dd_4w": max_drawdown_pct(ctx["spx"], dt, 20, sessions=ctx["sessions"]),
                              "ret_8w": ep.get("ret_8w"), "excess_8w": ep.get("excess_8w"),
                              "ret_12w": ep.get("ret_12w")})
    pd.DataFrame(erows).to_csv(OUT_DIR / "Q16_cot_netoi_episodes.csv", index=False)

    # machine-readable
    slim = []
    for g in graded:
        slim.append({k: v for k, v in g.items() if k != "cell"} | {"metrics": g["cell"]["metrics"],
                                                                    "verdict": verdict(g)})
    payload = {
        "spec": "Rohit 9 Oct 2026 item 8 / item 4; thread 19fcc2348df1e5ca; rule (a) per Rohit WhatsApp 7 Nov 2026",
        "rule_a": {"min_episodes": MIN_EPISODES, "low_n_below": LOW_N_EPISODES},
        "series": str(CFTC_CSV.relative_to(ROOT)),
        "analysis_start": str(ANALYSIS_START.date()),
        "analysis_end": str(ctx["weekly_index"].max().date()),
        "analysis_weeks": len(ctx["weekly_index"]),
        "benchmark": ctx["benchmark"],
        "par": ctx["par"]["metrics"],
        "typical_down_4w": ctx["typical_down_4w"],
        "levels": slim,
    }
    (OUT_DIR / "Q16_cot_netoi_results.json").write_text(json.dumps(payload, indent=2, default=str))


def main() -> None:
    ctx = build_context()
    graded = run_variant(ctx)
    sens = {
        "expanding_pctile": run_variant(ctx, suffix="_exp"),
        "friday_entry": run_variant(build_context(entry_lag_days=3)),
    }
    write_outputs(ctx, graded, sens)
    for g in graded:
        print(g["key"], g["a"]["n_with_return"], "LOW-N" if g["a"]["low_n"] else "", g["b"]["excess_hit"],
              _yn(g["a"]["pass"]), _yn(g["b"]["pass"]),
              _yn(g["c"]["pass"]), _yn(g["d"]["pass"]), _yn(g["e"]["pass"]), "->", verdict(g),
              "| exp:", _yn(next(x for x in sens["expanding_pctile"] if x["key"] == g["key"])["overall"]),
              "fri:", _yn(next(x for x in sens["friday_entry"] if x["key"] == g["key"])["overall"]))


if __name__ == "__main__":
    main()

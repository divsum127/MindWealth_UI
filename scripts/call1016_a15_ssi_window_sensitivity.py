"""C1016-A15: does the SSI z-score window over-fit the recent calm? (Rohit 16 Oct call T254-T266).

Every SSI input is z-scored against a rolling ``ssi_score.history_years`` window (5 today). The
live engine is re-run every Friday with that window at 3, 5 and 10 years (nothing else changed),
and for each variant: level spread, long/short entries, SPX 12-week forward return at entries,
and the reading on named stress dates. Read-only: patches the config in memory, writes CSVs here.
"""

from __future__ import annotations

import copy
from pathlib import Path

import pandas as pd

from src.sentiment_superindex.data.pull_all import load_all_series
from src.sentiment_superindex.engine import superindex as si

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/ssi_validation/rohit_16oct_call/A15_ssi_windows"
WINDOWS = (3, 5, 10)
START = "2016-01-01"
STRESS = ["2018-12-21", "2020-03-20", "2022-06-17", "2022-10-14", "2023-10-27", "2025-04-04"]


def weekly_levels(years: int, series: dict[str, pd.Series], fridays: pd.DatetimeIndex) -> pd.Series:
    base = si.load_config()
    cfg = copy.deepcopy(base)
    cfg["ssi_score"]["history_years"] = years
    orig = si.load_config
    si.load_config = lambda: cfg
    try:
        out = {}
        for dt in fridays:
            r = si.build_superindex(dt, series=series)
            if any(l.get("score") is None for l in r.get("layers", {}).values()):
                continue
            out[dt] = float(r["ssi_level"])
    finally:
        si.load_config = orig
    return pd.Series(out).sort_index()


def rolling_pctile(level: pd.Series, years: int = 5) -> pd.Series:
    vals = {}
    for dt, v in level.items():
        hist = level.loc[dt - pd.DateOffset(years=years): dt]
        vals[dt] = (hist <= v).mean() * 100 if len(hist) >= 20 else None
    return pd.Series(vals)


def entries(mask: pd.Series) -> list[pd.Timestamp]:
    """First week of each run of qualifying weeks (4-week gap joins runs)."""
    out, last = [], None
    for dt in mask[mask].index:
        if last is None or (dt - last).days > 28:
            out.append(dt)
        last = dt
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    series = load_all_series()
    spx = pd.read_csv(ROOT / "macro_intelligence/data/ssi/yahoo/gspc.csv", parse_dates=["date"]).set_index("date")["close"]
    fridays = pd.date_range(START, pd.Timestamp.today().normalize(), freq="W-FRI")
    fwd = (spx.shift(-60) / spx - 1) * 100  # ~12 trading weeks
    rows, panel = [], {}
    for y in WINDOWS:
        lvl = weekly_levels(y, series, fridays)
        pct = rolling_pctile(lvl)
        panel[f"level_{y}y"] = lvl
        panel[f"pctile_{y}y"] = pct
        years_span = (lvl.index[-1] - lvl.index[0]).days / 365.25
        for side, mask in (("long", (lvl <= -0.6) | (pct <= 20)), ("short", (lvl >= 0.85) | (pct >= 85))):
            ent = entries(mask.fillna(False))
            f = pd.Series([fwd.asof(d) for d in ent], dtype=float).dropna()
            win = (f > 0).mean() if side == "long" else (f < 0).mean()
            rows.append({
                "window_years": y, "side": side, "weeks": len(lvl),
                "level_sd": round(lvl.std(), 3), "level_min": round(lvl.min(), 3), "level_max": round(lvl.max(), 3),
                "entries": len(ent), "entries_per_year": round(len(ent) / years_span, 2),
                "level_trigger_weeks": int(((lvl <= -0.6) if side == "long" else (lvl >= 0.85)).sum()),
                "fwd12w_n": len(f), "fwd12w_mean": round(f.mean(), 2) if len(f) else None,
                "fwd12w_hit": round(win, 3) if len(f) else None,
            })
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "window_sensitivity_summary.csv", index=False)
    pnl = pd.DataFrame(panel)
    pnl.to_csv(OUT / "window_sensitivity_weekly.csv")
    stress = pnl.loc[[pnl.index[pnl.index.get_indexer([pd.Timestamp(d)], method="nearest")[0]] for d in STRESS]].round(3)
    stress.to_csv(OUT / "window_sensitivity_stress_dates.csv")
    print(summary.to_string(index=False))
    print(stress.to_string())


if __name__ == "__main__":
    main()

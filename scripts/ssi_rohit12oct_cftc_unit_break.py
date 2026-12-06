#!/usr/bin/env python3
"""Rohit 9 Oct item 1 -- prove the CFTC 2023-05-02 unit break, legacy vs restated.

Read-only against the canonical CSVs. The legacy open interest is not in the legacy CSV, so it
is read from the local TFF zip cache (``macro_intelligence/data_cache/cftc``), Consolidated line
as published. No network calls; nothing canonical is rewritten.

Outputs (docs/ssi_validation/rohit_12oct/):
  Q10_cftc_unit_break_weekly.csv   weekly 2022-11-01..2023-11-01, both series
  Q10_cftc_unit_break.png          two panels, FM/RM net, vertical line at the break
  Q10_cftc_unit_break_stats.json   week-over-week ratios at the break

Usage: .venv/bin/python scripts/ssi_rohit12oct_cftc_unit_break.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_intelligence.data import cftc_pull as C  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
RESTATED = ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"
LEGACY = ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_legacy_consolidated.csv"
START, END, BREAK = "2022-11-01", "2023-11-01", pd.Timestamp("2023-05-02")


def legacy_open_interest() -> pd.Series:
    """Published 'S&P 500 Consolidated' open interest, from the local zip cache only."""
    raw = C._download_frames(2006)  # local zips; all years already cached
    market_col, date_col, names = C._component_frames(raw)
    mask = names.str.lower().str.startswith("s&p 500 consolidated")
    sub = raw.loc[mask]
    oi_col = C._find_col(raw, ["Open_Interest_All", "Open Interest (All)"])
    s = pd.Series(
        pd.to_numeric(sub[oi_col], errors="coerce").values,
        index=pd.DatetimeIndex(C._parse_report_dates(raw.loc[mask, date_col])),
    )
    return s.groupby(level=0).last().sort_index()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    r = pd.read_csv(RESTATED, parse_dates=["Date"], index_col="Date")
    lg = pd.read_csv(LEGACY, parse_dates=["Date"], index_col="Date")
    lg["Open_Interest"] = legacy_open_interest().reindex(lg.index)

    frames = []
    for name, df in (("restated", r), ("legacy", lg)):
        w = df.loc[START:END, ["FM_Net", "RM_Net", "Open_Interest"]].copy()
        w["FM_over_OI"] = w["FM_Net"] / w["Open_Interest"]
        w["RM_over_OI"] = w["RM_Net"] / w["Open_Interest"]
        w.columns = [f"{name}_{c}" for c in w.columns]
        frames.append(w)
    weekly = pd.concat(frames, axis=1)
    weekly.index.name = "Date"
    weekly.round(4).to_csv(OUT / "Q10_cftc_unit_break_weekly.csv")

    prev = weekly.index[weekly.index < BREAK].max()
    stats: dict = {"prev_week": str(prev.date()), "break_week": str(BREAK.date())}
    for name in ("restated", "legacy"):
        for f in ("FM_Net", "RM_Net", "Open_Interest", "FM_over_OI", "RM_over_OI"):
            col = f"{name}_{f}"
            a, b = weekly.at[prev, col], weekly.at[BREAK, col]
            stats[col] = {"prev": float(a), "break": float(b), "ratio": float(b / a) if a else None}
        # typical week-over-week |ratio| elsewhere in the window, for scale
        for f in ("FM_Net", "RM_Net", "Open_Interest"):
            col = f"{name}_{f}"
            rr = (weekly[col] / weekly[col].shift(1)).drop(index=BREAK, errors="ignore").dropna()
            stats[f"{col}_wow_ratio_median_ex_break"] = float(rr.median())
            stats[f"{col}_wow_ratio_p05_p95_ex_break"] = [float(rr.quantile(0.05)), float(rr.quantile(0.95))]
    stats["restated_csv_last_date"] = str(r.index.max().date())
    stats["legacy_csv_last_date"] = str(lg.index.max().date())
    raw = C._download_frames(2006)
    _, dc, _ = C._component_frames(raw)
    stats["local_zip_cache_last_report"] = str(C._parse_report_dates(raw[dc]).max().date())
    (OUT / "Q10_cftc_unit_break_stats.json").write_text(json.dumps(stats, indent=2))

    fig, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    for ax, name, title in (
        (axes[0], "legacy", "Legacy: published 'S&P 500 Consolidated' line (as CFTC prints it)"),
        (axes[1], "restated", "Restated: component lines summed in E-mini equivalents"),
    ):
        ax.plot(weekly.index, weekly[f"{name}_FM_Net"] / 1e3, color="#c0392b", lw=1.8, label="Fast Money (Lev Funds) net")
        ax.plot(weekly.index, weekly[f"{name}_RM_Net"] / 1e3, color="#2471a3", lw=1.8, label="Real Money (Asset Mgr) net")
        ax.axvline(BREAK, color="black", ls="--", lw=1)
        ax.axhline(0, color="grey", lw=0.6)
        ax.text(BREAK, ax.get_ylim()[1] * 0.92, "  2023-05-02 redefinition", fontsize=9)
        ax.set_title(title, fontsize=11)
        ax.set_ylabel("net contracts (000s)")
        ax.legend(loc="upper left", fontsize=9, frameon=True)
        ax.grid(alpha=0.25)
    fig.suptitle("CFTC TFF S&P 500 positioning around the 2023-05-02 unit break", fontsize=13)
    fig.tight_layout()
    fig.savefig(OUT / "Q10_cftc_unit_break.png", dpi=140)
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()

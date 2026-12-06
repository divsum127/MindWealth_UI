#!/usr/bin/env python3
"""Sweep the SSI weight-redistribution cap (Rohit 12 Oct 2026, item 14).

For each cap multiple in 1.0..2.0 (0.25 steps) walk the historical record and report, per layer:
how often the layer shrank (could not place all of a dropped input's weight), by how much on
average, and the largest effective weight any single input reached (absolute and as a multiple
of its nominal). Also how far the composite level moved versus the 1.5 baseline.

Writes docs/ssi_validation/rohit_12oct/Q8_redistribution_cap_sweep.{csv,md} and the per-date
nominal-vs-effective weight history (graph (e) data) for the configured cap.

    .venv/bin/python scripts/ssi_redistribution_cap_sweep.py [--start 2015-01-01] [--freq W-FRI]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.sentiment_superindex.config import redistribution_policy  # noqa: E402
from src.sentiment_superindex.data.pull_all import load_all_series  # noqa: E402
from src.sentiment_superindex.engine.superindex import build_superindex  # noqa: E402

OUT_DIR = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
CAPS = [1.0, 1.25, 1.5, 1.75, 2.0]


def _walk(series: dict[str, pd.Series], dates: pd.DatetimeIndex, cap: float) -> pd.DataFrame:
    def _policy(layer_key: str | None = None):
        _, never = redistribution_policy(layer_key)
        return cap, never

    rows: list[dict] = []
    with patch("src.sentiment_superindex.data.staleness.redistribution_policy", _policy):
        for dt in dates:
            result = build_superindex(dt, series=series)
            row: dict = {"date": dt.strftime("%Y-%m-%d"), "ssi_level": result["ssi_level"]}
            for layer_key, layer in result["layers"].items():
                cov = layer.get("signal_coverage") or {}
                nominal = cov.get("nominal_weights") or {}
                eff = cov.get("effective_weights") or {}
                row[f"{layer_key}_scored"] = layer.get("score") is not None
                row[f"{layer_key}_share"] = cov.get("layer_share")
                row[f"{layer_key}_missing"] = ",".join(cov.get("missing") or [])
                for key, nom in nominal.items():
                    row[f"{layer_key}.{key}.nominal"] = nom
                    row[f"{layer_key}.{key}.effective"] = eff.get(key, 0.0)
            rows.append(row)
    return pd.DataFrame(rows)


def _summarise(df: pd.DataFrame, cap: float, base_level: pd.Series | None) -> list[dict]:
    out: list[dict] = []
    for layer_key in ("layer1", "layer2", "layer3"):
        scored = df[df[f"{layer_key}_scored"]]
        partial = scored[scored[f"{layer_key}_missing"] != ""]
        shrank = scored[scored[f"{layer_key}_share"] < 0.999999]
        eff_cols = [c for c in df.columns if c.startswith(f"{layer_key}.") and c.endswith(".effective")]
        max_eff, max_key, max_mult = 0.0, None, 0.0
        for col in eff_cols:
            key = col.split(".")[1]
            nominal = float(df[f"{layer_key}.{key}.nominal"].iloc[0])
            peak = float(scored[col].max()) if not scored.empty else 0.0
            if peak > max_eff:
                max_eff, max_key = peak, key
                max_mult = peak / nominal if nominal else 0.0
        row = {
            "cap_multiple": cap,
            "layer": layer_key,
            "dates_scored": len(scored),
            "dates_partial": len(partial),
            "dates_shrank": len(shrank),
            "pct_dates_shrank": round(100 * len(shrank) / len(scored), 2) if len(scored) else None,
            "avg_shrink_when_shrank": round(float((1 - shrank[f"{layer_key}_share"]).mean()), 4)
            if len(shrank)
            else 0.0,
            "max_input_effective_weight": round(max_eff, 4),
            "max_input": max_key,
            "max_input_multiple_of_nominal": round(max_mult, 3),
        }
        out.append(row)
    if base_level is not None:
        diff = (df.set_index("date")["ssi_level"] - base_level).abs()
        for row in out:
            row["composite_mean_abs_diff_vs_1.5"] = round(float(diff.mean()), 4)
            row["composite_max_abs_diff_vs_1.5"] = round(float(diff.max()), 4)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--freq", default="W-FRI")
    args = ap.parse_args()

    series = load_all_series(force=True)
    end = max(s.index.max() for s in series.values() if s is not None and not s.empty)
    dates = pd.date_range(args.start, end, freq=args.freq)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    frames = {cap: _walk(series, dates, cap) for cap in CAPS}
    base = frames[1.5].set_index("date")["ssi_level"]
    summary: list[dict] = []
    for cap, df in frames.items():
        summary.extend(_summarise(df, cap, base))
    summary_df = pd.DataFrame(summary)
    summary_df.to_csv(OUT_DIR / "Q8_redistribution_cap_sweep.csv", index=False)
    frames[1.5].to_csv(OUT_DIR / "Q8_effective_weights_history_cap1.5.csv", index=False)
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()

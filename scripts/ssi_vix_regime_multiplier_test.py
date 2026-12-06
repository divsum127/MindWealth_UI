#!/usr/bin/env python3
"""Open Question #11 (25 May list; Rohit 12 Oct 2026, item 15): does the VIX regime multiplier help?

25 May spec: "Test with and without the VIX regime multiplier applied to position sizing. Run full
backtest 2006-2026 with multiplier active vs without. Key test: does it improve Sharpe in non-crisis
periods without degrading it in crisis periods? Equity curve comparison. Especially compare Oct 2022."

Two multipliers exist and both are tested on S&P 500 exposure (no trade ledger exists for 2006-2026):
  LIVE  -- portfolio ceiling (four_book_engine._VIX_MULT_THRESHOLDS): VIX > 30 -> 0.90, > 25 -> 0.95.
  SPEC  -- 25 May design: VIX > 35 -> 0.50.
Each with and without the Combo B bypass (Addendum A6 / vix_bypass.py: multiplier off while Combo B
is active; the 25 May note proposes a 4-week window). Combo B is rebuilt from its CONFIG legs:
VIX >= 25 AND HY OAS >= 400bp AND COT Fast Money 3-year percentile <= 15 (Friday release).

Exposure on day t uses data through t-1. Outputs docs/ssi_validation/rohit_12oct/Q11_vix_regime_multiplier.{md,json,png}.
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

from src.macro_intelligence.config import db_path as runic_db  # noqa: E402
from src.sentiment_superindex.analysis.forward_metrics import load_spx  # noqa: E402
from src.sentiment_superindex.data.yahoo_cache import cached_yahoo_close  # noqa: E402

OUT = ROOT / "docs" / "ssi_validation" / "rohit_12oct"
CFTC = ROOT / "macro_intelligence" / "output" / "cftc_tff_sp500_fm_rm_2006_2026.csv"
START = "2006-06-16"
CRISES = {  # S&P peak-to-recovery stress windows (named in the 25 May note: 2020 and 2022 specifically)
    "GFC 2007-10 -> 2009-06": ("2007-10-09", "2009-06-30"),
    "2011 debt ceiling": ("2011-07-22", "2011-12-31"),
    "2015-16 China/oil": ("2015-08-17", "2016-03-31"),
    "Q4 2018": ("2018-10-01", "2019-01-31"),
    "COVID 2020": ("2020-02-19", "2020-08-31"),
    "2022 bear": ("2022-01-03", "2022-12-31"),
    "Apr 2025 tariffs": ("2025-03-20", "2025-05-31"),
}


def mult_live(v: float) -> float:
    return 0.90 if v > 30 else 0.95 if v > 25 else 1.0


def mult_spec(v: float) -> float:
    return 0.50 if v > 35 else 1.0


def combo_b(vix: pd.Series, idx: pd.DatetimeIndex) -> pd.Series:
    conn = sqlite3.connect(runic_db())
    hy = pd.Series({pd.Timestamp(d): float(v) for d, v in conn.execute(
        "SELECT date, raw_value FROM daily_readings WHERE var_id='HY' ORDER BY date")})
    conn.close()
    c = pd.read_csv(CFTC, parse_dates=["Date"]).set_index("Date")
    fm = c["FM_Pctile_3yr_Rolling"].dropna()
    fm.index = fm.index + pd.Timedelta(days=3)  # usable from the Friday release
    hy_d = hy.reindex(idx, method="ffill")
    fm_d = fm.reindex(idx, method="ffill")
    return (vix.reindex(idx).ffill() >= 25) & (hy_d * 100 >= 400) & (fm_d <= 15)


def perf(r: pd.Series) -> dict:
    if r.empty:
        return {}
    eq = (1 + r).cumprod()
    yrs = len(r) / 252
    vol = r.std() * np.sqrt(252)
    return {"cagr_pct": round((eq.iloc[-1] ** (1 / yrs) - 1) * 100, 2) if yrs > 0.5 else round((eq.iloc[-1] - 1) * 100, 2),
            "total_pct": round((eq.iloc[-1] - 1) * 100, 2), "vol_pct": round(vol * 100, 2),
            "sharpe": round(r.mean() * 252 / vol, 3) if vol else None,
            "max_dd_pct": round(float((eq / eq.cummax() - 1).min()) * 100, 2)}


def main() -> None:
    spx = load_spx("2005-01-01").dropna()
    spx.index = pd.to_datetime(spx.index).tz_localize(None)
    vix = cached_yahoo_close("^VIX", "2005-01-01")
    vix.index = pd.to_datetime(vix.index).tz_localize(None)
    idx = spx.loc[START:].index
    ret = spx.pct_change().reindex(idx).fillna(0.0)
    v_prev = vix.reindex(spx.index).ffill().shift(1).reindex(idx)  # yesterday's close
    b = combo_b(vix, spx.index).shift(1).reindex(idx).fillna(False)
    b_4w = b.rolling(20, min_periods=1).max().astype(bool)

    expo = {
        "no multiplier": pd.Series(1.0, index=idx),
        "LIVE 0.95/0.90 (VIX>25/>30)": v_prev.apply(mult_live),
        "LIVE + Combo B bypass": v_prev.apply(mult_live).where(~b, 1.0),
        "LIVE + Combo B bypass (4w)": v_prev.apply(mult_live).where(~b_4w, 1.0),
        "SPEC 0.50 (VIX>35)": v_prev.apply(mult_spec),
        "SPEC + Combo B bypass": v_prev.apply(mult_spec).where(~b, 1.0),
        "SPEC + Combo B bypass (4w)": v_prev.apply(mult_spec).where(~b_4w, 1.0),
    }
    crisis_mask = pd.Series(False, index=idx)
    for a, z in CRISES.values():
        crisis_mask |= (idx >= a) & (idx <= z)

    res: dict = {"sample": {"start": str(idx[0].date()), "end": str(idx[-1].date()), "days": len(idx)},
                 "days_vix>25_pct": round(float((v_prev > 25).mean() * 100), 1),
                 "days_vix>30_pct": round(float((v_prev > 30).mean() * 100), 1),
                 "days_vix>35_pct": round(float((v_prev > 35).mean() * 100), 1),
                 "days_combo_b": int(b.sum()), "combo_b_spells": [], "variants": {}}
    spells = b.astype(int).diff().fillna(b.astype(int))
    starts = idx[spells == 1]
    ends = idx[spells == -1]
    for s in starts:
        e = ends[ends > s]
        res["combo_b_spells"].append([str(s.date()), str(e[0].date()) if len(e) else "open"])

    curves = {}
    for name, e in expo.items():
        r = ret * e
        curves[name] = (1 + r).cumprod()
        row = {"full": perf(r), "non_crisis": perf(r[~crisis_mask]), "crisis": perf(r[crisis_mask]),
               "avg_exposure": round(float(e.mean()), 4), "days_reduced": int((e < 1).sum())}
        row["by_crisis"] = {k: perf(r.loc[a:z]) for k, (a, z) in CRISES.items()}
        row["oct_2022"] = perf(r.loc["2022-09-12":"2022-12-30"])
        res["variants"][name] = row
        print(f"{name:32s} full {row['full']} | non-crisis sharpe {row['non_crisis']['sharpe']} | crisis sharpe {row['crisis']['sharpe']} dd {row['crisis']['max_dd_pct']} | Oct22 {row['oct_2022']['total_pct']} | days cut {row['days_reduced']}")
    print("VIX>25/30/35 share of days", res["days_vix>25_pct"], res["days_vix>30_pct"], res["days_vix>35_pct"], "ComboB days", res["days_combo_b"], res["combo_b_spells"][:12])

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(12, 9))
    for name in ("no multiplier", "LIVE 0.95/0.90 (VIX>25/>30)", "SPEC 0.50 (VIX>35)", "SPEC + Combo B bypass (4w)"):
        axes[0].plot(curves[name].index, curves[name].values, label=name, lw=1.1)
        sub = curves[name].loc["2022-09-01":"2023-03-31"]
        axes[1].plot(sub.index, sub / sub.iloc[0], label=name, lw=1.3)
    axes[0].set_yscale("log"); axes[0].set_title("S&P 500 equity curve with / without VIX regime multiplier (2006-2026)")
    axes[1].set_title("Oct 2022 episode (rebased 1 Sep 2022)")
    for ax in axes:
        ax.legend(fontsize=8); ax.grid(alpha=.3)
    plt.tight_layout(); plt.savefig(OUT / "Q11_vix_regime_multiplier.png", dpi=110)
    (OUT / "Q11_vix_regime_multiplier.json").write_text(json.dumps(res, indent=2, default=str))


if __name__ == "__main__":
    main()

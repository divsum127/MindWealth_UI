"""Rohit 10 Dec 9:25 IST (S10): SPX 5-year forward returns by starting Shiller CAPE. Descriptive only.

This is NOT Timmer's "5-year forward CAPE" (price / 5-year average of the next-12-month EPS estimate):
that needs an estimates history we do not hold. CAPE is ranked on the history known at each month
(no look-ahead). Price return only, no dividends. Monthly starts overlap, so "independent" windows
are far fewer than months: about one per 5 years.
Run: .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/cape_5y_forward.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[3]
c = pd.read_csv(R / "macro_intelligence/data/cape_history.csv", parse_dates=["date"]).set_index("date").cape
c = c[c.index >= "1881-01-01"]
c = c[~c.index.to_period("M").duplicated()]
rank = pd.Series([100.0 * (c.values[:i + 1] <= c.values[i]).mean() for i in range(len(c))], index=c.index)
px = pd.read_csv(R / "macro_intelligence/data/ssi/yahoo/gspc.csv", parse_dates=["date"]).set_index("date").close
m = px.resample("MS").first()
d = pd.DataFrame({"spx": m, "cape": c.reindex(m.index), "rank": rank.reindex(m.index)})
for y in (1, 3, 5):
    d[f"f{y}"] = ((d.spx.shift(-12 * y) / d.spx) ** (1 / y) - 1) * 100
print("SPX sample", d.index[0].date(), "to", d.index[-1].date(), "| latest CAPE", c.iloc[-1], "rank", round(rank.iloc[-1], 1))
bands = pd.cut(d.cape, [0, 20, 25, 28, 32, 36, 60], right=False)
for y in (1, 3, 5):
    g = d.dropna(subset=[f"f{y}"]).groupby(bands, observed=True)[f"f{y}"]
    print(f"\n{y}-year forward, % a year"); print(pd.DataFrame({"months": g.size(), "avg": g.mean().round(1), "median": g.median().round(1),
        "worst": g.min().round(1), "best": g.max().round(1), "lost_money_%": g.apply(lambda x: (x < 0).mean() * 100).round(0)}).to_string())
for y in (1, 3, 5):
    s = d.dropna(subset=[f"f{y}", "cape"]); print(f"CAPE vs {y}y forward rank correlation {s.cape.corr(s[f'f{y}'], method='spearman'):.2f} n={len(s)}")
hi = d[(d.cape >= 32)].dropna(subset=["f5"])
print("\nCAPE>=32 by start year"); print(hi.groupby(hi.index.year).agg(months=("f5", "size"), cape=("cape", "mean"), f5=("f5", "mean")).round(1).to_string())
d.round(2).to_csv(Path(__file__).resolve().parent / "results/cape_5y_forward_monthly.csv")

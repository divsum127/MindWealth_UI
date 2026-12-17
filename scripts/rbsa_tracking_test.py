"""Rohit 17 Dec 2026, item 4d: the October tracking test.

"Does RBSA move with Fast Money week to week (in $), and does either predict SPX? Rule: correlation
of weekly changes above +0.2 -> RBSA is tracking CTAs, keep it. Between -0.2 and +0.2, or negative
-> report 'RBSA not tracking CTAs' and keep it in v2 for now."

Weekly = COT position dates (Tuesdays). Fast Money in $ = Leveraged Funds net contracts (E-mini
equivalents) x $50 x SPX close on the position date. RBSA has no $ figure, so its weekly change is
taken on the raw beta (DBMF S&P exposure, fraction of NAV) and, as a check, on the -1..+1 value.
Prediction: correlation of each weekly change with the SPX return over the next 1, 4 and 12 weeks.
Writes docs/ssi_validation/rohit_17dec_rbsa/.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.macro_intelligence.data.cftc_pull import fetch_cftc_fast_money_net  # noqa: E402
from src.sentiment_superindex.data.rbsa_detail import raw_series  # noqa: E402
from src.sentiment_superindex.data.yahoo_inputs import rbsa_cta_equity_exposure  # noqa: E402

OUT = ROOT / "docs/ssi_validation/rohit_17dec_rbsa"
SPX = ROOT / "macro_intelligence/data/ssi/yahoo/gspc.csv"


def verdict(c: float) -> str:
    if np.isnan(c):
        return "no data"
    return "RBSA is tracking CTAs, keep it" if c > 0.2 else "RBSA not tracking CTAs"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    spx = pd.read_csv(SPX, parse_dates=["date"]).set_index("date")["close"].astype(float)
    spx = spx[~spx.index.duplicated(keep="last")].sort_index()
    fm = fetch_cftc_fast_money_net()
    raw = raw_series()["beta"]
    norm = rbsa_cta_equity_exposure(21, "2015-01-01")

    def at(series: pd.Series, d: pd.Timestamp) -> float:
        s = series.loc[:d]
        return float(s.iloc[-1]) if not s.empty else np.nan

    weeks = [d for d in fm.index if d >= raw.index.min()]
    rows = []
    for d in weeks:
        px = at(spx, d)
        rows.append({
            "week": d, "fm_contracts": float(fm.loc[d]), "spx": px,
            "fm_usd_bn": float(fm.loc[d]) * 50 * px / 1e9,
            "rbsa_raw_beta": at(raw, d), "rbsa_norm": at(norm, d),
        })
    df = pd.DataFrame(rows).set_index("week").dropna()
    for h, n in (("1w", 1), ("4w", 4), ("12w", 12)):
        df[f"spx_fwd_{h}"] = (df["spx"].shift(-n) / df["spx"] - 1) * 100
    ch = pd.DataFrame({
        "d_fm_usd_bn": df["fm_usd_bn"].diff(),
        "d_rbsa_raw": df["rbsa_raw_beta"].diff(),
        "d_rbsa_norm": df["rbsa_norm"].diff(),
    })
    ch = ch.join(df[[c for c in df.columns if c.startswith("spx_fwd")]])
    ch = ch.dropna(subset=["d_fm_usd_bn", "d_rbsa_raw"])
    df.join(ch[["d_fm_usd_bn", "d_rbsa_raw", "d_rbsa_norm"]]).to_csv(OUT / "weekly_panel.csv")

    full = ch["d_rbsa_raw"].corr(ch["d_fm_usd_bn"])
    full_n = ch["d_rbsa_norm"].corr(ch["d_fm_usd_bn"])
    last1y = ch.loc[ch.index >= ch.index.max() - pd.DateOffset(years=1)]
    y1 = last1y["d_rbsa_raw"].corr(last1y["d_fm_usd_bn"])
    oct_ = ch.loc["2026-10-01":]
    since_oct = oct_["d_rbsa_raw"].corr(oct_["d_fm_usd_bn"])
    roll = ch["d_rbsa_raw"].rolling(52).corr(ch["d_fm_usd_bn"]).dropna()

    pred = []
    for name, col in (("RBSA weekly change (raw beta)", "d_rbsa_raw"), ("Fast Money weekly change ($bn)", "d_fm_usd_bn")):
        for h in ("1w", "4w", "12w"):
            sub = ch[[col, f"spx_fwd_{h}"]].dropna()
            pred.append({"series": name, "horizon": h, "n_weeks": len(sub), "corr_with_next_spx": round(sub[col].corr(sub[f"spx_fwd_{h}"]), 3)})
    pd.DataFrame(pred).to_csv(OUT / "prediction.csv", index=False)

    lines = [
        "# RBSA vs Fast Money tracking test (Rohit 17 Dec, item 4d)",
        "",
        f"Weekly COT dates {ch.index.min().date()} to {ch.index.max().date()} ({len(ch)} weekly changes). Built by `scripts/rbsa_tracking_test.py`.",
        "",
        "Fast Money in $ = Leveraged Funds net (E-mini equivalents) x $50 x SPX. RBSA has no $ figure: its change is on the raw beta (DBMF S&P exposure as a fraction of NAV).",
        "",
        "## Does RBSA move with Fast Money? (correlation of weekly changes; rule > +0.2 = tracking)",
        "",
        "| Window | Correlation | Verdict |",
        "|---|---|---|",
        f"| Full sample, raw beta | {full:+.3f} | {verdict(full)} |",
        f"| Full sample, -1..+1 value | {full_n:+.3f} | {verdict(full_n)} |",
        f"| Last 52 weeks, raw beta | {y1:+.3f} | {verdict(y1)} |",
        f"| Since 1 Oct 2026, raw beta ({len(oct_)} weeks) | {since_oct:+.3f} | {verdict(since_oct)} (few weeks) |",
        f"| Rolling 52-week, range | {roll.min():+.3f} to {roll.max():+.3f} | median {roll.median():+.3f} |",
        "",
        "## Does either predict SPX? (correlation of the weekly change with the SPX return that follows)",
        "",
        "| Series | Horizon | Weeks | Correlation |",
        "|---|---|---|---|",
        *[f"| {p['series']} | {p['horizon']} | {p['n_weeks']} | {p['corr_with_next_spx']:+.3f} |" for p in pred],
        "",
        f"**Result: {verdict(full)}** (full sample {full:+.3f}). Per Rohit's rule RBSA stays in SSI v2 for now; his call.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()

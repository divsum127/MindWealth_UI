"""C1016-A13: can a free series stand in for NAAIM? (Rohit 16 Oct call T197-T222).

Correlation and lead-lag of NAAIM exposure against CBOE equity put/call (raw and the 10-day EMA
Layer 1 uses), the McClellan oscillator and the AAII bull-bear spread, over the 3, 5 and 10 years
up to NAAIM's last free print. Levels and weekly changes. Read-only: writes CSVs and nothing else.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SSI = ROOT / "macro_intelligence/data/ssi"
OUT = ROOT / "docs/ssi_validation/rohit_16oct_call/A13_naaim_proxies"


def _series(path: Path, col: str) -> pd.Series:
    df = pd.read_csv(path, parse_dates=["date"])
    return df.set_index("date")[col].astype(float).sort_index()


def weekly_panel() -> pd.DataFrame:
    naaim = _series(SSI / "naaim_exposure.csv", "exposure")
    # Every proxy is read on or before the NAAIM Wednesday (last value known that day).
    proxies = {
        "put_call_ema": _series(SSI / "put_call_ema.csv", "put_call_ema"),
        "put_call_raw": _series(SSI / "put_call_ratio_raw.csv", "put_call_ratio"),
        "mcclellan": _series(SSI / "mcclellan_oscillator.csv", "oscillator"),
        "aaii_spread": _series(ROOT / "macro_intelligence/data/aaii_sentiment.csv", "spread"),
    }
    df = pd.DataFrame({"naaim": naaim})
    for name, s in proxies.items():
        df[name] = s.reindex(df.index, method="ffill", tolerance=pd.Timedelta(days=8))
    return df


def corr_table(df: pd.DataFrame, end: pd.Timestamp) -> pd.DataFrame:
    rows = []
    for years in (3, 5, 10):
        win = df[(df.index > end - pd.DateOffset(years=years)) & (df.index <= end)]
        chg = win.diff()
        for p in ("put_call_ema", "put_call_raw", "mcclellan", "aaii_spread"):
            pair = win[["naaim", p]].dropna()
            pair_c = chg[["naaim", p]].dropna()
            lag = {}
            for k in range(-4, 5):
                # k > 0: proxy k weeks AFTER NAAIM (NAAIM leads); k < 0: proxy leads.
                lag[k] = win["naaim"].corr(win[p].shift(-k))
            best_k = max(lag, key=lambda k: abs(lag[k]) if pd.notna(lag[k]) else -1)
            rows.append({
                "window_years": years, "proxy": p, "n_weeks": len(pair),
                "corr_level": round(pair["naaim"].corr(pair[p]), 3),
                "corr_weekly_change": round(pair_c["naaim"].corr(pair_c[p]), 3),
                "best_lag_weeks": best_k, "corr_at_best_lag": round(lag[best_k], 3),
                **{f"lag_{k:+d}": round(v, 3) for k, v in lag.items()},
            })
    return pd.DataFrame(rows)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = weekly_panel()
    end = df["naaim"].dropna().index.max()
    table = corr_table(df, end)
    table.to_csv(OUT / "naaim_proxy_correlations.csv", index=False)
    df.to_csv(OUT / "naaim_proxy_weekly_panel.csv")
    print(f"NAAIM last free print {end.date()}")
    print(table[["window_years", "proxy", "n_weeks", "corr_level", "corr_weekly_change",
                 "best_lag_weeks", "corr_at_best_lag"]].to_string(index=False))


def out_of_sample_fit(df: pd.DataFrame) -> pd.DataFrame:
    """Fit NAAIM on proxies over the first half of the last 10 years, score on the second half."""
    import numpy as np

    end = df["naaim"].dropna().index.max()
    win = df[df.index > end - pd.DateOffset(years=10)].dropna(subset=["naaim", "put_call_raw", "aaii_spread", "mcclellan"])
    mid = win.index[len(win) // 2]
    train, test = win[win.index <= mid], win[win.index > mid]
    rows = []
    for cols in (["put_call_raw"], ["aaii_spread"], ["put_call_raw", "aaii_spread"],
                 ["put_call_raw", "aaii_spread", "mcclellan"]):
        X = np.column_stack([np.ones(len(train))] + [train[c] for c in cols])
        beta, *_ = np.linalg.lstsq(X, train["naaim"].to_numpy(), rcond=None)
        Xt = np.column_stack([np.ones(len(test))] + [test[c] for c in cols])
        pred = Xt @ beta
        r = float(np.corrcoef(pred, test["naaim"])[0, 1])
        rows.append({"inputs": "+".join(cols), "train": f"{train.index[0].date()}..{mid.date()}",
                     "test": f"{test.index[0].date()}..{test.index[-1].date()}", "n_test": len(test),
                     "oos_corr": round(r, 3), "oos_r2": round(r * r, 3)})
    return pd.DataFrame(rows)


def run() -> None:
    main()
    fit = out_of_sample_fit(weekly_panel())
    fit.to_csv(OUT / "naaim_proxy_oos_fit.csv", index=False)
    print(fit.to_string(index=False))


if __name__ == "__main__":
    run()

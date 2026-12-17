"""RBSA raw exposure, its normalising window and the bank sign check (Rohit 17 Dec 2026, item 4).

4a  "Show the raw RBSA S&P exposure (sign and size) next to the -1 to +1 normalized value, and
    state the window and the dates of its min and max."
4b  A hand-kept weekly log of published CTA S&P estimates (Goldman, Nomura): date, source, $bn,
    sign. File: macro_intelligence/data/ssi/cta_bank_estimates.csv.
4c  "Raw RBSA agrees with at least one bank -> fine. Disagrees with both for 3+ weeks in a row ->
    mark RBSA 'suspect' on screen."

The raw value is the Lasso SPY coefficient on *standardised* factor returns, i.e. DBMF daily
return per 1 SD of SPY daily return. Dividing by that window's SPY daily SD gives an equity beta:
DBMF's S&P exposure as a fraction of NAV (+0.30 = 30% net long S&P equivalent).
The normalised -1..+1 value divides the coefficient by its largest absolute value over the last
756 trading days (3 years). It keeps the sign: it is not a min-max position in the range.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config_paths import SSI_DATA_DIR

BANK_LOG = Path(SSI_DATA_DIR) / "cta_bank_estimates.csv"
BANK_LOG_HEADER = ["date", "source", "usd_bn", "sign", "note", "entered_by"]
NORMALIZATION_DAYS = 756
SUSPECT_WEEKS = 3


@lru_cache(maxsize=4)
def _raw_series(last_close: str) -> pd.DataFrame:
    """Coefficient, SPY daily SD and beta per date (cached per latest close)."""
    from sklearn.linear_model import Lasso
    from sklearn.preprocessing import StandardScaler

    from src.sentiment_superindex.data.yahoo_inputs import RBSA_FACTORS, cached_yahoo_close

    closes = {t: cached_yahoo_close(t, start="2015-01-01") for t in (*RBSA_FACTORS, "DBMF")}
    rets = pd.DataFrame(closes).dropna().pct_change(fill_method=None).dropna()
    clean = rets.loc[:, [*RBSA_FACTORS, "DBMF"]].dropna()
    window = 21
    scaler, model = StandardScaler(), Lasso(alpha=0.0001, max_iter=10_000)
    rows = []
    for end in range(window, len(clean)):
        frame = clean.iloc[end - window : end]
        model.fit(scaler.fit_transform(frame.loc[:, RBSA_FACTORS].to_numpy(dtype=float)), frame["DBMF"].to_numpy(dtype=float))
        coef = float(model.coef_[0])
        sd = float(frame["SPY"].std(ddof=0))
        rows.append((clean.index[end], coef, sd, coef / sd if sd > 0 else np.nan))
    return pd.DataFrame(rows, columns=["date", "coef", "spy_sd", "beta"]).set_index("date")


def raw_series() -> pd.DataFrame:
    from src.sentiment_superindex.data.yahoo_inputs import cached_yahoo_close

    last = cached_yahoo_close("DBMF", start="2015-01-01").index.max()
    return _raw_series(str(pd.Timestamp(last).date()))


def rbsa_detail(as_of: str) -> dict[str, Any] | None:
    """4a: raw beta and coefficient on ``as_of`` plus the normalising window and its extremes."""
    df = raw_series().loc[: pd.Timestamp(as_of)]
    if df.empty:
        return None
    win = df.iloc[-NORMALIZATION_DAYS:]
    today = df.iloc[-1]
    max_abs = float(win["coef"].abs().max())
    hi, lo = win["coef"].idxmax(), win["coef"].idxmin()
    return {
        "as_of": str(pd.Timestamp(df.index[-1]).date()),
        "raw_beta": round(float(today["beta"]), 4),
        "raw_coef": round(float(today["coef"]), 6),
        "normalized": round(float(today["coef"]) / max_abs, 4) if max_abs else None,
        "window_days": int(len(win)),
        "window_start": str(pd.Timestamp(win.index[0]).date()),
        "window_end": str(pd.Timestamp(win.index[-1]).date()),
        "max_abs_coef": round(max_abs, 6),
        "max_beta": round(float(win.loc[hi, "beta"]), 4),
        "max_date": str(pd.Timestamp(hi).date()),
        "min_beta": round(float(win.loc[lo, "beta"]), 4),
        "min_date": str(pd.Timestamp(lo).date()),
        "method": "21-day rolling Lasso (alpha 0.0001) of DBMF daily returns on standardised SPY, "
        "gold (GC=F), crude (CL=F) and TLT returns; SPY coefficient kept. Raw beta = coefficient / "
        "SPY daily SD in the same 21 days. Normalised = coefficient / its largest absolute value "
        "over the last 756 trading days (sign kept, not min-max).",
    }


def load_bank_log(path: Path | None = None) -> pd.DataFrame:
    """4b: the hand-kept bank CTA log. Empty frame when the file is missing."""
    p = path or BANK_LOG
    if not p.exists():
        return pd.DataFrame(columns=BANK_LOG_HEADER)
    df = pd.read_csv(p, parse_dates=["date"])
    df["sign"] = df["sign"].astype(int)
    return df.sort_values("date")


def ensure_bank_log(path: Path | None = None) -> Path:
    p = path or BANK_LOG
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", newline="") as f:
            csv.writer(f).writerow(BANK_LOG_HEADER)
    return p


def sign_check(as_of: str, *, path: Path | None = None, rbsa: pd.Series | None = None) -> dict[str, Any]:
    """4c: weekly sign agreement between raw RBSA and each bank's latest estimate.

    For each week (Friday) with at least one bank estimate on or before it, compare the sign of raw
    RBSA that week with each bank's latest estimate. "suspect" = RBSA disagrees with BOTH banks for
    3+ consecutive weeks. With only one bank logged, "both" cannot be met; the status says so.
    """
    log = load_bank_log(path)
    end = pd.Timestamp(as_of)
    if log.empty:
        return {"status": "no_bank_data", "suspect": False, "weeks": [], "text": "sign check: no bank estimates logged yet"}
    beta = rbsa if rbsa is not None else raw_series()["beta"]
    weeks = pd.date_range(log["date"].min() - pd.offsets.Week(weekday=4) * 0, end, freq="W-FRI")
    rows = []
    for wk in weeks:
        hist = beta.loc[:wk]
        if hist.empty:
            continue
        r_sign = int(np.sign(hist.iloc[-1]))
        latest = log[log["date"] <= wk].groupby("source").tail(1)
        verdicts = {str(r.source): int(r.sign) == r_sign for r in latest.itertuples()}
        rows.append({"week": str(wk.date()), "rbsa_sign": r_sign, "agrees": verdicts})
    streak = 0
    for row in rows:
        ag = row["agrees"]
        both_disagree = len(ag) >= 2 and not any(ag.values())
        streak = streak + 1 if both_disagree else 0
    banks = sorted(set(log["source"]))
    last = rows[-1] if rows else None
    suspect = streak >= SUSPECT_WEEKS
    if last is None:
        text = "sign check: no week yet"
    elif suspect:
        text = f"SUSPECT: raw RBSA sign disagrees with {' and '.join(banks)} for {streak} weeks"
    else:
        parts = [f"{'agrees with' if ok else 'disagrees with'} {src}" for src, ok in last["agrees"].items()]
        missing = [b for b in ("Goldman", "Nomura") if b not in last["agrees"]]
        text = "sign check: " + ", ".join(parts) + (f"; {', '.join(missing)} not logged" if missing else "")
    return {"status": "suspect" if suspect else "ok", "suspect": suspect, "streak_weeks": streak,
            "banks": banks, "weeks": rows[-8:], "text": text}

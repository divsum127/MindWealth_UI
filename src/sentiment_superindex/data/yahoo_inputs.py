"""Yahoo-derived SSI inputs.

All four derived series below combine two or more Yahoo legs. They read through
``yahoo_cache.cached_yahoo_close`` rather than calling ``fetch_yahoo_close`` directly, because
the join is where a partial Yahoo response used to become a missing SSI input: an inner join
against a truncated leg silently shortens the result to the shorter leg's index, and anything
past the staleness cap is then dropped from scoring entirely.

Concretely (audit 2026-08-18): ^VIX returned through the current day while ^VIX3M stopped at
2026-07-17, so ``vix_ratio`` -- computed as an inner join of the two -- had no value newer than
2026-07-17 and was dropped as expired, taking a Layer 2 gate with it. Reading both legs from
cache first means the older leg is carried forward from disk and the ratio survives.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Lasso
from sklearn.preprocessing import StandardScaler

from src.sentiment_superindex.data.yahoo_cache import cached_yahoo_close


def fetch_close(ticker: str, start: str = "2010-01-01") -> pd.Series:
    return cached_yahoo_close(ticker, start=start)


def hyg_lqd_ratio(start: str = "2010-01-01") -> pd.Series:
    hyg = cached_yahoo_close("HYG", start=start)
    lqd = cached_yahoo_close("LQD", start=start)
    df = pd.DataFrame({"hyg": hyg, "lqd": lqd}).dropna()
    return (df["hyg"] / df["lqd"]).rename("hyg_lqd")


# Four weeks on a trading-day index. The gross/net flag and Test 8 both used pct_change(28),
# which on this trading-day series is 28 sessions (~5.6 weeks) -- a calendar-day count applied to
# a trading-day index -- while every label said "4-week" (found 2026-10-13, Rohit 9 Oct item 6).
HYG_LQD_4W_SESSIONS = 20


def hyg_lqd_4w_change_pct(start: str = "2010-01-01") -> pd.Series:
    """HYG/LQD ratio % change over 4 weeks (20 trading sessions)."""
    return (hyg_lqd_ratio(start).pct_change(HYG_LQD_4W_SESSIONS) * 100).rename("hyg_lqd_4w_pct")


def vix_ratio_series(start: str = "2007-01-01") -> pd.Series:
    """VIX term structure as VXTS = VIX3M / VIX, the same calculation as Macro variable #7.

    Ratio < 1 → backwardation (near-term vol elevated) — stress territory.
    Ratio > 1 → contango (normal calm market).

    Was the reciprocal (VIX / VIX3M) until 2026-12-02. Rohit, 2 Dec 2026: "lets only use vix 3 m /
    vix on the frontend everywhere so we know if its below 1 it's backwardation". The series key
    stays ``vix_ratio`` because it is a stored column and an API field; only its value changed.
    """
    vix = cached_yahoo_close("^VIX", start=start)
    vix3m = cached_yahoo_close("^VIX3M", start=start)
    df = pd.DataFrame({"vix": vix, "vix3m": vix3m}).dropna()
    return (df["vix3m"] / df["vix"]).rename("vix_ratio")


def dbmf_beta_vs_spy(window: int = 21, start: str = "2015-01-01") -> pd.Series:
    """Legacy two-leg beta retained for Test 7 research; not an SSI production input."""
    dbmf = cached_yahoo_close("DBMF", start=start)
    spy = cached_yahoo_close("SPY", start=start)
    dbmf_ret = dbmf.pct_change()
    spy_ret = spy.pct_change()
    aligned = pd.DataFrame({"dbmf": dbmf_ret, "spy": spy_ret}).dropna()
    cov = aligned["dbmf"].rolling(window).cov(aligned["spy"])
    var = aligned["spy"].rolling(window).var()
    beta = cov / var.replace(0, np.nan)
    return beta.rename("dbmf_beta")


RBSA_FACTORS = ("SPY", "GC=F", "CL=F", "TLT")


def _rolling_rbsa_spy_coefficient(
    returns: pd.DataFrame,
    *,
    window: int = 21,
    alpha: float = 0.0001,
) -> pd.Series:
    """Point-in-time SPY coefficient from the specified rolling RBSA Lasso.

    The factor columns are standardized inside each window; DBMF returns are deliberately not
    standardized, matching Rohit's original ``fetch_rbsa_cta()`` implementation.  A value dated
    ``t`` uses the 21 completed observations ending at ``t-1`` exactly as that source function
    did, so the output never trains on the observation it is stamped with.
    """
    required = [*RBSA_FACTORS, "DBMF"]
    clean = returns.loc[:, required].dropna()
    if len(clean) <= window:
        return pd.Series(dtype=float, name="rbsa_cta")

    coefficients: list[float] = []
    dates: list[pd.Timestamp] = []
    scaler = StandardScaler()
    model = Lasso(alpha=alpha, max_iter=10_000)
    for end in range(window, len(clean)):
        frame = clean.iloc[end - window : end]
        x_scaled = scaler.fit_transform(frame.loc[:, RBSA_FACTORS].to_numpy(dtype=float))
        model.fit(x_scaled, frame["DBMF"].to_numpy(dtype=float))
        coefficients.append(float(model.coef_[0]))
        dates.append(pd.Timestamp(clean.index[end]))
    return pd.Series(coefficients, index=pd.DatetimeIndex(dates), name="rbsa_cta")


def rbsa_cta_equity_exposure(
    window: int = 21,
    start: str = "2015-01-01",
    *,
    alpha: float = 0.0001,
    normalization_days: int = 756,
) -> pd.Series:
    """Normalized CTA equity exposure inferred from DBMF returns.

    This restores the method in the May 2026 SSI source specification: a rolling 21-day Lasso
    of DBMF daily returns on standardized SPY, gold, oil and bond returns, with the SPY
    coefficient retained.  The coefficient is divided by its trailing three-trading-year
    maximum absolute value, keeping the promised -1..+1 scale without using future data during
    historical rebuilds.

    Negative means estimated CTA short-equity exposure.  It stays negative here; the scorer's
    current convention is negative = oversold/contrarian long, so there is no sign flip.
    """
    closes = {
        ticker: cached_yahoo_close(ticker, start=start)
        for ticker in (*RBSA_FACTORS, "DBMF")
    }
    prices = pd.DataFrame(closes).dropna()
    returns = prices.pct_change(fill_method=None).dropna()
    coefficients = _rolling_rbsa_spy_coefficient(returns, window=window, alpha=alpha)
    if coefficients.empty:
        return coefficients
    max_abs = coefficients.abs().rolling(normalization_days, min_periods=1).max()
    normalized = coefficients.div(max_abs.replace(0, np.nan)).clip(-1.0, 1.0)
    normalized.name = "rbsa_cta"
    return normalized

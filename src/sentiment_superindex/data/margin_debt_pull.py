"""FINRA / Fed margin debt — DISABLED pending a real source. See ``fetch_margin_debt``."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config_paths import SSI_DATA_DIR
from src.macro_intelligence.data.fred_pull import fetch_fred_series
from src.sentiment_superindex.data.scraper_utils import load_cached_series, merge_series, save_cached_series
from src.sentiment_superindex.data.pull_guard import log_pull_empty, log_pull_failure

CACHE_CSV = SSI_DATA_DIR / "margin_debt.csv"
# QUARANTINED 2026-09-03. Both ids in the previous list were wrong:
#
#   BOGZFL224066003Q -- 404s on FRED (dead id), with or without an API key. It failed on every
#     single run and the failure was swallowed by the loop, so the fallback below always won.
#   MDSP             -- resolves, and is *not margin debt*. It is "Mortgage Debt Service Payments
#     as a Percent of Disposable Personal Income": a quarterly household mortgage ratio, nothing
#     to do with broker debit balances. It was being returned under the name ``margin_debt``.
#
# Consequence: Test 21's ``margin_debt`` row (``21_staleness_decay_*.json``, n_obs=328, 8w
# R^2=0.2271, p=0.0001) was computed on mortgage debt service and does not describe margin debt.
# That row is void, not a finding.
#
# Margin debt is not scored anywhere in the SSI -- it is pulled by ``pull_all`` and consumed only
# by the staleness decay study -- so returning nothing costs no live score. Picking a substitute
# series is a data-source decision, not a code fix: FINRA publishes the monthly margin statistics
# on finra.org, and the Z.1 broker-dealer lines on FRED are quarterly and measure something else
# again. Do not wire one in by guessing which id looks close.
FRED_SERIES_IDS: tuple[str, ...] = ()


def fetch_margin_debt() -> pd.Series:
    """Margin / debit balances. Returns an **empty series** until a real source is agreed.

    ``FRED_SERIES_IDS`` is deliberately empty -- see the comment there for why both previous ids
    were wrong. The cached CSV is not read either: it holds the mislabelled MDSP values, so
    serving it would keep the same wrong numbers flowing under the right name.
    """
    cached = pd.Series(dtype=float)
    live = _fetch_fred_margin_debt()
    merged = merge_series(cached, live)
    if not merged.empty:
        save_cached_series(merged, CACHE_CSV, value_col="margin_debt")
    merged.name = "margin_debt"
    if live.attrs.get("fred_series"):
        merged.attrs["fred_series"] = live.attrs["fred_series"]
    return merged.astype(float)


def _fetch_fred_margin_debt() -> pd.Series:
    if not FRED_SERIES_IDS:
        log_pull_empty(
            "ssi_margin_debt",
            note="no margin-debt source configured (both previous FRED ids were wrong -- see module comment)",
        )
        return pd.Series(dtype=float, name="margin_debt")
    for series_id in FRED_SERIES_IDS:
        try:
            s = fetch_fred_series(series_id, "1997-01-01")
            if s.empty:
                continue
            s.name = "margin_debt"
            s.attrs["fred_series"] = series_id
            return s.astype(float)
        except Exception as exc:
            log_pull_failure("ssi_margin_debt", exc, note=f"FRED series {series_id}")
            continue
    log_pull_empty("ssi_margin_debt", note="no FRED margin-debt series returned data")
    return pd.Series(dtype=float, name="margin_debt")

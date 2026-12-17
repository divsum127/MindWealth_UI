"""SSI Layer 3 CFTC FM/RM and gross-net divergence."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.macro_intelligence.data.cftc_pull import (
    fetch_cftc_net_oi,
    persist_cftc_snapshot,
)
from src.sentiment_superindex.data.cftc_patterns import evaluate_cftc_positioning
from src.sentiment_superindex.data.gross_net_flag import evaluate_gross_net_divergence


def _rolling_percentile_rank(series: pd.Series, window: int = 156) -> pd.Series:
    """True trailing percentile rank, requiring the full three-year COT window."""
    return series.rolling(window, min_periods=window).apply(
        lambda values: float((values <= values[-1]).sum() / len(values) * 100),
        raw=True,
    )


def rm_fm_divergence_series(window: int = 156) -> pd.Series:
    """Real-Money percentile minus Fast-Money percentile (May 2026 SSI spec).

    Each is the 156-week (3-year) rank of net / open interest, the same measure the CFTC card and
    Macro show (Rohit 17 Dec 3d: "On the screen's own numbers I get 28 - 96 = -68 (3-year
    net/OI)"). It ranked raw net contracts until 2026-12-17, which gave -48.7 on 8 Dec.
    """
    fm = fetch_cftc_net_oi()
    rm = fetch_cftc_net_oi(asset_manager=True)
    if fm.empty or rm.empty:
        return pd.Series(dtype=float, name="rm_fm_div")
    aligned = pd.concat({"fm": fm, "rm": rm}, axis=1).dropna().sort_index()
    fm_pct = _rolling_percentile_rank(aligned["fm"], window)
    rm_pct = _rolling_percentile_rank(aligned["rm"], window)
    divergence = (rm_pct - fm_pct).dropna()
    divergence.name = "rm_fm_div"
    return divergence.astype(float)


def cftc_layer3_snapshot(as_of: str) -> dict[str, Any]:
    snap = persist_cftc_snapshot(as_of)
    if not snap:
        return {}
    ts = pd.Timestamp(as_of)
    # Released reports only: the divergence used to read the latest report DATE, so the 16 Dec row
    # carried the 14 Dec positions (due 18 Dec) while every scored input used 8 Dec.
    from src.macro_intelligence.data.cot_release import public_as_of

    public = public_as_of(rm_fm_divergence_series(), ts)
    divergence_value = float(public.iloc[-1]) if public is not None and not public.empty else None
    out = evaluate_cftc_positioning(
        snap.fm_pctile,
        snap.rm_pctile,
        as_of,
        fm_net=snap.fm_net,
        rm_net=snap.rm_net,
    )
    out["rm_fm_divergence"] = divergence_value
    out.update(evaluate_gross_net_divergence(as_of))
    return out

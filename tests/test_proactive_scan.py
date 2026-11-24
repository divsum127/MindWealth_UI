"""W40 Runic proactive scan (Rohit WhatsApp 15 Nov 2026): episode logic, prefilter, scoring, cadence."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.macro_intelligence.engine import proactive_scan as ps


def _bdays(n: int, end: str = "2026-11-20") -> pd.DatetimeIndex:
    return pd.bdate_range(end=end, periods=n)


def test_episodes_cooldown_counts_first_trigger_only():
    x = pd.Series([0.0] * 300, index=_bdays(300))
    x.iloc[[10, 11, 12, 50, 200]] = -0.2  # 10-12 and 50 are one episode (gap < 63), 200 is a new one
    assert ps.episodes(x, -0.1, "low") == [10, 200]


def test_low_side_threshold_inclusive_and_high_side():
    x = pd.Series(np.linspace(-1, 1, 400), index=_bdays(400))
    assert ps.episodes(x, -1.0, "low") == [0]
    assert ps.episodes(x, 1.0, "high") == [399]


def test_prefilter_flags_worst_in_history_and_skips_common_highs():
    rng = np.random.default_rng(0)
    idx = _bdays(12 * 252)
    s = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx)))), index=idx)
    s.iloc[-5:] = s.iloc[-6] * np.array([0.9, 0.8, 0.7, 0.62, 0.55])  # crash at the end
    flags = ps.prefilter("TEST", s, False, idx[-1])
    feats = {f["feature"]: f for f in flags}
    assert "ret5" in feats and feats["ret5"]["side"] == "low"
    assert feats["ret5"]["since"] is None  # most extreme in its history
    assert all(not (f["feature"] == "off_hi252" and f["side"] == "high") for f in flags)


def test_ratio_has_no_ath_drawdown_feature():
    s = pd.Series(np.linspace(1, 2, 600), index=_bdays(600))
    assert "dd_ath" not in ps.features(s, is_ratio=True)
    assert "dd_ath" in ps.features(s)


def test_low_n_is_kept_with_penalty_and_single_era_penalised():
    stats = {"1M": {"t": 3.0, "n": 4, "hit": 1.0}, "3M": {"t": None, "n": 4, "hit": None},
             "6M": {"t": None, "n": 4, "hit": None}}
    low_n = ps.score_finding(stats, 20, eras=4)
    assert low_n is not None  # Rohit 7 Nov: <8 episodes never fails
    stats8 = {h: {**v, "n": 8} for h, v in stats.items()}
    assert ps.score_finding(stats8, 20, eras=4)[0] > low_n[0]
    assert ps.score_finding(stats8, 20, eras=2)[0] < ps.score_finding(stats8, 20, eras=4)[0]
    two = {h: {**v, "n": 2} for h, v in stats.items()}
    assert ps.score_finding(two, 20, eras=4) is None


def test_describe_text():
    assert ps._describe("XLK/SPY", "x", "ret21", -0.145, False) == \
        "Technology fell 14.5% relative to S&P 500 over 21 trading days"
    assert ps._describe("GLD", "Gold", "off_hi252", -0.3, False) == "Gold is 30.0% below its 1-year high"


def _card(key: str, members: list[str], rank: int) -> dict:
    return {"rank": rank, "theme_key": key, "series": members[0], "feature": "ret21", "theme_members": members,
            "score": 0.5, "headline": f"h {key}"}


@pytest.fixture()
def temp_db(monkeypatch):
    with tempfile.TemporaryDirectory() as d:
        db = Path(d) / "runic.db"
        monkeypatch.setenv("MACRO_INTEL_DB", str(db))
        from src.macro_intelligence.db.connection import init_db

        init_db(db)
        yield db


def test_cadence_once_per_theme_and_two_per_week(temp_db):
    r1 = {"as_of": "2026-11-02", "data_date": "2026-11-02",
          "findings": [_card("A", ["SMH/XLP", "XLK/SPY"], 1), _card("B", ["GLD"], 2), _card("C", ["INDA/SPY"], 3)]}
    ps.persist(r1)
    assert [c["published"] for c in r1["findings"]] == [True, True, False]
    assert r1["findings"][2]["published_status"].startswith("QUEUED")
    # next week: theme A again under another head (shares XLK/SPY) -> SEEN; C now publishes
    r2 = {"as_of": "2026-11-10", "data_date": "2026-11-10",
          "findings": [_card("A2", ["SPY/XLK", "XLK/SPY"], 1), _card("C", ["INDA/SPY"], 2)]}
    ps.persist(r2)
    assert r2["findings"][0]["published"] is False and "SEEN" in r2["findings"][0]["published_status"]
    assert r2["findings"][1]["published"] is True
    # rerun of the same day is idempotent
    ps.persist({**r2, "findings": [dict(c) for c in r2["findings"]]})
    out = ps.latest_findings()
    assert out["run_date"] == "2026-11-10" and len(out["findings"]) == 2
    assert {h["series"] for h in out["published_history"]} >= {"SMH/XLP", "GLD", "INDA/SPY"}
    # after 28 days theme A may publish again
    r3 = {"as_of": "2026-12-05", "data_date": "2026-12-05", "findings": [_card("A3", ["XLK/SPY"], 1)]}
    ps.persist(r3)
    assert r3["findings"][0]["published"] is True

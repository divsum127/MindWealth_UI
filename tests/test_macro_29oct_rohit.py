"""Rohit 29 Oct macro decisions: WTI spot, CFTC net/OI ranks, A+ flag, incident table, CPI source."""

from __future__ import annotations

import json
import sqlite3

import pandas as pd
import pytest

from src.macro_intelligence.data import fred_pull, pull_all


def test_wti_spot_drops_negative_prints_and_names_source(monkeypatch):
    idx = pd.date_range("2020-01-01", periods=200, freq="D")
    spot = pd.Series(50.0, index=idx)
    spot.iloc[100] = -36.98
    monkeypatch.setattr(fred_pull, "fetch_fred_series", lambda *_a, **_k: spot)
    s, source = fred_pull.fetch_wti_spot("2020-01-01", as_of=str(idx[-1].date()))
    assert source == fred_pull.WTI_SPOT_SOURCE
    assert (s > 0).all() and len(s) == 199


def test_wti_falls_back_to_futures_when_spot_is_stale(monkeypatch):
    idx = pd.date_range("2020-01-01", periods=200, freq="D")
    monkeypatch.setattr(fred_pull, "fetch_fred_series", lambda *_a, **_k: pd.Series(50.0, index=idx))
    import src.macro_intelligence.data.yahoo_pull as yp

    monkeypatch.setattr(yp, "fetch_yahoo_close", lambda *_a, **_k: pd.Series([1.0], index=idx[-1:]))
    _, source = fred_pull.fetch_wti_spot("2020-01-01", as_of="2021-06-01")
    assert source == fred_pull.WTI_FUTURES_SOURCE


def test_cftc_net_oi_rank_decides_and_full_history_is_context():
    idx = pd.date_range("2006-06-16", periods=400, freq="W-FRI")
    # Ratio drifts down for years, so full history ranks today far lower than the 3y window.
    ratio = pd.Series([0.2 - i * 0.001 for i in range(400)], index=idx)
    ratio.iloc[-1] = ratio.iloc[-160:].median()
    var_cfg = {"id": "CFTC", "pctile_window": "rolling_3y", "pctile_start": "2006-06-13"}
    meta, pct, _ = pull_all._cftc_net_oi_meta(ratio, var_cfg, idx[-1], None, raw_pct=99.0)
    assert meta["pctile_series"] == "leveraged_money_net_over_open_interest"
    assert pct == meta["net_oi_pctile_3y"]
    assert 40 <= pct <= 60
    assert meta["net_oi_pctile_full"] < pct
    assert meta["raw_net_pctile_3y"] == 99.0


def test_cftc_net_oi_missing_keeps_raw_rank():
    meta, pct, regime = pull_all._cftc_net_oi_meta(pd.Series(dtype=float), {}, pd.Timestamp("2026-11-04"), None, raw_pct=27.0)
    assert pct is None and regime is None
    assert meta == {"pctile_series": "leveraged_money_net", "raw_net_pctile_3y": 27.0}


@pytest.fixture()
def runic_db(tmp_path, monkeypatch):
    db = tmp_path / "runic.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        """
        CREATE TABLE daily_readings (date TEXT, var_id TEXT, raw_value REAL, pctile_rank_3yr REAL,
            signal_tier TEXT, direction TEXT, meta_json TEXT, unconditional_pctile REAL, regime_pctile REAL,
            PRIMARY KEY (date, var_id));
        CREATE TABLE pending_releases (release_id INTEGER PRIMARY KEY AUTOINCREMENT, release_type TEXT,
            release_date TEXT, actual REAL, consensus REAL, surprise_pp REAL, source TEXT, applied INTEGER,
            UNIQUE(release_type, release_date));
        """
    )
    conn.commit()
    conn.close()

    from contextlib import contextmanager

    @contextmanager
    def _conn():
        c = sqlite3.connect(db)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()

    import src.macro_intelligence.engine.early_warning as ew

    monkeypatch.setattr(ew, "get_connection", _conn)
    return db, _conn


def _put(db, rows):
    conn = sqlite3.connect(db)
    conn.executemany("INSERT INTO daily_readings (date, var_id, raw_value) VALUES (?, ?, ?)", rows)
    conn.commit()
    conn.close()


def test_a_plus_flag_only_and_episode_start(runic_db, monkeypatch):
    db, _ = runic_db
    import src.macro_intelligence.engine.early_warning as ew

    dates = ["2026-10-14", "2026-10-15", "2026-10-29", "2026-11-04"]
    _put(db, [(d, "GSR", 10.0) for d in dates])
    hy = {"2026-10-14": 20.0, "2026-10-15": 40.0, "2026-10-29": 2.0, "2026-11-04": 31.0}
    monkeypatch.setattr(ew, "_hy_4wk_change_bps", lambda d, *_a: hy[d])
    out = ew.a_plus_status("2026-11-04")
    assert out["is_active"] and out["publication_status"] == "FLAG ONLY"
    assert out["affects_dominant"] is False
    # 29 Oct dipped, but within 4 weeks of 15 Oct, so the episode still starts 15 Oct.
    assert out["active_since"] == "2026-10-15"


def test_a_plus_inactive_when_one_leg_fails(runic_db, monkeypatch):
    db, _ = runic_db
    import src.macro_intelligence.engine.early_warning as ew

    _put(db, [("2026-11-04", "GSR", 7.9)])
    monkeypatch.setattr(ew, "_hy_4wk_change_bps", lambda d, *_a: 50.0)
    out = ew.a_plus_status("2026-11-04")
    assert out["status"] == "INACTIVE" and out["active_since"] is None and out["legs_met"] == 1


def test_cpi_consensus_source_history_groups_by_source(runic_db):
    db, conn_factory = runic_db
    conn = sqlite3.connect(db)
    conn.executemany(
        "INSERT INTO pending_releases (release_type, release_date, actual, consensus, source) VALUES ('CPI', ?, ?, ?, ?)",
        [
            ("2024-01-10", 0.2, 0.3, "manual"),
            ("2026-04-10", 0.9, 0.3, "tradingeconomics.com"),
            ("2026-10-14", 0.6, 0.6, "tradingeconomics.com"),
            ("2026-11-10", None, 0.2, "tradingeconomics.com"),
        ],
    )
    conn.commit()
    conn.close()
    from api.services.macro_service import _cpi_consensus_source_history

    with conn_factory() as c:
        hist = _cpi_consensus_source_history(c)
    assert [h["label"] for h in hist] == ["manual entry", "Trading Economics"]
    assert hist[1] == {"source": "tradingeconomics.com", "label": "Trading Economics",
                       "first": "2026-04-10", "last": "2026-10-14", "n": 2}


def test_incident_table_only_for_insufficient_history(monkeypatch):
    import api.services.macro_service as ms
    import src.macro_intelligence.engine.analogs as an

    monkeypatch.setattr(an, "analog_table", lambda *a, **k: {
        "rows": [{"date": "2020-05-01", "spx_1m": 4.0, "spx_3m": 10.0, "spx_6m": None}], "rule": "r"})
    assert ms._incident_table("B", {"status": "PROVISIONAL"}, "2026-11-04") is None
    out = ms._incident_table("B", {"status": "INSUFFICIENT HISTORY", "minimum_n": 5}, "2026-11-04")
    assert out["n"] == 1 and "no hit rate claimed" in out["label"]
    assert out["rows"][0]["what_happened"] == "SPX 1M +4.0%, 3M +10.0%"

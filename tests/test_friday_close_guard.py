"""Rohit 11 Dec 2026 point 15: mid-session prices must never be stored as the close."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from src.macro_intelligence.data import yahoo_pull as yp
from src.macro_intelligence.jobs import friday_pull as fp

ET = ZoneInfo("America/New_York")


def test_session_settled_boundaries():
    assert not yp.session_settled("2026-12-18", datetime(2026, 12, 18, 12, 30, tzinfo=ET))
    assert yp.session_settled("2026-12-18", datetime(2026, 12, 18, 17, 15, tzinfo=ET))
    assert yp.session_settled("2026-11-27", datetime(2026, 11, 27, 13, 25, tzinfo=ET))  # early close
    assert yp.session_settled("2026-12-11", datetime(2026, 12, 14, 9, 0, tzinfo=ET))
    assert not yp.session_settled("2026-12-19", datetime(2026, 12, 18, 23, 0, tzinfo=ET))


def test_futures_bar_waits_for_the_17_00_break():
    s = pd.Series([1.0, 2.0], index=pd.to_datetime(["2026-12-11", "2026-12-14"]))
    at_nightly = datetime(2026, 12, 14, 16, 30, tzinfo=ET)
    assert len(yp.drop_unfinished_bar(s, at_nightly)) == 2
    assert len(yp.drop_unfinished_bar(s, at_nightly, round_the_clock=True)) == 1
    assert len(yp.drop_unfinished_bar(s, datetime(2026, 12, 14, 17, 25, tzinfo=ET), round_the_clock=True)) == 2


def test_friday_job_before_the_close_writes_nothing(monkeypatch):
    def boom(*_a, **_k):
        raise AssertionError("must not touch data or the db before the close")

    for name in ("init_db", "pull_all_series", "detect_all_combos", "replace_detector_fires"):
        monkeypatch.setattr(fp, name, boom)
    out = fp.run_friday_pull("2026-12-18", now=datetime(2026, 12, 18, 12, 30, tzinfo=ET))
    assert out["status"] == "SKIPPED_SESSION_NOT_SETTLED"


def test_rerun_replaces_the_dates_rows_and_keeps_seeded_analogs(tmp_path, monkeypatch):
    monkeypatch.setenv("MACRO_INTEL_DB", str(tmp_path / "r.db"))
    from src.macro_intelligence.config import db_path
    from src.macro_intelligence.db.connection import init_db
    from src.macro_intelligence.engine.combo_detector import replace_detector_fires

    if str(db_path()) != str(tmp_path / "r.db"):
        pytest.skip("db path is fixed at import time here")
    init_db()
    with sqlite3.connect(tmp_path / "r.db") as c:
        c.execute("INSERT INTO combo_fires (date, runic_combo, macro_regime) VALUES ('2026-12-11','B','{}')")
        c.execute("INSERT INTO combo_fires (date, runic_combo, macro_regime) VALUES ('2026-12-11','C','{\"t\":\"documented_analog\"}')")
    assert replace_detector_fires("2026-12-11") == 1
    with sqlite3.connect(tmp_path / "r.db") as c:
        assert [r[0] for r in c.execute("SELECT runic_combo FROM combo_fires")] == ["C"]

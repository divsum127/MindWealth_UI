"""Rohit 17 Dec 2026 items 7 and 8: USD as the 13th Macro variable, three dates on every row."""

from __future__ import annotations

import sqlite3
from datetime import date

import pandas as pd
import pytest

from src.macro_intelligence.config import load_config
from src.macro_intelligence.data import release_dates as rd
from src.macro_intelligence.engine.percentiles import evaluate_variable_tier, tier_basis
from src.macro_intelligence.output.tier_alerts import tier_alert_events


def _usd_cfg() -> dict:
    return next(v for v in load_config()["variables"] if v["id"] == "USD")


def test_usd_in_config_display_only():
    cfg = _usd_cfg()
    assert cfg["ticker"] == "DTWEXBGS"
    assert cfg["pctile_window"] == "full"
    assert cfg["combos"] == []
    assert cfg["tier_alert_email"] is False
    from src.macro_intelligence.engine.combo_detector import VAR_IDS

    assert "USD" not in VAR_IDS  # not part of any combo for now


@pytest.mark.parametrize(
    "pct, tier, direction",
    [
        (3.0, "EXTREME", "DOWN"),
        (5.0, "EXTREME", "DOWN"),
        (10.0, "RARE", "DOWN"),
        (15.0, "RARE", "DOWN"),
        (16.0, "NORMAL", None),
        (84.0, "NORMAL", None),
        (85.0, "RARE", "UP"),
        (94.9, "RARE", "UP"),
        (95.0, "EXTREME", "UP"),
    ],
)
def test_usd_bands(pct, tier, direction):
    t, d = evaluate_variable_tier("USD", _usd_cfg(), 120.0, pct)
    assert (t.value, d) == (tier, direction)


def test_usd_tier_basis_says_display_only():
    assert "display only" in tier_basis("USD", _usd_cfg())


def test_usd_never_emails_a_tier_alert():
    flags = [
        {"variable": "USD", "tier": "EXTREME"},
        {"variable": "VIX", "tier": "RARE"},
    ]
    events = tier_alert_events(flags, {})
    assert [e["variable"] for e in events] == ["VIX"]


def test_usd_four_week_change_meta():
    from src.macro_intelligence.data.pull_all import _pct_change_meta

    idx = pd.date_range("2026-11-01", "2026-12-11", freq="B")
    s = pd.Series(range(len(idx)), index=idx, dtype=float) + 100.0
    meta = _pct_change_meta(s, 28)
    assert meta["change_4wk_from_date"] == "2026-11-13"
    base = float(s.loc["2026-11-13"])
    assert meta["change_4wk_pct"] == pytest.approx((float(s.iloc[-1]) / base - 1) * 100, abs=1e-3)


def _conn(rows: list[tuple[str, str, float, str]]) -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE daily_readings (date TEXT, var_id TEXT, raw_value REAL, meta_json TEXT)")
    c.executemany("INSERT INTO daily_readings VALUES (?, ?, ?, ?)", rows)
    return c


@pytest.fixture(autouse=True)
def _no_release_cache(monkeypatch):
    # Never read the live FRED cache or the network from a unit test.
    monkeypatch.setattr(rd, "first_release", lambda sid, obs, allow_fetch=False: None)


def test_exact_first_release_wins(monkeypatch):
    monkeypatch.setattr(rd, "first_release", lambda sid, obs, allow_fetch=False: date(2026, 12, 10))
    conn = _conn([("2026-12-11", "WALCL", 0.1, '{"source_date": "2026-12-11"}')])
    out = rd.row_dates({"variable": "WALCL", "current": 0.1, "source_date": "2026-12-11"}, "2026-12-16", conn)
    # WALCL is stored on Fridays (W-FRI resample); FRED dates the level Wednesday.
    assert out["observed"] == "2026-12-09"
    assert out["released"] == "2026-12-10" and out["release_gap_days"] == 1
    assert out["picked_up"] == "2026-12-11" and out["pickup_gap_days"] == 1
    assert "Wednesday" in out["note"]


def test_fred_row_uses_vintage_date_and_first_pickup(monkeypatch):
    monkeypatch.setattr(rd, "vintage_dates", lambda sid, allow_fetch=False: [date(2026, 12, 7), date(2026, 12, 14)])
    conn = _conn([
        ("2026-12-15", "USD", 125.16, '{"source_date": "2026-12-11"}'),
        ("2026-12-16", "USD", 125.16, '{"source_date": "2026-12-11"}'),
    ])
    row = {"variable": "USD", "current": 125.16, "source_date": "2026-12-11"}
    out = rd.row_dates(row, "2026-12-16", conn)
    assert out["observed"] == "2026-12-11"
    assert out["released"] == "2026-12-14" and out["release_gap_days"] == 3
    assert out["picked_up"] == "2026-12-15" and out["pickup_gap_days"] == 1
    assert out["display"] == "Data for 11 Dec · published 14 Dec (+3d) · picked up 15 Dec (+1d)"


def test_fred_row_falls_back_to_schedule_when_no_vintages(monkeypatch):
    monkeypatch.setattr(rd, "vintage_dates", lambda sid, allow_fetch=False: [])
    conn = _conn([("2026-12-16", "NFCI", -0.5, '{"source_date": "2026-12-11"}')])
    out = rd.row_dates({"variable": "NFCI", "current": -0.5, "source_date": "2026-12-11"}, "2026-12-16", conn)
    assert out["released"] == "2026-12-16"  # Friday's NFCI is published the next Wednesday
    assert "estimated" in out["release_basis_text"] and out["release_basis"] == "source_calendar"


def test_market_close_row_released_same_day():
    conn = _conn([("2026-12-16", "VIX", 24.7, '{"source_date": "2026-12-16"}')])
    out = rd.row_dates({"variable": "VIX", "current": 24.7, "source_date": "2026-12-16"}, "2026-12-16", conn)
    assert out["released"] == "2026-12-16" and out["release_gap_days"] == 0
    assert out["pickup_gap_days"] == 0


def test_cftc_row_uses_cot_release(monkeypatch):
    conn = _conn([("2026-12-12", "CFTC", -212746, '{"source_date": "2026-12-08"}')])
    row = {
        "variable": "CFTC", "current": -212746, "source_date": "2026-12-08",
        "cot_schedule": {"position_date": "2026-12-08", "release_date": "2026-12-11"},
    }
    out = rd.row_dates(row, "2026-12-16", conn)
    assert (out["observed"], out["released"], out["picked_up"]) == ("2026-12-08", "2026-12-11", "2026-12-12")
    assert (out["release_gap_days"], out["pickup_gap_days"]) == (3, 1)


def test_cpi_row_reference_month_and_hand_entry():
    conn = _conn([("2026-12-10", "CPI", 0.0, "{}"), ("2026-12-11", "CPI", 0.0, "{}")])
    out = rd.row_dates(
        {"variable": "CPI", "current": 0.0}, "2026-12-16", conn,
        cpi_print={"release_date": "2026-12-10", "consensus_source": "manual"},
    )
    assert out["observed"] == "2026-11-30" and out["observed_label"] == "Nov 2026 CPI"
    assert out["released"] == "2026-12-10" and out["picked_up"] == "2026-12-10"
    assert out["entered_by_hand"] is True and "entered by hand" in out["display"]


def test_cape_has_no_publish_date():
    conn = _conn([("2026-11-24", "CAPE", 40.1, '{"source_date": "2026-11-23"}')])
    out = rd.row_dates({"variable": "CAPE", "current": 40.1, "source_date": "2026-11-23"}, "2026-12-16", conn)
    assert out["released"] is None
    assert "no date from source" in out["display"]
    assert out["release_basis"] == "unknown" and out["pickup_gap_days"] is None
    assert out["picked_up"] == "2026-11-24"

"""Rohit 11 Dec 2026, point 7: 15-minute intraday scan. Recorded 10 Dec bars plus synthetic sessions.
No network, no email, no runic.db read: daily readings and HY changes are injected."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from api.services import macro_intraday_scan as scan
from api.services.macro_intraday_store import open_store
from scripts import macro_intraday_scan as cli

ET = scan.ET
DATA = Path(__file__).parent / "data"
DAY = date(2026, 12, 10)


def _daily(day: date):
    """Nightly readings as stored for 9 Dec 2026."""
    rows = {"HY": (3.65, 95.5, "RARE", "UP"), "CFTC": (-232336.7, 92.3, "RARE", "UP"),
            "NFCI": (-0.422, 48.9, "NORMAL", None), "CAPE": (38.21, 97.7, "EXTREME", "UP")}
    return "2026-12-09", {k: {"var_id": k, "raw_value": v, "unconditional_pctile": p, "pctile_rank_3yr": p,
                              "signal_tier": t, "direction": d, "meta_json": "{}"} for k, (v, p, t, d) in rows.items()}


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    from src.macro_intelligence.engine import combo_legs

    monkeypatch.setenv("MACRO_INTRADAY_DB", str(tmp_path / "intraday.db"))
    monkeypatch.setenv("MACRO_INTRADAY_STATE", str(tmp_path / "state.json"))
    monkeypatch.delenv("MINDWEALTH_SKIP_EMAIL", raising=False)
    monkeypatch.delenv("MACRO_INTRADAY_ALERTS_ENABLED", raising=False)
    monkeypatch.setattr(scan, "load_daily_readings", _daily)
    monkeypatch.setattr(scan, "ssi_text", lambda session: "SSI 37th percentile of the last 5 years (9 Dec close)")
    monkeypatch.setattr(combo_legs, "_hy_4wk_change_bps", lambda *a, **k: 20.0)
    monkeypatch.setattr(combo_legs, "_hy_change_bps", lambda *a, **k: 83.0)
    monkeypatch.setattr(scan, "_send", lambda build: pytest.fail("a test tried to send a real email"))


@pytest.fixture(scope="module")
def closes():
    return pd.read_csv(DATA / "intraday_daily_closes_to_2026-12-10.csv", index_col="date", parse_dates=True)


@pytest.fixture(scope="module")
def recorded(closes):
    bars = pd.read_csv(DATA / "intraday_bars_2026-12-10.csv")
    frames = _daily_frames(closes)
    for key, part in bars.groupby("key"):
        idx = pd.to_datetime(part["bar_start"], utc=True).dt.tz_convert(ET)
        frames[f"{key}_5m"] = part[["Low", "High", "Close"]].set_index(pd.DatetimeIndex(idx))
    return frames


def _daily_frames(closes):
    return {f"{k}_daily": pd.DataFrame({"Close": closes[k].dropna()}).tz_localize(ET) for k in scan._SYMBOLS}


def _session(closes, vix, vix3m, spx=None, day=DAY):
    """Frames where slot i (09:45, 10:00 ...) sees vix[i] / vix3m[i] on all three of its bars."""
    frames = _daily_frames(closes[closes.index < pd.Timestamp(day)])
    idx = pd.date_range(f"{day} 09:30", periods=3 * len(vix), freq="5min", tz=ET)
    flat = {"vix": vix, "vix3m": vix3m, "spx": spx or [7000.0] * len(vix), "hyg": [76.0] * len(vix), "lqd": [103.0] * len(vix)}
    for k, vals in flat.items():
        frames[f"{k}_5m"] = pd.DataFrame({"Close": [float(v) for v in vals for _ in range(3)]}, index=idx)
    return frames


def _run(frames, slots, *, day=DAY, sender=None, **kw):
    sent = []

    def fake(build):
        from types import SimpleNamespace

        sent.append(build(SimpleNamespace(sender="a@x.invalid", recipients=("b@x.invalid",)), "http://x/macro"))
        return {"transport": "fake", "recipient_count": 1}

    start = datetime.combine(day, datetime.min.time(), tzinfo=ET) + timedelta(hours=9, minutes=45)
    res = [scan.run_scan(fetch=lambda: frames, now_et=start + timedelta(minutes=15 * i), sender=sender or fake, **kw)
           for i in range(slots)]
    return res, sent


# ── 10 Dec 2026, recorded ────────────────────────────────────────────────────

def test_10_dec_flashes_once_logs_legs_and_holds(recorded):
    with open_store(Path("/nonexistent/x.db"), scratch=True) as store:
        res = scan.replay_session(DAY, recorded, store)
        flashes = [r for r in res if r.get("message")]
        assert [r["slot"][11:16] for r in flashes] == ["13:00"]
        assert flashes[0]["message"]["subject"] == (
            "NEWS FLASH 13:00 ET · VIX 25.36 intraday (RARE HIGH) · SSI 37th percentile of the last 5 years (9 Dec close)")
        touched = store.legs_touched("2026-12-10")
        first = {(c, t["leg"]): (t["first_at"][11:16], t["first_value"]) for c, ts in touched.items() for t in ts}
        assert first[("B", "VIX")] == ("13:00", "25.360")
        assert first[("G2", "VXTS")] == ("10:10", "1.049")   # between two slots: still logged
        assert first[("G1", "VXTS")][1].startswith("0.99")
        assert res[-1]["close_lines"] == ["HELD: VIX flashed RARE HIGH at 13:00 ET (25.36), closed 26.23 (RARE HIGH)"]
        # "did VXTS go below 1.00?" is now answerable, and the close sits apart from the intraday value
        rng = store.session_range("VXTS", "2026-12-10")
        assert rng["low"] < 1.0 and rng["reading_type"] == "INTRADAY"
        assert rng["prior_close_date"] == "2026-12-09" and rng["prior_close"] == pytest.approx(1.0651, abs=1e-3)
        assert store.conn.execute("SELECT COUNT(*) FROM intraday_snapshots").fetchone()[0] == 27 * 5


def test_replay_never_sees_the_future(recorded):
    now = datetime(2026, 12, 10, 12, 0, tzinfo=ET)
    trimmed = scan.trim_frames(recorded, now)
    assert (trimmed["vix_5m"].index + scan.BAR).max() <= now
    assert trimmed["vix_daily"].index[-1].date() == date(2026, 12, 9)
    assert scan.trim_frames(recorded, now.replace(hour=16, minute=30))["vix_daily"].index[-1].date() == DAY


# ── storage: intraday never passes for a close ───────────────────────────────

def test_store_rejects_a_close_and_dry_run_writes_nothing(closes, tmp_path):
    frames = _session(closes, [26.0], [27.0])
    res, _ = _run(frames, 1, dry_run=True)
    assert res[0]["status"] == "dry_run" and "VIX 26.00" in res[0]["message"]["subject"]
    assert list(tmp_path.iterdir()) == []
    with open_store() as store, pytest.raises(sqlite3.IntegrityError):
        store.conn.execute("INSERT INTO intraday_snapshots (session_date, slot_at, var_id, reading_type, value, value_at, source) "
                           "VALUES ('2026-12-10','x','VIX','CLOSE',1,'x','SCAN')")


def test_backfill_fills_gaps_but_never_replaces_a_live_row(recorded):
    with open_store(Path("/nonexistent/x.db"), scratch=True) as store:
        scan.run_scan(dry_run=True, fetch=lambda: recorded, now_et=datetime(2026, 12, 10, 13, 0, tzinfo=ET), store=store)
        done = scan.backfill_snapshots(store, recorded, datetime(2026, 12, 11, 8, 0, tzinfo=ET))
        assert done == {"2026-12-10": 27 * 5 - 5}
        by_source = dict(store.conn.execute("SELECT source, COUNT(*) FROM intraday_snapshots GROUP BY source").fetchall())
        assert by_source == {"SCAN": 5, "BACKFILL_5M": 130}
        assert store.events("2026-12-10", told_only=True)[0]["text"].startswith("VIX 25.36")


# ── flash rules ──────────────────────────────────────────────────────────────

def test_repeat_held_for_60_minutes_then_told(closes):
    #        9:45 10:00 10:15 10:30 10:45 11:00
    vix = [26.0, 24.0, 26.0, 26.0, 26.0, 26.0]
    res, sent = _run(_session(closes, vix, [28.0] * 6), 6)
    assert [r["status"] for r in res] == ["sent", "sent", "no_new_event", "no_new_event", "sent", "no_new_event"]
    assert res[1]["events"] == ["VIX 24.00 intraday, back from RARE HIGH to NORMAL"]
    assert res[2]["held_back"] == ["VIX 26.00 intraday (RARE HIGH)"]
    assert len(sent) == 3


def test_escalation_is_never_held(closes):
    res, sent = _run(_session(closes, [26.0, 40.0, 26.5], [28.0, 37.0, 28.0]), 3)
    assert [r["status"] for r in res] == ["sent"] * 3
    assert "VIX 40.00 intraday (EXTREME HIGH)" in sent[1]["Subject"]
    assert "VIX3M ÷ VIX 0.925 intraday (RARE INVERTED)" in sent[1]["Subject"]
    assert "back from EXTREME HIGH to RARE HIGH" in sent[2]["Subject"]


def test_band_already_in_at_the_last_close_does_not_flash(closes):
    day = date(2026, 12, 11)  # 10 Dec closed 26.23, RARE HIGH
    res, sent = _run(_session(closes, [26.5, 24.0], [28.0, 28.0], day=day), 2, day=day)
    assert not sent and [r["status"] for r in res] == ["no_new_event"] * 2


def test_all_legs_met_flash_is_spelled_out_and_crosses_back(closes):
    # G2: VXTS < 1.05, HY 13w >= +40 (83 injected), VIX <= 20. The 9 Dec close had VIX 20.73 and VXTS 1.065.
    res, sent = _run(_session(closes, [20.5, 19.0, 19.0], [22.0, 19.5, 21.0]), 3)
    assert [len(r["events"]) for r in res] == [0, 1, 1]
    subject = sent[0]["Subject"]
    assert "Slow credit-deterioration warning fully met: VIX3M ÷ VIX 1.026 (below 1.05); " \
           "credit spreads +83bps in 13 weeks; VIX 19.00 (<= 20)" in subject
    assert "G2" not in subject
    assert sent[1]["Subject"].split(" · ")[1] == \
        "Slow credit-deterioration warning no longer fully met: VIX3M ÷ VIX 1.105 (needs below 1.05)"


def test_b_fires_without_the_cftc_gate(closes, monkeypatch):
    day, rows = _daily(DAY)
    rows["HY"] = {**rows["HY"], "raw_value": 4.2}
    res, sent = _run(_session(closes, [24.0, 26.0], [25.5, 26.5]), 2, daily_loader=lambda d: (day, rows))
    assert "Capitulation buy signal fully met: VIX 26.00" in sent[0]["Subject"]
    assert "15th percentile is also met" not in sent[0]["Subject"]  # CFTC 92nd


def test_failed_email_is_retried_next_slot(closes):
    frames, calls = _session(closes, [26.0, 26.0], [28.0, 28.0]), []

    def flaky(build):
        calls.append(1)
        if len(calls) == 1:
            raise OSError("smtp down")
        return {"transport": "fake"}

    res, _ = _run(frames, 2, sender=flaky)
    assert [r["status"] for r in res] == ["error", "sent"]


def test_email_switch_off_still_stores_and_raises_the_banner(closes, monkeypatch):
    monkeypatch.setenv("MINDWEALTH_SKIP_EMAIL", "1")
    res, sent = _run(_session(closes, [26.0], [28.0]), 1)
    assert res[0]["status"] == "email_off" and not sent
    flash = scan.todays_flash(today=DAY)
    assert flash["active"] and flash["source"] == "scan" and "VIX 26.00" in flash["reason"]


def test_page_load_does_not_overwrite_the_scan_flash(closes):
    frames = _session(closes, [26.0], [28.0])
    _run(frames, 1)
    scan.get_intraday_snapshot(force=True, fetch=lambda: _session(closes, [18.0], [20.0]),
                               now_et=datetime(2026, 12, 10, 9, 50, tzinfo=ET))
    assert "VIX 26.00" in scan.todays_flash(today=DAY)["reason"]


def test_faded_at_the_close(closes):
    frames = _session(closes, [26.0], [28.0])
    frames["vix_daily"].loc[pd.Timestamp("2026-12-10", tz=ET)] = 22.0
    frames["vix3m_daily"].loc[pd.Timestamp("2026-12-10", tz=ET)] = 24.0
    _run(frames, 1)
    r = scan.run_scan(fetch=lambda: frames, now_et=datetime(2026, 12, 10, 16, 30, tzinfo=ET))
    assert r["close_lines"] == ["FADED: VIX flashed RARE HIGH at 09:45 ET (26.00), closed 22.00 (NORMAL)"]
    again = scan.run_scan(fetch=lambda: frames, now_et=datetime(2026, 12, 10, 16, 45, tzinfo=ET))
    assert again["status"] == "closed"


def test_dead_feed_and_holiday_store_nothing(closes):
    frames = _session(closes, [26.0], [28.0])
    late = scan.run_scan(fetch=lambda: frames, now_et=datetime(2026, 12, 10, 11, 0, tzinfo=ET))
    assert late["status"] == "no_fresh_data"
    assert scan.run_scan(now_et=datetime(2026, 12, 25, 11, 0, tzinfo=ET))["status"] == "market_closed"
    with open_store() as store:
        assert store.conn.execute("SELECT COUNT(*) FROM intraday_snapshots").fetchone()[0] == 0


# ── cron window across the clock change ──────────────────────────────────────

def _cron_slots(day: date) -> list[str]:
    """New York times that '*/15 13-21 * * 1-5' (UTC) lets through on ``day``."""
    ticks = [datetime(day.year, day.month, day.day, h, m, tzinfo=timezone.utc).astimezone(ET)
             for h in range(13, 22) for m in (0, 15, 30, 45)]
    return [f"{t:%H:%M}" for t in ticks if cli.in_session(t)]


def test_cron_window_is_the_same_before_and_after_14_mar_2027():
    before, after = _cron_slots(date(2027, 3, 12)), _cron_slots(date(2027, 3, 15))
    assert before == after and len(before) == 28
    assert before[0] == "09:45" and before[-2:] == ["16:15", "16:30"]
    half_day = _cron_slots(date(2026, 12, 24))
    assert half_day[0] == "09:45" and half_day[-1] == "13:30"
    assert _cron_slots(date(2026, 12, 25)) == []


def test_one_day_jump_is_named_in_the_label(closes):
    # RARE below 25 only because of the one-day rule (+25%); the subject has to say why.
    low = closes[closes.index < "2026-12-10"].copy()
    low.loc[low.index[-1], ["vix", "vix3m"]] = [16.0, 18.5]
    _, sent = _run(_session(low, [21.0], [22.5]), 1)
    assert "VIX 21.00 intraday (RARE HIGH, +31% on the day)" in sent[0]["Subject"]


def test_steep_vxts_is_stored_but_never_flashes(closes):
    low = closes[closes.index < "2026-12-10"].copy()
    low.loc[low.index[-1], ["vix", "vix3m"]] = [18.0, 19.0]
    res, sent = _run(_session(low, [16.0], [18.5]), 1)
    assert res[0]["bands"]["VXTS"] == "RARE STEEP" and not sent


def test_card_and_nightly_readers(closes):
    frames = _session(closes, [26.0], [27.0])
    frames["vix_daily"].loc[pd.Timestamp("2026-12-10", tz=ET)] = 26.23
    frames["vix3m_daily"].loc[pd.Timestamp("2026-12-10", tz=ET)] = 25.83
    _run(frames, 1)
    legs = scan.legs_touched_today(DAY)
    assert legs["B"][0]["text"] == "VIX 26.000 at 09:35 ET (gate >= 25 AND >= 80th pctile), intraday"
    assert scan.nightly_close_lines("2026-12-10") == []  # not checked yet, and not today's session
    scan.run_scan(fetch=lambda: frames, now_et=datetime(2026, 12, 10, 16, 30, tzinfo=ET))
    assert scan.nightly_close_lines("2026-12-10")[0].startswith("HELD: VIX flashed RARE HIGH at 09:45 ET")
    assert scan.legs_touched_today(date(2026, 12, 9)) == {}


def test_rising_vix_never_reads_as_crossing_back(closes):
    # 5 Nov 2026 shape: +44% at 23.89 is EXTREME by the one-day rule and must stay so above 25.
    low = closes[closes.index < "2026-12-10"].copy()
    low.loc[low.index[-1], ["vix", "vix3m"]] = [16.6, 19.0]
    res, sent = _run(_session(low, [22.8, 23.89, 25.36, 28.0], [24.0, 24.5, 25.5, 28.0]), 4)
    assert [r["bands"]["VIX"] for r in res] == ["RARE HIGH", "EXTREME HIGH", "EXTREME HIGH", "EXTREME HIGH"]
    assert len(sent) == 2 and "VIX 23.89 intraday (EXTREME HIGH, +44% on the day)" in sent[1]["Subject"]

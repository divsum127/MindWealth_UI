"""Rohit 30 Nov 2026 (Macro Runic): API pass-through, intraday close-vs-intraday + flash, macro watch
block, chatbot G context, proactive advisory. Fixture follows the shared JSON contract
(scratchpad notes/00_CONTRACT.md); no network, no LLM, no email."""

from __future__ import annotations

import copy
import json
from datetime import datetime

import pandas as pd
import pytest

from api.services import macro_intraday_scan as scan
from api.services import macro_service as msvc
from api.services.macro_watch import build_macro_watch, macro_watch_rows

ET = scan.ET

G2 = {
    "variant": "G2", "name": "Slow credit deterioration", "label": "Few episodes (6), not yet judged",
    "state": "ACTIVE", "fired_today": False, "refired_today": False, "state_changed_today": False,
    "event_today": None, "first_trigger_date": "2026-11-02", "last_trigger_date": "2026-11-02",
    "days_since_trigger": 31, "trigger_spx_close": 6000.0, "spx_now": 5880.0, "spx_vs_trigger_pct": -2.0,
    "up_level": 6300.0, "down_level": 5700.0, "dist_to_up_pct": 7.1, "dist_to_down_pct": -3.1,
    "max_fall_pct": -2.4, "refire_count": 0, "escalated": False, "escalated_badge_enabled": False,
    "expiry_date": "2027-02-02", "resolved_date": None, "outcome": None,
    "legs": [
        {"leg": "VXTS", "value": 1.046, "gate": "< 1.05", "met": True},
        {"leg": "HY 13w", "value": 44, "gate": ">= +40bps", "met": True},
        {"leg": "VIX", "value": 17.1, "gate": "<= 20", "met": True},
    ],
    "evidence": {"episodes": 14, "hits": 7, "hit_rate": 0.5, "base_rate": 0.31,
                 "measure": "SPX fell 5% before rising 5% within 12M", "sample_start": "2007-01-05",
                 "sample_end": "2026-11-27", "p_value": 0.08,
                 "provisional_text": "4 of 6 (67%) fell 7% before rising 7% within 6M vs 30% on a normal day. Few episodes (6), not yet judged"},
    "wording": "G2 – Slow credit deterioration. Credit spreads widening while VIX is calm. "
               "Past record: 7 of 14 episodes saw SPX fall 5% before rising 5% (base 31%).",
    "history": [
        {"first_fire": "2015-08-07", "last_fire": "2015-08-14", "legs_first": {}, "spx_1m": -6.1, "spx_3m": -1.0,
         "spx_6m": -3.2, "spx_12m": 1.5, "max_fall_12m": -12.0, "fell5_before_up5": True,
         "fell10_before_up5": True, "refired": False, "state_outcome": "CONFIRMED"},
        {"first_fire": "2026-11-02", "last_fire": "2026-11-02", "legs_first": {}, "spx_1m": None, "spx_3m": None,
         "spx_6m": None, "spx_12m": None, "max_fall_12m": None, "fell5_before_up5": None,
         "fell10_before_up5": None, "refired": False, "state_outcome": "ACTIVE"},
    ],
}
G1 = {**copy.deepcopy(G2), "variant": "G1", "name": "Fast credit jump", "state": "INACTIVE",
      "label": "context only, no edge shown", "history": []}

FIXTURE = {
    "date": "2026-12-02",
    "active_combos": [{"combo": "E", "status": "ESCALATION_ALERT", "confirmed_legs": ["CAPE", "NFCI", "CFTC"]}],
    "watch_combos": [{"combo": "D", "status": "WATCH", "legs_confirmed": 1, "total_legs": 3,
                      "confirmed_legs": ["CFTC"], "unmet_legs": ["VXTS", "VIX"]}],
    "combo_status_rows": [
        {"combo": "A", "name": "Liquidity", "status": "INACTIVE"},
        {"combo": "D", "name": "FOMO Top", "status": "WATCH 1/3"},
        {"combo": "D_CONF", "name": "D-confirmed", "status": "INACTIVE"},
        {"combo": "E", "name": "Valuation Extreme", "status": "ESCALATION_ALERT"},
        {"combo": "G1", "name": "Fast credit jump", "status": "INACTIVE"},
        {"combo": "G2", "name": "Slow credit deterioration", "status": "ACTIVE"},
    ],
    "variables_dashboard": [
        {"variable": "CAPE", "current": 39.1, "tier": "EXTREME", "pctile_3yr": 98.0},
        {"variable": "VXTS", "current": 0.93, "tier": "RARE", "pctile_3yr": 4.0},
        {"variable": "NFCI", "current": -0.5, "tier": "RARE", "pctile_3yr": 10.0, "direction_label": "EASY"},
        {"variable": "VIX", "current": 17.0, "tier": "NORMAL", "pctile_3yr": 50.0},
    ],
    "g_signals": {"G1": G1, "G2": G2},
    "g_lifecycle_params": {"confirm_pct": 5, "fail_pct": 5, "active_months": 3, "resolved_weeks": 4, "source": "default"},
    "site_banner": {"show": True, "date": "2026-12-02",
                    "items": [{"text": "G2 slow credit deterioration fired", "link": "/macro", "kind": "G2", "event": "FIRE"}]},
    "combo_cards": {"D_CONF": {"episodes": 11, "hit_rate": 0.64, "base_rate": 0.32, "measure": "SPX down at 1M",
                               "horizon": "1M", "label": "Statistically solid", "low_n": False,
                               "provisional_text": "Statistically solid: 7 of 11 (64%) down at 1M vs 32% on a normal day"},
                    "D": {"episodes": 27, "hit_rate": 0.56, "base_rate": 0.32, "label": "Statistically solid",
                          "provisional_text": "Statistically solid: 15 of 27 (56%) down at 1M vs 32% on a normal day"}},
    "cftc_card": {"report_date": "2026-11-24", "fm_net": -225274, "open_interest": 2000000, "net_oi_pct": -11.3,
                  "pctile_3y": 95.5, "pctile_full": 70.1, "tier": "EXTREME", "tier_basis": "3y rank of net/OI decides"},
}


@pytest.fixture
def runic(monkeypatch, tmp_path):
    data = copy.deepcopy(FIXTURE)
    monkeypatch.setattr(msvc, "_load_runic", lambda: (msvc._ensure_direction_labels(data), data)[1])
    monkeypatch.setenv("MACRO_INTRADAY_STATE", str(tmp_path / "flash.json"))
    return data


# ── API pass-through ─────────────────────────────────────────────────────────

def test_combos_replace_g_with_g1_g2_and_add_d_conf(runic):
    out = msvc.get_all_combos()
    letters = [c["combo"] for c in out["combos"]]
    assert letters == ["A", "B", "C", "D", "D_CONF", "E", "F", "G1", "G2"]
    g2 = next(c for c in out["combos"] if c["combo"] == "G2")
    assert g2["status"] == "ACTIVE" and g2["is_active"] and g2["g_signal"]["first_trigger_date"] == "2026-11-02"
    assert g2["episode_start"] == "2026-11-02"
    dconf = next(c for c in out["combos"] if c["combo"] == "D_CONF")
    assert dconf["combo_card"]["provisional_text"].startswith("Statistically solid: 7 of 11")
    d = next(c for c in out["combos"] if c["combo"] == "D")
    assert d["combo_card"]["episodes"] == 27
    for key in ("g_signals", "g_lifecycle_params", "site_banner", "combo_cards", "cftc_card"):
        assert key in out
    assert [c["variant"] for c in out["g_chips"]] == ["G2"]


def test_legacy_snapshot_keeps_single_g(monkeypatch):
    legacy = {k: v for k, v in copy.deepcopy(FIXTURE).items() if k not in msvc.RUNIC_30NOV_FIELDS}
    legacy["combo_status_rows"] = [r for r in legacy["combo_status_rows"] if r["combo"] not in ("G1", "G2", "D_CONF")]
    assert msvc._combo_letters(legacy) == list("ABCDEFG")
    assert msvc.runic_30nov_extras(legacy) == {}


def test_status_bar_and_site_banner(runic):
    status = msvc.get_status_bar()
    assert status["site_banner"]["show"] is True
    assert status["g_chips"][0]["variant"] == "G2"
    assert status["intraday_flash"] is None
    banner = msvc.get_site_banner()
    assert banner["show"] and banner["items"][0]["kind"] == "G2"


def test_site_banner_hidden_when_engine_says_no(runic):
    runic["site_banner"] = {"show": False, "items": [{"text": "x"}], "date": "2026-12-02"}
    assert msvc.get_site_banner()["show"] is False


def test_combo_detail_g2_and_dconf(runic):
    g2 = msvc.get_combo_detail("g2")
    assert g2["history"][0]["first_fire"] == "2015-08-07"
    assert g2["g_lifecycle_params"]["active_months"] == 3
    assert msvc.get_combo_detail("D-CONF")["combo"] == "D_CONF"
    with pytest.raises(ValueError):
        msvc.get_combo_detail("AB")


def test_overview_kpis_carry_g_chips_and_cftc_card(runic, monkeypatch):
    out = msvc.get_overview_kpis()
    assert out["g_chips"][0]["state"] == "ACTIVE"
    assert out["cftc_card"]["pctile_3y"] == 95.5


def test_direction_label_fallback_never_up_down(runic):
    rows = {r["variable"]: r for r in msvc._load_runic()["variables_dashboard"]}
    assert rows["CAPE"]["direction_label"] == "HIGH"
    assert rows["VXTS"]["direction_label"] == "INVERTED"
    assert rows["NFCI"]["direction_label"] == "EASY"  # engine value kept
    assert "direction_label" not in rows["VIX"]  # NORMAL tier: no label


# ── Intraday: close vs intraday, extreme pick, flash ─────────────────────────

def test_more_extreme_vix_higher_vxts_lower():
    assert scan.more_extreme("VIX", 18.4, 20.8) == "intraday"
    assert scan.more_extreme("VIX", 22.0, 20.8) == "close"
    assert scan.more_extreme("VXTS", 1.10, 0.97) == "intraday"
    assert scan.more_extreme("VXTS", 0.94, 0.97) == "close"
    assert scan.more_extreme("VXTS", 1.0, None) == "close"
    assert scan.more_extreme("VIX", None, None) is None


def _frames(vix_bars, vix3m_bars, day="2026-12-03"):
    idx_d = pd.DatetimeIndex([pd.Timestamp("2026-12-01", tz=ET), pd.Timestamp("2026-12-02", tz=ET),
                              pd.Timestamp(day, tz=ET)])
    times = pd.date_range(f"{day} 09:30", periods=len(vix_bars), freq="5min", tz=ET)
    return {
        "vix_daily": pd.DataFrame({"Close": [17.0, 18.38, vix_bars[-1]]}, index=idx_d),
        "vix3m_daily": pd.DataFrame({"Close": [19.5, 20.25, vix3m_bars[-1]]}, index=idx_d),
        "vix_5m": pd.DataFrame({"Close": vix_bars, "High": [v + 0.1 for v in vix_bars]}, index=times),
        "vix3m_5m": pd.DataFrame({"Close": vix3m_bars}, index=times),
    }


def test_snapshot_side_by_side_and_flash():
    frames = _frames([20.0, 26.0, 24.0], [21.0, 23.4, 23.0])
    now = datetime(2026, 12, 3, 9, 45, tzinfo=ET)
    snap = scan.compute_snapshot(frames, now)
    assert snap["vix_close"] == 18.38 and snap["vix_close_date"] == "2026-12-02"
    assert snap["vix_close_at"] == "2026-12-02 16:15 ET"
    assert snap["vix_intraday"] == 24.0 and snap["vix_intraday_at"] == "2026-12-03 09:40 ET"
    assert snap["vix_more_extreme"] == "intraday"
    assert snap["vix_intraday_extreme"] == pytest.approx(26.1)
    vxts_close = round(20.25 / 18.38, 4)
    assert snap["vxts_close"] == vxts_close
    assert snap["vxts_intraday"] == pytest.approx(23.0 / 24.0, abs=1e-4)
    assert snap["vxts_more_extreme"] == "intraday"  # 0.958 < 1.10 close
    assert snap["vxts_intraday_extreme"] == pytest.approx(23.4 / 26.0, abs=1e-4)  # 0.90
    flash = snap["flash"]
    assert flash["active"] and {r["kind"] for r in flash["reasons"]} == {"VIX", "VXTS"}
    assert "VIX 26.10" in flash["reason"]


def test_no_flash_on_calm_day():
    snap = scan.compute_snapshot(_frames([18.0, 18.5], [20.0, 20.4]), datetime(2026, 12, 3, 9, 40, tzinfo=ET))
    assert snap["flash"]["active"] is False


def test_today_close_only_counts_after_settlement():
    frames = _frames([18.0, 18.5], [20.0, 20.4])
    before = scan.compute_snapshot(frames, datetime(2026, 12, 3, 15, 0, tzinfo=ET))
    after = scan.compute_snapshot(frames, datetime(2026, 12, 3, 16, 30, tzinfo=ET))
    assert before["vix_close_date"] == "2026-12-02"
    assert after["vix_close_date"] == "2026-12-03"


# The "once per breach kind per day" email was replaced by Rohit's 11 Dec point 7 rules (60-minute hold,
# crosses back, combos): tests/regression/fast/test_macro_intraday_point7.py.


def test_flash_kept_for_the_day_after_vix_eases(tmp_path, monkeypatch):
    monkeypatch.setenv("MACRO_INTRADAY_STATE", str(tmp_path / "state.json"))
    state = scan._merge_flash_into_state({}, scan.compute_snapshot(
        _frames([26.0], [27.0]), datetime(2026, 12, 3, 9, 40, tzinfo=ET)))
    eased = scan.compute_snapshot(_frames([20.0], [22.0], day="2026-12-03"), datetime(2026, 12, 3, 9, 40, tzinfo=ET))
    state = scan._merge_flash_into_state(state, eased)
    assert state["flash"]["active"] and state["flash"]["still_breached"] is False


# ── Macro watch block (reports) ──────────────────────────────────────────────

def test_macro_watch_rows_g2_since_until():
    rows = macro_watch_rows(FIXTURE)
    g2 = next(r for r in rows if r["combo"] == "G2")
    assert g2["kind"] == "live" and g2["triggered"] == "2026-11-02" and g2["until"] == "2027-02-02"
    assert g2["since"] is None and g2["since_display"] == "triggered 2 Nov (day 31)"  # no state date published
    assert "SPX -2.0% vs trigger" in g2["detail"]
    assert not any(r["combo"] in ("G", "G1") for r in rows)  # G1 INACTIVE, legacy G replaced
    assert [r["combo"] for r in rows if r["kind"] == "watch"] == ["D"]
    block = build_macro_watch(FIXTURE, flash={"active": True, "reason": "VIX 26.10 intraday"})
    assert "G2 Slow credit deterioration" in block["text"] and "on screen until 2 Feb 2027" in block["text"]
    assert "INTRADAY FLASH" in block["text"] and "<table" in block["html"]


def test_macro_watch_recently_resolved_until():
    data = copy.deepcopy(FIXTURE)
    data["g_signals"]["G2"].update(state="RECENTLY_RESOLVED", resolved_date="2026-11-20", outcome="FAILED")
    g2 = next(r for r in macro_watch_rows(data) if r["combo"] == "G2")
    assert g2["kind"] == "resolved" and g2["until"] == "2026-12-18"


# ── Chatbot + proactive advisory ─────────────────────────────────────────────

def test_chatbot_routes_and_injects_g_context():
    from chatbot.agents.llm_router import _MACRO_QUERY_RE
    from chatbot.macro_context import _g_signal_lines, is_macro_relevant

    for q in ("Is G1 live, since when and in what state?", "what has SPX done since the trigger",
              "What happened in past G2 episodes?", "is D-confirmed firing"):
        assert is_macro_relevant(q) and _MACRO_QUERY_RE.search(q), q
    assert not is_macro_relevant("latest aapl signals")
    text = "\n".join(_g_signal_lines(FIXTURE))
    assert "G2 Slow credit deterioration" in text and "first trigger 2026-11-02" in text
    assert "SPX vs trigger -2.0%" in text and "first fire 2015-08-07" in text
    assert "dip warning" in text.lower().replace("DIP WARNING", "dip warning")
    assert _g_signal_lines({"date": "2026-12-02"}) == []


def test_analyst_proactive_advisory(monkeypatch):
    from api.services import analyst_service as asvc

    monkeypatch.setattr(asvc.macro_svc, "get_site_banner", lambda: {
        "show": True, "date": "2026-12-03", "items": [{"text": "G2 fired", "kind": "G2", "event": "FIRE"}],
        "intraday_flash": None, "g_chips": [{"variant": "G2", "wording": "G2 – Slow credit deterioration"}]})
    alerts = asvc._build_macro_advisory_alerts({"date": "2026-12-02"})
    assert alerts[0]["type"] == "macro_advisory" and alerts[0]["channel"] == "macro"
    assert alerts[0]["macro"]["variant"] == "advisory"
    from api.schemas.analyst import OverwatchPanelAlert

    OverwatchPanelAlert.model_validate(alerts[0])
    monkeypatch.setattr(asvc.macro_svc, "get_site_banner", lambda: {"show": False})
    assert asvc._build_macro_advisory_alerts({}) == []


def test_confirmed_since_is_the_confirmation_not_the_trigger():
    """Verifier defect 3 Dec: G2 read 'CONFIRMED since 16 Oct (day 47)'; 16 Oct was the trigger."""
    data = copy.deepcopy(FIXTURE)
    data["g_signals"]["G2"].update(state="CONFIRMED", first_trigger_date="2026-10-16", days_since_trigger=47,
                                   confirmed_date="2026-11-19", state_since="2026-11-19", expiry_date="2027-02-09")
    g2 = next(r for r in macro_watch_rows(data) if r["combo"] == "G2")
    assert g2["since"] == "2026-11-19" and g2["since_display"] == "since 19 Nov · triggered 16 Oct (day 47)"
    block = build_macro_watch(data, flash=False)
    assert "PLAYED OUT · since 19 Nov · triggered 16 Oct (day 47) · on screen until 9 Feb 2027" in block["text"]
    assert "since 19 Nov · triggered 16 Oct (day 47)" in block["html"]
    # confirmed_date alone (no state_since) is enough
    del data["g_signals"]["G2"]["state_since"]
    assert next(r for r in macro_watch_rows(data) if r["combo"] == "G2")["since"] == "2026-11-19"
    from chatbot.macro_context import _g_signal_lines

    text = "\n".join(_g_signal_lines(data))
    assert "state PLAYED OUT since 2026-11-19" in text and "first trigger 2026-10-16" in text


def test_leg_values_not_rounded_across_gate_and_pctile_one_decimal():
    from api.services.macro_watch import fmt_leg_value, g_leg_text
    from chatbot.macro_context import _pctile1

    assert fmt_leg_value(1.046) == "1.046" and fmt_leg_value(95.51282) == "95.5"
    assert "VXTS 1.046 (< 1.05, met)" in g_leg_text(G2["legs"])
    assert _pctile1(95.51282051282051) == "95.5"

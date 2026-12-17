"""RARE/EXTREME tier flags surfaced to the AI Analyst panel and chatbot (Rohit, 15 Oct 2026)."""
from api.services.analyst_service import _build_tier_flag_alerts, macro_tier_flags
from chatbot.macro_context import _tier_flag_lines

RUNIC = {
    "date": "2026-10-14",
    "variables_dashboard": [
        {"variable": "NFCI", "current": -0.49, "tier": "NORMAL"},
        {"variable": "VXTS", "current": 1.1146, "tier": "RARE", "direction": "UP", "pctile_3yr": 38.0},
        {"variable": "GSR", "current": 7.934, "tier": "RARE", "direction": "UP", "pctile_3yr": 90.6},
        {"variable": "CAPE", "current": 41.84, "tier": "EXTREME", "direction": "UP", "pctile_3yr": 99.1},
    ],
}


def test_flags_only_rare_and_extreme_extreme_first():
    flags = macro_tier_flags(RUNIC)
    assert [f["variable"] for f in flags] == ["CAPE", "VXTS", "GSR"]
    assert flags[1]["display"] == "1.11"
    assert flags[2]["display"] == "+7.93% 4wk"


def test_panel_alert_is_macro_channel():
    (alert,) = _build_tier_flag_alerts(RUNIC)
    assert alert["channel"] == "macro"
    assert alert["type"] == "tier_flags"
    assert "VXTS" in alert["html"] and "91st pctile" in alert["html"]


def test_no_alert_when_nothing_flagged():
    assert _build_tier_flag_alerts({"variables_dashboard": [{"variable": "VIX", "tier": "NORMAL"}]}) == []


def test_chatbot_context_lists_all_flagged_variables():
    text = "\n".join(_tier_flag_lines(RUNIC))
    for name in ("CAPE", "VXTS", "GSR"):
        assert name in text
    assert "NFCI" not in text


# --- nightly tier alert email -------------------------------------------------
from src.macro_intelligence.output.email_delivery import MacroEmailSettings  # noqa: E402
from src.macro_intelligence.output.tier_alerts import (  # noqa: E402
    build_tier_alert_message,
    send_tier_alert_email,
    tier_alert_events,
    tier_flags,
)

SETTINGS = MacroEmailSettings(sender="s@example.com", password="x", recipients=("r@example.com",))


def test_events_only_for_new_or_escalated():
    flags = tier_flags(RUNIC)
    events = tier_alert_events(flags, {"VXTS": "RARE", "CAPE": "RARE"})
    assert [(e["variable"], e["previous_tier"]) for e in events] == [("CAPE", "RARE"), ("GSR", "NORMAL")]


def test_state_suppresses_repeat_alerts(tmp_path, monkeypatch):
    monkeypatch.setenv("MINDWEALTH_SKIP_EMAIL", "1")
    state = tmp_path / "state.json"
    first = send_tier_alert_email(RUNIC, state_path=state, settings=SETTINGS)
    assert first["status"] == "skipped" and len(first["events"]) == 3
    second = send_tier_alert_email(RUNIC, state_path=state, settings=SETTINGS)
    assert second["status"] == "no_change" and second["events"] == []


def test_dry_run_does_not_write_state(tmp_path):
    state = tmp_path / "state.json"
    send_tier_alert_email(RUNIC, state_path=state, dry_run=True)
    assert not state.exists()


def test_message_lists_events_and_all_flags():
    flags = tier_flags(RUNIC)
    msg = build_tier_alert_message(
        report_date="2026-10-14", events=tier_alert_events(flags[:1], {}), flags=flags, settings=SETTINGS,
    )
    assert "US stocks expensive, CAPE" in msg["Subject"] and "[EXTREME]" in msg["Subject"]
    text = msg.get_body(preferencelist=("plain",)).get_content()
    # Rohit 30 Nov check 1: HIGH/LOW wording (VXTS STEEP/INVERTED), never UP/DOWN.
    assert "VXTS 1.11 · RARE STEEP" in text and "GSR +7.93% 4wk" in text


# --- HY chip: show which leg of the OR gate fired (Rohit 5 Nov) -------------------------------
from api.services.macro_service import _hy_trigger_fields

HY_CFG = {"rare": {"abs_bps": 400, "sd_3y": 1.0}, "extreme": {"abs_bps": 500, "sd_3y": 2.0}}


def _hy(cur, tier, z):
    return {"variable": "HY", "current": cur, "tier": tier, "sd_3y_z": z}


def test_hy_sd_leg_only_shows_sd():
    out = _hy_trigger_fields(_hy(3.29, "RARE", 1.15), HY_CFG)
    assert out["flag_display"] == "(1.15 SD)"
    assert [leg["leg"] for leg in out["trigger_legs"]] == ["sd"]


def test_hy_both_legs_show_bp_and_sd():
    out = _hy_trigger_fields(_hy(4.10, "RARE", 1.7), HY_CFG)
    assert out["flag_display"] == "(410 bp, 1.70 SD)"
    assert [leg["leg"] for leg in out["trigger_legs"]] == ["bps", "sd"]


def test_hy_bp_leg_only_shows_bp():
    out = _hy_trigger_fields(_hy(4.10, "RARE", 0.6), HY_CFG)
    assert out["flag_display"] == "(410 bp)"
    assert [leg["leg"] for leg in out["trigger_legs"]] == ["bps"]


def test_hy_normal_has_no_legs():
    assert _hy_trigger_fields(_hy(3.32, "NORMAL", 0.72), HY_CFG) == {"trigger_legs": [], "flag_display": None}


def test_hy_old_engine_rare_with_no_leg_met_shows_raw_values():
    # 20 Oct snapshot: tier came from the retired 80th-pctile rule, z was never stored.
    out = _hy_trigger_fields({"variable": "HY", "current": 3.29, "tier": "RARE"}, HY_CFG)
    assert out["trigger_legs"] == [] and out["flag_display"] == "(329 bp)"


def test_hy_extreme_uses_extreme_gates():
    out = _hy_trigger_fields(_hy(5.2, "EXTREME", 1.4), HY_CFG)
    assert [leg["leg"] for leg in out["trigger_legs"]] == ["bps"]


# --- Brief table: RARE orange, EXTREME red, readable units (Rohit 5 Nov) ----------------------
from src.macro_intelligence.output.briefing_renderer import _fmt_current, _var_row_style


def test_brief_rows_rare_orange_extreme_red():
    assert "#E67E22" in _var_row_style("RARE") and "#1A1A1A" in _var_row_style("RARE")
    assert "#C0392B" in _var_row_style("EXTREME") and "#FFFFFF" in _var_row_style("EXTREME")
    assert _var_row_style("NORMAL") == ""


def test_brief_current_units():
    assert _fmt_current("HY", 3.32, "NORMAL", {}) == "3.32% (332bps)"
    assert _fmt_current("HY", 4.1, "RARE", {"sd_3y_z": 1.7}) == "4.10% (410bps) · +1.70 SD"
    assert _fmt_current("CFTC", -410517.8, "NORMAL", {}) == "-410,518 contracts"
    assert _fmt_current("VIX", 23.84, "RARE", {}) == "23.84 (index pts)"


def test_brief_current_units_every_variable_rohit_21nov():
    """W47: no bare numbers in the CURRENT column."""
    assert _fmt_current("CURVE", 28.0, "NORMAL", {}) == "+28 bps (10Y minus 2Y)"
    assert _fmt_current("WTI", -17.02, "EXTREME", {}) == "-17.0% (4-week change)"
    assert _fmt_current("WALCL", -0.18, "NORMAL", {}) == "-0.18% (4-week change)"
    assert _fmt_current("CNH", -0.23, "NORMAL", {}) == "-0.23% (4-week change)"
    assert _fmt_current("GSR", 13.42, "EXTREME", {}) == "+13.42% (4-week change)"
    assert _fmt_current("VXTS", 0.929, "RARE", {}) == "0.929 (VIX3M \u00f7 VIX)"
    assert _fmt_current("CAPE", 36.44, "EXTREME", {}) == "36.44x"
    assert _fmt_current("CPI", 0.1, "NORMAL", {}).startswith("+0.10pp surprise (actual")


def test_percentile_never_above_100():
    """Rohit 21 Nov: a VXTS rank of 1.2 printed as 120%."""
    from src.macro_intelligence.output.briefing_renderer import _fmt_pctile

    assert _fmt_pctile(1.2) == "1%"
    assert _fmt_pctile(0.4) == "0%"
    assert _fmt_pctile(100.0) == "100%"
    assert _fmt_pctile(104.0) == "100%"
    assert _fmt_pctile(None) == "\u2014"


def test_yahoo_drops_unfinished_bar_before_close():
    """Rohit 7 Nov (W32): nightly at 13:00 ET must not store today's intraday VIX as the close."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    import pandas as pd

    from src.macro_intelligence.data.yahoo_pull import drop_unfinished_bar

    s = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2026-11-20", "2026-11-23", "2026-11-24"]))
    et = ZoneInfo("America/New_York")
    assert len(drop_unfinished_bar(s, datetime(2026, 11, 24, 13, 0, tzinfo=et))) == 2
    assert len(drop_unfinished_bar(s, datetime(2026, 11, 24, 17, 0, tzinfo=et))) == 3
    assert len(drop_unfinished_bar(s, datetime(2026, 11, 22, 13, 0, tzinfo=et))) == 3  # Sunday


def test_yahoo_keeps_half_day_close_after_early_settle():
    """27 Nov 2026 closed at 13:00 ET: the bar settles at 13:20 ET, not 16:20 ET."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    import pandas as pd

    from src.macro_intelligence.data.yahoo_pull import drop_unfinished_bar

    s = pd.Series([0.9293, 1.0004], index=pd.to_datetime(["2026-11-25", "2026-11-27"]))
    et = ZoneInfo("America/New_York")
    # 13:01 ET: VIX still finalising (13:15) -> drop today's bar
    assert drop_unfinished_bar(s, datetime(2026, 11, 27, 13, 1, tzinfo=et)).index[-1] == pd.Timestamp("2026-11-25")
    # 13:30 ET and later on the half day: keep the 27 Nov close
    for hh, mm in ((13, 30), (15, 0), (16, 30)):
        kept = drop_unfinished_bar(s, datetime(2026, 11, 27, hh, mm, tzinfo=et))
        assert kept.index[-1] == pd.Timestamp("2026-11-27") and kept.iloc[-1] == 1.0004
    # A normal day at 15:00 ET still drops today's bar
    n = pd.Series([1.0, 2.0], index=pd.to_datetime(["2026-11-24", "2026-11-25"]))
    assert len(drop_unfinished_bar(n, datetime(2026, 11, 25, 15, 0, tzinfo=et))) == 1
    # 24 Dec 2026 is also an early close
    x = pd.Series([1.0, 2.0], index=pd.to_datetime(["2026-12-23", "2026-12-24"]))
    assert len(drop_unfinished_bar(x, datetime(2026, 12, 24, 14, 0, tzinfo=et))) == 2


def test_yahoo_drops_nyse_holiday_index_bars():
    """Yahoo printed a ^VIX bar on Thanksgiving 2026 (26.80); it is not a settled close."""
    import pandas as pd

    from src.macro_intelligence.data.yahoo_pull import drop_holiday_bars

    s = pd.Series([28.29, 26.80, 23.81], index=pd.to_datetime(["2026-11-25", "2026-11-26", "2026-11-27"]))
    out = drop_holiday_bars(s)
    assert list(out.index.strftime("%Y-%m-%d")) == ["2026-11-25", "2026-11-27"]


def test_nyse_calendar_close_times():
    from datetime import date, time

    from src.macro_intelligence.data.us_market_calendar import nyse_close_time

    assert nyse_close_time(date(2026, 11, 27)) == time(13, 0)
    assert nyse_close_time(date(2026, 11, 30)) == time(16, 0)
    assert nyse_close_time(date(2026, 11, 26)) is None  # Thanksgiving
    assert nyse_close_time(date(2026, 11, 28)) is None  # Saturday


def test_yahoo_variables_carry_source_date():
    """Runic rows are keyed by run date; Yahoo variables say which session close they hold."""
    import pandas as pd

    from src.macro_intelligence.data import pull_all

    s = pd.Series([0.9662, 0.9293], index=pd.to_datetime(["2026-11-24", "2026-11-25"]))
    r = pull_all._reading_for_var("VXTS", {"id": "VXTS"}, {"VXTS": s}, "2026-11-27", None)
    import json

    meta = r["meta_json"] if isinstance(r.get("meta_json"), dict) else json.loads(r.get("meta_json") or "{}")
    assert meta.get("source_date") == "2026-11-25"


def test_alert_link_points_at_reachable_app_not_wordpress(monkeypatch):
    """macro_tasks [22]: www.mindwealth.co/macro gave 404 (old WordPress site)."""
    from src.macro_intelligence.output.tier_alerts import DEFAULT_MACRO_PAGE_URL, macro_page_url

    monkeypatch.delenv("MACRO_SITE_URL", raising=False)
    assert macro_page_url() == DEFAULT_MACRO_PAGE_URL == "http://51.20.53.218:8514/macro"
    monkeypatch.setenv("MACRO_SITE_URL", "https://www.mindwealth.co/macro")
    assert macro_page_url() == "https://www.mindwealth.co/macro"


def test_pctile_label_uses_each_variables_window_rohit_1dec():
    # Rohit 26 Nov / 1 Dec: "CAPE 38.21 · EXTREME UP · 98th pctile 3yr" was wrong, CAPE ranks on
    # full history; CFTC ranks net / open interest, not the contracts number shown.
    from src.macro_intelligence.output.tier_alerts import tier_flags

    runic = {"variables_dashboard": [
        {"variable": "CAPE", "current": 38.21, "tier": "EXTREME", "direction": "UP", "pctile_3yr": 97.7},
        {"variable": "CFTC", "current": -216621.7, "tier": "EXTREME", "direction": "UP", "pctile_3yr": 95.5},
        {"variable": "VIX", "current": 28.29, "tier": "RARE", "direction": "UP", "pctile_3yr": 97.0},
    ]}
    labels = {f["variable"]: f["pctile_label"] for f in tier_flags(runic)}
    assert labels["CAPE"].startswith("98th pctile full history since 18")
    assert "3yr" not in labels["CAPE"]
    # Verifier 3 Dec: one decimal for CFTC so 95.5 (EXTREME) never reads as a rounded 96th.
    assert labels["CFTC"] == "95.5th pctile 3yr (net/OI)"
    assert labels["VIX"] == "97th pctile 3yr"

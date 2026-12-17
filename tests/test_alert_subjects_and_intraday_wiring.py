"""14 Dec 2026: subjects that say what fired and what it means, D alert email, HELD / FADED wiring,
VIX band fix, and stored readings that the post-event step may not rewrite."""

from __future__ import annotations

import os

import pytest

from src.macro_intelligence.config import load_config
from src.macro_intelligence.engine import post_event_transition as pet
from src.macro_intelligence.engine.percentiles import evaluate_variable_tier
from src.macro_intelligence.output import alert_subjects as subj
from src.macro_intelligence.output import tier_alerts as ta
from src.macro_intelligence.output.email_delivery import MacroEmailSettings

SETTINGS = MacroEmailSettings(sender="s@example.com", password="x", recipients=("r@example.com",))
G2 = {"name": "Slow credit deterioration", "first_trigger_date": "2025-10-16", "confirm_pct": 7.0, "fail_pct": 7.0}
D_RUNIC = {"date": "2026-12-15", "variables_dashboard": [],
           "site_banner": {"items": [{"kind": "D", "event": "FIRE", "text": "Combo D fired"}]},
           "combo_cards": {"D": {"card_text": "Risk of a dip within 1 month: don't chase new longs."}}}


@pytest.mark.parametrize("event,state,needle", [
    ("FIRE", "ACTIVE", "fired: consider pausing new longs"),
    ("REFIRE", "ACTIVE", "fired again: consider pausing"),
    ("STATE_CHANGE", "CONFIRMED", "played out: SPX down 7% since 16 Oct 2025, information only now"),
    ("STATE_CHANGE", "FAILED", "did not play out: SPX up 7% since 16 Oct 2025, warning over"),
    ("EXPIRY", "EXPIRED", "closed with no big move either way"),
])
def test_g_subjects_lead_with_the_name_and_the_meaning(event, state, needle):
    s = subj.g_subject("G2", {**G2, "event_today": event, "state": state})
    assert s.startswith("Slow credit-deterioration warning (G2)") and needle in s


def test_every_flaggable_variable_has_a_plain_subject():
    for v in load_config()["variables"]:
        s = subj.variable_subject({"variable": v["id"], "tier": "EXTREME", "direction": "UP", "current": 3.76})
        assert not s.startswith(f"{v['id']} EXTREME") and "unusual level" not in s, v["id"]
    assert "376bps" in subj.variable_subject({"variable": "HY", "tier": "EXTREME", "direction": "UP", "current": 3.76})


def test_d_fire_alone_sends_an_alert(monkeypatch, tmp_path):
    sent = []

    class Server:
        def send_message(self, m):
            sent.append(m)

        def quit(self):
            pass

    monkeypatch.delenv("MINDWEALTH_SKIP_EMAIL", raising=False)
    monkeypatch.setattr(ta, "_connect", lambda _s: (Server(), "fake"))
    out = ta.send_tier_alert_email(D_RUNIC, state_path=tmp_path / "s.json", settings=SETTINGS)
    assert out["status"] == "sent" and len(sent) == 1
    assert sent[0]["Subject"] == ("MindWealth macro alert: Combo D fired: risk of a dip within 1 month, "
                                  "don't chase new longs (not a sell signal) - 2026-12-15")
    assert "Risk of a dip within 1 month" in sent[0].get_body(("plain",)).get_content()


def test_close_lines_ride_along_but_never_send_on_their_own(tmp_path):
    line = "HELD: VIX flashed RARE HIGH at 13:00 ET (25.36), closed 26.23 (RARE HIGH)"
    quiet = {"date": "2026-12-10", "variables_dashboard": [], "intraday_close_lines": [line]}
    assert ta.send_tier_alert_email(quiet, state_path=tmp_path / "s.json", dry_run=True)["status"] == "no_change"
    msg = ta.build_tier_alert_message(report_date="2026-12-10", events=[], flags=[], settings=SETTINGS,
                                      d_fires=subj.d_events(D_RUNIC), close_lines=[line])
    assert line in msg.get_body(("plain",)).get_content() and line in msg.get_body(("html",)).get_content()


def test_nightly_headline_names_the_event_or_says_nothing_new():
    assert subj.nightly_headline(D_RUNIC).startswith("Combo D fired")
    quiet = {"brave_fearful": "NEUTRAL", "g_signals": {"G2": {**G2, "state": "CONFIRMED", "event_today": None}}}
    assert subj.nightly_headline(quiet) == (
        "No new signal today · posture neutral · Slow credit-deterioration warning (G2) already played out")


def test_nightly_survives_a_missing_or_empty_intraday_store(monkeypatch, tmp_path):
    from src.macro_intelligence.jobs.nightly_run import _intraday_close_lines

    monkeypatch.setenv("MACRO_INTRADAY_DB", str(tmp_path / "none" / "x.db"))
    assert _intraday_close_lines("2026-12-10", persist=True) == []
    monkeypatch.setattr("api.services.macro_intraday_scan.nightly_close_lines", lambda *_a: 1 / 0)
    assert _intraday_close_lines("2026-12-10", persist=True) == []


def test_vix_takes_the_higher_band():
    cfg = next(v for v in load_config()["variables"] if v["id"] == "VIX")
    tier = lambda level, jump, pct=90: evaluate_variable_tier("VIX", cfg, level, pct, {"single_day_pct_change": jump})[0].value  # noqa: E731
    assert tier(23.89, 0.44) == "EXTREME" and tier(25.36, 0.53) == "EXTREME"
    assert tier(26.23, 0.265) == "RARE" and tier(26.23, 0.01) == "RARE" and tier(24.61, 0.06) == "NORMAL"


def test_post_event_step_reads_stored_rows_and_never_rewrites_them(monkeypatch):
    pulled = []
    stored = {"2026-12-09": {"HY": {"raw_value": 3.63}}}
    monkeypatch.setattr(pet, "get_readings_as_of", lambda d: stored.get(d, {}))
    monkeypatch.setattr(pet, "pull_all_series", lambda d: (pulled.append(d), stored.setdefault(d, {"HY": {}})))
    assert pet._stored_or_pulled("2026-12-09")["HY"]["raw_value"] == 3.63 and pulled == []
    pet._stored_or_pulled("2026-12-01")
    assert pulled == ["2026-12-01"]


def test_second_flash_gets_its_own_popup_id(monkeypatch):
    from api.services import analyst_service as an

    def ids(time, source="scan"):
        flash = {"active": True, "time": time, "source": source}
        monkeypatch.setattr(an.macro_svc, "get_site_banner", lambda: {
            "show": True, "date": "2026-12-10", "items": [{"kind": "INTRADAY_FLASH", "text": "x"}], "intraday_flash": flash})
        return an._build_macro_advisory_alerts({})[0]["id"]

    assert ids("2026-12-10 13:00 ET") != ids("2026-12-10 14:15 ET")
    assert ids("2026-12-10 13:00 ET", "page") == ids("2026-12-10 14:15 ET", "page")


def test_tests_never_point_at_the_live_stores():
    for key in ("MACRO_INTEL_DB", "MACRO_INTRADAY_DB", "MACRO_INTRADAY_STATE", "MACRO_TIER_ALERT_STATE"):
        assert "mw_tests_" in os.environ[key], key

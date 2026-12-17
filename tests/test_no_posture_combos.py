"""Rohit 11 Dec 2026 points 18-20: E, C and A FEARFUL stay on screen but do not move the posture."""

from __future__ import annotations

from src.macro_intelligence.claude.nightly_briefing import no_combo_sentence
from src.macro_intelligence.engine.dominant import resolve_dominant
from src.macro_intelligence.jobs.nightly_run import _active_combo_dicts
from src.macro_intelligence.models import ComboFire


def test_e_alone_leaves_the_posture_neutral_and_is_named():
    dom, reason, posture = resolve_dominant([{"combo": "E", "status": "ESCALATION_ALERT"}])
    assert (dom, posture) == (None, "NEUTRAL")
    assert "Combo E" in reason and "on screen only" in reason


def test_c_and_a_fearful_do_not_lead_but_a_brave_and_f_do():
    assert resolve_dominant([{"combo": "C", "status": "ACTIVE"}])[0] is None
    assert resolve_dominant([{"combo": "A", "status": "ACTIVE", "a_vote": "TIGHT_MONEY"}])[0] is None
    assert resolve_dominant([{"combo": "A", "status": "ACTIVE", "a_vote": "EASY_MONEY"}])[0] == "A"
    dom, _, posture = resolve_dominant([{"combo": "F", "status": "ACTIVE"}, {"combo": "C", "status": "ACTIVE"}])
    assert (dom, posture) == ("F", "TACTICAL_EASY_MONEY")


def test_combo_stays_in_the_active_list_with_its_flag():
    fire = ComboFire(date="2026-12-14", runic_combo="E", var_ids=["CAPE", "NFCI"], directions=[None, None],
                     status="ACTIVE", macro_regime={"confirmed_legs": ["CAPE", "NFCI"]})
    active, _ = _active_combo_dicts([fire])
    assert [(a["combo"], a["moves_posture"]) for a in active] == [("E", False)]


def test_no_tilt_line_names_the_lit_combo():
    line = no_combo_sentence({"active_combos": [{"combo": "E", "moves_posture": False}]})
    assert "Only Combo E lit" in line
    assert no_combo_sentence({"active_combos": [{"combo": "F", "moves_posture": True}]}) is None

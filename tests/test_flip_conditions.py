"""Rohit 15 Oct 5e: flip conditions are built in code; F is a reclaim test."""

from __future__ import annotations

from src.macro_intelligence.engine.combo_detector import evaluate_combo_f_at_date
from src.macro_intelligence.engine.combo_legs import build_flip_conditions, posture_side


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _every_combo_can_set_the_posture(monkeypatch):
    """These tests cover the ranking / flip logic itself. CONFIG's no_posture list (Rohit 11 Dec
    points 18-20: C, E, A FEARFUL) is covered by tests/test_no_posture_combos.py."""
    monkeypatch.setattr("src.macro_intelligence.engine.dominant.no_posture_set", lambda: set())




def _row(combo, status, met, req, legs=None):
    legs = legs or [{"leg": f"{combo}-leg", "value": 1, "gate": "g", "met": False, "distance_to_gate": 2.0, "unit": ""}]
    return {"combo": combo, "status": status, "legs_met": met, "legs_required": req, "legs": legs,
            "direction": "x", "legs_total": len(legs), "nearest_unmet_leg": None}


def _table(active=()):
    return [_row(c, "ACTIVE" if c in active else "INACTIVE", 1, 3) for c in "ABCDEFG"]


def test_posture_side():
    assert posture_side("TACTICAL_BRAVE") == "BULLISH"
    assert posture_side("TACTICAL_FEARFUL_STRATEGIC_BRAVE") == "BEARISH"
    assert posture_side("TACTICAL_TIGHT_MONEY") == "BEARISH"
    assert posture_side(None) == "NEUTRAL"


def test_bullish_posture_flips_to_bearish_combos_only_and_never_lists_b():
    out = build_flip_conditions(_table(active={"F"}), "TACTICAL_BRAVE", "EASY_MONEY")
    flip = {i["combo"] for i in out["flip"]}
    assert flip == {"C", "D", "E", "A"}
    assert all(i["would_push"] == "BEARISH" for i in out["flip"])
    assert "B" not in flip
    assert {i["combo"] for i in out["strengthen"]} == {"B", "A"}


def test_neutral_has_no_strengthen_key():
    out = build_flip_conditions(_table(), "NEUTRAL", "CONTESTED")
    assert "strengthen" not in out
    assert {i["combo"] for i in out["flip"]} == {"B", "F", "A", "C", "D", "E"}


def test_no_duration_in_items():
    out = build_flip_conditions(_table(), "NEUTRAL", None)
    assert "consecutive" not in str(out).lower().replace("4-friday", "")


def test_f_is_reclaim_not_level():
    # +3% week, above WMA, but prior week was also above: not a reclaim
    assert not evaluate_combo_f_at_date("d", 3.5, 30, True, was_below_prior_week=False)
    # reclaim week but only +1.5%: fails the weekly-gain leg
    assert not evaluate_combo_f_at_date("d", 1.5, 30, True, was_below_prior_week=True)
    # reclaim + 3% + CFTC <= 50
    assert evaluate_combo_f_at_date("d", 3.0, 50, True, was_below_prior_week=True)
    assert not evaluate_combo_f_at_date("d", 3.0, 51, True, was_below_prior_week=True)


def test_f_window_invalidated_only_by_weekly_close_below_50wma():
    """MR-052 (Rohit 28 May): F stays active for 26 weeks unless SPX closes a week back below the
    50WMA; nothing else (CFTC drifting up, a Combo B fire) cancels it."""
    from src.macro_intelligence.engine.combo_detector import evaluate_combo_f_window

    assert evaluate_combo_f_window(above_50wma=True, entry_gate_passes=False, episode_weeks=12)["status"] == "ACTIVE"
    assert evaluate_combo_f_window(above_50wma=False, entry_gate_passes=False, episode_weeks=12)["status"] == "INVALIDATED"
    assert evaluate_combo_f_window(above_50wma=True, entry_gate_passes=False, episode_weeks=27)["status"] == "EXPIRED"

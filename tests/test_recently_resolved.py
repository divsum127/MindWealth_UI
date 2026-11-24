"""macro_tasks 2b: Recently Resolved = 4 weeks or until re-fire, with date and days since."""

from src.macro_intelligence.engine.recently_resolved import build_recently_resolved


def _st(**kw):
    base = {k: "INACTIVE" for k in "ABCDEFG"}
    base.update(kw)
    return base


def test_f_expiry_listed_with_days_since():
    out = build_recently_resolved("2026-10-23", _st(F="EXPIRED"), last_active={"F": "2026-09-25"},
                                  f_episode_start="2026-04-03")
    assert out == [{"combo": "F", "resolution": "EXPIRED", "resolution_date": "2026-10-02", "days_since": 21,
                    "retained_until": "2026-10-30", "rule": "listed for 4 weeks or until the combo fires again"}]


def test_ages_out_after_four_weeks():
    out = build_recently_resolved("2026-11-02", _st(F="EXPIRED"), last_active={}, f_episode_start="2026-04-03")
    assert out == []


def test_drops_out_when_combo_fires_again():
    out = build_recently_resolved("2026-10-23", _st(F="ACTIVE"), last_active={}, f_episode_start="2026-04-03")
    assert out == []


def test_c_cancel_and_ended_combos():
    out = build_recently_resolved("2026-10-23", _st(), last_active={"E": "2026-10-09", "A": "2024-11-29"},
                                  c_cancel_date="2026-10-16")
    assert [(r["combo"], r["resolution"], r["days_since"]) for r in out] == [("C", "CANCELLED", 7), ("E", "ENDED", 14)]

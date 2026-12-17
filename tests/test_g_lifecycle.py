"""G1/G2 lifecycle (Rohit 30 Nov 2026) and NFCI tiers (decision 1). Pure functions, no DB writes."""

from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from src.macro_intelligence.engine import g_lifecycle as gl
from src.macro_intelligence.engine.percentiles import direction_label, nfci_is_tight, nfci_tier
from src.macro_intelligence.models import SignalTier


def _run(px, fire, **kw):
    dates = pd.bdate_range("2026-01-05", periods=len(px))
    params = gl.LifecycleParams(**kw)
    cards, days = gl.simulate(dates, np.array(px, dtype=float), np.array(fire, dtype=bool), params)
    return dates, cards, days


class TestLifecycle(unittest.TestCase):
    def test_fire_then_confirm_then_expire(self):
        n = 120
        px = [100.0] * n
        px[3:] = [94.0] * (n - 3)            # -6% on day 3 -> CONFIRMED
        fire = [False] * n
        fire[1] = True
        dates, cards, days = _run(px, fire)
        self.assertEqual(days[1].state, "ACTIVE")
        self.assertEqual(days[1].event, "FIRE")
        self.assertEqual(days[3].state, "CONFIRMED")
        self.assertEqual(days[3].event, "STATE_CHANGE")
        exp = dates[1] + pd.DateOffset(months=3)
        first_after = next(i for i, t in enumerate(dates) if t > exp)
        self.assertEqual(days[first_after].event, "EXPIRY")
        self.assertEqual(days[first_after].state, "RECENTLY_RESOLVED")
        self.assertEqual(cards[0].outcome, "CONFIRMED")
        self.assertAlmostEqual(cards[0].max_fall_pct, -6.0)

    def test_fail_goes_straight_to_recently_resolved_then_inactive(self):
        n = 60
        px = [100.0] * n
        px[5:] = [105.5] * (n - 5)
        fire = [False] * n
        fire[1] = True
        dates, cards, days = _run(px, fire)
        self.assertEqual(days[5].state, "RECENTLY_RESOLVED")
        self.assertEqual(cards[0].outcome, "FAILED")
        until = dates[5] + pd.Timedelta(weeks=4)
        later = next(i for i, t in enumerate(dates) if t > until)
        self.assertEqual(days[later].state, "INACTIVE")

    def test_refire_resets_clock_and_counts(self):
        n = 120
        px = [100.0] * n
        fire = [False] * n
        fire[1] = fire[2] = True          # one run
        fire[40] = True                    # fresh fire while ACTIVE -> re-fire
        dates, cards, days = _run(px, fire)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].refire_count, 1)
        self.assertEqual(days[40].event, "REFIRE")
        # Clock reset: still ACTIVE past 3 months from the first fire.
        exp_first = dates[1] + pd.DateOffset(months=3)
        i = next(i for i, t in enumerate(dates) if t > exp_first)
        self.assertEqual(days[i].state, "ACTIVE")

    def test_fire_during_recently_resolved_starts_new_card(self):
        n = 60
        px = [100.0] * n
        px[5:20] = [105.5] * 15
        fire = [False] * n
        fire[1] = True
        fire[10] = True
        _, cards, days = _run(px, fire)
        self.assertEqual(len(cards), 2)
        self.assertEqual(days[10].event, "FIRE")
        self.assertEqual(cards[1].trigger_close, 105.5)

    def test_barrier_and_history(self):
        px = np.array([100, 99, 96, 94.9, 100, 106], dtype=float)
        self.assertEqual(gl.barrier_outcome(px, 0, 5, 5, horizon=10), "down")
        self.assertEqual(gl.barrier_outcome(px, 3, 5, 5, horizon=10), "up")
        self.assertEqual(gl.barrier_outcome(px, 5, 5, 5, horizon=10), "pending")

    def test_build_signal_fields(self):
        n = 30
        px = [100.0] * n
        px[10:] = [94.0] * (n - 10)
        fire = [False] * n
        fire[2] = True
        dates, cards, days = _run(px, fire)
        sig = gl.build_signal(
            "G2", "Slow credit deterioration", dates=dates, px=np.array(px), cards=cards, days=days,
            legs_today=[{"leg": "VXTS", "value": 1.1, "gate": "< 1.05", "met": False}],
            evidence={"episodes": 14, "hits": 8, "hit_rate": 8 / 14, "base_rate": 0.3838, "p_value": 0.12,
                      "measure": "SPX fell 5% before rising 5% within 12M"},
            history=[], label="Better than normal, small sample", params=gl.LifecycleParams(), escalated_badge_enabled=True,
        )
        self.assertEqual(sig["state"], "CONFIRMED")
        self.assertEqual(sig["state_since"], dates[10].strftime("%Y-%m-%d"))
        self.assertEqual(sig["confirmed_date"], dates[10].strftime("%Y-%m-%d"))
        self.assertEqual(sig["trigger_spx_close"], 100.0)
        self.assertEqual(sig["spx_vs_trigger_pct"], -6.0)
        self.assertEqual(sig["up_level"], 105.0)
        self.assertEqual(sig["down_level"], 95.0)
        self.assertFalse(sig["escalated"])
        self.assertEqual(sig["evidence"]["provisional_text"], "Better than normal, small sample: 8 of 14 (57%) fell 5% before rising 5% within 12M vs 38% on a normal day")
        self.assertIn(sig["evidence"]["provisional_text"], sig["wording"])
        line = gl.active_items_line(sig)
        self.assertIn("PLAYED OUT", line)
        self.assertNotIn("CONFIRMED", line)
        self.assertIn("on screen until", line)
        self.assertEqual(sig["message"], "Already played out: for information only, see the record.")


class TestNfciTiers(unittest.TestCase):
    CFG = {"rare": {"high_pctile": 85, "tight_4wk_change": 0.075, "low_pctile": 15},
           "extreme": {"high_pctile": 95, "tight_4wk_change": 0.15, "low_pctile": 5}}

    def test_tight_by_speed(self):
        self.assertEqual(nfci_tier(self.CFG, 45.0, 0.075), (SignalTier.RARE, "UP"))
        self.assertEqual(nfci_tier(self.CFG, 45.0, 0.0749)[0], SignalTier.NORMAL)
        self.assertEqual(nfci_tier(self.CFG, 45.0, 0.15), (SignalTier.EXTREME, "UP"))

    def test_tight_by_level(self):
        self.assertEqual(nfci_tier(self.CFG, 85.0, 0.0), (SignalTier.RARE, "UP"))
        self.assertEqual(nfci_tier(self.CFG, 95.0, None), (SignalTier.EXTREME, "UP"))

    def test_easy_level_only(self):
        self.assertEqual(nfci_tier(self.CFG, 15.0, -0.3), (SignalTier.RARE, "DOWN"))
        self.assertEqual(nfci_tier(self.CFG, 5.0, 0.0), (SignalTier.EXTREME, "DOWN"))
        self.assertEqual(nfci_tier(self.CFG, 20.0, -0.5)[0], SignalTier.NORMAL)  # old 20th no longer RARE

    def test_e_leg_not_tight(self):
        self.assertFalse(nfci_is_tight(self.CFG, 50.2, 0.04))
        self.assertTrue(nfci_is_tight(self.CFG, 50.2, 0.08))
        self.assertFalse(nfci_is_tight(self.CFG, 10.0, 0.0))   # EASY is not tight

    def test_direction_labels(self):
        self.assertEqual(direction_label("CAPE", "UP"), "HIGH")
        self.assertEqual(direction_label("CAPE", "DOWN"), "LOW")
        self.assertEqual(direction_label("VXTS", "UP"), "STEEP")
        self.assertEqual(direction_label("VXTS", "DOWN"), "INVERTED")
        self.assertEqual(direction_label("NFCI", "UP"), "TIGHT")
        self.assertIsNone(direction_label("VIX", None))


class TestCotRelease(unittest.TestCase):
    def test_release_dates(self):
        from src.macro_intelligence.data.cot_release import public_as_of, release_date

        self.assertEqual(str(release_date("2026-11-24").date()), "2026-11-30")   # Thanksgiving
        self.assertEqual(str(release_date("2026-03-31").date()), "2026-04-03")   # Good Friday: CFTC open
        self.assertEqual(str(release_date("2026-06-16").date()), "2026-06-22")   # Juneteenth Fri
        s = pd.Series([1.0, 2.0], index=pd.to_datetime(["2026-03-24", "2026-03-31"]))
        # Good Friday: market shut, so the 3 Apr release is not public for the Thursday close.
        self.assertEqual(public_as_of(s, "2026-04-03").index[-1], pd.Timestamp("2026-03-24"))
        self.assertEqual(public_as_of(s, "2026-04-06").index[-1], pd.Timestamp("2026-03-31"))
        s2 = pd.Series([1.0, 2.0], index=pd.to_datetime(["2026-11-17", "2026-11-24"]))
        self.assertEqual(public_as_of(s2, "2026-11-27").index[-1], pd.Timestamp("2026-11-17"))
        self.assertEqual(public_as_of(s2, "2026-11-30").index[-1], pd.Timestamp("2026-11-24"))


class TestBannerAndAlerts(unittest.TestCase):
    SIG = {
        "G1": {"name": "Fast credit jump", "label": "context only, no edge shown", "event_today": "FIRE",
               "state": "ACTIVE", "refire_count": 0},
        "G2": {"name": "Slow credit deterioration", "label": "provisional", "event_today": "STATE_CHANGE",
               "state": "CONFIRMED", "refire_count": 1, "first_trigger_date": "2026-10-16",
               "trigger_spx_close": 7659.44, "spx_now": 7401.26, "spx_vs_trigger_pct": -3.37,
               "expiry_date": "2027-02-09", "wording": "G2 ..."},
    }

    def test_banner_skips_context_only_and_non_events(self):
        from src.macro_intelligence.engine.combo_cards import build_site_banner

        b = build_site_banner("2026-12-02", self.SIG, [])
        self.assertTrue(b["show"])
        self.assertEqual([i["kind"] for i in b["items"]], ["G2"])
        quiet = {k: {**v, "event_today": None} for k, v in self.SIG.items()}
        self.assertFalse(build_site_banner("2026-12-02", quiet, [])["show"])

    def test_alert_events_include_expiry_and_context_only(self):
        from src.macro_intelligence.output.tier_alerts import g_alert_events

        sig = {**self.SIG, "G2": {**self.SIG["G2"], "event_today": "EXPIRY", "outcome": "CONFIRMED"}}
        ev = g_alert_events({"g_signals": sig})
        self.assertEqual([(e["variant"], e["event"]) for e in ev], [("G1", "FIRE"), ("G2", "EXPIRY")])
        self.assertEqual(g_alert_events({"g_signals": {k: {**v, "event_today": None} for k, v in sig.items()}}), [])

    def test_banner_includes_expiry_as_state_change(self):
        from src.macro_intelligence.engine.combo_cards import build_site_banner

        sig = {"G1": {**self.SIG["G1"], "event_today": "EXPIRY"},
               "G2": {**self.SIG["G2"], "event_today": "EXPIRY", "outcome": "CONFIRMED"}}
        b = build_site_banner("2026-12-02", sig, [])
        self.assertEqual([(i["kind"], i["event"], i["detail_event"]) for i in b["items"]],
                         [("G2", "STATE_CHANGE", "EXPIRY")])   # G1 context only -> never bannered

    def test_state_display_uses_confirmed_date(self):
        sig = {"state": "CONFIRMED", "state_since": "2026-11-19", "first_trigger_date": "2026-10-16",
               "days_since_trigger": 47}
        txt = gl.state_display(sig)
        self.assertTrue(txt.startswith("PLAYED OUT 19 Nov"))
        self.assertIn("triggered 16 Oct (day 47)", txt)

    def test_outcome_window_of_g2(self):
        """G2 (7% / 6 months): a move after the 6-month window does not play the card out (10 Dec 2014)."""
        n = 200
        px = [100.0] * 140 + [92.0] * 60
        fire = [False] * n
        fire[1] = fire[60] = fire[120] = True
        dates = pd.bdate_range("2014-12-01", periods=n)
        p = gl.LifecycleParams(7, 7, 6, outcome_months=6)
        cards, _ = gl.simulate(dates, np.array(px), np.array(fire), p)
        self.assertIsNone(cards[0].confirm_day)
        cards, _ = gl.simulate(dates, np.array(px), np.array(fire), gl.LifecycleParams(7, 7, 6))
        self.assertEqual(cards[0].confirm_day, 140)


class TestCftcTierUnrounded(unittest.TestCase):
    def test_95_boundary(self):
        from src.macro_intelligence.engine.percentiles import evaluate_variable_tier

        cfg = {"rare": {"low_pctile": 15, "high_pctile": 85}, "extreme": {"low_pctile": 5, "high_pctile": 95}}
        self.assertEqual(evaluate_variable_tier("CFTC", cfg, -225274.0, 94.87)[0], SignalTier.RARE)
        self.assertEqual(evaluate_variable_tier("CFTC", cfg, -216621.7, 95.51)[0], SignalTier.EXTREME)


if __name__ == "__main__":
    unittest.main()

"""Combo D (recommended, Rohit 30 Nov decision 4): 2 of 3 {VXTS>=1.18, CFTC>=95, VIX<=15} AND SPX
within 2% of its 52-week high; D-confirmed: 3 of 3 {VXTS>=1.10, CFTC>=95, VIX<=18}."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from src.macro_intelligence.engine.combo_detector import (
    detect_named_combos,
    evaluate_combo_d_legs,
)


def _d_readings(
    vxts: float = 1.20,
    vix: float = 12.0,
    cftc_pctile: float = 96.0,
) -> dict:
    return {
        "VXTS": {"raw_value": vxts, "unconditional_pctile": 80, "signal_tier": "RARE", "direction": "UP"},
        "VIX": {"raw_value": vix, "unconditional_pctile": 20, "signal_tier": "NORMAL", "direction": "DOWN"},
        "CFTC": {
            "raw_value": 200000,
            "unconditional_pctile": cftc_pctile,
            "pctile_rank_3yr": cftc_pctile,
            "signal_tier": "RARE",
            "direction": "UP",
        },
    }


class TestComboDThresholds(unittest.TestCase):
    def setUp(self) -> None:
        p = patch("src.macro_intelligence.engine.combo_detector.spx_near_52w_high", return_value=True)
        self.near = p.start()
        self.addCleanup(p.stop)

    def test_evaluate_legs_3_of_3(self) -> None:
        passed, pending = evaluate_combo_d_legs(_d_readings())
        self.assertEqual(passed, ["VXTS", "VIX", "CFTC"])
        self.assertEqual(pending, [])

    def test_evaluate_legs_2_of_3(self) -> None:
        # VIX above max → pending; VXTS+CFTC still fire ACTIVE under 2-of-3
        passed, pending = evaluate_combo_d_legs(_d_readings(vix=20.0))
        self.assertEqual(passed, ["VXTS", "CFTC"])
        self.assertEqual(pending, ["VIX"])

    def test_legacy_gates_too_loose_do_not_fire(self) -> None:
        # Old CONFIG-style: VXTS 1.12, VIX 17, CFTC 86 — fails new gates
        readings = _d_readings(vxts=1.12, vix=17.0, cftc_pctile=86.0)
        fires = detect_named_combos("2026-01-02", readings)
        d = [f for f in fires if f.runic_combo == "D"]
        self.assertEqual(len(d), 0)

    def test_2_of_3_active(self) -> None:
        fires = detect_named_combos("2026-01-02", _d_readings(vix=20.0))
        d = [f for f in fires if f.runic_combo == "D"]
        self.assertEqual(len(d), 1)
        self.assertEqual(d[0].status, "ACTIVE")
        self.assertEqual(d[0].macro_regime["confirmed_legs"], ["VXTS", "CFTC"])

    def test_1_of_3_watch(self) -> None:
        fires = detect_named_combos("2026-01-02", _d_readings(vxts=1.05, vix=20.0, cftc_pctile=96.0))
        d = [f for f in fires if f.runic_combo == "D"]
        self.assertEqual(len(d), 1)
        self.assertEqual(d[0].status, "WATCH")
        self.assertEqual(d[0].macro_regime["confirmed_legs"], ["CFTC"])

    def test_vix_inclusive_max(self) -> None:
        # VIX == 15 should pass (≤ gate, raised from 13 on 30 Nov)
        passed, _ = evaluate_combo_d_legs(_d_readings(vix=15.0))
        self.assertIn("VIX", passed)
        passed, _ = evaluate_combo_d_legs(_d_readings(vix=15.01))
        self.assertNotIn("VIX", passed)

    def test_not_near_high_blocks_fire(self) -> None:
        self.near.return_value = False
        fires = detect_named_combos("2026-01-02", _d_readings(vix=20.0))
        d = [f for f in fires if f.runic_combo == "D"]
        self.assertEqual(d[0].status, "WATCH")
        self.assertIn("SPX near 52w high", d[0].macro_regime["pending_legs"])

    def test_cftc_9487_is_not_95(self) -> None:
        # 26 Nov reading 94.87 (shown rounded as 95th) fails the >= 95 leg; 95.51 passes.
        passed, _ = evaluate_combo_d_legs(_d_readings(cftc_pctile=94.87))
        self.assertNotIn("CFTC", passed)
        passed, _ = evaluate_combo_d_legs(_d_readings(cftc_pctile=95.51))
        self.assertIn("CFTC", passed)


class TestComboDConfirmed(unittest.TestCase):
    def setUp(self) -> None:
        p = patch("src.macro_intelligence.engine.combo_detector.spx_near_52w_high", return_value=False)
        p.start()
        self.addCleanup(p.stop)

    def _dc(self, **kw):
        fires = detect_named_combos("2026-01-02", _d_readings(**kw))
        return [f for f in fires if f.runic_combo == "D_CONF"]

    def test_three_of_three_fires(self) -> None:
        dc = self._dc(vxts=1.12, vix=17.9, cftc_pctile=96.0)
        self.assertEqual(dc[0].status, "ACTIVE")
        self.assertEqual(dc[0].macro_regime["confirmed_legs"], ["VXTS", "VIX", "CFTC"])

    def test_vix_18_4_misses(self) -> None:
        # 2 Dec 2026: D_CONF misses only on VIX 18.38 > 18.
        dc = self._dc(vxts=1.10, vix=18.38, cftc_pctile=95.5)
        self.assertEqual(dc[0].status, "WATCH")

    def test_not_tied_to_near_high(self) -> None:
        self.assertEqual(self._dc(vxts=1.10, vix=18.0, cftc_pctile=95.0)[0].status, "ACTIVE")


if __name__ == "__main__":
    unittest.main()

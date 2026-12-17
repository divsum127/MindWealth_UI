"""G1 / G2 (Rohit 30 Nov decision 5) replace the old G; checked daily."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.macro_intelligence.engine.combo_detector import detect_named_combos, evaluate_combo_g_legs


def _readings(vxts=0.99, vix=15.0):
    return {
        "VXTS": {"raw_value": vxts, "signal_tier": "NORMAL"},
        "VIX": {"raw_value": vix, "signal_tier": "NORMAL"},
        "HY": {"raw_value": 4.0, "signal_tier": "NORMAL", "direction": "UP"},
        "CFTC": {"raw_value": 0, "unconditional_pctile": 50, "signal_tier": "NORMAL"},
    }


class TestComboG(unittest.TestCase):
    def _fires(self, readings, hy4, hy13):
        with patch("src.macro_intelligence.engine.combo_detector._hy_4wk_change_bps", return_value=hy4), \
             patch("src.macro_intelligence.engine.combo_detector._hy_change_bps", return_value=hy13), \
             patch("src.macro_intelligence.engine.combo_detector.spx_near_52w_high", return_value=False):
            fires = detect_named_combos("2024-01-01", readings, persist_state=False)
        return {f.runic_combo for f in fires if f.runic_combo in ("G", "G1", "G2")}

    def test_both_fire_and_both_show(self) -> None:
        self.assertEqual(self._fires(_readings(vxts=0.99), 35.0, 45.0), {"G1", "G2"})

    def test_g2_only_between_1_00_and_1_05(self) -> None:
        self.assertEqual(self._fires(_readings(vxts=1.02), 35.0, 45.0), {"G2"})

    def test_old_g_gone(self) -> None:
        self.assertNotIn("G", self._fires(_readings(vxts=0.95), 35.0, 45.0))

    def test_vix_20_inclusive_vxts_strict(self) -> None:
        self.assertEqual(self._fires(_readings(vxts=0.99, vix=20.0), 35.0, 45.0), {"G1", "G2"})
        self.assertEqual(self._fires(_readings(vxts=1.05, vix=20.0), 35.0, 45.0), set())
        self.assertEqual(self._fires(_readings(vxts=0.99, vix=20.01), 35.0, 45.0), set())

    def test_hy_gates(self) -> None:
        self.assertEqual(self._fires(_readings(vxts=0.99), 29.9, 39.9), set())

    def test_leg_rows(self) -> None:
        legs = evaluate_combo_g_legs("G2", 1.046, 59.0, 19.96)
        self.assertTrue(all(leg["met"] for leg in legs))
        self.assertEqual([leg["gate"] for leg in legs], ["< 1.05", ">= +40bps", "<= 20"])


if __name__ == "__main__":
    unittest.main()

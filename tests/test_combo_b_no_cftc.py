"""Live Combo B without CFTC (Rohit 13 Dec 2026, point 2): named_combos.B.cftc_mode = flag."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.macro_intelligence import config as _config  # noqa: E402
from src.macro_intelligence.engine import combo_detector as cd  # noqa: E402

_VIX = {"raw_value": 30.0, "unconditional_pctile": 95.0}
_HY = {"raw_value": 5.2, "unconditional_pctile": 92.0}


def _b_fires(mode: str, readings: dict) -> list:
    cfg = copy.deepcopy(_config.load_config())
    cfg["named_combos"]["B"]["cftc_mode"] = mode
    with mock.patch.object(cd, "load_config", return_value=cfg):
        return [f for f in cd.detect_named_combos("2022-10-03", readings=readings, persist_state=False)
                if f.runic_combo == "B"]


class TestComboBNoCftc(unittest.TestCase):
    def test_flag_mode_fires_on_vix_and_hy_without_cftc(self) -> None:
        fires = _b_fires("flag", {"VIX": _VIX, "HY": _HY, "CFTC": {"raw_value": 1, "unconditional_pctile": 60.0}})
        self.assertEqual([f.status for f in fires], ["ACTIVE"])
        self.assertEqual(fires[0].var_ids, ["VIX", "HY"])
        self.assertFalse(fires[0].macro_regime["cftc_flag"])

    def test_flag_mode_needs_no_cftc_reading(self) -> None:
        fires = _b_fires("flag", {"VIX": _VIX, "HY": _HY})
        self.assertEqual([f.status for f in fires], ["ACTIVE"])

    def test_flag_mode_cftc_short_crowded_is_a_flag(self) -> None:
        fires = _b_fires("flag", {"VIX": _VIX, "HY": _HY, "CFTC": {"raw_value": 1, "unconditional_pctile": 5.0}})
        self.assertTrue(fires[0].macro_regime["cftc_flag"])
        self.assertIn("B with CFTC also met: 4 of 4", fires[0].macro_regime["cftc_flag_text"])

    def test_also_met_text_needs_b_itself(self) -> None:
        hy_low = {"raw_value": 3.5, "unconditional_pctile": 92.0}
        fires = _b_fires("flag", {"VIX": _VIX, "HY": hy_low, "CFTC": {"raw_value": 1, "unconditional_pctile": 5.0}})
        self.assertEqual(fires[0].status, "WATCH")
        self.assertIsNone(fires[0].macro_regime["cftc_flag_text"])

    def test_config_is_the_rule_rohit_set_on_13_dec(self) -> None:
        self.assertEqual(_config.load_config()["named_combos"]["B"]["cftc_mode"], "flag")

    def test_card_grade_and_caveat(self) -> None:
        from src.macro_intelligence.engine.combo_cards import build_combo_cards

        card = build_combo_cards()["B"]
        self.assertEqual(card["label"], "Better than normal, small sample")
        self.assertEqual(card["provisional_text"], "Better than normal, small sample: 7 of 8 (88%) up at 3M vs 75% on a normal day")
        self.assertIn("No edge before 2009 without CFTC", card["evidence_note"])

    def test_flag_mode_one_leg_is_watch(self) -> None:
        hy_low = {"raw_value": 3.5, "unconditional_pctile": 92.0}
        fires = _b_fires("flag", {"VIX": _VIX, "HY": hy_low})
        self.assertEqual([(f.status, f.macro_regime["pending_legs"]) for f in fires], [("WATCH", ["HY"])])

    def test_gate_mode_still_needs_cftc(self) -> None:
        fires = _b_fires("gate", {"VIX": _VIX, "HY": _HY, "CFTC": {"raw_value": 1, "unconditional_pctile": 60.0}})
        self.assertEqual([f.status for f in fires], ["WATCH"])


if __name__ == "__main__":
    unittest.main()

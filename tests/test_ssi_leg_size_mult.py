"""Per-leg SSI size multiplier follows Layer 2's confirmed side (Rohit 12 Oct 2026, item 16)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.sentiment_superindex.engine.positioning import _leg_size_mult

MULTS = {"CONFIRMED": 1.2, "PARTIAL": 1.0, "UNCONFIRMED": 0.8}


class TestLegSizeMult(unittest.TestCase):
    def test_confirmed_side_gets_boost(self) -> None:
        self.assertEqual(_leg_size_mult("SHORT", True, "SHORT_CONFIRMED", MULTS, coverage_ok=True), 1.2)
        self.assertEqual(_leg_size_mult("LONG", True, "LONG_CONFIRMED", MULTS, coverage_ok=True), 1.2)

    def test_opposite_confirmation_cuts_not_boosts(self) -> None:
        self.assertEqual(_leg_size_mult("LONG", True, "SHORT_CONFIRMED", MULTS, coverage_ok=True), 0.8)

    def test_inactive_leg_is_neutral(self) -> None:
        self.assertEqual(_leg_size_mult("SHORT", False, "UNCONFIRMED", MULTS, coverage_ok=True), 1.0)

    def test_contested_and_incomplete_coverage(self) -> None:
        self.assertEqual(_leg_size_mult("LONG", True, "CONTESTED", MULTS, coverage_ok=True), 1.0)
        self.assertEqual(_leg_size_mult("LONG", True, "LONG_CONFIRMED", MULTS, coverage_ok=False), 1.0)


if __name__ == "__main__":
    unittest.main()

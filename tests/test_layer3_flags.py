"""Layer 3 CFTC flag enrichment for sentiment/layers API."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from api.services.reports_service import _layer3_flags, sentiment_layers


class TestLayer3Flags(unittest.TestCase):
    def test_layer3_flags_liquidity_exit(self):
        flags = _layer3_flags({
            "fm_pctile": 93.0,
            "rm_pctile": 28.0,
            "squeeze_setup": False,
            "liquidity_exit": True,
            "positioning_pattern": "liquidity_exit",
            "pattern_label": "Liquidity Exit",
            "plain_english": "Real money exiting; fast money still crowded long",
        })
        # Updated 2026-09-03. These used to assert the flags came through as booleans. Sign-off
        # on both patterns has been held since 2026-08-04 (sheet row 74), so while
        # `cftc.positioning_patterns_signoff` is `held` the API publishes None with the reason
        # attached rather than a verdict computed at thresholds Rohit sir rejected. None rather
        # than False on purpose: `False` asserts "no liquidity exit today", which is a claim an
        # unapproved threshold cannot support.
        # Rohit 17 Dec 3g: liquidity exit is published PROVISIONAL; squeeze stays held.
        self.assertTrue(flags["liquidity_exit"])
        self.assertIsNone(flags["squeeze_setup"])
        self.assertEqual(flags["positioning_pattern"], "liquidity_exit")
        self.assertEqual(flags["pattern_signoff"]["status"], "HELD")
        self.assertEqual(flags["pattern_signoff"]["per_pattern"]["liquidity_exit"], "PROVISIONAL")
        self.assertEqual(flags["pattern_label"], "Liquidity Exit (provisional)")
        # The percentiles are facts, not a pattern claim, so they still come through.
        self.assertEqual(flags["fm_pctile"], 93.0)
        self.assertEqual(flags["rm_pctile"], 28.0)

    @patch("api.services.reports_service.load_positioning")
    @patch("api.services.reports_service.latest_sentiment_signals")
    def test_sentiment_layers_exposes_layer3_flags(self, mock_signals, mock_pos):
        mock_signals.return_value = {"records": [], "report_date": "2026-08-07"}
        mock_pos.return_value = {
            "ssi_level": 0.4,
            "layers": {},
            "inputs": {
                "layer3_cftc": {
                    "fm_pctile": 93.0,
                    "rm_pctile": 28.0,
                    "squeeze_setup": False,
                    "liquidity_exit": True,
                    "positioning_pattern": "liquidity_exit",
                    "pattern_label": "Liquidity Exit",
                },
            },
        }
        out = sentiment_layers()
        # Suppressed while sign-off is held — see the note above.
        self.assertTrue(out["layer3_flags"]["liquidity_exit"])  # provisional since 17 Dec
        self.assertEqual(out["layer3_flags"]["pattern_signoff"]["status"], "HELD")
        self.assertEqual(out["layer3_flags"]["fm_pctile"], 93.0)


if __name__ == "__main__":
    unittest.main()

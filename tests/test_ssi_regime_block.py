"""Tests for Layer 4 regime block in positioning.json."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from src.sentiment_superindex.engine.regime_block import build_regime_block


class TestRegimeBlock(unittest.TestCase):
    def test_build_regime_block_shape(self) -> None:
        with patch(
            "src.sentiment_superindex.engine.regime_block._var_map_from_runic",
            return_value={
                "VIX": {"pctile_3yr": 25.0},
                "HY": {"current": 2.5},
            },
        ), patch(
            "src.sentiment_superindex.engine.regime_block._trend_regime_label",
            return_value=("ABOVE_MA200", {"above_ma200": True}),
        ):
            block = build_regime_block(1.2)
        self.assertEqual(block["vix_regime"], "LOW_VOL")
        self.assertEqual(block["trend_regime"], "ABOVE_MA200")
        self.assertEqual(block["credit_regime"], "BENIGN")
        self.assertEqual(block["size_mult"], 1.2)


if __name__ == "__main__":
    unittest.main()


class TestRegimeBlockNotStampedOnHistory(unittest.TestCase):
    """Backdated payloads must not carry today's regime labels.

    `build_regime_block` has no `as_of` — it reads the current Runic variable map and the latest
    cached SPX close. Before the guard, every row `rebuild_ssi_history.py` wrote back to 2015
    carried 2026's `NORMAL / ABOVE_MA200 / BENIGN`, which is look-ahead for anyone joining the
    stored history to forward returns.
    """

    def test_historical_date_gets_no_regime_labels(self) -> None:
        from src.sentiment_superindex.engine.positioning import _regime_block_for

        block = _regime_block_for("2015-02-02", 1.2)
        self.assertFalse(block["available"])
        self.assertIn("backdated", block["reason"])
        for leaked in ("vix_regime", "trend_regime", "credit_regime"):
            self.assertNotIn(leaked, block)
        self.assertEqual(block["size_mult"], 1.2)

    def test_today_still_gets_the_live_block(self) -> None:
        from unittest.mock import patch

        from src.sentiment_superindex.engine import positioning as P

        # "Today" is the latest completed NYSE session (the close the nightly reads), not the
        # calendar day the job runs on (2026-12-06, bug 4).
        today = P.latest_completed_session()
        with patch.object(P, "build_regime_block", return_value={"vix_regime": "NORMAL"}) as mock:
            block = P._regime_block_for(today, 1.0)
        mock.assert_called_once_with(1.0)
        self.assertEqual(block["vix_regime"], "NORMAL")
        # Live evaluation is stamped so a stored row can prove it is point-in-time (2026-11-23).
        self.assertIs(block["evaluated_live"], True)
        self.assertEqual(block["evaluated_on"], today)

    def test_latest_completed_session_is_the_close_the_nightly_reads(self) -> None:
        from datetime import datetime, timezone

        from src.sentiment_superindex.engine.positioning import latest_completed_session as f

        def at(iso: str) -> str:
            return f(datetime.fromisoformat(iso).replace(tzinfo=timezone.utc))

        self.assertEqual(at("2026-12-04T08:00"), "2026-12-03")  # Fri 04:00 ET -> Thu close
        self.assertEqual(at("2026-12-07T08:00"), "2026-12-04")  # Mon -> Fri close
        self.assertEqual(at("2026-11-27T08:00"), "2026-11-25")  # Thanksgiving skipped
        self.assertEqual(at("2026-12-04T21:40"), "2026-12-04")  # after the close settles

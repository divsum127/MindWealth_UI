"""Combo C cancel counter."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.macro_intelligence.db.connection import get_connection, init_db
from src.macro_intelligence.engine.combo_c_cancel import run_combo_c_cancel_check
from src.macro_intelligence.data.bls_pull import ingest_cpi_release


class TestComboCCancel(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._db = Path(self._tmp.name) / "runic.db"
        self._db_patch = patch(
            "src.macro_intelligence.db.connection.db_path", return_value=self._db
        )
        self._db_patch.start()
        init_db(self._db)
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE combo_c_cancel
                SET wti_potential_week=0, active=1, cancel_date=NULL,
                    last_check_date=NULL, cpi_leg_passed=NULL
                WHERE id=1
                """
            )
            conn.commit()
        ingest_cpi_release("2026-05-20", 0.1, 0.3)

    def tearDown(self) -> None:
        self._db_patch.stop()
        self._tmp.cleanup()

    def test_wti_ok_increments_week_on_friday(self) -> None:
        r = run_combo_c_cancel_check("2026-05-22", wti_4wk_pct=2.0, combo_c_active=True)
        self.assertEqual(r["wti_potential_week"], 1)
        self.assertFalse(r["cancelled"])

    def test_fail_resets_counter(self) -> None:
        run_combo_c_cancel_check("2026-05-22", wti_4wk_pct=2.0, combo_c_active=True)
        r = run_combo_c_cancel_check("2026-05-29", wti_4wk_pct=8.0, combo_c_active=True)
        self.assertEqual(r["wti_potential_week"], 0)


    # macro_tasks 2d: data-leg pairing (Named Combos v2 steps 1-6 + same-Friday rule).
    def _cpi(self, date: str, actual: float, consensus: float, rtype: str = "CPI") -> None:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO pending_releases (release_type, release_date, actual, consensus, surprise_pp) "
                "VALUES (?, ?, ?, ?, ?)",
                (rtype, date, actual, consensus, round(actual - consensus, 4)),
            )

    def test_friday_release_governs_same_friday(self) -> None:
        from src.macro_intelligence.engine.combo_c_cancel import data_leg_for_check

        self._cpi("2026-09-11", 0.4, 0.3)  # Friday, hot
        ok, basis = data_leg_for_check("2026-09-11")
        self.assertFalse(ok)
        self.assertEqual(basis["release_date"], "2026-09-11")

    def test_midweek_release_pairs_with_that_friday_only(self) -> None:
        from src.macro_intelligence.engine.combo_c_cancel import data_leg_for_check

        self._cpi("2026-10-14", 0.7, 0.6)  # Wednesday, hot
        self.assertFalse(data_leg_for_check("2026-10-16")[0])
        ok, basis = data_leg_for_check("2026-10-23")  # next Friday: no CPI that week
        self.assertTrue(ok)
        self.assertIsNone(basis["release_type"])

    def test_saturday_release_pairs_with_next_friday(self) -> None:
        from src.macro_intelligence.engine.combo_c_cancel import data_leg_for_check

        self._cpi("2026-10-17", 0.7, 0.6)  # Saturday after Fri 16 Oct
        self.assertTrue(data_leg_for_check("2026-10-16")[0])
        self.assertFalse(data_leg_for_check("2026-10-23")[0])

    def test_ppi_used_only_without_cpi(self) -> None:
        from src.macro_intelligence.engine.combo_c_cancel import data_leg_for_check

        self._cpi("2026-10-21", 0.5, 0.2, rtype="PPI")
        self.assertFalse(data_leg_for_check("2026-10-23")[0])
        self._cpi("2026-10-22", 0.1, 0.2)  # CPI same week, not hot -> CPI wins
        self.assertTrue(data_leg_for_check("2026-10-23")[0])


if __name__ == "__main__":
    unittest.main()

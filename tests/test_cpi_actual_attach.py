"""CPI actuals attach to the real scheduled release, never to a today-dated row (Rohit 15 Oct 2d)."""

import sqlite3
import unittest
from contextlib import contextmanager
from unittest.mock import patch

from src.macro_intelligence.data import bls_pull


def _conn_factory(conn):
    @contextmanager
    def _cm():
        yield conn
        conn.commit()

    return _cm


class AttachCpiActualTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """CREATE TABLE pending_releases (release_id INTEGER PRIMARY KEY, release_type TEXT,
            release_date TEXT, actual REAL, consensus REAL, surprise_pp REAL, source TEXT,
            applied INTEGER DEFAULT 0, created_at TEXT, UNIQUE(release_type, release_date))"""
        )
        self.conn.execute(
            "INSERT INTO pending_releases (release_type, release_date, consensus, source) VALUES ('CPI','2026-10-14',0.6,'te')"
        )
        cf = _conn_factory(self.conn)
        for target in (
            "src.macro_intelligence.data.bls_pull.get_connection",
            "src.macro_intelligence.data.macro_calendar.get_connection",
        ):
            p = patch(target, cf)
            p.start()
            self.addCleanup(p.stop)

    def _rows(self):
        return [dict(r) for r in self.conn.execute("SELECT release_date, actual, consensus FROM pending_releases ORDER BY release_date")]

    def test_attaches_rounded_actual_to_scheduled_release(self):
        with patch("src.macro_intelligence.data.bls_pull.datetime") as dt:
            dt.now.return_value.strftime.return_value = "2026-10-15"
            got = bls_pull._attach_cpi_actual(2026, 9, 0.6485, "BLS")
        self.assertEqual(got, "2026-10-14")
        rows = self._rows()
        self.assertEqual(len(rows), 1)  # no today-dated row
        self.assertEqual(rows[0]["actual"], 0.6)
        self.assertEqual(rows[0]["consensus"], 0.6)

    def test_no_scheduled_release_writes_nothing(self):
        with patch("src.macro_intelligence.data.bls_pull.datetime") as dt:
            dt.now.return_value.strftime.return_value = "2026-10-15"
            self.assertIsNone(bls_pull._attach_cpi_actual(2026, 10, 0.3, "BLS"))
        self.assertEqual(len(self._rows()), 1)


if __name__ == "__main__":
    unittest.main()

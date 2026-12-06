"""Regression coverage for stale out-of-index rows in SSI history rebuilds."""

from __future__ import annotations

from unittest.mock import patch

from scripts.rebuild_ssi_history import _prune_obsolete_rows
from src.sentiment_superindex.db.connection import get_connection, init_db


def test_prune_obsolete_rows_only_deletes_dates_inside_exact_rebuild_range(tmp_path) -> None:
    database = tmp_path / "ssi.db"
    init_db(database)
    with get_connection(database) as conn:
        conn.executemany(
            "INSERT INTO ssi_daily (date, ssi_level, payload_json) VALUES (?, 0.0, ?)",
            [
                ("2026-09-03", "{}"),
                ("2026-09-04", "{}"),
                ("2026-09-07", "{}"),  # holiday row absent from rebuilt engine dates
                ("2026-09-08", "{}"),
                ("2026-09-09", "{}"),
            ],
        )

    with patch("src.sentiment_superindex.db.connection.db_path", return_value=database):
        removed = _prune_obsolete_rows(["2026-09-04", "2026-09-08"])

    with get_connection(database) as conn:
        remaining = [row["date"] for row in conn.execute("SELECT date FROM ssi_daily ORDER BY date")]

    assert removed == 1
    assert remaining == ["2026-09-03", "2026-09-04", "2026-09-08", "2026-09-09"]

"""Combo C may persist only after a genuine hot-CPI three-leg entry."""

from __future__ import annotations

from unittest.mock import patch

from src.macro_intelligence.db.connection import get_connection, init_db
from src.macro_intelligence.engine.combo_detector import (
    _activate_combo_c_episode,
    _combo_c_episode_start,
    _combo_c_still_active,
)


def test_legacy_active_flag_without_valid_entry_cannot_persist(tmp_path) -> None:
    db = tmp_path / "runic.db"
    init_db(db)
    with patch("src.macro_intelligence.db.connection.db_path", return_value=db):
        with get_connection() as conn:
            conn.execute(
                "UPDATE combo_c_cancel SET active=1, entry_date=NULL WHERE id=1"
            )
        assert _combo_c_still_active() is False
        assert _combo_c_episode_start("2026-09-04") is None


def test_valid_three_leg_entry_records_episode_and_allows_persistence(tmp_path) -> None:
    db = tmp_path / "runic.db"
    init_db(db)
    with patch("src.macro_intelligence.db.connection.db_path", return_value=db):
        _activate_combo_c_episode("2026-09-04")
        assert _combo_c_still_active() is True
        assert _combo_c_episode_start("2026-09-11") == "2026-09-04"


def _c_entry_readings() -> dict:
    return {
        "WTI": {"raw_value": 10.6, "direction": "UP"},
        "CPI": {"raw_value": 0.2, "direction": "UP"},
        "WALCL": {"raw_value": -0.82, "direction": "DOWN"},
    }


def test_replay_does_not_touch_live_c_state(tmp_path) -> None:
    """5 Nov: a 4 Nov replay left combo_c_cancel active from 2024-03-01, so the live page showed C
    ACTIVE for 140 weeks with no leg met. Past-date detection must not write or read that row."""
    from src.macro_intelligence.engine.combo_detector import detect_named_combos

    db = tmp_path / "runic.db"
    init_db(db)
    with patch("src.macro_intelligence.db.connection.db_path", return_value=db):
        fires = detect_named_combos("2024-03-01", _c_entry_readings(), persist_state=False)
        assert any(f.runic_combo == "C" for f in fires)  # entry week still detected
        assert _combo_c_still_active() is False           # live state untouched
        _activate_combo_c_episode("2024-03-01")
        later = detect_named_combos("2024-06-07", {}, persist_state=False)
        assert not any(f.runic_combo == "C" for f in later)  # no persistence off the live row

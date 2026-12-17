"""Rohit 11 Dec point 11: nightly stays at 4:30 PM New York across DST, and the chain logs its stages."""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("run_macro_nightly", ROOT / "scripts" / "run_macro_nightly.py")
runner = importlib.util.module_from_spec(_spec)
sys.modules["run_macro_nightly"] = runner
_spec.loader.exec_module(runner)


@pytest.mark.parametrize(
    "utc, expected",
    [
        (datetime(2026, 12, 18, 21, 30, tzinfo=timezone.utc), True),   # EST: 16:30 ET
        (datetime(2026, 12, 18, 20, 30, tzinfo=timezone.utc), False),  # EST: 15:30 ET
        (datetime(2027, 3, 12, 21, 30, tzinfo=timezone.utc), True),    # last Friday before the change
        (datetime(2027, 3, 15, 20, 30, tzinfo=timezone.utc), True),    # EDT from 14 Mar 2027: 16:30 ET
        (datetime(2027, 3, 15, 21, 30, tzinfo=timezone.utc), False),   # EDT: 17:30 ET, skip
        (datetime(2027, 11, 8, 21, 30, tzinfo=timezone.utc), True),    # back to EST on 7 Nov 2027
    ],
)
def test_exactly_one_utc_slot_is_430_pm_new_york(utc, expected):
    assert runner.et_slot_ok("16:30", now=utc) is expected


def test_stage_log_records_timing_and_errors(tmp_path, monkeypatch):
    from src.macro_intelligence.jobs import stage_log

    log = tmp_path / "stages.jsonl"
    monkeypatch.setattr(stage_log, "STAGE_LOG", log)
    run_id = stage_log.start_run("nightly", as_of="2026-12-16")
    with stage_log.stage("claude_regime") as info:
        info["model"] = "test"
    with pytest.raises(RuntimeError):
        with stage_log.stage("email_report"):
            raise RuntimeError("smtp down")
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert [r["stage"] for r in rows] == ["nightly:start", "claude_regime", "email_report"]
    assert {r["run_id"] for r in rows} == {run_id}
    assert rows[1]["status"] == "ok" and rows[1]["model"] == "test" and "seconds" in rows[1]
    assert rows[2]["status"] == "error" and "smtp down" in rows[2]["error"]

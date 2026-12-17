"""Fast tests: empty-CSV read no longer crashes; freshness check flags stale/degraded data."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from src.utils.atomic_io import read_csv_optional_locked

_spec = importlib.util.spec_from_file_location(
    "check_data_freshness", Path(__file__).resolve().parent.parent / "scripts" / "check_data_freshness.py"
)
cdf = importlib.util.module_from_spec(_spec)
sys.modules["check_data_freshness"] = cdf
_spec.loader.exec_module(cdf)


def test_one_byte_csv_reads_as_empty_frame(tmp_path):
    p = tmp_path / "2026-12-08_claude_signals_report.csv"
    p.write_text("\n")
    assert read_csv_optional_locked(p).empty


def _tree(root: Path, date: str, claude: str):
    us = root / "trade_store" / "US"
    us.mkdir(parents=True)
    (us / f"{date}_outstanding_signal.csv").write_text("a\n1\n")
    (us / f"{date}_new_signal.csv").write_text("a\n1\n")
    (us / f"{date}_claude_signals_report.txt").write_text(claude)
    (root / "conviction_store" / "daily" / date).mkdir(parents=True)


def test_clean_tree_passes(tmp_path):
    _tree(tmp_path, "2026-12-08", "ok <surface_json>{}</surface_json>")
    assert cdf.check("2026-12-08", tmp_path) == []


def test_stale_and_degraded_flagged(tmp_path):
    _tree(tmp_path, "2026-12-03", "4 of 8 groups returned. Results 3 failed (stop_reason=max_tokens) <surface_json>[")
    msgs = " | ".join(cdf.check("2026-12-04", tmp_path))
    assert "outstanding_signal report is dated 2026-12-03" in msgs
    assert "Claude signals report text for 2026-12-04 is missing" in msgs
    assert "Conviction daily snapshot is dated 2026-12-03" in msgs


def test_cut_off_surface_json_flagged(tmp_path):
    _tree(tmp_path, "2026-12-08", "fine <surface_json>[{\"a\":1},")
    assert any("cut off" in m for m in cdf.check("2026-12-08", tmp_path))


def test_truncated_group_outputs_flagged(tmp_path):
    _tree(tmp_path, "2026-12-10", "Group 2 and Group 4 outputs were truncated upstream. <surface_json>{}</surface_json>")
    assert any("truncated" in m for m in cdf.check("2026-12-10", tmp_path))


def test_last_completed_session_skips_weekend():
    from datetime import datetime, timezone
    assert cdf.last_completed_session(datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc)) == "2026-12-04"
    assert cdf.last_completed_session(datetime(2026, 12, 9, 5, 45, tzinfo=timezone.utc)) == "2026-12-08"


def test_empty_looking_pdf_flagged():
    ok = "Best available 5 Direction 5 / 0 Top composite 83 Page 1 of 11 Tier C review"
    empty = "Shortlisted 0 Direction 0/0 Top composite No signal Page 1 of 8 Tier C review"
    assert cdf.pdf_text_problems(ok) == []
    assert any("0 signals" in p for p in cdf.pdf_text_problems(empty))


def test_missing_pdf_flagged(tmp_path):
    assert "missing" in cdf.check_pdf("2026-12-11", tmp_path)[0]


def test_blank_analysed_tile_flagged():
    blank = "Analysed      Best available\n\n   —             5\nPage 1 of 10 Tier C review"
    filled = "Analysed      Best available\n\n   71            5\nPage 1 of 10 Tier C review"
    assert any("analysed" in p for p in cdf.pdf_text_problems(blank))
    assert cdf.pdf_text_problems(filled) == []


@pytest.mark.parametrize(
    "argv, problems, code, emails",
    [
        (["--dry-run"], ["stale"], 1, 0),
        (["--dry-run"], [], 0, 0),
        ([], ["stale"], 1, 1),
        ([], [], 0, 0),
    ],
)
def test_dry_run_never_emails(monkeypatch, capsys, argv, problems, code, emails):
    sent, ran = [], []
    monkeypatch.setattr(cdf, "last_completed_session", lambda: "2026-12-08")
    monkeypatch.setattr(cdf, "check", lambda session: ran.append("data") or list(problems))
    monkeypatch.setattr(cdf, "check_pdf", lambda session: ran.append("pdf") or [])
    monkeypatch.setattr(cdf, "send_alert", sent.append)
    assert cdf.main(argv) == code
    assert ran == ["data", "pdf"]
    assert len(sent) == emails
    assert ("STALE" if problems else "OK: data current") in capsys.readouterr().out

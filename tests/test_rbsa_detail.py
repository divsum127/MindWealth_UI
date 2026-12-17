"""Rohit 17 Dec item 4c: RBSA sign check against the hand-kept bank CTA log."""

import pandas as pd

from src.sentiment_superindex.data.rbsa_detail import sign_check


def _log(tmp_path, rows):
    p = tmp_path / "cta.csv"
    pd.DataFrame(rows, columns=["date", "source", "usd_bn", "sign", "note", "entered_by"]).to_csv(p, index=False)
    return p


def test_suspect_after_three_weeks_against_both_banks(tmp_path):
    log = _log(tmp_path, [
        ("2026-11-20", "Goldman", -14, -1, "", "hand"),
        ("2026-11-20", "Nomura", -9, -1, "", "hand"),
    ])
    rbsa = pd.Series(0.12, index=pd.bdate_range("2026-11-02", "2026-12-16"))
    out = sign_check("2026-12-16", path=log, rbsa=rbsa)
    assert out["suspect"] is True and out["streak_weeks"] >= 3
    assert out["text"].startswith("SUSPECT")


def test_one_bank_agreeing_is_fine(tmp_path):
    log = _log(tmp_path, [
        ("2026-11-20", "Goldman", -14, -1, "", "hand"),
        ("2026-11-20", "Nomura", 5, 1, "", "hand"),
    ])
    rbsa = pd.Series(0.12, index=pd.bdate_range("2026-11-02", "2026-12-16"))
    assert sign_check("2026-12-16", path=log, rbsa=rbsa)["suspect"] is False


def test_one_bank_logged_cannot_be_suspect(tmp_path):
    log = _log(tmp_path, [("2026-11-20", "Goldman", -14, -1, "", "hand")])
    rbsa = pd.Series(0.12, index=pd.bdate_range("2026-11-02", "2026-12-16"))
    out = sign_check("2026-12-16", path=log, rbsa=rbsa)
    assert out["suspect"] is False
    assert "Nomura not logged" in out["text"]


def test_no_log_says_so(tmp_path):
    out = sign_check("2026-12-16", path=tmp_path / "missing.csv", rbsa=pd.Series(dtype=float))
    assert out["status"] == "no_bank_data"

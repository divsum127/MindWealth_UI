"""With-and-without-COT figures (Rohit 2 Dec 2026 page review, confirmed again 14 Dec)."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from unittest.mock import patch

import pytest

from src.sentiment_superindex.engine import without_cot as W


def _payload(l1, l2, rbsa, l1_eff=0.40):
    return json.dumps({"layers": {
        "layer1": {"score": l1, "weight": 0.40, "effective_weight": l1_eff},
        "layer2": {"score": l2, "weight": 0.35, "effective_weight": 0.35},
        "layer3": {"score": 0.718, "weight": 0.25, "components": {"rbsa_cta": {"norm": rbsa}}},
    }})


def _db(tmp_path, rows):
    path = tmp_path / "ssi.db"
    con = sqlite3.connect(path)
    con.execute("create table ssi_daily (date text primary key, ssi_level real, "
                "ssi_percentile_5y real, payload_json text)")
    con.executemany("insert into ssi_daily values (?,?,?,?)", rows)
    con.commit()
    con.close()
    return path


def test_reproduces_rohits_own_arithmetic(tmp_path) -> None:
    """0.40 x -0.603 + 0.35 x -0.093 + 0.25 x 0.718 = -0.094; without Layer 3 about -0.37."""
    path = _db(tmp_path, [("2026-12-01", -0.094, 45.0, _payload(-0.603, -0.093, 0.5))])
    out = W.without_cot_figures("2026-12-01", path=path)
    assert out["without_layer3"]["level"] == pytest.approx(-0.365, abs=0.001)
    expected = (0.40 * -0.603 + 0.35 * -0.093 + 0.0375 * 0.5) / 0.7875
    assert out["without_cot"]["level"] == pytest.approx(expected, abs=1e-4)
    assert out["cot_effect_on_level"] == pytest.approx(-0.094 - expected, abs=1e-4)


def test_short_history_gives_no_percentile_rather_than_a_made_up_one(tmp_path) -> None:
    path = _db(tmp_path, [("2026-12-01", -0.094, 45.0, _payload(-0.603, -0.093, 0.5))])
    assert W.without_cot_figures("2026-12-01", path=path)["without_cot"]["percentile_5y"] is None


def test_each_cut_is_ranked_on_its_own_history(tmp_path) -> None:
    end = date(2026, 12, 1)
    rows = [((end - timedelta(days=300 - i)).isoformat(), 0.0, 50.0, _payload(1.0, 1.0, 1.0))
            for i in range(300)]
    rows.append((end.isoformat(), 0.0, 50.0, _payload(-1.0, -1.0, -1.0)))
    out = W.without_cot_figures(end.isoformat(), path=_db(tmp_path, rows))
    assert out["without_cot"]["history_days"] == 301
    assert out["without_cot"]["percentile_5y"] == pytest.approx(100 / 301, abs=0.01)


def test_partial_layer1_uses_effective_weight_over_nominal(tmp_path) -> None:
    path = _db(tmp_path, [("2026-12-01", 0, 50, _payload(-1.0, 0.0, None, l1_eff=0.30))])
    out = W.without_cot_figures("2026-12-01", path=path)
    assert out["without_layer3"]["level"] == pytest.approx(-0.30 / 0.75)
    assert out["without_cot"]["level"] is None  # no RBSA: say nothing, do not call it zero


def test_missing_row_or_db_is_none(tmp_path) -> None:
    path = _db(tmp_path, [("2026-12-01", 0, 50, _payload(0, 0, 0))])
    assert W.without_cot_figures("2026-12-02", path=path) is None
    assert W.without_cot_figures(None, path=path) is None
    assert W.without_cot_figures("2026-12-01", path=tmp_path / "nope.db") is None


def test_endpoint_survives_a_failed_comparison() -> None:
    from api.services import reports_service as R

    with patch.object(W, "without_cot_figures", side_effect=RuntimeError("boom")):
        assert R._cot_comparison({"date": "2026-12-11"}) is None

"""Daily / weekly / total SSI scores (Rohit 5 Nov 2026) and SKEW as information only (19 Oct, item 22)."""

from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd
import pytest

from src.sentiment_superindex.db import connection
from src.sentiment_superindex.engine.superindex import (
    _build_layer,
    build_superindex,
    split_scores,
)


def _layer(score, share=1.0):
    return {"score": score, "signal_coverage": {"layer_share": share}}


WEIGHTS = {"layer1": 0.40, "layer2": 0.35, "layer3": 0.25}


def test_daily_is_layer2_weekly_is_layers_1_and_3_total_is_the_composite() -> None:
    layers = {"layer1": _layer(-0.5, 0.75), "layer2": _layer(0.4), "layer3": _layer(0.2)}
    out = split_scores(layers, WEIGHTS, ssi_level=0.123)
    assert out["daily"] == pytest.approx(0.4)
    # Same arithmetic as the composite: weight x layer_share x score over the nominal weights.
    assert out["weekly"] == pytest.approx((0.40 * 0.75 * -0.5 + 0.25 * 0.2) / 0.65)
    assert out["total"] == 0.123


def test_a_suppressed_layer_drops_out_of_its_group_and_an_empty_group_is_null() -> None:
    layers = {"layer1": _layer(None), "layer2": _layer(None), "layer3": _layer(0.3)}
    out = split_scores(layers, WEIGHTS, ssi_level=0.0)
    assert out["weekly"] == pytest.approx(0.3)
    assert out["daily"] is None


def test_split_scores_reconcile_with_the_composite_on_real_data() -> None:
    result = build_superindex("2026-10-30")
    scores = result["scores"]
    assert scores["total"] == result["ssi_level"]
    layers = result["layers"]
    if all(layer.get("score") is not None for layer in layers.values()):
        # 0.35 x daily + 0.65 x weekly is the composite whenever all three layers score.
        assert 0.35 * scores["daily"] + 0.65 * scores["weekly"] == pytest.approx(
            result["ssi_level"], abs=1e-9
        )


def test_skew_is_shown_but_never_scored() -> None:
    idx = pd.bdate_range("2024-01-02", periods=200)
    series = {
        key: pd.Series(np.linspace(1.0, 2.0, len(idx)), index=idx)
        for key in ("mcclellan", "nh_nl_ratio", "hyg_lqd", "vix_ratio", "pct_above_200dma", "skew")
    }
    weights = {"layer2": {"mcclellan": 0.5, "hyg_lqd": 0.5}}
    layer = _build_layer(
        "layer2", ["mcclellan", "hyg_lqd"], idx[-1], series, 3.0, 5,
        layer_input_weights=weights, info_only_keys=["skew"],
    )
    skew = layer["components"]["skew"]
    assert skew["info_only"] is True
    assert skew["norm"] is None and skew["contribution"] is None
    assert skew["z_raw"] is not None
    assert skew["reading"].startswith("tail-hedging demand")
    assert "skew" not in layer["signal_coverage"]["nominal_weights"]


def test_old_ssi_db_gains_the_score_columns_in_place(tmp_path, monkeypatch) -> None:
    db = tmp_path / "ssi.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE ssi_daily (date TEXT PRIMARY KEY, ssi_level REAL NOT NULL, "
                 "ssi_percentile_5y REAL, hyg_lqd REAL, dbmf_beta REAL, cnn_fg REAL, "
                 "vix_ratio REAL, layer2_status TEXT, layer2_confirmed_count INTEGER, "
                 "ssi_multiplier REAL, payload_json TEXT, created_at TEXT)")
    conn.commit()
    conn.close()
    monkeypatch.setattr(connection, "db_path", lambda: db)
    connection.persist_daily({
        "date": "2026-11-04", "ssi_level": 0.05, "ssi_daily_score": 0.4,
        "ssi_weekly_score": -0.13, "ssi_total_score": 0.05,
    })
    row = sqlite3.connect(db).execute(
        "SELECT ssi_daily_score, ssi_weekly_score, ssi_total_score FROM ssi_daily"
    ).fetchone()
    assert row == (0.4, -0.13, 0.05)

"""Regression guards for Rohit's 2026-09-28 SSI sign/method/weight correction."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.sentiment_superindex.config import load_config
from src.sentiment_superindex.data import cftc_ssi
from src.sentiment_superindex.data.yahoo_inputs import _rolling_rbsa_spy_coefficient
from src.sentiment_superindex.engine.layer2 import evaluate_layer2_gates
from src.sentiment_superindex.engine.superindex import (
    DEFAULT_LAYER_INPUT_WEIGHTS,
    _build_layer,
    _input_weights_for_layer,
    BAND_MAPPED_KEYS,
    SIGN_FLIPPED_KEYS,
    _layer_config,
    normalize_component,
)


def test_layer2_and_layer3_use_spec_weights_not_equal_weights() -> None:
    _, _, weights, _, _ = _layer_config(load_config())
    # The May 2026 20/20/20/15/15 (+ SKEW 10) renormalised by /0.90 once SKEW left the score
    # (Rohit 19 Oct 2026, item 22; re-confirmed 24 Nov).
    assert weights["layer2"] == pytest.approx({
        "vix_ratio": 2 / 9,
        "pct_above_200dma": 2 / 9,
        "mcclellan": 2 / 9,
        "nh_nl_ratio": 1 / 6,
        "hyg_lqd": 1 / 6,
    })
    assert "skew" not in weights["layer2"]
    assert weights["layer3"] == {
        "cftc_fm_net": 0.35,
        "cftc_rm_net": 0.30,
        "rm_fm_div": 0.20,
        "rbsa_cta": 0.15,
    }


def test_skew_is_information_only_with_complacency_reading() -> None:
    # Rohit 19 Oct item 22 (stop scoring) + 6 Nov (high SKEW = complacency, risk-off prone).
    from src.sentiment_superindex.engine.superindex import _info_only_component

    idx = pd.bdate_range("2021-01-01", periods=400)
    hist = pd.Series(np.linspace(110.0, 150.0, 400), index=idx)
    hist.iloc[-1] = 165.0
    comp = _info_only_component("skew", hist, idx[-1], 3.0, 5)
    assert comp["info_only"] is True and comp["contribution"] is None
    assert "complacency" in comp["reading"]
    assert "skew" not in SIGN_FLIPPED_KEYS

def test_malformed_layer_weights_fail_instead_of_silently_becoming_equal() -> None:
    with pytest.raises(ValueError, match="sum to 1.0"):
        _input_weights_for_layer(
            "layer2", ["a", "b"], {"layer2": {"a": 0.5, "b": 0.4}}
        )


def test_negative_layer2_z_is_oversold_long_not_bearish_short() -> None:
    components = {
        "mcclellan": {"raw": -100.0, "norm": -0.97},
        "nh_nl_ratio": {"raw": 0.2, "norm": -1.61},
        "pct_above_200dma": {"raw": 25.0, "norm": -0.86},
        "skew": {"raw": 125.0, "norm": 0.7},
    }
    summary = evaluate_layer2_gates(components)
    votes = {vote["input"]: vote for vote in summary.votes}
    for key in ("mcclellan", "nh_nl_ratio", "pct_above_200dma"):
        assert votes[key]["signal"] == "oversold"
        assert votes[key]["side"] == "long"
    assert summary.conf_long == 3
    # SKEW no longer votes (19 Oct item 22): a high SKEW used to add a short vote here.
    assert summary.conf_short == 0
    assert summary.gate_total == 5


def test_rbsa_sign_is_not_inverted_by_normalization() -> None:
    history = pd.Series(np.linspace(-1.0, 1.0, 300))
    assert normalize_component("rbsa_cta", -0.75, history, 3.0) < 0
    assert normalize_component("rbsa_cta", 0.75, history, 3.0) > 0


def test_raw_negative_zero_is_collapsed_at_the_layer_boundary() -> None:
    idx = pd.bdate_range("2025-01-02", periods=100)
    layer = _build_layer(
        "layer3",
        ["rbsa_cta", "cftc_fm_net", "cftc_rm_net", "rm_fm_div"],
        idx[-1],
        {
            "rbsa_cta": pd.Series([-0.0] * len(idx), index=idx),
            "cftc_fm_net": pd.Series([1.0] * len(idx), index=idx),
            "cftc_rm_net": pd.Series([1.0] * len(idx), index=idx),
            "rm_fm_div": pd.Series([1.0] * len(idx), index=idx),
        },
        3.0,
        5,
        layer_input_weights=DEFAULT_LAYER_INPUT_WEIGHTS,
    )
    raw = layer["components"]["rbsa_cta"]["raw"]
    assert raw == 0.0
    assert not np.signbit(raw)


def test_layer3_divergence_is_rm_percentile_minus_fm_percentile(monkeypatch) -> None:
    idx = pd.date_range("2025-01-03", periods=5, freq="7D")
    fm = pd.Series([50.0, 40.0, 30.0, 20.0, 10.0], index=idx)
    rm = pd.Series([10.0, 20.0, 30.0, 40.0, 50.0], index=idx)
    # Net / OI since Rohit 17 Dec 3d; the arithmetic is the same rank difference.
    monkeypatch.setattr(
        cftc_ssi, "fetch_cftc_net_oi", lambda asset_manager=False: rm if asset_manager else fm
    )
    divergence = cftc_ssi.rm_fm_divergence_series(window=5)
    assert divergence.iloc[-1] == 80.0  # RM 100th percentile minus FM 20th percentile.
    assert normalize_component("rm_fm_div", 80.0, pd.Series(range(100)), 3.0) < 0


def test_cnn_fear_and_greed_obeys_negative_long_convention() -> None:
    # Plain z since 2026-11-24 (Q2): fear (low reading) = negative = long, greed = positive.
    history = pd.Series(np.linspace(0.0, 100.0, 300))
    lo = normalize_component("cnn_fg", 20.0, history, 3.0)
    hi = normalize_component("cnn_fg", 80.0, history, 3.0)
    assert lo < 0 < hi
    mu, sd = float(history.mean()), float(history.std())
    assert lo == pytest.approx((20.0 - mu) / sd)
    # no band jump at the old 25 cut: 25.00 and 25.01 are a hair apart
    a = normalize_component("cnn_fg", 25.0, history, 3.0)
    b = normalize_component("cnn_fg", 25.01, history, 3.0)
    assert abs(b - a) < 1e-3


def test_vix_ratio_plain_z_backwardation_votes_long() -> None:
    # VXTS = VIX3M/VIX: below its mean (backwardation, fear) must contribute negative = long.
    history = pd.Series(np.linspace(0.90, 1.25, 300))
    assert normalize_component("vix_ratio", 0.85, history, 3.0) < 0
    assert normalize_component("vix_ratio", 1.20, history, 3.0) > 0
    # +/-3 cap kept
    assert normalize_component("vix_ratio", 0.1, history, 3.0) == -3.0
    assert "vix_ratio" not in SIGN_FLIPPED_KEYS
    assert not BAND_MAPPED_KEYS


def test_hyg_lqd_four_week_change_deterioration_votes_long() -> None:
    # Layer 2 HYG/LQD input is the 4-week % change (2026-11-24, Q1): a fall = fear = long.
    history = pd.Series(np.linspace(-3.0, 3.0, 300))
    assert normalize_component("hyg_lqd", -2.0, history, 3.0) < 0
    assert normalize_component("hyg_lqd", 2.0, history, 3.0) > 0
    assert "hyg_lqd" not in SIGN_FLIPPED_KEYS


def test_rbsa_is_21_day_standardized_lasso_spy_coefficient() -> None:
    rng = np.random.default_rng(7)
    idx = pd.bdate_range("2025-01-02", periods=80)
    spy = rng.normal(0.0, 0.01, len(idx))
    returns = pd.DataFrame(
        {
            "SPY": spy,
            "GC=F": rng.normal(0.0, 0.008, len(idx)),
            "CL=F": rng.normal(0.0, 0.015, len(idx)),
            "TLT": rng.normal(0.0, 0.006, len(idx)),
            "DBMF": -0.7 * spy + rng.normal(0.0, 0.0005, len(idx)),
        },
        index=idx,
    )
    output = _rolling_rbsa_spy_coefficient(returns, window=21, alpha=0.0001)
    assert output.name == "rbsa_cta"
    assert len(output) == len(returns) - 21
    assert output.index[0] == returns.index[21]
    assert output.iloc[-1] < 0

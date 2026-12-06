"""Layer 2 confirmation — legacy 4-input votes + 6-input gate checks for UI."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from src.sentiment_superindex.config import load_config
from src.sentiment_superindex.data.pull_all import load_all_series, values_as_of
from src.sentiment_superindex.engine.superindex import DEFAULT_LAYER_INPUTS

_LONG_SIGNALS = frozenset({"oversold", "risk_off", "stress", "fear", "low_beta"})
_SHORT_SIGNALS = frozenset({"overbought", "risk_on", "complacency", "greed", "high_beta"})


@dataclass(frozen=True)
class Layer2GateSummary:
    confirmed_count: int
    conf_long: int
    conf_short: int
    gate_total: int
    direction: str
    label: str
    votes: list[dict[str, Any]]


def _vote_side(signal: str | None) -> str | None:
    if not signal:
        return None
    normalized = str(signal).lower()
    if normalized in _LONG_SIGNALS:
        return "long"
    if normalized in _SHORT_SIGNALS:
        return "short"
    return None


def summarize_layer2_gate_votes(
    gate_votes: list[dict[str, Any]],
    *,
    gate_total: int,
    min_confirmed: int,
) -> Layer2GateSummary:
    """Directional gate tally — need >= min_confirmed votes on the same side."""
    conf_long = 0
    conf_short = 0
    confirmed = 0
    for vote in gate_votes:
        if not vote.get("vote"):
            continue
        confirmed += 1
        side = _vote_side(vote.get("signal"))
        if side == "long":
            conf_long += 1
        elif side == "short":
            conf_short += 1

    if conf_long >= min_confirmed and conf_short >= min_confirmed:
        direction = "CONTESTED"
        dir_text = "contested"
    elif conf_long >= min_confirmed:
        direction = "LONG_CONFIRMED"
        dir_text = "long confirmed"
    elif conf_short >= min_confirmed:
        direction = "SHORT_CONFIRMED"
        dir_text = "short confirmed"
    else:
        direction = "UNCONFIRMED"
        dir_text = "no direction confirmed"

    label = f"L2: {conf_long} long / {conf_short} short of {gate_total} - {dir_text}"
    return Layer2GateSummary(
        confirmed_count=confirmed,
        conf_long=conf_long,
        conf_short=conf_short,
        gate_total=gate_total,
        direction=direction,
        label=label,
        votes=gate_votes,
    )


def derive_layer2_sizing(gate_summary: Layer2GateSummary) -> tuple[str, int, float]:
    """Map 6-gate directional summary to legacy sizing fields (status, count, multiplier)."""
    cfg = load_config()
    mult_map = cfg.get("layer2", {}).get("multipliers", {})
    direction = gate_summary.direction
    if direction in ("LONG_CONFIRMED", "SHORT_CONFIRMED"):
        status = "CONFIRMED"
        mult = float(mult_map.get("CONFIRMED", 1.2))
    elif direction == "CONTESTED":
        status = "PARTIAL"
        mult = float(mult_map.get("PARTIAL", 1.0))
    else:
        status = "UNCONFIRMED"
        mult = float(mult_map.get("UNCONFIRMED", 0.8))
    return status, gate_summary.confirmed_count, mult


def vxts_vote(vxts: float, votes_cfg: dict[str, Any]) -> tuple[bool, bool]:
    """(stress, complacency) for VXTS = VIX3M / VIX: low = backwardation = stress."""
    cfg = votes_cfg.get("vix_ratio", {})
    return (
        vxts <= cfg.get("stress_max", 1 / 1.05),
        vxts >= cfg.get("complacency_min", 1 / 0.95),
    )


def _pctile_in_history(value: float, history: pd.Series) -> float:
    h = history.dropna()
    if h.empty:
        return 50.0
    return float((h <= value).sum() / len(h) * 100)


def evaluate_layer2(as_of: str) -> tuple[str, int, list[dict[str, Any]], float]:
    cfg = load_config()
    l2 = cfg.get("layer2", {})
    mult_map = l2.get("multipliers", {})
    votes_cfg = l2.get("votes", {})
    min_conf = l2.get("min_confirmed", 2)

    as_of_ts = pd.Timestamp(as_of)
    series = load_all_series()
    vals = values_as_of(series, as_of_ts)

    vote_details: list[dict[str, Any]] = []
    confirmed = 0

    hyg = vals.get("hyg_lqd")
    if hyg is not None:
        pct = _pctile_in_history(hyg, series["hyg_lqd"].loc[:as_of_ts])
        risk_on = pct >= votes_cfg.get("hyg_lqd", {}).get("risk_on_pctile_min", 70)
        risk_off = pct <= votes_cfg.get("hyg_lqd", {}).get("risk_off_pctile_max", 30)
        active = risk_on or risk_off
        if active:
            confirmed += 1
        vote_details.append({"input": "hyg_lqd", "raw": hyg, "pctile": pct, "vote": active, "signal": "risk_on" if risk_on else "risk_off" if risk_off else "neutral"})

    beta = vals.get("dbmf_beta")
    if beta is not None:
        low = beta <= votes_cfg.get("dbmf_beta", {}).get("low_beta_max", 0.5)
        high = beta >= votes_cfg.get("dbmf_beta", {}).get("high_beta_min", 1.2)
        active = low or high
        if active:
            confirmed += 1
        vote_details.append({"input": "dbmf_beta", "raw": beta, "vote": active, "signal": "low_beta" if low else "high_beta" if high else "neutral"})

    fg = vals.get("cnn_fg")
    if fg is not None:
        fear = fg <= votes_cfg.get("cnn_fg", {}).get("fear_max", 25)
        greed = fg >= votes_cfg.get("cnn_fg", {}).get("greed_min", 75)
        active = fear or greed
        if active:
            confirmed += 1
        vote_details.append({"input": "cnn_fg", "raw": fg, "vote": active, "signal": "fear" if fear else "greed" if greed else "neutral"})

    vr = vals.get("vix_ratio")
    if vr is not None:
        stress, complacency = vxts_vote(vr, votes_cfg)
        active = stress or complacency
        if active:
            confirmed += 1
        vote_details.append({"input": "vix_ratio", "raw": vr, "vote": active, "signal": "stress" if stress else "complacency" if complacency else "neutral"})

    if confirmed >= min_conf:
        status = "CONFIRMED"
        mult = float(mult_map.get("CONFIRMED", 1.2))
    elif confirmed == 1:
        status = "PARTIAL"
        mult = float(mult_map.get("PARTIAL", 1.0))
    else:
        status = "UNCONFIRMED"
        mult = float(mult_map.get("UNCONFIRMED", 0.8))

    return status, confirmed, vote_details, mult


def hyg_vix_legacy_votes(as_of: str) -> list[dict[str, Any]]:
    """Percentile/ratio votes for HYG/LQD and VIX ratio (used by 6-gate Layer 2).

    Since 2026-11-24 ``series["hyg_lqd"]`` is the 4-week % change (see pull_all), so the HYG/LQD
    vote is the expanding-history percentile of that change (>=70 risk on, <=30 risk off), not of
    the trending price-ratio level that voted short on 84% of 2022 days. VXTS (VIX3M/VIX) still votes
    on its raw ratio (0.9524 / 1.0526, the old VIX/VIX3M 1.05 / 0.95 cuts inverted); only its score
    moved from bands to plain z.
    """
    cfg = load_config()
    votes_cfg = cfg.get("layer2", {}).get("votes", {})
    as_of_ts = pd.Timestamp(as_of)
    series = load_all_series()
    vals = values_as_of(series, as_of_ts)
    vote_details: list[dict[str, Any]] = []

    hyg = vals.get("hyg_lqd")
    if hyg is not None:
        pct = _pctile_in_history(hyg, series["hyg_lqd"].loc[:as_of_ts])
        risk_on = pct >= votes_cfg.get("hyg_lqd", {}).get("risk_on_pctile_min", 70)
        risk_off = pct <= votes_cfg.get("hyg_lqd", {}).get("risk_off_pctile_max", 30)
        active = risk_on or risk_off
        vote_details.append(
            {
                "input": "hyg_lqd",
                "raw": hyg,
                "pctile": pct,
                "vote": active,
                "signal": "risk_on" if risk_on else "risk_off" if risk_off else "neutral",
            }
        )

    vr = vals.get("vix_ratio")
    if vr is not None:
        stress, complacency = vxts_vote(vr, votes_cfg)
        active = stress or complacency
        vote_details.append(
            {
                "input": "vix_ratio",
                "raw": vr,
                "vote": active,
                "signal": "stress" if stress else "complacency" if complacency else "neutral",
            }
        )

    return vote_details


def evaluate_layer2_gates(
    layer2_components: dict[str, Any],
    *,
    legacy_votes: list[dict[str, Any]] | None = None,
) -> Layer2GateSummary:
    """Gate votes for every scored Layer 2 superindex input (5 gates; SKEW scores but never votes).

    ``hyg_lqd`` and ``vix_ratio`` reuse the legacy percentile/ratio vote logic from
    ``evaluate_layer2()``. Breadth inputs (``mcclellan``, ``nh_nl_ratio``,
    ``pct_above_200dma``) confirm when |z-score norm| >= ``gate_z_min``.

    Confirmation requires at least ``min_confirmed`` active votes pointing the same
    way (long vs short); blended active counts are not directional.
    """
    cfg = load_config()
    l2 = cfg.get("layer2", {})
    gate_z_min = float(l2.get("gate_z_min", 0.5))
    min_confirmed = int(l2.get("min_confirmed", 2))
    layer2_keys = cfg.get("ssi_score", {}).get("layers", {}).get(
        "layer2", DEFAULT_LAYER_INPUTS["layer2"]
    )
    legacy_by_key = {str(v["input"]): v for v in (legacy_votes or []) if v.get("input")}

    gate_votes: list[dict[str, Any]] = []
    # Scored but never voting (CBOE SKEW since 2026-11-24): listed, excluded from gate_total.
    from src.sentiment_superindex.engine.superindex import DEFAULT_SCORE_ONLY_INPUTS

    score_only = set(
        (cfg.get("ssi_score", {}).get("score_only_inputs", DEFAULT_SCORE_ONLY_INPUTS) or {}).get(
            "layer2", []
        )
    )

    for key in layer2_keys:
        if key in score_only:
            comp = layer2_components.get(key) or {}
            gate_votes.append(
                {
                    "input": key,
                    "raw": comp.get("raw"),
                    "norm": comp.get("norm"),
                    "z_raw": comp.get("z_raw"),
                    "vote": False,
                    "signal": "score_only",
                    "score_only": True,
                    "reading": comp.get("reading"),
                }
            )
            continue
        if key in legacy_by_key:
            vote = dict(legacy_by_key[key])
            side = _vote_side(vote.get("signal"))
            if side:
                vote["side"] = side
            gate_votes.append(vote)
            continue

        comp = layer2_components.get(key) or {}
        raw = comp.get("raw")
        norm = comp.get("norm")
        active = norm is not None and abs(float(norm)) >= gate_z_min
        signal = "neutral"
        if active and norm is not None:
            signal = "overbought" if float(norm) > 0 else "oversold"
        side = _vote_side(signal)
        gate_votes.append(
            {
                "input": key,
                "raw": raw,
                "norm": norm,
                "vote": active,
                "signal": signal,
                **({"side": side} if side else {}),
            }
        )

    # Information-only rows (CBOE SKEW since 19 Oct item 22) stay in the list so the page keeps
    # the row, but never vote and never count toward gate_total. Taken from config as well as the
    # component flag, so a payload stored before the change still shows SKEW as non-voting.
    info_keys = list(cfg.get("ssi_score", {}).get("info_only_inputs", {}).get("layer2", []))
    info_keys += [
        k for k, c in layer2_components.items() if (c or {}).get("info_only") and k not in info_keys
    ]
    for key in info_keys:
        if key in layer2_keys:
            continue
        comp = layer2_components.get(key) or {}
        gate_votes.append(
            {
                "input": key,
                "raw": comp.get("raw"),
                "z_raw": comp.get("z_raw"),
                "norm": None,
                "vote": False,
                "signal": "info_only",
                "info_only": True,
                "reading": comp.get("reading"),
            }
        )

    return summarize_layer2_gate_votes(
        gate_votes,
        gate_total=len([k for k in layer2_keys if k not in score_only]),
        min_confirmed=min_confirmed,
    )


def evaluate_layer2_sizing(as_of: str) -> tuple[str, int, float]:
    """6-gate Layer 2 status, confirmed count, and sizing multiplier for a date."""
    from src.sentiment_superindex.engine.superindex import build_superindex

    layer2 = build_superindex(as_of)["layers"]["layer2"]["components"]
    gate_summary = evaluate_layer2_gates(layer2, legacy_votes=hyg_vix_legacy_votes(as_of))
    return derive_layer2_sizing(gate_summary)

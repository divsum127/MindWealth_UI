"""Three-layer SSI superindex: z-scored layer aggregates weighted 40/35/25."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from src.sentiment_superindex.config import (
    coverage_policy,
    load_config,
    staleness_policy,
    weight_penalty_for,
)
from src.sentiment_superindex.data.pull_all import load_all_series
from src.sentiment_superindex.data.staleness import (
    effective_input_weights,
    input_cadence,
    missed_releases,
    observation_as_of,
)

logger = logging.getLogger("ssi.superindex")

DEFAULT_LAYER_WEIGHTS = {"layer1": 0.40, "layer2": 0.35, "layer3": 0.25}

DEFAULT_LAYER_INPUTS = {
    "layer1": ["aaii_spread", "naaim_exposure", "put_call_ema", "cnn_fg"],
    "layer2": ["mcclellan", "nh_nl_ratio", "hyg_lqd", "vix_ratio", "pct_above_200dma"],
    "layer3": ["rbsa_cta", "cftc_fm_net", "cftc_rm_net", "rm_fm_div"],
}

# Computed and shown on the layer's rows, never scored, voted or weighted. CBOE SKEW since Rohit's
# 19 Oct 2026 item 22 ("Stop scoring it"), re-confirmed 24 Nov ("per my email"). A high reading
# is labelled complacency / risk-off prone (his 6 Nov WhatsApp), not oversold.
DEFAULT_INFO_ONLY_INPUTS: dict[str, list[str]] = {"layer2": ["skew"]}
# Scored at their weight but never cast a Layer 2 tally vote (gate_total excludes them). Empty;
# SKEW sat here for a few hours on 2026-11-24 as a bearish 10% input.
DEFAULT_SCORE_ONLY_INPUTS: dict[str, list[str]] = {}
SKEW_INFO_Z = 0.5

DEFAULT_LAYER1_INPUT_WEIGHTS = {
    "aaii_spread": 0.30,
    "naaim_exposure": 0.35,
    "put_call_ema": 0.20,
    "cnn_fg": 0.15,
}

# The May 2026 20/20/20/15/15 weights renormalised by /0.90 after SKEW's 10% left (item 22).
DEFAULT_LAYER2_INPUT_WEIGHTS = {
    "vix_ratio": 2 / 9,
    "pct_above_200dma": 2 / 9,
    "mcclellan": 2 / 9,
    "nh_nl_ratio": 1 / 6,
    "hyg_lqd": 1 / 6,
}

DEFAULT_LAYER3_INPUT_WEIGHTS = {
    "cftc_fm_net": 0.35,
    "cftc_rm_net": 0.30,
    "rm_fm_div": 0.20,
    "rbsa_cta": 0.15,
}

DEFAULT_LAYER_INPUT_WEIGHTS = {
    "layer1": DEFAULT_LAYER1_INPUT_WEIGHTS,
    "layer2": DEFAULT_LAYER2_INPUT_WEIGHTS,
    "layer3": DEFAULT_LAYER3_INPUT_WEIGHTS,
}


def _component_metadata(key: str) -> dict[str, Any]:
    if key == "hyg_lqd":
        return {
            "label": "HYG/LQD 4-week change",
            "method": "HYG/LQD price ratio % change over 20 trading sessions, z on rolling history",
            "unit": "pct_change_4w",
            "window_days": 20,
            "sign_convention": "negative = credit deteriorating = fear/contrarian long",
        }
    if key == "vix_ratio":
        return {
            "label": "VXTS (VIX3M / VIX)",
            "method": "VIX 93-day / VIX 30-day, same calculation as Macro VXTS; z on rolling history",
            "sign_convention": "below 1 = backwardation = fear; low z = contrarian long",
        }
    if key != "rbsa_cta":
        return {}
    return {
        "label": "CTA equity exposure, normalized RBSA",
        "method": (
            "21-day rolling Lasso of DBMF returns on standardized SPY, GC=F, CL=F and "
            "TLT returns; SPY coefficient divided by trailing 3-year max absolute value"
        ),
        "window_days": 21,
        "factors": ["SPY", "GC=F", "CL=F", "TLT"],
        "sign_convention": "negative = CTA short equities = oversold/contrarian long",
    }


MIN_ZSCORE_HISTORY = 30

# Inputs whose z enters the composite with its sign flipped, so that negative = long.
#   rm_fm_div    RM more bullish than FM is structural support / squeeze risk.
#   cftc_rm_net  Real Money is read DIRECTIONALLY, not contrarian (Rohit 12 Oct 2026, item 10):
#                an above-average RM long must contribute negative (long) to the composite. It
#                entered unflipped until 2026-10-13, so a +0.58 RM z pushed the composite short.
#                This also matches the Liquidity Exit rule, which reads RM's raw percentile with
#                no inversion: low RM is the bearish side in both places.
#   put_call_ema  high put/call = fear, i.e. the oversold/long side.
#   skew          not flipped: information only (item 22); if it is ever scored, high SKEW =
#                 complacency = the short side (Rohit 6 Nov). Until 5 Nov it was flipped (bullish).
#   vix_ratio     not flipped: VXTS = VIX3M/VIX since 2026-12-02, so a low reading (backwardation =
#                 fear) is already negative = long. Its reciprocal VIX/VIX3M was flipped until then.
SIGN_FLIPPED_KEYS = frozenset({"rm_fm_div", "cftc_rm_net", "put_call_ema"})

# Inputs mapped through fixed bands rather than a z-score. Empty since 2026-11-24 (user-approved
# Q2; Rohit 19 Oct item 19 "Define band on the page or remove it"): CNN F&G (<=25 -> -0.8,
# >=75 -> +0.8) and VIX/VIX3M (>=1.10 -> -0.7, <=0.95 -> +0.5) jumped at the cut points and capped
# their pull in a selloff. Both are now plain z, clipped at +/-zscore_clip (3.0), like every other
# input. Kept as a name so the page's ``band_mapped`` flag still exists (always False).
BAND_MAPPED_KEYS: frozenset[str] = frozenset()


def vxts_structure(vxts: float) -> dict[str, str]:
    """Contango / backwardation plus the Macro RARE / EXTREME tier of the same ratio.

    Bands come from the Macro CONFIG (variable VXTS), so the two pages cannot disagree.
    """
    from src.macro_intelligence.config import load_config as load_macro_config

    spec = next(
        (v for v in load_macro_config().get("variables", []) if v.get("id") == "VXTS"), {}
    )
    tier = "NORMAL"
    for name in ("rare", "extreme"):
        band = spec.get(name) or {}
        low, high = band.get("low_ratio"), band.get("high_ratio")
        if (low is not None and vxts <= low) or (high is not None and vxts >= high):
            tier = name.upper()
    return {"structure": "backwardation" if vxts < 1 else "contango", "tier": tier}


def _zscore(value: float, history: pd.Series, clip: float) -> float | None:
    """Clipped z against ``history``; None when there is too little history to mean anything.

    Returned 0.0 before 2026-10-13, which put a manufactured "z 0.00" on the page and let an input
    with no usable history dilute its layer at full weight (Rohit 12 Oct, item 16).
    """
    h = history.dropna()
    if len(h) < MIN_ZSCORE_HISTORY:
        return None
    mu, sigma = float(h.mean()), float(h.std())
    if sigma < 1e-9:
        # A flat window: the value sits on its own history, which is a genuine zero.
        return 0.0
    z = (value - mu) / sigma
    return float(np.clip(z, -clip, clip))


def history_stats(history: pd.Series, value: float | None = None) -> dict[str, Any]:
    """Mean / SD / span of the window an input is z-scored against, for the page.

    ``hist_pctile`` (display only, Rohit 2 Dec row template "[percentile, window]") is the share
    of that same window at or below today's raw value. It feeds nothing in the score or the vote.
    """
    h = history.dropna()
    if h.empty:
        return {
            "hist_mean": None, "hist_std": None, "hist_n": 0, "hist_start": None, "hist_end": None,
            "hist_pctile": None,
        }
    pctile = None
    if value is not None and np.isfinite(float(value)):
        pctile = round(float((h <= float(value)).mean() * 100.0), 1)
    return {
        "hist_mean": _no_negative_zero(round(float(h.mean()), 4)),
        "hist_std": _no_negative_zero(round(float(h.std()), 4)) if len(h) > 1 else None,
        "hist_n": int(len(h)),
        "hist_start": pd.Timestamp(h.index[0]).strftime("%Y-%m-%d"),
        "hist_end": pd.Timestamp(h.index[-1]).strftime("%Y-%m-%d"),
        "hist_pctile": pctile,
    }


def raw_zscore(key: str, value: float, history: pd.Series, clip: float) -> float | None:
    """The plain z (before any sign flip) shown next to the signed value that votes.

    Since 2026-11-24 no input is band-mapped, so the signed value is always this z or minus it.
    """
    return _zscore(value, history, clip)


def normalize_component(key: str, value: float, history: pd.Series, clip: float) -> float | None:
    """Normalize to the trigger convention: negative=oversold/long, positive=overbought/short.

    None when a z-scored input lacks enough history; the caller excludes it from the score.
    """
    z = _zscore(value, history, clip)
    if z is None:
        return None
    if key in SIGN_FLIPPED_KEYS:
        return -z
    return z


def _layer_config(
    cfg: dict[str, Any],
) -> tuple[
    dict[str, float],
    dict[str, list[str]],
    dict[str, dict[str, float]],
    float,
    int,
]:
    score_cfg = cfg.get("ssi_score", {})
    weights = score_cfg.get("layer_weights", DEFAULT_LAYER_WEIGHTS)
    inputs = score_cfg.get("layers", DEFAULT_LAYER_INPUTS)
    layer_input_weights: dict[str, dict[str, float]] = {}
    for layer_key, defaults in DEFAULT_LAYER_INPUT_WEIGHTS.items():
        configured = score_cfg.get(f"{layer_key}_input_weights", defaults)
        layer_input_weights[layer_key] = {
            key: float(value) for key, value in configured.items()
        }
    clip = float(score_cfg.get("zscore_clip", 3.0))
    years = int(score_cfg.get("history_years", 5))
    return weights, inputs, layer_input_weights, clip, years


def _info_only_inputs(cfg: dict[str, Any], layer_key: str) -> list[str]:
    configured = cfg.get("ssi_score", {}).get("info_only_inputs", DEFAULT_INFO_ONLY_INPUTS)
    return list((configured or {}).get(layer_key, []))


def _info_only_component(
    key: str, series: pd.Series | None, as_of: pd.Timestamp, clip: float, years: int
) -> dict[str, Any]:
    """A row the page shows but the score never reads: raw value, plain z, plain-words reading."""
    raw, stale_days, _ = observation_as_of(series, as_of, series_key=key)
    comp: dict[str, Any] = {
        "raw": None,
        "norm": None,
        "z_raw": None,
        "info_only": True,
        "excluded_from_score": True,
        "excluded_reason": "information only - not in the score or the Layer 2 tally",
        "contribution": None,
        "effective_weight": 0.0,
        "stale_days": stale_days,
    }
    if raw is None or series is None:
        return comp
    hist = _history_window(series, as_of, years)
    z = _zscore(float(raw), hist, clip)
    comp["raw"] = _no_negative_zero(float(raw))
    comp["z_raw"] = _no_negative_zero(round(z, 4)) if z is not None else None
    if key == "skew" and z is not None:
        comp["reading"] = (
            "tail-hedging demand high - complacency reading, risk-off prone"
            if z >= SKEW_INFO_Z
            else "tail-hedging demand low"
            if z <= -SKEW_INFO_Z
            else "tail-hedging demand normal"
        )
    comp.update({"hist_window": f"rolling {years}-year", **history_stats(hist, float(raw))})
    return comp


def _input_weights_for_layer(
    layer_key: str,
    input_keys: list[str],
    layer_input_weights: dict[str, dict[str, float]],
) -> dict[str, float]:
    configured = layer_input_weights.get(layer_key, {})
    missing = [key for key in input_keys if key not in configured]
    extra = [key for key in configured if key not in input_keys]
    if missing or extra:
        raise ValueError(
            f"{layer_key} input weights do not match configured inputs; "
            f"missing={missing}, extra={extra}"
        )
    weights = {key: float(configured[key]) for key in input_keys}
    if any(weight < 0 for weight in weights.values()):
        raise ValueError(f"{layer_key} input weights must be non-negative")
    weight_sum = sum(weights.values())
    if not np.isclose(weight_sum, 1.0, atol=1e-9):
        raise ValueError(
            f"{layer_key} input weights must sum to 1.0; got {weight_sum:.6f}"
        )
    return weights


def _value_as_of(series: pd.Series, as_of: pd.Timestamp, *, series_key: str) -> float | None:
    """Cadence-aware last observation with max-stale drop (see observation_as_of)."""
    raw, _, _ = observation_as_of(series, as_of, series_key=series_key)
    return raw


def _history_window(series: pd.Series, as_of: pd.Timestamp, years: int) -> pd.Series:
    return series.loc[as_of - pd.DateOffset(years=years) : as_of]


_COT_KEYS = frozenset({"cftc_fm_net", "cftc_rm_net", "rm_fm_div"})


def _cot_window(series: pd.Series, as_of: pd.Timestamp) -> pd.Series:
    """The CFTC card's window exactly: reports public at this close, last 156 weeks.

    Same cut as ``cftc_pull._rolling_pctile`` so the scored row and the card print one percentile
    (Rohit 17 Dec 3b). Also keeps a report that is in the file but not yet released (14 Dec
    positions, due 18 Dec) out of the history it is ranked against.
    """
    from src.macro_intelligence.data.cot_release import public_as_of

    hist = public_as_of(series, as_of)
    if hist is None or hist.empty:
        return series.iloc[0:0]
    weeks = int((load_config_cftc_weeks()))
    return hist[hist.index >= pd.Timestamp(as_of) - pd.DateOffset(weeks=weeks)]


def load_config_cftc_weeks() -> int:
    from src.macro_intelligence.config import load_config as load_macro_config

    return int((load_macro_config().get("cftc", {}) or {}).get("pctile_window_weeks", 156))


def _years_for(key: str, default_years: int) -> int:
    """Rolling window for one input. The three COT inputs use 3 years (Rohit 17 Dec, 3b/3c: "One
    window and one measure for Fast Money everywhere ... 3-year rank of net/OI, as on Macro, with
    the z from the same window"), the window combos B and D were tested on."""
    from src.sentiment_superindex.config import load_config

    by_input = (load_config().get("ssi_score", {}) or {}).get("history_years_by_input", {}) or {}
    return int(by_input.get(key, default_years))


def _exclusion_reason(
    series_key: str, stale_days: int | None, max_stale_days: dict[str, int]
) -> str:
    """Plain-words why an input was dropped, for the API payload and the page."""
    if stale_days is None:
        return "unavailable - no observation on or before this date"
    cadence = input_cadence(series_key)
    cap = int(max_stale_days.get(cadence, max_stale_days["weekly"]))
    return f"expired - last print {stale_days}d old, {cadence} carry cap {cap}d"


def _layer_signal_coverage(
    input_keys: list[str],
    components: dict[str, Any],
    input_weights: dict[str, float],
    *,
    layer_key: str | None = None,
) -> dict[str, Any]:
    """Unavailable / expired signals dropped; stale carries weight_penalty then renormalize.

    Also decides whether what survived is still enough to score. ``reliable`` is consumed by
    ``_build_layer`` (to suppress the score) and by the API/UI (to label the layer), so the
    number shown and the number used can never disagree -- the same rule the combo dominance
    code follows for ``insufficient_episodes``.
    """
    configured_count = len(input_keys)
    available_keys = [key for key in input_keys if _is_scored(components.get(key, {}))]
    available_count = len(available_keys)
    configured_weight_sum = sum(input_weights.get(key, 0.0) for key in input_keys)
    raw_effective = effective_input_weights(
        input_keys, components, input_weights, layer_key=layer_key
    )
    effective_weights = {key: round(weight, 4) for key, weight in raw_effective.items()}
    # Fraction of the layer's nominal weight that could be placed after redistribution. Below 1.0
    # the layer's share of the composite shrinks by the shortfall (Rohit 12 Oct, item 14).
    layer_share = _effective_weight_sum(raw_effective)
    stale_keys = [
        key
        for key in available_keys
        if int(components.get(key, {}).get("stale_days") or 0) > 0
    ]
    # Carried on a missed scheduled release: still scored at full weight, but flagged.
    missed_release_keys = [
        key
        for key in available_keys
        if int(components.get(key, {}).get("missed_releases") or 0) >= 1
    ]
    expired_keys = [
        key
        for key in input_keys
        if components.get(key, {}).get("stale_days") is not None
        and components.get(key, {}).get("raw") is None
    ]
    min_counts, min_weight_retained = coverage_policy()
    nominal_weight_retained = (
        sum(input_weights.get(key, 0.0) for key in available_keys) / configured_weight_sum
        if configured_weight_sum > 0
        else 0.0
    )
    min_count = min_counts.get(layer_key or "", 0)
    reasons: list[str] = []
    if available_count < min_count:
        reasons.append(
            f"only {available_count} of {configured_count} inputs available "
            f"(minimum {min_count})"
        )
    if nominal_weight_retained < min_weight_retained:
        reasons.append(
            f"only {nominal_weight_retained:.0%} of nominal weight present "
            f"(minimum {min_weight_retained:.0%})"
        )
    reliable = not reasons

    return {
        "configured_count": configured_count,
        "available_count": available_count,
        "reliable": reliable,
        "unreliable_reason": "; ".join(reasons) if reasons else None,
        "nominal_weight_retained": round(nominal_weight_retained, 4),
        "min_available_count": min_count,
        "min_nominal_weight_retained": min_weight_retained,
        "weights_renormalized": available_count < configured_count,
        "layer_share": round(layer_share, 4),
        "unplaced_weight": round(max(1.0 - layer_share, 0.0), 4),
        "nominal_weights": {
            key: round(input_weights.get(key, 0.0), 4) for key in input_keys
        },
        "configured_weight_sum": round(configured_weight_sum, 4),
        "effective_weights": effective_weights,
        "missing": [key for key in input_keys if key not in available_keys],
        "stale": stale_keys,
        "missed_release": missed_release_keys,
        "expired": expired_keys,
    }


def _is_scored(comp: dict[str, Any]) -> bool:
    return comp.get("raw") is not None and not comp.get("excluded_from_score")


def _effective_weight_sum(effective_weights: dict[str, float]) -> float:
    return sum(weight for weight in effective_weights.values() if weight > 0)


def _no_negative_zero(value: float) -> float:
    """Collapse -0.0 to 0.0.

    `round(-0.0001, 4)` is `-0.0`, which serialises to JSON as `-0.0` and renders as `-0`.
    Sheet row 70 ("DBMF Beta no longer displays '-0'") was closed twice on partial fixes: once on
    the front end, once on the API's `_round2`. Neither covered `norm` and `contribution`, which
    are written here, so 118 negative zeros were still sitting in the stored payloads on
    2026-09-03 -- all of them dbmf_beta, the exact field the row was about.
    """
    return 0.0 if value == 0 else value


def _attach_component_contributions(
    input_keys: list[str],
    components: dict[str, Any],
    input_weights: dict[str, float],
    *,
    layer_key: str | None = None,
) -> None:
    """Per-signal share of the within-layer weighted mean (weight * norm / sum(weights))."""
    effective_weights = effective_input_weights(
        input_keys, components, input_weights, layer_key=layer_key
    )
    weight_sum = _effective_weight_sum(effective_weights)
    for key in input_keys:
        comp = components.get(key, {})
        norm = comp.get("norm")
        weight = effective_weights.get(key, 0.0)
        if norm is None or weight <= 0 or weight_sum <= 0:
            comp["contribution"] = None
            comp["effective_weight"] = round(weight, 4) if weight > 0 else 0.0
            continue
        comp["effective_weight"] = round(weight, 4)
        comp["contribution"] = _no_negative_zero(round(weight * float(norm) / weight_sum, 4))


def _weighted_layer_score(
    input_keys: list[str],
    components: dict[str, Any],
    input_weights: dict[str, float],
    *,
    layer_key: str | None = None,
) -> float | None:
    effective_weights = effective_input_weights(
        input_keys, components, input_weights, layer_key=layer_key
    )
    weighted_sum = 0.0
    weight_sum = 0.0
    for key in input_keys:
        norm = components.get(key, {}).get("norm")
        if norm is None:
            continue
        weight = effective_weights.get(key, 0.0)
        if weight <= 0:
            continue
        weighted_sum += weight * float(norm)
        weight_sum += weight
    return weighted_sum / weight_sum if weight_sum > 0 else None


def _build_layer(
    layer_key: str,
    input_keys: list[str],
    as_of: pd.Timestamp,
    series: dict[str, pd.Series],
    clip: float,
    years: int,
    *,
    layer_input_weights: dict[str, dict[str, float]],
    info_only_keys: list[str] | None = None,
) -> dict[str, Any]:
    max_stale_days, _, _ = staleness_policy()
    components: dict[str, Any] = {}
    input_weights = _input_weights_for_layer(layer_key, input_keys, layer_input_weights)
    for key in input_keys:
        s = series.get(key)
        raw, stale_days, weight_mult = observation_as_of(
            s,
            as_of,
            series_key=key,
            max_stale_days=max_stale_days,
            stale_weight_penalty=weight_penalty_for(key),
        )
        missed = missed_releases(key, stale_days, series=s, as_of=as_of)
        if raw is None:
            components[key] = {
                "raw": None,
                "norm": None,
                "z_raw": None,
                "stale_days": stale_days,
                "missed_releases": missed,
                "weight_multiplier": 0.0,
                # Why this input scored nothing, said once here rather than left for each
                # consumer to infer from a null. The Sentiment page was printing the carried
                # net figure with no hint it contributed 0 (audit 2026-08-20).
                "excluded_from_score": True,
                "excluded_reason": _exclusion_reason(key, stale_days, max_stale_days),
                **_component_metadata(key),
            }
            continue
        raw = _no_negative_zero(float(raw))
        key_years = _years_for(key, years)
        hist = _cot_window(s, as_of) if key in _COT_KEYS else _history_window(s, as_of, key_years)
        norm = normalize_component(key, raw, hist, clip)
        z_raw = raw_zscore(key, raw, hist, clip)
        if norm is not None:
            norm = _no_negative_zero(norm)
        components[key] = {
            "raw": raw,
            # `norm` is the signed value that votes: the z after any sign flip (or the band value
            # for CNN F&G / VIX ratio). `z_raw` is the plain z before the flip, shown beside it.
            "norm": norm,
            "z_raw": _no_negative_zero(round(z_raw, 4)) if z_raw is not None else None,
            "sign_flipped": key in SIGN_FLIPPED_KEYS,
            "band_mapped": key in BAND_MAPPED_KEYS,
            "stale_days": stale_days,
            "missed_releases": missed,
            "weight_multiplier": weight_mult,
            "excluded_from_score": norm is None,
            "excluded_reason": (
                None
                if norm is not None
                else f"insufficient history - fewer than {MIN_ZSCORE_HISTORY} observations "
                f"in the {key_years}-year window"
            ),
            "hist_window": f"rolling {key_years}-year",
            **history_stats(hist, raw),
            **_component_metadata(key),
        }
    skew_comp = components.get("skew")
    if skew_comp is not None and skew_comp.get("z_raw") is not None:
        z = float(skew_comp["z_raw"])
        skew_comp["reading"] = (
            "tail-hedging demand high - complacency reading, risk-off prone"
            if z >= SKEW_INFO_Z
            else "tail-hedging demand low"
            if z <= -SKEW_INFO_Z
            else "tail-hedging demand normal"
        )
        skew_comp["tally_vote"] = False
    vxts_comp = components.get("vix_ratio")
    if vxts_comp is not None and vxts_comp.get("raw") is not None:
        vxts_comp.update(vxts_structure(float(vxts_comp["raw"])))
    _attach_component_contributions(input_keys, components, input_weights, layer_key=layer_key)
    # After the scored inputs, so coverage / contributions / the score never see these keys.
    for key in info_only_keys or []:
        if key not in input_keys:
            components[key] = _info_only_component(key, series.get(key), as_of, clip, years)
    score = _weighted_layer_score(input_keys, components, input_weights, layer_key=layer_key)
    coverage = _layer_signal_coverage(
        input_keys, components, input_weights, layer_key=layer_key
    )
    # The score over whatever survived, kept even when the gate suppresses `score`. Without it
    # a client that still has to render something has nothing true to render -- the Nuxt page
    # was falling back to the SSI composite and displaying it as the Layer 3 score.
    partial_score = float(score) if score is not None else None
    if not coverage["reliable"]:
        # Suppressing the score (rather than publishing a number built on a fraction of the
        # inputs) makes build_superindex drop the layer from the weighted mean via the path it
        # already uses for a fully-empty layer. The components stay in the payload so the page
        # can still show what was and was not received.
        # DEBUG, not ERROR: _build_layer runs once per date while build_ssi_history walks
        # several thousand historical dates, most of which predate a given input entirely.
        # The authoritative, once-per-run report is jobs.daily_run.log_coverage; shouting here
        # produced 510 ERROR lines in a single job and would have rebuilt the very log-noise
        # problem this gate was added to solve.
        logger.debug(
            "SSI %s marked UNRELIABLE: %s", layer_key, coverage["unreliable_reason"]
        )
        score = None
    return {
        "score": float(score) if score is not None else None,
        "partial_score": partial_score if score is None else None,
        "components": components,
        "signal_coverage": coverage,
    }


def build_layer1(
    as_of: str | pd.Timestamp,
    *,
    series: dict[str, pd.Series] | None = None,
) -> dict[str, Any]:
    as_of_ts = pd.Timestamp(as_of)
    cfg = load_config()
    _, inputs, layer_input_weights, clip, years = _layer_config(cfg)
    series = series or load_all_series()
    return _build_layer(
        "layer1",
        inputs.get("layer1", DEFAULT_LAYER_INPUTS["layer1"]),
        as_of_ts,
        series,
        clip,
        years,
        layer_input_weights=layer_input_weights,
        info_only_keys=_info_only_inputs(cfg, "layer1"),
    )


def build_layer2(
    as_of: str | pd.Timestamp,
    *,
    series: dict[str, pd.Series] | None = None,
) -> dict[str, Any]:
    as_of_ts = pd.Timestamp(as_of)
    cfg = load_config()
    _, inputs, layer_input_weights, clip, years = _layer_config(cfg)
    series = series or load_all_series()
    return _build_layer(
        "layer2",
        inputs.get("layer2", DEFAULT_LAYER_INPUTS["layer2"]),
        as_of_ts,
        series,
        clip,
        years,
        layer_input_weights=layer_input_weights,
        info_only_keys=_info_only_inputs(cfg, "layer2"),
    )


def build_layer3(
    as_of: str | pd.Timestamp,
    *,
    series: dict[str, pd.Series] | None = None,
) -> dict[str, Any]:
    as_of_ts = pd.Timestamp(as_of)
    cfg = load_config()
    _, inputs, layer_input_weights, clip, years = _layer_config(cfg)
    series = series or load_all_series()
    return _build_layer(
        "layer3",
        inputs.get("layer3", DEFAULT_LAYER_INPUTS["layer3"]),
        as_of_ts,
        series,
        clip,
        years,
        layer_input_weights=layer_input_weights,
        info_only_keys=_info_only_inputs(cfg, "layer3"),
    )


def build_superindex(
    as_of: str | pd.Timestamp,
    *,
    series: dict[str, pd.Series] | None = None,
) -> dict[str, Any]:
    """Weighted composite from z-scored layer means (not display-rounded values)."""
    as_of_ts = pd.Timestamp(as_of)
    cfg = load_config()
    weights, _, _, _, _ = _layer_config(cfg)
    series = series or load_all_series()

    layers = {
        "layer1": build_layer1(as_of_ts, series=series),
        "layer2": build_layer2(as_of_ts, series=series),
        "layer3": build_layer3(as_of_ts, series=series),
    }

    # A reliable layer running on partial inputs contributes weight x layer_share: the weight its
    # inputs could not place (redistribution cap / ineligible receivers) shrinks its share of the
    # composite rather than being renormalised back in (Rohit 12 Oct 2026, item 14). The
    # denominator stays the layers' nominal weights, so that shortfall pulls the level toward
    # neutral. A layer suppressed by the coverage gate is still dropped and the rest renormalised,
    # as before -- that gate's thresholds await sign-off and are unchanged here.
    level = 0.0
    wsum = 0.0
    for layer_key, layer in layers.items():
        score = layer.get("score")
        weight = float(weights.get(layer_key, 0.0))
        layer["weight"] = weight
        share = float((layer.get("signal_coverage") or {}).get("layer_share", 1.0))
        layer["effective_weight"] = round(weight * share, 4) if score is not None else 0.0
        if score is None or weight <= 0:
            continue
        level += weight * share * float(score)
        wsum += weight

    ssi_level = level / wsum if wsum > 0 else 0.0
    return {
        "ssi_level": ssi_level,
        "layers": layers,
        "weights": weights,
        "scores": split_scores(layers, weights, ssi_level),
    }


# Rohit 19 Oct item 23 / 5 Nov: daily timing and weekly sentiment+positioning kept as separate
# variables beside the composite, so each can be tested for predictive power on its own.
SCORE_LAYERS = {"daily": ("layer2",), "weekly": ("layer1", "layer3")}
SCORE_DEFINITIONS = {
    "daily": "Layer 2 (breadth / volatility / credit timing, daily inputs) x its layer share",
    "weekly": (
        "Layer 1 sentiment and Layer 3 positioning, weighted 40:25 (61.5% / 38.5%), "
        "each x its layer share"
    ),
    "total": "the composite ssi_level: 40/35/25 across Layers 1-3 (unchanged)",
}


def _sub_composite(
    layers: dict[str, Any], weights: dict[str, float], layer_keys: tuple[str, ...]
) -> float | None:
    """The composite's own arithmetic restricted to ``layer_keys``.

    Same rule as ``build_superindex``: a scored layer counts weight x layer_share x score over the
    nominal weights of the scored layers; a suppressed (unreliable) layer drops out. None when no
    layer in the group is scored, rather than a manufactured 0.
    """
    level = 0.0
    wsum = 0.0
    for key in layer_keys:
        layer = layers.get(key) or {}
        score = layer.get("score")
        weight = float(weights.get(key, 0.0))
        if score is None or weight <= 0:
            continue
        share = float((layer.get("signal_coverage") or {}).get("layer_share", 1.0))
        level += weight * share * float(score)
        wsum += weight
    return level / wsum if wsum > 0 else None


def split_scores(
    layers: dict[str, Any], weights: dict[str, float], ssi_level: float
) -> dict[str, float | None]:
    """Daily (Layer 2), weekly (Layers 1+3) and total (the composite) SSI scores.

    Signals and sizing still read only the total; these exist for testing and display.
    """
    out: dict[str, float | None] = {
        name: _sub_composite(layers, weights, keys) for name, keys in SCORE_LAYERS.items()
    }
    out["total"] = ssi_level
    return out

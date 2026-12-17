"""Build positioning.json payload."""

from __future__ import annotations

import logging

from datetime import datetime
from typing import Any

import pandas as pd

from src.sentiment_superindex.config import (
    coverage_policy,
    load_config,
    redistribution_policy,
    staleness_policy,
)
from src.sentiment_superindex.data.alignment import max_stale_days_for_cadence
from src.sentiment_superindex.engine.layer2 import (
    derive_layer2_sizing,
    evaluate_layer2_gates,
    hyg_vix_legacy_votes,
)
from src.sentiment_superindex.data.cftc_patterns import (
    pattern_rules,
    pattern_published,
    pattern_signoff_block,
    published_pattern,
    patterns_signed_off,
)
from src.sentiment_superindex.data.pull_all import layer3_for_date, load_all_series, values_as_of
from src.sentiment_superindex.engine.regime_block import build_regime_block
from src.sentiment_superindex.engine.superindex import SCORE_DEFINITIONS, build_superindex
from src.sentiment_superindex.engine.ssi_score import compute_ssi_at_date

logger = logging.getLogger("ssi.positioning")


# Display rounding policy: 2 decimals for every indicator (oscillators, ratios,
# betas, breadth %, spreads, CFTC net positions, etc). 4 decimals is reserved for
# actual currency pairs (e.g. USDCNH) where the extra precision is meaningful.
# No SSI input is currently a currency pair; this set exists so a future FX input
# (e.g. if a currency-pair series is ever added to layer2/layer3) automatically
# gets the wider precision instead of silently defaulting to 2dp.
_CURRENCY_PAIR_KEYS = frozenset(
    {"usdcnh", "eurusd", "gbpusd", "usdjpy", "audusd", "usdcad", "usdchf", "nzdusd"}
)

# Layer-1 display keys → series keys + publication cadence (DATA_SOURCES.yaml).
_LAYER1_INPUT_META: dict[str, dict[str, str]] = {
    "aaii_spread": {"series_key": "aaii_spread", "cadence": "weekly", "schedule_et": "Thu"},
    "naaim_exposure": {"series_key": "naaim_exposure", "cadence": "weekly", "schedule_et": "Wed"},
    "cnn_fg_raw": {"series_key": "cnn_fg", "cadence": "daily"},
    "put_call_ema": {"series_key": "put_call_ema", "cadence": "daily"},
}


def _display_decimals(key: str | None) -> int:
    if key and key.lower() in _CURRENCY_PAIR_KEYS:
        return 4
    return 2


def _round_display(
    value: float | None, *, key: str | None = None, decimals: int | None = None
) -> float | None:
    if value is None:
        return None
    if decimals is None:
        decimals = _display_decimals(key)
    rounded = round(float(value), decimals)
    if abs(rounded) < 10 ** (-decimals):
        rounded = 0.0
    return rounded


def _layer1_inputs_meta(
    series: dict[str, pd.Series],
    as_of: pd.Timestamp,
) -> dict[str, dict[str, Any]]:
    """Per Layer-1 input: cadence, as-of survey/print date, staleness vs dashboard date."""
    out: dict[str, dict[str, Any]] = {}
    as_of_norm = as_of.normalize()
    for display_key, spec in _LAYER1_INPUT_META.items():
        series_key = spec["series_key"]
        s = series.get(series_key)
        as_of_date: str | None = None
        stale_days: int | None = None
        if s is not None and not s.empty:
            sl = s.loc[:as_of].dropna()
            if not sl.empty:
                last_ts = sl.index[-1]
                as_of_date = pd.Timestamp(last_ts).strftime("%Y-%m-%d")
                # stale_days = CALENDAR days between dashboard date and last print (not business days).
                stale_days = int((as_of_norm - pd.Timestamp(last_ts).normalize()).days)
        entry: dict[str, Any] = {
            "cadence": spec["cadence"],
            "as_of": as_of_date,
            "stale_days": stale_days,
            "max_stale_days": max_stale_days_for_cadence(spec["cadence"]),
        }
        if spec.get("schedule_et"):
            entry["schedule_et"] = spec["schedule_et"]
        if series_key == "aaii_spread" and s is not None:
            entry["source"] = s.attrs.get("aaii_source")
        out[display_key] = entry
    return out


def _layer3_display_value(
    layer3_components: dict[str, Any],
    layer3_cftc: dict[str, Any],
    component_key: str,
    cftc_fallback_key: str | None = None,
) -> float | None:
    """Layer-3 display raw: prefer scored component, else CFTC snapshot for UI."""
    raw = layer3_components.get(component_key, {}).get("raw")
    if raw is not None:
        return _round_display(raw, key=component_key)
    if cftc_fallback_key and layer3_cftc:
        fallback = layer3_cftc.get(cftc_fallback_key)
        if fallback is not None:
            return _round_display(float(fallback), key=component_key)
    return None


def _cot_contracts(layer3_cftc: dict[str, Any], key: str) -> float | None:
    value = (layer3_cftc or {}).get(key)
    return round(float(value), 1) if value is not None else None


def _layer3_cftc_meta(
    as_of: pd.Timestamp,
    cftc: dict[str, Any],
    layer3_components: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """COT freshness meta for UI stale-dating (mirrors layer1 inputs_meta shape).

    ``cftc`` carries the *release-calendar* verdict (``check_cftc_freshness`` compares the source
    date against the expected Tuesday), while the SSI gate applies the flat calendar carry cap in
    ``observation_as_of``. On 2026-08-20 those disagreed on one page -- the COT row read "Current"
    while the same three inputs had been dropped from the Layer 3 score -- so the scoring verdict
    is published here too rather than left for the client to reconcile.
    """
    if not cftc:
        return {}
    position_date = cftc.get("position_date")
    stale_days: int | None = None
    position_age_days: int | None = None
    release_date: str | None = None
    if position_date:
        pos_ts = pd.Timestamp(position_date)
        # Holiday-aware (Thanksgiving week releases on Monday): position + 3 days put the
        # 24 Nov 2026 report at Fri 27 Nov when it came out Mon 30 Nov.
        from src.macro_intelligence.data.cot_release import release_date as _cot_release_date

        release_ts = _cot_release_date(pos_ts)
        release_date = release_ts.strftime("%Y-%m-%d")
        position_age_days = int((as_of.normalize() - pos_ts.normalize()).days)
        # Age from the RELEASE date, matching what the scoring path now measures. Reporting the
        # position-date age here while the score used the release-date age put the tile at
        # "9 days, cap 8" on a day the layer was correctly scored -- the same display-versus-
        # scoring contradiction this block already exists to prevent. Both are published: the
        # release age is the one the cap is applied to, the position age is how old the
        # underlying snapshot is.
        stale_days = int((as_of.normalize() - release_ts.normalize()).days)
    signed_off = patterns_signed_off()
    components = layer3_components or {}
    cot_components = [
        components.get(key, {}) for key in ("cftc_fm_net", "cftc_rm_net", "rm_fm_div")
    ]
    scored_in_ssi = any(comp.get("raw") is not None for comp in cot_components)
    excluded_reason = next(
        (comp.get("excluded_reason") for comp in cot_components if comp.get("excluded_reason")),
        None,
    )
    return {
        "cadence": "weekly",
        "schedule_et": "Fri",
        "as_of": position_date,
        "position_date": position_date,
        "release_date": release_date,
        "expected_release": cftc.get("expected_release"),
        "next_release": cftc.get("next_release"),
        "stale_days": stale_days,
        "stale_days_basis": "release_date",
        "position_age_days": position_age_days,
        "max_stale_days": max_stale_days_for_cadence("weekly"),
        "stale": bool(cftc.get("stale")),
        "data_freshness": cftc.get("data_freshness"),
        # The SSI scoring verdict on the same three inputs, so the COT badge cannot read
        # "Current" while the layer beneath it scores without them.
        "scored_in_ssi": scored_in_ssi,
        "excluded_from_score": not scored_in_ssi,
        "excluded_reason": excluded_reason,
        # The active cuts, so the page can describe the rule it is actually displaying instead of
        # carrying its own copy (the flag rows read "FM <20th - RM >45th pct" long after the
        # thresholds moved).
        "pattern_rules": pattern_rules(),
        # Sign-off gate (2026-09-03). While `cftc.positioning_patterns_signoff` is `held`, the
        # SQUEEZE / LIQUIDITY EXIT flags are published as null with the reason attached rather
        # than as booleans computed at thresholds Rohit sir explicitly rejected. The keys stay
        # in the payload so no consumer breaks; they just stop asserting a pattern.
        # `gross_net_divergence_active` is NOT part of that hold -- it is a separate signal.
        "pattern_signoff": pattern_signoff_block(),
        "positioning_pattern": published_pattern(cftc)[0],
        "squeeze_setup": cftc.get("squeeze_setup") if signed_off else None,
        # Rohit 17 Dec 3g: liquidity exit is published as PROVISIONAL while squeeze stays held.
        "liquidity_exit": cftc.get("liquidity_exit") if pattern_published("liquidity_exit") else None,
        "gross_net_divergence_active": cftc.get("gross_net_divergence_active"),
        "pattern_label": published_pattern(cftc)[1],
    }



def _staleness_policy_block() -> dict[str, Any]:
    """The resolved staleness policy, emitted so the UI reads it instead of duplicating it."""
    max_stale_days, default_penalty, penalty_by_signal = staleness_policy()
    min_counts, min_weight_retained = coverage_policy()
    cap_multiple, never_receive = redistribution_policy()
    return {
        "max_stale_days": max_stale_days,
        "weight_penalty": default_penalty,
        "weight_penalty_by_signal": penalty_by_signal,
        "coverage": {
            "min_available_count": min_counts,
            "min_nominal_weight_retained": min_weight_retained,
        },
        "missed_release_rule": (
            "stale = a scheduled release was missed (COT Friday, AAII Thursday). One miss: last "
            "value carried, flagged, weights unchanged. Two or more: input dropped, its weight "
            "redistributed under the cap below; whatever cannot be placed shrinks the layer."
        ),
        "redistribution": {
            "cap_multiple": cap_multiple,
            "never_receive": sorted(never_receive),
            "never_receive_layer1": sorted(redistribution_policy("layer1")[1] - never_receive),
        },
        "source": "SSI_CONFIG.yaml",
    }


def _regime_block_for(as_of: str, ssi_multiplier: float) -> dict[str, Any] | None:
    """Layer 4 regime block, but only for today.

    ``build_regime_block`` takes no ``as_of``: it reads the *current* Runic variable map and the
    *latest* cached ^GSPC close (`regime_block.py:82,54`). Attaching it to a backdated payload
    stamps today's VIX / trend / credit labels onto a historical row. Before this guard, every
    row `scripts/rebuild_ssi_history.py` wrote back to 2015 carried
    ``NORMAL / ABOVE_MA200 / BENIGN`` -- 2026's regime, on a 2015 date. Anyone joining the stored
    history to returns would have been reading look-ahead.

    Returning ``None`` with a reason is the honest answer until Layer 4 can be evaluated
    point-in-time. Layer 4 is not a scored SSI layer, so nothing in ``ssi_level``,
    ``ssi_percentile_5y`` or ``ssi_multiplier`` depends on this.
    """
    # "Today" for Layer 4 is the latest completed session: the regime block reads the latest
    # cached ^GSPC close and the current Runic variables, which describe that close.
    today = latest_completed_session()
    if as_of == today:
        block = build_regime_block(ssi_multiplier)
        if isinstance(block, dict):
            # Stamp the live evaluation so a stored row can prove its labels are point-in-time:
            # the nightly writes this on the row's own date, a rebuild never can (2026-11-23).
            block["evaluated_live"] = True
            block["evaluated_on"] = today
        return block
    return {
        "available": False,
        "reason": (
            "Layer 4 regime is evaluated live only -- build_regime_block() reads the current "
            "Runic variables and the latest SPX close, so it cannot be stamped on a backdated row"
        ),
        "size_mult": round(float(ssi_multiplier), 2),
    }


# What the per-leg size multiplier is, published so the page labels it from the source.
SIZE_MULT_BASIS = (
    "Layer 2 confirmation of this leg's direction: 1.20x when Layer 2 confirms the same side, "
    "1.00x when contested, 0.80x when it confirms the other side or nothing; 1.00x when the leg "
    "is not active or coverage is incomplete. It scales the SSI leg's position size; it is not "
    "VIX x trend (Layer 4 VIX / trend / credit labels are display context only). The portfolio "
    "NAV engine caps it at 1.00x, so there it can only reduce exposure."
)


def _leg_size_mult(
    leg: str,
    active: bool,
    direction: str,
    mult_map: dict[str, Any],
    *,
    coverage_ok: bool,
) -> float:
    """Size multiplier for one SSI leg, judged on whether Layer 2 confirms THAT leg's side.

    Before 2026-10-13 both legs took the header multiplier, which only says Layer 2 confirmed
    *some* direction: a SHORT_CONFIRMED Layer 2 gave an active long leg 1.20x, and the short leg
    read 0.80x whenever Layer 2 was unconfirmed even with no short signal (Rohit 12 Oct, item 16).
    """
    if not active or not coverage_ok:
        return 1.0
    if direction == f"{leg}_CONFIRMED":
        return float(mult_map.get("CONFIRMED", 1.2))
    if direction == "CONTESTED":
        return float(mult_map.get("PARTIAL", 1.0))
    return float(mult_map.get("UNCONFIRMED", 0.8))


# The cash close plus settle time for Yahoo's daily bar. Before this, the 04:00 ET nightly could
# not have the session's close yet.
_CLOSE_SETTLED_MINUTES_ET = 16 * 60 + 30


def latest_completed_session(now: datetime | None = None) -> str:
    """The last NYSE session whose close is in: the date a nightly row actually describes.

    The nightly runs at 08:00 UTC (03:00/04:00 ET). It used to stamp that calendar day on the row
    while every daily input could only hold the PREVIOUS close, so the "2 Dec" row was the 1 Dec
    close, CNN F&G was read from its pre-open "current" score, and a weekly release due later that
    day (NAAIM Wed, COT Fri) counted as already missed (Rohit 2 Dec review, bugs 4 and 13).
    """
    from zoneinfo import ZoneInfo

    from src.macro_intelligence.data.cot_release import last_session_on_or_before

    now_et = (now or datetime.now(ZoneInfo("UTC"))).astimezone(ZoneInfo("America/New_York"))
    day = pd.Timestamp(now_et.date())
    if now_et.hour * 60 + now_et.minute < _CLOSE_SETTLED_MINUTES_ET:
        day -= pd.Timedelta(days=1)
    return last_session_on_or_before(day).strftime("%Y-%m-%d")


def build_positioning_payload(as_of: str | None = None) -> dict[str, Any]:
    as_of = as_of or latest_completed_session()
    cfg = load_config()
    th = cfg.get("thresholds", {})

    superindex = build_superindex(as_of)
    level = float(superindex["ssi_level"])
    # Hand the composite we just built to the percentile lookup rather than letting it build an
    # identical one -- this function is the inner loop of scripts/rebuild_ssi_history.py.
    _, pctile, _ = compute_ssi_at_date(as_of, superindex=superindex)
    as_of_ts = pd.Timestamp(as_of)
    all_series = load_all_series()
    raw_inputs = values_as_of(all_series, as_of_ts)
    layer1_inputs_meta = _layer1_inputs_meta(all_series, as_of_ts)

    layer1 = superindex["layers"].get("layer1", {}).get("components", {})
    layer2 = superindex["layers"].get("layer2", {}).get("components", {})
    layer3 = superindex["layers"].get("layer3", {}).get("components", {})
    hyg_vix_votes = hyg_vix_legacy_votes(as_of)
    gate_summary = evaluate_layer2_gates(layer2, legacy_votes=hyg_vix_votes)
    layer2_status, layer2_count, ssi_mult = derive_layer2_sizing(gate_summary)
    layer3_cftc = layer3_for_date(as_of)

    # Coverage gate (2026-08-18). A gate decision built on a fraction of its inputs is not a
    # market call, so when any layer is UNRELIABLE the size multiplier goes neutral instead of
    # 0.80x / 1.20x. Without this, the 2026-08-18 outage -- four of six Layer 2 inputs lost to
    # a dead ^VIX3M feed -- published "UNCONFIRMED, 0.80x size" as though the market had moved.
    unreliable_layers = {
        key: layer["signal_coverage"].get("unreliable_reason")
        for key, layer in superindex.get("layers", {}).items()
        if layer.get("signal_coverage") and not layer["signal_coverage"].get("reliable", True)
    }
    coverage_ok = not unreliable_layers
    if not coverage_ok:
        logger.error(
            "SSI coverage gate active -- forcing neutral multiplier (was %.2fx): %s",
            ssi_mult,
            "; ".join(f"{k}: {v}" for k, v in unreliable_layers.items()),
        )
        ssi_mult = 1.0
        layer2_status = "COVERAGE_INCOMPLETE"

    long_th = float(th.get("long_entry", -0.6))
    short_th = float(th.get("short_entry", 0.85))
    long_pct_th = float(th.get("long_entry_pctile", 20))
    short_pct_th = float(th.get("short_entry_pctile", 85))

    long_active = (pctile is not None and pctile <= long_pct_th) or level <= long_th
    short_active = (pctile is not None and pctile >= short_pct_th) or level >= short_th

    mult_map = cfg.get("layer2", {}).get("multipliers", {})
    long_mult = _leg_size_mult(
        "LONG", long_active, gate_summary.direction, mult_map, coverage_ok=coverage_ok
    )
    short_mult = _leg_size_mult(
        "SHORT", short_active, gate_summary.direction, mult_map, coverage_ok=coverage_ok
    )

    layers_out: dict[str, Any] = {}
    for layer_key, layer in superindex.get("layers", {}).items():
        layer_out: dict[str, Any] = {
            "score": round(layer["score"], 4) if layer.get("score") is not None else None,
            # Carried through so a client rendering a suppressed layer has the real number over
            # the surviving inputs instead of inventing one (see _build_layer).
            "partial_score": (
                round(layer["partial_score"], 4)
                if layer.get("partial_score") is not None
                else None
            ),
            "weight": layer.get("weight"),
            "effective_weight": layer.get("effective_weight"),
            "components": layer.get("components", {}),
        }
        if layer.get("signal_coverage"):
            layer_out["signal_coverage"] = layer["signal_coverage"]
        layers_out[layer_key] = layer_out

    return {
        "date": as_of,
        "ssi_level": round(level, 4),
        "ssi_percentile_5y": round(pctile, 2) if pctile is not None else None,
        # Separate variables (Rohit 5 Nov): daily = Layer 2, weekly = Layers 1+3, total = the
        # composite above. Signals and sizing below still read only the total.
        **{
            # `+ 0.0` collapses a rounded -0.0, which the stored-history contract forbids.
            f"ssi_{name}_score": (round(value, 4) + 0.0 if value is not None else None)
            for name in ("daily", "weekly", "total")
            for value in [(superindex.get("scores") or {}).get(name)]
        },
        "score_definitions": SCORE_DEFINITIONS,
        "layer2_status": layer2_status,
        "layer2_confirmed_count": layer2_count,
        "ssi_multiplier": ssi_mult,
        "coverage_ok": coverage_ok,
        "coverage_unreliable_layers": unreliable_layers,
        "layer2_gate_direction": gate_summary.direction,
        "layer2_gate_label": gate_summary.label,
        "regime": _regime_block_for(as_of, ssi_mult),
        "layers": layers_out,
        "signals": {
            "size_mult_basis": SIZE_MULT_BASIS,
            "long": {
                "size_mult": long_mult,
                "entry_threshold": long_th,
                "active": long_active,
            },
            "short": {
                "size_mult": short_mult,
                "entry_threshold": short_th,
                "active": short_active,
            },
        },
        # Published so consumers stop keeping their own copy of these numbers. The Nuxt
        # freshness util used to hardcode "mirrors SSI_CONFIG.yaml" values; a mirror that
        # cannot be checked is a mirror that eventually lies.
        "staleness_policy": _staleness_policy_block(),
        "inputs_meta": {
            "layer1": layer1_inputs_meta,
            "layer3_cftc": _layer3_cftc_meta(as_of_ts, layer3_cftc, layer3),
        },
        "inputs": {
            "layer2_votes": gate_summary.votes,
            "layer2_gate_votes": gate_summary.votes,
            "layer2_gate_confirmed_count": gate_summary.confirmed_count,
            "layer2_gate_conf_long": gate_summary.conf_long,
            "layer2_gate_conf_short": gate_summary.conf_short,
            "layer2_gate_direction": gate_summary.direction,
            "layer2_gate_label": gate_summary.label,
            "layer3_cftc": layer3_cftc,
            "layer1": {
                "aaii_spread": _round_display(raw_inputs.get("aaii_spread"), key="aaii_spread"),
                "naaim_exposure": _round_display(raw_inputs.get("naaim_exposure"), key="naaim_exposure"),
                "put_call_ema": _round_display(raw_inputs.get("put_call_ema"), key="put_call_ema"),
                "cnn_fg_raw": _round_display(raw_inputs.get("cnn_fg"), key="cnn_fg"),
            },
            "layer2": {
                "mcclellan": _round_display(raw_inputs.get("mcclellan"), key="mcclellan"),
                "nh_nl_ratio": _round_display(raw_inputs.get("nh_nl_ratio"), key="nh_nl_ratio"),
                "hyg_lqd": _round_display(raw_inputs.get("hyg_lqd"), key="hyg_lqd"),
                "skew": _round_display(raw_inputs.get("skew"), key="skew"),
                "vix_ratio": _round_display(raw_inputs.get("vix_ratio"), key="vix_ratio"),
                "pct_above_200dma": _round_display(raw_inputs.get("pct_above_200dma"), key="pct_above_200dma"),
            },
            "layer3": {
                "rbsa_cta": _round_display(layer3.get("rbsa_cta", {}).get("raw"), key="rbsa_cta"),
                # Display the net contracts; the scored value is net / OI (Rohit 17 Dec 3b/3c).
                "cftc_fm_net": _cot_contracts(layer3_cftc, "fm_net")
                if _cot_contracts(layer3_cftc, "fm_net") is not None
                else _layer3_display_value(layer3, layer3_cftc, "cftc_fm_net", "fm_net"),
                "cftc_rm_net": _cot_contracts(layer3_cftc, "rm_net")
                if _cot_contracts(layer3_cftc, "rm_net") is not None
                else _layer3_display_value(layer3, layer3_cftc, "cftc_rm_net", "rm_net"),
                "rm_fm_div": _layer3_display_value(
                    layer3, layer3_cftc, "rm_fm_div", "rm_fm_divergence"
                ),
            },
            "layer1_components": layer1,
            "layer2_components": layer2,
            "layer3_components": layer3,
        },
        "validation": {
            "threshold_source": "SSI_CONFIG.yaml",
            "design_percentile": cfg.get("ssi_score", {}).get("design_percentile", 20),
            "composite_model": "3-layer superindex (40/35/25 z-score layer means)",
            "notes": "Empirical sweep: run scripts/run_ssi_threshold_sweep.py",
        },
    }

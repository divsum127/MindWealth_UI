"""Staleness caps and carried-forward weight penalties for SSI inputs."""

from __future__ import annotations

import pandas as pd

from src.sentiment_superindex.config import (
    SSI_INPUT_CADENCE,
    publication_lag_days,
    redistribution_policy,
    release_period_days,
    staleness_policy,
    weight_penalty_for,
)


# Inputs built from the CFTC TFF report; they follow cot_release.release_date, not a flat lag.
COT_SERIES_KEYS = frozenset({"cftc_fm_net", "cftc_rm_net", "rm_fm_div"})


def input_cadence(series_key: str) -> str:
    return SSI_INPUT_CADENCE.get(series_key, "weekly")


def calendar_stale_days(as_of: pd.Timestamp, last_obs: pd.Timestamp) -> int:
    return (as_of.normalize() - pd.Timestamp(last_obs).normalize()).days


def observation_as_of(
    series: pd.Series | None,
    as_of: pd.Timestamp,
    *,
    series_key: str,
    max_stale_days: dict[str, int] | None = None,
    stale_weight_penalty: float | None = None,
) -> tuple[float | None, int | None, float]:
    """Last observation ≤ as_of with cadence-aware drop + carry-forward weight penalty.

    Returns (raw_value, stale_days, weight_multiplier).
    weight_multiplier is 0 when dropped (beyond max_stale_days or no data),
    1.0 on the print date, else stale_weight_penalty.
    """
    if max_stale_days is None:
        max_stale_days, _, _ = staleness_policy()
    if stale_weight_penalty is None:
        stale_weight_penalty = weight_penalty_for(series_key)

    if series is None or series.empty:
        return None, None, 0.0

    # Availability, not just recency. A CFTC print is dated to its Tuesday position snapshot but
    # is not published until the Friday, so selecting on the observation's own date made a
    # Tuesday value usable from Tuesday -- three days before anyone could have seen it. Every
    # historical Wed/Thu Layer 3 value was built on data the market did not yet have. Cutting on
    # the release date removes that look-ahead; ``publication_lag_days`` is 0 for every signal
    # that publishes on its own date, so nothing else moves.
    lag = publication_lag_days(series_key)
    cot_calendar = series_key in COT_SERIES_KEYS
    if cot_calendar:
        # COT reports follow the real release calendar (Rohit 30 Nov 2026, decision 6): Friday of
        # the position week, pushed a business day per Wed-Fri federal holiday (Thanksgiving week
        # -> Monday). A flat 3-day lag made the 24 Nov 2026 report usable on Fri 27 Nov, three
        # sessions before it was public, and aged it from that date.
        from src.macro_intelligence.data.cot_release import public_as_of

        sl = public_as_of(series.dropna(), pd.Timestamp(as_of))
        sl = sl.dropna() if sl is not None else pd.Series(dtype=float)
    else:
        cutoff = pd.Timestamp(as_of) - pd.Timedelta(days=lag) if lag else as_of
        sl = series.loc[:cutoff].dropna()
    if sl.empty:
        return None, None, 0.0

    last_ts = sl.index[-1]
    raw = float(sl.iloc[-1])
    # Age from the release date too, for the same reason: an 8-day weekly cap measured from the
    # Tuesday expires on the Wednesday/Thursday *before* Friday's print can arrive, so Layer 3
    # dropped out of the composite every Wed/Thu by construction.
    if cot_calendar:
        from src.macro_intelligence.data.cot_release import release_date as _cot_release_date

        release_ts = _cot_release_date(last_ts)
    else:
        release_ts = pd.Timestamp(last_ts) + pd.Timedelta(days=lag)
    stale_days = calendar_stale_days(as_of, release_ts)
    cadence = input_cadence(series_key)
    max_days = int(max_stale_days.get(cadence, max_stale_days["weekly"]))

    if stale_days > max_days:
        return None, stale_days, 0.0

    # One missed release carries at full weight (SSI_CONFIG staleness.weight_penalty is 1.0 since
    # 2026-10-13); the multiplier stays configurable rather than hardcoded.
    weight_mult = 1.0 if stale_days == 0 else float(stale_weight_penalty)
    return raw, stale_days, weight_mult


def missed_releases(
    series_key: str,
    stale_days: int | None,
    *,
    series: pd.Series | None = None,
    as_of: pd.Timestamp | str | None = None,
) -> int | None:
    """Scheduled releases missed since the last print, for weekly/monthly inputs.

    ``stale_days`` is already measured from the release date, so 0-6 days on a weekly input is
    the current print, 7-13 is one missed release (carried, flagged), 14+ is two or more (dropped).
    None for daily inputs, where the calendar carry cap in ``max_stale_days`` applies instead.

    COT inputs, when ``series`` and ``as_of`` are given, count the releases that were actually due
    by the ``as_of`` close on the CFTC calendar. "7 days" is not a miss in a holiday week: on Fri
    27 Nov 2026 the 17 Nov report was 7 days old but the next one was not due until Mon 30 Nov.
    """
    if stale_days is None:
        return None
    if series_key in COT_SERIES_KEYS and series is not None and as_of is not None:
        from src.macro_intelligence.data.cot_release import (
            last_session_on_or_before,
            public_as_of,
            release_date,
        )

        public = public_as_of(series.dropna(), pd.Timestamp(as_of))
        if public is not None and not public.empty:
            session = last_session_on_or_before(pd.Timestamp(as_of))
            pos = pd.Timestamp(public.index[-1]).normalize()
            missed = 0
            for _ in range(60):
                pos += pd.Timedelta(days=7)
                if release_date(pos) > session:
                    break
                missed += 1
            return missed
    period = release_period_days(input_cadence(series_key))
    if not period:
        return None
    return max(0, int(stale_days) // period)


def _base_weights(
    input_keys: list[str],
    components: dict[str, dict],
    nominal_weights: dict[str, float],
) -> dict[str, float]:
    """Nominal x carry multiplier for every input that is actually scored."""
    base: dict[str, float] = {}
    for key in input_keys:
        comp = components.get(key, {})
        if comp.get("raw") is None or comp.get("excluded_from_score"):
            continue
        nominal = nominal_weights.get(key, 0.0)
        if nominal <= 0:
            continue
        mult = float(comp.get("weight_multiplier", 1.0))
        if mult <= 0:
            continue
        base[key] = nominal * mult
    return base


def effective_input_weights(
    input_keys: list[str],
    components: dict[str, dict],
    nominal_weights: dict[str, float],
    *,
    layer_key: str | None = None,
) -> dict[str, float]:
    """Within-layer weights after dropped inputs are redistributed under a cap.

    Rohit 12 Oct 2026, item 14. A dropped input's weight goes to the surviving inputs pro rata to
    their nominal weights, but only to inputs allowed to receive it (never RBSA, never CNN F&G,
    and in Layer 1 never AAII) and only up to ``cap_multiple`` x each input's nominal. Whatever
    cannot be placed is left unplaced, so the weights returned can sum to less than 1.0; that
    shortfall is the amount by which the layer's share of the composite shrinks.

    This replaced renormalising the survivors to 1.0, which on 2026-10-13 had RBSA at 39.2% of
    Layer 3 against a 15% nominal.
    """
    base = _base_weights(input_keys, components, nominal_weights)
    if not base:
        return {key: 0.0 for key in input_keys}
    cap_multiple, never_receive = redistribution_policy(layer_key)
    nominal_total = sum(max(nominal_weights.get(key, 0.0), 0.0) for key in input_keys)
    lost = max(nominal_total - sum(base.values()), 0.0)
    eff = dict(base)
    eps = 1e-12
    open_keys = [key for key in eff if key not in never_receive]
    while lost > eps and open_keys:
        room = {
            key: cap_multiple * nominal_weights[key] - eff[key]
            for key in open_keys
            if cap_multiple * nominal_weights[key] - eff[key] > eps
        }
        if not room:
            break
        room_nominal = sum(nominal_weights[key] for key in room)
        placed = 0.0
        for key, space in room.items():
            add = min(space, lost * nominal_weights[key] / room_nominal)
            eff[key] += add
            placed += add
        lost -= placed
        open_keys = [key for key in room if cap_multiple * nominal_weights[key] - eff[key] > eps]
        if placed <= eps:
            break
    scale = nominal_total if nominal_total > 0 else 1.0
    return {key: (eff[key] / scale if key in eff else 0.0) for key in input_keys}

"""Per-combo hit-rate horizons, direction, and display metadata."""

from __future__ import annotations

from typing import Any

from src.macro_intelligence.config import load_config
from src.macro_intelligence.engine.episodes import LOW_N_EPISODES, VALIDATED_MIN_EPISODES  # Rohit 7 Nov
from src.macro_intelligence.engine.hit_rates import raw_hit_rate

MIN_EPISODES_HIT_RATE_DEFAULT = 5

_HORIZON_LABELS = {
    "spx_1w": "1W",
    "spx_2w": "2W",
    "spx_1m": "1M",
    "spx_3m": "3M",
    "spx_6m": "6M",
    "spx_9m": "9M",
    "spx_12m": "12M",
}


def _combo_cfg(letter: str) -> dict[str, Any]:
    cfg = load_config().get("combo_hit_rates", {})
    return cfg.get(letter.upper(), {})


def combo_bullish(letter: str) -> bool | None:
    """True = SPX up is success; False = SPX down is success; None = no return HR."""
    direction = _combo_cfg(letter).get("direction")
    if direction == "bullish":
        return True
    if direction == "bearish":
        return False
    return None


def combo_show_hit_rate(letter: str) -> bool:
    return bool(_combo_cfg(letter).get("show_hit_rate", True))


def min_episodes_for_hit_rate(letter: str) -> int:
    """Minimum mature episodes before briefing shows an actionable hit rate (D6: Combo C n=4)."""
    cfg = _combo_cfg(letter)
    raw = cfg.get("min_episodes_for_hit_rate", MIN_EPISODES_HIT_RATE_DEFAULT)
    try:
        return max(1, int(raw))
    except (TypeError, ValueError):
        return MIN_EPISODES_HIT_RATE_DEFAULT


def combo_primary_horizon(letter: str) -> str | None:
    return _combo_cfg(letter).get("primary_horizon")


def combo_secondary_horizon(letter: str) -> str | None:
    return _combo_cfg(letter).get("secondary_horizon")


def horizon_display_label(horizon_col: str | None) -> str:
    if not horizon_col:
        return "—"
    return _HORIZON_LABELS.get(horizon_col, horizon_col.upper().replace("SPX_", ""))


def combo_hit_rate_stats(letter: str) -> dict[str, Any]:
    """Primary (and optional secondary) hit rate from historical combo fires."""
    cfg = _combo_cfg(letter)
    primary = combo_primary_horizon(letter) or "spx_3m"
    secondary = combo_secondary_horizon(letter)
    publication_status = str(cfg.get("publication_status") or "published").upper()
    if publication_status == "PENDING":
        return {
            "show_hit_rate": True,
            "publication_status": "PENDING",
            "publication_reason": cfg.get("publication_reason"),
            "insufficient_episodes": False,
            "primary_horizon": primary,
            "primary_label": horizon_display_label(primary),
            "hit_rate_primary": None,
            "avg_return_primary": None,
            "n_obs_primary": None,
            "hit_rate_secondary": None,
            "avg_return_secondary": None,
            "secondary_label": horizon_display_label(secondary) if secondary else None,
            "n_obs_secondary": None,
        }
    if not combo_show_hit_rate(letter):
        return {
            "show_hit_rate": False,
            "primary_horizon": None,
            "primary_label": "N/A",
            "hit_rate_primary": None,
            "avg_return_primary": None,
            "hit_rate_secondary": None,
            "avg_return_secondary": None,
            "secondary_label": None,
        }
    if cfg.get("two_way"):
        # Combo A works both ways (Rohit 15 Oct): no single bullish number. BRAVE and FEARFUL are
        # scored separately and shown as PROVISIONAL (see combo_a_split.py).
        from src.macro_intelligence.engine.combo_a_split import load_combo_a_split

        return {
            "show_hit_rate": True,
            "publication_status": "PROVISIONAL",
            "publication_reason": "Combo A is two-way; BRAVE and FEARFUL are scored separately and are provisional.",
            "insufficient_episodes": False,
            "primary_horizon": primary,
            "primary_label": horizon_display_label(primary),
            "hit_rate_primary": None,
            "avg_return_primary": None,
            "n_obs_primary": None,
            "hit_rate_secondary": None,
            "avg_return_secondary": None,
            "secondary_label": horizon_display_label(secondary) if secondary else None,
            "n_obs_secondary": None,
            "split": load_combo_a_split(),
        }
    bullish = combo_bullish(letter)
    if bullish is None:
        bullish = True
    validated = cfg.get("validated_display") or {}
    validated_primary = validated.get("primary")
    if validated_primary:
        validated_secondary = validated.get("secondary") or {}
        # macro_tasks 3a.1: "validated" needs a dated fire list, de-duplicated episodes, >= 3
        # matured episodes (Rohit 7 Nov; 3-7 carries low_n_flag), an edge over base rate and
        # Rohit's 9 Oct rules b-e. A frozen panel has not passed b-e, so it is PROVISIONAL (D moves
        # here) unless CONFIG says it passed.
        n_val = int(validated_primary.get("n") or 0)
        passed = bool(validated.get("passed_rules_b_to_e")) and n_val >= VALIDATED_MIN_EPISODES
        # Rohit 16 Oct call T368: "are we cheating ... using this repetition when they're so close
        # to each other?" The frozen panel counts weekly rows; show the same horizon on the stored
        # fires collapsed to episodes (shared 4-week rule) beside it.
        from src.macro_intelligence.engine.episodes import episode_hit_rate

        ep = episode_hit_rate(letter, primary, bullish)
        episode_check = {
            "n_episodes": ep.get("n_obs"),
            "fire_rows": ep.get("fire_rows"),
            "hit_rate": ep.get("hit_rate"),
            "avg_return": ep.get("avg_return"),
            "horizon_label": horizon_display_label(primary),
            "period": ep.get("period"),
        }
        return {
            "episode_check": episode_check,
            "low_n_flag": VALIDATED_MIN_EPISODES <= n_val < LOW_N_EPISODES,
            "show_hit_rate": True,
            "publication_status": "VALIDATED" if passed else "PROVISIONAL",
            "provisional_reason": None if passed else (
                "frozen study panel; not yet tested against the 9 Oct rules b-e"
            ),
            "validated_source": validated.get("source"),
            "validated_config_id": validated.get("config_id"),
            "insufficient_episodes": False,
            "min_episodes_required": min_episodes_for_hit_rate(letter),
            "primary_horizon": primary,
            "primary_label": horizon_display_label(primary),
            "hit_rate_primary": validated_primary.get("hit_rate"),
            "avg_return_primary": validated_primary.get("avg_return"),
            "n_obs_primary": int(validated_primary.get("n") or 0),
            "hit_rate_secondary": validated_secondary.get("hit_rate"),
            "avg_return_secondary": validated_secondary.get("avg_return"),
            "secondary_label": horizon_display_label(secondary) if secondary else None,
            "n_obs_secondary": (
                int(validated_secondary.get("n") or 0) if validated_secondary else None
            ),
        }
    # macro_tasks 3a.1/3a.2/3a.3: count de-duplicated episodes (4-week rule, F one per 26-week
    # window), never raw weekly rows, and never WATCH rows.
    from src.macro_intelligence.engine.episodes import RULE_TEXT, combo_episodes, episode_hit_rate

    primary_stats = episode_hit_rate(letter, primary, bullish)
    secondary_stats = episode_hit_rate(letter, secondary, bullish) if secondary else None
    n_primary = int(primary_stats.get("n_obs") or 0)
    min_n = min_episodes_for_hit_rate(letter)
    insufficient = n_primary < min_n
    base = {
        "show_hit_rate": True,
        "insufficient_episodes": insufficient,
        "min_episodes_required": min_n,
        "primary_horizon": primary,
        "primary_label": horizon_display_label(primary),
        "n_obs_primary": n_primary,
        "n_episodes": primary_stats.get("n_episodes"),
        "fire_rows": primary_stats.get("fire_rows"),
        "episode_period": primary_stats.get("period"),
        "episode_rule": RULE_TEXT,
        "episodes": combo_episodes(letter),
        "low_n_flag": VALIDATED_MIN_EPISODES <= n_primary < LOW_N_EPISODES,
        "secondary_label": horizon_display_label(secondary) if secondary else None,
        "n_obs_secondary": secondary_stats.get("n_obs") if secondary_stats else None,
        "validated_source": "combo_fires episodes (runic.db)",
    }
    if insufficient:
        return {**base, "hit_rate_primary": None, "avg_return_primary": None,
                "hit_rate_secondary": None, "avg_return_secondary": None}
    return {
        **base,
        "publication_status": "PROVISIONAL",
        "provisional_reason": (
            f"{n_primary} matured episodes"
            + (", low n (flagged)" if VALIDATED_MIN_EPISODES <= n_primary < LOW_N_EPISODES else "")
            + "; not yet tested against the 9 Oct rules b-e"
        ),
        "hit_rate_primary": primary_stats.get("hit_rate"),
        "avg_return_primary": primary_stats.get("avg_return"),
        "median_return_primary": primary_stats.get("median_return"),
        "hit_rate_secondary": secondary_stats.get("hit_rate") if secondary_stats else None,
        "avg_return_secondary": secondary_stats.get("avg_return") if secondary_stats else None,
    }


def hit_rate_reason_clause(stats: dict[str, Any]) -> str:
    """Full hit-rate phrase for dominant_reason (neutral, numeric)."""
    if not stats.get("show_hit_rate"):
        return "Timing signal only (no validated hit rate)."
    if stats.get("publication_status") == "PENDING":
        return "Hit-rate publication pending validation."
    if stats.get("publication_status") == "PROVISIONAL" and "split" in stats:
        return "Scored separately as BRAVE and FEARFUL; provisional, not validated."
    if stats.get("insufficient_episodes"):
        n_obs = stats.get("n_obs_primary") or 0
        min_n = stats.get("min_episodes_required", MIN_EPISODES_HIT_RATE_DEFAULT)
        return f"Insufficient episodes for validated hit rate (n={n_obs}, need ≥{min_n})."
    hr = stats.get("hit_rate_primary")
    n_obs = stats.get("n_obs_primary") or 0
    label = stats.get("primary_label", "3M")
    if hr is None or n_obs == 0:
        return f"No mature hit-rate data at {label} horizon."
    if stats.get("publication_status") == "PROVISIONAL":
        return f"{hr * 100:.0f}% {label} hit rate (provisional, n={n_obs} episodes)."
    return f"{hr * 100:.0f}% {label} hit rate."


def hit_rate_reason_short(stats: dict[str, Any]) -> str | None:
    """Compact hit-rate for outrank parens; None when not displayable."""
    if not stats.get("show_hit_rate"):
        return None
    if stats.get("publication_status") == "PENDING":
        return "pending validation"
    if stats.get("publication_status") == "PROVISIONAL" and "split" in stats:
        return "provisional BRAVE/FEARFUL split"
    if stats.get("insufficient_episodes"):
        return "insufficient episodes"
    hr = stats.get("hit_rate_primary")
    n_obs = stats.get("n_obs_primary") or 0
    if hr is None or n_obs == 0:
        return None
    label = stats.get("primary_label", "3M")
    return f"{hr * 100:.0f}% {label}"


def format_reason_hit_rate(letter: str) -> str:
    return hit_rate_reason_clause(combo_hit_rate_stats(letter))


def format_reason_hit_rate_short(letter: str) -> str | None:
    return hit_rate_reason_short(combo_hit_rate_stats(letter))


def combo_fed_cycle_slice_stats(letter: str) -> dict[str, Any] | None:
    """Fed-cycle slice table for combos with validated D5-style breakdown (e.g. Combo D)."""
    slice_cfg = _combo_cfg(letter).get("fed_cycle_slices")
    if not slice_cfg:
        return None
    min_n = int(slice_cfg.get("min_episodes", 10))
    regimes = slice_cfg.get("regimes") or []
    validated = slice_cfg.get("validated") or {}
    primary = combo_primary_horizon(letter) or "spx_3m"
    secondary = combo_secondary_horizon(letter)
    horizons = [h for h in (primary, secondary) if h]

    slices: list[dict[str, Any]] = []
    for regime in regimes:
        reg_data = validated.get(regime, {})
        horizon_stats: dict[str, Any] = {}
        for horizon in horizons:
            hdata = reg_data.get(horizon, {})
            n = int(hdata.get("n") or 0)
            horizon_stats[horizon] = {
                "label": horizon_display_label(horizon),
                "n": n,
                "hit_rate": hdata.get("hit_rate"),
                "avg_return": hdata.get("avg_return"),
                "verdict": "USE" if n >= min_n else "CANNOT USE",
            }
        primary_n = int((reg_data.get(primary) or {}).get("n") or 0)
        slices.append(
            {
                "fed_cycle": regime,
                "verdict": "USE" if primary_n >= min_n else "CANNOT USE",
                "horizons": horizon_stats,
            }
        )

    return {
        "min_episodes": min_n,
        "validated_source": slice_cfg.get("validated_source"),
        "validated_config_id": slice_cfg.get("validated_config_id"),
        "slices": slices,
    }


def format_hit_rate_display(stats: dict[str, Any]) -> tuple[str, str]:
    """Return (hit_rate_cell, avg_return_cell) for briefing table."""
    if not stats.get("show_hit_rate"):
        return "N/A", "N/A"
    if stats.get("publication_status") == "PENDING":
        return "pending", "pending"
    if stats.get("publication_status") == "PROVISIONAL" and "split" in stats:
        return "provisional split", "provisional split"
    if stats.get("insufficient_episodes"):
        return "insufficient episodes", "—"
    hr = stats.get("hit_rate_primary")
    avg = stats.get("avg_return_primary")
    label = stats.get("primary_label", "3M")
    hr_txt = f"{hr * 100:.1f}% ({label})" if hr is not None else "—"
    if hr is not None and stats.get("publication_status") == "PROVISIONAL" and "split" not in stats:
        hr_txt += f" provisional n={stats.get('n_obs_primary')}"
    if avg is not None:
        avg_txt = f"{avg:+.1f}% ({label})"
    else:
        avg_txt = "—"
    return hr_txt, avg_txt


def posture_display(raw: str | None) -> str:
    """Map internal posture codes to briefing labels."""
    if not raw:
        return "NEUTRAL"
    mapping = {
        "TACTICAL_BRAVE": "TACTICAL EASY MONEY",
        "TACTICAL_EASY_MONEY": "TACTICAL EASY MONEY",
        "STRATEGIC_BRAVE": "STRATEGIC EASY MONEY",
        "STRATEGIC_EASY_MONEY": "STRATEGIC EASY MONEY",
        "TACTICAL_FEARFUL_STRATEGIC_BRAVE": "TACTICAL TIGHT MONEY / STRATEGIC EASY MONEY",
        "TACTICAL_FEARFUL_STRATEGIC_EASY_MONEY": "TACTICAL TIGHT MONEY / STRATEGIC EASY MONEY",
        "TACTICAL_TIGHT_MONEY": "TACTICAL TIGHT MONEY",
        "TACTICAL_TIGHT_MONEY_STRATEGIC_EASY_MONEY": "TACTICAL TIGHT MONEY / STRATEGIC EASY MONEY",
        "TACTICAL_EASY_MONEY_STRATEGIC_TIGHT_MONEY": "TACTICAL EASY MONEY / STRATEGIC TIGHT MONEY",
        "STRATEGIC_TIGHT_MONEY": "STRATEGIC TIGHT MONEY",
        "TACTICAL_FEARFUL": "TACTICAL TIGHT MONEY",
    }
    return mapping.get(raw, raw.replace("_", " "))

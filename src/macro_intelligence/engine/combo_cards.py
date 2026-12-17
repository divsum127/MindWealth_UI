"""Per-card evidence, G1/G2 live signals, D/D-confirmed cards and the site banner (Rohit 30 Nov 2026).

* ``combo_cards`` (decisions 9 + 10): every card shows episodes, hit rate, base for its own horizon
  and sample, a one-sided binomial p-value and the grade from ``evidence_wording.py``. Numbers
  come from the research files when present (R2 bed_cards for A/B/C/D/D_CONF/E, R3 vxts_cot for F,
  R1 g for G1/G2); otherwise they are computed from the stored combo episodes (engine/episodes.py)
  against a daily SPX base over the same sample.
* ``g_signals`` (decision 5): G1/G2 replayed DAILY on official closes over the full history
  (engine/g_lifecycle.py), persisted to runic.db, with today's state, legs, evidence and history.
* ``site_banner``: only on the day of a fire, re-fire or state change; never for a card labelled
  "No better than normal".
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.macro_intelligence.config import load_config
from src.macro_intelligence.engine import evidence_wording as ew

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[3]
HORIZON_SESSIONS = {"1W": 5, "2W": 10, "1M": 21, "3M": 63, "6M": 126, "9M": 189, "12M": 252}
# Rohit email 13 Dec 2026, point 2 (his wording). Records: rohit_30nov_runic/bed_cards full_results.json.
B_CFTC_ALSO_MET = ("B with CFTC also met: 4 of 4 up at 3M vs 75% normally. Few episodes (4), not yet judged.")
B_PRE_2009_CAVEAT = ("No edge before 2009 without CFTC (20 episodes from 1997: 60% up at 3M vs 68% normally).")


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{round(float(x) * 100)}%"


def binom_p(hits: int, n: int, base: float | None) -> float | None:
    if not n or base is None:
        return None
    from scipy.stats import binomtest

    return float(binomtest(int(hits), int(n), float(base), alternative="greater").pvalue)


def _read_json(rel: str | None) -> dict[str, Any] | None:
    if not rel:
        return None
    path = ROOT / rel
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------------------------------- panel
def load_close_panel(spx: pd.Series | None = None) -> pd.DataFrame:
    """Daily closes: SPX, VIX, VXTS (VIX3M/VIX), HY OAS and its 4w / 13w change in bps.

    VIX / VXTS / HY are the stored ``daily_readings`` (official closes since the 30 Nov move of the
    nightly to after the close); SPX is Yahoo ^GSPC merged over the SSI cache CSV. Same build as R1.
    """
    from src.macro_intelligence.db.connection import get_connection

    with get_connection() as conn:
        ser = {}
        for v in ("VIX", "VXTS", "HY"):
            rows = conn.execute(
                "SELECT date, raw_value FROM daily_readings WHERE var_id=? AND raw_value IS NOT NULL ORDER BY date",
                (v,),
            ).fetchall()
            ser[v] = pd.Series({pd.Timestamp(r["date"]): float(r["raw_value"]) for r in rows}, dtype=float).sort_index()
    if spx is None:
        from src.macro_intelligence.data.pull_all import load_spx_daily

        spx = load_spx_daily()
    try:
        from src.config_paths import MACRO_INTEL_DATA_DIR

        df = pd.read_csv(MACRO_INTEL_DATA_DIR / "ssi" / "yahoo" / "gspc.csv", parse_dates=["date"])
        csv = df.set_index("date")["close"].astype(float)
        csv = csv[~csv.index.duplicated(keep="last")]
        spx = csv if spx is None or spx.empty else spx.combine_first(csv)
    except Exception:
        pass
    spx = spx[~spx.index.duplicated(keep="last")].sort_index().dropna()
    from src.macro_intelligence.data.hy_release import stored_by_observation

    return build_close_panel(spx, ser["VIX"], ser["VXTS"], ser["HY"], stored_by_observation())


def build_close_panel(
    spx: pd.Series, vix: pd.Series, vxts: pd.Series, hy: pd.Series, hy_obs: pd.Series | None = None
) -> pd.DataFrame:
    """``hy_obs`` (HY by observation date) adds the ``*_known`` columns: the value public at that
    close, one session behind the same-day columns (Rohit 11 Dec point 3; see data/hy_release.py)."""
    idx = spx.index[spx.index >= "2006-01-01"]
    d = pd.DataFrame(index=idx)
    d["spx"] = spx.reindex(idx)
    d["vix"] = vix.reindex(idx).ffill(limit=3)
    d["vxts"] = vxts.reindex(idx).ffill(limit=3)
    hy = hy.where(hy < 50, hy / 100.0)
    hy_daily = hy.reindex(hy.index.union(idx)).ffill()
    for name, days in (("hy_4w_bps", 28), ("hy_13w_bps", 91)):
        lag = hy_daily.reindex(idx - pd.Timedelta(days=days), method="ffill").to_numpy()
        d[name] = (hy_daily.reindex(idx).to_numpy() - lag) * 100.0
    d["hy"] = hy_daily.reindex(idx)
    obs = hy if hy_obs is None else hy_obs
    obs_daily = obs.reindex(obs.index.union(idx)).ffill()
    d["hy_known"] = obs_daily.reindex(idx).shift(1)
    for name, days in (("hy_4w_bps", 28), ("hy_13w_bps", 91)):
        lag = obs_daily.reindex(idx - pd.Timedelta(days=days), method="ffill").to_numpy()
        d[f"{name}_known"] = pd.Series((obs_daily.reindex(idx).to_numpy() - lag) * 100.0, index=idx).shift(1)
    start = str((load_config().get("g_lifecycle") or {}).get("sample_start", "2007-01-03"))
    return d[(d.index >= start) & d["vxts"].notna() & d["vix"].notna() & d["spx"].notna()]


def g_hy_columns(d: pd.DataFrame, variant: str) -> tuple[str, str]:
    """(HY change column, HY level column) for a G signal: decision-time or same-day values."""
    from src.macro_intelligence.data.hy_release import known_at_close_enabled

    cfg = load_config().get("named_combos", {}).get(variant, {}) or {}
    col = "hy_4w_bps" if int(cfg.get("hy_change_weeks", 4 if variant == "G1" else 13)) == 4 else "hy_13w_bps"
    if known_at_close_enabled(variant) and f"{col}_known" in d:
        return f"{col}_known", "hy_known"
    return col, "hy"


def g_fire_series(d: pd.DataFrame, variant: str) -> np.ndarray:
    cfg = load_config().get("named_combos", {}).get(variant, {}) or {}
    col, _ = g_hy_columns(d, variant)
    hy = np.nan_to_num(d[col].to_numpy(), nan=-999)
    return (
        (d["vxts"].to_numpy() < float(cfg.get("vxts_max", 1.0 if variant == "G1" else 1.05)))
        & (hy >= float(cfg.get("hy_widen_bps", 30 if variant == "G1" else 40)))
        & (d["vix"].to_numpy() <= float(cfg.get("vix_max", 20)))
    )


# ------------------------------------------------------------------------------------ G signals
def _badge_enabled(cfg_value: Any, variant: str) -> bool:
    """``g_lifecycle.escalated_badge`` is a bool or a per-signal map {G1: bool, G2: bool}."""
    if isinstance(cfg_value, dict):
        return bool(cfg_value.get(variant, False))
    return bool(cfg_value)


def build_g_signals(
    as_of: str,
    panel: pd.DataFrame | None = None,
    *,
    persist: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return (g_signals, g_lifecycle_params) for ``as_of`` from a full-history daily replay."""
    from src.macro_intelligence.engine import g_lifecycle as gl
    from src.macro_intelligence.engine.combo_detector import evaluate_combo_g_legs

    by_variant = {v: gl.LifecycleParams.from_config(v) for v in ("G1", "G2")}
    cfg = load_config()
    gcfg = cfg.get("g_lifecycle", {}) or {}
    panel = panel if panel is not None else load_close_panel()
    panel = panel.loc[: pd.Timestamp(as_of)]
    dates, px = panel.index, panel["spx"].to_numpy()
    research = _read_json(gcfg.get("research_file")) or {}
    notes_cfg = gcfg.get("history_notes") or {}
    out: dict[str, Any] = {}
    for variant in ("G1", "G2"):
        vcfg = cfg.get("named_combos", {}).get(variant, {}) or {}
        name = str(vcfg.get("name", "Fast credit jump" if variant == "G1" else "Slow credit deterioration"))
        weeks = int(vcfg.get("hy_change_weeks", 4 if variant == "G1" else 13))
        hy_col, hy_level = g_hy_columns(panel, variant)
        fire = g_fire_series(panel, variant)
        params = by_variant[variant]
        cards, days = gl.simulate(dates, px, fire, params)
        if persist:
            try:
                gl.persist(variant, dates, px, cards, days)
            except Exception as exc:  # persistence must not block the nightly
                logger.warning("G lifecycle persist failed for %s: %s", variant, exc)

        def legs_at(i: int) -> dict[str, Any]:
            r = panel.iloc[i]
            return {"VXTS": round(float(r.vxts), 3), f"HY {weeks}w bps": round(float(r[hy_col]), 0),
                    "VIX": round(float(r.vix), 2), "HY OAS %": round(float(r[hy_level]), 2)}

        history = gl.episode_history(
            dates, px, fire, legs_at, cards,
            dip_pct=float(gcfg.get("dip_pct", 5)), up_pct=float(gcfg.get("up_pct", 5)),
            horizon=int(gcfg.get("horizon_sessions", 252)),
            refire_weeks=int(gcfg.get("refire_history_weeks", 8)),
            notes=notes_cfg.get(variant),
        )
        measure = "SPX fell 5% before rising 5% within 12M"
        ev_r = research.get(f"{variant.lower()}_evidence")
        if ev_r:
            evidence = {k: ev_r.get(k) for k in ("episodes", "hits", "hit_rate", "base_rate", "measure",
                                                 "sample_start", "sample_end", "p_value",
                                                 "episodes_total_incl_unmatured", "unmatured_episodes",
                                                 "unmatured_already_hit", "window") if k in ev_r}
            evidence["source"] = gcfg.get("research_file")
        else:
            base = gl.base_rate(px, float(gcfg.get("dip_pct", 5)), float(gcfg.get("up_pct", 5)),
                                int(gcfg.get("horizon_sessions", 252)))
            evidence = gl.evidence_from_history(
                history, base["rate"], measure, dates[0].strftime("%Y-%m-%d"), dates[-1].strftime("%Y-%m-%d"))
            evidence["source"] = "engine replay (g_lifecycle)"
        evidence["low_n"] = (evidence.get("episodes") or 0) < int(
            (cfg.get("combo_cards") or {}).get("low_n_episodes", 8))
        label = ew.grade(evidence.get("episodes"), evidence.get("hit_rate"), evidence.get("base_rate"),
                         evidence.get("p_value"))
        r = panel.iloc[-1]
        legs_today = evaluate_combo_g_legs(variant, float(r.vxts), float(r[hy_col]), float(r.vix), vcfg)
        sig = gl.build_signal(
            variant, name, dates=dates, px=px, cards=cards, days=days, legs_today=legs_today,
            evidence=evidence, history=history, label=label, params=params,
            escalated_badge_enabled=_badge_enabled(gcfg.get("escalated_badge", False), variant),
        )
        sig["data_as_of"] = dates[-1].strftime("%Y-%m-%d")
        sig["checked"] = "daily, on official closes"
        sig["state_display"] = gl.state_display(sig)
        sig["active_items_line"] = gl.active_items_line(sig)
        out[variant] = sig
    return out, {**gl.LifecycleParams.from_config().public(), "by_variant": {v: q.public() for v, q in by_variant.items()}}


# --------------------------------------------------------------------------------- combo cards
_CARD_KEYS = ("episodes", "hits", "hit_rate", "base_rate", "measure", "horizon", "sample_start",
              "sample_end", "p_value", "low_n", "provisional_text")


def _from_research(rec: dict[str, Any], source: str) -> dict[str, Any]:
    card = {k: rec.get(k) for k in _CARD_KEYS if k in rec}
    card["source"] = source
    return card


def _computed_card(letter: str, spec: dict[str, Any], spx: pd.Series | None) -> dict[str, Any]:
    """Fallback: stored combo_fires episodes + daily-SPX base over the same sample."""
    from src.macro_intelligence.engine.episodes import combo_episodes

    horizon = str(spec.get("horizon", "3M"))
    col = {"1W": "spx_1w", "2W": "spx_2w", "1M": "spx_1m", "3M": "spx_3m", "6M": "spx_6m",
           "9M": "spx_9m", "12M": "spx_12m"}.get(horizon, "spx_3m")
    bullish = bool(spec.get("bullish", True))
    try:
        eps = combo_episodes(letter)
    except Exception:
        eps = []
    vals = [e[col] for e in eps if e.get(col) is not None]
    hits = sum(1 for v in vals if (v > 0 if bullish else v < 0))
    n = len(vals)
    base = None
    if eps and spx is not None and not spx.empty:
        h = HORIZON_SESSIONS.get(horizon, 63)
        s = spx.dropna()
        fwd = (s.shift(-h) / s - 1.0).loc[pd.Timestamp(eps[0]["start"]):].dropna()
        if not fwd.empty:
            base = float(((fwd > 0) if bullish else (fwd < 0)).mean())
    hr = hits / n if n else None
    return {
        "episodes": n, "hits": hits, "hit_rate": hr, "base_rate": base, "measure": spec.get("measure"),
        "horizon": horizon, "sample_start": eps[0]["start"] if eps else None,
        "sample_end": eps[-1]["start"] if eps else None, "p_value": binom_p(hits, n, base),
        "source": "combo_fires episodes (runic.db) + daily SPX base",
    }


def build_combo_cards(g_signals: dict[str, Any] | None = None, spx: pd.Series | None = None) -> dict[str, Any]:
    cfg = load_config()
    cc = cfg.get("combo_cards", {}) or {}
    low_n = int(cc.get("low_n_episodes", 8))
    r2 = (_read_json(cc.get("research_file")) or {}).get("combo_cards") or {}
    r3 = _read_json("docs/ssi_validation/rohit_30nov_runic/vxts_cot/results/decisions.json") or {}
    r3_f = (r3.get("cot_rule") or {}).get("f_hit_rate_new")
    named = cfg.get("named_combos", {})
    cards: dict[str, Any] = {}
    from src.macro_intelligence.engine.dominant import no_posture_set

    for letter, spec in (cc.get("cards") or {}).items():
        card: dict[str, Any]
        if letter == "F" and r3_f:
            card = _from_research(r3_f, "docs/ssi_validation/rohit_30nov_runic/vxts_cot/results/decisions.json")
            card.setdefault("horizon", "6M")
            card["measure"] = spec.get("measure") or card.get("measure")
        elif letter in ("G1", "G2") and g_signals and g_signals.get(letter):
            ev = g_signals[letter].get("evidence") or {}
            card = {k: ev.get(k) for k in ("episodes", "hits", "hit_rate", "base_rate", "measure",
                                           "sample_start", "sample_end", "p_value")}
            card.update(horizon=spec.get("horizon"), source=ev.get("source"))
        elif letter == "A" and (r2.get("A_BRAVE") or r2.get("A_FEARFUL")):
            card = _from_research(r2.get("A_BRAVE") or {}, str(cc.get("research_file")))
            if r2.get("A_FEARFUL"):
                card["fearful"] = _from_research(r2["A_FEARFUL"], str(cc.get("research_file")))
        elif letter == "B" and str((named.get("B") or {}).get("cftc_mode", "gate")) == "flag" and (
            b_nc := ((_read_json((named.get("B") or {}).get("no_cftc_card_source")) or {})
                     .get("test4_B", {}).get("results", {}).get("live_detector_no_cftc"))
        ):
            # Rohit 13 Dec point 2: live B = live-detector legs without CFTC, with his grade and caveat.
            card = _from_research(b_nc, str((named.get("B") or {}).get("no_cftc_card_source")))
            card["gate"] = "VIX >= 25 AND >= 80th pctile, HY >= 400bps AND >= 80th pctile; CFTC <= 15th shown as a side flag"
            card["evidence_note"] = B_PRE_2009_CAVEAT
            card["cftc_also_met_text"] = B_CFTC_ALSO_MET
        elif r2.get(letter):
            card = _from_research(r2[letter], str(cc.get("research_file")))
        else:
            card = _computed_card(letter, spec, spx)
        card.setdefault("measure", spec.get("measure"))
        card.setdefault("horizon", spec.get("horizon"))
        n = int(card.get("episodes") or 0)
        card["low_n"] = n < low_n
        if card.get("p_value") is None and card.get("hits") is not None:
            card["p_value"] = binom_p(int(card["hits"]), n, card.get("base_rate"))
        # Rohit 11 Dec point 6: the grade, the record and what normal is. ``provisional_text`` keeps
        # its field name for the site and the API; ``evidence_text`` is the same string.
        for c in [card] + ([card["fearful"]] if card.get("fearful") else []):
            k, hits = int(c.get("episodes") or 0), c.get("hits")
            c["label"] = ew.grade(k, c.get("hit_rate"), c.get("base_rate"), c.get("p_value"))
            c["provisional_text"] = c["evidence_text"] = ew.evidence_text(
                hits, k, c.get("base_rate"), c.get("p_value"), c.get("measure"))
            c["context_only"] = ew.is_no_better(c["label"])
        card["moves_posture"] = letter not in no_posture_set()
        if letter in ("D", "D_CONF"):
            dcfg = named.get(letter, {}) or {}
            card["card_text"] = f"{' '.join(str(dcfg.get('card_text', '')).split())} {card['provisional_text']}."
            card["fired_text"] = dcfg.get("fired_text")
        if letter == "E":
            ecfg = named.get("E", {}) or {}
            if str(ecfg.get("cftc_mode", "gate")) == "flag":
                card["gate"] = "CAPE >= 32 AND NFCI not tight (TIGHT RARE+); CFTC >= 85th shown as a side flag"
                card["evidence_note"] = (
                    "E is lit on most days since 2024 (CAPE has stayed >= 32 with NFCI not tight); "
                    f"CFTC >= 85th ({ew.FM_HIGH}) is a flag, not a gate (test 5). On screen only: E does not "
                    "move the posture until it shows an edge (Rohit 11 Dec)."
                )
        cards[letter] = card
    return cards


# ---------------------------------------------------------------------------------- CFTC card
def build_cftc_card(readings: dict[str, Any], as_of: str) -> dict[str, Any] | None:
    """Decision 2: net, open interest, net/OI %, 3y rank (decides) and full-history rank."""
    from src.macro_intelligence.data.cot_release import release_date
    from src.macro_intelligence.engine.percentiles import evaluate_variable_tier

    r = readings.get("CFTC") or {}
    if not r:
        return None
    raw_meta = r.get("meta_json")
    try:
        meta = json.loads(raw_meta) if isinstance(raw_meta, str) else (raw_meta or {})
    except ValueError:
        meta = {}
    pos = meta.get("source_date")
    oi = None
    try:
        from src.macro_intelligence.data.cftc_pull import fetch_cftc_open_interest

        ois = fetch_cftc_open_interest(2006)
        if pos and not ois.empty and pd.Timestamp(pos) in ois.index:
            oi = float(ois.loc[pd.Timestamp(pos)])
    except Exception:
        oi = None
    net_oi = meta.get("net_oi")
    if oi is None and net_oi and r.get("raw_value") is not None:
        oi = float(r["raw_value"]) / float(net_oi)
    p3 = meta.get("net_oi_pctile_3y", r.get("unconditional_pctile"))
    var_cfg = next((v for v in load_config().get("variables", []) if v.get("id") == "CFTC"), {})
    tier, direction = evaluate_variable_tier("CFTC", var_cfg, float(r.get("raw_value") or 0), p3)
    return {
        "report_date": pos,
        "release_date": release_date(pos).strftime("%Y-%m-%d") if pos else None,
        "fm_net": None if r.get("raw_value") is None else round(float(r["raw_value"]), 1),
        "open_interest": None if oi is None else round(oi, 1),
        "net_oi_pct": None if net_oi is None else round(float(net_oi) * 100, 2),
        "pctile_3y": None if p3 is None else round(float(p3), 2),
        "pctile_full": None if meta.get("net_oi_pctile_full") is None else round(float(meta["net_oi_pctile_full"]), 2),
        "tier": tier.value if hasattr(tier, "value") else str(tier),
        "direction_label": {"UP": "HIGH", "DOWN": "LOW"}.get(direction or "", None),
        "tier_basis": "3y rank of net/OI decides (unrounded); full-history rank shown for context",
        "series": "Leveraged Money (Fast Money) net ÷ open interest",
        "as_of": as_of,
    }


# --------------------------------------------------------------------------------- site banner
def build_site_banner(as_of: str, g_signals: dict[str, Any], d_events: list[dict[str, Any]]) -> dict[str, Any]:
    cfg = load_config().get("site_banner", {}) or {}
    link = str(cfg.get("link", "/macro"))
    kinds = set(cfg.get("kinds") or ["G1", "G2", "D", "D_CONF"])
    items: list[dict[str, Any]] = []
    for variant in ("G1", "G2"):
        sig = (g_signals or {}).get(variant) or {}
        ev = sig.get("event_today")
        # EXPIRY is a state change (ACTIVE/CONFIRMED -> Recently Resolved), so it banners too.
        if variant not in kinds or ev not in ("FIRE", "REFIRE", "STATE_CHANGE", "EXPIRY"):
            continue
        if sig.get("context_only") or ew.is_no_better(sig.get("label")):
            continue
        what = {"FIRE": "fired", "REFIRE": ew.refire_text(sig.get("refire_count")) or "re-fired",
                "STATE_CHANGE": f"is now {sig.get('state_display') or sig.get('state')}",
                "EXPIRY": f"card closed ({ew.outcome_label(sig.get('outcome') or 'EXPIRED', sig.get('confirmed_date'))})"}[ev]
        items.append({
            "text": f"{sig.get('name')} ({variant}) {what}. Dip warning, not a short call.",
            "link": link, "kind": variant, "event": "STATE_CHANGE" if ev == "EXPIRY" else ev,
            "detail_event": ev,
        })
    for e in d_events:
        if e.get("kind") in kinds:
            items.append({**e, "link": link})
    return {"show": bool(items), "items": items, "date": as_of}


def d_fire_events(active_combos: list[dict[str, Any]], as_of: str, *, persist: bool = True) -> list[dict[str, Any]]:
    """D / D-confirmed banner items on the first day of a new episode (no fire in the prior 4 weeks).

    Fire days are logged in ``card_fire_log`` (runic.db) by the nightly, so the check survives runs.
    """
    from src.macro_intelligence.db.connection import get_connection

    out = []
    named = load_config().get("named_combos", {})
    with get_connection() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS card_fire_log (kind TEXT NOT NULL, date TEXT NOT NULL, "
            "PRIMARY KEY (kind, date))"
        )
        for c in active_combos:
            k = c.get("combo")
            if k not in ("D", "D_CONF") or c.get("status") != "ACTIVE":
                continue
            row = conn.execute(
                "SELECT MAX(date) AS d FROM card_fire_log WHERE kind=? AND date < ? AND date >= ?",
                (k, as_of, (pd.Timestamp(as_of) - pd.Timedelta(days=38)).strftime("%Y-%m-%d")),
            ).fetchone()
            if not (row and row["d"]):
                out.append({"text": str((named.get(k) or {}).get("fired_text") or f"{k} FIRED"),
                            "kind": k, "event": "FIRE"})
            if persist:
                conn.execute("INSERT OR IGNORE INTO card_fire_log (kind, date) VALUES (?, ?)", (k, as_of))
    return out

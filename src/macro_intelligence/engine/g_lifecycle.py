"""G1 / G2 lifecycle (Rohit 30 Nov 2026 email, "G1 / G2 – HOW LONG THEY STAY LIVE AND HOW THEY SHOW").

State             | Starts                                   | Ends                                        | Shows
ACTIVE            | Trigger day                              | FAILED, CONFIRMED, or 3M after last trigger | Amber
CONFIRMED         | SPX closes 5% below trigger before +5%   | 3 months after the last trigger             | Red + largest fall
FAILED            | SPX closes 5% above trigger before -5%   | Immediately -> Recently Resolved            | Grey
RECENTLY_RESOLVED | On FAILED or expiry                      | 4 weeks later, or if G fires again          | dates + outcome
History           | Always                                   | --                                          | every past episode, graded to 12M

The state codes above are internal. Readers see PLAYED OUT [date] for CONFIRMED and DID NOT PLAY OUT for
FAILED (Rohit 11 Dec point 5, ``engine/evidence_wording.py``). G2 uses 7% / 6 months (point 1).

A re-fire while lit resets the clock and adds a re-fire count (escalated badge if CONFIG
``g_lifecycle.escalated_badge``). Checked DAILY on official closes (every nightly run).

The replay is deterministic from history, so ``simulate`` is run over the full daily panel every
night; the result for each date is persisted to ``g_signal_daily`` / ``g_signal_cards`` in runic.db
(survives runs; the 2 Nov 2026 episode and today's state come out of the same replay). Semantics
match R1's ``docs/ssi_validation/rohit_30nov_runic/g/g_study.py::simulate``:

* every fire day while lit moves ``last_trigger`` (expiry = last trigger + ``active_months``);
* a FRESH fire (legs off on the previous trading day) while lit is a re-fire (refire_count + 1);
* trigger close = SPX close on the card's first fire; confirm/fail are tested from the next day;
* expiry when the date is after last trigger + months; Recently Resolved ends after ``resolved_weeks``
  or when G fires again (a new card).
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from src.macro_intelligence.config import load_config
from src.macro_intelligence.engine import evidence_wording as ew

logger = logging.getLogger(__name__)

LIVE_STATES = ("ACTIVE", "CONFIRMED")
MONTH_SESSIONS = 21


@dataclass
class LifecycleParams:
    confirm_pct: float = 5.0
    fail_pct: float = 5.0
    active_months: int = 3
    resolved_weeks: int = 4
    refire_min_gap_days: int = 1
    source: str = "default"
    # The +/- move only counts within this many months of the trigger (None = while the card is lit).
    outcome_months: int | None = None

    @classmethod
    def from_config(cls, variant: str | None = None) -> "LifecycleParams":
        c = load_config().get("g_lifecycle", {}) or {}
        c = {**c, **((c.get("by_variant") or {}).get(variant) or {})}
        return cls(
            confirm_pct=float(c.get("confirm_pct", 5)),
            fail_pct=float(c.get("fail_pct", 5)),
            active_months=int(c.get("active_months", 3)),
            resolved_weeks=int(c.get("resolved_weeks", 4)),
            refire_min_gap_days=int(c.get("refire_min_gap_days", 1)),
            source=str(c.get("source", "default")),
            outcome_months=int(c["outcome_months"]) if c.get("outcome_months") else None,
        )

    def public(self) -> dict[str, Any]:
        return {"confirm_pct": self.confirm_pct, "fail_pct": self.fail_pct, "active_months": self.active_months,
                "resolved_weeks": self.resolved_weeks, "outcome_months": self.outcome_months, "source": self.source}


@dataclass
class Card:
    start: int
    trigger_close: float
    last_fire: int
    refire_count: int = 0
    confirm_day: int | None = None
    end: int | None = None
    outcome: str | None = None          # CONFIRMED | FAILED | EXPIRED
    max_fall_pct: float = 0.0
    refire_days: list[int] = field(default_factory=list)


@dataclass
class DayState:
    state: str
    card: int | None                     # index into cards
    event: str | None                    # FIRE | REFIRE | STATE_CHANGE | EXPIRY | None
    fired: bool


def simulate(
    dates: pd.DatetimeIndex,
    spx: np.ndarray,
    fire: np.ndarray,
    params: LifecycleParams | None = None,
) -> tuple[list[Card], list[DayState]]:
    """Run the lifecycle over a daily panel. Returns the cards and the state on each day."""
    p = params or LifecycleParams()
    fire = np.asarray(fire, dtype=bool)
    px = np.asarray(spx, dtype=float)
    cards: list[Card] = []
    out: list[DayState] = []
    state = "INACTIVE"
    rr_until: pd.Timestamp | None = None
    last_fire_seen: int | None = None
    for i, t in enumerate(dates):
        f = bool(fire[i])
        event = None
        fresh = f and (last_fire_seen is None or i - last_fire_seen > p.refire_min_gap_days)
        if state in ("INACTIVE", "RECENTLY_RESOLVED") and f:
            cards.append(Card(start=i, trigger_close=float(px[i]), last_fire=i))
            state, event = "ACTIVE", "FIRE"
        elif state in LIVE_STATES and f:
            c = cards[-1]
            c.last_fire = i
            if fresh:
                c.refire_count += 1
                c.refire_days.append(i)
                event = "REFIRE"
        if state in LIVE_STATES:
            c = cards[-1]
            chg = float(px[i] / c.trigger_close * 100.0 - 100.0)
            c.max_fall_pct = min(c.max_fall_pct, chg)
            expiry = dates[c.last_fire] + pd.DateOffset(months=p.active_months)
            in_window = p.outcome_months is None or t <= dates[c.start] + pd.DateOffset(months=p.outcome_months)
            if state == "ACTIVE" and i > c.start and in_window:
                if chg <= -p.confirm_pct:
                    state, c.confirm_day, event = "CONFIRMED", i, "STATE_CHANGE"
                elif chg >= p.fail_pct:
                    state, c.outcome, c.end, event = "RECENTLY_RESOLVED", "FAILED", i, "STATE_CHANGE"
                    rr_until = t + pd.Timedelta(weeks=p.resolved_weeks)
            if state in LIVE_STATES and t > expiry:
                c.outcome = "CONFIRMED" if state == "CONFIRMED" else "EXPIRED"
                c.end = i
                state, event = "RECENTLY_RESOLVED", "EXPIRY"
                rr_until = t + pd.Timedelta(weeks=p.resolved_weeks)
        elif state == "RECENTLY_RESOLVED" and rr_until is not None and t > rr_until:
            state = "INACTIVE"
        if f:
            last_fire_seen = i
        out.append(DayState(state=state, card=len(cards) - 1 if cards else None, event=event, fired=f))
    return cards, out


# --------------------------------------------------------------------------------- history (test 1)
def barrier_outcome(px: np.ndarray, i: int, down: float, up: float, horizon: int = 252) -> str:
    """'down' if SPX closes down% below px[i] before up% above within horizon sessions, 'up' if the
    reverse, 'neither' if the full window passed with no touch, 'pending' if still unresolved."""
    base = px[i]
    end = min(len(px), i + 1 + horizon)
    for j in range(i + 1, end):
        r = px[j] / base * 100.0 - 100.0
        if r <= -down:
            return "down"
        if r >= up:
            return "up"
    return "neither" if i + horizon < len(px) else "pending"


def base_rate(px: np.ndarray, down: float, up: float, horizon: int = 252) -> dict[str, Any]:
    """Same measure on every trading day of the sample (resolved days only)."""
    # Complete forward windows only (every day with a full 12M ahead), as R1's matured-only base.
    o = np.array([barrier_outcome(px, i, down, up, horizon) for i in range(max(0, len(px) - horizon))])
    res = o[o != "pending"]
    return {"days": int(len(res)), "hits": int((res == "down").sum()),
            "rate": float((res == "down").mean()) if len(res) else None}


def collapse_episodes(fire: np.ndarray, dates: pd.DatetimeIndex, gap_days: int = 4 * 7 + 10) -> list[list[int]]:
    """Shared 4-week episode rule (engine/episodes.collapse)."""
    eps: list[list[int]] = []
    for i in np.flatnonzero(fire):
        if eps and (dates[i] - dates[eps[-1][-1]]).days <= gap_days:
            eps[-1].append(i)
        else:
            eps.append([i])
    return eps


def episode_history(
    dates: pd.DatetimeIndex,
    px: np.ndarray,
    fire: np.ndarray,
    legs_at: Any,
    cards: list[Card],
    *,
    dip_pct: float = 5.0,
    up_pct: float = 5.0,
    horizon: int = 252,
    refire_weeks: int = 8,
    notes: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Every past episode graded out to 12 months (Rohit test 1 columns)."""
    n = len(px)
    prev = np.concatenate([[False], fire[:-1]])
    starts = np.flatnonzero(fire & ~prev)
    rows = []
    for ep in collapse_episodes(fire, dates):
        a, b = ep[0], ep[-1]
        refires = [s for s in starts if a < s and (dates[s] - dates[a]).days <= refire_weeks * 7]
        rec: dict[str, Any] = {
            "first_fire": dates[a].strftime("%Y-%m-%d"),
            "last_fire": dates[b].strftime("%Y-%m-%d"),
            "fire_days": len(ep),
            "legs_first": legs_at(a),
            "spx_at_fire": round(float(px[a]), 2),
        }
        for k in range(1, 13):
            j = a + k * MONTH_SESSIONS
            rec[f"spx_{k}m"] = round(float(px[j] / px[a] * 100 - 100), 2) if j < n else None
        seg = px[a + 1: a + 1 + horizon]
        rec["max_fall_12m"] = round(float(min(seg.min() / px[a] * 100 - 100, 0.0)), 2) if len(seg) else None
        rec["max_fall_12m_complete"] = len(seg) == horizon
        o5 = barrier_outcome(px, a, dip_pct, up_pct, horizon)
        o10 = barrier_outcome(px, a, 2 * dip_pct, up_pct, horizon)
        rec["fell5_before_up5"] = None if o5 == "pending" else (o5 == "down")
        rec["fell10_before_up5"] = None if o10 == "pending" else (o10 == "down")
        rec["refired"] = bool(refires)
        rec["refire_dates"] = [dates[s].strftime("%Y-%m-%d") for s in refires]
        card = next((c for c in cards if c.start <= a <= (c.end if c.end is not None else n - 1)), None)
        rec["state_outcome"] = (card.outcome or "STILL LIT") if card else None
        for d, txt in (notes or {}).items():
            ts = pd.Timestamp(d)
            if dates[a] - pd.Timedelta(days=60) <= ts <= dates[b] + pd.Timedelta(days=60):
                rec["note"] = txt
        rows.append(rec)
    return rows


def evidence_from_history(rows: list[dict[str, Any]], base: float | None, measure: str,
                          sample_start: str, sample_end: str) -> dict[str, Any]:
    from scipy.stats import binomtest

    # Matured 12M windows only (R1 rerun 3 Dec); a live episode is reported separately.
    res = [r for r in rows if r.get("fell5_before_up5") is not None and r.get("max_fall_12m_complete")]
    n = len(res)
    hits = int(sum(bool(r["fell5_before_up5"]) for r in res))
    rate = hits / n if n else None
    p = float(binomtest(hits, n, base, alternative="greater").pvalue) if n and base else None
    live = [r for r in rows if not r.get("max_fall_12m_complete")]
    return {"episodes": n, "hits": hits, "hit_rate": rate, "base_rate": base, "measure": measure,
            "sample_start": sample_start, "sample_end": sample_end, "p_value": p,
            "episodes_total_incl_unmatured": len(rows), "unmatured_episodes": len(live),
            "unmatured_already_hit": sum(1 for r in live if r.get("fell5_before_up5")),
            "window": "complete 12M forward windows only"}


# ------------------------------------------------------------------------------- live card object
def _months_label(params: LifecycleParams) -> str:
    return f"{params.active_months} months"


def build_signal(
    variant: str,
    name: str,
    *,
    dates: pd.DatetimeIndex,
    px: np.ndarray,
    cards: list[Card],
    days: list[DayState],
    legs_today: list[dict[str, Any]],
    evidence: dict[str, Any],
    history: list[dict[str, Any]],
    label: str,
    params: LifecycleParams,
    escalated_badge_enabled: bool,
) -> dict[str, Any]:
    """The ``g_signals.<variant>`` JSON object (contract 00_CONTRACT.md)."""
    i = len(dates) - 1
    today = days[i] if days else DayState("INACTIVE", None, None, False)
    card = cards[today.card] if today.card is not None and cards else None
    live = today.state in LIVE_STATES
    # A card resolved long ago is not this card: only carry fields while live or recently resolved.
    if today.state == "INACTIVE":
        card = None
    state = today.state
    if card is not None and card.outcome == "FAILED" and card.end == i:
        state = "FAILED"   # the day it fails; Recently Resolved from the next session
    spx_now = float(px[i]) if len(px) else None
    out: dict[str, Any] = {
        "variant": variant,
        "name": name,
        "label": label,
        "state": state,
        "confirm_pct": params.confirm_pct, "fail_pct": params.fail_pct, "active_months": params.active_months,
        "outcome_months": params.outcome_months,
        "fired_today": bool(today.fired),
        "refired_today": today.event == "REFIRE",
        "state_changed_today": today.event in ("STATE_CHANGE", "EXPIRY", "FIRE"),
        "event_today": today.event,
        "first_trigger_date": None, "last_trigger_date": None, "days_since_trigger": None,
        "trigger_spx_close": None, "spx_now": round(spx_now, 2) if spx_now is not None else None,
        "spx_vs_trigger_pct": None, "up_level": None, "down_level": None,
        "dist_to_up_pct": None, "dist_to_down_pct": None, "max_fall_pct": None,
        "refire_count": 0, "escalated": False, "escalated_badge_enabled": bool(escalated_badge_enabled),
        "expiry_date": None, "resolved_date": None, "outcome": None, "confirmed_date": None,
        "state_since": None,
        "as_of": dates[i].strftime("%Y-%m-%d") if len(dates) else None,
        "legs": legs_today,
        "legs_met": sum(1 for leg in legs_today if leg.get("met")),
        "legs_required": len(legs_today),
        "evidence": evidence,
        "history": history,
    }
    if card is not None:
        trig = card.trigger_close
        up = trig * (1 + params.fail_pct / 100.0)
        down = trig * (1 - params.confirm_pct / 100.0)
        expiry = dates[card.last_fire] + pd.DateOffset(months=params.active_months)
        out.update(
            first_trigger_date=dates[card.start].strftime("%Y-%m-%d"),
            last_trigger_date=dates[card.last_fire].strftime("%Y-%m-%d"),
            days_since_trigger=int((dates[i] - dates[card.start]).days),
            trigger_spx_close=round(trig, 2),
            spx_vs_trigger_pct=round(spx_now / trig * 100 - 100, 2) if spx_now else None,
            up_level=round(up, 2), down_level=round(down, 2),
            dist_to_up_pct=round(up / spx_now * 100 - 100, 2) if spx_now else None,
            dist_to_down_pct=round(down / spx_now * 100 - 100, 2) if spx_now else None,
            max_fall_pct=round(card.max_fall_pct, 2),
            refire_count=card.refire_count,
            escalated=bool(escalated_badge_enabled and card.refire_count > 0),
            expiry_date=expiry.strftime("%Y-%m-%d") if live or card.outcome is None else None,
            resolved_date=dates[card.end].strftime("%Y-%m-%d") if card.end is not None else None,
            outcome=card.outcome,
            confirmed_date=dates[card.confirm_day].strftime("%Y-%m-%d") if card.confirm_day is not None else None,
        )
        # When the CURRENT state began (verifier 3 Dec: CONFIRMED since 19 Nov, triggered 16 Oct).
        if state == "CONFIRMED" and card.confirm_day is not None:
            out["state_since"] = dates[card.confirm_day].strftime("%Y-%m-%d")
        elif state == "ACTIVE":
            out["state_since"] = dates[card.start].strftime("%Y-%m-%d")
        elif card.end is not None:
            out["state_since"] = dates[card.end].strftime("%Y-%m-%d")
        if not live:
            out["expiry_date"] = None
            out["recently_resolved_until"] = (
                (dates[card.end] + pd.Timedelta(weeks=params.resolved_weeks)).strftime("%Y-%m-%d")
                if card.end is not None else None
            )
    ev = evidence or {}
    ev["provisional_text"] = ew.evidence_text(ev.get("hits"), ev.get("episodes"), ev.get("base_rate"),
                                              ev.get("p_value"), ev.get("measure"))
    out["evidence_text"] = ev["provisional_text"]  # the API keeps the old field name beside this one
    out["context_only"] = ew.is_no_better(label)
    out["state_label"] = ew.outcome_label(state if state in LIVE_STATES else (out["outcome"] or state), out["confirmed_date"])
    out["message"] = ew.card_message(state)
    out["refire_text"] = ew.refire_text(out["refire_count"])
    out["on_screen_until"] = out["expiry_date"] if live else out.get("recently_resolved_until")
    out["wording"] = (
        f"{variant} – {name}. Credit spreads widening while VIX is calm: a dip warning, not a short call. "
        f"{ev['provisional_text']}." + (f" {out['message']}" if out["message"] else "")
    )
    return out


def state_display(sig: dict[str, Any]) -> str:
    """'PLAYED OUT 19 Nov · triggered 16 Oct (day 47) · on screen until 9 Feb 2027' (point 5)."""
    state = sig.get("state") or "INACTIVE"
    trig = f"triggered {ew.day(sig.get('first_trigger_date'))}"
    if state in LIVE_STATES:
        head = (ew.outcome_label(state, sig.get("confirmed_date") or sig.get("state_since")) if state == "CONFIRMED"
                else f"ACTIVE since {ew.day(sig.get('state_since') or sig.get('first_trigger_date'))}")
        until = f" · on screen until {ew.day(sig.get('expiry_date'))}" if sig.get("expiry_date") else ""
        return f"{head} · {trig} (day {sig.get('days_since_trigger')}){until}"
    if state in ("RECENTLY_RESOLVED", "FAILED"):
        return (f"{ew.outcome_label(sig.get('outcome') or state, sig.get('confirmed_date'))} · "
                f"card closed {ew.day(sig.get('resolved_date'))} · {trig}")
    return state


def active_items_line(sig: dict[str, Any]) -> str | None:
    """Nightly report active-items line (email point 4): state, day count, SPX vs trigger, legs."""
    if sig.get("state") not in LIVE_STATES:
        return None
    legs = ", ".join(
        f"{leg['leg']} {leg['value']} ({leg['gate']}{' ✓' if leg.get('met') else ''})" for leg in sig.get("legs") or []
    )
    bits = [
        f"{sig['name']} ({sig['variant']}): {state_display(sig)}",
        f"SPX {sig.get('spx_vs_trigger_pct'):+.1f}% vs trigger {sig.get('trigger_spx_close'):,.2f}"
        if sig.get("spx_vs_trigger_pct") is not None else "SPX vs trigger n/a",
    ]
    if sig.get("state") == "CONFIRMED" and sig.get("max_fall_pct") is not None:
        bits.append(f"largest fall {sig['max_fall_pct']:+.1f}%")
    if sig.get("refire_count"):
        bits.append(ew.refire_text(sig["refire_count"]))
    if ew.card_message(sig.get("state")):
        bits.append(str(ew.card_message(sig.get("state"))).rstrip("."))
    bits.append(f"legs today: {legs}")
    return " · ".join(bits)


# ------------------------------------------------------------------------------------- persistence
_DDL = """
CREATE TABLE IF NOT EXISTS g_signal_daily (
    variant TEXT NOT NULL,
    date TEXT NOT NULL,
    state TEXT NOT NULL,
    fired INTEGER NOT NULL,
    event TEXT,
    card_start TEXT,
    updated_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (variant, date)
);
CREATE TABLE IF NOT EXISTS g_signal_cards (
    variant TEXT NOT NULL,
    first_trigger_date TEXT NOT NULL,
    last_trigger_date TEXT,
    trigger_spx_close REAL,
    refire_count INTEGER,
    confirmed_date TEXT,
    resolved_date TEXT,
    outcome TEXT,
    max_fall_pct REAL,
    card_json TEXT,
    updated_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (variant, first_trigger_date)
);
"""


def ensure_tables(conn: Any) -> None:
    conn.executescript(_DDL)


def persist(variant: str, dates: pd.DatetimeIndex, px: np.ndarray, cards: list[Card], days: list[DayState]) -> None:
    """Write the replayed state history and cards into runic.db (idempotent upsert)."""
    from src.macro_intelligence.db.connection import get_connection

    with get_connection() as conn:
        ensure_tables(conn)
        conn.executemany(
            """INSERT INTO g_signal_daily (variant, date, state, fired, event, card_start)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(variant, date) DO UPDATE SET state=excluded.state, fired=excluded.fired,
                 event=excluded.event, card_start=excluded.card_start, updated_at=datetime('now')""",
            [
                (variant, dates[i].strftime("%Y-%m-%d"), d.state, int(d.fired), d.event,
                 dates[cards[d.card].start].strftime("%Y-%m-%d") if d.card is not None else None)
                for i, d in enumerate(days)
            ],
        )
        # The replay is the whole history: drop cards an earlier setting produced (G2 moved to 7% / 6m).
        starts = [dates[c.start].strftime("%Y-%m-%d") for c in cards]
        conn.execute(
            f"DELETE FROM g_signal_cards WHERE variant=? AND first_trigger_date NOT IN ({','.join('?' * len(starts)) or 'NULL'})",
            (variant, *starts),
        )
        for c in cards:
            rec = {
                "first_trigger_date": dates[c.start].strftime("%Y-%m-%d"),
                "last_trigger_date": dates[c.last_fire].strftime("%Y-%m-%d"),
                "trigger_spx_close": round(c.trigger_close, 2),
                "refire_count": c.refire_count,
                "confirmed_date": dates[c.confirm_day].strftime("%Y-%m-%d") if c.confirm_day is not None else None,
                "resolved_date": dates[c.end].strftime("%Y-%m-%d") if c.end is not None else None,
                "outcome": c.outcome,
                "max_fall_pct": round(c.max_fall_pct, 2),
                "refire_dates": [dates[k].strftime("%Y-%m-%d") for k in c.refire_days],
            }
            conn.execute(
                """INSERT INTO g_signal_cards (variant, first_trigger_date, last_trigger_date, trigger_spx_close,
                     refire_count, confirmed_date, resolved_date, outcome, max_fall_pct, card_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(variant, first_trigger_date) DO UPDATE SET
                     last_trigger_date=excluded.last_trigger_date, trigger_spx_close=excluded.trigger_spx_close,
                     refire_count=excluded.refire_count, confirmed_date=excluded.confirmed_date,
                     resolved_date=excluded.resolved_date, outcome=excluded.outcome,
                     max_fall_pct=excluded.max_fall_pct, card_json=excluded.card_json, updated_at=datetime('now')""",
                (variant, rec["first_trigger_date"], rec["last_trigger_date"], rec["trigger_spx_close"],
                 rec["refire_count"], rec["confirmed_date"], rec["resolved_date"], rec["outcome"],
                 rec["max_fall_pct"], json.dumps(rec)),
            )


def previous_state(variant: str, before: str) -> str | None:
    """Last persisted state before ``before`` (audit / alert fallback)."""
    from src.macro_intelligence.db.connection import get_connection

    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT state FROM g_signal_daily WHERE variant=? AND date < ? ORDER BY date DESC LIMIT 1",
                (variant, before),
            ).fetchone()
        return row["state"] if row else None
    except Exception:
        return None

"""Macro watch block: which Runic signals are live or on watch, since when, and until when.

Rohit 30 Nov 2026 (G section, "Where it shows" 3): the Claude, new-signals, outstanding-signals
and portfolio risk management reports should carry "the states of various on watch, live signals
and till when they are going to be active". One helper renders that block for every report, the
chatbot and the API, so the wording never drifts between surfaces.

Standard library only: ``/home/ubuntu/MindWealth/send_email.py`` loads this file by path (its venv
does not have the API package installed). Every new runic_output.json field is read defensively:
a snapshot written before E1's G1/G2 lifecycle simply yields fewer rows.
"""

from __future__ import annotations

import html
import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping

try:  # Python 3.9+
    from zoneinfo import ZoneInfo

    _ET = ZoneInfo("America/New_York")
except Exception:  # pragma: no cover
    _ET = None

_REPO = Path(__file__).resolve().parents[2]
RUNIC_JSON_PATH = _REPO / "macro_intelligence" / "output" / "runic_output.json"
FLASH_STATE_PATH = Path(
    os.environ.get("MACRO_INTRADAY_STATE", str(_REPO / "macro_intelligence" / "output" / "intraday_flash_state.json"))
)

G_VARIANTS = ("G1", "G2")
G_SHOWN_STATES = ("ACTIVE", "CONFIRMED", "RECENTLY_RESOLVED")
# Reader wording for the internal state codes (Rohit 11 Dec point 5). Standard-library copy of
# engine/evidence_wording.outcome_label, used only when the snapshot has no ready-made label.
_G_WORDS = {"CONFIRMED": "PLAYED OUT", "FAILED": "DID NOT PLAY OUT", "RECENTLY_RESOLVED": "RECENTLY RESOLVED"}
_QUIET_STATUSES = {"", "INACTIVE", "RESOLVED", "NONE", "OFF", "CANCELLED", "EXPIRED"}
COMBO_F_WINDOW_WEEKS = 26


def today_et() -> date:
    return (datetime.now(_ET) if _ET else datetime.utcnow()).date()


def _fmt_day(value: Any, ref_year: int | None = None) -> str:
    """'19 Nov 2026'; '19 Nov' when the year equals ``ref_year`` (the snapshot's year)."""
    if not value:
        return ""
    try:
        d = datetime.strptime(str(value)[:10], "%Y-%m-%d")
    except ValueError:
        return str(value)
    return f"{d.day} {d.strftime('%b')}" if ref_year == d.year else f"{d.day} {d.strftime('%b %Y')}"


def _year(value: Any) -> int | None:
    try:
        return int(str(value)[:4])
    except (TypeError, ValueError):
        return None


def fmt_leg_value(value: Any) -> str:
    """Leg value without rounding across a gate: 1.046 stays 1.046 (not 1.05); 95.51 -> 95.5."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if abs(v) < 10:
        return f"{v:.3f}".rstrip("0").rstrip(".")
    return f"{v:.1f}"


def g_state_since(g: Mapping[str, Any]) -> str | None:
    """Date the CURRENT state began (not the trigger date). E1 publishes ``state_since`` and
    ``confirmed_date``; older snapshots fall back to the resolved date, else None."""
    state = str(g.get("state") or "").upper()
    if g.get("state_since"):
        return g.get("state_since")
    if state == "CONFIRMED" and g.get("confirmed_date"):
        return g.get("confirmed_date")
    if state == "RECENTLY_RESOLVED" and g.get("resolved_date"):
        return g.get("resolved_date")
    return None


def since_text(r: Mapping[str, Any], ref_year: int | None = None) -> str:
    """'since 19 Nov · triggered 16 Oct (day 47)'; 'since 16 Oct (day 47)' when the state began
    on the trigger day; 'triggered 16 Oct (day 47)' when the state date is unknown."""
    day = f" (day {r.get('days')})" if r.get("days") is not None else ""
    since, trig = r.get("since"), r.get("triggered")
    if since and trig and str(since)[:10] != str(trig)[:10]:
        return f"since {_fmt_day(since, ref_year)} · triggered {_fmt_day(trig, ref_year)}{day}"
    if since:
        return f"since {_fmt_day(since, ref_year)}{day}"
    if trig:
        return f"triggered {_fmt_day(trig, ref_year)}{day}"
    return ""


def _num(value: Any, fmt: str = "{:.2f}") -> str:
    try:
        return fmt.format(float(value))
    except (TypeError, ValueError):
        return "n/a"


def _add_days(day: Any, days: int) -> str | None:
    try:
        return (datetime.strptime(str(day)[:10], "%Y-%m-%d") + timedelta(days=days)).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def load_runic(path: Path | None = None) -> dict[str, Any]:
    try:
        return json.loads(Path(path or RUNIC_JSON_PATH).read_text(encoding="utf-8"))
    except Exception:
        return {}


def load_flash(path: Path | None = None, *, today: date | None = None) -> dict[str, Any] | None:
    """Today's intraday flash from the scan state file, or None (stale days never show)."""
    try:
        state = json.loads(Path(path or FLASH_STATE_PATH).read_text(encoding="utf-8"))
    except Exception:
        return None
    flash = state.get("flash") if isinstance(state, dict) else None
    if not isinstance(flash, dict) or not flash.get("active"):
        return None
    if str(flash.get("date") or state.get("date") or "") != (today or today_et()).isoformat():
        return None
    return flash


# ─────────────────────────────────────────────────────────────────────────────
# Rows
# ─────────────────────────────────────────────────────────────────────────────

def g_leg_text(legs: Any) -> str:
    out = []
    for leg in legs or []:
        if not isinstance(leg, Mapping):
            continue
        mark = "met" if leg.get("met") else "not met"
        out.append(f"{leg.get('leg')} {fmt_leg_value(leg.get('value'))} ({leg.get('gate')}, {mark})")
    return "; ".join(out)


def g_row(variant: str, g: Mapping[str, Any], params: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One G1/G2 row: state, since, until, SPX vs trigger, legs, re-fires."""
    params = params or {}
    state = str(g.get("state") or "INACTIVE").upper()
    until = g.get("expiry_date")
    if state == "RECENTLY_RESOLVED":
        weeks = int(params.get("resolved_weeks") or 4)
        until = _add_days(g.get("resolved_date"), weeks * 7) or until
    bits = []
    if g.get("spx_vs_trigger_pct") is not None:
        bits.append(
            f"SPX {_num(g.get('spx_vs_trigger_pct'), '{:+.1f}')}% vs trigger close {_num(g.get('trigger_spx_close'), '{:,.2f}')}"
        )
    if state in ("ACTIVE",) and g.get("dist_to_up_pct") is not None:
        bits.append(
            f"to +{g.get('confirm_pct') or params.get('confirm_pct', 5)}%: {_num(g.get('dist_to_up_pct'), '{:+.1f}')}%, "
            f"to -{g.get('fail_pct') or params.get('fail_pct', 5)}%: {_num(g.get('dist_to_down_pct'), '{:+.1f}')}%"
        )
    if state == "CONFIRMED" and g.get("max_fall_pct") is not None:
        bits.append(f"largest fall so far {_num(g.get('max_fall_pct'), '{:+.1f}')}%")
    if g.get("refire_count"):
        bits.append(g.get("refire_text") or f"re-fired {g.get('refire_count')}x")
    if g.get("message"):
        bits.append(str(g.get("message")).rstrip("."))
    if state == "RECENTLY_RESOLVED" and g.get("outcome"):
        out = str(g.get("outcome")).upper()
        on = g.get("confirmed_date") if out == "CONFIRMED" else None
        bits.append(_G_WORDS.get(out, out) + (f" {_fmt_day(on)}" if on else "") + f", card closed {_fmt_day(g.get('resolved_date'))}")
    legs = g_leg_text(g.get("legs"))
    if legs:
        bits.append(f"legs today: {legs}")
    return {
        "combo": variant,
        "name": g.get("name") or variant,
        "kind": "resolved" if state == "RECENTLY_RESOLVED" else "live",
        "state": state,
        "state_label": g.get("state_label") or _G_WORDS.get(state, state),
        "message": g.get("message"),
        "since": g_state_since(g),
        "triggered": g.get("first_trigger_date"),
        "confirmed_date": g.get("confirmed_date"),
        "last_trigger": g.get("last_trigger_date"),
        "days": g.get("days_since_trigger"),
        "until": until,
        "until_basis": (
            "Recently Resolved card clears" if state == "RECENTLY_RESOLVED"
            else f"on screen until {g.get('active_months') or params.get('active_months', 3)} months after the last fire"
        ),
        "label": g.get("label"),
        "detail": " · ".join(bits),
        "provisional_text": (g.get("evidence") or {}).get("provisional_text"),
        "wording": g.get("wording"),
    }


def _combo_until(combo: str, entry: Mapping[str, Any], runic: Mapping[str, Any]) -> tuple[str | None, str]:
    if combo == "F":
        start = entry.get("episode_start") or runic.get("combo_f_episode_start")
        return _add_days(start, COMBO_F_WINDOW_WEEKS * 7), "26-week window from the fire, unless SPX closes a week below its 50-week MA"
    if combo == "C":
        return None, "until the cancel rule passes (4 Fridays of WTI 4w < +5% and CPI not hot)"
    return None, "no fixed expiry: re-checked nightly, ends when the legs stop holding"


def macro_watch_rows(runic: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Every live, watching or recently resolved signal, live first."""
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    g_signals = runic.get("g_signals") if isinstance(runic.get("g_signals"), Mapping) else {}
    params = runic.get("g_lifecycle_params") if isinstance(runic.get("g_lifecycle_params"), Mapping) else {}
    for variant in G_VARIANTS:
        g = g_signals.get(variant)
        if isinstance(g, Mapping) and str(g.get("state") or "").upper() in G_SHOWN_STATES:
            rows.append(g_row(variant, g, params))
        if isinstance(g, Mapping):
            seen.add(variant)
    if g_signals:
        seen.add("G")  # the legacy G row is replaced by G1/G2

    names = {
        str(r.get("combo")): r.get("name")
        for r in runic.get("combo_status_rows") or []
        if isinstance(r, Mapping) and r.get("combo") and r.get("name")
    }

    def _add(entry: Mapping[str, Any], kind: str) -> None:
        combo = str(entry.get("combo") or "").strip()
        if not combo or combo in seen:
            return
        status = str(entry.get("status") or ("WATCH" if kind == "watch" else "ACTIVE")).upper()
        if status.split(" ")[0] in _QUIET_STATUSES:
            return
        seen.add(combo)
        if status.startswith("WATCH"):
            kind = "watch"
        until, basis = _combo_until(combo, entry, runic)
        legs = entry.get("confirmed_legs") or []
        unmet = entry.get("unmet_legs") or []
        detail = []
        if entry.get("legs_confirmed") is not None and entry.get("total_legs"):
            detail.append(f"{entry.get('legs_confirmed')}/{entry.get('total_legs')} legs")
        if legs:
            detail.append("met " + ", ".join(map(str, legs)))
        if unmet:
            detail.append("not met " + ", ".join(map(str, unmet)))
        if entry.get("duration_weeks") is not None:
            detail.append(f"week {entry.get('duration_weeks')}")
        rows.append({
            "combo": combo,
            "name": entry.get("name") or names.get(combo) or combo,
            "kind": kind,
            "state": status,
            "since": entry.get("episode_start") or entry.get("active_since"),
            "triggered": None,
            "last_trigger": None,
            "days": None,
            "until": until,
            "until_basis": basis,
            "label": ((runic.get("combo_cards") or {}).get(combo) or {}).get("label") or entry.get("publication_status")
            or entry.get("label"),
            "detail": " · ".join(detail),
            "provisional_text": ((runic.get("combo_cards") or {}).get(combo) or {}).get("provisional_text")
            if isinstance(runic.get("combo_cards"), Mapping) else None,
            "wording": None,
        })

    for entry in runic.get("active_combos") or []:
        if isinstance(entry, Mapping):
            _add(entry, "live")
    for entry in runic.get("watch_combos") or []:
        if isinstance(entry, Mapping):
            _add(entry, "watch")
        elif isinstance(entry, str):
            _add({"combo": entry, "status": "WATCH"}, "watch")
    for entry in runic.get("combo_status_rows") or []:
        if isinstance(entry, Mapping):
            _add(entry, "live")
    for key, ew in (runic.get("early_warnings") or {}).items():
        if isinstance(ew, Mapping) and ew.get("is_active") and key not in seen:
            seen.add(key)
            rows.append({
                "combo": key, "name": ew.get("name") or key, "kind": "live", "state": "ACTIVE",
                "since": ew.get("active_since"), "triggered": None, "last_trigger": None, "days": None, "until": None,
                "until_basis": "early-warning flag, re-checked nightly", "label": ew.get("publication_status"),
                "detail": "", "provisional_text": None, "wording": None,
            })
    order = {"live": 0, "watch": 1, "resolved": 2}
    rows.sort(key=lambda r: order.get(r["kind"], 3))
    ref = _year(runic.get("date"))
    for r in rows:
        r["since_display"] = since_text(r, ref)
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# Rendering
# ─────────────────────────────────────────────────────────────────────────────

def _row_line(r: Mapping[str, Any], ref_year: int | None = None) -> str:
    # "PLAYED OUT 19 Nov" already carries its date; only the trigger is added after it.
    when = {**r, "since": None} if str(r.get("state_label") or "").startswith("PLAYED OUT ") else r
    parts = [str(r.get("state_label") or r.get("state")), since_text(when, ref_year)]
    parts.append(f"{'on screen' if r.get('state_label') else 'active'} until {_fmt_day(r.get('until'), ref_year)}" if r.get("until") else (r.get("until_basis") or ""))
    label = f" [{r.get('label')}]" if r.get("label") else ""
    name = r.get("name") if r.get("name") and r.get("name") != r["combo"] else ""
    head = f"{r['combo']} {name}".strip()
    line = f"{head}{label}: " + " · ".join(p for p in parts if p)
    if r.get("detail"):
        line += f" · {r['detail']}"
    return line


def flash_line(flash: Mapping[str, Any] | None) -> str:
    if not flash:
        return ""
    return f"INTRADAY FLASH: {flash.get('reason') or 'volatility breach'}"


def render_text(rows: list[dict[str, Any]], *, as_of: str | None = None, flash: Mapping[str, Any] | None = None) -> str:
    lines = [f"MACRO WATCH (Runic nightly {_fmt_day(as_of) or 'n/a'}): live and on-watch signals, since when, until when"]
    if flash:
        lines.append("  " + flash_line(flash))
    if not rows:
        lines.append("  No Runic signal is live or on watch.")
    for kind, title in (("live", "Live"), ("watch", "On watch"), ("resolved", "Recently resolved")):
        part = [r for r in rows if r.get("kind") == kind]
        if part:
            lines.append(f"  {title}:")
            lines += [f"   - {_row_line(r, _year(as_of))}" for r in part]
    lines.append("  G is a dip warning, not a short call. Details: Macro Runic page.")
    return "\n".join(lines) + "\n"


def render_html(rows: list[dict[str, Any]], *, as_of: str | None = None, flash: Mapping[str, Any] | None = None) -> str:
    esc = html.escape
    colour = {"live": "#b9770e", "watch": "#5d6d7e", "resolved": "#909497"}
    out = [
        '<div style="border:1px solid #d5d8dc;border-radius:6px;padding:8px 12px;margin:8px 0 14px 0;'
        'font-family:Arial,sans-serif;font-size:13px">',
        f'<div style="font-weight:700;margin-bottom:4px">Macro watch · Runic nightly {esc(_fmt_day(as_of) or "n/a")}</div>',
    ]
    if flash:
        out.append(f'<div style="color:#c0392b;font-weight:700;margin-bottom:4px">{esc(flash_line(flash))}</div>')
    if not rows:
        out.append("<div>No Runic signal is live or on watch.</div>")
    else:
        out.append('<table style="border-collapse:collapse;font-size:12px">'
                   '<tr style="text-align:left"><th style="padding:2px 8px 2px 0">Signal</th>'
                   '<th style="padding:2px 8px">State</th><th style="padding:2px 8px">Since</th>'
                   '<th style="padding:2px 8px">On screen until</th><th style="padding:2px 8px">Detail</th></tr>')
        for r in rows:
            since = since_text(r, _year(as_of)) or "—"
            until = _fmt_day(r.get("until"), _year(as_of)) or (r.get("until_basis") or "")
            label = f" <i>({esc(str(r.get('label')))})</i>" if r.get("label") else ""
            out.append(
                f'<tr><td style="padding:2px 8px 2px 0"><b>{esc(str(r["combo"]))}</b> '
                f'{esc(str(r.get("name") if r.get("name") != r["combo"] else ""))}{label}</td>'
                f'<td style="padding:2px 8px;color:{colour.get(r.get("kind"), "#000")};font-weight:600">{esc(str(r.get("state_label") or r.get("state")))}</td>'
                f'<td style="padding:2px 8px">{esc(since)}</td><td style="padding:2px 8px">{esc(until)}</td>'
                f'<td style="padding:2px 8px">{esc(str(r.get("detail") or ""))}</td></tr>'
            )
        out.append("</table>")
    out.append('<div style="color:#7f8c8d;font-size:11px;margin-top:4px">G is a dip warning, not a short call.</div></div>')
    return "".join(out)


def build_macro_watch(
    runic: Mapping[str, Any] | None = None,
    *,
    flash: Mapping[str, Any] | None | bool = True,
) -> dict[str, Any]:
    """{as_of, rows, flash, text, html}. ``flash=True`` reads today's flash from the scan state."""
    runic = load_runic() if runic is None else runic
    if flash is True:
        flash = load_flash()
    elif flash is False:
        flash = None
    rows = macro_watch_rows(runic)
    as_of = runic.get("date")
    return {
        "as_of": as_of,
        "rows": rows,
        "flash": flash,
        "text": render_text(rows, as_of=as_of, flash=flash),
        "html": render_html(rows, as_of=as_of, flash=flash),
    }


def report_block_html() -> str:
    """For send_email.py: the HTML block, or "" on any failure (a report must never fail on it)."""
    try:
        return build_macro_watch()["html"]
    except Exception:
        return ""


def report_block_text() -> str:
    try:
        return build_macro_watch()["text"]
    except Exception:
        return ""

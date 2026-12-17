"""RARE / EXTREME tier alerts for the nightly Runic snapshot.

Rohit (WhatsApp, 15 Oct 2026): anything in the RARE or EXTREME tier should be
flagged, and he wants a laptop/phone notification so he knows the day it
happens (VXTS sat between RARE and EXTREME on 13 Oct and nothing told him).

This module owns:
  * ``tier_flags`` — the variables currently at RARE/EXTREME, used by the
    AI Analyst panel, the chatbot context and the alert email;
  * ``tier_alert_events`` — what changed versus the last run (newly RARE,
    newly EXTREME, or escalated RARE -> EXTREME), so a variable sitting at
    RARE for a week does not email every night;
  * ``send_tier_alert_email`` — emails only when there are events, reusing
    the macro report SMTP settings.
"""

from __future__ import annotations

import html
import json
import os
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Mapping

from src.macro_intelligence.output.alert_subjects import d_events, g_subject, join, variable_subject
from src.macro_intelligence.output.email_delivery import (
    MacroEmailSettings,
    _connect,
    load_email_settings,
)

FLAG_TIERS = ("RARE", "EXTREME")
_TIER_RANK = {"RARE": 1, "EXTREME": 2}

DEFAULT_STATE_PATH = (
    Path(__file__).resolve().parents[3] / "macro_intelligence" / "output" / "tier_alert_state.json"
)

_FORMATS = {
    "VXTS": "{:.2f}", "VIX": "{:.2f}", "CAPE": "{:.2f}", "NFCI": "{:.2f}",
    "HY": "{:.2f}%", "WTI": "{:+.2f}% 4wk", "GSR": "{:+.2f}% 4wk", "CNH": "{:+.2f}% 4wk",
    "WALCL": "{:+.2f}% 4wk", "CURVE": "{:+.0f}bps", "CPI": "{:+.2f}pp", "CFTC": "{:,.0f}", "USD": "{:.2f}",
}


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def format_value(variable: str, current: Any) -> str:
    try:
        return _FORMATS.get(variable, "{:.2f}").format(float(current))
    except (TypeError, ValueError):
        return "n/a"


def _window_labels() -> dict[str, str]:
    """Variable id -> percentile window wording from CONFIG.

    Rohit 26 Nov / 1 Dec: the alert said "CAPE ... 98th pctile 3yr" but CAPE (like NFCI, WALCL
    and CURVE) is ranked on its full history, and CFTC is ranked on net / open interest, not on
    the contracts number shown. The old label hardcoded "3yr" for every variable.
    """
    try:
        from src.macro_intelligence.config import load_config

        out: dict[str, str] = {}
        for v in load_config().get("variables", []):
            if not isinstance(v, dict) or not v.get("id"):
                continue
            if v.get("pctile_window") == "rolling_3y":
                label = "3yr"
            else:
                start = str(v.get("pctile_start") or "")[:4]
                label = f"full history since {start}" if start else "full history"
            out[str(v["id"]).upper()] = label
        return out
    except Exception:
        return {}


def _pctile_label(name: str, pct: Any, windows: Mapping[str, str]) -> str:
    if not isinstance(pct, (int, float)):
        return ""
    if name == "CFTC":
        # One decimal: 95.51 is 95.5th (EXTREME), 94.87 is 94.9th (RARE); rounding hid the boundary.
        return f"{float(pct):.1f}th pctile {windows.get(name, '3yr')} (net/OI)"
    label = f"{_ordinal(round(pct))} pctile {windows.get(name, '3yr')}"
    return label


def _no_email_variables() -> set[str]:
    """Variables whose CONFIG says ``tier_alert_email: false`` (USD, Rohit 17 Dec item 8: display only)."""
    try:
        from src.macro_intelligence.config import load_config

        return {
            str(v["id"]).upper()
            for v in load_config().get("variables", [])
            if isinstance(v, dict) and v.get("id") and v.get("tier_alert_email") is False
        }
    except Exception:
        return set()


def tier_flags(runic: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Variables at RARE or EXTREME tier in the nightly dashboard, EXTREME first."""
    windows = _window_labels()
    flags = []
    for row in runic.get("variables_dashboard") or []:
        if not isinstance(row, dict):
            continue
        tier = str(row.get("tier") or "").upper()
        if tier not in FLAG_TIERS:
            continue
        name = str(row.get("variable") or "").upper()
        pct = row.get("pctile_3yr")
        flags.append({
            "variable": name,
            "tier": tier,
            "current": row.get("current"),
            "display": format_value(name, row.get("current")),
            "direction": row.get("direction"),
            # Rohit 30 Nov check 1: "CAPE EXTREME UP" -> "CAPE EXTREME HIGH" (expensive, not a call).
            "direction_label": row.get("direction_label") or _direction_label(name, row.get("direction")),
            "pctile_3yr": pct,
            "pctile_label": _pctile_label(name, pct, windows),
        })
    flags.sort(key=lambda f: f["tier"] != "EXTREME")
    return flags


def tier_alert_events(
    flags: list[dict[str, Any]],
    previous_tiers: Mapping[str, str],
) -> list[dict[str, Any]]:
    """Flags that are new or escalated versus ``previous_tiers`` ({variable: tier})."""
    events = []
    quiet = _no_email_variables()
    for flag in flags:
        if flag["variable"] in quiet:
            continue
        before = str(previous_tiers.get(flag["variable"]) or "NORMAL").upper()
        if _TIER_RANK.get(flag["tier"], 0) > _TIER_RANK.get(before, 0):
            events.append({**flag, "previous_tier": before})
    return events


def new_tier_events(runic: Mapping[str, Any], path: Path | None = None) -> list[dict[str, Any]]:
    """Tonight's new or escalated variables, EXTREME first. Read before the alert email saves its state."""
    path = path or Path(os.environ.get("MACRO_TIER_ALERT_STATE", str(DEFAULT_STATE_PATH)))
    return tier_alert_events(tier_flags(runic), load_state(path).get("tiers") or {})


def load_state(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(path: Path, date: str, flags: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"date": date, "tiers": {f["variable"]: f["tier"] for f in flags}}, indent=2),
        encoding="utf-8",
    )


def _direction_label(name: str, direction: Any) -> str | None:
    from src.macro_intelligence.engine.percentiles import direction_label

    return direction_label(name, direction)


def _flag_line(flag: Mapping[str, Any]) -> str:
    bits = [f"{flag['variable']} {flag['display']}", flag["tier"]]
    label = flag.get("direction_label") or _direction_label(flag["variable"], flag.get("direction"))
    if label:
        bits[-1] += f" {label}"
    if flag.get("pctile_label"):
        bits.append(flag["pctile_label"])
    return " · ".join(bits)


# www.mindwealth.co still serves the old Hostinger WordPress site (the /macro link returned 404),
# so the alert links to the Nuxt app that is reachable: dev :8514 (the page Rohit reviews). Set
# MACRO_SITE_URL to https://www.mindwealth.co/macro once that domain points at the Nuxt app.
DEFAULT_MACRO_PAGE_URL = "http://51.20.53.218:8514/macro"


def macro_page_url() -> str:
    return os.environ.get("MACRO_SITE_URL", "").strip() or DEFAULT_MACRO_PAGE_URL


G_ALERT_EVENTS = ("FIRE", "REFIRE", "STATE_CHANGE", "EXPIRY")


def g_alert_events(runic: Mapping[str, Any]) -> list[dict[str, Any]]:
    """G1/G2 lifecycle events that email (Rohit 30 Nov: fire, re-fire, state change, expiry only)."""
    from src.macro_intelligence.engine.evidence_wording import outcome_label, refire_text

    out = []
    for variant in ("G1", "G2"):
        sig = (runic.get("g_signals") or {}).get(variant) or {}
        ev = sig.get("event_today")
        if ev not in G_ALERT_EVENTS:
            continue
        what = {
            "FIRE": "FIRED",
            "REFIRE": refire_text(sig.get("refire_count")).upper() or "RE-FIRED",
            "STATE_CHANGE": f"now {sig.get('state_display') or sig.get('state')}",
            "EXPIRY": f"card closed: {outcome_label(sig.get('outcome') or 'EXPIRED', sig.get('confirmed_date'))}",
        }[ev]
        line = (f"{sig.get('name')} ({variant}) {what}. "
                f"Trigger {sig.get('first_trigger_date')} at {sig.get('trigger_spx_close')}; SPX now "
                f"{sig.get('spx_now')} ({sig.get('spx_vs_trigger_pct')}% vs trigger); "
                f"on screen until {sig.get('on_screen_until') or sig.get('expiry_date') or '-'}. {sig.get('wording') or ''}")
        out.append({"variant": variant, "event": ev, "state": sig.get("state"), "line": line,
                    "subject": g_subject(variant, sig)})
    return out


def build_tier_alert_message(
    *,
    report_date: str,
    events: list[dict[str, Any]],
    flags: list[dict[str, Any]],
    settings: MacroEmailSettings,
    site_url: str | None = None,
    g_events: list[dict[str, Any]] | None = None,
    d_fires: list[dict[str, Any]] | None = None,
    close_lines: list[str] | None = None,
) -> EmailMessage:
    site_url = site_url or macro_page_url()
    g_events = g_events or []
    d_fires, close_lines = d_fires or [], close_lines or []
    ranked = sorted(events, key=lambda e: e["tier"] != "EXTREME")
    headline = join([x["subject"] for x in [*d_fires, *g_events]] + [variable_subject(e) for e in ranked])
    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = ", ".join(settings.recipients)
    message["Subject"] = f"MindWealth macro alert: {headline} - {report_date}"

    text_lines = [f"MindWealth macro tier alert for {report_date}.", ""]
    if d_fires:
        text_lines += ["Combo D (dip warning, not a top):"] + [f"- {d['line']}" for d in d_fires] + [""]
    if close_lines:
        text_lines += ["Intraday flashes at the close:"] + [f"- {c}" for c in close_lines] + [""]
    if g_events:
        text_lines += ["G1 / G2 (dip warning, not a short call):"] + [f"- {g['line']}" for g in g_events] + [""]
    if events:
        text_lines += ["New or escalated:"]
        text_lines += [f"- {_flag_line(e)} (was {e['previous_tier']})" for e in events]
    text_lines += ["", "All variables at RARE/EXTREME tonight:"]
    text_lines += [f"- {_flag_line(f)}" for f in flags]
    text_lines += ["", f"Macro page: {site_url}"]
    message.set_content("\n".join(text_lines))

    def li(flag: Mapping[str, Any], suffix: str = "") -> str:
        color = "#c0392b" if flag["tier"] == "EXTREME" else "#e67e22"
        return (
            f"<li><b>{html.escape(flag['variable'])}</b> {html.escape(flag['display'])} · "
            f"<span style=\"color:{color};font-weight:600\">{html.escape(flag['tier'])}"
            f"{' ' + html.escape(str(lab)) if (lab := flag.get('direction_label') or _direction_label(flag['variable'], flag.get('direction'))) else ''}</span>"
            f"{' · ' + html.escape(flag['pctile_label']) if flag.get('pctile_label') else ''}"
            f"{html.escape(suffix)}</li>"
        )

    def ul(title: str, lines: list[str]) -> str:
        return (f"<p><b>{html.escape(title)}</b></p><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in lines)
                + "</ul>") if lines else ""

    g_html = ul("Combo D (dip warning, not a top)", [d["line"] for d in d_fires])
    g_html += ul("Intraday flashes at the close", close_lines)
    g_html += (
        "<p><b>G1 / G2 (dip warning, not a short call)</b></p><ul>"
        + "".join(f"<li>{html.escape(g['line'])}</li>" for g in g_events) + "</ul>"
    ) if g_events else ""
    body = (
        f"<p>MindWealth macro tier alert for <b>{html.escape(report_date)}</b>.</p>"
        + g_html
        + ("<p><b>New or escalated</b></p><ul>"
           + "".join(li(e, f" (was {e['previous_tier']})") for e in events) + "</ul>" if events else "")
        + "<p><b>All variables at RARE/EXTREME tonight</b></p><ul>"
        + "".join(li(f) for f in flags)
        + f"</ul><p><a href=\"{html.escape(site_url)}\">Open the Macro page</a></p>"
    )
    message.add_alternative(body, subtype="html")
    return message


def send_tier_alert_email(
    runic: Mapping[str, Any],
    *,
    state_path: Path | None = None,
    settings: MacroEmailSettings | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Email new/escalated RARE/EXTREME readings once; always refresh the state file."""
    path = state_path or Path(os.environ.get("MACRO_TIER_ALERT_STATE", str(DEFAULT_STATE_PATH)))
    report_date = str(runic.get("date") or "").strip()
    flags = tier_flags(runic)
    events = tier_alert_events(flags, load_state(path).get("tiers") or {})
    g_events = g_alert_events(runic)
    d_fires = d_events(runic)
    close_lines = [str(x) for x in runic.get("intraday_close_lines") or []]

    result: dict[str, Any] = {
        "date": report_date,
        "flags": [f"{f['variable']} {f['tier']}" for f in flags],
        "events": [f"{e['variable']} {e['previous_tier']}->{e['tier']}" for e in events],
        "g_events": [g["subject"] for g in g_events],
        "d_events": [d["subject"] for d in d_fires],
    }
    if not (events or g_events or d_fires):  # HELD / FADED lines ride along, they never send an email
        result["status"] = "no_change"
    elif dry_run or os.environ.get("MINDWEALTH_SKIP_EMAIL") == "1":
        result["status"] = "skipped"
    else:
        resolved = settings or load_email_settings(_tier_alert_env())
        message = build_tier_alert_message(
            report_date=report_date, events=events, flags=flags, settings=resolved, g_events=g_events,
            d_fires=d_fires, close_lines=close_lines,
        )
        result["subject"] = message["Subject"]
        server, transport = _connect(resolved)
        try:
            server.send_message(message)
        finally:
            try:
                server.quit()
            except Exception:
                pass
        result.update(status="sent", transport=transport, recipient_count=len(resolved.recipients))

    if not dry_run:
        save_state(path, report_date, flags)
    return result


def _tier_alert_env() -> dict[str, str]:
    """Macro email settings, with MACRO_TIER_ALERT_RECIPIENTS overriding the report list."""
    env = dict(os.environ)
    override = env.get("MACRO_TIER_ALERT_RECIPIENTS", "").strip()
    if override:
        env["MACRO_EMAIL_RECIPIENTS"] = override
    return env

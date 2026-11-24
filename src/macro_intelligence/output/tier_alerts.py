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
    "WALCL": "{:+.2f}% 4wk", "CURVE": "{:+.0f}bps", "CPI": "{:+.2f}pp", "CFTC": "{:,.0f}",
}


def _ordinal(n: int) -> str:
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def format_value(variable: str, current: Any) -> str:
    try:
        return _FORMATS.get(variable, "{:.2f}").format(float(current))
    except (TypeError, ValueError):
        return "n/a"


def tier_flags(runic: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Variables at RARE or EXTREME tier in the nightly dashboard, EXTREME first."""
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
            "pctile_3yr": pct,
            "pctile_label": f"{_ordinal(round(pct))} pctile 3yr" if isinstance(pct, (int, float)) else "",
        })
    flags.sort(key=lambda f: f["tier"] != "EXTREME")
    return flags


def tier_alert_events(
    flags: list[dict[str, Any]],
    previous_tiers: Mapping[str, str],
) -> list[dict[str, Any]]:
    """Flags that are new or escalated versus ``previous_tiers`` ({variable: tier})."""
    events = []
    for flag in flags:
        before = str(previous_tiers.get(flag["variable"]) or "NORMAL").upper()
        if _TIER_RANK.get(flag["tier"], 0) > _TIER_RANK.get(before, 0):
            events.append({**flag, "previous_tier": before})
    return events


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


def _flag_line(flag: Mapping[str, Any]) -> str:
    bits = [f"{flag['variable']} {flag['display']}", flag["tier"]]
    if flag.get("direction"):
        bits[-1] += f" {flag['direction']}"
    if flag.get("pctile_label"):
        bits.append(flag["pctile_label"])
    return " · ".join(bits)


# www.mindwealth.co still serves the old Hostinger WordPress site (the /macro link returned 404),
# so the alert links to the Nuxt app that is reachable: dev :8514 (the page Rohit reviews). Set
# MACRO_SITE_URL to https://www.mindwealth.co/macro once that domain points at the Nuxt app.
DEFAULT_MACRO_PAGE_URL = "http://51.20.53.218:8514/macro"


def macro_page_url() -> str:
    return os.environ.get("MACRO_SITE_URL", "").strip() or DEFAULT_MACRO_PAGE_URL


def build_tier_alert_message(
    *,
    report_date: str,
    events: list[dict[str, Any]],
    flags: list[dict[str, Any]],
    settings: MacroEmailSettings,
    site_url: str | None = None,
) -> EmailMessage:
    site_url = site_url or macro_page_url()
    names = ", ".join(f"{e['variable']} {e['tier']}" for e in events)
    message = EmailMessage()
    message["From"] = settings.sender
    message["To"] = ", ".join(settings.recipients)
    message["Subject"] = f"MindWealth macro alert - {names} - {report_date}"

    text_lines = [f"MindWealth macro tier alert for {report_date}.", "", "New or escalated:"]
    text_lines += [
        f"- {_flag_line(e)} (was {e['previous_tier']})" for e in events
    ]
    text_lines += ["", "All variables at RARE/EXTREME tonight:"]
    text_lines += [f"- {_flag_line(f)}" for f in flags]
    text_lines += ["", f"Macro page: {site_url}"]
    message.set_content("\n".join(text_lines))

    def li(flag: Mapping[str, Any], suffix: str = "") -> str:
        color = "#c0392b" if flag["tier"] == "EXTREME" else "#e67e22"
        return (
            f"<li><b>{html.escape(flag['variable'])}</b> {html.escape(flag['display'])} · "
            f"<span style=\"color:{color};font-weight:600\">{html.escape(flag['tier'])}"
            f"{' ' + html.escape(str(flag['direction'])) if flag.get('direction') else ''}</span>"
            f"{' · ' + html.escape(flag['pctile_label']) if flag.get('pctile_label') else ''}"
            f"{html.escape(suffix)}</li>"
        )

    body = (
        f"<p>MindWealth macro tier alert for <b>{html.escape(report_date)}</b>.</p>"
        "<p><b>New or escalated</b></p><ul>"
        + "".join(li(e, f" (was {e['previous_tier']})") for e in events)
        + "</ul><p><b>All variables at RARE/EXTREME tonight</b></p><ul>"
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

    result: dict[str, Any] = {
        "date": report_date,
        "flags": [f"{f['variable']} {f['tier']}" for f in flags],
        "events": [f"{e['variable']} {e['previous_tier']}->{e['tier']}" for e in events],
    }
    if not events:
        result["status"] = "no_change"
    elif dry_run or os.environ.get("MINDWEALTH_SKIP_EMAIL") == "1":
        result["status"] = "skipped"
    else:
        resolved = settings or load_email_settings(_tier_alert_env())
        message = build_tier_alert_message(
            report_date=report_date, events=events, flags=flags, settings=resolved,
        )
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

#!/usr/bin/env python3
"""Nightly Mon-Fri: generate runic_output.json."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_intelligence.jobs.nightly_run import run_nightly  # noqa: E402
from src.macro_intelligence.output.email_delivery import send_macro_report_email  # noqa: E402
from src.macro_intelligence.output.tier_alerts import send_tier_alert_email  # noqa: E402
from src.macro_intelligence.jobs.stage_log import mark, stage, start_run  # noqa: E402

_ET = ZoneInfo("America/New_York")


def et_slot_ok(target: str, now: datetime | None = None, tolerance_min: int = 20) -> bool:
    """True when New York local time is within ``tolerance_min`` of ``target`` (HH:MM).

    Ubuntu's cron has no CRON_TZ, so the crontab lists both UTC slots (20:30 and 21:30) and this
    guard lets only the one that is 4:30 PM in New York run: 21:30 UTC in winter (EST), 20:30 UTC
    from the 14 Mar 2027 change (EDT). Rohit 11 Dec point 11.
    """
    now_et = (now or datetime.now(timezone.utc)).astimezone(_ET)
    hh, mm = (int(x) for x in target.split(":"))
    slot = now_et.replace(hour=hh, minute=mm, second=0, microsecond=0)
    return abs((now_et - slot).total_seconds()) <= tolerance_min * 60


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Runic Agent nightly run")
    parser.add_argument("--date", help="As-of date YYYY-MM-DD")
    parser.add_argument("--no-claude", action="store_true", help="Skip Claude API calls")
    parser.add_argument(
        "--email",
        action="store_true",
        help="Email the generated HTML report with its PDF attached",
    )
    parser.add_argument(
        "--tier-alerts",
        action="store_true",
        help="Email new or escalated RARE/EXTREME variable tiers (once per change)",
    )
    parser.add_argument(
        "--at-et",
        metavar="HH:MM",
        help="Run only if New York time is within 20 minutes of HH:MM (DST-safe double cron line)",
    )
    args = parser.parse_args(argv)
    if args.at_et and not et_slot_ok(args.at_et):
        print(f"skip: not {args.at_et} in New York ({datetime.now(_ET):%H:%M %Z}); the other cron slot runs")
        return
    start_run("nightly", as_of=args.date, email=args.email, tier_alerts=args.tier_alerts,
              et=f"{datetime.now(_ET):%Y-%m-%d %H:%M %Z}")
    try:
        result = run_nightly(args.date, use_claude=not args.no_claude)
    except Exception as exc:
        mark("nightly:end", status="error", error=f"{type(exc).__name__}: {exc}"[:500])
        raise
    print(json.dumps({k: v for k, v in result.items() if k not in ("narrative",)}, indent=2, default=str))
    if result.get("source_freshness"):
        print("\n--- source freshness (CAPE / CFTC) ---")
        print(json.dumps(result["source_freshness"], indent=2))
    if result.get("briefing_paths"):
        print("\n--- briefing outputs ---")
        for fmt, path in result["briefing_paths"].items():
            print(f"  {fmt}: {path}")
    print("\n--- narrative ---\n")
    print(result.get("narrative", ""))
    export_paths: list[Path] = []
    try:
        from src.macro_intelligence.output.daily_export import write_daily_export

        with stage("daily_export"):
            exported = write_daily_export(result)
        export_paths = [Path(exported["json"]), Path(exported["csv"])]
        print("\n--- daily export ---")
        print(json.dumps(exported, indent=2))
    except Exception as exc:  # an export failure must not stop the report email
        print(f"\n--- daily export failed: {exc} ---")
    if args.email:
        with stage("email_report") as info:
            delivery = send_macro_report_email(result, extra_attachments=export_paths)
            info["delivery_status"] = (delivery or {}).get("status")
            if (delivery or {}).get("status") != "sent":
                info["status"] = "not_sent"
        print("\n--- email delivery ---")
        print(json.dumps(delivery, indent=2))
    if args.tier_alerts:
        try:
            with stage("tier_alerts") as info:
                tier_delivery = send_tier_alert_email(result)
                info["delivery_status"] = (tier_delivery or {}).get("status")
        except Exception as exc:  # an alert failure must not fail the nightly run
            tier_delivery = {"status": "error", "error": str(exc)}
        print("\n--- tier alerts ---")
        print(json.dumps(tier_delivery, indent=2))
    mark("nightly:end", status="ok")


if __name__ == "__main__":
    main()

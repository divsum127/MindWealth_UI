#!/usr/bin/env python3
"""Nightly Mon-Fri: generate runic_output.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macro_intelligence.jobs.nightly_run import run_nightly  # noqa: E402
from src.macro_intelligence.output.email_delivery import send_macro_report_email  # noqa: E402
from src.macro_intelligence.output.tier_alerts import send_tier_alert_email  # noqa: E402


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
    args = parser.parse_args(argv)
    result = run_nightly(args.date, use_claude=not args.no_claude)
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

        exported = write_daily_export(result)
        export_paths = [Path(exported["json"]), Path(exported["csv"])]
        print("\n--- daily export ---")
        print(json.dumps(exported, indent=2))
    except Exception as exc:  # an export failure must not stop the report email
        print(f"\n--- daily export failed: {exc} ---")
    if args.email:
        delivery = send_macro_report_email(result, extra_attachments=export_paths)
        print("\n--- email delivery ---")
        print(json.dumps(delivery, indent=2))
    if args.tier_alerts:
        try:
            tier_delivery = send_tier_alert_email(result)
        except Exception as exc:  # an alert failure must not fail the nightly run
            tier_delivery = {"status": "error", "error": str(exc)}
        print("\n--- tier alerts ---")
        print(json.dumps(tier_delivery, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""15-minute intraday macro scan (Rohit email 11 Dec 2026, point 7): snapshots, leg touches, flashes.

Cron. This server's clock is UTC and its cron ignores CRON_TZ, so the line covers both 9:45-16:30 EST
(14:45-21:30 UTC) and EDT (13:45-20:30 UTC), and this script runs a slot only inside the New York
session. Nothing to change on 14 Mar or 7 Nov 2027. Half days and NYSE holidays are handled too.
  */15 13-21 * * 1-5 cd /home/ubuntu/uiv2/git/MindWealth_UI && /usr/bin/flock -n /tmp/mindwealth_intraday_scan.lock .venv/bin/python scripts/macro_intraday_scan.py >> macro_intelligence/logs/intraday_scan.log 2>&1

  --dry-run            one slot now: sends nothing, writes nothing, prints the alert it would send
  --replay 2026-12-10  every slot of a past session (last ~60 days) as a dry run
  --backfill           store past snapshots from Yahoo's 60 days of 5-minute bars (no flashes)
  --range VXTS 2026-11-02   stored intraday low / high of one session
  --force              run outside the session window
Env: MACRO_INTRADAY_DB, MACRO_INTRADAY_STATE, MINDWEALTH_SKIP_EMAIL=1, MACRO_INTRADAY_ALERTS_ENABLED=0,
MACRO_TIER_ALERT_RECIPIENTS, MACRO_FLASH_VIX_LEVEL (25), MACRO_FLASH_VXTS_LEVEL (0.95).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:  # SMTP settings may live in .env for the API service; cron does not load it otherwise.
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
except Exception:
    pass

from api.services import macro_intraday_scan as scan  # noqa: E402
from api.services.macro_intraday_store import open_store  # noqa: E402

ET = scan.ET


def in_session(now: datetime) -> bool:
    """First slot 15 minutes after the open; the last one (close + 30 min) does HELD / FADED."""
    window = scan.session_window(now.date())
    if window is None:
        return False
    return window[0] + timedelta(minutes=15) <= now < window[1] + timedelta(minutes=30)


def _print(result: dict) -> None:
    message = result.pop("message", None)
    result.pop("flash", None)
    print(json.dumps(result, default=str, ensure_ascii=False))
    if message:
        print(f"    would send -> Subject: {message['subject']}")
        print("\n".join("    | " + line for line in message["text"].rstrip().splitlines()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--replay", type=date.fromisoformat, metavar="YYYY-MM-DD")
    parser.add_argument("--backfill", action="store_true")
    parser.add_argument("--range", nargs=2, metavar=("VAR", "YYYY-MM-DD"))
    args = parser.parse_args(argv)
    now = datetime.now(ET)

    if args.range:
        with open_store() as store:
            found = store.session_range(args.range[0].upper(), args.range[1])
        print(json.dumps(found, indent=2) if found else "no snapshots stored for that session")
        return 0 if found else 1
    if args.replay:
        frames = scan.fetch_scan_frames("60d")
        with open_store(Path("/nonexistent/replay.db"), scratch=True) as store:  # empty throwaway store
            for result in scan.replay_session(args.replay, frames, store):
                print(result["slot"][11:16], end=" ")
                _print(result)
            day = args.replay.isoformat()
            print("legs touched:", json.dumps(store.legs_touched(day), indent=1, ensure_ascii=False))
        return 0
    if args.backfill:
        with open_store(scratch=args.dry_run) as store:
            done = scan.backfill_snapshots(store, scan.fetch_scan_frames("60d"), now)
        print(f"backfill: {sum(done.values())} rows over {len(done)} sessions", json.dumps(done))
        return 0

    if not args.force and not in_session(now):
        print(f"[{now:%F %H:%M} ET] outside the US cash session, skipped")
        return 0
    result = scan.run_scan(dry_run=args.dry_run)
    print(f"[{now:%F %H:%M} ET]", end=" ")
    _print(result)
    return 1 if result.get("status") == "error" else 0


if __name__ == "__main__":
    raise SystemExit(main())

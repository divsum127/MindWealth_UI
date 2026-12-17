#!/usr/bin/env python3
"""Nightly freshness check for the dev trade data (run after the core sync).

Fails (exit 1, and emails REGRESSION_EMAIL_RECIPIENTS) when, for the last completed NYSE session:
  1. no dated outstanding_signal / new_signal report in trade_store/US matches it,
  2. the Claude signals report text is degraded (failed groups, or the surface_json block is cut off),
  3. the nightly Claude PDF in core is missing, or its front page shows no signals at all,
  4. the Conviction daily snapshot (conviction_store/daily/<date>) is missing.

Born from the 4 Dec 2026 OOM (pages showed 3 Dec for days, nobody was told), the 8 Dec Claude report
that lost 4 of 8 groups, and the empty-CSV crash that froze Conviction at 30 Nov.

Pass --dry-run to run every check and print the result without sending the email (same exit code).

Cron (UTC, after the 22:00 core run and syncs finish, ~04:20):
  45 5 * * 2-6 cd /home/ubuntu/uiv2/git/MindWealth_UI && .venv/bin/python scripts/check_data_freshness.py >> logs/data_freshness.log 2>&1
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
CORE_US = Path("/home/ubuntu/MindWealth/trade_store/US")


def last_completed_session(now: datetime | None = None) -> str:
    import pandas as pd
    import pandas_market_calendars as mcal

    now = now or datetime.now(timezone.utc)
    sched = mcal.get_calendar("NYSE").schedule(
        start_date=(now - pd.Timedelta(days=12)).date(), end_date=now.date()
    )
    done = sched[sched["market_close"] <= pd.Timestamp(now)]
    return done.index[-1].strftime("%Y-%m-%d")


def latest_date(directory: Path, pattern: str) -> str | None:
    dates = []
    for f in directory.glob(pattern):
        m = re.match(r"(\d{4}-\d{2}-\d{2})_", f.name)
        if m:
            dates.append(m.group(1))
    return max(dates) if dates else None


def pdf_text_problems(text: str) -> list[str]:
    """Problems visible in the emailed PDF. The report text can be fine while the PDF is empty (8-11 Dec 2026)."""
    problems = []
    front = text.split("Page 1 of", 1)[0]
    if "Best available" not in front and re.search(r"No signal\b(?!s)", front):
        problems.append("Claude PDF front page shows 0 signals and no Best available list")
    if re.search(r"Analysed[^\n]*\n(?:\s*\n)*\s*—", front):
        problems.append("Claude PDF front page shows no analysed row count")
    if "Regime context was not available" in text:
        problems.append("Claude PDF has no market regime block")
    if "Tier C review" not in text:
        problems.append("Claude PDF has no Tier C review")
    return problems


def check_pdf(session: str, core_us: Path = CORE_US) -> list[str]:
    pdf = core_us / f"{session}_claude_signals_report.pdf"
    if not pdf.exists():
        return [f"Claude signals report PDF for {session} is missing"]
    try:
        out = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, timeout=60, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        return [f"Claude PDF could not be read: {exc}"]
    return pdf_text_problems(out.stdout)


def check(session: str, root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    us = root / "trade_store" / "US"
    for name in ("outstanding_signal", "new_signal"):
        got = latest_date(us, f"*_{name}.csv")
        if got != session:
            problems.append(f"{name} report is dated {got}, expected {session}")
    claude = us / f"{session}_claude_signals_report.txt"
    if not claude.exists():
        problems.append(f"Claude signals report text for {session} is missing")
    else:
        text = claude.read_text(encoding="utf-8", errors="replace")
        if re.search(r"groups? .*?failed|failed \(stop_reason", text[:3000], re.I):
            problems.append("Claude signals report lists failed groups (signals not covered)")
        # 10 Dec 2026: groups hit max_tokens, returned cut-off text and counted as "success";
        # the synthesis then says so in prose ("truncated upstream").
        if re.search(r"truncated upstream|outputs? (?:was|were) truncated", text, re.I):
            problems.append("Claude signals report says some group outputs were truncated (rows lost)")
        if "<surface_json>" in text and "</surface_json>" not in text:
            problems.append("Claude signals report is cut off: <surface_json> has no closing tag")
    daily = root / "conviction_store" / "daily"
    got = max((d.name for d in daily.iterdir() if d.is_dir()), default=None) if daily.is_dir() else None
    if got != session:
        problems.append(f"Conviction daily snapshot is dated {got}, expected {session}")
    return problems


def send_alert(body: str) -> None:
    env: dict[str, str] = {}
    envfile = ROOT / ".env"
    if envfile.is_file():
        for line in envfile.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    raw = os.environ.get("REGRESSION_EMAIL_RECIPIENTS") or env.get("REGRESSION_EMAIL_RECIPIENTS", "")
    to = [x.strip() for x in raw.split(",") if x.strip()]
    if not to:
        print("no REGRESSION_EMAIL_RECIPIENTS set, not emailing")
        return
    from email.message import EmailMessage

    from src.macro_intelligence.output.email_delivery import _connect, load_email_settings

    settings = load_email_settings({**env, **os.environ, "MACRO_EMAIL_RECIPIENTS": ",".join(to)})
    msg = EmailMessage()
    msg["Subject"] = "MindWealth dev data is stale or degraded"
    msg["From"] = settings.sender
    msg["To"] = ", ".join(to)
    msg.set_content(body)
    server, _mode = _connect(settings)
    try:
        server.send_message(msg, to_addrs=to)
    finally:
        server.quit()
    print("alert emailed to", to)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that the dev trade data is current and not degraded.")
    parser.add_argument("--dry-run", action="store_true", help="run every check and print the result, never send the alert email")
    args = parser.parse_args(argv)
    session = last_completed_session()
    problems = check(session) + check_pdf(session)
    stamp = datetime.now(timezone.utc).strftime("%F %T UTC")
    if not problems:
        print(f"[{stamp}] OK: data current for {session}")
        return 0
    body = f"Expected data for the {session} US session. Found:\n- " + "\n- ".join(problems)
    print(f"[{stamp}] STALE\n{body}")
    if args.dry_run:
        print("dry run, not emailing")
    else:
        send_alert(body)
    return 1


if __name__ == "__main__":
    sys.exit(main())

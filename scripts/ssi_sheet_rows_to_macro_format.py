#!/usr/bin/env python3
"""Reshape the 'ssi' tab rows (11-column wtssp layout) into the 14-column macro_tasks layout.

macro_tasks columns: A title | B blank | C Rohit's message | D Task Details | E Who | F Status |
G Questions to Rohit sir | H Temp status | I Detailed temp status | J Divyanshu's Reply |
K Detailed reply | L DATE DONE BY | M Feedback from Rohit | N Divyanshu's reply to feedback

Status must be one of macro_tasks' dropdown values. Input: ssi_sheet_rows.json; output:
ssi_sheet_rows_macro_format.json (nothing is sent to Google from here).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "docs" / "ssi_validation" / "rohit_12oct"

HEADER = ["cursor chat", "", " Rohit's message", "Task Details", "Who will work on this?", "Status",
          "Questions to Rohit sir", "Temp status", "Detailed temp status", "Divyanshu's Reply",
          "Detailed reply", "DATE DONE BY", "Feedback/Remarks/Comments from Rohit Sir",
          "Divyanshu's reply to feedback"]

STATUS_MAP = {
    "Completed": "Completed",
    "Completed on dev — prod pending": "Inprogress",  # dev done; prod promotion still to do
    "Inprogress": "Inprogress",
    "Waiting on Rohit's answer": "Pending from Rohit sir",
    "Not started": "Not started",
}

SECTION_RULES = [  # (line prefix regex, section heading)
    (r"^(What he asked|Final instruction)", "Ask"),
    (r"^(Status evidence|Done|Partly done|Checked|Study done|Recommendation done|Both run|Built|Delivered|Addressed|Assumed|Prior evidence|Not started)", "Current state"),
    (r"^(Numbers|Root cause|Inputs ready|Interim|Caveat|Context|Current state|Note|Also found|Pay|Tests|Files|Page|Dev|Since then|#\d|Card|Standing|Gap|615 weekly|Fixed anyway)", "Detail"),
    (r"^Found and fixed", "Found and fixed along the way"),
    (r"^(Remaining|Still open|Not done)", "Remaining"),
]


def split_questions(details: str) -> tuple[str, str]:
    """Pull 'Question(s) for Rohit: ...' lines out of Task Details into their own column."""
    keep, qs = [], []
    for line in details.split("\n"):
        m = re.match(r"^Questions? for Rohit:\s*(.*)$", line)
        if m:
            qs.append(m.group(1).strip())
        else:
            keep.append(line)
    return "\n".join(keep).strip(), "\n".join(qs)


def detailed_status(details: str, status_old: str) -> str:
    """Bullet the Task Details under the headings macro_tasks' Detailed temp status uses."""
    sections: dict[str, list[str]] = {}
    order: list[str] = []
    for line in [l.strip() for l in details.split("\n") if l.strip()]:
        if line.startswith("Evidence pack:"):
            head = "Evidence"
        else:
            head = next((h for pat, h in SECTION_RULES if re.match(pat, line)), "Detail")
        if head not in sections:
            sections[head] = []
            order.append(head)
        sections[head].append(line)
    prefix = []
    if status_old == "Completed on dev — prod pending":
        prefix = ["Done on dev; prod promotion pending."]
    out = prefix[:]
    for head in ["Ask", "Current state", "Detail", "Found and fixed along the way", "Remaining", "Evidence"]:
        if head in sections:
            out.append(head)
            out.extend(f"- {l}" for l in sections[head])
    return "\n".join(out)


def main() -> None:
    src = json.loads((DIR / "ssi_sheet_rows.json").read_text())
    rows = []
    for n, r in enumerate(src["rows"], start=1):
        title, blank, msg, details, who, status, reply, detailed, date_done, fb, fb_reply = r
        details_clean, questions = split_questions(details)
        temp = reply.replace("Draft (not sent): ", "").strip()
        if not temp:
            temp = {"Not started": "Not started yet.", "Inprogress": "In progress — see detailed status."}.get(status, "")
        rows.append([
            f"[{n}] {title}", "", msg, details_clean, who, STATUS_MAP[status], questions, temp,
            detailed_status(details_clean, status), "", detailed,
            date_done if status in ("Completed", "Completed on dev — prod pending") else "", fb, fb_reply,
        ])
    (DIR / "ssi_sheet_rows_macro_format.json").write_text(json.dumps({"header": HEADER, "rows": rows}, indent=1, ensure_ascii=False))
    from collections import Counter
    print(len(rows), Counter(r[5] for r in rows))
    print("rows with questions:", sum(1 for r in rows if r[6]))
    print(rows[9][8][:900])


if __name__ == "__main__":
    main()

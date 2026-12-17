#!/usr/bin/env python3
"""Drift report for an asset map — what has changed since it was last verified.

This is the mechanical half of `/sync-asset-map`. It never edits a map: the
useful part of a map is its judgement (which artifact is still *true*), and that
cannot be generated. What it can do is put every fact that might invalidate a
judgement in front of you at once.

Five kinds of drift are detected:

1. **Broken paths** — a referenced file no longer exists (delegated to
   ``asset_map_verify``).
2. **Superseded artifacts** — the map cites ``foo_20260811.json`` while
   ``foo_20260826.json`` sits beside it on disk.
3. **Work since the map was verified** — entries in the job status and
   dev-to-prod docs dated after the map's ``Last verified:`` line, ranked by how
   many of the map's own paths they mention.
4. **Coverage gaps** — files in directories the map covers that the map never
   mentions.
5. **Age** — how long since ``Last verified:``.

Usage::

    .venv/bin/python scripts/asset_map_sync.py                    # every map
    .venv/bin/python scripts/asset_map_sync.py --map docs/memory/asset_map/ssi.md
    .venv/bin/python scripts/asset_map_sync.py --json
    .venv/bin/python scripts/asset_map_sync.py --since 2026-08-01 # override

Exit status is 0 unless a map has broken paths (then 1), so it can gate CI
without failing merely because new work landed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MAP_DIR = REPO_ROOT / "docs" / "memory" / "asset_map"
JOB_STATUS = REPO_ROOT / "docs" / "mindwealth_ui_job_status.md"
MIGRATION = REPO_ROOT / "docs" / "dev_to_prod_migration_todos.md"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from asset_map_verify import (  # noqa: E402
    INLINE_CODE_RE, MD_LINK_RE, candidates_from, clean, expand_braces,
    looks_like_path, verify_map,
)

LAST_VERIFIED_RE = re.compile(r"Last verified:\*\*\s*(\d{4}-\d{2}-\d{2})")
DATED_ARTIFACT_RE = re.compile(r"^(?P<stem>.+)_(?P<date>\d{8})(?P<ext>\.[a-z]+)$")
DATE_HEADING_RE = re.compile(r"^###\s+(\d{4}-\d{2}-\d{2})\s*$")
ENTRY_RE = re.compile(r"^(\d+)\.\s+(.*)$")
# Artifact directories hold every historical run on purpose; listing all of them
# as "uncovered" is noise, so only the newest few are reported.
COVERAGE_SAMPLE = 8
# A directory only counts as "covered" once the map enumerates several files from
# it. Without this, citing `.venv/bin/python` once makes all of `.venv/bin` look
# like a coverage gap.
COVERAGE_MIN_CITATIONS = 3
EXCLUDED_DIR_PARTS = {".venv", "node_modules", "__pycache__", ".git", ".pytest_cache"}
# A block carrying this marker is cited on purpose — a superseded artifact kept
# as evidence, or an earlier report named so nobody quotes it by mistake.
# Scope is the whole markdown block (contiguous non-blank lines), not one line:
# prose wraps, and a pin that has to land on the exact line a path happens to sit
# on is a trap. One `<!-- pin -->` anywhere in the paragraph or table row covers it.
PIN_RE = re.compile(r"<!--\s*pin\s*-->")


def map_paths(map_path: Path) -> dict[str, dict]:
    """Every path-shaped token the map references → where, and whether pinned."""
    out: dict[str, dict] = {}
    lines = map_path.read_text(encoding="utf-8").splitlines()

    # Pins are block-scoped: find each block of contiguous non-blank lines and
    # mark every line in it if the marker appears anywhere inside.
    pinned_lines: set[int] = set()
    block: list[int] = []
    for i, line in enumerate(lines + [""], 1):
        if line.strip():
            block.append(i)
            continue
        if block and any(PIN_RE.search(lines[n - 1]) for n in block):
            pinned_lines.update(block)
        block = []

    for lineno, line in enumerate(lines, 1):
        pinned = lineno in pinned_lines
        for span in INLINE_CODE_RE.findall(line) + MD_LINK_RE.findall(line):
            for candidate in candidates_from(span):
                for expanded in expand_braces(clean(candidate)):
                    token = clean(expanded)
                    if not looks_like_path(token):
                        continue
                    rec = out.setdefault(token, {"lines": [], "pinned": False})
                    rec["lines"].append(lineno)
                    rec["pinned"] = rec["pinned"] or pinned
    return out


def last_verified(map_path: Path) -> str | None:
    m = LAST_VERIFIED_RE.search(map_path.read_text(encoding="utf-8"))
    return m.group(1) if m else None


def superseded_artifacts(paths: dict[str, dict]) -> list[dict]:
    """Map cites a dated artifact while a newer one of the same stem exists.

    Lines marked ``<!-- pin -->`` are skipped: an older artifact named as
    evidence, or an earlier report named so nobody quotes it, is not drift.
    """
    findings = []
    for token in sorted(paths):
        if "*" in token or "?" in token or paths[token]["pinned"]:
            continue
        p = REPO_ROOT / token
        m = DATED_ARTIFACT_RE.match(p.name)
        if not m or not p.parent.is_dir():
            continue
        stem, cited, ext = m["stem"], m["date"], m["ext"]
        siblings = []
        for sib in p.parent.glob(f"{stem}_*{ext}"):
            sm = DATED_ARTIFACT_RE.match(sib.name)
            if sm and sm["stem"] == stem:
                siblings.append(sm["date"])
        if not siblings:
            continue
        newest = max(siblings)
        if newest > cited:
            findings.append({
                "lines": paths[token]["lines"],
                "cited": token,
                "cited_date": cited,
                "newest": str((p.parent / f"{stem}_{newest}{ext}").relative_to(REPO_ROOT)),
                "newest_date": newest,
            })
    return findings


def coverage_gaps(paths: dict[str, dict], map_text: str) -> list[dict]:
    """Files sitting in a covered directory that the map never names.

    A directory counts as covered when the map names it outright, or enumerates
    at least COVERAGE_MIN_CITATIONS files from it.
    """
    explicit: set[Path] = set()
    cited_per_dir: dict[Path, int] = defaultdict(int)
    for token in paths:
        if "*" in token or "?" in token or token.startswith("/"):
            continue
        p = REPO_ROOT / token
        if any(part in EXCLUDED_DIR_PARTS for part in p.parts):
            continue
        if p.is_dir():
            explicit.add(p)
        elif p.parent.is_dir() and p.parent != REPO_ROOT:
            cited_per_dir[p.parent] += 1

    dirs = explicit | {d for d, n in cited_per_dir.items() if n >= COVERAGE_MIN_CITATIONS}

    gaps = []
    for d in sorted(dirs):
        missing = sorted(
            (f for f in d.iterdir() if f.is_file() and f.name not in map_text),
            key=lambda f: f.name,
            reverse=True,
        )
        if missing:
            gaps.append({
                "dir": str(d.relative_to(REPO_ROOT)),
                "count": len(missing),
                "sample": [f.name for f in missing[:COVERAGE_SAMPLE]],
            })
    return sorted(gaps, key=lambda g: -g["count"])


def entries_since(doc: Path, since: str, paths: set[str]) -> list[dict]:
    """Dated entries on or after `since`, ranked by how many map paths they mention.

    Same-day entries are **included**, not skipped. A map verified on the day it
    was written misses everything else logged that day otherwise — which is the
    common case, since a map is usually written during a working session and the
    session keeps going. They carry ``same_day`` so the reader knows some may
    already have been reconciled.
    """
    if not doc.exists():
        return []
    current_date: str | None = None
    entries: list[dict] = []
    buf: list[str] = []
    head: str | None = None

    def flush():
        nonlocal head, buf
        if head is None or current_date is None:
            return
        body = "\n".join(buf)
        hits = sorted({p for p in paths if p in body})
        entries.append({
            "date": current_date,
            "same_day": current_date == since,
            "title": re.sub(r"[*`]", "", head).strip()[:140],
            "path_hits": hits,
            "hit_count": len(hits),
        })
        head, buf = None, []

    for line in doc.read_text(encoding="utf-8").splitlines():
        dm = DATE_HEADING_RE.match(line)
        if dm:
            flush()
            current_date = dm.group(1)
            continue
        em = ENTRY_RE.match(line)
        if em and current_date:
            flush()
            head = em.group(2)
            buf = []
            continue
        if head is not None:
            buf.append(line)
    flush()

    return sorted(
        (e for e in entries if e["date"] >= since),
        key=lambda e: (e["date"], e["hit_count"]),
        reverse=True,
    )


def analyse(map_path: Path, since_override: str | None) -> dict:
    text = map_path.read_text(encoding="utf-8")
    paths = map_paths(map_path)
    verified = since_override or last_verified(map_path)

    age = None
    if verified:
        try:
            y, m, d = (int(x) for x in verified.split("-"))
            age = (date.today() - date(y, m, d)).days
        except ValueError:
            pass

    broken = [
        {"line": r.line, "raw": r.raw, "status": r.status, "detail": r.detail}
        for r in verify_map(map_path, no_external=False) if r.failed
    ]

    return {
        "map": str(map_path.relative_to(REPO_ROOT)),
        "last_verified": verified,
        "age_days": age,
    "path_count": len(paths),
        "broken_paths": broken,
        "superseded": superseded_artifacts(paths),
        "job_entries": entries_since(JOB_STATUS, verified, set(paths)) if verified else [],
        "migration_entries": entries_since(MIGRATION, verified, set(paths)) if verified else [],
        "coverage_gaps": coverage_gaps(paths, text),
    }


def render(report: dict) -> None:
    print(f"\n{'=' * 72}\n{report['map']}\n{'=' * 72}")
    lv, age = report["last_verified"], report["age_days"]
    print(f"Last verified: {lv or 'NOT DECLARED'}"
          + (f"  ({age}d ago)" if age is not None else "")
          + f"   ·  {report['path_count']} paths referenced")
    if age is not None and age >= 7:
        print("  ⚠  over a week old — freshness columns are the first thing to distrust")
    if not lv:
        print("  ⚠  no `**Last verified:** YYYY-MM-DD` line — add one; drift cannot be dated without it")

    if report["broken_paths"]:
        print(f"\n[1] BROKEN PATHS — {len(report['broken_paths'])} (fix before anything else)")
        for b in report["broken_paths"]:
            print(f"    L{b['line']:<4} {b['raw']}" + (f"  — {b['detail']}" if b["detail"] else ""))
    else:
        print("\n[1] Broken paths: none")

    if report["superseded"]:
        print(f"\n[2] SUPERSEDED ARTIFACTS — {len(report['superseded'])}")
        print("    The map cites a dated artifact that has a newer sibling on disk.")
        print("    A newer file is NOT automatically the better one — decide per row.")
        print("    Mark a deliberate citation with `<!-- pin -->` on its line to silence it.")
        for s in report["superseded"]:
            where = ",".join(f"L{n}" for n in s["lines"][:3])
            print(f"    {where}  {s['cited']}\n      → newer: {s['newest']}  ({s['cited_date']} → {s['newest_date']})")
    else:
        print("\n[2] Superseded artifacts: none")

    for key, label in (("job_entries", "JOB STATUS"), ("migration_entries", "DEV→PROD")):
        rows = report[key]
        if not rows:
            print(f"\n[3] {label} entries since last verified: none")
            continue
        touching = [r for r in rows if r["hit_count"]]
        same_day = sum(1 for r in rows if r.get("same_day"))
        print(f"\n[3] {label} — {len(rows)} entr(ies) on/since {report['last_verified']}, "
              f"{len(touching)} mention a path this map owns"
              + (f"; {same_day} are same-day and may already be reconciled" if same_day else ""))
        for r in rows[:20]:
            mark = "***" if r["hit_count"] else "   "
            tag = " [same-day]" if r.get("same_day") else ""
            print(f"  {mark} {r['date']}{tag}  {r['title']}")
            if r["hit_count"]:
                shown = ", ".join(r["path_hits"][:4])
                more = f" (+{r['hit_count'] - 4} more)" if r["hit_count"] > 4 else ""
                print(f"        touches: {shown}{more}")

    if report["coverage_gaps"]:
        total = sum(g["count"] for g in report["coverage_gaps"])
        print(f"\n[4] COVERAGE GAPS — {total} unmentioned file(s) across "
              f"{len(report['coverage_gaps'])} covered director(ies)")
        print("    Expected in artifact dirs (every historical run is kept). Scan for")
        print("    anything that looks like a NEW KIND of thing, not another dated run.")
        for g in report["coverage_gaps"]:
            print(f"    {g['dir']}  ({g['count']})")
            print(f"      newest: {', '.join(g['sample'])}")
    else:
        print("\n[4] Coverage gaps: none")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map", action="append", type=Path, help="one map (repeatable)")
    ap.add_argument("--since", help="override the map's Last verified date (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()

    maps = ([p if p.is_absolute() else REPO_ROOT / p for p in args.map]
            if args.map else sorted(p for p in MAP_DIR.glob("*.md") if p.name != "README.md"))
    if not maps:
        print(f"no asset maps under {MAP_DIR}", file=sys.stderr)
        return 2

    reports = [analyse(m, args.since) for m in maps if m.exists()]
    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        for r in reports:
            render(r)
        drift = sum(len(r["broken_paths"]) + len(r["superseded"]) for r in reports)
        print(f"\n{'=' * 72}")
        print(f"{len(reports)} map(s). {drift} item(s) needing a decision "
              f"(broken paths + superseded artifacts).")
        print("Next: reconcile with the user, edit the map, then re-run")
        print("  .venv/bin/python scripts/asset_map_verify.py")

    return 1 if any(r["broken_paths"] for r in reports) else 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Verify that every path referenced in an asset map still resolves.

Asset maps (``docs/memory/asset_map/*.md``) are hand-maintained, so they rot
silently — and a rotted map misleads faster than no map at all. This asserts
every path-shaped reference in them points at something that exists.

Usage::

    .venv/bin/python scripts/asset_map_verify.py            # all maps
    .venv/bin/python scripts/asset_map_verify.py --map docs/memory/asset_map/ssi.md
    .venv/bin/python scripts/asset_map_verify.py --json
    .venv/bin/python scripts/asset_map_verify.py --no-external

Exit status is 1 if any in-repo path is missing or any ``file:NN`` anchor points
past end of file. Paths outside the repo (the core repo, the Nuxt clone) are
reported as EXTERNAL-MISSING and do not fail the run unless ``--strict-external``
is given, because they are machine-specific.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
from dataclasses import dataclass, asdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MAP_DIR = REPO_ROOT / "docs" / "memory" / "asset_map"

# A candidate must either contain a directory separator or end in one of these.
PATH_EXTENSIONS = {
    ".md", ".py", ".json", ".csv", ".yaml", ".yml", ".sh", ".db", ".pdf",
    ".docx", ".pptx", ".zip", ".png", ".jpg", ".html", ".vue", ".ts", ".js",
    ".so", ".txt", ".jsonl", ".ipynb",
}

# Placeholders a map legitimately uses to describe a naming convention.
# NN and YYYYMMDD become globs so the convention itself is checked; anything
# in angle brackets is a template slot and is skipped.
PLACEHOLDER_GLOBS = (
    ("YYYYMMDD", "[0-9]" * 8),
    ("YYYY-MM-DD", "[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]"),
)
# ``NN_`` only means "two digits" at the start of a filename component —
# otherwise it would fire inside CNN_HY_FIXES and similar.
NN_COMPONENT_RE = re.compile(r"(?:(?<=^)|(?<=/))NN_")

# A numeric path component means the token is prose (a ratio, a version, a
# price), not a path: ``0.0766/pctile``.
NUMERIC_COMPONENT_RE = re.compile(r"^\d+(\.\d+)?$")

INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
BRACE_RE = re.compile(r"\{([^{}]*)\}")
ANCHOR_RE = re.compile(r":(\d+)$")

OK = "OK"
MISSING = "MISSING"
EXTERNAL_OK = "EXTERNAL-OK"
EXTERNAL_MISSING = "EXTERNAL-MISSING"
ANCHOR_PAST_EOF = "ANCHOR-PAST-EOF"


@dataclass
class Result:
    status: str
    raw: str
    resolved: str
    map_file: str
    line: int
    detail: str = ""

    @property
    def failed(self) -> bool:
        return self.status in (MISSING, ANCHOR_PAST_EOF)


def expand_braces(text: str) -> list[str]:
    """``a/{b,c}.py`` -> ``[a/b.py, a/c.py]``. Handles nesting left to right."""
    match = BRACE_RE.search(text)
    if not match:
        return [text]
    head, tail = text[: match.start()], text[match.end():]
    out: list[str] = []
    for option in match.group(1).split(","):
        out.extend(expand_braces(head + option.strip() + tail))
    return out


def looks_like_path(token: str) -> bool:
    if not token or token.startswith(("-", "#", "@", "$", "!")):
        return False
    if token.startswith(("http://", "https://", "mailto:")):
        return False
    if "<" in token or ">" in token:  # template slot, e.g. <feature>.md
        return False
    if "=" in token or "|" in token:
        return False
    if "..." in token:  # an elision, e.g. ``..._legacy_consolidated.csv``
        return False
    if " " in token and Path(token).suffix.lower() not in PATH_EXTENSIONS:
        # Prose that happens to contain a slash, e.g. "pctile 40.18 / 44.70".
        # A real path with a space still ends in a known extension.
        return False
    parts = [p for p in token.split("/") if p]
    if any(NUMERIC_COMPONENT_RE.match(p) for p in parts):
        return False
    if token.startswith("/"):
        # An absolute path only counts if its first component is a real
        # top-level directory — otherwise it is an API route like
        # ``/ssi/summary``, not a filesystem path.
        return bool(parts) and Path("/", parts[0]).is_dir()
    if "/" in token:
        return True
    return Path(token).suffix.lower() in PATH_EXTENSIONS


def clean(token: str) -> str:
    token = token.strip().strip("`")
    token = urllib.parse.unquote(token)
    token = token.split("#", 1)[0]  # drop #L912 style fragments
    # Trailing prose punctuation, but keep a trailing slash (directory marker).
    return token.rstrip(".,;:)" if not token.endswith("/") else ".,;:")


def candidates_from(span: str) -> list[str]:
    """A whole span first (paths may contain spaces), then its tokens."""
    span = span.strip()
    if not span:
        return []
    out = [span]
    if " " in span:
        out.extend(span.split())
    return out


def substitute_placeholders(path: str) -> str:
    for needle, replacement in PLACEHOLDER_GLOBS:
        path = path.replace(needle, replacement)
    return NN_COMPONENT_RE.sub("[0-9][0-9]_", path)


def resolve(raw: str, no_external: bool,
            map_dir: Path | None = None) -> tuple[str, str, str]:
    """Return (status, resolved_display, detail).

    Relative paths are tried against the repo root first, then against the
    directory holding the map — markdown links inside a map are written
    relative to the map itself.
    """
    anchor_match = ANCHOR_RE.search(raw)
    line_anchor = int(anchor_match.group(1)) if anchor_match else None
    path_text = raw[: anchor_match.start()] if anchor_match else raw

    path_text = os.path.expanduser(path_text)
    path_text = substitute_placeholders(path_text)

    is_absolute = path_text.startswith("/")
    if is_absolute:
        bases = [Path(path_text)]
    else:
        bases = [REPO_ROOT / path_text]
        if map_dir is not None:
            bases.append(map_dir / path_text)

    base = bases[0]
    external = is_absolute and not str(base).startswith(str(REPO_ROOT))

    if external and no_external:
        return EXTERNAL_OK, str(base), "skipped (--no-external)"

    if any(ch in path_text for ch in "*?["):
        for candidate_base in bases:
            root = Path(candidate_base.anchor) if is_absolute else candidate_base.parent
            matches = list(root.glob(candidate_base.name)) if is_absolute else \
                list(Path(candidate_base).parent.glob(Path(candidate_base).name))
            if matches:
                return (EXTERNAL_OK if external else OK, str(candidate_base),
                        f"{len(matches)} match(es)")
        return (EXTERNAL_MISSING if external else MISSING, str(base),
                "glob matched nothing")

    for candidate_base in bases:
        if candidate_base.exists():
            base = candidate_base
            break
    else:
        return (EXTERNAL_MISSING if external else MISSING, str(base), "")

    if line_anchor is not None and base.is_file():
        try:
            total = sum(1 for _ in base.open(encoding="utf-8", errors="replace"))
        except OSError as exc:  # unreadable is a real problem for a map
            return MISSING, str(base), f"unreadable: {exc}"
        if line_anchor > total:
            return (ANCHOR_PAST_EOF, str(base),
                    f"anchor :{line_anchor} but file has {total} lines")

    return (EXTERNAL_OK if external else OK, str(base), "")


def _display_path(map_path: Path) -> str:
    """Repo-relative when possible; absolute for a map passed from elsewhere."""
    try:
        return str(map_path.relative_to(REPO_ROOT))
    except ValueError:
        return str(map_path)


def verify_map(map_path: Path, no_external: bool) -> list[Result]:
    results: list[Result] = []
    seen: set[tuple[str, int]] = set()

    for lineno, line in enumerate(
        map_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        spans = INLINE_CODE_RE.findall(line) + MD_LINK_RE.findall(line)
        for span in spans:
            for candidate in candidates_from(span):
                for expanded in expand_braces(clean(candidate)):
                    token = clean(expanded)
                    if not looks_like_path(token):
                        continue
                    key = (token, lineno)
                    if key in seen:
                        continue
                    seen.add(key)
                    status, resolved, detail = resolve(
                        token, no_external, map_dir=map_path.parent)
                    # A span that resolves whole makes its own word-splits noise.
                    results.append(
                        Result(status, token, resolved,
                               _display_path(map_path), lineno, detail)
                    )
    return dedupe_split_noise(results)


def dedupe_split_noise(results: list[Result]) -> list[Result]:
    """Drop noise created by trying a span both whole and word-by-word.

    Two directions, both needed:

    * a *fragment* that fails while the whole span it came from resolved —
      the whole span is the real reference;
    * a *whole span* that fails because it is a shell command, while every
      path-like word inside it resolved — the command is not itself a path.
    """
    ok_by_line: dict[int, list[str]] = {}
    for r in results:
        if not r.failed:
            ok_by_line.setdefault(r.line, []).append(r.raw)

    kept: list[Result] = []
    for r in results:
        if not r.failed:
            kept.append(r)
            continue
        oks = ok_by_line.get(r.line, [])
        # Fragment of a span that resolved whole.
        if any(r.raw in whole and r.raw != whole for whole in oks):
            continue
        # Multi-word span whose every path-like word resolved on its own.
        words = r.raw.split()
        if len(words) > 1:
            path_words = [w for w in (clean(x) for x in words) if looks_like_path(w)]
            if path_words and all(w in oks for w in path_words):
                continue
        kept.append(r)
    return kept


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--map", action="append", type=Path,
                        help="verify one map file (repeatable); default is every "
                             "*.md under docs/memory/asset_map/")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--quiet", action="store_true", help="only print failures")
    parser.add_argument("--no-external", action="store_true",
                        help="skip absolute paths outside this repo")
    parser.add_argument("--strict-external", action="store_true",
                        help="treat a missing external path as a failure too")
    args = parser.parse_args()

    if args.map:
        maps = [p if p.is_absolute() else REPO_ROOT / p for p in args.map]
    else:
        maps = sorted(p for p in DEFAULT_MAP_DIR.glob("*.md")
                      if p.name != "README.md")
        maps += [DEFAULT_MAP_DIR / "README.md"] if (DEFAULT_MAP_DIR / "README.md").exists() else []

    missing_maps = [p for p in maps if not p.exists()]
    if missing_maps:
        for p in missing_maps:
            print(f"map not found: {p}", file=sys.stderr)
        return 2
    if not maps:
        print(f"no asset maps under {DEFAULT_MAP_DIR}", file=sys.stderr)
        return 2

    all_results: list[Result] = []
    for map_path in maps:
        all_results.extend(verify_map(map_path, args.no_external))

    failures = [r for r in all_results if r.failed]
    if args.strict_external:
        failures += [r for r in all_results if r.status == EXTERNAL_MISSING]

    if args.json:
        print(json.dumps({
            "checked": len(all_results),
            "failures": len(failures),
            "results": [asdict(r) for r in all_results],
        }, indent=2))
        return 1 if failures else 0

    by_map: dict[str, list[Result]] = {}
    for r in all_results:
        by_map.setdefault(r.map_file, []).append(r)

    for map_file, results in by_map.items():
        counts: dict[str, int] = {}
        for r in results:
            counts[r.status] = counts.get(r.status, 0) + 1
        summary = "  ".join(f"{k} {v}" for k, v in sorted(counts.items()))
        print(f"\n{map_file}: {len(results)} path references — {summary}")
        for r in results:
            if args.quiet and not r.failed and r.status != EXTERNAL_MISSING:
                continue
            if r.status in (OK, EXTERNAL_OK) and args.quiet:
                continue
            if r.status in (OK, EXTERNAL_OK) and not args.quiet:
                continue
            tail = f" — {r.detail}" if r.detail else ""
            print(f"  {r.status:<17} L{r.line:<4} {r.raw}{tail}")

    print(f"\n{len(all_results)} references checked, {len(failures)} failing.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

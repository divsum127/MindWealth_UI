"""Every path referenced in an asset map must still resolve.

Asset maps (``docs/memory/asset_map/*.md``) are hand-maintained indexes of where
a feature's files live. They rot silently as things move, and a rotted map
misleads faster than no map — so the paths are enforced here rather than trusted.

Paths outside this repo (the core MindWealth repo, the Nuxt clone) are reported
but do not fail: they are machine-specific.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
MAP_DIR = REPO_ROOT / "docs" / "memory" / "asset_map"

sys.path.insert(0, str(REPO_ROOT / "scripts"))

from asset_map_verify import EXTERNAL_MISSING, verify_map  # noqa: E402


def _map_files() -> list[Path]:
    return sorted(MAP_DIR.glob("*.md"))


def test_asset_map_dir_exists():
    assert MAP_DIR.is_dir(), f"asset map directory missing: {MAP_DIR}"
    assert _map_files(), f"no asset maps found under {MAP_DIR}"


@pytest.mark.parametrize(
    "map_path", _map_files(), ids=lambda p: p.name
)
def test_every_path_in_map_resolves(map_path: Path):
    results = verify_map(map_path, no_external=False)
    assert results, f"{map_path.name} contains no checkable path references"

    broken = [r for r in results if r.failed]
    if broken:
        lines = "\n".join(
            f"  L{r.line}: {r.raw}"
            + (f" — {r.detail}" if r.detail else "")
            + f"  [{r.status}]"
            for r in broken
        )
        pytest.fail(
            f"{len(broken)} broken path reference(s) in {map_path.name}:\n{lines}\n\n"
            "Fix the map (paths must be repo-root-relative, never bare filenames), "
            "then re-run: .venv/bin/python scripts/asset_map_verify.py"
        )


@pytest.mark.parametrize(
    "map_path", _map_files(), ids=lambda p: p.name
)
def test_external_paths_reported_not_enforced(map_path: Path):
    """External paths are allowed to be absent — this only records which are."""
    results = verify_map(map_path, no_external=False)
    missing_external = [r.raw for r in results if r.status == EXTERNAL_MISSING]
    # Not an assertion about correctness, just visibility in -v output.
    print(f"{map_path.name}: {len(missing_external)} external path(s) not present "
          f"on this machine: {missing_external}")

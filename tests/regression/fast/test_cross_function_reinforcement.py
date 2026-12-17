"""Fast-tier hook for the core cross-function reinforcement tests [25 Nov 2026].

Rohit: "exit should not reinforce a long". The logic lives in core
(/home/ubuntu/MindWealth/helper_functions/cross_function_reinforcement.py) and needs
core's venv, so this runs core's unit file there and fails if any test fails.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

CORE = Path("/home/ubuntu/MindWealth")


def test_core_cross_function_reinforcement_unit_tests():
    if not (CORE / "tests" / "test_cross_function_reinforcement.py").is_file():
        pytest.skip("core repo not on this machine")
    py = CORE / "venv" / "bin" / "python"
    r = subprocess.run(
        [str(py if py.exists() else "python3"), "-m", "pytest", "-q", "-p", "no:warnings", "-p", "no:cacheprovider", "-p", "no:dash",
         "tests/test_cross_function_reinforcement.py"],
        cwd=CORE, capture_output=True, text=True, timeout=300,
    )
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]

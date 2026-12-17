"""Pytest session setup — isolate tests from repo .env (API_KEY, rate limits)."""

from __future__ import annotations

import atexit
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import pytest

# Set before any test module imports api.main (load_dotenv uses override=False).
os.environ["API_KEY"] = ""
os.environ["RATE_LIMIT_ENABLED"] = "false"
# No yfinance/Tavily calls from prompt builders in unit tests (tests/test_live_price_check.py re-enables).
os.environ.setdefault("LIVE_PRICE_CHECK_ENABLED", "false")


def _throwaway_macro_stores() -> dict[str, str]:
    """Copies of runic.db and the intraday store for this run, so no test can write to the live ones.

    A copy, not an empty file: many macro tests read real history. Read-only + the backup API, so a
    running nightly is never blocked or half-copied.
    """
    root = Path(__file__).resolve().parents[1] / "macro_intelligence"
    tmp = Path(tempfile.mkdtemp(prefix="mw_tests_"))
    atexit.register(shutil.rmtree, tmp, ignore_errors=True)
    stores = {"MACRO_INTEL_DB": root / "data" / "runic.db", "MACRO_INTRADAY_DB": root / "output" / "intraday_scan.db"}
    out = {"MACRO_INTRADAY_STATE": str(tmp / "intraday_flash_state.json"),
           "MACRO_TIER_ALERT_STATE": str(tmp / "tier_alert_state.json"), "MINDWEALTH_SKIP_EMAIL": "1",
           "MACRO_STAGE_LOG": str(tmp / "nightly_stages.jsonl")}
    for env, live in stores.items():
        copy = tmp / live.name
        if live.exists():
            with closing(sqlite3.connect(f"file:{live}?mode=ro", uri=True)) as src, closing(sqlite3.connect(copy)) as dst:
                src.backup(dst)
        out[env] = str(copy)
    return out


# Set before any test imports the engine; .env never overrides a variable that is already set.
_MACRO_ENV = _throwaway_macro_stores()
os.environ.update(_MACRO_ENV)


@pytest.fixture(autouse=True)
def _isolate_api_test_environment() -> None:
    """Reset rate-limit counters each test; keep API_KEY empty unless a test overrides."""
    from tests.api_test_helpers import disable_rate_limits

    disable_rate_limits()
    # A test that pops one of these in its tearDown must not expose the live store to the next test.
    for key, value in _MACRO_ENV.items():
        os.environ.setdefault(key, value)
    yield


def pytest_configure(config) -> None:
    """Register the markers used by the SSI suites so -W error stays usable."""
    config.addinivalue_line(
        "markers",
        "e2e: end-to-end test that needs a running API; skips when none is reachable",
    )

#!/usr/bin/env python3
"""Validate the OpenAI API key stored beside this script in .env."""

from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    from openai import (
        APIConnectionError,
        APIStatusError,
        AuthenticationError,
        OpenAI,
        PermissionDeniedError,
        RateLimitError,
    )
except ImportError:
    print(
        "Missing packages. Run:\n"
        "  python3 -m pip install openai==2.3.0 python-dotenv==1.0.0",
        file=sys.stderr,
    )
    raise SystemExit(2)


ENV_FILE = Path(__file__).with_name(".env")


def main() -> int:
    if not ENV_FILE.exists():
        print(f"Missing {ENV_FILE}. Copy .env.example to .env first.", file=sys.stderr)
        return 2

    # The nearby file wins over any older key exported in the shell, ensuring
    # this script tests exactly the key the user pasted here.
    load_dotenv(ENV_FILE, override=True)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        print(f"No key found. Paste it after OPENAI_API_KEY= in {ENV_FILE}")
        return 2

    try:
        client = OpenAI(api_key=api_key, timeout=20.0)
        models = client.models.list()
    except AuthenticationError:
        print("FAILED: OpenAI rejected the key (invalid, revoked, or expired).")
        return 1
    except PermissionDeniedError:
        print("FAILED: The key authenticated, but its project lacks permission for this request.")
        return 1
    except RateLimitError:
        print("FAILED: The key reached a rate or quota limit. Check project billing and limits.")
        return 1
    except APIConnectionError as exc:
        print(f"FAILED: Could not connect to OpenAI: {exc}")
        return 1
    except APIStatusError as exc:
        print(f"FAILED: OpenAI returned HTTP {exc.status_code}: {exc}")
        return 1

    print(f"SUCCESS: The key authenticated. OpenAI returned {len(models.data)} accessible models.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

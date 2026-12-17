"""Shared helpers for the regression suite (tests/regression/).

Three tiers, see tests/regression/README.md:

* fast   — deterministic, no network, no LLM. Runs in the pre-commit hook.
* golden — reads the running dev API (no LLM calls). Seconds.
* live   — drives the real chatbot through the dev API (LLM calls, tokens).

The checks read the same files the platform serves: the Outstanding report in
``trade_store/US``, the daily OHLC in ``trade_store/stock_data``.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
TRADE_US = REPO / "trade_store" / "US"
STOCK_DATA = REPO / "trade_store" / "stock_data"
COMPOUND = "Symbol, Signal, Signal Date/Price[$]"
EXIT_COL = "Exit Signal Date/Price[$]"
MTM_COL = "Current Mark to Market and Holding Period"

FORBIDDEN_ANSWER_PATTERNS = (
    r"\bI (completely |totally )?(fabricated|made (it|this|that|them) up|invented|hallucinated)\b",
    r"\bfabricated (that|the|this) (entire )?analysis\b",
    r"Specified date duration",
    r"Could not determine required columns",
    r"2025-01-22",
    r"Signal Strength Indicator",
)


# ── local data ────────────────────────────────────────────────────────────


def latest_report(base: str = "outstanding_signal") -> Optional[Path]:
    files = sorted(TRADE_US.glob(f"*_{base}.csv"))
    return files[-1] if files else None


def load_outstanding() -> pd.DataFrame:
    path = latest_report()
    if path is None:
        return pd.DataFrame()
    return pd.read_csv(path, low_memory=False)


def open_rows(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or EXIT_COL not in df.columns:
        return df
    return df[df[EXIT_COL].astype(str).str.contains("No Exit", case=False, na=False)]


def side_counts(df: pd.DataFrame) -> Dict[str, int]:
    side = df[COMPOUND].astype(str).str.split(",").str[1].str.strip()
    return {"total": int(len(df)), "long": int((side == "Long").sum()), "short": int((side == "Short").sum())}


def price_history(symbol: str) -> Optional[pd.DataFrame]:
    for base in (STOCK_DATA, Path("/home/ubuntu/MindWealth/cache/US")):
        p = base / f"{symbol}.csv"
        if p.is_file():
            px = pd.read_csv(p, parse_dates=["Date"])
            px = px.drop_duplicates("Date", keep="last").set_index("Date").sort_index()
            return px
    return None


def is_trading_day(day: str) -> bool:
    px = price_history("SPY")
    if px is None:
        return pd.Timestamp(day).weekday() < 5
    return pd.Timestamp(day) in px.index


_ROW_RE = re.compile(r"(.+?), (Long|Short), (\d{4}-\d\d-\d\d) \(Price: ([\d.]+)\)")
_TODAY_RE = re.compile(r"(\d{4}-\d\d-\d\d) \(Price: ([\d.]+)\)")


def spot_check_rows(df: pd.DataFrame, n: int = 10, seed: int = 24) -> List[Dict[str, Any]]:
    """Check open report rows against raw OHLC; one dict of results per row."""
    rows = open_rows(df)
    if rows.empty:
        return []
    today_col = next(c for c in rows.columns if c.startswith("Today Trading Date"))
    out = []
    for _, r in rows.sample(min(n, len(rows)), random_state=seed).iterrows():
        m = _ROW_RE.match(str(r[COMPOUND]))
        t = _TODAY_RE.match(str(r[today_col]))
        if not m or not t:
            continue
        sym, side, sd, sp = m.group(1), m.group(2), m.group(3), float(m.group(4))
        td, tp = t.group(1), float(t.group(2))
        mm = re.match(r"(-?[\d.]+)%", str(r[MTM_COL]))
        res: Dict[str, Any] = {"row": f"{r['Function']} {sym} {side} {sd}"}
        if mm:
            mtm = float(mm.group(1))
            exp = (tp / sp - 1) * 100 if side == "Long" else (1 - tp / sp) * 100
            alt = (sp / tp - 1) * 100
            res["mtm"] = abs(exp - mtm) < 0.06 or (side == "Short" and abs(alt - mtm) < 0.06)
        px = price_history(sym)
        if px is not None:
            px = px[px.index <= td]
            if len(px):
                res["today_date"] = str(px.index[-1].date()) == td
                res["today_price"] = abs(float(px["Close"].iloc[-1]) - tp) / tp < 0.002
            if pd.Timestamp(sd) in px.index:
                res["signal_price"] = abs(float(px.loc[sd, "Close"]) - sp) / sp < 0.005
        out.append(res)
    return out


# ── dev API ───────────────────────────────────────────────────────────────


def api_base() -> str:
    return os.environ.get("REGRESSION_API_BASE", "http://127.0.0.1:8507").rstrip("/") + "/api/v1"


def api_key() -> str:
    """X-API-Key from the repo .env (tests/conftest.py blanks the env var)."""
    if os.environ.get("REGRESSION_API_KEY"):
        return os.environ["REGRESSION_API_KEY"]
    env = REPO / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            if line.startswith("API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def api_get(path: str, token: Optional[str] = None, timeout: int = 90) -> Any:
    return _call("GET", path, None, token, timeout)


def _call(method: str, path: str, body: Optional[dict], token: Optional[str], timeout: int) -> Any:
    for attempt in range(15):
        req = urllib.request.Request(
            api_base() + path,
            method=method,
            data=json.dumps(body).encode() if body is not None else None,
        )
        req.add_header("X-API-Key", api_key())
        req.add_header("Content-Type", "application/json")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 14:
                time.sleep(20)
                continue
            raise
    raise RuntimeError("unreachable")


def api_reachable() -> bool:
    try:
        api_get("/signals/counts", timeout=15)
        return True
    except Exception:  # noqa: BLE001
        return False


# ── live chatbot ──────────────────────────────────────────────────────────


def _env_value(key: str) -> str:
    env = REPO / ".env"
    if env.is_file():
        for line in env.read_text().splitlines():
            if line.startswith(f"{key}="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get(key, "")


def chat_token(email: str) -> str:
    """Short-lived JWT for a dev test user, signed with the dev API's secret."""
    import uuid
    from datetime import datetime, timedelta, timezone

    from jose import jwt

    secret = os.environ.get("REGRESSION_JWT_SECRET") or _env_value("JWT_SECRET") or "dev-only-change-in-production"
    now = datetime.now(timezone.utc)
    payload = {"sub": email.lower(), "name": "regression", "role": "user",
               "exp": now + timedelta(minutes=90), "iat": now, "jti": str(uuid.uuid4())}
    return jwt.encode(payload, secret, algorithm="HS256")


def ask(session_id: str, message: str, token: str, timeout_s: int = 420) -> Dict[str, Any]:
    job = _call("POST", f"/chatbot/sessions/{session_id}/messages", {"message": message}, token, 60)
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        j = _call("GET", f"/chatbot/jobs/{job['job_id']}", None, token, 60)
        if j.get("status") in ("completed", "failed", "error"):
            res = j.get("result") or {}
            meta = res.get("metadata") or {}
            return {
                "status": j.get("status"),
                "text": res.get("content") or res.get("response") or str(j.get("error") or ""),
                "meta": meta,
                "secs": round(time.time() - t0, 1),
            }
        time.sleep(5)
    return {"status": "timeout", "text": "", "meta": {}, "secs": timeout_s}


def new_session(token: str, title: str) -> str:
    return _call("POST", "/chatbot/sessions", {"title": title}, token, 60)["session_id"]


def forbidden_hits(text: str) -> List[str]:
    return [p for p in FORBIDDEN_ANSWER_PATTERNS if re.search(p, text or "", re.I)]


_DOLLAR_RE = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)")


def dollar_figures(text: str) -> List[float]:
    vals = []
    for m in _DOLLAR_RE.finditer(text or ""):
        try:
            vals.append(float(m.group(1).replace(",", "")))
        except ValueError:
            pass
    return vals


def numbers_in_rows(frames: Iterable[pd.DataFrame]) -> List[float]:
    """Every number in the rows, plus within-row differences.

    Differences against the row's today price cover the figures the fetcher
    derives at serve time (risk to stop = today - stop, reward = backtested
    exit - today). Only today-price differences are added, so the pool stays
    sparse enough for the check to mean something.
    """
    nums: List[float] = []
    for df in frames:
        if df is None or df.empty:
            continue
        today_cols = [i for i, c in enumerate(df.columns) if str(c).startswith("Today Trading Date")]
        for row in df.astype(str).values:
            row_nums: List[float] = []
            for v in row:
                for m in re.finditer(r"-?\d+(?:\.\d+)?", v):
                    try:
                        row_nums.append(abs(float(m.group(0))))
                    except ValueError:
                        pass
            nums.extend(row_nums)
            for i in today_cols:
                t = _TODAY_RE.match(row[i])
                if t:
                    today = float(t.group(2))
                    nums.extend(abs(today - x) for x in row_nums if x >= 1)
    return nums


def unmatched_prices(text: str, frames: Iterable[pd.DataFrame], tol: float = 0.003) -> Tuple[List[float], int]:
    """Dollar figures in an answer that appear in no fetched row (within tol)."""
    pool = sorted(set(round(x, 4) for x in numbers_in_rows(frames) if x > 0))
    import bisect

    figs = [f for f in dollar_figures(text) if f > 0]
    missing = []
    for f in figs:
        i = bisect.bisect_left(pool, f * (1 - tol))
        if i >= len(pool) or pool[i] > f * (1 + tol):
            missing.append(f)
    return missing, len(figs)

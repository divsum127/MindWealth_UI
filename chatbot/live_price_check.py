"""System price vs live market price, for open positions the chatbot quotes.

The incident (Rohit, WhatsApp 23 Nov 2026, 19:20 ET): the chatbot quoted META at
560 while the market had closed at 597.60 (after-hours ~601). The nightly sync
starts 17:00 ET and finished 22:15 ET that night, so until then every "Today"
price, MTM % and target/stop distance was still Friday 20 Nov's close.

This module fetches the latest market quote per ticker (yfinance, cached,
time-boxed), compares it with the system price on the row, and builds a prompt
block with both prices, their timestamps and — when the gap is material — MTM
and level distances recomputed on the market price. The model must quote these
numbers; it never produces a live price on its own.

Source order: yfinance (exchange data, used for math) → Tavily web answer
(display only, never used for MTM / stop / target math) → none (system price,
with a note).
"""

from __future__ import annotations

import logging
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)

ENABLED = os.getenv("LIVE_PRICE_CHECK_ENABLED", "true").lower() == "true"
MATERIAL_PCT = float(os.getenv("LIVE_PRICE_MATERIAL_PCT", "1.0"))
CACHE_TTL_SECS = int(os.getenv("LIVE_PRICE_CACHE_TTL_SECS", "600"))
PER_TICKER_TIMEOUT_SECS = float(os.getenv("LIVE_PRICE_TIMEOUT_SECS", "4"))
TOTAL_BUDGET_SECS = float(os.getenv("LIVE_PRICE_TOTAL_BUDGET_SECS", "6"))
MAX_TICKERS = int(os.getenv("LIVE_PRICE_MAX_TICKERS", "8"))
TAVILY_FALLBACK = os.getenv("LIVE_PRICE_TAVILY_FALLBACK", "true").lower() == "true"
# A web-parsed number outside this band of the system price is rejected as a misparse.
_TAVILY_SANITY_BAND = 0.30

COMPOUND_COL = "Symbol, Signal, Signal Date/Price[$]"
TODAY_COL = "Today Trading Date/Price[$], Today Price vs Signal"
_TODAY_CELL = re.compile(r"(\d{4}-\d{2}-\d{2})\s*\(Price:\s*(-?[\d.]+)\)", re.I)
_SIGNAL_CELL = re.compile(r"(\d{4}-\d{2}-\d{2})\s*\(Price:\s*(-?[\d.]+)\)", re.I)

try:
    from zoneinfo import ZoneInfo

    _ET = ZoneInfo("America/New_York")
except Exception:  # noqa: BLE001
    _ET = timezone.utc


@dataclass
class LiveQuote:
    symbol: str
    price: float
    bar_date: str            # trading date of the price (exchange local)
    kind: str                # "close" | "intraday"
    source: str              # "yfinance" | "tavily"
    fetched_at_et: str       # when we fetched, ET
    usable_for_math: bool = True
    extended_price: Optional[float] = None
    extended_label: str = ""  # e.g. "post-market 19:55 ET"
    note: str = ""


@dataclass
class TickerCheck:
    symbol: str
    system_price: Optional[float]
    system_date: Optional[str]
    quote: Optional[LiveQuote]
    status: str              # MATERIAL | NEWER_IN_LINE | IN_LINE | WEB_ONLY | UNAVAILABLE
    diff_pct: Optional[float] = None
    rows: List[Dict[str, Any]] = field(default_factory=list)
    skipped_after: int = 0   # tickers past MAX_TICKERS that were not checked

    def to_meta(self) -> Dict[str, Any]:
        q = self.quote
        return {
            "symbol": self.symbol,
            "status": self.status,
            "system_price": self.system_price,
            "system_date": self.system_date,
            "market_price": q.price if q else None,
            "market_date": q.bar_date if q else None,
            "market_kind": q.kind if q else None,
            "source": q.source if q else None,
            "fetched_at_et": q.fetched_at_et if q else None,
            "extended_price": q.extended_price if q else None,
            "diff_pct": None if self.diff_pct is None else round(self.diff_pct, 2),
            "recomputed": self.rows,
        }


# ---------------------------------------------------------------------------
# Quote fetch (cached, time-boxed)
# ---------------------------------------------------------------------------

_cache: Dict[str, Tuple[float, Optional[LiveQuote]]] = {}
_cache_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="live-px")


def _now_et_label() -> str:
    return datetime.now(_ET).strftime("%Y-%m-%d %H:%M ET")


def _fetch_yfinance(symbol: str) -> Optional[LiveQuote]:
    import yfinance as yf

    t = yf.Ticker(symbol)
    daily = t.history(period="5d", interval="1d", auto_adjust=False)
    if daily is None or daily.empty or "Close" not in daily:
        return None
    daily = daily.dropna(subset=["Close"])
    if daily.empty:
        return None
    last_ts = daily.index[-1]
    price = float(daily["Close"].iloc[-1])
    bar_date = pd.Timestamp(last_ts).strftime("%Y-%m-%d")
    kind = "close"
    meta = getattr(t, "history_metadata", None) or {}
    regular = ((meta.get("currentTradingPeriod") or {}).get("regular") or {})
    start, end = regular.get("start"), regular.get("end")
    now = time.time()
    if start and end and start <= now < end:
        kind = "intraday"

    quote = LiveQuote(
        symbol=symbol, price=price, bar_date=bar_date, kind=kind,
        source="yfinance", fetched_at_et=_now_et_label(),
    )
    # Extended-hours last trade (US names only report one); info only.
    if kind == "close" and end:
        try:
            intra = t.history(period="1d", interval="5m", prepost=True, auto_adjust=False)
            if intra is not None and not intra.empty:
                intra = intra.dropna(subset=["Close"])
                ts = pd.Timestamp(intra.index[-1])
                ts_epoch = ts.timestamp()
                if ts_epoch > end and ts.strftime("%Y-%m-%d") == bar_date:
                    ext = float(intra["Close"].iloc[-1])
                    if abs(ext - price) / price > 0.0005:
                        quote.extended_price = ext
                        quote.extended_label = (
                            "post-market " + ts.tz_convert(_ET).strftime("%H:%M ET")
                            if ts.tzinfo else "post-market"
                        )
        except Exception as exc:  # noqa: BLE001 - extended hours are optional
            logger.debug("live_price_check: extended-hours fetch failed for %s: %s", symbol, exc)
    return quote


def _yfinance_source(symbol: str, _system_price: Optional[float]) -> Optional[LiveQuote]:
    return _fetch_yfinance(symbol)


_PRICE_IN_TEXT = re.compile(r"\$?\s?(\d{1,6}(?:,\d{3})*(?:\.\d{1,4})?)")


def _fetch_tavily(symbol: str, system_price: Optional[float]) -> Optional[LiveQuote]:
    """Web answer fallback. Display only: a parsed snippet is never used for math."""
    if not TAVILY_FALLBACK or not system_price:
        return None
    from chatbot.config import ENABLE_WEB_SEARCH, TAVILY_API_KEY

    if not (ENABLE_WEB_SEARCH and TAVILY_API_KEY):
        return None
    from tavily import TavilyClient

    client = TavilyClient(api_key=TAVILY_API_KEY)
    resp = client.search(
        query=f"{symbol} stock price last close today",
        search_depth="basic", max_results=3, include_answer=True, days=3, topic="news",
    )
    answer = str(resp.get("answer") or "")
    for m in _PRICE_IN_TEXT.finditer(answer):
        try:
            val = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if abs(val - system_price) / system_price <= _TAVILY_SANITY_BAND:
            return LiveQuote(
                symbol=symbol, price=val, bar_date="", kind="web", source="tavily",
                fetched_at_et=_now_et_label(), usable_for_math=False,
                note="web-search answer, unverified; not used for MTM/stop/target math",
            )
    return None


def get_live_quote(
    symbol: str,
    system_price: Optional[float] = None,
    *,
    fetchers: Optional[List[Callable[..., Optional[LiveQuote]]]] = None,
) -> Optional[LiveQuote]:
    """Latest market quote for ``symbol`` or None. Cached ``CACHE_TTL_SECS``."""
    key = symbol.upper()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_TTL_SECS:
            return hit[1]
    quote: Optional[LiveQuote] = None
    for fetch in fetchers or [_yfinance_source, _fetch_tavily]:
        try:
            quote = fetch(symbol, system_price)
        except Exception as exc:  # noqa: BLE001 - every source is optional
            logger.warning("live_price_check: %s source failed for %s: %s",
                           getattr(fetch, "__name__", "source"), symbol, exc)
            quote = None
        if quote is not None:
            break
    with _cache_lock:
        _cache[key] = (time.time(), quote)
    return quote


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()


# ---------------------------------------------------------------------------
# Row parsing and recompute
# ---------------------------------------------------------------------------

def _parse_compound(compound: str) -> Tuple[str, Optional[str], Optional[str], Optional[float]]:
    parts = [p.strip() for p in str(compound or "").split(",")]
    sym = parts[0] if parts else ""
    direction = parts[1] if len(parts) > 1 and parts[1] in ("Long", "Short") else None
    m = _SIGNAL_CELL.search(str(compound or ""))
    return sym, direction, (m.group(1) if m else None), (float(m.group(2)) if m else None)


def _parse_today(cell: Any) -> Tuple[Optional[str], Optional[float]]:
    m = _TODAY_CELL.search(str(cell or ""))
    if not m:
        return None, None
    try:
        return m.group(1), float(m.group(2))
    except ValueError:
        return m.group(1), None


def _signed_mtm(price: float, entry: float, direction: Optional[str]) -> Optional[float]:
    if not entry or entry <= 0:
        return None
    pct = (price - entry) / entry * 100.0
    return -pct if direction == "Short" else pct


def _fmt(v: float) -> str:
    return f"{v:,.0f}" if abs(v) >= 10000 else f"{v:,.2f}"


def _row_recompute(rec: Dict[str, Any], market: float) -> Dict[str, Any]:
    from chatbot.signal_level_validator import (
        LADDER_SLOT_LABELS, STOP_COLUMN, STOP_SLOT_LABELS, TARGET_COLUMN, _parse_ladder,
    )

    _sym, direction, sig_date, entry = _parse_compound(rec.get(COMPOUND_COL, ""))
    _d, sys_px = _parse_today(rec.get(TODAY_COL))
    out: Dict[str, Any] = {"signal": f"{direction or '?'} {sig_date or '?'} @ {_fmt(entry) if entry else '?'}"}
    if entry:
        live_mtm = _signed_mtm(market, entry, direction)
        sys_mtm = _signed_mtm(sys_px, entry, direction) if sys_px else None
        out["mtm_market_pct"] = None if live_mtm is None else round(live_mtm, 2)
        out["mtm_system_pct"] = None if sys_mtm is None else round(sys_mtm, 2)
    levels: List[str] = []
    for kind, col, labels in (("Target", TARGET_COLUMN, LADDER_SLOT_LABELS),
                              ("Stop", STOP_COLUMN, STOP_SLOT_LABELS)):
        slots = _parse_ladder(rec.get(col, ""), labels)
        for label in labels:
            lvl = slots.get(label)
            if lvl is None:
                continue
            levels.append(f"{kind} {label} {_fmt(lvl)}: {(lvl - market) / market * 100:+.2f}% vs market")
    # The column selector often keeps only the nearest-stop fields, not the ladders.
    near = pd.to_numeric(rec.get("nearest_support_stop"), errors="coerce")
    if pd.notna(near) and near > 0:
        kind = str(rec.get("nearest_support_stop_type") or "").strip() or "level"
        levels.append(f"Nearest stop {_fmt(float(near))} ({kind}): {(near - market) / market * 100:+.2f}% vs market")
    out["levels"] = levels
    return out


def _system_from_stock_data(symbol: str) -> Tuple[Optional[str], Optional[float]]:
    """(date, price) of the synced daily file's last bar — what the Today column holds.

    Used when the column selector dropped the Today column from the fetched rows.
    """
    try:
        from chatbot.config import STOCK_DATA_DIR
        from src.utils.mtm_pricing import get_latest_price_from_stock_data

        price, day = get_latest_price_from_stock_data(symbol, STOCK_DATA_DIR)
        return day, price
    except Exception:  # noqa: BLE001
        return None, None


def _status(system_price: Optional[float], system_date: Optional[str],
            q: Optional[LiveQuote]) -> Tuple[str, Optional[float]]:
    if q is None:
        return "UNAVAILABLE", None
    diff = ((q.price - system_price) / system_price * 100.0) if system_price else None
    if not q.usable_for_math:
        return "WEB_ONLY", diff
    if diff is not None and abs(diff) >= MATERIAL_PCT:
        return "MATERIAL", diff
    if system_date and q.bar_date and q.bar_date > system_date:
        return "NEWER_IN_LINE", diff
    return "IN_LINE", diff


def run_checks(
    entry_df: Optional[pd.DataFrame],
    *,
    assets: Optional[List[str]] = None,
    quote_fn: Callable[[str, Optional[float]], Optional[LiveQuote]] = get_live_quote,
) -> List[TickerCheck]:
    """Live check for every open ticker in ``entry_df`` plus the asked ``assets``.

    An asked ticker with no fetched entry row still gets a price check (system
    price from the synced daily file), so "what is META trading at?" is covered.
    Capped at ``MAX_TICKERS``.
    """
    if not ENABLED:
        return []
    by_sym: Dict[str, List[Dict[str, Any]]] = {}
    if entry_df is not None and not entry_df.empty and COMPOUND_COL in entry_df:
        for rec in entry_df.to_dict("records"):
            sym = _parse_compound(rec.get(COMPOUND_COL, ""))[0]
            if sym:
                by_sym.setdefault(sym, []).append(rec)
    for a in assets or []:
        a = str(a or "").strip().upper()
        if a and a not in by_sym:
            by_sym[a] = []
    if not by_sym:
        return []
    symbols = list(by_sym)[:MAX_TICKERS]
    skipped = len(by_sym) - len(symbols)
    sys_info: Dict[str, Tuple[Optional[str], Optional[float]]] = {}
    for sym in symbols:
        dated = [_parse_today(r.get(TODAY_COL)) for r in by_sym[sym]]
        dated = [d for d in dated if d[1] is not None]
        sys_info[sym] = max(dated, key=lambda d: d[0] or "") if dated else _system_from_stock_data(sym)

    futures = {sym: _pool.submit(quote_fn, sym, sys_info[sym][1]) for sym in symbols}
    wait(list(futures.values()), timeout=TOTAL_BUDGET_SECS)
    checks: List[TickerCheck] = []
    for sym in symbols:
        fut = futures[sym]
        q: Optional[LiveQuote] = None
        if fut.done():
            try:
                q = fut.result(timeout=0)
            except Exception as exc:  # noqa: BLE001
                logger.warning("live_price_check: %s quote failed: %s", sym, exc)
        else:
            logger.warning("live_price_check: %s quote timed out (%.1fs budget)", sym, TOTAL_BUDGET_SECS)
        sys_date, sys_px = sys_info[sym]
        status, diff = _status(sys_px, sys_date, q)
        chk = TickerCheck(sym, sys_px, sys_date, q, status, diff)
        if status == "MATERIAL" and q is not None:
            chk.rows = [_row_recompute(r, q.price) for r in by_sym[sym]]
        checks.append(chk)
    if checks and skipped > 0:
        checks[-1].skipped_after = skipped
    return checks


# ---------------------------------------------------------------------------
# Prompt block
# ---------------------------------------------------------------------------

def _quote_label(q: LiveQuote) -> str:
    if q.source == "tavily":
        return f"{_fmt(q.price)} (web search answer, checked {q.fetched_at_et}; unverified)"
    when = f"{q.bar_date} close" if q.kind == "close" else f"intraday {q.bar_date}"
    return f"{_fmt(q.price)} ({when}, yfinance, checked {q.fetched_at_et})"


def format_section(checks: List[TickerCheck]) -> str:
    if not checks:
        return ""
    lines = [
        "=== LIVE PRICE CHECK (system price vs market price; tool result) ===",
        "System price = the row's Today price from the last nightly sync. Market price = "
        "fetched now by the live-price tool. Quote both numbers and timestamps exactly as "
        "written here; never state any other live or market price.",
    ]
    for c in checks:
        sys_lbl = (f"{_fmt(c.system_price)} ({c.system_date} close, nightly sync)"
                   if c.system_price is not None else "n/a")
        diff = f" · gap {c.diff_pct:+.2f}%" if c.diff_pct is not None else ""
        if c.quote is None:
            lines.append(f"- {c.symbol}: System {sys_lbl} · Market: live check unavailable → UNAVAILABLE")
            continue
        lines.append(f"- {c.symbol}: System {sys_lbl} · Market {_quote_label(c.quote)}{diff} → {c.status}")
        if c.quote.extended_price is not None:
            lines.append(f"  Extended hours: {_fmt(c.quote.extended_price)} ({c.quote.extended_label}); "
                         "info only, MTM uses the regular-session price above")
        for r in c.rows:
            mtm = ""
            if r.get("mtm_market_pct") is not None:
                mtm = f" MTM on market {r['mtm_market_pct']:+.2f}%"
                if r.get("mtm_system_pct") is not None:
                    mtm += f" (system {r['mtm_system_pct']:+.2f}%)"
            lines.append(f"  Row {r['signal']}:{mtm}")
            lines.extend(f"    {lvl}" for lvl in r.get("levels", []))
    skipped = sum(c.skipped_after for c in checks)
    if skipped:
        lines.append(f"- {skipped} more ticker(s) not checked (limit {MAX_TICKERS}); for those use the "
                     "system price and label it with its date.")
    lines += [
        "Rules:",
        f"- MATERIAL (gap >= {MATERIAL_PCT:g}%): state both prices with their labels and dates, e.g. "
        "\"System price 560.84 (2026-11-20 close) · Market 597.60 (2026-11-23 close, yfinance)\". "
        "Use the MARKET price for MTM, stop distance and target %: quote the recomputed figures "
        "above, which override the row's Current Mark to Market column and the precomputed "
        "distances vs today. Say the system price refreshes after the nightly sync.",
        "- NEWER_IN_LINE / IN_LINE: market confirms the system price; use the system values. "
        "You may say the price was checked against the market.",
        "- WEB_ONLY: a web-search figure, unverified. Mention it as such; keep all math on the "
        "system price.",
        "- Cite these prices as \"MindWealth live price check (yfinance)\", never as a web [Source n].",
        "- When the market price flips a position's sign (profit <-> loss), describe it by the "
        "market MTM, not the system one.",
        "- UNAVAILABLE: use the system price and say \"live price check unavailable; system price as "
        "of <date>\".",
    ]
    return "\n".join(lines) + "\n"


def build_live_price_section(
    entry_df: Optional[pd.DataFrame], assets: Optional[List[str]] = None,
) -> Tuple[str, List[Dict[str, Any]]]:
    """(prompt block, metadata list). Never raises; an empty block on any failure."""
    try:
        t0 = time.perf_counter()
        checks = run_checks(entry_df, assets=assets)
        if checks:
            logger.info("live_price_check: %d ticker(s) in %.2fs: %s", len(checks),
                        time.perf_counter() - t0,
                        ", ".join(f"{c.symbol}={c.status}" for c in checks))
        return format_section(checks), [c.to_meta() for c in checks]
    except Exception as exc:  # noqa: BLE001 - never break an answer over the live check
        logger.warning("live_price_check: skipped: %s", exc)
        return "", []

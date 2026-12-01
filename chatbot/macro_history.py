"""History lookups for the Runic macro variables (VXTS, CAPE, VIX, HY, ...).

Rohit (27 Nov 2026) asked the chatbot for the lowest VXTS this week and the
CAPE history and it could not answer: SOURCE D only carried the latest nightly
reading, so the model saw one VXTS number (then an intraday 0.9492) and the
stale 30 Oct CAPE 40.13, and nothing else.

This module parses the question (which variables, which dates or window), reads
the engine's own daily readings from ``runic.db`` and, for the two Yahoo-priced
volatility variables, the exchange closes by session date plus intraday
low/high from 5-minute bars. When the US cash session is open it adds the live
intraday value beside the last settled close, labelled as intraday.

Two date conventions exist and are stated in the block, never blended:

* ``runic.db daily_readings.date`` is the nightly RUN date. The value is the
  latest settled observation available to that run (Yahoo variables usually
  lag one session; CAPE/HY/NFCI carry ``source_date`` in meta_json). Older rows
  (before the 27 Nov unfinished-bar fix) can hold an intraday print.
* The exchange section is keyed by the real trading session date.

Everything degrades to "not available" text, never to an invented number.
"""

from __future__ import annotations

import calendar
import json
import logging
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

try:
    from zoneinfo import ZoneInfo

    _ET = ZoneInfo("America/New_York")
except Exception:  # noqa: BLE001
    from datetime import timezone as _tz

    _ET = _tz.utc

YAHOO_BUDGET_SECS = 8.0
YAHOO_CACHE_TTL_SECS = 300
MAX_LISTED_ROWS = 25
INTRADAY_MAX_DAYS = 58  # yfinance keeps ~60 days of 5-minute bars

# ---------------------------------------------------------------------------
# Variables
# ---------------------------------------------------------------------------

VAR_LABELS: Dict[str, str] = {
    "VXTS": "VIX term structure (VIX3M / VIX; >1 contango = calm, <1 backwardation = near-term stress)",
    "VIX": "VIX level",
    "CAPE": "CAPE / Shiller P/E",
    "HY": "HY credit spread OAS (%)",
    "NFCI": "Chicago Fed NFCI financial conditions",
    "WALCL": "Fed balance sheet (WALCL) month-on-month change",
    "CNH": "USD/CNH 4-week change (%)",
    "WTI": "WTI oil 4-week change (%)",
    "CFTC": "CFTC net speculative (fast money) positioning",
    "CURVE": "10Y-2Y yield curve",
    "CPI": "CPI surprise",
    "GSR": "Gold/Silver ratio 4-week change (%)",
}

# Order matters: VXTS phrases are checked before the bare VIX word.
_VAR_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("VXTS", re.compile(r"\bvxts\b|\bvix\s*term\s*structure\b|\bterm\s*structure\b|\bvix\s*3m\b|\bvix3m\b"
                        r"|\bvix\s*ratio\b|\bcontango\b|\bbackwardation\b", re.I)),
    ("VIX", re.compile(r"\bvix\b(?!\s*(term|3m|ratio))(?!3m)", re.I)),
    ("CAPE", re.compile(r"\bcape\b|\bshiller\b", re.I)),
    ("HY", re.compile(r"\bhy\s*(spread|oas|credit)?s?\b|\bhigh[- ]yield\s*(spread|oas)?\b|\bcredit\s+spreads?\b"
                      r"|\bjunk\s+spreads?\b", re.I)),
    ("NFCI", re.compile(r"\bnfci\b|\bfinancial\s+conditions\b", re.I)),
    ("WALCL", re.compile(r"\bwalcl\b|\bfed\s+balance\s+sheet\b", re.I)),
    ("CNH", re.compile(r"\bcnh\b|\busd\s*/?\s*cnh\b|\byuan\b", re.I)),
    ("WTI", re.compile(r"\bwti\b|\bcrude\b|\boil\b", re.I)),
    ("CFTC", re.compile(r"\bcftc\b|\bfast\s+money\b|\bnet\s+spec", re.I)),
    ("CURVE", re.compile(r"\byield\s+curve\b|\b10y\s*-\s*2y\b|\b2s\s*10s\b|\b10s\s*2s\b", re.I)),
    ("CPI", re.compile(r"\bcpi\b", re.I)),
    ("GSR", re.compile(r"\bgsr\b|\bgold\s*(/|to|-)?\s*silver\b", re.I)),
]
_ALL_VARS_RE = re.compile(
    r"\b(all|every|each)\s+(the\s+)?(runic\s+|macro\s+)?(variables?|vars|indicators|inputs)\b", re.I
)
YAHOO_VARS = ("VXTS", "VIX")


def detect_variables(text: Optional[str]) -> List[str]:
    if not text:
        return []
    if _ALL_VARS_RE.search(text):
        return list(VAR_LABELS)
    found: List[str] = []
    for vid, rx in _VAR_PATTERNS:
        if rx.search(text) and vid not in found:
            found.append(vid)
    # "VIX3M / VIX" names the ratio, not the VIX level.
    if "VXTS" in found and "VIX" in found and re.search(r"vix\s*3m\s*(/|over|÷|divided\s+by)\s*vix\b", text, re.I) \
            and len(re.findall(r"\bvix\b", text, re.I)) == 1:
        found.remove("VIX")
    return found


# ---------------------------------------------------------------------------
# Window / date parsing
# ---------------------------------------------------------------------------

_MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
_MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
_MONTHS["sept"] = 9
_MON_RX = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
_DMY = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MON_RX}\.?(?:,?\s+(\d{{4}}))?\b", re.I)
_MDY = re.compile(rf"\b{_MON_RX}\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?\b", re.I)
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_MONTH_ONLY = re.compile(rf"\b(?:in|during|for|of|month\s+of)\s+{_MON_RX}\b(?:\s+(\d{{4}}))?", re.I)
_ROLLING = re.compile(r"\b(?:past|last|previous|trailing)\s+(\d{1,3})\s*(day|session|trading\s+day|week|month|year)s?\b", re.I)

_HISTORY_WORDS = re.compile(
    r"\b(current|currently|latest|today|reading|value|level|past|last|previous|trailing|lowest|highest|low|high|min(imum)?|max(imum)?|average|avg|mean|range|history|historical|"
    r"trend|series|daily|each\s+day|every\s+day|day\s+by\s+day|over\s+the|since|between|from|"
    r"this\s+week|last\s+week|past\s+week|this\s+month|last\s+month|past\s+month|ytd|year\s+to\s+date|"
    r"this\s+year|last\s+year|yesterday|was|were|ago|record|all[- ]time|ever|peak|trough|bottom|top|"
    r"changed?|moved?|compare|vs|versus|close[sd]?|closing|intraday|live|right\s+now|now)\b",
    re.I,
)
_LIVE_WORDS = re.compile(
    r"\b(now|right\s+now|currently|live|intraday|intra[- ]day|real[- ]time|at\s+the\s+moment|today'?s\s+(low|high)|so\s+far\s+today)\b",
    re.I,
)
_INTRADAY_WORDS = re.compile(r"\b(intraday|intra[- ]day|5[- ]?min|minute)\b", re.I)


@dataclass
class HistoryRequest:
    variables: List[str]
    start: date
    end: date
    label: str
    dates: List[date] = field(default_factory=list)  # specific days asked about
    wants_live: bool = False
    wants_intraday: bool = False
    full_history: bool = False


def _prev_weekday(d: date) -> date:
    d -= timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def _resolve_year(day: int, month: int, year: Optional[str], today: date) -> Optional[date]:
    try:
        if year:
            return date(int(year), month, day)
        cand = date(today.year, month, day)
        return cand if cand <= today else date(today.year - 1, month, day)
    except ValueError:
        return None


def _explicit_dates(text: str, today: date) -> List[date]:
    out: List[Tuple[int, date]] = []
    for m in _ISO.finditer(text):
        try:
            out.append((m.start(), date(int(m.group(1)), int(m.group(2)), int(m.group(3)))))
        except ValueError:
            pass
    for m in _DMY.finditer(text):
        d = _resolve_year(int(m.group(1)), _MONTHS[m.group(2).lower()[:3]], m.group(3), today)
        if d:
            out.append((m.start(), d))
    for m in _MDY.finditer(text):
        d = _resolve_year(int(m.group(2)), _MONTHS[m.group(1).lower()[:3]], m.group(3), today)
        if d and all(abs(p - m.start()) > 2 for p, _ in out):
            out.append((m.start(), d))
    seen, dates = set(), []
    for _, d in sorted(out):
        if d not in seen:
            seen.add(d)
            dates.append(d)
    return dates


def _shift_months(d: date, months: int) -> date:
    y, m = d.year, d.month - months
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def parse_window(text: str, today: date) -> Tuple[date, date, str, List[date], bool]:
    """(start, end, label, specific_dates, full_history) for the question."""
    t = text.lower()
    monday = today - timedelta(days=today.weekday())
    dates = _explicit_dates(text, today)

    if re.search(r"\b(all[- ]time|ever|on\s+record|record\s+(low|high)|full\s+history|since\s+inception)\b", t):
        return date(1990, 1, 1), today, "full stored history", [], True
    if len(dates) >= 2 and re.search(r"\b(between|from|to|and|through|till|until)\b", t):
        a, b = sorted(dates[:2])
        return a, b, f"{a.isoformat()} to {b.isoformat()}", [], False
    if dates and re.search(r"\bsince\b", t):
        return dates[0], today, f"since {dates[0].isoformat()}", [], False
    if dates:
        return min(dates), max(dates), "specific date(s)", dates, False

    m = _ROLLING.search(t)
    if m:
        n, unit = int(m.group(1)), m.group(2).lower()
        if unit.startswith(("day", "session", "trading")):
            start = today - timedelta(days=int(n * 7 / 5) + 1 if unit != "day" else n)
        elif unit.startswith("week"):
            start = today - timedelta(weeks=n)
        elif unit.startswith("month"):
            start = _shift_months(today, n)
        else:
            start = date(today.year - n, today.month, min(today.day, 28))
        return start, today, f"past {n} {unit}{'s' if n > 1 else ''} (rolling)", [], False
    if re.search(r"\bthis\s+week\b|\bweek\s+so\s+far\b|\bwtd\b", t):
        return monday, today, "this week (Monday to today)", [], False
    if re.search(r"\b(last|previous|prior)\s+week\b", t):
        s = monday - timedelta(days=7)
        return s, s + timedelta(days=6), "last week (previous Monday to Sunday)", [], False
    if re.search(r"\bpast\s+week\b", t):
        return today - timedelta(days=7), today, "past 7 days (rolling)", [], False
    if re.search(r"\bthis\s+month\b|\bmtd\b|\bmonth\s+to\s+date\b", t):
        return today.replace(day=1), today, "this month (1st to today)", [], False
    if re.search(r"\b(last|past|previous)\s+month\b", t):
        return _shift_months(today, 1), today, "past month (rolling 1 month)", [], False
    if re.search(r"\b(this\s+year|ytd|year\s+to\s+date)\b", t):
        return date(today.year, 1, 1), today, "year to date", [], False
    if re.search(r"\b(last|past)\s+year\b", t):
        return date(today.year - 1, today.month, min(today.day, 28)), today, "past year (rolling)", [], False
    m = _MONTH_ONLY.search(text)
    if m:
        mon = _MONTHS[m.group(1).lower()[:3]]
        yr = int(m.group(2)) if m.group(2) else (today.year if mon <= today.month else today.year - 1)
        last = calendar.monthrange(yr, mon)[1]
        return date(yr, mon, 1), min(date(yr, mon, last), today), f"{calendar.month_name[mon]} {yr}", [], False
    if re.search(r"\byesterday\b", t):
        y = _prev_weekday(today)
        return y, y, "yesterday (previous weekday)", [y], False
    m = re.search(r"\b(\d{1,2})\s+(day|week)s?\s+ago\b", t)
    if m:
        d = today - (timedelta(days=int(m.group(1))) if m.group(2) == "day" else timedelta(weeks=int(m.group(1))))
        return d, d, f"{m.group(0)}", [d], False
    if re.search(r"\btoday\b", t):
        return today, today, "today", [today], False
    return today - timedelta(days=14), today, "last 2 weeks (default window, no window named)", [], False


def parse_history_request(text: Optional[str], now_et: Optional[datetime] = None) -> Optional[HistoryRequest]:
    """None unless the question names a Runic variable AND asks about history or live/intraday."""
    if not text or not str(text).strip():
        return None
    variables = detect_variables(text)
    if not variables:
        return None
    has_window_words = bool(_HISTORY_WORDS.search(text) or _explicit_dates(text, date.today()))
    if not has_window_words:
        return None
    today = (now_et or datetime.now(_ET)).date()
    start, end, label, dates, full = parse_window(text, today)
    return HistoryRequest(
        variables=variables,
        start=start,
        end=end,
        label=label,
        dates=dates,
        wants_live=bool(_LIVE_WORDS.search(text)) or end >= today,
        wants_intraday=bool(_INTRADAY_WORDS.search(text)) or bool(re.search(r"\b(low|high)\b", text, re.I)),
        full_history=full,
    )


_SIGNAL_WORDS = re.compile(
    r"\b(signals?|positions?|entry|entries|exits?|buy|sell|trades?|stop[- ]?loss|stops?|targets?|mtm|"
    r"portfolio|holdings?|conviction|combo|regime|ssi|sizing|outstanding)\b",
    re.I,
)


def is_macro_history_only(text: Optional[str]) -> bool:
    """A history/value ask on Runic variables with no signal, portfolio or regime wording."""
    if not text or _SIGNAL_WORDS.search(text):
        return False
    return parse_history_request(text) is not None


# ---------------------------------------------------------------------------
# Engine readings (runic.db)
# ---------------------------------------------------------------------------

def _db_path() -> str:
    from src.macro_intelligence.config import db_path

    return str(db_path())


def fetch_engine_readings(var_id: str, start: date, end: date, db: Optional[str] = None) -> List[Dict[str, Any]]:
    uri = f"file:{db or _db_path()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        rows = conn.execute(
            "SELECT date, raw_value, unconditional_pctile, regime_pctile, signal_tier, direction, meta_json "
            "FROM daily_readings WHERE var_id=? AND date>=? AND date<=? ORDER BY date",
            (var_id, start.isoformat(), end.isoformat()),
        ).fetchall()
    finally:
        conn.close()
    out = []
    for d, raw, up, rp, tier, direction, meta_json in rows:
        try:
            meta = json.loads(meta_json) if meta_json else {}
        except Exception:  # noqa: BLE001
            meta = {}
        out.append({
            "date": d, "value": raw, "pctile": up, "regime_pctile": rp,
            "tier": tier, "direction": direction or "",
            "source_date": meta.get("source_date") if isinstance(meta, dict) else None,
        })
    return out


def fetch_engine_reading_on_or_before(var_id: str, day: date, db: Optional[str] = None) -> Optional[Dict[str, Any]]:
    rows = fetch_engine_readings(var_id, day - timedelta(days=10), day, db=db)
    return rows[-1] if rows else None


def _pctile_label(var_id: str) -> str:
    try:
        from src.macro_intelligence.config import load_config

        for v in load_config().get("variables", []):
            if isinstance(v, dict) and v.get("id") == var_id:
                if v.get("pctile_window") == "rolling_3y":
                    return "3y percentile"
                start = str(v.get("pctile_start") or "")[:4]
                return f"full-history percentile since {start}" if start else "full-history percentile"
    except Exception:  # noqa: BLE001
        pass
    return "percentile"


# ---------------------------------------------------------------------------
# Exchange data (Yahoo) for VIX / VXTS
# ---------------------------------------------------------------------------

_yh_cache: Dict[Tuple[str, str, str], Tuple[float, Any]] = {}
_yh_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="macro-hist")


def _yahoo_history(symbol: str, period: str, interval: str):
    key = (symbol, period, interval)
    with _yh_lock:
        hit = _yh_cache.get(key)
        if hit and time.time() - hit[0] < YAHOO_CACHE_TTL_SECS:
            return hit[1]
    import yfinance as yf

    df = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=False)
    if df is not None and not df.empty:
        df = df.dropna(subset=["Close"])
        df.index = df.index.tz_convert(_ET) if df.index.tz is not None else df.index.tz_localize(_ET)
    with _yh_lock:
        _yh_cache[key] = (time.time(), df)
    return df


def clear_cache() -> None:
    with _yh_lock:
        _yh_cache.clear()


def _period_for(start: date, today: date) -> str:
    days = (today - start).days + 10
    if days <= 30:
        return "1mo"
    if days <= 90:
        return "3mo"
    if days <= 365:
        return "1y"
    if days <= 365 * 5:
        return "5y"
    return "max"


@dataclass
class SessionRow:
    day: str
    close: float
    low: Optional[float] = None
    high: Optional[float] = None
    low_time: str = ""
    high_time: str = ""
    intraday_source: str = ""  # "daily OHLC" | "5-min bars" | ""


@dataclass
class ExchangeData:
    var_id: str
    sessions: List[SessionRow]
    session_open: bool
    live_value: Optional[float] = None
    live_time: str = ""
    today_low: Optional[float] = None
    today_high: Optional[float] = None
    last_close: Optional[SessionRow] = None
    intraday_note: str = ""
    error: str = ""


def _fetch_exchange(var_id: str, start: date, end: date, now_et: datetime, want_intraday: bool) -> ExchangeData:
    """Session-dated closes (+ intraday range where available) and the live value."""
    import pandas as pd

    today = now_et.date()
    period = _period_for(start, today)
    # Short windows always carry the intraday range: the 5-day 5-minute bars are fetched anyway for the live check.
    intraday_ok = (want_intraday and (today - start).days <= INTRADAY_MAX_DAYS) or (today - start).days <= 5
    intra_period = "5d" if (today - start).days <= 5 else "60d"

    if var_id == "VIX":
        daily = _yahoo_history("^VIX", period, "1d")
        intra = _yahoo_history("^VIX", "5d", "5m")
        if daily is None or daily.empty:
            return ExchangeData(var_id, [], False, error="Yahoo returned no ^VIX data")
        close = daily["Close"]
        low_s, high_s = daily.get("Low"), daily.get("High")
        intra_close = intra["Close"] if intra is not None and not intra.empty else pd.Series(dtype=float)
        intra_low = intra["Low"] if intra is not None and not intra.empty else pd.Series(dtype=float)
        intra_high = intra["High"] if intra is not None and not intra.empty else pd.Series(dtype=float)
        src = "daily OHLC"
    else:  # VXTS = ^VIX3M / ^VIX
        d3, d1 = _yahoo_history("^VIX3M", period, "1d"), _yahoo_history("^VIX", period, "1d")
        if d3 is None or d1 is None or d3.empty or d1.empty:
            return ExchangeData(var_id, [], False, error="Yahoo returned no ^VIX3M/^VIX data")
        a = d3["Close"].copy()
        b = d1["Close"].copy()
        a.index, b.index = a.index.normalize(), b.index.normalize()
        j = pd.concat([a.rename("n"), b.rename("d")], axis=1, join="inner").dropna()
        close = j["n"] / j["d"]
        low_s = high_s = None
        intra_close = intra_low = intra_high = pd.Series(dtype=float)
        # 5-minute ratio: intraday range per session and the live check.
        ip = intra_period if intraday_ok else "5d"
        i3, i1 = _yahoo_history("^VIX3M", ip, "5m"), _yahoo_history("^VIX", ip, "5m")
        if i3 is not None and i1 is not None and not i3.empty and not i1.empty:
            ji = pd.concat([i3["Close"].rename("n"), i1["Close"].rename("d")], axis=1, join="inner").dropna()
            intra_close = ji["n"] / ji["d"]
            intra_low = intra_high = intra_close
        src = "5-min bars (VIX3M/VIX ratio of each bar's close)"

    # Live / session state from 5-minute bars.
    open_now = False
    live_val = live_t = None
    t_low = t_high = None
    if len(intra_close):
        last_ts = intra_close.index[-1]
        same_day = last_ts.date() == today
        mins_since = (now_et - last_ts.to_pydatetime()).total_seconds() / 60
        in_hours = now_et.weekday() < 5 and (now_et.hour, now_et.minute) >= (9, 30) and now_et.hour < 16
        open_now = bool(same_day and in_hours and mins_since <= 20)
        if open_now:
            todays = intra_close[intra_close.index.date == today]
            live_val = float(todays.iloc[-1])
            live_t = last_ts.strftime("%H:%M ET")
            t_low = float(intra_low[intra_low.index.date == today].min())
            t_high = float(intra_high[intra_high.index.date == today].max())

    sessions: List[SessionRow] = []
    for ts, v in close.items():
        d = pd.Timestamp(ts).date()
        if open_now and d == today:
            continue  # today's bar is a live partial bar, not a close
        if d < start or d > end:
            continue
        row = SessionRow(day=d.isoformat(), close=float(v))
        if var_id == "VIX" and low_s is not None and high_s is not None:
            row.low, row.high, row.intraday_source = float(low_s.loc[ts]), float(high_s.loc[ts]), "daily OHLC"
        elif intraday_ok and len(intra_close):
            mask = intra_close.index.date == d
            if mask.any():
                seg = intra_close[mask]
                row.low, row.high = float(seg.min()), float(seg.max())
                row.low_time = seg.idxmin().strftime("%H:%M ET")
                row.high_time = seg.idxmax().strftime("%H:%M ET")
                row.intraday_source = src
        sessions.append(row)

    all_closed = [
        SessionRow(day=pd.Timestamp(ts).date().isoformat(), close=float(v))
        for ts, v in close.items()
        if not (open_now and pd.Timestamp(ts).date() == today)
    ]
    note = ""
    if var_id == "VXTS" and want_intraday and not intraday_ok:
        note = (f"Intraday VXTS low/high is only available for the last ~{INTRADAY_MAX_DAYS} days "
                "(5-minute bars); older days have closes only. It is not stored in runic.db.")
    return ExchangeData(
        var_id=var_id, sessions=sessions, session_open=open_now, live_value=live_val,
        live_time=live_t or "", today_low=t_low, today_high=t_high,
        last_close=all_closed[-1] if all_closed else None, intraday_note=note,
    )


# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------

def _f(v: Any, var_id: str = "") -> str:
    if v is None:
        return "n/a"
    if isinstance(v, (int, float)):
        if var_id in ("VXTS",):
            return f"{v:.4f}"
        return f"{v:.2f}"
    return str(v)


def _dow(iso: str) -> str:
    try:
        return date.fromisoformat(iso).strftime("%a")
    except ValueError:
        return ""


def _row_cap(req: HistoryRequest) -> int:
    """Rows listed per section: full listing for one or two variables, a short tail for 'all variables'."""
    return MAX_LISTED_ROWS if len(req.variables) <= 2 else 8


def _engine_lines(var_id: str, rows: List[Dict[str, Any]], req: HistoryRequest) -> List[str]:
    plabel = _pctile_label(var_id)
    lines = [
        f"B) Engine nightly readings, runic.db daily_readings ({len(rows)} row(s)). "
        "Row date = nightly RUN date; value = latest settled observation available to that run"
        + (" (see source_date)" if any(r.get("source_date") for r in rows) else
           " (Yahoo-priced: usually the previous session's close)") + ":",
    ]
    if not rows:
        lines.append("  no engine rows in this window")
        return lines
    vals = [r["value"] for r in rows if r["value"] is not None]
    if vals:
        lo, hi = min(vals), max(vals)
        lo_d = [r["date"] for r in rows if r["value"] == lo]
        hi_d = [r["date"] for r in rows if r["value"] == hi]
        lines.append(
            f"  stats: lowest {_f(lo, var_id)} (run date {', '.join(lo_d[:4])}) | highest {_f(hi, var_id)} "
            f"(run date {', '.join(hi_d[:4])}) | average {_f(sum(vals) / len(vals), var_id)} | "
            f"first {_f(rows[0]['value'], var_id)} on {rows[0]['date']} | last {_f(rows[-1]['value'], var_id)} on {rows[-1]['date']}"
        )
        tiers: Dict[str, int] = {}
        for r in rows:
            tiers[str(r["tier"])] = tiers.get(str(r["tier"]), 0) + 1
        lines.append("  tier counts: " + ", ".join(f"{k} {v}" for k, v in sorted(tiers.items())))
    listed = rows
    cap = _row_cap(req)
    if len(rows) > cap:
        keep = {rows[0]["date"], rows[-1]["date"]}
        keep |= {r["date"] for r in rows if r["value"] in (min(vals), max(vals))}
        keep |= {r["date"] for r in rows[-max(3, cap - 6):]}
        if req.dates:
            keep |= {d.isoformat() for d in req.dates}
        listed = [r for r in rows if r["date"] in keep]
        lines.append(f"  (showing {len(listed)} of {len(rows)} rows: first, last, extremes and the most recent)")
    for r in listed:
        src = f" | source_date {r['source_date']}" if r.get("source_date") else ""
        d = f" | direction {r['direction']}" if r.get("direction") else ""
        lines.append(
            f"  {r['date']} ({_dow(r['date'])}): {_f(r['value'], var_id)} | tier {r['tier']} | {plabel} "
            f"{_f(r['pctile'])}{d}{src}"
        )
    return lines


def _engine_match(close: float, engine_rows: List[Dict[str, Any]], day: str) -> Optional[Dict[str, Any]]:
    """The first engine row on/after ``day`` whose stored value is this session's close."""
    for r in engine_rows:
        if r["date"] >= day and r["value"] is not None and abs(r["value"] - close) <= 1e-6 * max(1.0, abs(close)):
            return r
    return None


def _exchange_lines(ex: ExchangeData, req: HistoryRequest, now_et: datetime,
                    engine_rows: Optional[List[Dict[str, Any]]] = None) -> List[str]:
    v = ex.var_id
    sym = "^VIX3M / ^VIX" if v == "VXTS" else "^VIX"
    lines = [f"A) Exchange closes by trading-session date (Yahoo {sym} daily close, settled):"]
    if ex.error:
        lines.append(f"  unavailable: {ex.error}")
        return lines
    if not ex.sessions:
        lines.append("  no completed sessions in this window")
    else:
        closes = [s.close for s in ex.sessions]
        lo, hi = min(closes), max(closes)
        lo_s = next(s for s in ex.sessions if s.close == lo)
        hi_s = next(s for s in ex.sessions if s.close == hi)
        lines.append(
            f"  stats ({len(ex.sessions)} sessions): lowest close {_f(lo, v)} on {lo_s.day} ({_dow(lo_s.day)}) | "
            f"highest close {_f(hi, v)} on {hi_s.day} ({_dow(hi_s.day)}) | average close {_f(sum(closes) / len(closes), v)}"
        )
        with_low = [s for s in ex.sessions if s.low is not None]
        if with_low:
            ilo = min(with_low, key=lambda s: s.low)
            ihi = max(with_low, key=lambda s: s.high)
            lines.append(
                f"  intraday extremes ({with_low[0].intraday_source}): lowest intraday {_f(ilo.low, v)} on {ilo.day}"
                f"{' at ' + ilo.low_time if ilo.low_time else ''} | highest intraday {_f(ihi.high, v)} on {ihi.day}"
                f"{' at ' + ihi.high_time if ihi.high_time else ''}"
                + (" (range of 5-minute bar closes; the settled daily close can print outside it)"
                   if v == "VXTS" else "")
            )
        cap = _row_cap(req)
        listed = ex.sessions if len(ex.sessions) <= cap else (
            [s for s in ex.sessions if s.close in (lo, hi)] + ex.sessions[-max(3, cap - 4):]
        )
        seen = set()
        for s in listed:
            if s.day in seen:
                continue
            seen.add(s.day)
            rng = ""
            if s.low is not None:
                rng = f" | intraday low {_f(s.low, v)}{' ' + s.low_time if s.low_time else ''}, high {_f(s.high, v)}{' ' + s.high_time if s.high_time else ''}"
            eng = _engine_match(s.close, engine_rows or [], s.day)
            tier = (f" | engine tier {eng['tier']}, {_pctile_label(v)} {_f(eng['pctile'])} (engine run {eng['date']})"
                    if eng else " | engine tier: no engine row holds this close")
            lines.append(f"  {s.day} ({_dow(s.day)}): close {_f(s.close, v)}{rng}{tier}")
        if req.dates:
            have = {s.day for s in ex.sessions}
            for d in req.dates:
                if d.isoformat() not in have and d < now_et.date():
                    lines.append(f"  {d.isoformat()} ({d.strftime('%a')}): no trading session / no close on this date")
    if ex.intraday_note:
        lines.append("  " + ex.intraday_note)
    if v == "VXTS" and req.wants_intraday and not any(s.low is not None for s in ex.sessions) and not ex.intraday_note:
        lines.append("  intraday low/high: not available for these sessions (no 5-minute bars returned)")
    return lines


def _live_lines(ex: ExchangeData, now_et: datetime) -> List[str]:
    v = ex.var_id
    lc = ex.last_close
    lc_txt = f"{_f(lc.close, v)} ({lc.day} close)" if lc else "n/a"
    if ex.session_open and ex.live_value is not None:
        return [
            f"C) LIVE NOW, US cash session OPEN: intraday {v} {_f(ex.live_value, v)} at {ex.live_time} "
            f"(5-minute bar, NOT a close) | today's intraday low so far {_f(ex.today_low, v)}, high {_f(ex.today_high, v)} "
            f"| last settled close {lc_txt}.",
        ]
    return [
        f"C) Live: US cash session is CLOSED now ({now_et.strftime('%Y-%m-%d %H:%M ET')}), so there is no "
        f"intraday {v} value right now. Last settled close: {lc_txt}.",
    ]


HISTORY_FOCUS = (
    "QUESTION TYPE: MindWealth macro variable history / value (VXTS, VIX, CAPE, HY, NFCI, WALCL, CNH, WTI, CFTC, "
    "CURVE, CPI, GSR).\n"
    "These are Runic macro VARIABLES, not tickers. They never appear in the signal tables (SOURCE A), so an empty "
    "SOURCE A for them is expected: do NOT say there is no signal data for them, do NOT ask the user to verify the "
    "ticker, and do NOT list signal counts. Answer from the MACRO VARIABLE HISTORY section in SOURCE D below, "
    "quoting its numbers and dates exactly; lead with the direct answer."
)

_LEGEND = (
    "History rules (quote only these numbers):\n"
    "- Answer 'lowest/highest/average this week' and 'X on <date>' from section A (session dates) for VIX/VXTS, "
    "and from section B for every other variable; say which date convention you used.\n"
    "- Section B row dates are nightly RUN dates, not the observation date. Use source_date when present "
    "(CAPE, HY, NFCI). For CAPE say the source_date, e.g. 'CAPE 38.21 (source 2026-11-23)'.\n"
    "- Tier and percentile per day come only from the engine (section B, or the 'engine tier' tag on a section A row, which is "
    "the engine row holding that exact close). If a session has no engine row, say its tier is not recorded.\n"
    "- For VIX/VXTS 'latest close' or 'now vs close', section A's last close and section C win over the nightly snapshot "
    "value elsewhere in SOURCE D (that snapshot is the engine's last run and can lag a session); if they differ, give "
    "both with their dates.\n"
    "- An intraday value is never a close. Label section C intraday values as intraday with their time, next "
    "to the last settled close.\n"
    "- Do not predict a future engine tier, percentile or reading; a close with no engine row has no tier yet.\n"
    "- If a date, an intraday low or a variable is not in this block, say it is not available. Never estimate, "
    "interpolate or take a figure from the web for these variables."
)


def build_history_block(
    user_message: str,
    now_et: Optional[datetime] = None,
    db: Optional[str] = None,
    exchange_fetcher=None,
) -> Optional[str]:
    """The MACRO VARIABLE HISTORY prompt block, or None when the question is not a history ask."""
    now_et = now_et or datetime.now(_ET)
    req = parse_history_request(user_message, now_et)
    if req is None:
        return None
    fetch_ex = exchange_fetcher or _fetch_exchange

    futures = {}
    for vid in req.variables:
        if vid in YAHOO_VARS:
            futures[vid] = _pool.submit(fetch_ex, vid, req.start, req.end, now_et, req.wants_intraday)
    if futures:
        wait(list(futures.values()), timeout=YAHOO_BUDGET_SECS)

    out = [
        "=== MACRO VARIABLE HISTORY (INTERNAL, runic.db + exchange closes) ===",
        f"Question window: {req.start.isoformat()} ({req.start.strftime('%a')}) to {req.end.isoformat()} "
        f"({req.end.strftime('%a')}) — {req.label}. Now: {now_et.strftime('%Y-%m-%d %a %H:%M ET')}.",
    ]
    if req.dates:
        out.append("Specific date(s) asked: " + ", ".join(f"{d.isoformat()} ({d.strftime('%a')})" for d in req.dates))

    for vid in req.variables:
        out.append("")
        out.append(f"[{vid} — {VAR_LABELS.get(vid, vid)}]")
        if vid in futures:
            fut = futures[vid]
            ex: Optional[ExchangeData] = None
            if fut.done():
                try:
                    ex = fut.result()
                except Exception as exc:  # noqa: BLE001
                    ex = ExchangeData(vid, [], False, error=f"fetch failed: {exc}")
            else:
                ex = ExchangeData(vid, [], False, error=f"timed out after {YAHOO_BUDGET_SECS:.0f}s")
            try:
                match_rows = fetch_engine_readings(vid, req.start, req.end + timedelta(days=7), db=db)
            except Exception:  # noqa: BLE001
                match_rows = []
            out += _exchange_lines(ex, req, now_et, match_rows)
        try:
            rows = fetch_engine_readings(vid, req.start, req.end, db=db)
            if req.dates and not rows:
                prev = fetch_engine_reading_on_or_before(vid, req.dates[0], db=db)
                rows = [prev] if prev else []
                if prev:
                    out.append(f"  (no engine row on {req.dates[0].isoformat()}; nearest earlier run date {prev['date']})")
            out += _engine_lines(vid, rows, req)
        except Exception as exc:  # noqa: BLE001
            out.append(f"B) Engine readings unavailable: {exc}")
        if vid in futures and fut.done() and ex and not ex.error and (req.wants_live or req.end >= now_et.date()):
            out += _live_lines(ex, now_et)
        elif vid not in YAHOO_VARS and req.wants_live and re.search(r"\b(intraday|live|right\s+now)\b", user_message, re.I):
            out.append(f"C) Live: no intraday feed for {vid}; it updates with each nightly run only.")
    out.append("")
    out.append(_LEGEND)
    block = "\n".join(out)
    logger.info("macro_history: vars=%s window=%s..%s chars=%d", req.variables, req.start, req.end, len(block))
    return block

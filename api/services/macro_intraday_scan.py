"""VIX / VXTS: last close beside intraday, and the intraday flash (Rohit WhatsApp 30 Nov 2026).

  "VIX and VXTS: show the last close and intraday side by side, each with its time, and
   highlight the more extreme of the two."
  "Intraday scan: when VIX > 25 or VXTS < 0.95, scan intraday and flash it. Flash means a
   banner on the macro page and an alert email."

Source: Yahoo ^VIX and ^VIX3M (daily closes + 5-minute bars), VXTS = VIX3M / VIX, the same
symbols and ratio the chatbot history lookup uses (chatbot/macro_history.py, commit 0683872e5).
Nothing here writes runic.db or touches the nightly engine; the stored nightly ``vix_ratio``
stays the close. Fetches are cached for ``CACHE_TTL_SECS`` (5 min).

Field names (agreed with the SSI session; new fields, nothing repurposed):
  vix_close, vix_close_date, vix_close_at, vix_intraday, vix_intraday_at,
  vix_intraday_extreme, vix_intraday_extreme_at, vix_more_extreme ("close" | "intraday")
  vxts_close, ... vxts_more_extreme   (VXTS: lower = more extreme, the inverted side)
  flash: {active, reason, value, time, kind, level, date, reasons[]}

15-minute scan (Rohit email 11 Dec 2026, point 7; replaces "once per breach kind per day"):
  * every slot of every trading day, no trigger needed: VIX, VIX3M, VXTS, HYG/LQD and SPX go into
    their own store (``macro_intraday_store``), never into runic.db;
  * every combo leg met intraday is logged with its first time and value ("legs touched today");
  * flash (email, site banner, AI Analyst pop-up) when a variable enters a higher band, when all legs
    of a combo are met in the same snapshot, or when a flashed reading crosses back; the same event is
    held back for 60 minutes, and a higher band is a different event so an escalation always goes out;
  * decisions still use the close: ``close_check`` marks each flash HELD or FADED for the nightly.
Bands, percentiles and combo gates are imported from the Runic engine, so they follow CONFIG.yaml.
Legs that only update daily (HY, CFTC, NFCI, CAPE ...) stand at their last stored close.
``MINDWEALTH_SKIP_EMAIL=1`` and ``MACRO_INTRADAY_ALERTS_ENABLED=0`` turn the email off.
"""

from __future__ import annotations

import html
import json
import logging
import os
import threading
import time
from contextlib import contextmanager
from datetime import date, datetime, time as dtime, timedelta
from email.message import EmailMessage
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Iterator, Mapping
from zoneinfo import ZoneInfo

from api.services.macro_intraday_store import IntradayStore, open_store

logger = logging.getLogger(__name__)

ET = ZoneInfo("America/New_York")
_REPO = Path(__file__).resolve().parents[2]


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "").strip() or default)
    except ValueError:
        return default


# Rohit's levels (30 Nov WhatsApp). Env overrides exist for testing / a later change of mind.
VIX_FLASH_LEVEL = _env_float("MACRO_FLASH_VIX_LEVEL", 25.0)     # flash when VIX > level
VXTS_FLASH_LEVEL = _env_float("MACRO_FLASH_VXTS_LEVEL", 0.95)   # flash when VXTS < level
CACHE_TTL_SECS = int(_env_float("MACRO_INTRADAY_CACHE_SECS", 300))
VIX_CLOSE_TIME = "16:15 ET"  # Cboe settles VIX / VIX3M index values at 4:15 PM ET
LIVE_BAR_MAX_AGE_MIN = 20
SLOT_MIN = 15
BAR = timedelta(minutes=5)
REPEAT_HOLD = timedelta(minutes=60)  # "Don't repeat the same event within 60 minutes unless it escalates"


def state_path() -> Path:
    return Path(
        os.environ.get("MACRO_INTRADAY_STATE", str(_REPO / "macro_intelligence" / "output" / "intraday_flash_state.json"))
    )


# ─────────────────────────────────────────────────────────────────────────────
# Yahoo fetch (cached)
# ─────────────────────────────────────────────────────────────────────────────

_cache: dict[tuple[str, str, str], tuple[float, Any]] = {}
_lock = threading.Lock()
_snapshot_cache: dict[str, Any] = {"t": 0.0, "value": None}


def _yahoo(symbol: str, period: str, interval: str):
    key = (symbol, period, interval)
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < CACHE_TTL_SECS:
            return hit[1]
    import yfinance as yf

    df = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=False)
    if df is not None and not df.empty:
        df = df.dropna(subset=["Close"])
        df.index = df.index.tz_convert(ET) if df.index.tz is not None else df.index.tz_localize(ET)
    with _lock:
        _cache[key] = (time.time(), df)
    return df


def default_fetch() -> dict[str, Any]:
    return {
        "vix_daily": _yahoo("^VIX", "1mo", "1d"),
        "vix3m_daily": _yahoo("^VIX3M", "1mo", "1d"),
        "vix_5m": _yahoo("^VIX", "5d", "5m"),
        "vix3m_5m": _yahoo("^VIX3M", "5d", "5m"),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Pure computation (tested without network)
# ─────────────────────────────────────────────────────────────────────────────

def more_extreme(var: str, close: float | None, intraday: float | None) -> str | None:
    """Which of the two readings is more extreme. VIX: higher. VXTS: lower (inverted side)."""
    if close is None and intraday is None:
        return None
    if intraday is None:
        return "close"
    if close is None:
        return "intraday"
    if var == "VIX":
        return "intraday" if intraday > close else "close"
    return "intraday" if intraday < close else "close"


def _session_closed(day: date, now_et: datetime) -> bool:
    if day < now_et.date():
        return True
    return (now_et.hour, now_et.minute) >= (16, 15)


def _last_close(series, now_et: datetime) -> tuple[float | None, str | None]:
    """Latest settled close (today's daily bar only counts after 16:15 ET)."""
    if series is None or len(series) == 0:
        return None, None
    for ts, val in reversed(list(series.items())):
        day = ts.date()
        if _session_closed(day, now_et):
            return float(val), day.isoformat()
    return None, None


def compute_snapshot(frames: Mapping[str, Any], now_et: datetime | None = None) -> dict[str, Any]:
    """Close vs intraday for VIX and VXTS from the four Yahoo frames, plus today's flash."""
    import pandas as pd

    now_et = now_et or datetime.now(ET)
    today = now_et.date()
    out: dict[str, Any] = {"as_of": now_et.isoformat(timespec="minutes"), "available": True,
                           "levels": {"vix_gt": VIX_FLASH_LEVEL, "vxts_lt": VXTS_FLASH_LEVEL}}

    vd, v3d = frames.get("vix_daily"), frames.get("vix3m_daily")
    v5, v35 = frames.get("vix_5m"), frames.get("vix3m_5m")

    # Daily closes
    vix_close_s = vd["Close"] if vd is not None and len(vd) else pd.Series(dtype=float)
    if v3d is not None and len(v3d) and len(vix_close_s):
        a, b = v3d["Close"].copy(), vix_close_s.copy()
        a.index, b.index = a.index.normalize(), b.index.normalize()
        j = pd.concat([a.rename("n"), b.rename("d")], axis=1, join="inner").dropna()
        vxts_close_s = j["n"] / j["d"]
    else:
        vxts_close_s = pd.Series(dtype=float)

    # 5-minute bars, today's session only
    def _today(df, col="Close"):
        if df is None or not len(df):
            return pd.Series(dtype=float)
        s = df[col]
        return s[s.index.date == today]

    vix_i = _today(v5)
    vix_hi = _today(v5, "High") if v5 is not None and len(v5) and "High" in v5 else vix_i
    if v5 is not None and len(v5) and v35 is not None and len(v35):
        ji = pd.concat([v35["Close"].rename("n"), v5["Close"].rename("d")], axis=1, join="inner").dropna()
        vxts_all = ji["n"] / ji["d"]
        vxts_i = vxts_all[vxts_all.index.date == today]
    else:
        vxts_i = pd.Series(dtype=float)

    session_open = False
    if len(vix_i):
        age_min = (now_et - vix_i.index[-1].to_pydatetime()).total_seconds() / 60
        session_open = now_et.weekday() < 5 and (9, 30) <= (now_et.hour, now_et.minute) < (16, 15) \
            and age_min <= LIVE_BAR_MAX_AGE_MIN
    out["session_date"] = today.isoformat() if len(vix_i) else None
    out["session_open"] = session_open

    for var, close_s, intra_s, ext_s, pick in (
        ("vix", vix_close_s, vix_i, vix_hi, "max"),
        ("vxts", vxts_close_s, vxts_i, vxts_i, "min"),
    ):
        c_val, c_day = _last_close(close_s, now_et)
        out[f"{var}_close"] = round(c_val, 4) if c_val is not None else None
        out[f"{var}_close_date"] = c_day
        out[f"{var}_close_at"] = f"{c_day} {VIX_CLOSE_TIME}" if c_day else None
        if len(intra_s):
            ts = intra_s.index[-1]
            out[f"{var}_intraday"] = round(float(intra_s.iloc[-1]), 4)
            out[f"{var}_intraday_at"] = ts.strftime("%Y-%m-%d %H:%M ET")
            # Cboe publishes VIX in extended hours (from ~03:15 ET); VIX3M does not, so VXTS is
            # regular-session only. Label the print so a 06:30 value is never read as the cash session.
            out[f"{var}_intraday_session"] = (
                "pre-market (Cboe extended hours)" if (ts.hour, ts.minute) < (9, 30)
                else "after the close" if (ts.hour, ts.minute) > (16, 15) else "regular session"
            )
            ext_ts = ext_s.idxmax() if pick == "max" else ext_s.idxmin()
            out[f"{var}_intraday_extreme"] = round(float(ext_s.loc[ext_ts]), 4)
            out[f"{var}_intraday_extreme_at"] = ext_ts.strftime("%Y-%m-%d %H:%M ET")
        else:
            out[f"{var}_intraday"] = out[f"{var}_intraday_at"] = out[f"{var}_intraday_session"] = None
            out[f"{var}_intraday_extreme"] = out[f"{var}_intraday_extreme_at"] = None
        flag = more_extreme(var.upper(), out[f"{var}_close"], out[f"{var}_intraday"])
        out[f"{var}_more_extreme"] = flag
        out[f"{var}_extreme_value"] = out[f"{var}_{'intraday' if flag == 'intraday' else 'close'}"] if flag else None
    out["flash"] = flash_from_snapshot(out, today)
    return out


def flash_from_snapshot(snap: Mapping[str, Any], today: date) -> dict[str, Any]:
    """Breach of VIX > 25 or VXTS < 0.95 on any of today's 5-minute bars."""
    reasons = []
    vix_ext = snap.get("vix_intraday_extreme")
    if vix_ext is not None and vix_ext > VIX_FLASH_LEVEL:
        reasons.append({
            "kind": "VIX", "value": vix_ext, "time": snap.get("vix_intraday_extreme_at"), "level": VIX_FLASH_LEVEL,
            "text": f"VIX {vix_ext:.2f} intraday at {str(snap.get('vix_intraday_extreme_at'))[11:]} (above {VIX_FLASH_LEVEL:g})",
        })
    vxts_ext = snap.get("vxts_intraday_extreme")
    if vxts_ext is not None and vxts_ext < VXTS_FLASH_LEVEL:
        reasons.append({
            "kind": "VXTS", "value": vxts_ext, "time": snap.get("vxts_intraday_extreme_at"), "level": VXTS_FLASH_LEVEL,
            "text": f"VXTS {vxts_ext:.3f} intraday at {str(snap.get('vxts_intraday_extreme_at'))[11:]} (below {VXTS_FLASH_LEVEL:g}, inverted)",
        })
    if not reasons:
        return {"active": False, "reason": None, "value": None, "time": None, "kind": None,
                "level": None, "date": today.isoformat(), "reasons": []}
    first = reasons[0]
    return {
        "active": True,
        "reason": "; ".join(r["text"] for r in reasons),
        "value": first["value"], "time": first["time"], "kind": first["kind"], "level": first["level"],
        "date": today.isoformat(), "reasons": reasons,
    }


# ─────────────────────────────────────────────────────────────────────────────
# State file
# ─────────────────────────────────────────────────────────────────────────────

def load_state(path: Path | None = None) -> dict[str, Any]:
    try:
        data = json.loads((path or state_path()).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_state(state: Mapping[str, Any], path: Path | None = None) -> None:
    p = path or state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, default=str), encoding="utf-8")
    tmp.replace(p)


def _merge_flash_into_state(state: dict[str, Any], snap: Mapping[str, Any]) -> dict[str, Any]:
    """Keep the day's flash once raised: a breach at 10:30 still shows at 15:00 after VIX eases."""
    if state.get("scan_date") and state.get("scan_date") == (snap.get("flash") or {}).get("date"):
        # The 15-minute scan has run today and owns the flash; a page load only refreshes the numbers.
        state["snapshot"] = {k: v for k, v in snap.items() if k != "flash"}
        state["updated_at"] = datetime.now(ET).isoformat(timespec="seconds")
        return state
    flash = dict(snap.get("flash") or {})
    prev = state.get("flash") if isinstance(state.get("flash"), dict) else {}
    if prev.get("active") and prev.get("date") == flash.get("date") and not flash.get("active"):
        flash = {**prev, "still_breached": False}
    elif flash.get("active"):
        flash["still_breached"] = True
    state["date"] = flash.get("date")
    state["flash"] = flash
    state["snapshot"] = {k: v for k, v in snap.items() if k != "flash"}
    state["updated_at"] = datetime.now(ET).isoformat(timespec="seconds")
    return state


def get_intraday_snapshot(
    *, force: bool = False, fetch: Callable[[], Mapping[str, Any]] | None = None,
    now_et: datetime | None = None, persist: bool = True,
) -> dict[str, Any]:
    """Cached close-vs-intraday snapshot; also refreshes today's flash in the state file (no email)."""
    if not force and _snapshot_cache["value"] is not None and time.time() - _snapshot_cache["t"] < CACHE_TTL_SECS:
        return _snapshot_cache["value"]
    try:
        snap = compute_snapshot((fetch or default_fetch)(), now_et)
    except Exception as exc:  # Yahoo down: show what the last scan saw, labelled
        logger.warning("intraday snapshot failed: %s", exc)
        state = load_state()
        snap = dict(state.get("snapshot") or {})
        snap.update(available=False, error=f"Yahoo intraday unavailable: {exc}", flash=state.get("flash"))
        return snap
    if persist:
        try:
            state = _merge_flash_into_state(load_state(), snap)
            save_state(state)
            snap["flash"] = state["flash"]
        except Exception as exc:
            logger.warning("intraday state write failed: %s", exc)
    _snapshot_cache.update(t=time.time(), value=snap)
    return snap


def todays_flash(today: date | None = None) -> dict[str, Any] | None:
    """Cheap read for site-wide surfaces: today's active flash from the state file, else None."""
    state = load_state()
    flash = state.get("flash") if isinstance(state.get("flash"), dict) else None
    today = today or datetime.now(ET).date()
    if flash and flash.get("active") and flash.get("date") == today.isoformat():
        return flash
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 15-minute scan: data (Rohit 11 Dec 2026, point 7)
# ─────────────────────────────────────────────────────────────────────────────

_SYMBOLS = {"vix": "^VIX", "vix3m": "^VIX3M", "hyg": "HYG", "lqd": "LQD", "spx": "^GSPC"}
SCAN_VARS = ("VIX", "VIX3M", "VXTS", "HYG_LQD", "SPX")
_COLUMN = {"VIX": "vix", "VIX3M": "vix3m", "VXTS": "vxts", "HYG_LQD": "hyg_lqd", "SPX": "spx"}
_INTRADAY_LEGS = ("VIX", "VXTS", "SPX")  # legs whose value moves during the session

# Plain names for subjects ("Never just 'G2'").
COMBO_TEXT = {
    "B": "Capitulation buy signal",
    "D": "Complacency-at-the-highs warning",
    "D_CONF": "Confirmed complacency warning",
    "F": "Recovery signal",
    "G1": "Fast credit-jump warning",
    "G2": "Slow credit-deterioration warning",
}
VAR_TEXT = {"VIX": "VIX", "VXTS": "VIX3M ÷ VIX"}


def fetch_scan_frames(intraday_period: str = "5d") -> dict[str, Any]:
    """Daily closes (5 years, for percentiles and the SPX filters) and 5-minute bars for all symbols."""
    frames: dict[str, Any] = {}
    for key, symbol in _SYMBOLS.items():
        frames[f"{key}_daily"] = _yahoo(symbol, "5y", "1d")
        frames[f"{key}_5m"] = _yahoo(symbol, intraday_period, "5m")
    return frames


def trim_frames(frames: Mapping[str, Any], now_et: datetime) -> dict[str, Any]:
    """Only what was known at ``now_et``: completed 5-minute bars and settled daily closes."""
    from src.macro_intelligence.data.us_market_calendar import is_nyse_holiday
    from src.macro_intelligence.data.yahoo_pull import session_settled

    today = now_et.date()
    today_settled = session_settled(today.isoformat(), now_et)
    out: dict[str, Any] = {}
    for key, df in frames.items():
        if df is None or not len(df):
            out[key] = df
        elif key.endswith("_5m"):
            out[key] = df[df.index + BAR <= now_et]
        else:
            keep = [(ts.date() < today or (ts.date() == today and today_settled)) and not is_nyse_holiday(ts.date())
                    for ts in df.index]
            out[key] = df[keep]
    return out


def _daily_closes(frames: Mapping[str, Any], before: date):
    """Settled closes before ``before`` as one date-indexed frame: vix, vix3m, hyg, lqd, spx, vxts, hyg_lqd."""
    import pandas as pd

    cols = {}
    for key in _SYMBOLS:
        df = frames.get(f"{key}_daily")
        if df is None or not len(df):
            cols[key] = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
            continue
        s = df["Close"].astype(float).copy()
        s.index = pd.DatetimeIndex([pd.Timestamp(ts.date()) for ts in s.index])
        cols[key] = s[~s.index.duplicated(keep="last")]
    d = pd.DataFrame(cols).sort_index()
    d = d[d.index < pd.Timestamp(before)]
    d["vxts"] = d["vix3m"] / d["vix"]
    d["hyg_lqd"] = d["hyg"] / d["lqd"]
    return d


def session_window(day: date) -> tuple[datetime, datetime] | None:
    """(open, last VIX print) in ET: 9:30 to 16:15, or to 13:15 on a half day. None when closed."""
    from src.macro_intelligence.data.us_market_calendar import nyse_close_time

    close_t = nyse_close_time(day)
    if close_t is None:
        return None
    return (datetime.combine(day, dtime(9, 30), tzinfo=ET),
            datetime.combine(day, close_t, tzinfo=ET) + timedelta(minutes=15))


def session_bars(frames: Mapping[str, Any], day: date):
    """One row per completed 5-minute bar of the cash session, indexed by the bar's END time.

    VIX3M, SPX, HYG and LQD stop at 16:00 while VIX prints to 16:15, so the last values carry
    forward for up to 20 minutes (never longer: a dead feed must not look live).
    """
    import pandas as pd

    window = session_window(day)
    cols = {}
    for key in _SYMBOLS:
        df = frames.get(f"{key}_5m")
        if df is None or not len(df) or window is None:
            continue
        for src, name in (("Close", key), ("Low", f"{key}_low"), ("High", f"{key}_high")):
            s = (df[src] if src in df else df["Close"]).astype(float).dropna()
            s.index = s.index + BAR
            cols[name] = s[(s.index > window[0]) & (s.index <= window[1])]
    d = pd.DataFrame(cols).sort_index()
    for key in _SYMBOLS:
        for suffix in ("", "_low", "_high"):
            if key + suffix not in d:
                d[key + suffix] = float("nan")
    d["vxts"] = d["vix3m"] / d["vix"]
    d["hyg_lqd"] = d["hyg"] / d["lqd"]
    for name in ("vxts", "hyg_lqd"):  # no true high/low exists for a ratio of two indices: bar closes
        d[f"{name}_low"] = d[f"{name}_high"] = d[name]
    return d


# ─────────────────────────────────────────────────────────────────────────────
# 15-minute scan: bands and legs, on the engine's own gates
# ─────────────────────────────────────────────────────────────────────────────

def read_band(var: str, value: float, closes) -> dict[str, Any]:
    """Band of one VIX / VXTS value against the settled closes before it.

    rank 0 normal, 1 past Rohit's 30 Nov level only (VIX > 25 below its 80th percentile), 2 RARE,
    3 EXTREME. Steep VXTS keeps its label but ranks 0: CONFIG marks it "colour only, context, no
    edge", and it is the calm-market state.
    """
    import pandas as pd

    from src.macro_intelligence.config import load_config
    from src.macro_intelligence.data.pull_all import _single_day_change_meta
    from src.macro_intelligence.engine.percentiles import (
        compute_unconditional_pctile, direction_label, evaluate_variable_tier,
    )

    cfg = next(v for v in load_config()["variables"] if v["id"] == var)
    hist = closes[_COLUMN[var]].dropna()
    at = (hist.index[-1] if len(hist) else pd.Timestamp("2000-01-01")) + pd.Timedelta(days=1)
    series = pd.concat([hist, pd.Series([float(value)], index=[at])])
    pctile = compute_unconditional_pctile(series, cfg, at)
    meta = _single_day_change_meta(var, series, float(value))
    tier, direction = evaluate_variable_tier(var, cfg, float(value), pctile, meta=meta)
    tier = getattr(tier, "value", tier)
    rank = {"RARE": 2, "EXTREME": 3}.get(tier, 0)
    label = f"{tier} {direction_label(var, direction) or ''}".strip()
    if var == "VXTS" and direction == "UP":
        rank = 0
    note = ""
    if var == "VIX" and meta:
        # The engine tests the level first, so on 5 Nov 2026 a +44% day read EXTREME at 23.89 and only
        # RARE at 25.36: rising VIX looked like an easing one. Take the higher of the two rules, and name
        # the jump when it decides the band (otherwise "VIX 21 RARE" looks wrong at that level).
        level, _ = evaluate_variable_tier(var, cfg, float(value), pctile, meta={})
        jump, _ = evaluate_variable_tier(var, cfg, float(value), None, meta=meta)  # no pctile = jump rule only
        ranks = {"RARE": 2, "EXTREME": 3}
        level, jump = getattr(level, "value", level), getattr(jump, "value", jump)
        if ranks.get(jump, 0) > ranks.get(level, 0):
            tier, direction, rank, label = jump, "UP", ranks[jump], f"{jump} HIGH"
            note = f", {meta['single_day_pct_change']:+.0%} on the day"
    if rank == 0 and var == "VIX" and value > VIX_FLASH_LEVEL:
        rank, label = 1, f"ABOVE {VIX_FLASH_LEVEL:g}"
    if rank == 0 and var == "VXTS" and value < VXTS_FLASH_LEVEL:
        rank, label = 1, f"BELOW {VXTS_FLASH_LEVEL:g}"
    return {"var_id": var, "raw_value": float(value), "unconditional_pctile": pctile, "pctile_rank_3yr": pctile,
            "signal_tier": tier, "direction": direction, "meta_json": json.dumps(meta),
            "rank": rank, "band": label, "note": note}


@contextmanager
def _engine_spx(spx) -> Iterator[None]:
    """Give the engine's SPX legs (D near-high, F reclaim) this SPX history instead of a network pull."""
    import pandas as pd

    from src.macro_intelligence.data import pull_all

    weekly = spx.resample("W-FRI").last().dropna()  # same maths as yahoo_pull.spx_with_50wma
    wma = weekly.rolling(50).mean()
    saved = dict(pull_all._CACHE)
    pull_all._CACHE.clear()
    pull_all._CACHE.update(SPX_D=spx, SPX_W=pd.DataFrame(
        {"close": weekly, "wma50": wma, "weekly_ret_pct": weekly.pct_change() * 100, "above_50wma": weekly > wma}))
    try:
        yield
    finally:
        pull_all._CACHE.clear()
        pull_all._CACHE.update(saved)


def load_daily_readings(session: date) -> tuple[str | None, dict[str, dict[str, Any]]]:
    """The last stored nightly readings before ``session`` (HY, CFTC, NFCI, CAPE ... stand at these)."""
    from src.macro_intelligence.data.pull_all import get_readings_as_of
    from src.macro_intelligence.db.connection import get_connection

    with get_connection() as conn:
        day = conn.execute("SELECT MAX(date) FROM daily_readings WHERE var_id='HY' AND date < ?",
                           (session.isoformat(),)).fetchone()[0]
    return day, (get_readings_as_of(day) if day else {})


def is_intraday_leg(leg: Mapping[str, Any]) -> bool:
    return str(leg.get("leg", "")).startswith(_INTRADAY_LEGS)


def combo_full(row: Mapping[str, Any]) -> bool:
    flt = row.get("filter")
    return row["legs_met"] >= row["legs_required"] and (flt is None or bool(flt["met"]))


class LegBook:
    """Engine leg table at the prior close, and the same table with the intraday values laid over it."""

    def __init__(self, closes, daily_day: str | None, daily: Mapping[str, dict[str, Any]]):
        self.closes, self.daily, self.daily_day = closes, dict(daily), daily_day
        last = closes.dropna(subset=["vix", "vxts"])
        self.prior_day = last.index[-1].date() if len(last) else None
        self.base_bands = {v: read_band(v, float(last[_COLUMN[v]].iloc[-1]), last.iloc[:-1])
                           for v in ("VIX", "VXTS")} if len(last) else {}
        self.base: dict[str, dict[str, Any]] = {}
        if self.prior_day is not None:
            self.base = self._table(daily_day or self.prior_day.isoformat(), self.base_bands, closes["spx"].dropna())

    def _table(self, as_of: str, bands: Mapping[str, dict[str, Any]], spx) -> dict[str, dict[str, Any]]:
        from src.macro_intelligence.engine.combo_legs import build_combo_leg_table

        with _engine_spx(spx):
            return {r["combo"]: r for r in build_combo_leg_table(as_of, {**self.daily, **bands})}

    def live(self, day: date, bands: Mapping[str, dict[str, Any]], spx: float | None) -> dict[str, dict[str, Any]]:
        """Intraday legs from the live values; daily legs copied from the prior-close table."""
        import pandas as pd

        series = self.closes["spx"].dropna()
        if spx is not None:
            series = pd.concat([series, pd.Series([spx], index=[pd.Timestamp(day)])])
        out = {}
        for combo, row in self._table(day.isoformat(), bands, series).items():
            base = self.base[combo]
            legs = [live if is_intraday_leg(live) else old for live, old in zip(row["legs"], base["legs"])]
            merged = {**row, "legs": legs, "legs_met": sum(1 for leg in legs if leg["met"])}
            if base.get("side_flag"):
                merged["side_flag"] = base["side_flag"]
            out[combo] = merged
        return out


def _last_session_of_week(day: date) -> bool:
    nxt = day + timedelta(days=1)
    while session_window(nxt) is None:
        nxt += timedelta(days=1)
    return nxt.isocalendar()[:2] != day.isocalendar()[:2]


# ─────────────────────────────────────────────────────────────────────────────
# 15-minute scan: wording
# ─────────────────────────────────────────────────────────────────────────────

def _hhmm(iso: str) -> str:
    return str(iso)[11:16]


def _fmt(var: str, value: float) -> str:
    return f"{value:.4f}" if var == "HYG_LQD" else f"{value:.3f}" if var == "VXTS" else f"{value:,.2f}"


def leg_phrase(leg: Mapping[str, Any], needs: bool = False) -> str:
    name, value = str(leg["leg"]), leg.get("value")
    gate = str(leg.get("gate") or "")
    if gate.startswith("< ") and name.startswith("VXTS"):
        gate = "below " + gate[2:]
    if needs:
        gate = f"needs {gate}"
    if name.startswith("HY ") and "widening" in name:
        weeks = name.split("-")[0].removeprefix("HY ")
        return f"credit spreads {float(value or 0):+.0f}bps in {weeks} weeks"
    if name.startswith("VXTS"):
        return f"VIX3M ÷ VIX {float(value):.3f} ({gate})"
    if name.startswith("VIX"):
        return f"VIX {float(value):.2f} ({gate})"
    if name.startswith("HY"):
        return f"credit spreads {float(value):.0f}bps ({gate})"
    if name.startswith("CFTC"):
        return f"Fast Money {float(value):.1f}th percentile ({gate})"
    return f"{name}: {value} ({gate})"


def ssi_text(session: date) -> str | None:
    """"Super Sentiment Index (SSI) 8th percentile of the last 5 years (20 Nov close)"."""
    import sqlite3

    from src.config_paths import SSI_DB

    try:
        conn = sqlite3.connect(f"file:{SSI_DB}?mode=ro", uri=True)
        try:
            row = conn.execute("SELECT date, ssi_percentile_5y FROM ssi_daily WHERE date < ? AND "
                               "ssi_percentile_5y IS NOT NULL ORDER BY date DESC LIMIT 1",
                               (session.isoformat(),)).fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    if not row:
        return None
    from src.macro_intelligence.output.tier_alerts import _ordinal

    day = date.fromisoformat(row[0][:10])
    return (f"Super Sentiment Index (SSI) {_ordinal(round(row[1]))} percentile of the last 5 years "
            f"({day.day} {day:%b} close)")


def flash_subject(events: list[Mapping[str, Any]], session: date) -> str:
    parts = [f"NEWS FLASH {_hhmm(events[0]['event_at'])} ET", *(e["text"] for e in events)]
    ssi = ssi_text(session)
    return " · ".join(parts + ([ssi] if ssi else []))


def build_flash_message(events: list[Mapping[str, Any]], snaps: list[Mapping[str, Any]],
                        touched: Mapping[str, list[Mapping[str, Any]]], daily_day: str | None, session: date,
                        settings: Any, site_url: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = settings.sender
    msg["To"] = ", ".join(settings.recipients)
    msg["Subject"] = flash_subject(events, session)
    header = ("Reading", "Intraday", "Session low / high", "Last close")
    rows = [(VAR_TEXT.get(s["var_id"], s["var_id"].replace("_", " ÷ ")),
             f"{_fmt(s['var_id'], s['value'])} at {_hhmm(s['value_at'])} ET"
             + (f", {s['band']}" if s.get("band") else ""),
             f"{_fmt(s['var_id'], s['session_low'])} / {_fmt(s['var_id'], s['session_high'])}",
             f"{_fmt(s['var_id'], s['prior_close'])} ({s['prior_close_date']})" if s.get("prior_close") else "n/a")
            for s in snaps]
    new = [(combo, [t for t in legs if not t["met_at_prior_close"]]) for combo, legs in touched.items()]
    legs_txt = [f"{COMBO_TEXT.get(c, c)}: " + "; ".join(
        f"{t['leg']} {t['first_value']} at {_hhmm(t['first_at'])} ET (gate {t['gate']})" for t in legs)
        for c, legs in new if legs]
    foot = [f"Daily legs (credit spreads, Fast Money, NFCI, CAPE) are as of the {daily_day or 'last'} nightly.",
            "Intraday prints, not closes. Decisions still use the close; tonight's report says HELD or FADED."]
    text = [e["text"] for e in events] + ["", " | ".join(header)] + [" | ".join(r) for r in rows]
    text += ["", "Legs touched today (not met at the last close):", *([f"- {t}" for t in legs_txt] or ["- none"]),
             "", *foot, f"Macro page: {site_url}"]
    msg.set_content("\n".join(text))
    esc = html.escape
    msg.add_alternative(
        "".join(f"<p style=\"color:#c0392b;font-weight:700\">{esc(e['text'])}</p>" for e in events)
        + "<table border=\"1\" cellpadding=\"4\" style=\"border-collapse:collapse\"><tr>"
        + "".join(f"<th>{h}</th>" for h in header) + "</tr>"
        + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>"
        + "<p><b>Legs touched today</b> (not met at the last close)</p><ul>"
        + "".join(f"<li>{esc(t)}</li>" for t in legs_txt or ["none"]) + "</ul>"
        + "".join(f"<p>{esc(f)}</p>" for f in foot) + f"<p><a href=\"{esc(site_url)}\">Open the Macro page</a></p>",
        subtype="html",
    )
    return msg


def _send(msg_builder: Callable[[Any, str], EmailMessage]) -> dict[str, Any]:
    # Import, don't edit: the macro tier-alert mailer owns SMTP settings and recipients.
    from src.macro_intelligence.output.email_delivery import _connect, load_email_settings
    from src.macro_intelligence.output.tier_alerts import _tier_alert_env, macro_page_url

    settings = load_email_settings(_tier_alert_env())
    message = msg_builder(settings, macro_page_url())
    server, transport = _connect(settings)
    try:
        server.send_message(message)
    finally:
        try:
            server.quit()
        except Exception:
            pass
    return {"transport": transport, "recipient_count": len(settings.recipients)}


# ─────────────────────────────────────────────────────────────────────────────
# 15-minute scan: events
# ─────────────────────────────────────────────────────────────────────────────

def detect_events(store: IntradayStore, session: date, at: datetime, bands: Mapping[str, dict[str, Any]],
                  book: LegBook, table: Mapping[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """What changed against what the reader was last told (today), else against the prior close."""
    day, at_iso = session.isoformat(), at.isoformat(timespec="minutes")
    out: list[dict[str, Any]] = []

    def add(kind: str, subject: str, key: str, rank: int, text: str, band: str | None = None, value: float | None = None):
        prev = store.last_told(event_key=key)
        held = prev is not None and at - datetime.fromisoformat(prev["event_at"]) < REPEAT_HOLD
        out.append({"session_date": day, "event_at": at_iso, "event_key": key, "kind": kind, "subject": subject,
                    "rank": rank, "band": band, "value": value, "text": text,
                    "status": "REPEAT_HELD" if held else "NEW"})

    for var, now in bands.items():
        told = store.last_told(subject=var)
        today = told if told and told["session_date"] == day else None
        ref = today["rank"] if today else book.base_bands[var]["rank"]
        shown = f"{VAR_TEXT[var]} {_fmt(var, now['raw_value'])} intraday"
        if now["rank"] > ref:
            add("ENTER", var, f"ENTER:{var}:{now['rank']}", now["rank"], f"{shown} ({now['band']}{now['note']})",
                now["band"], now["raw_value"])
        elif now["rank"] < ref and told and told["rank"] > now["rank"]:
            add("BACK", var, f"BACK:{var}:{told['rank']}", now["rank"],
                f"{shown}, back from {told['band']} to {now['band']}", now["band"], now["raw_value"])

    for combo, row in table.items():
        if not any(is_intraday_leg(leg) for leg in row["legs"]):
            continue  # A, C, E: nothing in them moves during the session
        if combo == "F" and not _last_session_of_week(session):
            continue  # F is a weekly-close rule: a Tuesday print cannot meet it
        subject = f"COMBO:{combo}"
        told = store.last_told(subject=subject)
        today = told if told and told["session_date"] == day else None
        ref = bool(today["rank"]) if today else combo_full(book.base[combo])
        full, name = combo_full(row), COMBO_TEXT.get(combo, combo)
        if full and not ref:
            legs = "; ".join(leg_phrase(leg) for leg in row["legs"] if leg["met"])
            also = " (CFTC at or below the 15th percentile is also met)" if (row.get("side_flag") or {}).get("met") else ""
            add("COMBO_FULL", subject, f"FULL:{combo}", 1, f"{name} fully met: {legs}{also}")
        elif ref and not full and told and told["rank"]:
            legs = "; ".join(leg_phrase(leg, needs=True) for leg in [*row["legs"], *filter(None, [row.get("filter")])]
                             if not leg["met"] and leg["value"] is not None and is_intraday_leg(leg))
            add("COMBO_BACK", subject, f"UNFULL:{combo}", 0, f"{name} no longer fully met: {legs}")
    return out


def flash_from_events(events: list[Mapping[str, Any]], session: date) -> dict[str, Any]:
    """The banner / pop-up block, same shape as ``flash_from_snapshot``. Stays up for the day."""
    raised = [e for e in events if e["kind"] in ("ENTER", "COMBO_FULL")]
    if not raised:
        return {"active": False, "reason": None, "value": None, "time": None, "kind": None, "level": None,
                "date": session.isoformat(), "reasons": [], "source": "scan"}
    latest = {e["subject"]: e for e in events}  # events come oldest first
    reasons = [{"kind": s.removeprefix("COMBO:"), "value": e["value"], "time": e["event_at"][:16].replace("T", " ") + " ET",
                "level": e["band"], "event": e["kind"], "text": f"{_hhmm(e['event_at'])} ET: {e['text']}"}
               for s, e in latest.items()]
    top = reasons[-1]
    return {"active": True, "reason": "; ".join(r["text"] for r in reasons), "value": top["value"], "time": top["time"],
            "kind": top["kind"], "level": top["level"], "date": session.isoformat(), "reasons": reasons,
            "still_breached": any(e["rank"] > 0 for e in latest.values()), "source": "scan"}


def close_check(session: date, store: IntradayStore, book: LegBook, closes_with_today) -> list[dict[str, Any]]:
    """HELD / FADED against the settled close, one line per variable or combo flashed that session."""
    import pandas as pd

    raised: dict[str, dict[str, Any]] = {}
    for e in store.events(session.isoformat(), told_only=True):
        if e["kind"] in ("ENTER", "COMBO_FULL") and e["rank"] > raised.get(e["subject"], {}).get("rank", 0):
            raised[e["subject"]] = e
    ts = pd.Timestamp(session)
    if not raised or ts not in closes_with_today.index:
        return []
    row = closes_with_today.loc[ts]
    if pd.isna(row["vix"]) or pd.isna(row["vxts"]):
        return []
    bands = {v: read_band(v, float(row[_COLUMN[v]]), book.closes) for v in ("VIX", "VXTS")}
    table = book.live(session, bands, None if pd.isna(row["spx"]) else float(row["spx"]))
    out = []
    for subject, e in raised.items():
        at = _hhmm(e["event_at"])
        if subject in bands:
            b = bands[subject]
            held, value = b["rank"] >= e["rank"], b["raw_value"]
            line = (f"{VAR_TEXT[subject]} flashed {e['band']} at {at} ET ({_fmt(subject, e['value'])}), "
                    f"closed {_fmt(subject, value)} ({b['band']})")
        else:
            combo = subject.removeprefix("COMBO:")
            held, value = combo_full(table[combo]), None
            line = f"{COMBO_TEXT.get(combo, combo)} fully met at {at} ET, {'still' if held else 'not'} met at the close"
        verdict = "HELD" if held else "FADED"
        out.append({"session_date": session.isoformat(), "subject": subject, "verdict": verdict,
                    "flashed_at": e["event_at"], "close_value": value, "line": f"{verdict}: {line}"})
    store.save_close_checks(out)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 15-minute scan: run, replay, backfill
# ─────────────────────────────────────────────────────────────────────────────

def legs_touched_today(session: date | None = None) -> dict[str, list[dict[str, Any]]]:
    """For the combo cards: {combo: [{leg, gate, first_at, first_value, text, ...}]}; {} when nothing or on error.

    Only legs NOT already met at the last close, so a card never calls a standing leg "touched today".
    """
    try:
        with open_store() as store:
            touched = store.legs_touched((session or datetime.now(ET).date()).isoformat())
    except Exception as exc:
        logger.warning("legs touched unavailable: %s", exc)
        return {}
    out = {}
    for combo, legs in touched.items():
        new = [{**t, "text": f"{t['leg']} {t['first_value']} at {_hhmm(t['first_at'])} ET (gate {t['gate']}), intraday"}
               for t in legs if not t["met_at_prior_close"]]
        if new:
            out[combo] = new
    return out


def nightly_close_lines(day: str) -> list[str]:
    """For the nightly report: "HELD: ..." / "FADED: ..." lines for ``day``; [] when nothing flashed.

    The nightly and the last scan slot both run at 16:30 ET in winter, so this does the close check
    itself if the scan has not stored it yet. It never raises: the nightly must not fail over it.
    """
    try:
        with open_store() as store:
            checks = store.close_checks(day)
            flashed = store.events(day, told_only=True)
        if checks or not flashed or day != datetime.now(ET).date().isoformat():
            return [c["line"] for c in checks]
        return list(run_scan().get("close_lines") or [])
    except Exception as exc:
        logger.warning("intraday close lines unavailable: %s", exc)
        return []


def _slot(now_et: datetime) -> datetime:
    return now_et.replace(minute=now_et.minute - now_et.minute % SLOT_MIN, second=0, microsecond=0)


def snapshot_rows(bars, closes, session: date, slot: datetime, source: str,
                  bands: Mapping[str, dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """One INTRADAY row per variable from the bars known at the slot, with the prior close beside it."""
    rows = []
    for var in SCAN_VARS:
        col = _COLUMN[var]
        s = bars[col].dropna()
        if s.empty or slot - s.index[-1] > timedelta(minutes=LIVE_BAR_MAX_AGE_MIN):
            continue
        lo, hi = bars[f"{col}_low"].dropna(), bars[f"{col}_high"].dropna()
        prior = closes[col].dropna()
        band = (bands or {}).get(var) or {}
        rows.append({
            "session_date": session.isoformat(), "slot_at": slot.isoformat(timespec="minutes"), "var_id": var,
            "value": float(s.iloc[-1]), "value_at": s.index[-1].isoformat(timespec="minutes"),
            "session_low": float(lo.min()), "session_low_at": lo.idxmin().isoformat(timespec="minutes"),
            "session_high": float(hi.max()), "session_high_at": hi.idxmax().isoformat(timespec="minutes"),
            "pctile": band.get("unconditional_pctile"), "band": band.get("band"),
            "prior_close": float(prior.iloc[-1]) if len(prior) else None,
            "prior_close_date": prior.index[-1].date().isoformat() if len(prior) else None, "source": source,
        })
    return rows


def run_scan(
    *, dry_run: bool = False, fetch: Callable[[], Mapping[str, Any]] | None = None,
    now_et: datetime | None = None, sender: Callable[..., dict[str, Any]] | None = None,
    store: IntradayStore | None = None,
    daily_loader: Callable[[date], tuple[str | None, dict[str, dict[str, Any]]]] | None = None,
) -> dict[str, Any]:
    """One slot: store the snapshot, log leg touches, flash what is new, then HELD / FADED after the close.

    ``dry_run`` works on a throwaway copy of the store, writes no state file and sends nothing; the
    message it would have sent comes back under ``message``.
    """
    if store is None:
        with open_store(scratch=dry_run) as opened:
            return run_scan(dry_run=dry_run, fetch=fetch, now_et=now_et, sender=sender, store=opened,
                            daily_loader=daily_loader)
    now_et = now_et or datetime.now(ET)
    session, slot = now_et.date(), _slot(now_et)
    day = session.isoformat()
    result: dict[str, Any] = {"date": day, "slot": slot.isoformat(timespec="minutes")}
    window = session_window(session)
    if window is None:
        return {**result, "status": "market_closed"}

    frames = trim_frames((fetch or fetch_scan_frames)(), now_et)
    closes = _daily_closes(frames, session)
    if closes.dropna(subset=["vix", "vxts"]).empty:
        return {**result, "status": "error", "error": "no settled VIX / VIX3M closes from Yahoo"}
    book = LegBook(closes, *(daily_loader or load_daily_readings)(session))

    if slot > window[1]:
        if store.close_checks(day):
            return {**result, "status": "closed"}
        checks = close_check(session, store, book, _daily_closes(frames, session + timedelta(days=1)))
        return {**result, "status": "close_check" if checks else "closed", "close_lines": [c["line"] for c in checks]}

    bars = session_bars(frames, session)
    live = bars[["vix", "vxts", "spx"]].ffill(limit=4).dropna(subset=["vix", "vxts"])
    if live.empty or slot - live.index[-1] > timedelta(minutes=LIVE_BAR_MAX_AGE_MIN):
        return {**result, "status": "no_fresh_data"}

    # Every bar since the last slot, so a leg touched between two slots is still logged.
    last = store.last_slot(day)
    fresh = live if last is None else live[live.index > datetime.fromisoformat(last)]
    if fresh.empty:
        fresh = live.iloc[-1:]
    bands: dict[str, dict[str, Any]] = {}
    table: dict[str, dict[str, Any]] = {}
    for at, bar in fresh.iterrows():
        bands = {v: read_band(v, float(bar[_COLUMN[v]]), closes) for v in ("VIX", "VXTS")}
        table = book.live(session, bands, None if bar["spx"] != bar["spx"] else float(bar["spx"]))
        for combo, row in table.items():
            base_legs = {leg["leg"]: leg["met"] for leg in
                         [*book.base[combo]["legs"], *filter(None, [book.base[combo].get("filter")])]}
            for leg in [*row["legs"], *filter(None, [row.get("filter")])]:
                if leg["met"] and is_intraday_leg(leg):
                    value = leg["value"]
                    store.touch_leg({"session_date": day, "combo": combo, "leg": leg["leg"], "gate": leg["gate"],
                                     "at": at.isoformat(timespec="minutes"),
                                     "value": f"{value:.3f}" if isinstance(value, float) else str(value),
                                     "met_at_prior_close": int(bool(base_legs.get(leg["leg"])))})
    snaps = snapshot_rows(bars, closes, session, slot, "SCAN", bands)
    store.save_snapshots(snaps)

    events = detect_events(store, session, live.index[-1].to_pydatetime(), bands, book, table)
    new = [e for e in events if e["status"] == "NEW"]
    touched = store.legs_touched(day)
    result.update(daily_legs_as_of=book.daily_day, snapshot={s["var_id"]: round(s["value"], 4) for s in snaps},
                  bands={v: b["band"] for v, b in bands.items()}, events=[e["text"] for e in new],
                  held_back=[e["text"] for e in events if e["status"] == "REPEAT_HELD"],
                  legs_touched={c: [t["leg"] for t in ts] for c, ts in touched.items()}, status="no_new_event")
    if new:
        def build(settings: Any, url: str) -> EmailMessage:
            return build_flash_message(new, snaps, touched, book.daily_day, session, settings, url)

        if dry_run:
            from src.macro_intelligence.output.tier_alerts import macro_page_url

            msg = build(SimpleNamespace(sender="dry-run@example.invalid", recipients=("nobody@example.invalid",)),
                        macro_page_url())
            status = "DRY_RUN"
            result["message"] = {"subject": flash_subject(new, session),
                                 "text": msg.get_body(("plain",)).get_content()}
        elif os.environ.get("MINDWEALTH_SKIP_EMAIL") == "1" or os.environ.get("MACRO_INTRADAY_ALERTS_ENABLED", "1") == "0":
            status = "EMAIL_OFF"
        else:
            try:
                result.update((sender or _send)(build))
                status = "SENT"
            except Exception as exc:
                logger.exception("intraday flash email failed")
                status, result["error"] = "ERROR", str(exc)
        for e in new:
            e["status"] = status
        result["status"] = status.lower()
    for e in events:
        store.add_event(e)
    store.conn.commit()
    result["flash"] = flash_from_events(
        [e for e in store.events(day) if e["status"] != "REPEAT_HELD"], session)
    if not dry_run:
        state = load_state()
        state.update(date=day, scan_date=day, flash=result["flash"],
                     updated_at=datetime.now(ET).isoformat(timespec="seconds"))
        snap = compute_snapshot(frames, now_et)
        state["snapshot"] = {k: v for k, v in snap.items() if k != "flash"}
        state.pop("alerted", None)  # dedupe moved to intraday_events
        save_state(state)
    return result


def replay_session(session: date, frames: Mapping[str, Any], store: IntradayStore, **kw: Any) -> list[dict[str, Any]]:
    """Run every slot of a past session as a dry run, each slot seeing only what was known then."""
    window = session_window(session)
    if window is None:
        return []
    out, at = [], window[0] + timedelta(minutes=SLOT_MIN)
    while at <= window[1] + timedelta(minutes=SLOT_MIN):
        out.append(run_scan(dry_run=True, fetch=lambda: frames, now_et=at, store=store, **kw))
        at += timedelta(minutes=SLOT_MIN)
    return out


def backfill_snapshots(store: IntradayStore, frames: Mapping[str, Any], now_et: datetime | None = None) -> dict[str, int]:
    """Fill past sessions from Yahoo's 60 days of 5-minute bars. Snapshots only: no touches, no flashes."""
    now_et = now_et or datetime.now(ET)
    days = sorted({ts.date() for ts in frames["vix3m_5m"].index if ts.date() < now_et.date()})
    out = {}
    for day in days:
        window = session_window(day)
        if window is None:
            continue
        closes, bars = _daily_closes(frames, day), session_bars(frames, day)
        rows, at = [], window[0] + timedelta(minutes=SLOT_MIN)
        while at <= window[1]:
            known = bars[bars.index <= at]
            if len(known):
                rows += snapshot_rows(known, closes, day, at, "BACKFILL_5M")
            at += timedelta(minutes=SLOT_MIN)
        out[day.isoformat()] = store.save_snapshots(rows)
    return out

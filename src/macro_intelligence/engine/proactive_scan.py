"""Runic proactive scan (W40, Rohit WhatsApp 15 Nov 2026).

Rohit: "a key intention of the runic agent was to find intra and inter asset historical relationships
proactively without us needing to define it, and then publish the most interesting one from time to time"
... "perhaps an initial sort before the hard computation kicks in".

Two stages, no pattern is hand-defined:

1. Cheap prefilter. Every single series in the universe and every pair ratio of the price series gets the
   same feature set (5/21/63/252-day change, distance from the 1-year high/low, drawdown from the all-time
   high for single series, 21-day volatility vs its 1-year norm). A feature is flagged when today is in its
   extreme 1% or is the most extreme reading in >= 5 years ("worst since YEAR").
2. Analog study on flagged items only. Past episodes beyond a threshold (the less extreme of today's value
   and the 2nd/98th percentile; 63 trading days quiet between episodes), forward 1M/3M/6M change of the same
   series vs its unconditional base, scored on rarity, edge and consistency. Low-n (3-7 episodes) is shown
   with a flag, never dropped (Rohit 7 Nov). Correlated findings are merged into themes.

A finding is publishable when its best horizon's |t| >= 2.4 (2.0 with a Bonferroni adjustment for picking
the best of three horizons). Publishing cadence (scan_findings table): a theme is published at most once
per 28 days, at most 2 new themes per 7 days. History is context, not a forecast.
"""

from __future__ import annotations

import itertools
import json
import logging
import math
import pickle
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

UNIVERSE: dict[str, str] = {
    "SPY": "S&P 500", "QQQ": "Nasdaq 100", "IWM": "Russell 2000", "RSP": "S&P 500 equal weight", "MDY": "S&P midcap",
    "XLK": "Technology", "XLF": "Financials", "XLE": "Energy", "XLV": "Health care", "XLY": "Consumer discretionary",
    "XLP": "Consumer staples", "XLI": "Industrials", "XLB": "Materials", "XLU": "Utilities", "SMH": "Semiconductors",
    "KRE": "Regional banks", "XHB": "Homebuilders",
    "EFA": "Developed ex-US", "EEM": "Emerging markets", "EWJ": "Japan", "FXI": "China large-cap", "INDA": "India",
    "TLT": "Long Treasuries", "IEF": "7-10y Treasuries", "SHY": "1-3y Treasuries", "HYG": "High yield",
    "LQD": "IG credit", "TIP": "TIPS",
    "GLD": "Gold", "SLV": "Silver", "CL=F": "WTI crude", "HG=F": "Copper", "DBA": "Agriculture",
    "DX-Y.NYB": "US dollar index", "JPY=X": "USD/JPY", "EURUSD=X": "EUR/USD", "BTC-USD": "Bitcoin",
    "^VIX": "VIX", "^TNX": "10y Treasury yield",
    # [W49] Rohit 15 Nov: NVDA relative value vs SOXX, NDX and the S&P 500.
    "SOXX": "Semiconductors (SOXX)", "^NDX": "Nasdaq 100 index",
    "NVDA": "NVIDIA", "AAPL": "Apple", "MSFT": "Microsoft", "AMZN": "Amazon", "GOOGL": "Alphabet",
    "META": "Meta", "TSLA": "Tesla",
}
# Single stocks are paired only with benchmarks (never stock vs stock: 7 stocks x 6 benchmarks = 42 ratios).
STOCKS = {"NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA"}
STOCK_BENCH = ["SPY", "QQQ", "^NDX", "SOXX", "SMH", "XLK"]
# Near-copies of QQQ / SMH: used as stock benchmarks only, kept out of the general pair grid.
BENCH_ONLY = {"^NDX", "SOXX"}
LEVEL_SERIES = {"^VIX", "^TNX"}  # changes in level, never ratios
NO_RATIO = LEVEL_SERIES | {"DX-Y.NYB", "JPY=X", "EURUSD=X"}  # FX vs an equity has no meaning as a ratio
MACRO_VARS = {"HY": "High-yield spread (bps)", "NFCI": "Chicago Fed NFCI", "CURVE": "2s10s curve",
              "CAPE": "Shiller CAPE", "GSR": "Gold/silver ratio"}
BENCH = {"SPY"}
HORIZONS = {"1M": 21, "3M": 63, "6M": 126}
COOLDOWN = 63
MIN_HIST_YEARS = 8
PCT_CUT = 0.01
MIN_YEARS_SINCE = 5.0
T_GATE = 2.4
LOW_N = 8
MIN_EPISODES = 3
THEME_CORR = 0.6
PATH_PRE, PATH_POST = 63, 84
REPUBLISH_DAYS = 28
MAX_PUBLISH_PER_WEEK = 2
US_CLOSE_UTC = (21, 15)

FEATURE_TEXT = {
    "ret5": "5-day change", "ret10": "10-day change", "ret21": "21-day change", "ret63": "63-day change", "ret252": "1-year change",
    "off_hi252": "distance below the 1-year high", "off_lo252": "distance above the 1-year low",
    "dd_ath": "drawdown from the all-time high", "vol21_ratio": "21-day volatility vs its 1-year norm",
    "chg5": "5-day change", "chg21": "21-day change", "chg63": "63-day change", "lvl": "level",
}


# ── data ──────────────────────────────────────────────────────────────────────

def _cache_path() -> Path:
    from src.macro_intelligence.config import db_path

    return db_path().parent / "proactive_scan_prices.pkl"


def load_prices(refresh: bool = True) -> pd.DataFrame:
    """Daily closes for UNIVERSE since 1985 (yfinance, adjusted). Falls back to the cached copy."""
    cache = _cache_path()
    cached = None
    if cache.exists():
        try:
            cached = pickle.loads(cache.read_bytes())
        except Exception:  # pragma: no cover - corrupt cache
            cached = None
    fresh_today = cache.exists() and datetime.fromtimestamp(cache.stat().st_mtime).date() == datetime.now().date()
    if cached is not None and set(UNIVERSE) - set(cached.columns):
        fresh_today = False  # universe grew since the cache was written
    if cached is not None and (not refresh or fresh_today):
        return cached
    try:
        import yfinance as yf

        d = yf.download(list(UNIVERSE), start="1985-01-01", progress=False, auto_adjust=True, threads=True)["Close"]
        d = d.dropna(how="all")
        if d.empty or "SPY" not in d:
            raise RuntimeError("empty yfinance download")
        cache.write_bytes(pickle.dumps(d))
        return d
    except Exception as exc:
        if cached is not None:
            logger.warning("proactive scan: yfinance download failed (%s); using cached prices", exc)
            return cached
        raise


def _session_cutoff(as_of: str) -> pd.Timestamp:
    """Last date whose US close is final. The nightly runs at 21:30 UTC (after the US close, 16:30 ET in winter); before 28 Nov 2026 it ran at 18:00 UTC, mid-session."""
    d = pd.Timestamp(as_of)
    now = datetime.now(timezone.utc)
    if d.date() >= now.date() and (now.hour, now.minute) < US_CLOSE_UTC:
        return d - pd.Timedelta(days=1)
    return d


def _macro_series(index: pd.DatetimeIndex) -> dict[str, pd.Series]:
    from src.macro_intelligence.db.connection import get_connection

    out = {}
    with get_connection() as conn:
        for v in MACRO_VARS:
            rows = conn.execute(
                "SELECT date, raw_value FROM daily_readings WHERE var_id=? AND raw_value IS NOT NULL "
                "AND date <= ? ORDER BY date", (v, str(index[-1].date())),
            ).fetchall()
            if not rows:
                continue
            s = pd.Series([float(r["raw_value"]) for r in rows], index=pd.to_datetime([r["date"] for r in rows]))
            s = s[~s.index.duplicated(keep="last")]
            if v == "HY":
                s = s.where(s > 50, s * 100)
            out[v] = s.reindex(index).ffill(limit=10).dropna()
    return out


def build_series(px: pd.DataFrame, include_macro: bool = True) -> dict[str, tuple[pd.Series, bool, str]]:
    series: dict[str, tuple[pd.Series, bool, str]] = {}
    for c in px.columns:
        if c in UNIVERSE:
            series[c] = (px[c].dropna(), c in LEVEL_SERIES, UNIVERSE[c])
    if include_macro:
        try:
            for v, s in _macro_series(px.index).items():
                series[f"M:{v}"] = (s, True, MACRO_VARS[v])
        except Exception as exc:  # macro vars are optional context
            logger.warning("proactive scan: macro series unavailable: %s", exc)
    legs = [c for c in px.columns if c in UNIVERSE and c not in NO_RATIO | STOCKS | BENCH_ONLY]
    pairs = list(itertools.combinations(legs, 2))
    pairs += [(a, b) for a in STOCKS if a in px.columns for b in STOCK_BENCH if b in px.columns]
    for a, b in pairs:
        r = (px[a] / px[b]).dropna()
        if len(r) > MIN_HIST_YEARS * 252:
            series[f"{a}/{b}"] = (r, False, f"{UNIVERSE[a]} vs {UNIVERSE[b]}")
    return series


# ── stage 1 ───────────────────────────────────────────────────────────────────

def features(s: pd.Series, is_level: bool = False, is_ratio: bool = False) -> dict[str, pd.Series]:
    s = s.dropna()
    f: dict[str, pd.Series] = {}
    if is_level:
        for n in (5, 21, 63):
            f[f"chg{n}"] = s - s.shift(n)
        f["lvl"] = s
        return f
    lp = np.log(s)
    for n in (5, 10, 21, 63, 252):
        f[f"ret{n}"] = np.exp(lp - lp.shift(n)) - 1
    hi, lo = s.rolling(252).max(), s.rolling(252).min()
    f["off_hi252"] = s / hi - 1
    f["off_lo252"] = s / lo - 1
    if not is_ratio:
        f["dd_ath"] = s / s.cummax() - 1  # ratios trend for decades; their ATH drawdown is not a rare event
    r = lp.diff()
    f["vol21_ratio"] = r.rolling(21).std() / r.rolling(252).std()
    return f


def _since_more_extreme(x: pd.Series, side: str) -> pd.Timestamp | None:
    v = x.iloc[-1]
    past = x.iloc[:-21] if len(x) > 21 else x.iloc[:0]  # ignore the current streak
    m = past <= v if side == "low" else past >= v
    return m[m].index[-1] if m.any() else None


def prefilter(name: str, s: pd.Series, is_level: bool, cutoff: pd.Timestamp) -> list[dict[str, Any]]:
    out = []
    for fn, x in features(s, is_level, "/" in name).items():
        x = x.replace([np.inf, -np.inf], np.nan).dropna()
        if len(x) < MIN_HIST_YEARS * 252 or x.index[-1] < cutoff - pd.Timedelta(days=5):
            continue
        pct = float((x <= x.iloc[-1]).mean())
        side = "low" if pct <= 0.5 else "high"
        tail = pct if side == "low" else 1 - pct + 1 / len(x)
        if (fn == "off_hi252" and side == "high") or (fn == "off_lo252" and side == "low"):
            continue  # being at a 1-year high (or low) is common; only the far side is rare
        since = _since_more_extreme(x, side)
        end = since if since is not None else x.index[0]
        yrs = (x.index[-1] - end).days / 365.25
        if tail <= PCT_CUT or yrs >= MIN_YEARS_SINCE:
            out.append(dict(series=name, feature=fn, value=float(x.iloc[-1]), pctile=pct, side=side, tail=tail,
                            since=since, years_since=yrs, hist_start=x.index[0]))
    return out


# ── stage 2 ───────────────────────────────────────────────────────────────────

def episodes(x: pd.Series, thr: float, side: str, cooldown: int = COOLDOWN) -> list[int]:
    trig = (x <= thr) if side == "low" else (x >= thr)
    eps, last = [], -10**9
    for i in np.flatnonzero(trig.values):
        if i - last > cooldown:
            eps.append(int(i))
        last = i
    return eps


def _fwd(s: pd.Series, n: int, is_level: bool) -> pd.Series:
    return (s.shift(-n) - s) if is_level else (s.shift(-n) / s - 1)


def analog_study(s: pd.Series, x: pd.Series, side: str, thr: float, is_level: bool) -> tuple[pd.DataFrame, dict, list[int]]:
    s = s.reindex(x.index).ffill()
    eps = episodes(x, thr, side)
    cur = len(x) - 1
    hist = [i for i in eps if i + 21 <= cur and cur - i > COOLDOWN]  # the live episode is not history
    rows = []
    for i in hist:
        r = {"date": x.index[i], "trigger": float(x.iloc[i])}
        for h, n in HORIZONS.items():
            r[h] = (float(s.iloc[i + n] - s.iloc[i]) if is_level else float(s.iloc[i + n] / s.iloc[i] - 1)) if i + n <= cur else np.nan
        rows.append(r)
    base = {h: _fwd(s, n, is_level).dropna() for h, n in HORIZONS.items()}
    return pd.DataFrame(rows), base, hist


def horizon_stats(ep: pd.DataFrame, base: dict) -> dict[str, dict[str, Any]]:
    out = {}
    for h in HORIZONS:
        v = ep[h].dropna() if not ep.empty else pd.Series(dtype=float)
        b = base[h]
        if len(v) == 0 or len(b) < 100:
            out[h] = {"n": int(len(v)), "avg": None, "median": None, "base": float(b.mean()) if len(b) else None,
                      "t": None, "hit": None, "worst": None, "best": None}
            continue
        edge = float(v.mean() - b.mean())
        t = edge / (float(b.std()) / math.sqrt(len(v))) if b.std() > 0 else 0.0
        hit = float((np.sign(v - b.mean()) == np.sign(edge)).mean()) if edge else 0.5
        out[h] = {"n": int(len(v)), "avg": float(v.mean()), "median": float(v.median()), "base": float(b.mean()),
                  "t": float(t), "hit": hit, "worst": float(v.min()), "best": float(v.max())}
    return out


def score_finding(stats: dict, years_since: float, eras: int) -> tuple[float, str] | None:
    best = None
    rarity = min(math.log1p(years_since) / math.log1p(20), 1.0)
    for h, st in stats.items():
        if st["t"] is None or st["n"] < MIN_EPISODES:
            continue
        sc = 0.50 * rarity + 0.30 * min(abs(st["t"]), 3) / 3 + 0.20 * max(st["hit"] - 0.5, 0) * 2
        if st["n"] < LOW_N:
            sc *= 0.85  # LOW-N: shown with a flag, mild penalty, never dropped
        if eras < 3:
            sc *= 0.75  # SINGLE-ERA: cases bunched in fewer than 3 three-year buckets
        if best is None or sc > best[0]:
            best = (sc, h)
    return best


def avg_path(s: pd.Series, x: pd.Series, hist: list[int], is_level: bool) -> dict[str, Any]:
    """Ned Davis style: each episode indexed to 100 at the event, -3M..+4M; plus the live path to today."""
    s = s.reindex(x.index).ffill()
    paths = []
    for i in hist:
        if i - PATH_PRE < 0:
            continue
        seg = s.iloc[i - PATH_PRE: i + PATH_POST + 1]
        v = (seg - s.iloc[i] + 100) if is_level else (seg / s.iloc[i] * 100)
        paths.append(pd.Series(v.values, index=range(-PATH_PRE, -PATH_PRE + len(seg))))
    days = list(range(-PATH_PRE, PATH_POST + 1, 3))
    if paths:
        df = pd.concat(paths, axis=1)
        avg = df.mean(axis=1)
        avg_pts = [{"day": d, "value": round(float(avg.loc[d]), 2)} for d in days if d in avg.index and pd.notna(avg.loc[d])]
    else:
        avg_pts = []
    cur = s.iloc[-PATH_PRE - 1:]
    cur_v = (cur - cur.iloc[-1] + 100) if is_level else (cur / cur.iloc[-1] * 100)
    cur_pts = [{"day": d, "value": round(float(cur_v.iloc[d - 1]), 2)} for d in range(-PATH_PRE, 1, 3)]
    if cur_pts[-1]["day"] != 0:
        cur_pts.append({"day": 0, "value": 100.0})
    return {"n_paths": len(paths), "average": avg_pts, "current": cur_pts,
            "note": "Each past episode indexed to 100 on its event date; current path indexed to 100 today."}


# ── text ──────────────────────────────────────────────────────────────────────

def _fmt_val(feature: str, value: float, is_level: bool) -> str:
    if feature == "vol21_ratio":
        return f"{value:.2f}x"
    if is_level:
        return f"{value:+.2f}" if feature != "lvl" else f"{value:.2f}"
    return f"{value * 100:+.1f}%"


def _fmt_chg(v: float | None, is_level: bool) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/a"
    return f"{v:+.2f}" if is_level else f"{v * 100:+.1f}%"


def _describe(name: str, label: str, feature: str, value: float, is_level: bool) -> str:
    legs = name.split("/")
    a = UNIVERSE.get(legs[0], label)
    rel = f" relative to {UNIVERSE.get(legs[1], legs[1])}" if len(legs) == 2 else ""
    if len(legs) == 1:
        a = label
    if feature.startswith("ret"):
        n = feature[3:]
        word = "rose" if value > 0 else "fell"
        return f"{a} {word} {abs(value) * 100:.1f}%{rel} over {n} trading days"
    if feature.startswith("chg"):
        n = feature[3:]
        word = "rose" if value > 0 else "fell"
        return f"{a} {word} {abs(value):.2f}{rel} over {n} trading days"
    if feature == "off_hi252":
        return f"{a}{rel} is {abs(value) * 100:.1f}% below its 1-year high"
    if feature == "off_lo252":
        return f"{a}{rel} is {value * 100:.1f}% above its 1-year low"
    if feature == "dd_ath":
        return f"{a} is {abs(value) * 100:.1f}% below its all-time high"
    if feature == "vol21_ratio":
        return f"{a}{rel} 21-day volatility is {value:.2f}x its 1-year norm"
    return f"{a}{rel} {FEATURE_TEXT.get(feature, feature)} at {value:.2f}"


def _since_text(since: pd.Timestamp | None, hist_start: pd.Timestamp) -> str:
    if since is None:
        return f"the most extreme reading in the data (since {hist_start.strftime('%b %Y')})"
    return f"the most extreme since {since.strftime('%b %Y')}"


def _caveats(card: dict[str, Any]) -> list[str]:
    out = []
    h = card["horizon"]
    st = card["stats"][h]
    if card["low_n"]:
        out.append(f"LOW-N: only {card['n_episodes']} past cases; read the episode list, not the average.")
    if card["single_era"]:
        yrs = sorted({e["date"][:4] for e in card["episodes"]})
        out.append(f"SINGLE-ERA: past cases bunch in {', '.join(yrs)}.")
    if st["avg"] is not None and st["median"] is not None:
        edge, med_edge = st["avg"] - st["base"], st["median"] - st["base"]
        if np.sign(edge) != np.sign(med_edge) or abs(edge - med_edge) > abs(edge) / 2:
            ext = max(card["episodes"], key=lambda e: abs((e.get(h) or 0) - st["base"]))
            out.append(f"Average leans on one case ({ext['date']}, {_fmt_chg(ext.get(h), card['is_level'])}); "
                       f"median is {_fmt_chg(st['median'], card['is_level'])}.")
    others = {hh: sv["t"] for hh, sv in card["stats"].items() if hh != h and sv.get("t") is not None}
    if others and all(abs(t) < 1 for t in others.values()):
        out.append(f"Edge shows at {h} only (" + ", ".join(f"{hh} t {t:.1f}" for hh, t in others.items()) + ").")
    out.append("History is context, not a forecast.")
    return out


# ── run ───────────────────────────────────────────────────────────────────────

def _jsonable(v: Any) -> Any:
    if isinstance(v, (pd.Timestamp, datetime)):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, (np.floating, float)):
        return None if math.isnan(float(v)) else round(float(v), 6)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


# Series always published as their own card when they pass the gate (Technology vs the S&P 500; the ratio is
# keyed SPY/XLK or XLK/SPY depending on build order).
PINNED_SERIES = ("SPY/XLK", "XLK/SPY")


def seasonality(s: pd.Series, is_level: bool, data_date: pd.Timestamp, horizon: int = 21) -> dict[str, Any] | None:
    """Same-calendar-month test: next-1M change when starting in today's calendar month, one average per
    year (overlapping days of one year are not independent), against the same figure over all months."""
    fwd = (s.shift(-horizon) - s) if is_level else (s.shift(-horizon) / s - 1)
    fwd = fwd.replace([np.inf, -np.inf], np.nan).dropna()
    if len(fwd) < 5 * 252:
        return None
    by_year = fwd[fwd.index.month == data_date.month].groupby(fwd[fwd.index.month == data_date.month].index.year).mean()
    if len(by_year) < 5:
        return None
    month = data_date.strftime("%B")
    out = {"month": month, "n_years": int(len(by_year)), "avg": float(by_year.mean()),
           "up_share": float((by_year > 0).mean()), "all_avg": float(fwd.mean()),
           "all_up_share": float((fwd > 0).mean())}
    out["text"] = (f"Seasonality: starting in {month}, the next 1M change averaged {_fmt_chg(out['avg'], is_level)} "
                   f"over {out['n_years']} years (up in {out['up_share'] * 100:.0f}% of years) against "
                   f"{_fmt_chg(out['all_avg'], is_level)} on all days (up {out['all_up_share'] * 100:.0f}%).")
    return {k: _jsonable(v) if k != "text" else v for k, v in out.items()}


def scan(as_of: str | None = None, px: pd.DataFrame | None = None, top: int = 5,
         include_macro: bool = True) -> dict[str, Any]:
    """Run both stages and return finding cards (JSON-ready). Does not write anything."""
    as_of = as_of or datetime.now().strftime("%Y-%m-%d")
    cutoff = _session_cutoff(as_of)
    px = load_prices() if px is None else px
    # US trading days only: keep rows where SPY traded BEFORE filling (BTC trades weekends; filling
    # first would turn weekends into fake sessions and stretch every N-day window).
    px = px[px["SPY"].notna()].ffill(limit=3)
    px = px[px.index <= cutoff]
    data_date = px.index[-1]
    series = build_series(px, include_macro)

    flagged: list[dict[str, Any]] = []
    n_features = 0
    for k, (s, lvl, _lab) in series.items():
        fl = prefilter(k, s, lvl, data_date)
        n_features += len(features(s, lvl, "/" in k))
        flagged += fl

    cands = []
    for f in flagged:
        s, lvl, lab = series[f["series"]]
        x = features(s, lvl, "/" in f["series"])[f["feature"]].replace([np.inf, -np.inf], np.nan).dropna()
        q = float(x.quantile(0.02 if f["side"] == "low" else 0.98))
        thr = max(f["value"], q) if f["side"] == "low" else min(f["value"], q)
        ep, base, hist = analog_study(s, x, f["side"], thr, lvl)
        if len(ep) < MIN_EPISODES:
            continue
        eras = len({d.year // 3 for d in ep["date"]})
        stats = horizon_stats(ep, base)
        best = score_finding(stats, f["years_since"], eras)
        if not best:
            continue
        sc, h = best
        t = stats[h]["t"]
        cands.append(dict(f, label=lab, is_level=lvl, threshold=thr, ep=ep, hist=hist, stats=stats, eras=eras,
                          score=sc, horizon=h, publishable=abs(t) >= T_GATE,
                          rank_score=sc * (1.0 if len(f["series"].split("/")) == 1 or set(f["series"].split("/")) & BENCH else 0.85)))
    cands.sort(key=lambda c: c["rank_score"], reverse=True)

    def chg(name: str) -> pd.Series:
        s, lvl, _ = series[name]
        return (s.diff() if lvl else np.log(s).diff()).iloc[-252:]

    themes: list[dict[str, Any]] = []
    seen = set()
    for c in cands:
        if not c["publishable"] or c["series"] in seen:
            continue
        seen.add(c["series"])
        for th in themes:
            if set(c["series"].split("/")) == set(th["head"]["series"].split("/")):
                th["members"].append(c["series"]); break
            j = pd.concat([chg(c["series"]), chg(th["head"]["series"])], axis=1).dropna()
            if len(j) > 100 and abs(float(j.corr().iloc[0, 1])) > THEME_CORR:
                th["members"].append(c["series"]); break
        else:
            themes.append({"head": c, "members": [c["series"]], "cands": []})
            continue
        th["cands"].append(c)
    # Headline: prefer a single series or an S&P 500-relative member when it scores within 20% of the head
    # (Ned Davis frames it as Technology vs the S&P 500, not Developed ex-US vs Semiconductors).
    for th in themes:
        head = th["head"]
        if len(head["series"].split("/")) == 1 or set(head["series"].split("/")) & BENCH:
            continue
        alt = [c for c in th.get("cands", []) if (len(c["series"].split("/")) == 1 or set(c["series"].split("/")) & BENCH)
               and c["score"] >= 0.8 * head["score"]]
        if alt:
            th["head"] = max(alt, key=lambda c: c["score"])
            th["members"].remove(th["head"]["series"])
            th["members"].insert(0, th["head"]["series"])

    def make_card(rank: int, th: dict[str, Any], pinned: bool = False) -> dict[str, Any]:
        c = th["head"]
        s, lvl, lab = series[c["series"]]
        x = features(s, lvl, "/" in c["series"])[c["feature"]].replace([np.inf, -np.inf], np.nan).dropna()
        h = c["horizon"]
        st = c["stats"][h]
        eps = [{"date": e["date"].strftime("%Y-%m-%d"), "trigger": _jsonable(e["trigger"]),
                **{hh: _jsonable(e[hh]) for hh in HORIZONS}} for _, e in c["ep"].iterrows()]
        legs = c["series"].split("/")
        card = {
            "rank": rank,
            "theme_key": f"{c['series']}|{c['feature']}",
            "series": c["series"],
            "label": lab,
            "legs": [{"ticker": t, "name": UNIVERSE.get(t, MACRO_VARS.get(t.replace('M:', ''), t))} for t in legs],
            "kind": "ratio" if len(legs) == 2 else ("macro" if c["series"].startswith("M:") else "single"),
            "feature": c["feature"],
            "feature_label": FEATURE_TEXT.get(c["feature"], c["feature"]),
            "is_level": lvl,
            "value": _jsonable(c["value"]),
            "value_fmt": _fmt_val(c["feature"], c["value"], lvl),
            "pctile": round(c["pctile"] * 100, 2),
            "side": c["side"],
            "since": _jsonable(c["since"]) if c["since"] is not None else None,
            "years_since": round(c["years_since"], 1),
            "history_start": _jsonable(c["hist_start"]),
            "threshold": _jsonable(c["threshold"]),
            "threshold_fmt": _fmt_val(c["feature"], c["threshold"], lvl),
            "n_episodes": int(len(c["ep"])),
            "eras": int(c["eras"]),
            "low_n": len(c["ep"]) < LOW_N,
            "single_era": c["eras"] < 3,
            "horizon": h,
            "stats": {hh: {k: _jsonable(v) for k, v in sv.items()} for hh, sv in c["stats"].items()},
            "score": round(c["score"], 3),
            "theme_n": len(th["members"]),
            "theme_members": th["members"][:12],
            "episodes": eps,
            "path": avg_path(s, x, c["hist"], lvl),
        }
        what = _describe(c["series"], lab, c["feature"], c["value"], lvl)
        card["headline"] = (
            f"{what}, {_since_text(c['since'], c['hist_start'])}. In {card['n_episodes']} past cases beyond "
            f"{card['threshold_fmt']}, the {'ratio' if card['kind'] == 'ratio' else 'series'} averaged "
            f"{_fmt_chg(st['avg'], lvl)} over the next {h} (all days: {_fmt_chg(st['base'], lvl)}; "
            f"median {_fmt_chg(st['median'], lvl)}; {st['hit'] * 100:.0f}% of cases on that side)."
        )
        card["pinned"] = pinned
        if pinned and c["series"] == "SPY/XLK" and c["feature"] == "ret21":
            # Rohit / Ned Davis frame it as Technology vs the S&P 500, not the S&P 500 vs Technology.
            card["headline"] = card["headline"].replace(
                what, _describe("XLK/SPY", lab, "ret21", 1 / (1 + c["value"]) - 1, False), 1)
            card["headline"] = card["headline"].replace(
                "the ratio averaged", "the S&P 500 / Technology ratio (up = Technology weaker) averaged", 1)
        season = seasonality(s, lvl, data_date)
        card["seasonality"] = season
        if season:
            card["headline"] += " " + season["text"]
        card["caveats"] = _caveats(card)
        return card

    cards = [make_card(r, th) for r, th in enumerate(themes[:top], 1)]
    # [W50] Rohit 15-16 Nov: the Technology vs S&P 500 oversold case must be published by itself, with its
    # own analog history, even when it is only a member of a bigger theme (semis vs staples on 5 Nov 2026).
    heads = {th["head"]["series"] for th in themes[:top]}
    for ps in PINNED_SERIES:
        cand = next((c for c in cands if c["series"] == ps and c["publishable"]), None)
        if cand and ps not in heads:
            cards.append(make_card(len(cards) + 1, {"head": cand, "members": [ps], "cands": [cand]}, pinned=True))

    return {
        "as_of": as_of,
        "data_date": data_date.strftime("%Y-%m-%d"),
        "universe": {"series": len(series), "features": n_features, "flagged": len(flagged),
                     "studied": len(cands), "publishable": sum(1 for c in cands if c["publishable"]),
                     "themes": len(themes)},
        "method": (
            f"Stage 1 flags any series or pair ratio whose feature is in its extreme {PCT_CUT * 100:.0f}% or most "
            f"extreme in {MIN_YEARS_SINCE:.0f}+ years. Stage 2 studies past episodes ({COOLDOWN} trading days apart) "
            f"and their 1M/3M/6M forward change vs all days. Publishable when |t| >= {T_GATE} on the best horizon; "
            f"3-{LOW_N - 1} episodes carry a LOW-N flag."
        ),
        "findings": cards,
        "watch": _safe_watch(px),
    }


# ── [W49] relative-value speed watch ─────────────────────────────────────────
# Rohit 15 Nov 2026: "rv of nvda versus soxx, versus ndx and versus s and p ... a simple metric is how fast
# has something important risen or fallen ... fast = change in price / change in time".

WATCH_RV = {"NVDA": ["SOXX", "^NDX", "SPY"]}
SPEED_LOOKBACKS = (1, 5, 10, 21, 63)
RECENT_DAYS = 6


def _speed_row(x: pd.Series, n: int) -> dict[str, Any]:
    """Today's N-day change of x as speed (% per trading day), its percentile and 'most extreme since'."""
    r = (x / x.shift(n) - 1).dropna()
    v = float(r.iloc[-1])
    pct = float((r <= v).mean())
    side = "low" if pct <= 0.5 else "high"
    since = _since_more_extreme(r, side) if n > 1 else _since_more_extreme_1d(r, side)
    end = since if since is not None else r.index[0]
    return {
        "lookback": n, "change": round(v, 6), "speed_pct_per_day": round(v / n * 100, 3),
        "zscore": round((v - float(r.mean())) / float(r.std()), 2) if r.std() > 0 else None,
        "pctile": round(pct * 100, 2), "side": side, "tail": min(pct, 1 - pct + 1 / len(r)),
        "since": since.strftime("%Y-%m-%d") if since is not None else None,
        "years_since": round((r.index[-1] - end).days / 365.25, 1),
        "history_start": r.index[0].strftime("%Y-%m-%d"),
    }


def _since_more_extreme_1d(r: pd.Series, side: str) -> pd.Timestamp | None:
    v = r.iloc[-1]
    past = r.iloc[:-1]
    m = past <= v if side == "low" else past >= v
    return m[m].index[-1] if m.any() else None


def _rv_analog(ratio: pd.Series, n: int, side: str, value: float, abs_px: pd.Series) -> dict[str, Any]:
    x = (ratio / ratio.shift(n) - 1).dropna()
    q = float(x.quantile(0.02 if side == "low" else 0.98))
    thr = max(value, q) if side == "low" else min(value, q)
    ep, base, hist = analog_study(ratio, x, side, thr, False)
    stats = horizon_stats(ep, base)
    absr = abs_px.reindex(x.index).ffill()
    eps = []
    for i, (_, e) in zip(hist, ep.iterrows()):
        row = {"date": e["date"].strftime("%Y-%m-%d"), "trigger": _jsonable(e["trigger"]),
               **{h: _jsonable(e[h]) for h in HORIZONS}}
        for h, k in HORIZONS.items():
            row[f"abs_{h}"] = _jsonable(absr.iloc[i + k] / absr.iloc[i] - 1) if i + k < len(absr) else None
        eps.append(row)
    return {"lookback": n, "threshold": round(thr, 6), "n_episodes": len(ep), "low_n": len(ep) < LOW_N,
            "eras": len({d.year // 3 for d in ep["date"]}) if len(ep) else 0,
            "stats": {h: {k: _jsonable(v) for k, v in sv.items()} for h, sv in stats.items()},
            "episodes": eps}


def relative_value_watch(px: pd.DataFrame, watch: dict[str, list[str]] | None = None) -> list[dict[str, Any]]:
    """Per watched stock: speed table vs each benchmark (and alone), analogs on today's most extreme lookback,
    and the last few sessions so a crash-and-rebound like 20-23 Nov 2026 is visible."""
    out = []
    for tk, benches in (watch or WATCH_RV).items():
        if tk not in px:
            continue
        stock = px[tk].dropna()
        for b in [None, *benches]:
            if b is not None and b not in px:
                continue
            ratio = stock if b is None else (stock / px[b]).dropna()
            if len(ratio) < MIN_HIST_YEARS * 252:
                continue
            rows = [_speed_row(ratio, n) for n in SPEED_LOOKBACKS]
            fastest = min(rows, key=lambda r: r["tail"])
            analog = _rv_analog(ratio, fastest["lookback"], fastest["side"], fastest["change"], stock)
            recent = []
            r1 = (ratio / ratio.shift(1) - 1).dropna()
            tail = ratio.iloc[-(RECENT_DAYS + 1):]
            for d, v0, v1 in zip(tail.index[1:], tail.values[:-1], tail.values[1:]):
                recent.append({"date": d.strftime("%Y-%m-%d"), "ratio": round(float(v1), 6),
                               "day_change": round(float(v1 / v0 - 1), 6),
                               "day_pctile": round(float((r1.loc[:d] <= (v1 / v0 - 1)).mean()) * 100, 2),
                               "stock_close": round(float(stock.loc[d]), 2) if d in stock.index else None})
            name = UNIVERSE.get(tk, tk) if b is None else f"{UNIVERSE.get(tk, tk)} vs {UNIVERSE.get(b, b)}"
            st = analog["stats"]
            fr = fastest
            word = "rose" if fr["change"] > 0 else "fell"
            since_txt = f"most extreme since {fr['since'][:7]}" if fr["since"] else \
                f"most extreme in the data (since {fr['history_start'][:4]})"
            head = (f"{name}: {word} {abs(fr['change']) * 100:.1f}% over {fr['lookback']} trading day"
                    f"{'s' if fr['lookback'] > 1 else ''} ({fr['speed_pct_per_day']:+.2f}% a day), {since_txt}.")
            best_h = max((h for h in HORIZONS if st[h]["t"] is not None), key=lambda h: abs(st[h]["t"]), default=None)
            if best_h:
                sh = st[best_h]
                head += (f" After {analog['n_episodes']} past cases, the {'ratio' if b else 'stock'} averaged "
                         f"{_fmt_chg(sh['avg'], False)} over {best_h} (all days {_fmt_chg(sh['base'], False)}, "
                         f"median {_fmt_chg(sh['median'], False)}, t {sh['t']:.1f}).")
            caveats = []
            if analog["low_n"]:
                caveats.append(f"LOW-N: {analog['n_episodes']} past cases; read the episodes, not the average.")
            if best_h is None or abs(st[best_h]["t"]) < T_GATE:
                caveats.append(f"No forward edge at the publish gate (|t| < {T_GATE}): watch list, not a card.")
            caveats.append("History is context, not a forecast.")
            out.append({"ticker": tk, "benchmark": b, "series": tk if b is None else f"{tk}/{b}", "label": name,
                        "speed": rows, "fastest": fastest, "analog": analog, "recent": recent,
                        "headline": head, "caveats": caveats,
                        "publishable": bool(best_h and abs(st[best_h]["t"]) >= T_GATE)})
    return out


def _safe_watch(px: pd.DataFrame) -> list[dict[str, Any]]:
    try:
        return relative_value_watch(px)
    except Exception as exc:  # the watch list must never break the scan
        logger.warning("relative value watch failed: %s", exc)
        return []


# ── persistence + cadence ─────────────────────────────────────────────────────

_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS scan_findings (
    run_date TEXT NOT NULL,
    data_date TEXT,
    rank INTEGER NOT NULL,
    theme_key TEXT NOT NULL,
    series TEXT NOT NULL,
    feature TEXT NOT NULL,
    members TEXT,
    score REAL,
    published INTEGER DEFAULT 0,
    card_json TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (run_date, theme_key)
);
CREATE INDEX IF NOT EXISTS idx_scan_findings_pub ON scan_findings(published, run_date);
CREATE TABLE IF NOT EXISTS scan_watch (
    run_date TEXT NOT NULL,
    series TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (run_date, series)
);
"""


def ensure_table(conn) -> None:
    conn.executescript(_TABLE_SQL)


def _recently_published(conn, run_date: str) -> list[dict[str, Any]]:
    start = (pd.Timestamp(run_date) - pd.Timedelta(days=REPUBLISH_DAYS)).strftime("%Y-%m-%d")
    rows = conn.execute(
        "SELECT run_date, theme_key, members FROM scan_findings WHERE published=1 AND run_date>=? AND run_date<?",
        (start, run_date),
    ).fetchall()
    return [{"run_date": r[0], "theme_key": r[1], "members": set(json.loads(r[2] or "[]"))} for r in rows]


def persist(result: dict[str, Any]) -> dict[str, Any]:
    """Store today's cards; mark which ones are newly published under the cadence rule."""
    from src.macro_intelligence.db.connection import get_connection

    run_date = result["as_of"]
    with get_connection() as conn:
        ensure_table(conn)
        conn.execute("DELETE FROM scan_findings WHERE run_date=?", (run_date,))  # idempotent rerun
        recent = _recently_published(conn, run_date)
        week_start = (pd.Timestamp(run_date) - pd.Timedelta(days=7)).strftime("%Y-%m-%d")
        week_count = sum(1 for r in recent if r["run_date"] >= week_start)
        for card in result["findings"]:
            members = set(card["theme_members"])
            repeat = next((r for r in recent if r["members"] & members), None)
            new = repeat is None and week_count < MAX_PUBLISH_PER_WEEK
            if new:
                week_count += 1
                recent.append({"run_date": run_date, "theme_key": card["theme_key"], "members": members})
            card["published"] = new
            card["published_status"] = (
                "NEW" if new else
                (f"SEEN — published {repeat['run_date']}" if repeat else "QUEUED — weekly publish limit reached")
            )
            conn.execute(
                "INSERT INTO scan_findings (run_date, data_date, rank, theme_key, series, feature, members, score, "
                "published, card_json) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (run_date, result["data_date"], card["rank"], card["theme_key"], card["series"], card["feature"],
                 json.dumps(card["theme_members"]), card["score"], int(new), json.dumps(card)),
            )
        conn.execute("DELETE FROM scan_watch WHERE run_date=?", (run_date,))
        for w in result.get("watch") or []:
            conn.execute("INSERT INTO scan_watch (run_date, series, payload_json) VALUES (?,?,?)",
                         (run_date, w["series"], json.dumps(w)))
        conn.commit()
    return result


def run_proactive_scan(as_of: str | None = None, write: bool = True) -> dict[str, Any]:
    result = scan(as_of)
    return persist(result) if write else result


def latest_findings(limit_history: int = 10) -> dict[str, Any]:
    """Latest stored run plus the recent published history (for the API)."""
    from src.macro_intelligence.db.connection import get_connection

    with get_connection() as conn:
        ensure_table(conn)
        row = conn.execute("SELECT MAX(run_date) FROM scan_findings").fetchone()
        run_date = row[0] if row else None
        if not run_date:
            return {"available": False, "run_date": None, "findings": [], "published_history": []}
        cards = [json.loads(r[0]) for r in conn.execute(
            "SELECT card_json FROM scan_findings WHERE run_date=? ORDER BY rank", (run_date,)).fetchall()]
        data_date = conn.execute("SELECT data_date FROM scan_findings WHERE run_date=? LIMIT 1", (run_date,)).fetchone()[0]
        hist = conn.execute(
            "SELECT run_date, card_json FROM scan_findings WHERE published=1 ORDER BY run_date DESC, rank LIMIT ?",
            (limit_history,),
        ).fetchall()
    history = []
    for r in hist:
        c = json.loads(r[1])
        history.append({"run_date": r[0], "series": c.get("series"), "label": c.get("label"), "headline": c.get("headline")})
    with get_connection() as conn:
        wrows = conn.execute("SELECT payload_json FROM scan_watch WHERE run_date=? ORDER BY rowid", (run_date,)).fetchall()
    return {"available": True, "run_date": run_date, "data_date": data_date, "findings": cards,
            "published_history": history, "watch": [json.loads(r[0]) for r in wrows]}

"""Runic proactive scanner prototype (W40). Stage 1 cheap prefilter over singles + all pairs; stage 2 analog study."""
import itertools, pickle, sys, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "px.pkl")
UNIVERSE = {
    # US equity / sectors / styles
    "SPY": "S&P 500", "QQQ": "Nasdaq 100", "IWM": "Russell 2000", "RSP": "S&P equal weight", "MDY": "S&P midcap",
    "XLK": "Technology", "XLF": "Financials", "XLE": "Energy", "XLV": "Health care", "XLY": "Cons. discretionary",
    "XLP": "Cons. staples", "XLI": "Industrials", "XLB": "Materials", "XLU": "Utilities", "SMH": "Semiconductors",
    "KRE": "Regional banks", "XHB": "Homebuilders",
    # global
    "EFA": "Developed ex-US", "EEM": "Emerging mkts", "EWJ": "Japan", "FXI": "China large-cap", "INDA": "India",
    # rates / credit
    "TLT": "Long Treasuries", "IEF": "7-10y Treasuries", "SHY": "1-3y Treasuries", "HYG": "High yield", "LQD": "IG credit", "TIP": "TIPS",
    # commodities / FX / crypto / vol
    "GLD": "Gold", "SLV": "Silver", "CL=F": "WTI crude", "HG=F": "Copper", "DBA": "Agriculture",
    "DX-Y.NYB": "US dollar index", "JPY=X": "USD/JPY", "EURUSD=X": "EUR/USD", "BTC-USD": "Bitcoin", "^VIX": "VIX", "^TNX": "10y yield",
}
LEVEL_SERIES = {"^VIX", "^TNX"}          # yields/vol: use changes in level, no ratios
NO_RATIO = LEVEL_SERIES | {"DX-Y.NYB", "JPY=X", "EURUSD=X"}   # FX: singles only (FX-vs-equity ratio has no meaning)
HORIZONS = {"1M": 21, "3M": 63, "6M": 126}
COOLDOWN = 63          # episode = first trigger after >=63 trading days without trigger
MIN_HIST_YEARS = 8


def load_prices(refresh=False):
    if os.path.exists(CACHE) and not refresh:
        return pickle.load(open(CACHE, "rb"))
    import yfinance as yf
    d = yf.download(list(UNIVERSE), start="1985-01-01", progress=False, auto_adjust=True)["Close"]
    d = d.dropna(how="all")
    pickle.dump(d, open(CACHE, "wb"))
    return d


def features(s, is_level=False, is_ratio=False):
    """Standard feature set for one series (price or ratio). Returns dict name -> Series."""
    s = s.dropna()
    f = {}
    if is_level:
        for n in (5, 21, 63):
            f[f"chg{n}"] = s - s.shift(n)
        f["lvl"] = s
        return f
    lp = np.log(s)
    for n in (5, 21, 63, 252):
        f[f"ret{n}"] = np.exp(lp - lp.shift(n)) - 1
    hi, lo = s.rolling(252).max(), s.rolling(252).min()
    f["off_hi252"] = s / hi - 1               # 0 = at 1y high ("within 3% of a high" idea)
    f["off_lo252"] = s / lo - 1
    if not is_ratio:
        f["dd_ath"] = s / s.cummax() - 1      # ratios trend secularly; ATH drawdown of a ratio is not rare-condition info
    r = lp.diff()
    f["vol21_ratio"] = r.rolling(21).std() / r.rolling(252).std()   # vol regime vs own year
    return f


def since_more_extreme(x, side):
    """Last date before today with a value at least as extreme; None if never."""
    v = x.iloc[-1]
    past = x.iloc[:-1]
    m = past <= v if side == "low" else past >= v
    # ignore the current streak: require a gap of >=21 obs from today
    m = m.iloc[:-21] if len(m) > 21 else m.iloc[:0]
    return m[m].index[-1] if m.any() else None


def prefilter(name, s, is_level, asof, pct_cut=0.01, min_years_since=5.0):
    out = []
    for fn, x in features(s, is_level, "/" in name).items():
        x = x.dropna()
        if len(x) < MIN_HIST_YEARS * 252 or x.index[-1] < asof - pd.Timedelta(days=5):
            continue
        if fn == "off_hi252" and x.iloc[-1] > -0.03 and False:
            pass
        pct = (x <= x.iloc[-1]).mean()
        side = "low" if pct <= 0.5 else "high"
        tail = pct if side == "low" else 1 - pct + 1 / len(x)
        if fn in ("off_hi252",) and side == "high":   # at a high is common; only lows of this one are rare
            continue
        if fn in ("off_lo252",) and side == "low":
            continue
        since = since_more_extreme(x, side)
        yrs = (x.index[-1] - since).days / 365.25 if since is not None else (x.index[-1] - x.index[0]).days / 365.25
        if tail <= pct_cut or yrs >= min_years_since:
            out.append(dict(series=name, feature=fn, value=x.iloc[-1], pctile=pct, side=side, tail=tail,
                            since=since, years_since=yrs, hist_start=x.index[0]))
    return out


def episodes(x, thr, side, cooldown=COOLDOWN):
    trig = (x <= thr) if side == "low" else (x >= thr)
    idx = np.flatnonzero(trig.values)
    eps, last = [], -10**9
    for i in idx:
        if i - last > cooldown:
            eps.append(i)
        last = i
    return eps


def analog(s, x, side, thr, is_level):
    """Forward outcomes of s after past triggers of x beyond thr. s = target series (ratio or price)."""
    s = s.reindex(x.index).ffill()
    eps = episodes(x, thr, side)
    cur = len(x) - 1
    eps_hist = [i for i in eps if i + 21 <= cur and cur - i > COOLDOWN]  # exclude the live episode
    rows = []
    for i in eps_hist:
        r = {"date": x.index[i].date(), "trigger": x.iloc[i]}
        for h, n in HORIZONS.items():
            if i + n <= cur:
                r[h] = (s.iloc[i + n] - s.iloc[i]) if is_level else s.iloc[i + n] / s.iloc[i] - 1
            else:
                r[h] = np.nan
        rows.append(r)
    ep = pd.DataFrame(rows)
    base = {}
    for h, n in HORIZONS.items():
        fwd = (s.shift(-n) - s) if is_level else (s.shift(-n) / s - 1)
        base[h] = fwd.dropna()
    return ep, base


def path(s, x, side, thr, pre=63, post=84):
    """Average path indexed to 100 at event (Ned Davis style), -3M..+4M."""
    s = s.reindex(x.index).ffill()
    eps = [i for i in episodes(x, thr, side) if i - pre >= 0]
    paths = {}
    for i in eps:
        seg = s.iloc[i - pre: i + post + 1]
        paths[x.index[i].date()] = pd.Series((seg / s.iloc[i] * 100).values[: len(seg)], index=range(-pre, -pre + len(seg)))
    df = pd.DataFrame(paths)
    return df


def score(ep, base, side, yrs, horizon="3M"):
    v = ep[horizon].dropna()
    n = len(v)
    if n < 3:
        return None
    b = base[horizon]
    edge = v.mean() - b.mean()
    t = edge / (b.std() / np.sqrt(n))           # vs unconditional dispersion
    hit = (np.sign(v - b.mean()) == np.sign(edge)).mean()
    rarity = min(np.log1p(yrs) / np.log1p(20), 1)
    eras = len({pd.Timestamp(d).year // 3 for d in ep.loc[v.index, "date"]})   # distinct 3-year buckets
    s = 0.50 * rarity + 0.30 * min(abs(t), 3) / 3 + 0.20 * max(hit - 0.5, 0) * 2
    if n < 8:
        s *= 0.85                                 # LOW-N: shown with flag, mild penalty, never dropped
    if eras < 3:
        s *= 0.75                                 # SINGLE-ERA: episodes bunched in <3 regimes
    return dict(eras=eras, n=n, edge=edge, t=t, hit=hit, score=s, low_n=n < 8, med=v.median(), worst=v.min(), best=v.max())

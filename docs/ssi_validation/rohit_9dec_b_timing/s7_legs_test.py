"""Rohit 9 Dec 2026 13:30 IST (Slack S7): "feel free to improve A-G and check with me any rationale /
variable you are using". PROPOSAL ONLY: nothing here changes the engine or CONFIG.

Every current card and every proposed change is scored on the S4 timing rules (b_timing_test.py),
unchanged: 5% band, 63/126/252 sessions. Bearish cards use the mirror image ("timely top").

PRE-REGISTERED (written before any run; no thresholds swept; every filter is reported, none picked):

Bull T1 timely bottom : next-6M worst close >= -5% of P0, P0 <= 1.05 x prior-63-session low,
                        SPX up at 6M AND 12M.
Bear T1 timely top    : next-6M best close <= +5% of P0, P0 >= 0.95 x prior-63-session high,
                        SPX down at 6M AND 12M.
T2 (per fire day / per entry): bull = no close >5% lower in next 63 sessions AND up at 3M;
                               bear = no close >5% higher in next 63 sessions AND down at 3M.

B (live legs, no CFTC: VIX>=25 & >=80th, HY>=400bps & >=80th), three bear-vs-correction filters:
  B-TREND  : a B fire day counts only if the 200-day SMA of SPX is higher than 63 sessions ago.
             Reason: corrections happen inside a rising long-term trend; in a bear market the long
             trend has already rolled over. Cost: bear-market lows are left to F (50WMA reclaim).
  B-VOLTURN: B arms on its first fire; the buy is the first close, within 126 sessions, on which VIX
             is >= 20% below its highest close since the arm. Reason: capitulation is the volatility
             peak; wait for fear to start receding instead of buying into a still-rising VIX.
  B-CREDITTURN: same arming; the buy is the first close on which HY OAS is >= 10% below its widest
             level since the arm. Reason: credit leads equity; bear bottoms come after spreads stop
             widening, corrections see spreads turn quickly.
  20% and 10% are round numbers set here, not searched. One entry per B episode.

Other cards (filters applied to each card's existing first-fire dates; panel has no WALCL/CNH/CPI
history, so A and C changes filter the stored episode list rather than re-running the card):
  A-BRAVE + credit : keep an easy-money episode only if HY OAS is tighter than 13 weeks ago.
                     Reason: easy liquidity helps stocks when it reaches credit.
  C + credit       : keep a stagflation episode only if HY OAS is wider than 13 weeks ago.
                     Reason: an energy shock hurts equities when it starts to bite credit.
  D no-CFTC        : 2 of 2 {VXTS>=1.18, VIX<=15} + SPX within 2% of the 52w high (CFTC dropped,
                     same reason as B: weekly, lagged, valid only from 2009).
  E + spark        : CAPE>=32 & NFCI not tight AND HY widened >= 40bps over 13 weeks (G2's existing
                     number). Reason: valuation is the fuel, credit deterioration is the spark.
  F + credit       : keep a reclaim only if HY OAS is tighter than 13 weeks ago.
  G1/G2 divergence : keep a credit-widening warning only if SPX is above its 200-day SMA. Reason: the
                     card's thesis is credit stress hidden under a calm equity market.

Run from repo root:  .venv/bin/python docs/ssi_validation/rohit_9dec_b_timing/s7_legs_test.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from src.macro_intelligence.engine.episodes import collapse  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "s7"
BED = ROOT / "docs/ssi_validation/rohit_30nov_runic/bed_cards"
BAND, H3, H6, H12, LB = 0.05, 63, 126, 252, 63
CFTC_START = "2009-06-12"


def load():
    d = pd.read_csv(BED / "data/daily_panel.csv", parse_dates=["date"]).set_index("date").sort_index()
    d["sma200"] = d.spx.rolling(200).mean()
    d["sma200_up"] = d.sma200 > d.sma200.shift(63)
    d["above200"] = d.spx > d.sma200
    return d


class Px:
    def __init__(self, px: np.ndarray):
        self.px, self.n = px, len(px)

    def t1(self, i: int, bull: bool) -> str:
        px, n = self.px, self.n
        if i + H12 >= n:
            return "not matured"
        p0 = px[i]
        nxt = px[i + 1: i + H6 + 1]
        prev = px[max(0, i - LB): i + 1]
        if bull:
            early = nxt.min() / p0 - 1 < -BAND
            late = p0 / prev.min() - 1 > BAND
            sust = px[i + H6] > p0 and px[i + H12] > p0
        else:
            early = nxt.max() / p0 - 1 > BAND
            late = p0 / prev.max() - 1 < -BAND
            sust = px[i + H6] < p0 and px[i + H12] < p0
        if not early and not late and sust:
            return "TIMELY"
        return "TOO EARLY" if early else "LATE" if late else ("NO SUSTAINED RISE" if bull else "NO SUSTAINED FALL")

    def t2(self, i: int, bull: bool) -> float:
        px = self.px
        if i + H3 >= self.n:
            return np.nan
        w = px[i + 1: i + H3 + 1]
        if bull:
            return float(w.min() / px[i] - 1 >= -BAND and px[i + H3] > px[i])
        return float(w.max() / px[i] - 1 <= BAND and px[i + H3] < px[i])

    def r(self, i: int, h: int) -> float | None:
        return None if i + h >= self.n else round((self.px[i + h] / self.px[i] - 1) * 100, 1)


def base_t1(P: Px, idx: pd.DatetimeIndex, start: str, bull: bool) -> float:
    lab = [P.t1(i, bull) for i in range(P.n) if idx[i] >= pd.Timestamp(start)]
    lab = [x for x in lab if x != "not matured"]
    return round(sum(x == "TIMELY" for x in lab) / len(lab), 3)


def score(name: str, entries: list[tuple[pd.Timestamp, list[pd.Timestamp]]], P: Px, pos: dict, bull: bool,
          base: float, extra: dict | None = None) -> dict:
    """entries: (signal day, fire days used for T2)."""
    rows = []
    for day, fdays in entries:
        i = pos[day]
        t2 = [P.t2(pos[t], bull) for t in fdays]
        t2 = [x for x in t2 if not np.isnan(x)]
        rows.append({"signal": day.date(), "T1": P.t1(i, bull), "spx_3m": P.r(i, H3), "spx_6m": P.r(i, H6),
                     "spx_12m": P.r(i, H12), "T2": f"{int(sum(t2))} of {len(t2)}" if t2 else "not matured"})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"{name}.csv", index=False)
    mat = df[df.T1 != "not matured"] if len(df) else df
    k = int((mat.T1 == "TIMELY").sum()) if len(mat) else 0
    t2 = [tuple(map(int, s.split(" of "))) for s in df.get("T2", []) if s != "not matured"]
    return {"signals": len(df), "t1_matured": len(mat), "t1_timely": k,
            "t1_rate": round(k / len(mat), 3) if len(mat) else None, "t1_base": base,
            "t1_labels": mat.T1.value_counts().to_dict() if len(mat) else {},
            "t2": [sum(a for a, _ in t2), sum(b for _, b in t2)],
            "guard_3m_right_way": int(sum((x > 0) == bull for x in df.spx_3m.dropna())) if len(df) else 0,
            "guard_3m_n": int(df.spx_3m.notna().sum()) if len(df) else 0,
            "signal_dates": [str(x) for x in df.signal] if len(df) else [], **(extra or {})}


def episodes_of(fire: pd.Series) -> list[list[pd.Timestamp]]:
    f = fire.fillna(False).astype(bool)
    return collapse(list(f.index[f.values]))


def turn_entries(d: pd.DataFrame, eps, col: str, drop: float, pos: dict) -> list:
    out = []
    for e in eps:
        i0 = pos[e[0]]
        seg = d[col].iloc[i0: i0 + H6 + 1]
        peak = seg.cummax()
        hit = seg[seg <= peak * (1 - drop)]
        if len(hit) and hit.index[0] not in [x for x, _ in out]:  # two arms, one turn: count once
            out.append((hit.index[0], [hit.index[0]]))
    return out


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    d = load()
    P = Px(d.spx.to_numpy())
    pos = {t: k for k, t in enumerate(d.index)}
    res: dict = {}
    b = (d.vix >= 25) & (d.vix_pct >= 80) & (d.hy_bps >= 400) & (d.hy_pct >= 80)

    for sample, start in (("2009", CFTC_START), ("1997", "1997-01-02")):
        base = base_t1(P, d.index, start, True)
        bs = b.loc[start:]
        eps = episodes_of(bs)
        res[f"B_current_{sample}"] = score(f"B_current_{sample}", [(e[0], e) for e in eps], P, pos, True, base)
        ept = episodes_of(bs & d.sma200_up.loc[start:])
        res[f"B_trend_{sample}"] = score(f"B_trend_{sample}", [(e[0], e) for e in ept], P, pos, True, base,
                                         {"episodes_removed": [str(e[0].date()) for e in eps
                                                               if not any(e[0] <= x[0] <= e[-1] for x in ept)]})
        res[f"B_volturn_{sample}"] = score(f"B_volturn_{sample}", turn_entries(d, eps, "vix", 0.20, pos),
                                           P, pos, True, base)
        res[f"B_creditturn_{sample}"] = score(f"B_creditturn_{sample}", turn_entries(d, eps, "hy_bps", 0.10, pos),
                                              P, pos, True, base)

    cards = json.loads((BED / "results/full_results.json").read_text())["cards_full"]
    hy13 = d.hy_13w_bps

    def first(letter):
        return [pd.Timestamp(x) for x in cards[letter].get("first_dates") or [] if pd.Timestamp(x) in pos]

    def card(letter, bull, keep=None, tag="current"):
        dates = first(letter)
        start = str(cards[letter].get("sample_start"))
        base = base_t1(P, d.index, start, bull)
        if keep is not None:
            dates = [t for t in dates if bool(keep(t))]
        return score(f"{letter}_{tag}", [(t, [t]) for t in dates], P, pos, bull, base,
                     {"native": {k: cards[letter].get(k) for k in ("measure", "episodes", "hit_rate", "base_rate")}})

    res["A_BRAVE_current"] = card("A_BRAVE", True)
    res["A_BRAVE_credit"] = card("A_BRAVE", True, lambda t: hy13.loc[t] < 0, "credit")
    res["A_FEARFUL_current"] = card("A_FEARFUL", False)
    res["C_current"] = card("C", False)
    res["C_credit"] = card("C", False, lambda t: hy13.loc[t] > 0, "credit")
    res["D_current"] = card("D", False)
    res["D_CONF_current"] = card("D_CONF", False)
    res["E_current"] = card("E", False)
    res["F_current"] = card("F", True)
    res["F_credit"] = card("F", True, lambda t: hy13.loc[t] < 0, "credit")
    for g in ("G1", "G2"):
        res[f"{g}_current"] = card(g, False)
        res[f"{g}_divergence"] = card(g, False, lambda t: bool(d.above200.loc[t]), "divergence")

    # D without CFTC, re-run from the panel (2009-06 on, same sample as D)
    dn = (d.vxts >= 1.18) & (d.vix <= 15) & d.near_high
    s = dn.loc[CFTC_START:]
    res["D_nocftc"] = score("D_nocftc", [(e[0], [e[0]]) for e in episodes_of(s)], P, pos, False,
                            base_t1(P, d.index, CFTC_START, False))
    # E + spark, re-run from the panel (1997 on, as the E card)
    e_base = (d.cape >= 32) & (d.nfci_tight.astype(str) != "True")
    es = (e_base & (d.hy_13w_bps >= 40)).loc["1997-01-02":]
    res["E_spark"] = score("E_spark", [(e[0], [e[0]]) for e in episodes_of(es)], P, pos, False,
                           base_t1(P, d.index, "1997-01-02", False))
    (OUT / "summary.json").write_text(json.dumps(res, indent=1, default=str))
    return res


if __name__ == "__main__":
    r = run()
    for k, v in r.items():
        print(f"{k:22s} n={v['signals']:3d} T1 {v['t1_timely']}/{v['t1_matured']} (base {v['t1_base']}) "
              f"{v['t1_labels']} T2 {v['t2'][0]}/{v['t2'][1]} 3M {v['guard_3m_right_way']}/{v['guard_3m_n']}"
              + (f" removed={v['episodes_removed']}" if 'episodes_removed' in v else ""))

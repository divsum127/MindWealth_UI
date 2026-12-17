"""Rohit 11 Dec point 3: what changes for each combo if HY is the value known at the close (yesterday's
spread) instead of the same day's. Research only. C, D, D-confirmed, E and F have no HY leg.
Run: .venv/bin/python docs/ssi_validation/rohit_11dec_runic/hy_timing_impact.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
BED = ROOT / "docs/ssi_validation/rohit_30nov_runic/bed_cards"
sys.path[:0] = [str(ROOT), str(BED)]
import bed_cards_study as S  # noqa: E402
from src.macro_intelligence.engine.combo_detector import _is_rare_or_extreme  # noqa: E402,F401

d = pd.read_csv(BED / "data/daily_panel.csv", parse_dates=["date"]).set_index("date")
nf = S.nfci_panel()
orig = S.stored


def lagged(var, *a, **k):
    df = orig(var, *a, **k)
    return df.shift(1) if var == "HY" else df


def show(name, first, col, bull, sample):
    g = S.grade(first, d, col, bull, sample)
    print(f"  {name:28s} {g['hits']} of {g['episodes']} vs {g['base_rate']*100:.1f}%  edge {100*(g['hit_rate']-g['base_rate']):+.1f}  p {g['p_value']}  {[str(x.date()) for x in first]}")


for tag, fn, n in (("same-day HY", orig, 0), ("HY known at the close", lagged, 1)):
    print(tag)
    S.stored = fn
    a, _ = S.combo_a(d, nf)
    smp = d.index[d.index >= a.index.min()]
    for side, bull in (("BRAVE", True), ("FEARFUL", False)):
        show(f"A {side} (up/down at 6M)", [e[0] for e in S.episodes(a.vote == side)], "r6M", bull, smp)
    hb, hp = d.hy_bps.shift(n), d.hy_pct.shift(n)
    b = ((d.vix >= 25) & (d.vix_pct >= 80) & (hb >= 400) & (hp >= 80)).loc["2009-06-12":]
    show("B (up at 3M)", [e[0] for e in S.episodes(b)], "r3M", True, b.index)
    g = orig("GSR").raw_value.reindex(d.index).ffill(limit=5)
    w = S.weekly_frame(d).index
    ap = ((g >= 8) & (d.hy_4w_bps.shift(n) >= 30)).loc[w]
    ap = ap[ap.index >= "2000-10-06"]
    show("A+ flag (down at 3M)", [e[0] for e in S.episodes(ap)], "r3M", False, d.index[d.index >= "2000-10-06"])
S.stored = orig

# C1016-A13 — Can CBOE put/call, McClellan or AAII stand in for NAAIM?

Rohit, 16 Oct 2026 call (T197–T222): NAAIM is ~35% of Layer 1, the free page is now 3 months
delayed and the commercial tier is $1,500/yr. "Check" CBOE equity put/call, McClellan and AAII
as proxies, and recalibrate Layer 1 if none works. He also asked why AAII was not used before.

Script: `scripts/call1016_a13_naaim_proxies.py` (read-only; writes the CSVs in this folder).
Data: `macro_intelligence/data/ssi/{naaim_exposure,put_call_ratio_raw,put_call_ema,mcclellan_oscillator}.csv`,
`macro_intelligence/data/aaii_sentiment.csv`. Every proxy is read on or before the NAAIM
Wednesday. Windows end at NAAIM's last free print, **2026-08-05**.

## 1. Correlation with NAAIM (levels and weekly changes)

| Window | Proxy | Weeks | Level r | Weekly-change r | Best lag (wk) | r at best lag |
|---|---|---|---|---|---|---|
| 3y | Put/call raw | 157 | **−0.72** | −0.21 | 0 | −0.72 |
| 3y | Put/call 10d EMA (Layer 1 input) | 157 | −0.57 | −0.20 | +3 | −0.66 |
| 3y | McClellan | 157 | 0.13 | 0.24 | +3 | −0.32 |
| 3y | AAII bull−bear | 157 | 0.33 | 0.02 | +1 | 0.42 |
| 5y | Put/call raw | 261 | **−0.75** | −0.35 | 0 | −0.75 |
| 5y | Put/call 10d EMA | 261 | −0.58 | −0.26 | +3 | −0.66 |
| 5y | McClellan | 261 | 0.20 | 0.34 | +3 | −0.29 |
| 5y | AAII bull−bear | 261 | 0.62 | 0.10 | +1 | 0.66 |
| 10y | Put/call raw | 483 | −0.46 | −0.37 | 0 | −0.46 |
| 10y | Put/call 10d EMA | 483 | −0.27 | −0.27 | +2 | −0.31 |
| 10y | McClellan | 522 | 0.22 | 0.36 | −1 | 0.27 |
| 10y | AAII bull−bear | 521 | 0.53 | 0.07 | +1 | 0.59 |

Lag k > 0 means the proxy is read k weeks after NAAIM (NAAIM leads). Full lag grid −4..+4 in
`naaim_proxy_correlations.csv`.

Out of sample (fit 2016-08 → 2021-12, score 2022-01 → 2026-08, 240 weeks,
`naaim_proxy_oos_fit.csv`): put/call raw r 0.75 (R² 0.57); AAII 0.62 (0.38); put/call + AAII
**0.79 (0.62)**; adding McClellan makes it worse (0.75).

## 2. What this says

- **No proxy tracks NAAIM week to week.** Weekly-change correlations are 0.02–0.37 for every
  candidate. Levels line up on put/call and AAII; turns do not.
- **The best correlate is already in Layer 1.** Put/call carries 20% today and already absorbs
  NAAIM's slot up to its 1.5x cap (20% → 30%). Using put/call again as a "NAAIM proxy" counts
  the same series twice.
- **AAII is also already in Layer 1 (30%).** It was not rejected; it was barred from *receiving*
  NAAIM's weight (12 Oct item 12, interim), because a newsletter-opinion survey is a different
  construct from manager exposure. Its level r with NAAIM is 0.33 (3y) to 0.62 (5y) and it does
  not move with NAAIM week to week (r 0.02–0.10).
- **McClellan does not work** (level r 0.13–0.22) and is already a Layer 2 input.

So "recalibrate Layer 1" means deciding how Layer 1 runs on AAII + put/call + CNN, not finding a
new series.

## 3. Recalibration options (numbers from the Q7 run, 2016-01 → 2026-07, 512 weeks)

Source: `docs/ssi_validation/rohit_12oct/Q7_naaim_recommendation.md` §3, same live engine.

| | a. NAAIM paid | b. Drop, capped (live now) | c. Drop, full renormalise |
|---|---|---|---|
| Layer 1 weights | AAII .30 / NAAIM .35 / P/C .20 / CNN .15 | P/C .30, 25% unplaced | AAII .46 / P/C .31 / CNN .23 |
| Composite SD | 0.363 | **0.295** | 0.353 |
| Long level ≤ −0.6 entries/yr | 1.23 | **0.57** | 1.04 |
| Short level ≥ 0.85 entries/yr | 0.38 | **0.00** | 0.28 |
| Level matching a's −0.6 / +0.85 frequency | −0.60 / +0.81 | **−0.46 / +0.72** | −0.57 / +0.84 |
| SPX fwd 12w at long entries (n, win rate) | 27, 77.8% | 38, 68.4% | 36, 69.4% |

Proposal (not shipped; changes signals, needs Rohit):

1. Keep **b** as the rule (AAII and CNN do not take NAAIM's weight) but move the level
   thresholds to **−0.46 / +0.72** so the trigger frequency matches the calibrated design; or
2. Allow **c** (AAII and CNN share NAAIM's 35%), which keeps the thresholds at −0.6 / +0.85
   nearly as calibrated, but reverses the 12 Oct item 12 rule.

Either way the forward-return samples are 27–38 entries, so the win-rate differences are
directional only.

## 4. Remaining

- Rohit's choice between 1 and 2 (or paying). Nothing in CONFIG changed.

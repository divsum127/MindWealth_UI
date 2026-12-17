# COT and positioning tests (Rohit 17 Dec 2026, item 5)

Built 2026-12-17 12:56 UTC by `scripts/cot_positioning_tests.py`. Report only; nothing here changes the score.
Episodes, not weeks; hit = SPX up over the horizon; base = every week in the same period. Fewer than 8 episodes: "Few episodes (n), not yet judged".

## 5a. Who do Leveraged Funds mirror? (rolling 1-year correlation of weekly changes in net/OI, 2010 on)

| Pair | Full-sample corr | Rolling 1y median | Rolling 1y latest | Share of weeks <= -0.5 | Reading |
|---|---|---|---|---|---|
| Lev Funds vs Asset Mgrs | -0.53 | -0.57 | -0.56 (2026-12-14) | 66% | mirrors (<= -0.5) |
| Lev Funds vs Dealers | -0.14 | -0.09 | -0.05 (2026-12-14) | 14% | does not mainly mirror |
| Asset Mgrs vs Dealers | -0.69 | -0.74 | -0.78 (2026-12-14) | 73% | mirrors (<= -0.5) |

E-mini line only, verified from the raw CFTC file (Rohit's item 1 figures):

| Date | Lev Funds net | Asset Mgr net | Dealer net |
|---|---|---|---|
| 2026-10-13 | -408,726 | 915,835 | -602,358 |
| 2026-12-08 | -228,878 | 929,881 | -840,626 |

## 5b. Fast Money read with a case A / case B signal

"Less short" = Fast Money 3-year net/OI rank at or above the 80th, dated at the report's release. Case A should lean long (hit = SPX up), case B short. Base = every release week in the same period.

HY = ICE BofA HY OAS (BAMLH0A0HYM2, FRED archive copy) in runic.db; 5 proxy rows in 2010-2015 remain (out of 4,690). VIX = ^VIX close.

### Level: Fast Money rank >= 80th

| Set | Episodes | 1w hit | 4w hit | 12w hit | 12w vs base | 12w mean | 12w median | base 12w hit |
|---|---|---|---|---|---|---|---|---|
| Unconditional | 48 | 54% | 77% | 79% | +3.4 | +4.3% | +4.6% | 75% |
| (i) A: NAAIM below median | 34 | 53% | 67% | 73% | -2.6 | +3.8% | +2.4% | 75% |
| (i) B: NAAIM above median | 35 | 66% | 83% | 86% | +10.4 | +4.2% | +4.7% | 75% |
| (ii) A: VIX >= 20 or HY >= 400bp | 42 | 52% | 71% | 90% | +14.9 | +5.5% | +4.7% | 75% |
| (ii) B: VIX < 20 and HY < 400bp | 29 | 62% | 72% | 59% | -16.7 | +0.8% | +1.5% | 75% |

- (i) A: NAAIM below median: 12w hit 73% vs unconditional 79% (-6.0 pts), 33 episodes with 12w data
- (i) B: NAAIM above median: 12w hit 86% vs unconditional 79% (+7.0 pts), 35 episodes with 12w data
- (ii) A: VIX >= 20 or HY >= 400bp: 12w hit 90% vs unconditional 79% (+11.5 pts), 41 episodes with 12w data
- (ii) B: VIX < 20 and HY < 400bp: 12w hit 59% vs unconditional 79% (-20.1 pts), 29 episodes with 12w data
- **Candidate: version (ii) market conditions** (largest gap 20.1 pts vs unconditional; the other version does not pass).

### Change: 4-week change in net/OI in its top quintile

| Set | Episodes | 1w hit | 4w hit | 12w hit | 12w vs base | 12w mean | 12w median | base 12w hit |
|---|---|---|---|---|---|---|---|---|
| Unconditional | 79 | 46% | 62% | 78% | +2.9 | +3.3% | +4.2% | 75% |
| (i) A: NAAIM below median | 45 | 47% | 62% | 82% | +6.5 | +4.0% | +4.7% | 75% |
| (i) B: NAAIM above median | 50 | 50% | 68% | 74% | -1.3 | +2.7% | +3.2% | 75% |
| (ii) A: VIX >= 20 or HY >= 400bp | 63 | 46% | 62% | 82% | +7.0 | +4.0% | +4.7% | 75% |
| (ii) B: VIX < 20 and HY < 400bp | 31 | 61% | 68% | 71% | -4.3 | +2.2% | +2.5% | 75% |

- (i) A: NAAIM below median: 12w hit 82% vs unconditional 78% (+3.6 pts), 44 episodes with 12w data
- (i) B: NAAIM above median: 12w hit 74% vs unconditional 78% (-4.2 pts), 50 episodes with 12w data
- (ii) A: VIX >= 20 or HY >= 400bp: 12w hit 82% vs unconditional 78% (+4.1 pts), 62 episodes with 12w data
- (ii) B: VIX < 20 and HY < 400bp: 12w hit 71% vs unconditional 78% (-7.2 pts), 31 episodes with 12w data
- **No version beats unconditional Fast Money by 10+ points with 8+ episodes: Fast Money stays at zero weight.**

## 5c. Layer 3 three ways (RBSA kept), composite episodes at or below -0.80, exit above -0.60

Check: 'as now' recomputed vs stored live SSI, correlation 1.000.

| Variant | Episodes | 12w hit | Base | vs base | 12w mean | 12w median |
|---|---|---|---|---|---|---|
| as now (FM, RM, FM-RM, RBSA) | 35 | 68.6% | 73.8% | -5.2 | +5.1% | +5.4% |
| FM + RM (+ RBSA) | 36 | 66.7% | 73.8% | -7.1 | +5.1% | +5.3% |
| FM only (+ RBSA) | 33 | 66.7% | 73.8% | -7.1 | +4.4% | +5.4% |

- Rule (keep the simplest unless a fuller one beats it by 10+ pts on 12w hit): **keep FM only (+ RBSA)**.

## 5d. Possible new positioning inputs (report only, no weight)

FINRA customer margin debit balances, monthly Jan 1997 to Nov 2026; YoY change ranked over 3 years; dated ~20 days after month end (publication).

| Set | Episodes | 1w hit | 4w hit | 12w hit | 12w vs base | 12w mean | 12w median | base 12w hit |
|---|---|---|---|---|---|---|---|---|
| Margin debt YoY bottom quintile (deleveraging) | 11 | 64% | 64% | 64% | -7.1 | +3.2% | +6.7% | 71% |
| Margin debt YoY top quintile (leverage building) | 16 | 56% | 75% | 88% | +16.8 | +3.5% | +3.4% | 71% |

- ICI weekly equity fund flows: not tested. ici.org refuses automated downloads (HTTP 403); a manually saved file would let this run.

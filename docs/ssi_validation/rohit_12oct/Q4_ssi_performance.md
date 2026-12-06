# Is the SSI good enough? (meeting point 4, 13 Oct 2026)

Every statement below gives its number and how that number was produced. Scripts:
`scripts/ssi_performance_eval.py` (main tables → `Q4_ssi_performance.json`, `Q4_ssi_percentile_quintiles.csv`,
`Q4_ssi_level_sweep.csv`) and `scripts/ssi_performance_eval_evidence.py` (confidence intervals, random-entry
tests, dated detail → `Q4_ssi_performance_evidence.json`).

## How it was measured

| Item | Choice | Why |
|---|---|---|
| Data | `ssi.db` rebuilt 2026-10-13 with every 12 Oct fix (RM directional, missed-release staleness, capped redistribution); 2,962 daily rows, 2015-01-01 → 2026-10-13 | The history the page now shows |
| Outcome | S&P 500 return from the SSI date's close over the next 21 / 63 / 126 sessions (1m / 3m / 6m) | Historical rows only use inputs dated on or before that day |
| Baseline | Average of the same forward return over **every** day in the sample: **1m +1.03%, 3m +3.05% (72.9% of days up), 6m +6.15%**; SD of 3m returns 6.84 pts | A positive 3-month return is normal, so a signal must beat this, not zero |
| Signal counting | **Episodes**: first fire after 21 quiet sessions | Stops one six-week signal counting as 30 wins |
| "Excess" | Episode return minus the baseline | How much the signal added |
| Random-entry test (p) | Draw the same number of dates at random from the sample 10,000 times; p = share of draws that did at least as well (higher for longs, lower for shorts) | Answers "could random dates have done this?" p < 0.05 means unlikely; p ≈ 0.5 means no better than random |
| Confidence intervals | 90% bootstrap: episode means resampled 10,000×; daily statistics with 63-day blocks (keeps overlapping windows honest) | |
| Noise floor | 90% half-width of a mean of *n* 3m returns = 1.645 × 6.84 / √n: **n=10 → ±3.6 pts, n=15 → ±2.9, n=20 → ±2.5, n=25 → ±2.3** | Gaps smaller than this between two triggers cannot be told apart |

## Verdict (each part backed in the sections below)

| Claim | Backing number | Section |
|---|---|---|
| **The SSI points the right way, but weakly** | Level rank correlation with the next month's S&P return −0.13 (90% CI −0.23 to −0.04); the level explains 1.2% of 1m and 3.1% of 3m return variance | 1 |
| **The long side only beats random dates when it is deep** | Level ≤ −0.8: 10 episodes, 3m +7.37% vs +3.05% baseline, random-entry p = 0.018. The live triggers do not: percentile ≤ 20 p = 0.47, level ≤ −0.6 p = 0.26 | 2, 3, 4 |
| **The short side does not work** | After the live short trigger (percentile ≥ 85, 24 episodes) the S&P rose +2.87% over 3m and fell only 25% of the time; random-entry p = 0.44; the 90% CI of that mean (+1.48 to +4.23) is entirely positive | 3, 4 |
| **Layer 3 adds nothing** | Layer 3 rank correlation +0.03 at 1m (CI −0.08 to +0.15) and −0.02 at 3m (CI −0.16 to +0.15) — both straddle zero | 1 |
| **The Layer 2 gate is unproven at 3m, a hint at 1m** | 3m: +3.51% confirmed vs +3.58% not; 1m: +2.50% confirmed (p = 0.04) vs +1.66% not (p = 0.26), a 0.84 pt gap inside the ~±1.6 pt 1m noise floor for 20 episodes | 5 |
| **It failed when it mattered most (2020–2022)** | Rank correlation −0.005 in 2020–22; the long level trigger fired 26 Feb 2020 (S&P −15.6% next month) and three times in 2022 (3m −2.9%, −2.7%, −0.8%) | 6 |
| **As an S&P exposure dial it lowered the Sharpe ratio** | Buy-and-hold Sharpe 0.74; SSI overlays 0.64–0.70; the 150% rule took max drawdown from −33.9% to −46.3% | 7 |

So: **not good enough as a two-sided timing signal; usable as a rare, deep-fear long signal, with that
signal resting on 10 episodes.**

---

## 1. Does a lower SSI lead to better returns? Right direction, small effect

Rank correlation (Spearman) between the SSI and the next 1m / 3m S&P return. The SSI is built so that
negative = buy, so **a negative number means it works as designed**. 90% block-bootstrap CI in brackets.

| Series | 1m | 3m |
|---|---|---|
| SSI level | **−0.13** (−0.23 … −0.04) | −0.14 (−0.30 … +0.01) |
| SSI 5y percentile | −0.09 (−0.20 … +0.01) | −0.07 (−0.22 … +0.07) |
| Layer 1 (AAII, NAAIM, Put/Call, CNN) | **−0.11** (−0.22 … −0.01) | −0.12 (−0.29 … +0.04) |
| Layer 2 (breadth, credit, vol) | **−0.14** (−0.23 … −0.04) | −0.07 (−0.19 … +0.04) |
| Layer 3 (COT, RBSA) | +0.03 (−0.08 … +0.15) | −0.02 (−0.16 … +0.15) |

- **"Right direction":** the level, Layer 1 and Layer 2 are negative at 1m with CIs that exclude zero.
- **"Small effect":** squared, the level explains **1.2%** of the variance of 1m returns and **3.1%** of 3m
  returns (Pearson R²). A correlation of −0.13 means a lower SSI tilts the odds a little; it does not
  call turns.
- **"Layer 3 adds nothing":** its point estimates are +0.03 / −0.02 and both CIs straddle zero. This matches two
  independent checks: RBSA vs COT Fast Money correlation 0.08 with no forward-S&P skill (Q6), and the
  24 Aug COT regression with R² 0.0001–0.0015.
- The percentile scores weaker than the level (−0.09 vs −0.13 at 1m) partly because its trailing window
  was short early on: only 62 SSI rows existed by Mar 2015 and 254 by Dec 2015, against ~1,260 for a
  full 5 years (full only from late 2019).

## 2. By percentile bucket: the bottom fifth is better, but not decisively

| 5y percentile | Days | 1m | 3m | 3m up % | 6m |
|---|---|---|---|---|---|
| 0–20 (long zone) | 611 | +1.64% | **+4.47%** | 69.6 | +6.55% |
| 20–40 | 623 | +0.58% | +2.35% | 68.9 | +6.09% |
| 40–60 | 618 | +0.64% | +2.26% | 73.6 | +5.45% |
| 60–80 | 613 | +1.35% | +3.30% | 77.0 | +6.63% |
| 80–100 (short zone) | 488 | +0.89% | **+2.85%** | 75.4 | +6.03% |

- **Bottom fifth vs baseline:** +4.47 − 3.05 = **+1.41 pts** over 3m, 90% block-bootstrap CI **−0.47 to +3.37**.
  The point estimate is positive, but the interval includes zero, so this alone is not proof.
- **Top fifth vs baseline:** +2.85 − 3.05 = **−0.21 pts**, CI −1.55 to +1.07. It is indistinguishable from an average
  day, and the S&P was up 75.4% of the time vs 72.9% overall — more often, not less.
- **Not monotonic:** the 3m returns read 4.47 → 2.35 → 2.26 → 3.30 → 2.85. A clean signal would fall steadily
  from the bottom bucket to the top; here the middle buckets are the weakest.

## 3. Live triggers

| Trigger | Episodes | 1m mean | 3m mean (90% CI) | 3m median | Hit | 3m excess | Random-entry p (3m) |
|---|---|---|---|---|---|---|---|
| Long, percentile ≤ 20 | 22 | +1.86% | +3.16% (+1.00 … +5.21) | +4.39% | 72.7% up | +0.11 | **0.47** |
| Long, level ≤ −0.6 | 15 | **−1.33%** | +4.20% (+1.22 … +7.55) | +3.13% | 60.0% up | +1.14 | **0.26** |
| Short, percentile ≥ 85 | 24 | +0.89% | +2.87% (+1.48 … +4.23) | +3.63% | **25.0% down** | −0.18 | 0.44 |
| Short, level ≥ 0.85 | 4 | +0.89% | +3.76% (−0.18 … +7.59) | +5.93% | 25.0% down | +0.70 | 0.56 |
| Short, level ≥ 0.6 | 12 | +1.40% | +2.89% (+0.81 … +4.90) | +3.16% | 25.0% down | −0.17 | 0.45 |

**Long, percentile ≤ 20 — no better than random on the day it fires (p = 0.47).** Its 3m excess is +0.11
pts. Yet the bucket in section 2 averaged +4.47%. The gap is explained by *when* inside an episode you
measure it:

| Days in a percentile ≤ 20 stretch | Days | 3m mean |
|---|---|---|
| First day (the episode start) | 22 | +3.16% |
| Every later day of the same stretch | 589 | **+4.51%** |

The first day of fear is usually not the low; returns improve the longer the SSI stays low. That
supports scaling in over a stretch rather than acting on the first fire.

**Long, level ≤ −0.6 — fires early.** The S&P fell a further **1.33%** on average in the month after the
signal (median −2.03%; 1m random-entry p = 0.97, i.e. worse than almost any random set of dates), then
recovered to +4.20% at 3m. Worst first months: 26 Feb 2020 −15.6%, 22 Nov 2018 −11.3%, 26 Aug 2022
−10.1%. Its 3m result (p = 0.26) is not distinguishable from random.

**Short triggers — the S&P went up.** After the live short trigger (24 episodes) the S&P fell over the
next 3m only **25%** of the time against **27.1%** for a random day (100 − 72.9). The average 3m return
was **+2.87%**, and its whole 90% CI (+1.48 to +4.23) is above zero. p = 0.44 means random dates did as badly
for a short almost half the time. At level ≥ 0.6 the result is the same (25% down, +2.89%, p = 0.45).

## 4. Threshold sweeps (Open Questions #1 / #2; "how did −0.6 / +0.6 perform")

| Long: level ≤ | Episodes | 3m mean | 3m hit | Excess-hit | | Short: level ≥ | Episodes | 3m mean | S&P down |
|---|---|---|---|---|---|---|---|---|---|
| −0.3 | 22 | +1.26% | 64% | 41% | | +0.4 | 23 | +2.10% | 30% |
| −0.4 | 17 | +1.55% | 65% | 65% | | +0.5 | 20 | +2.13% | 35% |
| −0.5 | 18 | +4.43% | 67% | 67% | | **+0.6** | 12 | +2.89% | 25% |
| **−0.6** | 15 | +4.20% | 60% | 53% | | +0.7 | 8 | +3.88% | 13% |
| −0.7 | 12 | +5.78% | 67% | 67% | | +0.8 | 4 | +5.58% | 0% |
| **−0.8** | 10 | **+7.37%** | **80%** | 80% | | +0.9 | 1 | +5.67% | 0% |
| −0.9 | 7 | +5.46% | 86% | 71% | | | | | |

**Long side — gets better as it gets deeper, and only the deepest levels beat random dates.**

| Level ≤ | 3m mean (90% CI) | Random-entry p |
|---|---|---|
| −0.6 | +4.20% (+1.22 … +7.55) | 0.26 |
| −0.7 | +5.78% (+2.41 … +9.41) | 0.078 |
| −0.8 | **+7.37% (+3.26 … +11.86)** | **0.018** |

- The 3m mean rises from +1.26% at −0.3 to +7.37% at −0.8, with dips at −0.6 and −0.9. These levels are nested
  (every −0.8 episode is also a −0.6 episode), so they are not independent confirmations.
- **−0.8 is the only level that clears the random test (p = 0.018).** Its 10 episodes: 2015-08-21 +5.6%,
  2016-01-13 +10.2%, 2018-10-11 −5.3%, 2018-12-19 +11.7%, 2019-08-14 +8.8%, 2019-10-03 +11.1%,
  2020-02-26 −2.6%, 2022-06-13 +4.9%, 2022-08-31 +3.2%, 2025-04-08 +26.0% (3m S&P). Without the
  largest (Apr 2025) the mean is still **+5.30%**, so one episode does not carry it. 8 of 10 were up.
- With 10 episodes the noise floor is ±3.6 pts, so the true edge could be anywhere from small to large.
  The CI lower bound (+3.26%) is just above the baseline (+3.05%).

**Short side — gets worse as it gets tighter.** The 3m S&P return after the signal rises from +2.10% at
+0.4 to +5.58% at +0.8, and "S&P down" falls from 30% to 0%. In this period a very high SSI meant the
rally continued: the top percentile fifth was up 75.4% of the time vs 72.9% overall (section 2).

## 5. Layer 2 confirmation gate (the 1.20x / 0.80x sizing)

| | Episodes | 1m mean (CI) | 1m p | 3m mean (CI) | 3m p |
|---|---|---|---|---|---|
| Long + Layer 2 LONG_CONFIRMED | 24 | **+2.50%** (+1.08 … +3.87) | **0.044** | +3.51% (+0.99 … +5.93) | 0.38 |
| Long, Layer 2 not confirmed | 20 | +1.66% (+0.09 … +3.23) | 0.26 | +3.58% (+1.11 … +6.13) | 0.37 |
| Short + Layer 2 SHORT_CONFIRMED | 23 | — | — | +2.66% | — |
| Short, Layer 2 not confirmed | 8 | — | — | +2.65% | — |

- **3m: no difference.** +3.51% vs +3.58%; neither beats random dates (p 0.38 / 0.37).
- **1m: a hint.** Confirmed longs beat random dates (p = 0.044), unconfirmed did not (p = 0.26). But the gap
  between them (0.84 pts) is smaller than the 1m noise floor for ~20 episodes (1.645 × 4.41 / √20 ≈ ±1.6),
  and the two CIs overlap heavily.
- **Short side:** confirmation changes nothing (+2.66% vs +2.65%).
- So the 1.20x / 0.80x sizing built on this gate is **unproven**. The 1m hint is worth testing in the vote
  threshold sweep (#10), not acting on.

## 6. Stability across periods

| Period | Baseline 3m | Rank corr (percentile, 3m) | Long ≤20: episodes / 3m / excess | Short ≥85: episodes / 3m / S&P down |
|---|---|---|---|---|
| 2015–2019 | +2.10% | −0.08 | 9 / +2.85% / +0.75 | 11 / +3.03% / 18% |
| 2020–2022 | +2.56% | **−0.01** | 6 / +1.47% / **−1.09** | 4 / +1.58% / 50% |
| 2023–2026 | +4.81% | **−0.29** | 8 / +5.30% / +0.49 | 9 / +3.26% / 22% |

**2020–2022 — no skill, in the two periods a sentiment signal exists for.**
- COVID (S&P peak 19 Feb 2020 → trough 23 Mar, **−33.9%**): the SSI went to −0.51 (6.8th percentile) on
  2 Feb and −0.92 (0.4th percentile) on 1 Mar. The long percentile trigger fired **30 Jan** (next 3m
  −11.3%) and the level trigger **26 Feb** (next month −15.6%). It read fear correctly, but a month
  before the bottom. From mid-March the readings were right: 15 Mar −1.34 → next month +5.0%; 29 Mar
  → +12.7%.
- 2022 bear market: the level ≤ −0.6 trigger fired 21 Jan, 27 Apr and 26 Aug 2022; next 3m −2.87%,
  −2.67%, −0.78%. Only the 19 Dec 2022 fire paid (+3.13%).

**How much of the skill is 2023–2026?** Rank correlation of the level vs next-3m S&P: **−0.144** on the full
sample, **−0.073** on 2015–2022 alone. So about half of the 3m skill comes from the last 3¾ years, a strong
bull market (baseline +4.81%). At 1m the pre-2023 figure is −0.104, so the short-horizon tilt is more
durable.

## 7. Simple S&P overlay (exposure set from yesterday's SSI)

| Rule | CAGR | Vol | Sharpe | Max DD | Avg exposure |
|---|---|---|---|---|---|
| Buy and hold | 11.98% | 17.5% | **0.74** | −33.9% | 1.00 |
| 50% exposure when percentile ≥ 85 | 11.26% | 17.3% | 0.70 | −33.9% | 0.95 |
| 150% exposure when percentile ≤ 20 | 13.30% | 22.9% | 0.66 | **−46.3%** | 1.10 |
| Both | 12.57% | 22.8% | 0.64 | −46.3% | 1.05 |
| Both on level (−0.6 / +0.6) | 12.48% | 21.1% | 0.66 | −45.4% | 1.01 |

- **Why the 150% rule hurt:** its worst drawdown ran 19 Feb → 23 Mar 2020, and the portfolio was at 150% on
  **20 of those 24 days**. It levered into the COVID crash, turning the S&P's −33.9% into −46.3%. The
  extra return (13.30% vs 11.98%) came with 31% more volatility, so Sharpe fell.
- **Why the 50% cut hurt:** the 324 cut days returned **12.3%** annualised on the S&P vs **12.9%** on all other
  days, so cutting exposure on them gave up return without avoiding losses.
- This is a sanity check on the index, not Rohit's BASE vs BASE+SSI test on our trade ledger, which is
  still owed.

## Caveats (each quantified)

- **Not out of sample.** The weights, thresholds and today's fixes were all set while looking at
  2015–2026. Every number above is therefore an upper bound on live performance.
- **Small samples.** 4–24 episodes per trigger; the 90% noise floor is ±2.3 to ±3.6 pts for 25 to 10
  episodes. Overlapping 3m windows are handled with block bootstrap, but nested thresholds are not
  independent.
- **Reconstructed / short inputs:**
  - CNN Fear & Greed before 14 Jul 2020 is Wayback-reconstructed (2,023 of 3,593 rows); real API data only
    after that.
  - Layer 2 breadth inputs (McClellan, NH share, % above 200DMA) start 2 Jan 2014, so their 5-year z-score
    windows hold about one year in early 2015 and are only full from 2019.
  - NAAIM has no data after 29 Jul 2026; RBSA starts mid-2019 (DBMF launch).
  - The SSI percentile was ranked against 62 rows by Mar 2015 and is full (~1,260 rows) from late 2019.
- **Index level only.** It answers "does SSI predict the S&P", not "does SSI improve our portfolio".

## What would make it good enough (each tied to a finding above)

1. **Use it long-only, at a deeper level.** Only level ≤ −0.8 beats random dates (p = 0.018, +7.37% 3m,
   8 of 10 up, ~1 episode a year), and every short threshold fails (25% down, p ≈ 0.44). Make the short
   side a display-only caution flag with no sizing.
2. **Scale in, don't act on the first fire.** Later days of a low-SSI stretch averaged +4.51% vs +3.16% on
   the first day, and the −0.6 trigger lost 1.33% in its first month.
3. **Fix or drop Layer 3.** Its rank correlation is zero (CIs straddle 0). The test is moving COT to
   net/OI (Q15) and removing RBSA (Q6).
4. **Prove or drop the Layer 2 1.20x / 0.80x sizing.** No 3m effect (+3.51% vs +3.58%); the 1m hint
   (p = 0.044) needs the vote threshold sweep (#10).
5. **Run Rohit's portfolio test.** BASE vs BASE+SSI on the same trade ledger, with SSI changing deployed
   dollars only. The naive index overlay lowered Sharpe (0.74 → 0.64–0.70), so this must be shown, not assumed.
6. **Freeze and forward-test.** Everything here is in-sample; lock the post-fix rules today and track them
   live for 6–12 months.

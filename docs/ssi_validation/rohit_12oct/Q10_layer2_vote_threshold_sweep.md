# Open Question #10 — Layer 2 vote threshold sweep, 0.3 → 0.8 (Rohit 12 Oct 2026, item 15)

Script `scripts/ssi_layer2_vote_threshold_sweep.py` → `Q10_layer2_vote_threshold_sweep.{json,csv}`. Re-scores the
2,962 stored daily SSI rows (2015-01-01 → 2026-10-13, history rebuilt 13 Oct). Forward S&P 500 from the SSI
date's close; baseline 1m +1.03%, 3m +3.05%. CIs are 90% block bootstrap (63-day blocks).

## What the threshold does

`layer2.gate_z_min` (live **0.5**) decides when the four z-scored Layer 2 inputs — McClellan, NH share, SKEW,
% above 200DMA — cast a vote. HYG/LQD (percentile ≥ 70 / ≤ 30) and VIX/VIX3M (≤ 0.95 / ≥ 1.05) vote on their
own rules. With `min_confirmed` = 2, the votes set Layer 2's direction, and the direction sets the SSI size
multiplier (1.20 / 1.00 / 0.80). **The threshold does not move the SSI level**, so "best composite" is judged on
three tests:

1. **Direction skill** — rank correlation of Layer 2's direction (+1 long-confirmed, −1 short-confirmed, 0
   otherwise) with the forward S&P.
2. **Help to the live long signal** — percentile ≤ 20 episodes with Layer 2 long-confirmed vs not.
3. **Sized composite** — rank correlation of (−SSI level × multiplier) with the forward S&P, vs the unsized
   level (−SSI level: 1m **0.131**, 3m **0.144**).

## Results, live rules (min_confirmed = 2)

| Threshold | Days long- / short-confirmed | 3m after long-conf / short-conf | Direction IC 1m (CI) | Direction IC 3m (CI) | Live long signal 3m: confirmed (eps) / not (eps) | Sized composite IC 1m / 3m |
|---|---|---|---|---|---|---|
| 0.3 | 11.8% / 49.6% | +5.11% / +2.16% | **0.158** (0.08…0.23) | 0.133 (0.04…0.23) | +3.79% (23) / +4.66% (20) | 0.132 / 0.145 |
| 0.4 | 12.4% / 53.2% | +5.07% / +2.26% | 0.157 (0.08…0.24) | 0.129 (0.03…0.24) | +3.46% (24) / +4.66% (20) | 0.131 / 0.143 |
| **0.5 (live)** | 13.4% / 55.7% | +5.02% / +2.30% | 0.149 (0.07…0.23) | 0.125 (0.02…0.24) | +3.51% (24) / +3.58% (20) | 0.131 / 0.142 |
| 0.6 | 14.1% / 57.3% | +5.12% / +2.37% | 0.133 (0.05…0.21) | 0.116 (0.01…0.23) | +3.63% (24) / +3.83% (19) | 0.130 / 0.141 |
| 0.7 | 15.9% / 56.4% | +5.28% / +2.37% | 0.128 (0.04…0.21) | 0.119 (0.02…0.23) | +3.35% (25) / +3.46% (18) | 0.129 / 0.142 |
| 0.8 | 15.5% / 56.4% | +5.14% / +2.41% | 0.124 (0.05…0.21) | 0.108 (0.00…0.22) | +3.57% (25) / +4.33% (19) | 0.131 / 0.142 |

(min_confirmed = 3 is in the CSV: 1m direction IC falls to 0.08–0.12, below min 2 at every threshold.)

**What the numbers say**
- **No threshold produces a better composite.** The sized composite scores 0.129–0.132 (1m) and 0.141–0.145 (3m)
  at every threshold, the same as the unsized level (0.131 / 0.144). The 1.20 / 0.80 multiplier adds nothing to
  the composite's ranking, whatever the threshold.
- **The direction itself has real but modest skill.** Long-confirmed days are followed by +5.0–5.3% over 3m
  against +2.2–2.4% after short-confirmed days. The 1m IC is 0.12–0.16, and every CI excludes zero.
- **Threshold differences are inside the noise.** 0.3 scores highest (0.158), but its CI (0.08–0.23) covers every
  other threshold's estimate. Lower thresholds are marginally better, which is the opposite of "tighten the gate".
- **Confirmation does not help the live long signal at any threshold.** Confirmed episodes average +3.35% to
  +3.79% over 3m, and unconfirmed ones +3.46% to +4.66%.

## What actually drives the gate: two inputs that vote short most days

| Input (own rule) | Days voting short | Days voting long |
|---|---|---|
| VIX/VIX3M (≤ 0.95 = "complacency") | **80.5%** | 2.8% |
| HYG/LQD (percentile ≥ 70 = "risk-on") | **60.1%** (2022: 84%; 2025: 100%) | 13.9% |
| McClellan / NH share / SKEW / % > 200DMA at z 0.5 | 21–39% | 23–46% |

Normal contango (VIX/VIX3M below 0.95) counts as a short vote. HYG/LQD votes on the percentile of a price ratio that
trends up, so it sat in "risk-on" through most of the 2022 bear market. Those two alone reach min_confirmed = 2, so
Layer 2 reads **SHORT_CONFIRMED on ~56% of days whatever the threshold is**. This is the same question as item 16b
(should VIX/VIX3M and HYG/LQD vote on z like the other four?).

## Variant: all six inputs vote on z (answers 16b with numbers)

| Threshold (min 2) | Days long / short-confirmed | Direction IC 1m (CI) | Direction IC 3m (CI) | Live long 3m: confirmed (eps) / not (eps) | Sized IC 1m / 3m |
|---|---|---|---|---|---|
| 0.5 | 23.0% / 43.7% | 0.139 (0.05…0.22) | 0.130 (0.03…0.24) | +3.62% (26) / +2.78% (17) | 0.129 / 0.139 |
| 0.6 | 25.9% / 40.8% | 0.156 (0.08…0.23) | 0.149 (0.06…0.24) | +3.64% (26) / +1.99% (14) | 0.129 / 0.140 |
| **0.7** | 28.1% / 33.4% | **0.163** (0.08…0.24) | **0.159** (0.07…0.26) | +3.50% (27) / +2.32% (15) | 0.130 / 0.143 |
| 0.8 | 26.7% / 27.6% | 0.157 (0.07…0.23) | 0.137 (0.05…0.23) | +3.52% (25) / +5.18% (18) | 0.131 / 0.142 |

- The gate becomes balanced (at 0.7: long 28%, short 33%, instead of 13% / 56%).
- Direction skill is the highest of any setting tested (0.163 / 0.159 at 0.7), but its CI overlaps the live rules'.
- Confirmed long signals now beat unconfirmed ones at 0.5–0.7 (+3.5–3.6% vs +2.0–2.8%). The unconfirmed groups
  have only 14–17 episodes (90% noise floor ±2.7–3.0 pts), so that is a hint, not proof.
- The sized composite is still unchanged (0.129–0.131 / 0.139–0.143).

## Recommendation

1. **Keep 0.5.** No threshold from 0.3 to 0.8 beats it beyond noise, and none changes the composite.
2. **The gate's real problem is the two rule-based inputs, not the threshold.** Moving VIX/VIX3M and HYG/LQD to z voting
   (best at threshold 0.7) stops Layer 2 reading short-confirmed on most days and gives the best direction skill
   measured. Your call, because it changes the gate definition (item 16b).
3. **The 1.20 / 0.80 multiplier does not improve the composite in any setting.** If Layer 2 is kept for sizing,
   that has to be justified on the portfolio test (BASE vs BASE+SSI), not on the index.

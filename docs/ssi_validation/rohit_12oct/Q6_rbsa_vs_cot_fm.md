# Q6 — RBSA vs COT Fast Money (Rohit 12 Oct, item 11)

> "Regress RBSA on COT Fast Money week to week and report the correlation. Then test whether either predicts forward SPX at 1, 4 and 12 weeks, split at roughly ±1 SD and beyond ±1.5 SD, in case the relationship reverses at extremes. Send the chart of both series on one axis. Keep the 15% cap in place regardless of the result. If the correlation is weak, come back with a recommendation on whether RBSA belongs in Layer 3 at all."

Generated 2026-10-13 by `scripts/ssi_rohit12oct_rbsa_vs_cot_fm.py`. It runs offline from the local caches and writes only to this folder.

| File | What |
|---|---|
| `Q6_rbsa_vs_cot_fm_z.png` | **The chart asked for.** Both series standardised and plotted on one axis, with ±1 and ±1.5 SD lines |
| `Q6_weekly_panel.csv` | Weekly panel: RBSA, FM net, FM/OI, their z-scores, SPX, forward 1/4/12w returns |
| `Q6_forward_spx_by_bucket.csv` | Every bucket × horizon × series: n, mean, median, hit rate, excess, episode counts |
| `Q6_results.json` | Correlations, OLS/HAC output, lead-lag, by-year, forward regressions |

**The 15% cap is unchanged.** This study does not touch any config. `rbsa_cta` stays at 0.15 in `layer3_input_weights` and stays in `never_receive`.

## How it was built

* **RBSA** is the production `rbsa_cta_equity_exposure(21, "2015-01-01")`, run on the cached Yahoo closes for DBMF, SPY, GC=F, CL=F and TLT. It is a 21-day Lasso. The SPY coefficient is divided by its trailing 3-year maximum absolute value, which keeps it in −1..+1.
* **COT Fast Money** is Leveraged Funds net, restated in E-mini equivalents. It was rebuilt in memory from the cached CFTC zips, and it matches the canonical CSV to within 1e-12 over the overlap. The zips run to 2026-10-06, which is newer than the CSV's 2026-08-18. FM/OI is reported as well.
* **Point in time.** COT positions are dated Tuesday and released Friday, so each one is stamped on Tuesday + 3 days. RBSA and ^GSPC are taken at that Friday's close, using the last trading day on or before the Friday. RBSA dated *t* only uses returns up to *t−1*. Forward SPX returns run close to close from that Friday, over 1, 4 and 12 weeks. A release that slips to Monday because of a holiday is still treated as a Friday release.
* **Sample.** Rohit asked for data from 2009-06-02. **RBSA cannot start before 2019-06-10**, because DBMF first trades on 2019-05-08 and the Lasso needs 21 days of returns. The common sample is therefore **2019-06-14 → 2026-10-09, 380 weeks**. That is about 7 years and includes only one full bear market (2022). As a supplement, FM is also run on its own from 2009-06-05 (~893 weeks).
* **Standardisation.** Each series is turned into a z-score against its **own full-sample mean and SD**. This is in-sample, so the ±1 and ±1.5 thresholds use future information. The scorer uses rolling z-scores instead, so these buckets are descriptive and are not the live votes.
* **Overlap.** Weekly observations of 4w and 12w forward returns overlap. Regressions use Newey-West (HAC) errors with lags = max(h, 4), or 12 for the levels regression. The bucket tables give the raw *n*, the number of separate runs of consecutive weeks inside the bucket, and a greedy count of non-overlapping entries spaced at least *h* weeks apart.

## 1. Correlation: RBSA on COT Fast Money

| Measure | RBSA vs FM net | RBSA vs FM/OI |
|---|---|---|
| Levels, Pearson (n = 380) | **0.081** | 0.073 |
| Levels, Spearman | 0.106 | 0.083 |
| Weekly changes, Pearson (n = 379) | **0.092** | 0.091 |
| Weekly changes, Spearman | 0.101 | 0.117 |
| Levels after dropping RBSA's first 252 trading days (normaliser warm-up), Pearson / Spearman | −0.058 / −0.006 | — |

OLS, levels, z_RBSA = a + β·z_FM: **β = 0.081, R² = 0.0066, HAC t = 0.55 (12 lags), n = 380**. Using FM/OI instead gives β 0.073, R² 0.005, t 0.51. In weekly changes, Δz_RBSA on Δz_FM gives β 0.097, R² 0.008, HAC t 1.66 (4 lags).

* The relationship has no stable sign. By calendar year, the levels correlation is +0.22 in 2019, +0.68 in 2020, **−0.60 in 2021**, +0.59 in 2022, −0.33 in 2023, +0.14 in 2024, −0.14 in 2025 and −0.39 in 2026.
* No series leads the other. The correlation of weekly changes at lags −4 to +4 weeks lies between −0.16 and +0.12.
* The extremes do not line up. Of the 58 weeks with RBSA z ≤ −1, only 15 also have FM z ≤ −1. When FM is extreme (|z_FM| ≥ 1.5, n = 48), the correlation is −0.05. When RBSA is extreme (|z_RBSA| ≥ 1.5, n = 52), it is 0.37, but that rests on about 15 independent runs.
* The two series also behave differently. RBSA sits mostly above zero (mean +0.21, min −0.41, max +1.0). Its 1-week autocorrelation is 0.91 but its 4-week autocorrelation is only 0.56. FM is slower: its 1-week autocorrelation is 0.92 and it stays at an extreme for months.

**The correlation is weak.** COT FM explains less than 1% of the variance in RBSA, and the sign of the relationship changes from year to year. RBSA is not a proxy for CFTC Fast Money.

## 2. Does either predict forward SPX?

Over the common sample, the unconditional forward SPX return is +0.29% at 1w (57.0% hit rate), +1.14% at 4w (66.2%) and +3.44% at 12w (76.9%). "Excess" means the bucket mean minus the unconditional mean. "Runs" counts separate spells in the bucket, and "non-ov" counts entries spaced at least *h* weeks apart.

### RBSA (z vs full sample)

| Bucket | n (runs) | 1w mean / hit | 4w mean / hit (non-ov) | 12w mean / median / hit (non-ov) | 12w excess |
|---|---|---|---|---|---|
| z ≤ −1.5 | 19 (7) | +0.09% / 53% | −1.27% / 37% (8) | −0.75% / +0.60% / 53% (5) | **−4.18 pp** |
| −1.5 < z ≤ −1 | 39 (14) | +0.54% / 59% | +1.42% / 64% (15) | +0.97% / +1.58% / 64% (7) | −2.46 pp |
| −1 < z < 1 | 273 (19) | +0.30% / 58% | +1.48% / 69% (73) | +3.68% / +4.44% / 79% (27) | +0.24 pp |
| 1 ≤ z < 1.5 | 15 (9) | +1.20% / 67% | +0.32% / 60% (8) | +3.41% / +3.86% / 67% (7) | −0.03 pp |
| z ≥ 1.5 | 33 (8) | −0.40% / 48% | −0.26% / 64% (11) | **+6.83% / +6.28% / 91%** (7) | **+3.40 pp** |

### COT Fast Money net, restated (z vs full sample)

| Bucket | n (runs) | 1w mean / hit | 4w mean / hit (non-ov) | 12w mean / median / hit (non-ov) | 12w excess |
|---|---|---|---|---|---|
| z ≤ −1.5 | 20 (9) | −0.03% / 55% | −1.36% / 50% (9) | +2.62% / +3.39% / 80% (6) | −0.82 pp |
| −1.5 < z ≤ −1 | 40 (18) | +0.05% / 53% | +0.05% / 53% (19) | +2.71% / +3.17% / 85% (7) | −0.73 pp |
| −1 < z < 1 | 266 (24) | +0.39% / 59% | +1.53% / 71% (74) | +3.93% / +5.08% / 80% (28) | +0.50 pp |
| 1 ≤ z < 1.5 | 25 (16) | +0.11% / 52% | +0.61% / 68% (12) | +5.13% / +6.31% / 84% (8) | +1.69 pp |
| z ≥ 1.5 | 28 (8) | +0.04% / 50% | +1.31% / 54% (10) | **−0.97% / −3.92% / 29%** (5) | **−4.40 pp** |

FM/OI gives the same picture: z ≥ 1.5 has a 12w mean of −0.17% and a 32% hit rate, and z ≤ −1.5 at 4w has a mean of −1.92% and a 42% hit rate. Over the longer FM-only sample from 2009, both FM tails show **lower** 12w returns than the middle of the distribution: z ≤ −1.5 is +1.67% (59% hit, 14 non-overlapping) and z ≥ 1.5 is +1.52% (56% hit, 13 non-overlapping), against +3.01% unconditional. The full table is in `Q6_forward_spx_by_bucket.csv`.

**Does the relationship reverse at extremes?**

* **RBSA:** yes, and the reversal works against the way the scorer reads RBSA. In the middle band, RBSA has no relationship with forward returns. In the tails, it behaves like momentum. When CTAs are most short (z ≤ −1.5), the next 12 weeks returned −0.75%, 4.2 pp worse than average. When they are most long (z ≥ 1.5), the next 12 weeks returned +6.83% with a 91% hit rate. The scorer reads RBSA the opposite way ("negative = CTA short = oversold/contrarian long"), so in this sample RBSA at its extremes pushed SSI in the wrong direction. This rests on only 5–8 independent episodes per tail and is not statistically significant (see §3).
* **COT FM:** a crowded FM long (z ≥ 1.5) behaves contrarian, with 12w at −0.97% and a 29% hit rate. That agrees with the scorer's unflipped FM reading, where high FM counts as short. It rests on only 5 non-overlapping episodes, mostly from late 2021 into 2022. A crowded FM short does not produce an above-average rally, either in 2019–26 or over 2009–26.

## 3. Incremental value: forward SPX on RBSA and FM jointly

Forward return (%) = a + b₁·z_RBSA + b₂·z_FM, with HAC errors.

| Horizon | RBSA alone: b (t), R² | FM alone: b (t), R² | Joint: b_RBSA (t), b_FM (t), R² |
|---|---|---|---|
| 1w (n 379) | −0.09 (−0.46), 0.13% | +0.08 (+0.56), 0.09% | −0.10 (−0.50), +0.09 (+0.65), 0.24% |
| 4w (n 376) | +0.03 (+0.05), 0.00% | +0.42 (+0.97), 0.74% | −0.00 (−0.01), +0.42 (+1.01), 0.74% |
| 12w (n 368) | **+1.29 (+1.57), 3.1%** | −0.24 (−0.24), 0.11% | **+1.32 (+1.62)**, −0.35 (−0.40), 3.3% |

Over 2009–26, FM alone gives b 0.13 (t 0.57) at 4w and 0.26 (t 0.47) at 12w.

No coefficient reaches |t| ≥ 2 at any horizon. Because RBSA and FM are almost uncorrelated, each keeps nearly the same coefficient whether the other is in the regression or not. They do not overlap, but on this evidence neither one adds forecasting power. RBSA's strongest result is the 12w coefficient (t 1.6), and it has the **positive** (momentum) sign, which is the opposite of how it enters the composite.

## Recommendation: does RBSA belong in Layer 3?

The correlation is weak. RBSA versus COT Fast Money gives r = 0.08 in levels and 0.09 in weekly changes, with R² = 0.7% and HAC t = 0.55. The sign changes from year to year (−0.60 in 2021, +0.68 in 2020). RBSA is therefore not double-counting FM, but it also does not do what Layer 3 is meant to do, which is to report what the positioning data says. RBSA is a 21-day statistical estimate of one ETF's (DBMF) equity beta, and it has only 7 years of history (from 2019-06), against 17+ years for COT. In this sample it does not forecast SPX at 1w or 4w (|t| ≤ 0.5). At 12w its only signal (t = 1.6) has the momentum sign, which is the **opposite** of the scorer's "negative = contrarian long" convention. The deepest CTA-short readings were followed by −0.75% over 12 weeks, against +3.44% on average, so as configured RBSA has pulled SSI the wrong way at the extremes. My recommendation is to keep the 15% cap now, as you instructed, with RBSA never receiving redistributed weight. At the next weight review, RBSA should move out of the Layer 3 composite (weight 0) and be shown as display-only "CTA exposure" context. The alternative is to keep it in the composite with its sign flipped to momentum. But that rests on about 7 non-overlapping 12-week episodes per tail and t = 1.6, which is too thin to justify scoring it in either direction. If it is removed, I will need your decision on whether its 15% goes pro rata to FM, RM and RM−FM, or whether Layer 3 runs at 85% of its nominal weight. That is a config change, and I have not made it.

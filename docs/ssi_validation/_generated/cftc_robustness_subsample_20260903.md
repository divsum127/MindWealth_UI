# CFTC robustness — non-overlapping subsample stability (PRIMARY)

Generated: 20260903

Method: partition analysis calendar into 12 non-overlapping subsamples (every 12th week at offsets 0–11). Re-run episode collapse + 12w SPX metrics at each offset. **Stable** = positive mean excess at ≥8 offsets and ≥67% of offsets with data.

- CFTC TFF S&P 500, restated into emini_equivalent units (component contract lines at notional weight - E-mini 1.0, big 5.0, micro 0.1 - so CFTC's 2023-05-02 redefinition of the Consolidated line no longer puts a 5x seam mid-sample); raw 2006-06-13 to 2026-08-25 (1055 weekly prints); first full 156w window 2009-06-02; analysis weeks 900 (2009-06-02 to 2026-08-25); unit breaks detected: none.

## `FM_roll_pct<7.5 AND RM_roll_pct>45` (n_qual_weeks=20)

**Full sample (12w):** n_ep=7 | mean_excess=-0.5705% | hit_excess=71.43% | offsets_positive=8/9 | stable=False

Offsets carry a median of **2** episodes (min 0). **At that size the offset agreement is arithmetic, not evidence** — twelve subsamples of two or three episodes will agree on sign often enough by chance, so `stable` is withheld here regardless of how the signs fall.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 2 | 3.1887 | 0.0786 | 100.0 | 50.0 |
| 1 | 1 | None | None | None | None |
| 2 | 0 | None | None | None | None |
| 3 | 0 | None | None | None | None |
| 4 | 2 | 7.053 | 3.9429 | 100.0 | 100.0 |
| 5 | 1 | 8.4173 | 5.3071 | 100.0 | 100.0 |
| 6 | 2 | -3.0884 | -6.1986 | 50.0 | 50.0 |
| 7 | 2 | 4.16 | 1.0498 | 50.0 | 50.0 |
| 8 | 2 | 5.9546 | 2.8444 | 100.0 | 100.0 |
| 9 | 2 | 5.4008 | 2.2906 | 100.0 | 100.0 |
| 10 | 4 | 3.3817 | 0.2716 | 100.0 | 75.0 |
| 11 | 2 | 3.4086 | 0.2985 | 100.0 | 50.0 |

Offset mean-excess spread: **11.5057%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **-0.5705%** (n_ep=7)
- Bootstrap percentile of observed: **56.06**
- Bootstrap null: mean=-0.407% med=-0.5749% p5=-4.3704% p95=3.1472%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2019-11-05 | 2.5588 | 71.49 |
| 2020-02-11 | -17.303 | 13.28 |
| 2020-08-11 | 0.182 | 41.31 |
| 2023-04-18 | 5.3269 | 86.03 |
| 2023-05-09 | 5.6018 | 100.0 |
| 2025-09-16 | 1.1267 | 55.9 |
| 2026-05-26 | -1.4871 | 27.59 |
## `FM_roll_pct<7.5 AND RM_roll_pct>40` (n_qual_weeks=21)

**Full sample (12w):** n_ep=7 | mean_excess=-0.7676% | hit_excess=71.43% | offsets_positive=9/10 | stable=False

Offsets carry a median of **2** episodes (min 0). **At that size the offset agreement is arithmetic, not evidence** — twelve subsamples of two or three episodes will agree on sign often enough by chance, so `stable` is withheld here regardless of how the signs fall.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 2 | 3.1887 | 0.0786 | 100.0 | 50.0 |
| 1 | 1 | None | None | None | None |
| 2 | 0 | None | None | None | None |
| 3 | 1 | 7.058 | 3.9478 | 100.0 | 100.0 |
| 4 | 2 | 7.053 | 3.9429 | 100.0 | 100.0 |
| 5 | 1 | 8.4173 | 5.3071 | 100.0 | 100.0 |
| 6 | 2 | -3.0884 | -6.1986 | 50.0 | 50.0 |
| 7 | 2 | 4.16 | 1.0498 | 50.0 | 50.0 |
| 8 | 2 | 5.9546 | 2.8444 | 100.0 | 100.0 |
| 9 | 2 | 5.4008 | 2.2906 | 100.0 | 100.0 |
| 10 | 4 | 3.3817 | 0.2716 | 100.0 | 75.0 |
| 11 | 2 | 3.4086 | 0.2985 | 100.0 | 50.0 |

Offset mean-excess spread: **11.5057%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **-0.7676%** (n_ep=7)
- Bootstrap percentile of observed: **50.83**
- Bootstrap null: mean=-0.5381% med=-0.8136% p5=-4.2007% p95=2.8993%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2019-11-05 | 2.5588 | 71.03 |
| 2020-02-11 | -17.303 | 13.2 |
| 2020-08-11 | 0.182 | 41.05 |
| 2023-04-11 | 3.9479 | 84.21 |
| 2023-05-09 | 5.6018 | 100.0 |
| 2025-09-16 | 1.1267 | 55.54 |
| 2026-05-26 | -1.4871 | 27.41 |
## `FM_roll_pct<7.5 AND FM_net<0` (n_qual_weeks=62)

**Full sample (12w):** n_ep=19 | mean_excess=0.4509% | hit_excess=63.16% | offsets_positive=2/12 | stable=False

Offsets carry a median of **4** episodes (min 3). **At that size the offset agreement is arithmetic, not evidence** — twelve subsamples of two or three episodes will agree on sign often enough by chance, so `stable` is withheld here regardless of how the signs fall.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 7 | 1.1629 | -1.9473 | 57.14 | 42.86 |
| 1 | 3 | -0.9638 | -4.074 | 50.0 | 50.0 |
| 2 | 4 | 2.768 | -0.3422 | 75.0 | 50.0 |
| 3 | 4 | 2.9434 | -0.1668 | 75.0 | 75.0 |
| 4 | 4 | 3.0616 | -0.0486 | 75.0 | 75.0 |
| 5 | 3 | 0.8637 | -2.2465 | 66.67 | 66.67 |
| 6 | 4 | -1.6616 | -4.7718 | 50.0 | 50.0 |
| 7 | 7 | 4.0066 | 0.8964 | 57.14 | 42.86 |
| 8 | 7 | 6.1743 | 3.0642 | 85.71 | 85.71 |
| 9 | 6 | 2.0023 | -1.1078 | 66.67 | 50.0 |
| 10 | 8 | 2.5299 | -0.5803 | 75.0 | 62.5 |
| 11 | 5 | 1.4917 | -1.6185 | 60.0 | 40.0 |

Offset mean-excess spread: **7.836%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **0.4509%** (n_ep=19)
- Bootstrap percentile of observed: **54.37**
- Bootstrap null: mean=0.3028% med=0.3414% p5=-1.5696% p95=2.1192%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2011-08-23 | 3.3044 | 63.31 |
| 2012-07-24 | 6.0506 | 89.51 |
| 2012-08-21 | -6.8811 | 17.0 |
| 2012-09-04 | -2.3101 | 32.16 |
| 2015-10-06 | 0.1233 | 42.26 |
| 2019-11-05 | 2.5588 | 58.53 |
| 2020-02-11 | -17.303 | 4.79 |
| 2020-05-12 | 13.5804 | 100.0 |
| 2020-07-07 | 3.8106 | 68.31 |
| 2020-08-04 | -4.1832 | 26.51 |
| 2022-07-05 | -6.0425 | 21.77 |
| 2022-10-18 | 4.3928 | 74.19 |
| 2022-11-15 | 0.5364 | 47.47 |
| 2022-12-13 | -7.1874 | 12.02 |
| 2023-03-21 | 7.4565 | 94.32 |
| 2023-04-04 | 5.4198 | 79.68 |
| 2023-05-09 | 5.6018 | 84.72 |
| 2025-09-16 | 1.1267 | 52.71 |
| 2026-05-26 | -1.4871 | 37.33 |
## `FM_roll_pct<5 AND RM_roll_pct>45` (n_qual_weeks=11)

**Full sample (12w):** n_ep=5 | mean_excess=1.5003% | hit_excess=80.0% | offsets_positive=7/8 | stable=False

Offsets carry a median of **1** episodes (min 0). **At that size the offset agreement is arithmetic, not evidence** — twelve subsamples of two or three episodes will agree on sign often enough by chance, so `stable` is withheld here regardless of how the signs fall.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 1 | 4.3523 | 1.2421 | 100.0 | 100.0 |
| 1 | 1 | None | None | None | None |
| 2 | 0 | None | None | None | None |
| 3 | 0 | None | None | None | None |
| 4 | 2 | 7.053 | 3.9429 | 100.0 | 100.0 |
| 5 | 1 | 8.4173 | 5.3071 | 100.0 | 100.0 |
| 6 | 1 | 8.0159 | 4.9057 | 100.0 | 100.0 |
| 7 | 1 | -0.392 | -3.5022 | 0.0 | 0.0 |
| 8 | 1 | 3.2921 | 0.1819 | 100.0 | 100.0 |
| 9 | 0 | None | None | None | None |
| 10 | 1 | 4.0611 | 0.9509 | 100.0 | 100.0 |
| 11 | 2 | 3.4086 | 0.2985 | 100.0 | 50.0 |

Offset mean-excess spread: **8.8093%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **1.5003%** (n_ep=5)
- Bootstrap percentile of observed: **52.73**
- Bootstrap null: mean=1.4886% med=1.5003% p5=-0.2832% p95=2.9455%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2019-11-05 | 2.5588 | 78.99 |
| 2020-08-11 | 0.182 | 38.77 |
| 2023-04-18 | 5.3269 | 100.0 |
| 2023-05-30 | 0.9509 | 58.13 |
| 2026-06-02 | -1.5173 | 19.82 |
## `FM_roll_pct<5 AND RM_roll_pct>40` (n_qual_weeks=12)

**Full sample (12w):** n_ep=5 | mean_excess=1.2244% | hit_excess=80.0% | offsets_positive=8/9 | stable=False

Offsets carry a median of **1** episodes (min 0). **At that size the offset agreement is arithmetic, not evidence** — twelve subsamples of two or three episodes will agree on sign often enough by chance, so `stable` is withheld here regardless of how the signs fall.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 1 | 4.3523 | 1.2421 | 100.0 | 100.0 |
| 1 | 1 | None | None | None | None |
| 2 | 0 | None | None | None | None |
| 3 | 1 | 7.058 | 3.9478 | 100.0 | 100.0 |
| 4 | 2 | 7.053 | 3.9429 | 100.0 | 100.0 |
| 5 | 1 | 8.4173 | 5.3071 | 100.0 | 100.0 |
| 6 | 1 | 8.0159 | 4.9057 | 100.0 | 100.0 |
| 7 | 1 | -0.392 | -3.5022 | 0.0 | 0.0 |
| 8 | 1 | 3.2921 | 0.1819 | 100.0 | 100.0 |
| 9 | 0 | None | None | None | None |
| 10 | 1 | 4.0611 | 0.9509 | 100.0 | 100.0 |
| 11 | 2 | 3.4086 | 0.2985 | 100.0 | 50.0 |

Offset mean-excess spread: **8.8093%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **1.2244%** (n_ep=5)
- Bootstrap percentile of observed: **35.86**
- Bootstrap null: mean=1.2844% med=1.2307% p5=-0.2832% p95=2.5439%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2019-11-05 | 2.5588 | 78.26 |
| 2020-08-11 | 0.182 | 38.41 |
| 2023-04-11 | 3.9479 | 97.25 |
| 2023-05-30 | 0.9509 | 57.59 |
| 2026-06-02 | -1.5173 | 19.64 |
## `FM_roll_pct<5 AND RM_roll_pct>50` (n_qual_weeks=10)

**Full sample (12w):** n_ep=4 | mean_excess=1.8298% | hit_excess=75.0% | offsets_positive=6/7 | stable=False

Offsets carry a median of **1** episodes (min 0). **At that size the offset agreement is arithmetic, not evidence** — twelve subsamples of two or three episodes will agree on sign often enough by chance, so `stable` is withheld here regardless of how the signs fall.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 1 | 4.3523 | 1.2421 | 100.0 | 100.0 |
| 1 | 1 | None | None | None | None |
| 2 | 0 | None | None | None | None |
| 3 | 0 | None | None | None | None |
| 4 | 2 | 7.053 | 3.9429 | 100.0 | 100.0 |
| 5 | 1 | 8.4173 | 5.3071 | 100.0 | 100.0 |
| 6 | 1 | 8.0159 | 4.9057 | 100.0 | 100.0 |
| 7 | 1 | -0.392 | -3.5022 | 0.0 | 0.0 |
| 8 | 0 | None | None | None | None |
| 9 | 0 | None | None | None | None |
| 10 | 1 | 4.0611 | 0.9509 | 100.0 | 100.0 |
| 11 | 2 | 3.4086 | 0.2985 | 100.0 | 50.0 |

Offset mean-excess spread: **8.8093%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **1.8298%** (n_ep=4)
- Bootstrap percentile of observed: **39.02**
- Bootstrap null: mean=1.7866% med=1.8298% p5=-0.2832% p95=3.3333%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2019-11-05 | 2.5588 | 74.07 |
| 2023-04-18 | 5.3269 | 100.0 |
| 2023-05-30 | 0.9509 | 48.34 |
| 2026-06-02 | -1.5173 | 24.45 |
## `FM_roll_pct<40 AND RM_roll_pct>50` (n_qual_weeks=164)

**Full sample (12w):** n_ep=28 | mean_excess=0.3321% | hit_excess=75.0% | offsets_positive=3/12 | stable=False

Offsets carry a median of **13** episodes (min 11). That is enough for the agreement across offsets to mean something.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 13 | -0.1505 | -3.2607 | 69.23 | 46.15 |
| 1 | 11 | -0.9446 | -4.0547 | 50.0 | 30.0 |
| 2 | 12 | 1.783 | -1.3272 | 54.55 | 45.45 |
| 3 | 13 | 1.1076 | -2.0025 | 58.33 | 50.0 |
| 4 | 15 | 1.288 | -1.8221 | 64.29 | 50.0 |
| 5 | 14 | 3.0259 | -0.0843 | 76.92 | 53.85 |
| 6 | 16 | 4.179 | 1.0688 | 87.5 | 75.0 |
| 7 | 14 | 2.6105 | -0.4996 | 78.57 | 71.43 |
| 8 | 13 | 3.8429 | 0.7327 | 84.62 | 61.54 |
| 9 | 15 | 2.5623 | -0.5479 | 86.67 | 53.33 |
| 10 | 16 | 4.3982 | 1.2881 | 93.75 | 56.25 |
| 11 | 12 | -0.0555 | -3.1656 | 75.0 | 41.67 |

Offset mean-excess spread: **5.3428%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **0.3321%** (n_ep=28)
- Bootstrap percentile of observed: **62.53**
- Bootstrap null: mean=0.0458% med=0.0035% p5=-1.6346% p95=1.8036%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2013-05-28 | -4.1499 | 15.56 |
| 2014-02-18 | -0.515 | 25.18 |
| 2014-03-11 | 0.7894 | 39.62 |
| 2014-05-20 | 1.2869 | 46.54 |
| 2014-06-03 | 0.8332 | 42.6 |
| 2019-06-18 | 0.0368 | 32.4 |
| 2019-08-13 | 2.0314 | 50.54 |
| 2019-10-15 | 5.8918 | 92.61 |
| 2019-12-24 | -33.6986 | 2.94 |
| 2020-08-25 | 0.4956 | 36.43 |
| 2021-01-12 | 5.5085 | 86.44 |
| 2021-02-09 | 4.3144 | 73.62 |
| 2021-04-06 | 2.3774 | 60.26 |
| 2023-04-18 | 5.3269 | 83.37 |
| 2023-05-02 | 8.1203 | 96.79 |
| 2023-09-19 | 2.8111 | 66.69 |
| 2023-10-10 | 4.6682 | 76.68 |
| 2023-11-14 | 8.593 | 99.85 |
| 2024-01-23 | -0.0982 | 28.78 |
| 2024-06-04 | 2.5712 | 63.49 |
| … | +8 more episodes | |
## `FM_roll_pct<12.5 AND RM_roll_pct>50` (n_qual_weeks=26)

**Full sample (12w):** n_ep=11 | mean_excess=0.4585% | hit_excess=72.73% | offsets_positive=8/11 | stable=False

Offsets carry a median of **2** episodes (min 0). **At that size the offset agreement is arithmetic, not evidence** — twelve subsamples of two or three episodes will agree on sign often enough by chance, so `stable` is withheld here regardless of how the signs fall.

| Offset | n_ep | mean % | mean excess % | hit % | excess hit % |
|--------|------|--------|---------------|-------|--------------|
| 0 | 3 | 3.1751 | 0.0649 | 100.0 | 66.67 |
| 1 | 2 | 2.1428 | -0.9674 | 100.0 | 0.0 |
| 2 | 0 | None | None | None | None |
| 3 | 2 | 5.1205 | 2.0103 | 100.0 | 100.0 |
| 4 | 2 | 7.053 | 3.9429 | 100.0 | 100.0 |
| 5 | 1 | 8.4173 | 5.3071 | 100.0 | 100.0 |
| 6 | 3 | 1.6845 | -1.4256 | 66.67 | 66.67 |
| 7 | 2 | 4.16 | 1.0498 | 50.0 | 50.0 |
| 8 | 2 | 8.7 | 5.5898 | 100.0 | 100.0 |
| 9 | 2 | 6.643 | 3.5328 | 100.0 | 100.0 |
| 10 | 4 | 3.3817 | 0.2716 | 100.0 | 75.0 |
| 11 | 3 | 2.5955 | -0.5147 | 100.0 | 33.33 |

Offset mean-excess spread: **7.0154%**

**Stationary block bootstrap** (Politis–Romano, block≈12w, 10000 draws):
- Observed mean excess: **0.4585%** (n_ep=11)
- Bootstrap percentile of observed: **50.37**
- Bootstrap null: mean=0.5403% med=0.4585% p5=-2.053% p95=3.0859%

| Episode date | 12w excess % | Bootstrap pctile |
|--------------|--------------|-------------------|
| 2014-06-24 | 0.0376 | 35.81 |
| 2019-10-29 | 3.6975 | 72.09 |
| 2020-02-11 | -17.303 | 8.62 |
| 2020-08-25 | 0.4956 | 52.9 |
| 2023-04-18 | 5.3269 | 81.89 |
| 2023-05-02 | 8.1203 | 100.0 |
| 2024-03-12 | 0.3233 | 44.37 |
| 2025-09-16 | 1.1267 | 61.97 |
| 2025-10-07 | -0.9674 | 27.27 |
| 2026-02-17 | 5.6727 | 91.35 |
| 2026-05-26 | -1.4871 | 18.29 |

## Interpretation guide

- **Clustered episode:** strong at offset 0 only, collapses at offsets 3+7 → one-time cluster.
- **Real signal:** holds across most/all 12 offsets with similar mean excess.
- Bootstrap percentile near 50 = indistinguishable from resampled null; >90 or <10 = tail outcome.

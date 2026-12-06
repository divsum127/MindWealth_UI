# Q16 — COT SQUEEZE / LIQUIDITY EXIT re-run on net / open interest (Rohit 9 Oct 2026, items 4 and 8)

Generated 2026-10-15 by `src/sentiment_superindex/analysis/cftc_netoi_rerun.py`
(re-run: `.venv/bin/python -m src.sentiment_superindex.analysis.cftc_netoi_rerun`).
Thread `19fcc2348df1e5ca`, msg `1a11f7d25ce16782` (9 Oct levels and pass/fail rules); 12 Oct msg
`1a12ed628ba6e490` (placeholders stay unvalidated and unused until this re-run).

## Result in one paragraph

**No level passes.** None of the four SQUEEZE levels and none of the four LIQUIDITY EXIT levels clears
rules a–e, and none passes under either sensitivity (no-look-ahead expanding percentile; entry on the
Friday release instead of the Tuesday position date). Under Rohit's rule "if none passes, publish no
flag", neither flag should be published. The placeholder cuts FM < 10 / FM ≥ 80 stay labelled
unvalidated and unused, and CONFIG `cftc.positioning_patterns` and its signoff gate were **not
changed**. Every level fails rule (b): the best excess-hit is 57% against the 70% bar. Every level also
fails rule (c), and for most of them (c) could not have been passed at all on full-history ranking (see
"Where a rule looks wrong" below).

## Update 2026-11-07: rule (a) changed by Rohit

Rohit, WhatsApp 7 Nov 2026 00:42: "i dont ant to fail if its <8. even 3 ill take it and would like to see
analog output and flag it." Rule (a) is now **≥ 3 graded episodes**; 3–7 pass with a **LOW-N** flag and
their episodes are listed. Re-run on 2026-11-07 (`cftc_netoi_rerun`, series to the latest print):

| Level | Graded episodes | a | Low n | b | c | d | e | Overall |
|---|---|---|---|---|---|---|---|---|
| SQ_FM5 | 11 | PASS | — | FAIL | FAIL | PASS | FAIL | **FAIL** |
| SQ_FM10 | 19 | PASS | — | FAIL | FAIL | PASS | FAIL | **FAIL** |
| SQ_FM5_RM50 | 8 | PASS | — | FAIL | FAIL | FAIL | FAIL | **FAIL** |
| SQ_FM10_RM50 | 13 | PASS | — | FAIL | FAIL | PASS | FAIL | **FAIL** |
| LX_RM10_FM10 | 6 | PASS | LOW N | FAIL | FAIL | FAIL | PASS | **FAIL** |
| LX_RM10_FM20 | 9 | PASS | — | FAIL | FAIL | FAIL | PASS | **FAIL** |
| LX_RM20_FM10 | 9 | PASS | — | FAIL | FAIL | PASS | PASS | **FAIL** |
| LX_RM20_FM20 | 14 | PASS | — | FAIL | FAIL | PASS | PASS | **FAIL** |

Still **no level passes**. The ≥ 8 bar never decided a result here: the only level it failed was
LX_RM10_FM10 (6 episodes), which now passes (a) with the low-n flag and still fails b, c and d. Its six
episodes (analog output) are in `Q16_cot_netoi_episodes.csv`. The 15 Oct tables below are kept as run.

## Method

| Item | Choice |
|---|---|
| Series | `macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv`, restated E-mini-equivalent units, 2006-06-13 → 2026-10-06 (1,061 weekly prints) |
| Positioning | FM net / open interest and RM net / open interest |
| Percentile | Rank of each week against **every week in the full history** 2006-06-13 → 2026-10-06 (average rank for ties) |
| Analysis window | 2009-06-02 → 2026-10-06, 906 weeks (`docs/ssi_validation/SAMPLE_START.md`) |
| Entry | Tuesday position date, SPX close on or before it (same convention as the v2 grids). The Friday-release entry is the sensitivity |
| Episodes | Consecutive qualifying weeks collapse into one episode dated at the first week (`collapse_episodes`, gap > 10 days starts a new one) |
| Par ("normal period") | Every week in the window, no collapse. Mean SPX return 4w 1.10%, 8w 2.11%, 12w 3.11% |
| Excess-hit | % of episodes that beat par's mean return at that horizon. SQUEEZE (long): return > par mean. LIQUIDITY EXIT (short): return < par mean |
| Graded horizon | SQUEEZE **8w** (rule e asks it to pay within 4–8w); LIQUIDITY EXIT **4w** (the horizon its earlier grids used — see Q11). 4w, 8w and 12w are all shown |
| Code reused | `cftc_episode_metrics.analyze_cell / analyze_par_row / build_market_benchmark / collapse_episodes`; new `max_drawdown_pct` there |

Levels tested, and nothing else:

| Pattern | Level | Rule |
|---|---|---|
| SQUEEZE | SQ_FM5 | FM pct < 5 |
| SQUEEZE | SQ_FM10 | FM pct < 10 |
| SQUEEZE (RM check) | SQ_FM5_RM50 / SQ_FM10_RM50 | same, AND RM pct > 50 (above median) |
| LIQUIDITY EXIT | LX_RM10_FM10 | RM pct < 10 AND FM pct > 90 |
| LIQUIDITY EXIT | LX_RM10_FM20 | RM pct < 10 AND FM pct > 80 |
| LIQUIDITY EXIT | LX_RM20_FM10 | RM pct < 20 AND FM pct > 90 |
| LIQUIDITY EXIT | LX_RM20_FM20 | RM pct < 20 AND FM pct > 80 |

### How each rule was turned into a number

| Rule | Pass when (at the graded horizon) |
|---|---|
| a | ≥ 8 episodes with a forward return (≥ 4 also shown). **Superseded 7 Nov 2026:** ≥ 3 passes, 3–7 pass with a LOW-N flag and the episode list shown; see the update at the top |
| b | excess-hit ≥ 70% **and** mean beats par mean **and** median not clearly worse than par median (within 0.5 pp) **and** big episodes on distinct dates: the top-3 episodes are ≥ 13 weeks apart and the mean excess stays on the right side after dropping the single best episode |
| c | mean excess on the right side in each of pre / post 2023-05-02 **and** 2009–2017 / 2018–2026. A half with no episodes cannot show it works and is counted as a fail |
| d | each neighbour level (±2.5 pct for SQUEEZE; ±5 pct on each leg for LIQUIDITY EXIT) with ≥ 4 episodes has mean excess of the same sign and excess-hit within 20 pp |
| e | SQUEEZE: mean excess > 0 at both 4w and 8w. LIQUIDITY EXIT: the down episodes (4w return < 0) have mean **and** median at least 1 pp worse than the typical down period (every week whose 4w return < 0: n 281, mean −3.33%, median −2.51%) |

The 0.5 pp, 13 weeks, 20 pp and 1 pp tolerances are ours; Rohit's mail gives the words, not the numbers.
Changing any of them does not rescue a level, because every level already fails (b) on excess-hit
alone.

## SQUEEZE

### Pass/fail

| Level | Episodes | a ≥8 | a ≥4 | b | c | d | e | **Overall** | Sens: expanding pctile | Sens: Friday entry |
|---|---|---|---|---|---|---|---|---|---|---|
| SQ_FM5 | 12 (11 with 8w return) | PASS | PASS | FAIL | FAIL | PASS | FAIL | **FAIL** | FAIL | FAIL |
| SQ_FM10 | 20 (18 with 8w return) | PASS | PASS | FAIL | FAIL | PASS | FAIL | **FAIL** | FAIL | FAIL |
| SQ_FM5_RM50 | 9 (8 with 8w return) | PASS | PASS | FAIL | FAIL | PASS | FAIL | **FAIL** | FAIL | FAIL |
| SQ_FM10_RM50 | 14 (12 with 8w return) | PASS | PASS | FAIL | FAIL | PASS | FAIL | **FAIL** | FAIL | FAIL |

### (b) detail — horizon 8w

| Level | excess-hit % (par) | mean % (par) | median % (par) | top-3 episodes (≥13w apart?) | mean excess ex-best % |
|---|---|---|---|---|---|
| SQ_FM5 | 45.45 (53.84) | 1.18 (2.11) | 1.61 (2.57) | 2026-04-14, 2025-09-09, 2023-03-21 (yes) | -1.24 |
| SQ_FM10 | 50.00 (53.84) | 1.74 (2.11) | 1.57 (2.57) | 2026-03-24, 2024-01-02, 2022-10-18 (yes) | -1.05 |
| SQ_FM5_RM50 | 50.00 (53.84) | 1.54 (2.11) | 2.05 (2.57) | 2026-04-14, 2025-09-09, 2025-08-26 (no) | -0.97 |
| SQ_FM10_RM50 | 50.00 (53.84) | 1.66 (2.11) | 2.26 (2.57) | 2026-03-24, 2024-01-02, 2024-01-30 (no) | -1.51 |

### (c) detail — mean excess % (episodes), horizon 8w

| Level | pre 2023-05-02 | post 2023-05-02 | 2009–2017 | 2018–2026 |
|---|---|---|---|---|
| SQ_FM5 | -1.86 (3) | -0.57 (8) | — (0) | -0.92 (11) |
| SQ_FM10 | -0.20 (6) | -0.45 (12) | 0.09 (1) | -0.39 (17) |
| SQ_FM5_RM50 | — (0) | -0.57 (8) | — (0) | -0.57 (8) |
| SQ_FM10_RM50 | — (0) | -0.45 (12) | — (0) | -0.45 (12) |

### (d) detail — neighbour levels, horizon 8w

| Level | Neighbour | episodes | mean excess % | excess-hit % | similar? |
|---|---|---|---|---|---|
| SQ_FM5 | FM < 2.5 | 8 | -1.69 | 50.00 | yes |
| SQ_FM5 | FM < 7.5 | 14 | -0.74 | 42.86 | yes |
| SQ_FM10 | FM < 7.5 | 14 | -0.74 | 42.86 | yes |
| SQ_FM10 | FM < 12.5 | 23 | -0.72 | 43.48 | yes |
| SQ_FM5_RM50 | FM < 2.5 AND RM > 50 | 3 | -4.19 | 0.00 | not graded (<4 ep) |
| SQ_FM5_RM50 | FM < 7.5 AND RM > 50 | 8 | -0.62 | 50.00 | yes |
| SQ_FM10_RM50 | FM < 7.5 AND RM > 50 | 8 | -0.62 | 50.00 | yes |
| SQ_FM10_RM50 | FM < 12.5 AND RM > 50 | 17 | -1.67 | 35.29 | yes |

### Excess-hit tables — every horizon (horizon stated per row)

Excess-hit = % of episodes where SPX return > par mean at that horizon. Par = every week 2009-06-02 → 2026-10-06, no collapse.

| Level | Horizon | n | mean % | median % | mean excess % | excess-hit % |
|---|---|---|---|---|---|---|
| PAR (long-side hit) | 4w | 903 | 1.10 | 1.57 | 0.00 | 56.81 |
| PAR (long-side hit) | 8w | 899 | 2.11 | 2.57 | 0.00 | 53.84 |
| PAR (long-side hit) | 12w | 895 | 3.11 | 3.74 | -0.00 | 56.65 |
| SQ_FM5 | 4w | 11 | 1.50 | 1.18 | 0.41 | 54.55 |
| SQ_FM5 | 8w | 11 | 1.18 | 1.61 | -0.92 | 45.45 |
| SQ_FM5 | 12w | 11 | 2.56 | 2.73 | -0.55 | 45.45 |
| SQ_FM10 | 4w | 19 | 2.40 | 2.17 | 1.30 | 68.42 |
| SQ_FM10 | 8w | 18 | 1.74 | 1.57 | -0.37 | 50.00 |
| SQ_FM10 | 12w | 18 | 2.44 | 3.77 | -0.67 | 61.11 |
| SQ_FM5_RM50 | 4w | 8 | 0.92 | 0.71 | -0.18 | 50.00 |
| SQ_FM5_RM50 | 8w | 8 | 1.54 | 2.05 | -0.57 | 50.00 |
| SQ_FM5_RM50 | 12w | 8 | 2.46 | 2.17 | -0.65 | 37.50 |
| SQ_FM10_RM50 | 4w | 13 | 1.34 | 1.57 | 0.24 | 61.54 |
| SQ_FM10_RM50 | 8w | 12 | 1.66 | 2.26 | -0.45 | 50.00 |
| SQ_FM10_RM50 | 12w | 12 | 2.63 | 5.06 | -0.48 | 58.33 |

### (e) — pays in 4–8w?

| Level | mean excess 4w % | excess-hit 4w % | mean excess 8w % | excess-hit 8w % |
|---|---|---|---|---|
| SQ_FM5 | 0.41 | 54.55 | -0.92 | 45.45 |
| SQ_FM10 | 1.30 | 68.42 | -0.37 | 50.00 |
| SQ_FM5_RM50 | -0.18 | 50.00 | -0.57 | 50.00 |
| SQ_FM10_RM50 | 0.24 | 61.54 | -0.45 | 50.00 |

## LIQUIDITY EXIT
### Pass/fail

| Level | Episodes | a ≥8 | a ≥4 | b | c | d | e | **Overall** | Sens: expanding pctile | Sens: Friday entry |
|---|---|---|---|---|---|---|---|---|---|---|
| LX_RM10_FM10 | 6 (6 with 4w return) | FAIL | PASS | FAIL | FAIL | FAIL | PASS | **FAIL** | FAIL | FAIL |
| LX_RM10_FM20 | 9 (9 with 4w return) | PASS | PASS | FAIL | FAIL | FAIL | PASS | **FAIL** | FAIL | FAIL |
| LX_RM20_FM10 | 9 (9 with 4w return) | PASS | PASS | FAIL | FAIL | PASS | PASS | **FAIL** | FAIL | FAIL |
| LX_RM20_FM20 | 14 (14 with 4w return) | PASS | PASS | FAIL | FAIL | PASS | PASS | **FAIL** | FAIL | FAIL |

### (b) detail — horizon 4w

| Level | excess-hit % (par) | mean % (par) | median % (par) | top-3 episodes (≥13w apart?) | mean excess ex-best % |
|---|---|---|---|---|---|
| LX_RM10_FM10 | 33.33 (43.19) | 1.56 (1.10) | 2.88 (1.57) | 2018-11-20, 2018-10-23, 2022-05-10 (no) | 2.09 |
| LX_RM10_FM20 | 33.33 (43.19) | 1.94 (1.10) | 2.87 (1.57) | 2015-12-15, 2018-10-23, 2017-01-03 (yes) | 1.83 |
| LX_RM20_FM10 | 55.56 (43.19) | -1.26 (1.10) | 1.02 (1.57) | 2020-03-03, 2018-11-20, 2022-04-26 (yes) | -0.77 |
| LX_RM20_FM20 | 57.14 (43.19) | 0.10 (1.10) | 0.99 (1.57) | 2020-03-03, 2015-12-15, 2022-04-26 (yes) | 0.09 |

### (c) detail — mean excess % (episodes), horizon 4w

| Level | pre 2023-05-02 | post 2023-05-02 | 2009–2017 | 2018–2026 |
|---|---|---|---|---|
| LX_RM10_FM10 | 0.46 (6) | — (0) | — (0) | 0.46 (6) |
| LX_RM10_FM20 | 0.84 (9) | — (0) | -1.17 (3) | 1.85 (6) |
| LX_RM20_FM10 | -2.36 (9) | — (0) | 2.49 (1) | -2.96 (8) |
| LX_RM20_FM20 | -0.99 (14) | — (0) | -0.20 (7) | -1.79 (7) |

### (d) detail — neighbour levels, horizon 4w

| Level | Neighbour | episodes | mean excess % | excess-hit % | similar? |
|---|---|---|---|---|---|
| LX_RM10_FM10 | RM < 5 AND FM > 90 | 4 | 2.00 | 25.00 | yes |
| LX_RM10_FM10 | RM < 15 AND FM > 90 | 9 | -2.06 | 44.44 | no |
| LX_RM10_FM10 | RM < 10 AND FM > 85 | 8 | 0.49 | 37.50 | yes |
| LX_RM10_FM10 | RM < 10 AND FM > 95 | 5 | 0.37 | 40.00 | yes |
| LX_RM10_FM20 | RM < 5 AND FM > 80 | 6 | 0.77 | 33.33 | yes |
| LX_RM10_FM20 | RM < 15 AND FM > 80 | 13 | -0.66 | 46.15 | no |
| LX_RM10_FM20 | RM < 10 AND FM > 75 | 11 | 1.00 | 36.36 | yes |
| LX_RM10_FM20 | RM < 10 AND FM > 85 | 8 | 0.49 | 37.50 | yes |
| LX_RM20_FM10 | RM < 15 AND FM > 90 | 9 | -2.06 | 44.44 | yes |
| LX_RM20_FM10 | RM < 25 AND FM > 90 | 14 | -1.46 | 50.00 | yes |
| LX_RM20_FM10 | RM < 20 AND FM > 85 | 10 | -2.49 | 70.00 | yes |
| LX_RM20_FM10 | RM < 20 AND FM > 95 | 8 | -0.55 | 62.50 | yes |
| LX_RM20_FM20 | RM < 15 AND FM > 80 | 13 | -0.66 | 46.15 | yes |
| LX_RM20_FM20 | RM < 25 AND FM > 80 | 22 | -0.40 | 45.45 | yes |
| LX_RM20_FM20 | RM < 20 AND FM > 75 | 17 | -1.03 | 58.82 | yes |
| LX_RM20_FM20 | RM < 20 AND FM > 85 | 10 | -2.49 | 70.00 | yes |

### Excess-hit tables — every horizon (horizon stated per row)

Excess-hit = % of episodes where SPX return < par mean at that horizon. Par = every week 2009-06-02 → 2026-10-06, no collapse.

| Level | Horizon | n | mean % | median % | mean excess % | excess-hit % |
|---|---|---|---|---|---|---|
| PAR (short-side hit) | 4w | 903 | 1.10 | 1.57 | 0.00 | 43.19 |
| PAR (short-side hit) | 8w | 899 | 2.11 | 2.57 | 0.00 | 46.16 |
| PAR (short-side hit) | 12w | 895 | 3.11 | 3.74 | -0.00 | 43.35 |
| LX_RM10_FM10 | 4w | 6 | 1.56 | 2.88 | 0.46 | 33.33 |
| LX_RM10_FM10 | 8w | 6 | 0.71 | 1.04 | -1.40 | 50.00 |
| LX_RM10_FM10 | 12w | 6 | 3.98 | 4.50 | 0.87 | 33.33 |
| LX_RM10_FM20 | 4w | 9 | 1.94 | 2.87 | 0.84 | 33.33 |
| LX_RM10_FM20 | 8w | 9 | 0.65 | 2.42 | -1.46 | 44.44 |
| LX_RM10_FM20 | 12w | 9 | 3.16 | 3.60 | 0.05 | 44.44 |
| LX_RM20_FM10 | 4w | 9 | -1.26 | 1.02 | -2.36 | 55.56 |
| LX_RM20_FM10 | 8w | 9 | -1.08 | -2.13 | -3.19 | 66.67 |
| LX_RM20_FM10 | 12w | 9 | -0.88 | 0.88 | -3.98 | 55.56 |
| LX_RM20_FM20 | 4w | 14 | 0.10 | 0.99 | -0.99 | 57.14 |
| LX_RM20_FM20 | 8w | 14 | 1.85 | 3.00 | -0.26 | 50.00 |
| LX_RM20_FM20 | 12w | 14 | 2.59 | 3.56 | -0.52 | 50.00 |

### (e) + down vs up episodes — horizon 4w, Median DD fixed

| Level | down eps | down mean % | down median % | up eps | up mean % | up median % | Median DD 4w % |
|---|---|---|---|---|---|---|---|
| LX_RM10_FM10 | 2 | -5.10 | -5.10 | 4 | 4.89 | 3.32 | -3.07 |
| LX_RM10_FM20 | 2 | -4.78 | -4.78 | 7 | 3.86 | 2.88 | -0.76 |
| LX_RM20_FM10 | 4 | -7.32 | -6.10 | 5 | 3.58 | 2.88 | -3.15 |
| LX_RM20_FM20 | 5 | -5.79 | -5.60 | 9 | 3.38 | 3.09 | -1.15 |
| Typical down period (every week whose 4w return < 0) | 281 | -3.33 | -2.51 | | | | |

### Dated episode lists (entry = Tuesday position date, first week of each run)


**LX_RM10_FM10** — RM < 10th pct AND FM > 90th pct (RM bottom 10%, FM top 10%)

| Entry | FM pct | RM pct | 4w % | excess 4w | max DD 4w % | 8w % | 12w % |
|---|---|---|---|---|---|---|---|
| 2018-05-08 | 96.9 | 8.3 | 3.76 | 2.66 | 0.00 | 2.42 | 5.81 |
| 2018-07-31 | 91.4 | 10.0 | 2.88 | 1.79 | -0.10 | 3.18 | -5.69 |
| 2018-10-23 | 94.3 | 5.8 | -3.60 | -4.70 | -3.63 | -9.97 | -3.93 |
| 2018-11-20 | 94.5 | 5.4 | -6.60 | -7.70 | -6.60 | -0.34 | 5.41 |
| 2020-03-17 | 98.0 | 0.8 | 10.05 | 8.95 | -11.54 | 11.50 | 18.70 |
| 2022-05-10 | 94.8 | 7.1 | 2.87 | 1.77 | -2.51 | -2.54 | 3.60 |

**LX_RM10_FM20** — RM < 10th pct AND FM > 80th pct (RM bottom 10%, FM top 20%)

| Entry | FM pct | RM pct | 4w % | excess 4w | max DD 4w % | 8w % | 12w % |
|---|---|---|---|---|---|---|---|
| 2015-12-15 | 85.6 | 4.9 | -5.95 | -7.05 | -7.49 | -8.74 | -1.16 |
| 2016-11-08 | 83.0 | 1.3 | 4.76 | 3.66 | 0.00 | 6.42 | 7.15 |
| 2017-01-03 | 88.5 | 7.7 | 0.96 | -0.13 | 0.00 | 5.50 | 4.88 |
| 2018-05-08 | 96.9 | 8.3 | 3.76 | 2.66 | 0.00 | 2.42 | 5.81 |
| 2018-07-31 | 91.4 | 10.0 | 2.88 | 1.79 | -0.10 | 3.18 | -5.69 |
| 2018-08-14 | 89.1 | 9.7 | 1.72 | 0.63 | -0.76 | -1.91 | -0.92 |
| 2018-10-23 | 94.3 | 5.8 | -3.60 | -4.70 | -3.63 | -9.97 | -3.93 |
| 2020-03-17 | 98.0 | 0.8 | 10.05 | 8.95 | -11.54 | 11.50 | 18.70 |
| 2022-05-10 | 94.8 | 7.1 | 2.87 | 1.77 | -2.51 | -2.54 | 3.60 |

**LX_RM20_FM10** — RM < 20th pct AND FM > 90th pct (RM bottom 20%, FM top 10%)

| Entry | FM pct | RM pct | 4w % | excess 4w | max DD 4w % | 8w % | 12w % |
|---|---|---|---|---|---|---|---|
| 2017-12-05 | 90.5 | 16.2 | 3.59 | 2.49 | -0.01 | 5.04 | 3.47 |
| 2018-03-27 | 97.5 | 17.1 | 1.02 | -0.07 | -1.18 | 4.62 | 5.25 |
| 2018-07-31 | 91.4 | 10.0 | 2.88 | 1.79 | -0.10 | 3.18 | -5.69 |
| 2018-10-16 | 95.8 | 10.9 | -3.12 | -4.22 | -6.00 | -5.67 | -8.09 |
| 2018-11-20 | 94.5 | 5.4 | -6.60 | -7.70 | -6.60 | -0.34 | 5.41 |
| 2020-03-03 | 93.4 | 18.9 | -13.94 | -15.04 | -25.50 | -2.13 | 0.88 |
| 2022-03-01 | 94.0 | 19.6 | 7.56 | 6.46 | -3.15 | -2.84 | -7.61 |
| 2022-04-26 | 95.5 | 14.8 | -5.60 | -6.69 | -6.57 | -9.09 | -5.12 |
| 2022-05-10 | 94.8 | 7.1 | 2.87 | 1.77 | -2.51 | -2.54 | 3.60 |

**LX_RM20_FM20** — RM < 20th pct AND FM > 80th pct (RM bottom 20%, FM top 20%)

| Entry | FM pct | RM pct | 4w % | excess 4w | max DD 4w % | 8w % | 12w % |
|---|---|---|---|---|---|---|---|
| 2012-01-03 | 80.4 | 18.0 | 3.68 | 2.59 | 0.00 | 7.60 | 9.88 |
| 2015-12-15 | 85.6 | 4.9 | -5.95 | -7.05 | -7.49 | -8.74 | -1.16 |
| 2016-11-08 | 83.0 | 1.3 | 4.76 | 3.66 | 0.00 | 6.42 | 7.15 |
| 2017-01-03 | 88.5 | 7.7 | 0.96 | -0.13 | 0.00 | 5.50 | 4.88 |
| 2017-03-07 | 87.7 | 16.9 | -0.35 | -1.44 | -1.13 | 0.83 | 2.60 |
| 2017-06-13 | 81.5 | 14.9 | 0.12 | -0.98 | -1.25 | 1.38 | 1.01 |
| 2017-11-21 | 88.2 | 19.5 | 3.09 | 1.99 | -0.07 | 9.00 | 4.51 |
| 2018-03-27 | 97.5 | 17.1 | 1.02 | -0.07 | -1.18 | 4.62 | 5.25 |
| 2018-10-16 | 95.8 | 10.9 | -3.12 | -4.22 | -6.00 | -5.67 | -8.09 |
| 2019-02-12 | 86.2 | 18.1 | 2.41 | 1.31 | -0.06 | 5.23 | 4.59 |
| 2020-03-03 | 93.4 | 18.9 | -13.94 | -15.04 | -25.50 | -2.13 | 0.88 |
| 2020-04-21 | 83.6 | 12.2 | 6.81 | 5.71 | 0.00 | 13.77 | 17.50 |
| 2022-03-01 | 94.0 | 19.6 | 7.56 | 6.46 | -3.15 | -2.84 | -7.61 |
| 2022-04-26 | 95.5 | 14.8 | -5.60 | -6.69 | -6.57 | -9.09 | -5.12 |

## Where a rule looks wrong (reported, not changed)

1. **Full-history ranking cannot pass rule (c) on this series.** Both shares drift for years at a time.
   FM net / OI has a median of −0.10 to −0.13 through 2009–2022, then −0.15 (2023), −0.15 (2024),
   −0.17 (2025), −0.20 (2026). RM net / OI fell to 0.10–0.16 in 2016–2018 and 2022, and has been
   0.44–0.48 since 2024. Ranked against the full history, "FM bottom 5%" therefore lands almost entirely
   in 2022–2026 (zero 2009–2017 episodes), and "RM bottom 10% / 20%" lands entirely before May 2023 (zero
   later episodes at every Liquidity Exit level — the same "RM leg unreachable since 2023" finding as
   open question 10). On full-history ranking, the levels pick dates by era rather than by extreme
   positioning, so (c) fails by construction. The Q15 study (`Q15_rolling_vs_full_history.md`)
   already recommended a rolling 3-year rank for COT net / OI for this reason. Under a no-look-ahead
   expanding rank the episodes do spread across both halves, and SQ_FM10 then passes (c) (mean 8w excess
   +1.01 pre / +0.27 post May 2023, +0.74 / +0.57 for 2009–17 / 2018–26), but it still fails (b) with
   58% excess-hit, so the overall answer does not change.
2. **"Full history" is look-ahead.** A 2012 week is ranked against 2026 positioning that was not
   known in 2012. The expanding-rank sensitivity removes this and does not change the verdict.
3. **(e) for Liquidity Exit passes on 2–5 down episodes.** The down episodes are clearly worse than a
   typical down month at every level (mean −4.8% to −7.3% vs −3.3%), but they are only 2–5 episodes, and
   the up episodes are as frequent and as large (+3.4% to +4.9%). The signal is not "the market falls"
   but "when it falls, it falls hard" — 2020-03-03, 2018-10-16 / 10-23, 2015-12-15 and 2022-04-26 drive
   it.
4. **(d) passes for SQUEEZE only because the neighbours are equally weak.** FM < 2.5 / 7.5 / 12.5 all
   show negative 8w mean excess, so "neighbours similar" here confirms the absence of an edge, not its
   stability.

## Median DD column — what was wrong and the fix

The old Liquidity Exit "Median DD" column (`CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260804.md` §5,
e.g. +0.0996 at RM < 30 / FM > 45) was the minimum of each episode's **point-to-point returns at
4w / 8w / 12w / 6m / 12m**, not a drawdown. When every horizon finished up, the "drawdown" came out
positive. It now walks the daily SPX closes for the 20 sessions after entry and takes the worst fall from
the entry close, capped at 0 (`cftc_episode_metrics.max_drawdown_pct`, also wired into
`cftc_grid._legacy_metrics`). Every value in this report is ≤ 0 (0 = the market never closed below
entry in those 4 weeks).

## Files

| File | Contents |
|---|---|
| `Q16_cot_netoi_summary.csv` | One row per level: a–e, overall, both sensitivities |
| `Q16_cot_netoi_horizons.csv` | Par (long- and short-side) and every level at 4w / 8w / 12w |
| `Q16_cot_netoi_episodes.csv` | Every episode for every level: FM/RM pct at entry, 4w/8w/12w return and excess, 4w max drawdown |
| `Q16_cot_netoi_results.json` | Full machine-readable output including neighbour and split detail |

## Not done / caveats

- CONFIG `cftc.positioning_patterns`, `positioning_patterns_signoff` and the live flags are untouched;
  this is a study only.
- Episode counts are 6–20 per level, so every percentage here moves 5–17 pp per episode.
- The latest episodes (Sep 2026) have no 8w / 12w return yet and are excluded at those horizons.

# COT re-run against the pre-set levels and pass/fail rules (Rohit 9 Oct item 8; also items 2 and 4)

**Result: no level passes all five rules, so no SQUEEZE or LIQUIDITY EXIT flag is supported.** Per your
12 Oct note, that is the result, not a failed piece of work. Each level is graded below against (a)–(e)
as written. One rule-level concern is raised separately at the end (quarterly-roll effect on net / OI).
Nothing was changed after seeing results.

Script `scripts/cot_item8_rerun.py` → `item8_cot_rerun.json`, `item8_squeeze_episodes.csv`,
`item8_liquidity_exit_episodes.csv`, `item8_weekly_panel.csv`.

## Set-up (fixed before the run)

| Item | Choice |
|---|---|
| Data | Restated CFTC TFF S&P 500 series (E-mini equivalents, no unit break), raw start 2006-06-13, last position 2026-10-06 |
| Measure | Net / open interest for Fast Money (Leveraged Funds) and Real Money (Asset Managers) |
| Ranking | Full history, point in time: each week ranked against every week from 2006-06-13 up to that week (no look-ahead). A whole-sample ranking is run as a sensitivity only. |
| Sample | Analysis from **2009-06-02** (single start date), 906 weeks |
| Entry | Friday release close (Tuesday position + 3 days); S&P 500 forward return over 20 / 40 / 60 sessions (4w / 8w / 12w) |
| Episodes | Consecutive qualifying weeks collapsed into one, dated at first fire |
| "Normal period" | Unconditional mean forward return over all 906 weeks |
| **Horizon (item 2)** | **SQUEEZE graded at 8 weeks** (pays within 4–8w; 4w also checked under e). **LIQUIDITY EXIT graded at 4 weeks** (risk flag). 12w shown for context. |

### Par row (item 2): every week, no condition

| Horizon | Weeks | Mean | Median | Up | Par excess-hit* | Down-window mean / median | Median DD |
|---|---|---|---|---|---|---|---|
| 4w | 902 | +1.07% | +1.58% | 67.5% | 56.9% | −3.46% / −2.23% | −1.59% |
| 8w | 898 | +2.19% | +2.73% | 73.2% | 55.5% | −4.56% / −3.21% | −2.26% |
| 12w | 894 | +3.18% | +3.87% | 75.6% | 55.5% | −5.34% / −3.88% | −2.80% |

\* Share of all weeks beating the mean — the ~56–57% any cell gets by chance (your "~60%").
Median DD = median of the worst close inside the window vs entry, so it is ≤ 0 by construction (item 4 fix).

### How each rule was read (written into the script before results)

- **a** ≥ 8 episodes passes; 4–7 shown but fails.
- **b** SQUEEZE at 8w: ≥ 70% of episodes beat the 8w mean; mean excess > 0; median excess ≥ −0.5 pt; the three largest
  episodes start ≥ 13 weeks apart (separate events). LIQUIDITY EXIT mirrored at 4w: ≥ 70% *under*-perform, mean
  excess < 0, median excess ≤ +0.5 pt, three largest losses ≥ 13 weeks apart.
- **c** Right-signed mean excess before and after 2023-05-02 and in both 2009–17 and 2018–26; a sub-period with no
  episode fails.
- **d** Every immediate neighbour (SQUEEZE FM 2.5 / 7.5 / 12.5 / 15; LIQUIDITY ±5 percentile points on each leg) has
  excess-hit within 15 pts and the same-sign mean excess; neighbours with < 4 episodes count as not similar.
- **e** SQUEEZE: mean excess > 0 at both 4w and 8w. LIQUIDITY EXIT: down episodes average ≥ 1.0 pt worse than the
  typical down window (4w: −3.46%), and the down share exceeds the unconditional 32.5%.

## Results

| Level | Episodes (weeks) | a | b | c | d | e | Pass |
|---|---|---|---|---|---|---|---|
| SQUEEZE FM ≤ 5 | 25 (114) | ✓ | ✗ | ✗ | ✓ | ✗ | **✗** |
| SQUEEZE FM ≤ 10 | 33 (168) | ✓ | ✗ | ✓ | ✗ | ✓ | **✗** |
| check: FM ≤ 5 & RM > median | 16 (59) | ✓ | ✗ | ✗ | ✓ | ✗ | ✗ |
| check: FM ≤ 10 & RM > median | 21 (96) | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ |
| LIQ EXIT RM ≤ 10 & FM ≥ 90 | 10 (20) | ✓ | ✓ | ✗ | ✗ | ✓ | **✗** |
| LIQ EXIT RM ≤ 10 & FM ≥ 80 | 15 (31) | ✓ | ✗ | ✗ | ✗ | ✗ | **✗** |
| LIQ EXIT RM ≤ 20 & FM ≥ 90 | 15 (42) | ✓ | ✗ | ✗ | ✗ | ✓ | **✗** |
| LIQ EXIT RM ≤ 20 & FM ≥ 80 | 21 (76) | ✓ | ✗ | ✗ | ✗ | ✗ | **✗** |

### SQUEEZE (8w primary; par mean +2.19%, par excess-hit 55.5%)

| Level | 4w mean / excess | 8w mean | 8w excess mean / median | 8w excess-hit | Pre / post May-23 excess | 2009–17 / 2018–26 excess |
|---|---|---|---|---|---|---|
| FM ≤ 5 | +1.96% / +0.89 | +1.78% | −0.41 / +0.37 | **50.0%** | +0.05 (12) / −0.87 (12) | −1.68 (8) / +0.23 (16) |
| FM ≤ 10 | +2.20% / +1.13 | +2.56% | +0.37 / +1.70 | **58.1%** | +0.45 (15) / +0.29 (16) | +0.13 (11) / +0.50 (20) |
| FM ≤ 5 & RM > median | +1.13% / +0.06 | +1.24% | −0.95 / −1.01 | 33.3% | −1.39 (2) / −0.88 (13) | −0.30 (1) / −0.99 (14) |
| FM ≤ 10 & RM > median | +1.14% / +0.08 | +2.23% | +0.04 / −0.30 | 47.4% | −1.39 (2) / +0.21 (17) | −0.30 (1) / +0.06 (18) |

Why they fail:
- **FM ≤ 5:** (b) excess-hit 50% vs 70% needed, mean excess negative, top-3 episodes not separate; (c) negative after
  May 2023 and in 2009–17; (e) pays at 4w (+0.89) but not at 8w (−0.41).
- **FM ≤ 10:** the strongest SQUEEZE cell, but (b) excess-hit 58.1% (par is 55.5%) — barely above chance; (d) the
  7.5 neighbour has negative mean excess (−0.40). It does pay at 4w (excess-hit 71.9%, +1.13 pt) and keeps a
  positive excess in all four sub-periods, so it is the only near-miss: real but small, and centred on 4 weeks.
- **The RM-above-median check makes it worse** in both cases (8w excess-hit 33% / 47%). RM does not belong in the
  condition, consistent with your 4 Aug note that FM does the work.

### LIQUIDITY EXIT (4w primary; par mean +1.07%, typical down window −3.46%, down share 32.5%)

| Level | 4w mean | 4w excess mean / median | Under-perform share | Down episodes: n, mean / median | Up episodes: n, mean / median | Median DD 4w |
|---|---|---|---|---|---|---|
| RM ≤ 10 & FM ≥ 90 | +0.09% | −0.98 / −0.59 | **70.0%** | 4: **−6.66% / −7.05%** | 6: +4.60% / +1.07% | **−3.35%** |
| RM ≤ 10 & FM ≥ 80 | +1.52% | +0.45 / +0.39 | 46.7% | 4: −5.34% / −6.10% | 11: +4.01% / +1.79% | −1.39% |
| RM ≤ 20 & FM ≥ 90 | +0.48% | −0.59 / −0.43 | 60.0% | 7: −4.46% / −2.70% | 8: +4.80% / +1.81% | −2.93% |
| RM ≤ 20 & FM ≥ 80 | +0.83% | −0.24 / +0.54 | 42.9% | 7: −2.86% / −1.86% | 14: +2.68% / +1.84% | −1.22% |

(Par median DD over 4w: −1.59%.)

Why they fail:
- **RM ≤ 10 & FM ≥ 90** passes a, b and e — its down episodes average −6.66% vs a typical −3.46% and its median DD
  (−3.35%) is twice par — but fails **(c)**: it has **no episode after May 2023** and its 2018–26 mean excess is
  +0.25 (wrong sign), and **(d)**: all four neighbours differ (RM ≤ 5 has only 5 episodes and the opposite sign;
  RM ≤ 15 excess-hit 46%). It is a knife-edge cell.
- **All four fail (c)** for the same structural reason: Real Money has not been in its bottom 20% (net / OI, full
  history) in a single week since May 2023 — it has averaged the 89th percentile (occupancy table below). As
  written, the rule cannot fire today.
- By 12w every Liquidity Exit cell is positive (RM ≤ 10 & FM ≥ 90: +6.86%, 10 of 10 up). Whatever the flag
  catches is a 4-week shake-out, not a top.

### Item 4 — Liquidity Exit dated episodes

RM ≤ 10 & FM ≥ 90 (4w / 8w / 12w S&P, worst close inside 4w):
2013-12-17, 2014-12-16, 2015-12-15, 2017-01-03, 2018-05-08, 2018-10-23, 2018-11-20, 2018-12-11, 2020-03-17,
2022-05-10. Every cell's full list with all horizons and drawdowns: `item8_liquidity_exit_episodes.csv`
(SQUEEZE: `item8_squeeze_episodes.csv`). The down-vs-up split and the fixed Median DD are in the table above for
all four cells, at each horizon in the JSON.

## Where the percentiles have sat (why some cells cannot fire)

| Period | Weeks | FM pct mean | RM pct mean | Weeks FM ≤ 10 | Weeks FM ≥ 80 | Weeks RM ≤ 20 |
|---|---|---|---|---|---|---|
| 2009-06 → 2017 | 448 | 50.1 | 21.0 | 33 | 70 | 219 |
| 2018 → 2023-04 | 278 | 62.3 | 38.2 | 36 | 107 | 86 |
| 2023-05 → 2026-10 | 180 | **13.1** | **89.2** | **99** | **0** | **0** |

Since May 2023, FM / OI has sat in its bottom decile 55% of weeks (99 of 180) and RM / OI in its top decile 66%.
Current reading (6 Oct): FM / OI −0.213 (2.5th pct), RM / OI +0.466 (94.6th pct) — the SQUEEZE condition is "on"
by the full-history rank, and has been for most of three years. That is the drift found in the rolling vs full-history
study (Q15: FM net / OI mean down 1 SD since 2022), and it is why a full-history rank of COT turns these flags into
regime labels rather than rare events.

## Sensitivity: whole-sample (look-ahead) ranking

Same rules, ranks computed on the full 2006–2026 sample at once: nothing passes either. SQUEEZE excess-hit falls to
36–50% and LIQUIDITY EXIT to 43–56%, so the point-in-time choice is not what sinks them.

## Rule concerns raised, not applied (per "say so in the report rather than changing it")

1. **Quarterly-roll effect on net / OI.** Open interest falls on average **5.9%** in the weeks around quarterly
   expiry (vs **+1.4%** in other weeks), so net / OI jumps on a smaller denominator. 48–53% of every LIQUIDITY EXIT
   cell's episodes sit within two weeks of a March/June/September/December expiry, against 31% of all weeks
   (e.g. 2013-12-17, 2014-12-16, 2015-12-15, 2016-12-06). Some of what the flag "sees" is the roll. A fix would be
   net / (OI averaged over 4 weeks) or excluding roll weeks — a definition change, so yours to decide.
2. **Full-history ranking + three years of drift** (table above) makes SQUEEZE fire for most of 2023–26 and makes
   LIQUIDITY EXIT impossible. The Q15 study recommends a rolling 3-year rank for COT net / OI; under item 8's rules
   as written, the answer stays "no flag".
3. **SQUEEZE FM ≤ 10 at 4 weeks** is the one result with a consistent sign: 4w excess-hit 71.9%, +1.13 pt, positive in
   all four sub-periods. It fails at 8w (58.1%). If you consider 4 weeks to be inside "4–8 weeks", this is the
   closest thing to a surviving cell; under the 8w reading used here, it fails.

## What this means for the page (item 3)

The SQUEEZE "FM < 10th" and LIQUIDITY EXIT "FM ≥ 80th" placeholders have no validated replacement. Under item 8's
own rule ("If none pass, we show no flag") they should be removed from the page, banner and Overwatch once you
confirm this report.

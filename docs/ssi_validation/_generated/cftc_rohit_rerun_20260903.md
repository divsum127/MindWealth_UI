# CFTC SQUEEZE / LIQUIDITY EXIT — Rohit re-run (Aug 2026 spec)

Generated: 20260903

## Worked examples — why mean−median gap, not Sharpe or hit rate alone

**Example A (tail-driven squeeze is real):** +22%, +18%, +14%, +3%, +2%, +1%, −1%, −2%, −4%

- mean **5.8889%**, median **2.0%**, gap **3.8889%**, hit **66.67%**, worst **-4.0%**

**Example B (nothing there — market beta):** +6%, +5%, +4%, +3%, +3%, +2%, +1%, −1%, −2%

- mean **2.3333%**, median **3.0%**, gap **-0.6667%**, hit **77.78%**, worst **-2.0%**

B has higher hit rate and better worst case. Only the gap and dated top instances reveal A's tail edge.

## Data coverage

- CFTC TFF S&P 500, restated into emini_equivalent units (component contract lines at notional weight - E-mini 1.0, big 5.0, micro 0.1 - so CFTC's 2023-05-02 redefinition of the Consolidated line no longer puts a 5x seam mid-sample); raw 2006-06-13 to 2026-08-25 (1055 weekly prints); first full 156w window 2009-06-02; analysis weeks 900 (2009-06-02 to 2026-08-25); unit breaks detected: none.
- FM net distribution (fixed, full sample): `{'p2_5': -721367.3, 'p5': -647700.3, 'p10': -576582.8, 'min': -901710.0, 'max': 223837.0, 'median': -325735.7, 'n': 1055}`
- **Sample start — one number, everywhere:**
  - Raw TFF weekly prints from **2006-06-13** to **2026-08-25** (**1055** weeks).
  - First **full 156-week** window closes **2009-06-02**, and that *is* the analysis start — partial windows are no longer ranked, so there is no second, looser start date to quote. Analysis: **900** weeks (2009-06-02 → 2026-08-25).
  - **Units:** `emini_equivalent`. CFTC redefined the S&P 500 Consolidated line on 2023-05-02 (big-contract equivalents with micro excluded → E-mini equivalents with micro included), which put a ~5x seam mid-sample in every earlier version of this report. The series is now summed from the component contract lines at notional weight, so it is continuous by construction.
  - **Unit-break scan:** **none** — no week where every field scales by a common factor.
  - **GFC 2008:** **not** in the percentile grids. The first rankable week is **2009-06-02**, after the crash. Earlier statements that the GFC was included came from ranking partial windows from 20 observations; those ranks were labelled 3-year percentiles but were not. Including 2008 needs a shorter window, an explicitly accepted partial window, or the legacy proxy — a decision, not a code change.
  - **Pre-2006:** TFF Leveraged Money starts 2006-06-13, so there is nothing to rebuild from 2003 in this definition. The legacy COT non-commercial series is built and cached, but the 2006–2010 overlap (level corr 0.64, pctile corr 0.54, ~half of FM<10 weeks disagree) says it is not a like-for-like FM substitute — kept as labelled context, not stitched in.

## Executive summary — read this before the grids

- **FM percentile has no linear relationship with SPX forward returns.** R² tops out at **0.002989** across 4 horizons, with p-values as weak as **0.63**; nothing is significant at any horizon. That does not rule out a threshold effect in the tail — a linear fit would not show one — but it does settle the row 42 question: at that R², whether Layer 3 applies `invert=True` to `cot_fast_money` is immaterial either way.
- **Rank cells on excess-hit, not on the mean−median gap alone.** Both orderings are published below; where they disagree, the excess-hit table is the one to act on, and any cell below the PAR excess-hit is marked as such.
- **Any cell worth recommending carries a pre/post 2023-05-02 split** (see the seam-stability section). A cell that only works on one side of that date does not work.

## §6a PAR row (unconditional — every week in sample, no episode collapse)

Excess = SPX forward return minus mean SPX return across **all** weeks at that horizon.
excess_hit = share of observations that **beat the market** (excess > 0), not merely positive SPX.

- **4w** (bench 1.1012924241147808%): n_wk=897 | mean=1.1013% med=1.569% | mean_excess=0.0% med_excess=0.4677% | hit=68.9% excess_hit=56.86%
- **8w** (bench 2.114655217342806%): n_wk=893 | mean=2.1147% med=2.6109% | mean_excess=0.0% med_excess=0.4962% | hit=72.79% excess_hit=54.09%
- **12w** (bench 3.110162175631966%): n_wk=889 | mean=3.1102% med=3.8267% | mean_excess=-0.0% med_excess=0.7165% | hit=75.7% excess_hit=56.81%
- **6m** (bench 6.438833357965696%): n_wk=875 | mean=6.4388% med=7.0725% | mean_excess=-0.0% med_excess=0.6337% | hit=79.77% excess_hit=53.94%
- **12m** (bench 12.973480094398107%): n_wk=849 | mean=12.9735% med=13.9287% | mean_excess=0.0% med_excess=0.9552% | hit=86.93% excess_hit=53.59%

## SQUEEZE — top cells by mean−median gap at 12w (rank metric; read with dated instances)

| FM < | RM > | n_wk | n_ep | mean % | median % | gap % | hit % | mean_ex % | med_ex % | ex_hit % | best_for_signal % | worst_for_signal % | top instances (date ret) |
|----|----|----|----|------|--------|-----|-----|---------|--------|--------|-----------------|------------------|------------------------|
| 5 | 45 | 11 | 5 | 4.6104 | 4.0611 | 0.5493 | 100.0 | 1.5003 | 0.9509 | 80.0 | 8.4371 | 1.5928 | 2023-04-18 +8.4371%; 2019-11-05 +5.6690%; 2023-05-30 +4.0611% |
| 5 | 40 | 12 | 5 | 4.3346 | 4.0611 | 0.2735 | 100.0 | 1.2244 | 0.9509 | 80.0 | 7.058 | 1.5928 | 2023-04-11 +7.0580%; 2019-11-05 +5.6690%; 2023-05-30 +4.0611% |
| 5 | 50 | 10 | 4 | 4.94 | 4.8651 | 0.0749 | 100.0 | 1.8298 | 1.7549 | 75.0 | 8.4371 | 1.5928 | 2023-04-18 +8.4371%; 2019-11-05 +5.6690%; 2023-05-30 +4.0611% |

## SQUEEZE — all rolling cells by mean−median gap at 12w (reference)

| FM < | RM > | n_wk | n_ep | mean % | median % | gap % | hit % | mean_ex % | med_ex % | ex_hit % | best_for_signal % | worst_for_signal % |
|----|----|----|----|------|--------|-----|-----|---------|--------|--------|-----------------|------------------|
| 5 | 45 | 11 | 5 | 4.6104 | 4.0611 | 0.5493 | 100.0 | 1.5003 | 0.9509 | 80.0 | 8.4371 | 1.5928 |
| 5 | 40 | 12 | 5 | 4.3346 | 4.0611 | 0.2735 | 100.0 | 1.2244 | 0.9509 | 80.0 | 7.058 | 1.5928 |
| 5 | 50 | 10 | 4 | 4.94 | 4.8651 | 0.0749 | 100.0 | 1.8298 | 1.7549 | 75.0 | 8.4371 | 1.5928 |
| 12.5 | 50 | 26 | 11 | 3.5686 | 3.6058 | -0.0372 | 90.91 | 0.4585 | 0.4956 | 72.73 | 11.2305 | -14.1928 |
| 30 | 45 | 120 | 31 | 3.1457 | 3.2921 | -0.1464 | 80.65 | 0.0355 | 0.1819 | 54.84 | 12.3439 | -15.0261 |
| 30 | 40 | 122 | 31 | 3.1012 | 3.2921 | -0.1909 | 80.65 | -0.009 | 0.1819 | 54.84 | 12.3439 | -15.0261 |
| 30 | 60 | 93 | 29 | 2.7562 | 3.0904 | -0.3342 | 79.31 | -0.3539 | -0.0198 | 48.28 | 12.3439 | -15.0261 |
| 30 | 65 | 82 | 27 | 2.6501 | 3.0647 | -0.4146 | 77.78 | -0.4601 | -0.0455 | 48.15 | 12.3439 | -15.0261 |
| 10 | 60 | 14 | 7 | 1.4696 | 2.1428 | -0.6732 | 85.71 | -1.6406 | -0.9674 | 42.86 | 8.7829 | -14.1928 |
| 12.5 | 45 | 32 | 12 | 2.4182 | 3.2199 | -0.8017 | 83.33 | -0.6919 | 0.1097 | 58.33 | 8.7829 | -14.1928 |
| 30 | 50 | 111 | 30 | 3.3384 | 4.1483 | -0.8099 | 80.0 | 0.2282 | 1.0382 | 60.0 | 12.3439 | -15.0261 |
| 25 | 45 | 96 | 30 | 2.945 | 3.8183 | -0.8733 | 83.33 | -0.1651 | 0.7082 | 56.67 | 10.7851 | -15.0261 |
| 12.5 | 40 | 33 | 12 | 2.3033 | 3.2199 | -0.9166 | 83.33 | -0.8069 | 0.1097 | 58.33 | 8.7829 | -14.1928 |
| 25 | 60 | 71 | 25 | 2.3986 | 3.3172 | -0.9186 | 80.0 | -0.7115 | 0.207 | 52.0 | 10.7851 | -15.0261 |
| 25 | 40 | 98 | 30 | 2.8991 | 3.8183 | -0.9193 | 83.33 | -0.2111 | 0.7082 | 56.67 | 10.7851 | -15.0261 |
| 12.5 | 65 | 16 | 8 | 1.7212 | 2.6452 | -0.924 | 87.5 | -1.3889 | -0.4649 | 50.0 | 8.7829 | -14.1928 |
| 25 | 65 | 62 | 25 | 2.3165 | 3.3172 | -1.0007 | 80.0 | -0.7937 | 0.207 | 52.0 | 10.7851 | -15.0261 |
| 10 | 50 | 21 | 9 | 3.2241 | 4.2369 | -1.0128 | 88.89 | 0.1139 | 1.1267 | 66.67 | 8.7829 | -14.1928 |
| 10 | 45 | 25 | 9 | 3.1892 | 4.2369 | -1.0477 | 88.89 | 0.0791 | 1.1267 | 66.67 | 8.7829 | -14.1928 |
| 5 | 55 | 8 | 3 | 4.1621 | 5.2245 | -1.0624 | 100.0 | 1.0519 | 2.1143 | 66.67 | 5.669 | 1.5928 |

## SQUEEZE — tight FM rolling percentiles (Rohit §2)

| FM roll pct | RM>40 12w | RM>45 12w | RM>50 12w |
|-------------|-----------|-----------|-----------|
| <5 | n=5 gap=0.2735 | n=5 gap=0.5493 | n=4 gap=0.0749 |
| <7.5 | n=7 gap=-1.8943 | n=7 gap=-1.6973 | n=7 gap=-1.6525 |
| <10 | n=9 gap=-1.2009 | n=9 gap=-1.0477 | n=9 gap=-1.0128 |
| <12.5 | n=12 gap=-0.9166 | n=12 gap=-0.8017 | n=11 gap=-0.0372 |
| <15 | n=19 gap=-2.3318 | n=19 gap=-2.2592 | n=19 gap=-2.0131 |
| <20 | n=24 gap=-1.2627 | n=24 gap=-1.2053 | n=24 gap=-1.0857 |

## SQUEEZE absolute cuts (Rohit §4)

- `FM_roll_pct<10 AND FM_net<0`: n_ep=18 (wk=78) | mean=3.7799% med=4.9529% gap=-1.1731% | hit=77.78% excess_hit=61.11% | mean_excess=0.6697% med_excess=1.8428% | best_for_signal=13.001% worst_for_signal=-14.1928%
- `FM_roll_pct<7.5 AND FM_net<0`: n_ep=19 (wk=62) | mean=3.5611% med=4.2369% gap=-0.6758% | hit=73.68% excess_hit=63.16% | mean_excess=0.4509% med_excess=1.1267% | best_for_signal=16.6906% worst_for_signal=-14.1928%
- `FM_roll_pct<5 AND FM_net<0`: n_ep=14 (wk=43) | mean=2.8952% med=3.44% gap=-0.5448% | hit=71.43% excess_hit=57.14% | mean_excess=-0.215% med_excess=0.3298% | best_for_signal=16.6906% worst_for_signal=-10.9659%
- `FM_net<fixed_p2.5`: n_ep=3 (wk=4) | mean=5.2955% med=5.9005% gap=-0.605% | hit=66.67% excess_hit=66.67% | mean_excess=2.1853% med_excess=2.7903% | best_for_signal=14.2014% worst_for_signal=-4.2154%
- `FM_net<fixed_p5`: n_ep=8 (wk=21) | mean=4.4608% med=6.1576% gap=-1.6967% | hit=75.0% excess_hit=62.5% | mean_excess=1.3507% med_excess=3.0474% | best_for_signal=12.0471% worst_for_signal=-6.1409%
- `FM_net<fixed_p10`: n_ep=15 (wk=55) | mean=1.675% med=2.2554% gap=-0.5804% | hit=73.33% excess_hit=40.0% | mean_excess=-1.4352% med_excess=-0.8548% | best_for_signal=11.3486% worst_for_signal=-12.9293%
- `FM_net/open_interest <= p2.5 (-0.2155)`: n_ep=8 (wk=23) | mean=2.305% med=1.7416% gap=0.5635% | hit=75.0% excess_hit=37.5% | mean_excess=-0.8051% med_excess=-1.3686% | best_for_signal=8.7119% worst_for_signal=-6.3695%
- `FM_net/open_interest <= p5.0 (-0.2021)`: n_ep=13 (wk=45) | mean=2.8815% med=2.7254% gap=0.1561% | hit=84.62% excess_hit=46.15% | mean_excess=-0.2287% med_excess=-0.3848% | best_for_signal=10.5667% worst_for_signal=-6.3695%
- `FM_net/open_interest <= p10.0 (-0.1753)`: n_ep=15 (wk=90) | mean=3.3169% med=3.89% gap=-0.5731% | hit=80.0% excess_hit=66.67% | mean_excess=0.2067% med_excess=0.7798% | best_for_signal=14.4014% worst_for_signal=-12.7874%

## LIQUIDITY EXIT — top cells by mean−median gap at 4w (short side)

`best_for_signal` / `worst_for_signal` are relative to the side the pattern trades. SQUEEZE is long, so best = highest forward return. LIQUIDITY EXIT is short, so best = *most negative* forward return. The two tables therefore order these columns in opposite directions on purpose.

| RM < | FM > | n_wk | n_ep | mean % | median % | gap % | hit % | mean_ex % | med_ex % | ex_hit % | best_for_signal % | worst_for_signal % |
|----|----|----|----|------|--------|-----|-----|---------|--------|--------|-----------------|------------------|
| 15 | 75 | 39 | 15 | 0.1337 | 1.4562 | -1.3225 | 40.0 | -0.9676 | 0.3549 | 46.67 | -10.5122 | 10.0495 |
| 40 | 70 | 134 | 37 | 0.4458 | 1.6926 | -1.2468 | 32.43 | -0.6555 | 0.5913 | 45.95 | -13.9437 | 6.1655 |
| 35 | 45 | 219 | 48 | 0.7447 | 1.9759 | -1.2312 | 35.42 | -0.3566 | 0.8746 | 39.58 | -10.7794 | 8.8998 |
| 30 | 45 | 198 | 48 | 0.1286 | 1.3 | -1.1714 | 39.58 | -0.9727 | 0.1987 | 47.92 | -10.7794 | 7.3993 |
| 35 | 70 | 116 | 33 | 0.4116 | 1.5739 | -1.1623 | 33.33 | -0.6897 | 0.4726 | 45.45 | -10.5122 | 6.1655 |
| 40 | 55 | 196 | 49 | 0.5307 | 1.6769 | -1.1462 | 36.73 | -0.5706 | 0.5756 | 44.9 | -13.9437 | 8.6265 |
| 25 | 45 | 178 | 49 | 0.2077 | 1.3512 | -1.1435 | 38.78 | -0.8936 | 0.2499 | 46.94 | -10.7794 | 7.3993 |
| 30 | 70 | 102 | 32 | -0.0077 | 1.1178 | -1.1255 | 34.38 | -1.109 | 0.0165 | 50.0 | -10.5122 | 6.1655 |
| 40 | 45 | 244 | 51 | 0.6454 | 1.724 | -1.0786 | 37.25 | -0.4559 | 0.6227 | 39.22 | -13.9437 | 8.8998 |
| 15 | 45 | 101 | 30 | 0.3175 | 1.375 | -1.0576 | 43.33 | -0.7838 | 0.2738 | 46.67 | -10.7794 | 10.0495 |
| 35 | 60 | 155 | 42 | 1.069 | 2.1118 | -1.0428 | 26.19 | -0.0323 | 1.0105 | 38.1 | -10.7419 | 8.6265 |
| 35 | 55 | 174 | 46 | 0.5891 | 1.6254 | -1.0363 | 34.78 | -0.5122 | 0.5241 | 43.48 | -10.7794 | 8.6265 |
| 25 | 70 | 90 | 32 | 0.1045 | 1.1363 | -1.0318 | 34.38 | -0.9968 | 0.035 | 50.0 | -10.5122 | 6.4949 |
| 40 | 50 | 220 | 54 | 0.6623 | 1.6848 | -1.0225 | 38.89 | -0.439 | 0.5835 | 44.44 | -13.9437 | 8.6265 |
| 40 | 75 | 108 | 36 | 1.0357 | 2.0449 | -1.0092 | 36.11 | -0.0656 | 0.9436 | 41.67 | -13.9437 | 10.0495 |

### LIQUIDITY EXIT — dated instances for the cells above

- `RM_roll_pct<15 AND FM_roll_pct>75`: 2022-04-12 -10.5122%; 2015-12-08 -5.8393%; 2022-04-26 -5.5978%; 2022-02-08 -5.3889%; 2016-01-12 -4.4783%; 2016-04-26 -0.7477%; 2014-12-16 +1.0103%; 2015-04-21 +1.4562%; 2018-10-30 +2.2799%
- `RM_roll_pct<40 AND FM_roll_pct>70`: 2022-04-12 -10.5122%; 2012-05-01 -6.5798%; 2015-12-08 -5.8393%; 2018-10-16 -3.1225%; 2015-06-02 -2.2037%; 2015-04-14 +0.1565%; 2013-11-05 +1.6926%; 2018-07-31 +2.8843%; 2021-11-30 +4.9499%
- `RM_roll_pct<35 AND FM_roll_pct>45`: 2022-04-12 -10.5122%; 2011-07-05 -6.2659%; 2012-04-17 -4.3228%; 2011-05-03 -3.1011%; 2012-03-13 -1.9514%; 2015-11-24 -1.1895%; 2012-04-03 -0.7832%; 2018-07-31 +2.8843%; 2021-11-30 +4.9499%
- `RM_roll_pct<30 AND FM_roll_pct>45`: 2022-04-12 -10.5122%; 2011-07-05 -6.2659%; 2012-04-17 -4.3228%; 2018-10-23 -3.6049%; 2011-05-03 -3.1011%; 2012-03-13 -1.9514%; 2015-11-24 -1.1895%; 2012-04-03 -0.7832%; 2021-12-07 +0.2951%
- `RM_roll_pct<35 AND FM_roll_pct>70`: 2022-04-12 -10.5122%; 2012-05-01 -6.5798%; 2015-12-08 -5.8393%; 2018-10-23 -3.6049%; 2015-06-02 -2.2037%; 2015-04-14 +0.1565%; 2015-05-12 +0.2896%; 2018-07-31 +2.8843%; 2021-11-30 +4.9499%
- `RM_roll_pct<40 AND FM_roll_pct>55`: 2022-04-12 -10.5122%; 2011-07-05 -6.2659%; 2012-04-17 -4.3228%; 2018-10-16 -3.1225%; 2011-05-03 -3.1011%; 2015-12-01 -1.8677%; 2012-04-03 -0.7832%; 2018-07-31 +2.8843%; 2021-11-30 +4.9499%
- `RM_roll_pct<25 AND FM_roll_pct>45`: 2015-07-28 -10.7794%; 2022-04-12 -10.5122%; 2011-07-05 -6.2659%; 2012-04-17 -4.3228%; 2018-10-23 -3.6049%; 2012-03-13 -1.9514%; 2015-11-24 -1.1895%; 2012-04-03 -0.7832%; 2021-12-14 +1.9909%
- `RM_roll_pct<30 AND FM_roll_pct>70`: 2022-04-12 -10.5122%; 2012-05-01 -6.5798%; 2015-12-08 -5.8393%; 2018-10-23 -3.6049%; 2015-06-02 -2.2037%; 2015-04-14 +0.1565%; 2015-05-12 +0.2896%; 2021-12-07 +0.2951%; 2014-11-04 +3.0928%
- `RM_roll_pct<40 AND FM_roll_pct>45`: 2022-04-12 -10.5122%; 2011-07-05 -6.2659%; 2012-04-17 -4.3228%; 2018-10-16 -3.1225%; 2011-05-03 -3.1011%; 2012-03-13 -1.9514%; 2015-11-24 -1.1895%; 2012-04-03 -0.7832%; 2018-07-31 +2.8843%
- `RM_roll_pct<15 AND FM_roll_pct>45`: 2015-07-28 -10.7794%; 2022-04-12 -10.5122%; 2010-05-11 -8.6608%; 2011-07-05 -6.2659%; 2022-02-08 -5.3889%; 2015-08-18 -4.8457%; 2015-06-02 -2.2037%; 2015-11-24 -1.1895%; 2018-10-30 +2.2799%
- `RM_roll_pct<35 AND FM_roll_pct>60`: 2011-07-12 -10.7419%; 2022-04-12 -10.5122%; 2012-05-01 -6.5798%; 2018-10-23 -3.6049%; 2015-12-01 -1.8677%; 2012-04-03 -0.7832%; 2018-07-31 +2.8843%; 2012-02-28 +2.9398%; 2021-11-30 +4.9499%
- `RM_roll_pct<35 AND FM_roll_pct>55`: 2022-04-12 -10.5122%; 2011-07-05 -6.2659%; 2012-04-17 -4.3228%; 2018-10-23 -3.6049%; 2011-05-03 -3.1011%; 2015-12-01 -1.8677%; 2012-04-03 -0.7832%; 2018-07-31 +2.8843%; 2021-11-30 +4.9499%
- `RM_roll_pct<25 AND FM_roll_pct>70`: 2022-04-12 -10.5122%; 2012-05-01 -6.5798%; 2015-12-08 -5.8393%; 2018-10-23 -3.6049%; 2015-06-02 -2.2037%; 2015-04-14 +0.1565%; 2015-05-12 +0.2896%; 2021-12-14 +1.9909%; 2014-11-04 +3.0928%
- `RM_roll_pct<40 AND FM_roll_pct>50`: 2022-04-12 -10.5122%; 2011-07-05 -6.2659%; 2012-04-17 -4.3228%; 2018-10-16 -3.1225%; 2011-05-03 -3.1011%; 2012-03-13 -1.9514%; 2015-11-24 -1.1895%; 2012-04-03 -0.7832%; 2018-07-31 +2.8843%
- `RM_roll_pct<40 AND FM_roll_pct>75`: 2022-04-12 -10.5122%; 2015-12-08 -5.8393%; 2022-04-26 -5.5978%; 2018-10-16 -3.1225%; 2015-05-19 -1.2872%; 2013-11-05 +1.6926%; 2018-08-14 +1.7240%; 2018-07-31 +2.8843%; 2021-11-30 +4.9499%

## LIQUIDITY EXIT — FM>70 vs FM>75 episode dates (Rohit §7)

### RM<20 FM>70 (n_ep=25)
- 2022-04-12: 4w=-10.5122% excess_4w=-11.6135% 8w=-8.633% 12w=-12.3485%
- 2021-12-14: 4w=1.9909% excess_4w=0.8896% 8w=-2.8055% 12w=-9.2743%
- 2022-02-08: 4w=-5.3889% excess_4w=-6.4902% 8w=-0.8933% 12w=-8.2863%
- 2015-06-02: 4w=-2.2037% excess_4w=-3.305% 8w=-0.0488% 12w=-8.0153%
- 2018-10-23: 4w=-3.6049% excess_4w=-4.7062% 8w=-9.9708% 12w=-3.933%
- 2012-05-01: 4w=-6.5798% excess_4w=-7.6811% 8w=-5.2617% 12w=-3.2579%
- 2015-12-08: 4w=-5.8393% excess_4w=-6.9406% 8w=-8.8942% 12w=-2.9962%
- 2015-04-14: 4w=0.1565% excess_4w=-0.9448% 8w=0.4466% 12w=-2.1247%
- 2015-05-12: 4w=0.2896% excess_4w=-0.8117% 8w=-2.2776% 12w=-0.7413%
### RM<20 FM>75 (n_ep=21)
- 2022-04-12: 4w=-10.5122% excess_4w=-11.6135% 8w=-8.633% 12w=-12.3485%
- 2021-12-14: 4w=1.9909% excess_4w=0.8896% 8w=-2.8055% 12w=-9.2743%
- 2022-02-08: 4w=-5.3889% excess_4w=-6.4902% 8w=-0.8933% 12w=-8.2863%
- 2022-04-26: 4w=-5.5978% excess_4w=-6.6991% 8w=-9.0887% 12w=-5.1152%
- 2018-10-23: 4w=-3.6049% excess_4w=-4.7062% 8w=-9.9708% 12w=-3.933%
- 2015-12-08: 4w=-5.8393% excess_4w=-6.9406% 8w=-8.8942% 12w=-2.9962%
- 2014-11-04: 4w=3.0928% excess_4w=1.9915% 8w=2.2911% 12w=0.4349%
- 2015-04-21: 4w=1.4562% excess_4w=0.3549% 8w=0.1502% 12w=1.2874%
- 2015-02-03: 4w=2.3658% excess_4w=1.2645% 8w=0.4712% 12w=1.7307%
### RM<25 FM>70 (n_ep=32)
- 2022-04-12: 4w=-10.5122% excess_4w=-11.6135% 8w=-8.633% 12w=-12.3485%
- 2021-12-14: 4w=1.9909% excess_4w=0.8896% 8w=-2.8055% 12w=-9.2743%
- 2015-06-02: 4w=-2.2037% excess_4w=-3.305% 8w=-0.0488% 12w=-8.0153%
- 2018-10-23: 4w=-3.6049% excess_4w=-4.7062% 8w=-9.9708% 12w=-3.933%
- 2012-05-01: 4w=-6.5798% excess_4w=-7.6811% 8w=-5.2617% 12w=-3.2579%
- 2015-12-08: 4w=-5.8393% excess_4w=-6.9406% 8w=-8.8942% 12w=-2.9962%
- 2015-04-14: 4w=0.1565% excess_4w=-0.9448% 8w=0.4466% 12w=-2.1247%
- 2015-05-12: 4w=0.2896% excess_4w=-0.8117% 8w=-2.2776% 12w=-0.7413%
- 2014-11-04: 4w=3.0928% excess_4w=1.9915% 8w=2.2911% 12w=0.4349%
### RM<25 FM>75 (n_ep=28)
- 2022-04-12: 4w=-10.5122% excess_4w=-11.6135% 8w=-8.633% 12w=-12.3485%
- 2021-12-14: 4w=1.9909% excess_4w=0.8896% 8w=-2.8055% 12w=-9.2743%
- 2022-04-26: 4w=-5.5978% excess_4w=-6.6991% 8w=-9.0887% 12w=-5.1152%
- 2018-10-23: 4w=-3.6049% excess_4w=-4.7062% 8w=-9.9708% 12w=-3.933%
- 2015-12-08: 4w=-5.8393% excess_4w=-6.9406% 8w=-8.8942% 12w=-2.9962%
- 2015-05-19: 4w=-1.2872% excess_4w=-2.3885% 8w=-0.1664% 12w=-2.0885%
- 2014-11-04: 4w=3.0928% excess_4w=1.9915% 8w=2.2911% 12w=0.4349%
- 2022-01-25: 4w=-3.0059% excess_4w=-4.1072% 8w=2.2906% 12w=0.8541%
- 2015-04-21: 4w=1.4562% excess_4w=0.3549% 8w=0.1502% 12w=1.2874%
### RM<30 FM>70 (n_ep=32)
- 2022-04-12: 4w=-10.5122% excess_4w=-11.6135% 8w=-8.633% 12w=-12.3485%
- 2015-06-02: 4w=-2.2037% excess_4w=-3.305% 8w=-0.0488% 12w=-8.0153%
- 2021-12-07: 4w=0.2951% excess_4w=-0.8062% 8w=-4.466% 12w=-7.636%
- 2018-10-23: 4w=-3.6049% excess_4w=-4.7062% 8w=-9.9708% 12w=-3.933%
- 2012-05-01: 4w=-6.5798% excess_4w=-7.6811% 8w=-5.2617% 12w=-3.2579%
- 2015-12-08: 4w=-5.8393% excess_4w=-6.9406% 8w=-8.8942% 12w=-2.9962%
- 2015-04-14: 4w=0.1565% excess_4w=-0.9448% 8w=0.4466% 12w=-2.1247%
- 2015-05-12: 4w=0.2896% excess_4w=-0.8117% 8w=-2.2776% 12w=-0.7413%
- 2014-11-04: 4w=3.0928% excess_4w=1.9915% 8w=2.2911% 12w=0.4349%
### RM<30 FM>75 (n_ep=29)
- 2022-04-12: 4w=-10.5122% excess_4w=-11.6135% 8w=-8.633% 12w=-12.3485%
- 2021-12-07: 4w=0.2951% excess_4w=-0.8062% 8w=-4.466% 12w=-7.636%
- 2022-04-26: 4w=-5.5978% excess_4w=-6.6991% 8w=-9.0887% 12w=-5.1152%
- 2018-10-23: 4w=-3.6049% excess_4w=-4.7062% 8w=-9.9708% 12w=-3.933%
- 2015-12-08: 4w=-5.8393% excess_4w=-6.9406% 8w=-8.8942% 12w=-2.9962%
- 2015-05-19: 4w=-1.2872% excess_4w=-2.3885% 8w=-0.1664% 12w=-2.0885%
- 2014-11-04: 4w=3.0928% excess_4w=1.9915% 8w=2.2911% 12w=0.4349%
- 2022-01-25: 4w=-3.0059% excess_4w=-4.1072% 8w=2.2906% 12w=0.8541%
- 2015-04-21: 4w=1.4562% excess_4w=0.3549% 8w=0.1502% 12w=1.2874%

## FM percentile → SPX linear regression (continuous contrarian check)

| Horizon | n | R² | p-value | slope |
|---------|---|-----|---------|-------|
| 1w | 893 | 0.000369 | 0.566383 | -0.001411 |
| 2w | 893 | 0.000286 | 0.613968 | -0.001728 |
| 4w | 893 | 0.000254 | 0.634088 | 0.002199 |
| 8w | 893 | 0.002989 | 0.102525 | 0.010276 |

## PRIMARY robustness — 12-offset subsample stability (FM<7.5 focus)

Every 12th week × 12 offsets; see full tables in `cftc_robustness_subsample_*.md`.

### `FM_roll_pct<7.5 AND RM_roll_pct>45`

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
- Bootstrap pctile of observed mean excess: **56.06** (10000 draws, block≈12w)
### `FM_roll_pct<7.5 AND RM_roll_pct>40`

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
- Bootstrap pctile of observed mean excess: **50.83** (10000 draws, block≈12w)
### `FM_roll_pct<7.5 AND FM_net<0`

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
- Bootstrap pctile of observed mean excess: **54.37** (10000 draws, block≈12w)
### `FM_roll_pct<5 AND RM_roll_pct>45`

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
- Bootstrap pctile of observed mean excess: **52.73** (10000 draws, block≈12w)
### `FM_roll_pct<5 AND RM_roll_pct>40`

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
- Bootstrap pctile of observed mean excess: **35.86** (10000 draws, block≈12w)
### `FM_roll_pct<5 AND RM_roll_pct>50`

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
- Bootstrap pctile of observed mean excess: **39.02** (10000 draws, block≈12w)
### `FM_roll_pct<40 AND RM_roll_pct>50`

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
- Bootstrap pctile of observed mean excess: **62.53** (10000 draws, block≈12w)
### `FM_roll_pct<12.5 AND RM_roll_pct>50`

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
- Bootstrap pctile of observed mean excess: **50.37** (10000 draws, block≈12w)

## Why LIQUIDITY EXIT has been silent — it is the RM leg, not the FM units

The natural reading of four years of silence was that the FM unit seam pinned the FM percentile low, so a high-FM condition could never fire. Restating the units does not bring the pattern back. Split by leg, the cause is the **RM** side: asset managers have been persistently net long since 2023, so a 156-week rank of RM has not been near its floor.

| leg | % of weeks pre-2023-05-02 | % of weeks post | last fired | weeks since |
|-----|--------------------------:|----------------:|------------|------------:|
| `FM_pct>45` | 60.7 | 36.2 | 2026-08-25 | 0 |
| `FM_pct>70` | 36.8 | 12.6 | 2026-08-18 | 1 |
| `RM_pct<30` | 49.7 | 0.0 | 2023-03-28 | 178 |
| `RM_pct<15` | 28.1 | 0.0 | 2022-11-08 | 198 |

## SQUEEZE — pre/post 2023-05-02 stability (standing test, 12w)

The series no longer has a unit seam at this date, so this is a stability test, not a data check: a cell whose result lives entirely on one side of it has not been shown to work.

| condition | pre n_ep | pre mean_ex % | post n_ep | post mean_ex % | both sides | same sign | survives |
|-----------|---------:|--------------:|----------:|---------------:|:----------:|:---------:|:--------:|
| `FM_roll_pct<5 AND RM_roll_pct>40` | 3 | 2.2295 | 2 | -0.2832 | yes | NO | **NO** |
| `FM_roll_pct<5 AND RM_roll_pct>45` | 3 | 2.6892 | 2 | -0.2832 | yes | NO | **NO** |
| `FM_roll_pct<5 AND RM_roll_pct>50` | 2 | 3.9429 | 2 | -0.2832 | yes | NO | **NO** |
| `FM_roll_pct<40 AND RM_roll_pct>50` | 14 | -0.6765 | 14 | 1.3408 | yes | NO | **NO** |
| `FM_roll_pct<12.5 AND RM_roll_pct>50` | 5 | -1.5491 | 6 | 2.1314 | yes | NO | **NO** |
| `FM_roll_pct<7.5 AND RM_roll_pct>40` | 4 | -2.6536 | 3 | 1.7471 | yes | NO | **NO** |
| `FM_roll_pct<7.5 AND RM_roll_pct>45` | 4 | -2.3088 | 3 | 1.7471 | yes | NO | **NO** |
| `FM_roll_pct<7.5 AND RM_roll_pct>50` | 4 | -2.2304 | 3 | 1.7471 | yes | NO | **NO** |
| `FM_roll_pct<40 AND RM_roll_pct>55` | 13 | -1.0584 | 15 | 0.5942 | yes | NO | **NO** |
| `FM_roll_pct<45 AND RM_roll_pct>50` | 15 | 0.4427 | 15 | -0.3929 | yes | NO | **NO** |
| `FM_roll_pct<30 AND RM_roll_pct>45` | 20 | 0.5981 | 12 | -0.2283 | yes | NO | **NO** |
| `FM_roll_pct<30 AND RM_roll_pct>40` | 20 | 0.5291 | 12 | -0.2283 | yes | NO | **NO** |
| `FM_roll_pct<30 AND RM_roll_pct>60` | 16 | -0.1168 | 13 | -0.6458 | yes | yes | yes |
| `FM_roll_pct<30 AND RM_roll_pct>65` | 14 | -0.4169 | 13 | -0.5065 | yes | yes | yes |
| `FM_roll_pct<10 AND RM_roll_pct>60` | 2 | -7.3721 | 5 | 0.652 | yes | NO | **NO** |
| `FM_roll_pct<12.5 AND RM_roll_pct>45` | 7 | -1.8531 | 6 | 2.1314 | yes | NO | **NO** |

### SQUEEZE — cells that are not independent

These cells fire on exactly the same episodes. They corroborate nothing; they are one result printed several times.

- **2 cells, 2 shared episodes:** `FM_roll_pct<5 AND RM_roll_pct>60`, `FM_roll_pct<5 AND RM_roll_pct>65`

## LIQUIDITY EXIT — pre/post 2023-05-02 stability (standing test, 4w)

The series no longer has a unit seam at this date, so this is a stability test, not a data check: a cell whose result lives entirely on one side of it has not been shown to work.

| condition | pre n_ep | pre mean_ex % | post n_ep | post mean_ex % | both sides | same sign | survives |
|-----------|---------:|--------------:|----------:|---------------:|:----------:|:---------:|:--------:|
| `RM_roll_pct<15 AND FM_roll_pct>70` | 17 | -1.0104 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<20 AND FM_roll_pct>70` | 25 | -0.8118 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<25 AND FM_roll_pct>70` | 32 | -0.9968 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<30 AND FM_roll_pct>50` | 52 | -0.7521 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<30 AND FM_roll_pct>55` | 48 | -0.8919 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<30 AND FM_roll_pct>70` | 32 | -1.109 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<20 AND FM_roll_pct>65` | 29 | -0.3363 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<30 AND FM_roll_pct>45` | 48 | -0.9727 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<15 AND FM_roll_pct>65` | 21 | -0.316 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<20 AND FM_roll_pct>45` | 38 | -0.5892 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<15 AND FM_roll_pct>75` | 15 | -0.9676 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<40 AND FM_roll_pct>70` | 37 | -0.6555 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<35 AND FM_roll_pct>45` | 48 | -0.3566 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<35 AND FM_roll_pct>70` | 33 | -0.6897 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<40 AND FM_roll_pct>55` | 49 | -0.5706 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<25 AND FM_roll_pct>45` | 49 | -0.8936 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<40 AND FM_roll_pct>45` | 51 | -0.4559 | 0 | — | NO | NO | **NO** |
| `RM_roll_pct<15 AND FM_roll_pct>45` | 30 | -0.7838 | 0 | — | NO | NO | **NO** |

## Sign-off status

- Rohit Aug 4: **do not sign off** prior grid; this re-run uses episode collapse,
  mean−median gap, excess-over-market (per-episode vs par benchmark), and extended FM axis.
- **PAR row** = every week unconditional; conditioned cells rank vs excess_hit not raw win %.
- **Do not wire into SSI composite** until thresholds confirmed after review.
- Display flags only (panel + Overwatch), no sizing.

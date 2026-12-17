# Combo D (FOMO Top) and Combo G (Hidden Stress): thresholds re-tested (Rohit 29 Oct)

Study date 2026-11-04. All numbers come from `combos_dg_study.py`, `build_tables.py` and `g_fire_tables.py` in this folder. The DB was opened read-only and the inputs are frozen in `inputs_snapshot.csv`, because the dev API rewrote the CFTC rows while the study was running (19:20 UTC). Everything was checked every trading day at the close. Fires within 4 weeks of each other count as one episode, dated at the first fire (the same rule as `engine/episodes.py`). The test design was fixed in `prereg.json` before any cell was scored.

**How to read the numbers.** SPX goes up most of the time, so a bearish signal only counts if it beats the normal down-rate:

| Sample | SPX down after 1W | 2W | 1M | 3M | mean 1M | a >=5% dip within 3M |
|---|---|---|---|---|---|---|
| 2007-01 on (used for G) | 41.0% | 37.8% | 34.4% | 28.2% | +0.83% | 34.4% |
| 2009-06 on (used for D; the CFTC percentile starts here) | 39.8% | 36.3% | 32.1% | 24.2% | +1.12% | 29.8% |

**Named stress events** (SPX peak, snapped to the highest close within 3 weeks of the date given): Feb 2007, Jul 2007, Oct 2007, May 2008, Apr 2010, Jul 2011, Apr 2012, Sep 2014, Jul 2015 (Aug 2015), Nov 2015 (Jan 2016), Jan 2018 (Volmageddon), Sep 2018, Jul 2019, Feb 2020 (COVID), Sep 2020, Jan 2022, Jul 2023, Jul 2024 (yen carry), Feb 2025 (tariffs). An event counts as **caught** when any fire day falls between 42 days before the peak and 14 days after it. Since a rule that fires often will "catch" events just by luck, each rule is also compared with a chance figure: the same fire pattern shifted to 300 random dates. A low p-value means the rule caught more events than luck would explain.

---

## 1. "5f ... Keeping 1.0, details attached -- AWAITING DETAILS"

Here are the fire details. Other legs held as now: HY OAS 4-week widening >= +30bps and VIX <= 20.

**VXTS < 0.95: 1 episode ever.** It covers 3 days, 5-14 Mar 2007, none of them a Friday, which is why the earlier Friday-only table showed zero.

| first fire | last fire | days | VXTS | HY 4w bps | HY OAS % | VIX | SPX 2W | 1M | 3M | 6M | max DD in 3M |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2007-03-05 | 2007-03-14 | 3 | 0.884 | +32 | 2.99 | 19.63 | +2.03 | +4.63 | +12.01 | +7.27 | +0.28 |

**VXTS < 1.00 (current rule): 22 fire days in 10 episodes, 0.5 per year.** Only 3 of the 22 days were Fridays: 16 Mar 2007, 1 Aug 2014 and 31 Jan 2020. Those are the three fires reported before.

| first fire | last fire | days | VXTS | HY 4w bps | HY OAS % | VIX | SPX 2W | 1M | 3M | 6M | max DD in 3M |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2007-03-05 | 2007-03-16 | 4 | 0.884 | +32 | 2.99 | 19.63 | +2.03 | +4.63 | +12.01 | +7.27 | +0.28 |
| 2007-06-25 | 2007-07-25 | 5 | 0.990 | +35 | 2.80 | 16.65 | +0.83 | +1.36 | +1.33 | -0.89 | -6.08 |
| 2014-02-04 | 2014-02-05 | 2 | 0.998 | +39 | 4.31 | 19.11 | +4.19 | +6.94 | +6.41 | +9.40 | -0.20 |
| 2014-07-31 | 2014-08-01 | 2 | 0.966 | +60 | 4.04 | 16.95 | +1.27 | +3.77 | +2.67 | +3.33 | -3.53 |
| 2014-10-09 | 2014-10-09 | 1 | 0.964 | +47 | 4.52 | 18.76 | +1.17 | +5.38 | +6.05 | +8.52 | -3.41 |
| 2015-06-29 | 2015-07-09 | 3 | 0.993 | +39 | 4.91 | 18.85 | +2.49 | +2.48 | -8.55 | -0.06 | -9.24 |
| 2015-08-20 | 2015-08-20 | 1 | 0.984 | +54 | 5.75 | 19.14 | -4.16 | -3.38 | +2.35 | -4.43 | -8.26 |
| 2016-11-02 | 2016-11-02 | 1 | 0.993 | +37 | 5.15 | 19.32 | +3.77 | +4.48 | +9.51 | +14.36 | -0.61 |
| 2019-06-03 | 2019-06-03 | 1 | 0.995 | +88 | 4.70 | 18.86 | +5.29 | +8.33 | +6.63 | +14.45 | +2.14 |
| 2020-01-27 | 2020-01-31 | 2 | 0.996 | +43 | 4.03 | 18.23 | +3.34 | -3.92 | -11.26 | -0.13 | -31.02 |

For context:
- **VXTS < 1.05:** 78 fire days in 22 episodes. SPX was down 1M later after only 4 of 21.
- **VXTS < 1.10:** 197 fire days in 29 episodes. SPX was down 1M later after 10 of 28.

Every row for both cuts is in `g_fire_tables.md`.

**In plain English:** the current G caught Feb 2007, Jul 2007, Aug 2015 and COVID. But on average SPX did *better* than normal afterwards: +3.0% over 1M against +0.8% normally, and down after only 2 of 10 fires (normally 34%). The one big success is late Jan 2020. In most other cases a 4-week HY jump with VIX still under 20 marked the *end* of a small scare, not the start of a bigger one. So I am not happy keeping it as it is. Section 4 has the replacement.

## 2. "shouldn't it be 1.12 vs below 1.1? I thought triggers were 1.1 and 0.9 here on either side? have you tested everything and were you happy with those threshold choices?"

There are two separate sets of VXTS numbers, and they do different jobs:

- **The VXTS card's own RARE/EXTREME gates.** RARE is >= 1.10 (steep contango) or <= 0.95 (inverted); EXTREME is >= 1.20 or <= 0.85. They only set the colour of the VXTS card. There is no 0.90 gate in CONFIG; the nearest are 0.95 (RARE) and 0.85 (EXTREME).
- **The combo legs.** D uses the contango side: your original 1.10, dev config 1.18. G uses "curve flat or inverted", < 1.0, which means front-month VIX is at or above 3-month VIX.

**Why G cannot use 0.9 (or 0.95).** G is meant to catch stress while VIX is still calm (<= 20). A deeply inverted curve almost never happens with VIX that low, because the inversion is itself a VIX spike. Trading days since 2007 where VXTS was below each cut while VIX was <= 20:

| VXTS below | days with VIX <= 20 | all days below the cut |
|---|---|---|
| 0.85 | 0 | 54 |
| 0.90 | 2 | 112 |
| 0.95 | 8 | 218 |
| 1.00 | 59 | 547 |
| 1.05 | 292 | 1249 |

So a 0.9 trigger with VIX <= 20 can essentially never fire: deep inversion is visible stress, not hidden stress. Moving the G leg up to 1.10 or 1.12 would let it fire in normal contango, which is not stress either.

**Tested everything?** Before this study, no. The 1.0 choice rested on 3 Friday fires. It has now been tested every day across 0.95 to 1.10 (table in section 4). The evidence points to a **slightly flatter cut, < 1.05, paired with a slower HY measure**, not to 0.9.

## 3. "IS THERE A SUPERIOR VERSION OF THIS RULE ... Combo D (FOMO Top): VXTS >= 1.10, CFTC >= 85th percentile and VIX <= 18 must all be true"

**Grid (pre-registered, 1,344 cells, all in `D_grid_all_cells.csv`):**
- VXTS >= 1.05 / 1.08 / 1.10 / 1.12 / 1.15 / 1.18 / 1.20
- CFTC >= 80 / 85 / 90 / 95, using either (a) the stored rolling-3y percentile or (b) fast-money net / open interest, rolling-3y percentile
- VIX <= 13 to 18
- 2 of 3 or 3 of 3
- with or without "SPX within 2% of its 52-week high"

**Finding on the CFTC measure:** the stored percentile is already almost the same as net/OI (identical on 98% of days, correlation 0.997), so both choices give the same answers.

| rule | episodes | per yr | days firing | SPX down 1W | 2W | 1M | 3M | mean 1M (vs normal) | >=5% dip in 3M | named events caught vs chance | Rohit rules a b c e |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Your original** (3 of 3: 1.10 / 85 / 18) | 10 | 0.57 | 8.1% | 30% | 40% | 30% | 20% | +1.27 (+0.15) | 20% | 3 vs 3.6 (p=0.78) | P F F F |
| Dev config (2 of 3: 1.18 / 95 / 13) | 23 | 1.32 | 10.9% | 48% | 30% | 52% | 30% | -0.08 (-1.20) | 30% | 9 vs 5.6 (p=0.02) | P F P P |
| **Recommended D** (2 of 3: 1.18 / 95 / **15**, **and SPX within 2% of 52w high**) | 27 | 1.55 | 15.5% | 37% | 30% | **56%** | 31% | +0.15 (**-0.97**) | 27% | **12 of 15 vs 7.8 (p<0.01)** | P F P P |
| D-confirmed (3 of 3: 1.10 / **95** / 18, your original with CFTC 95) | 11 | 0.63 | 2.4% | 27% | **64%** | **64%** | 27% | -1.55 (**-2.67**) | 36% | 1 vs 2.0 (p=0.9) | **P P P P** |

Rule d (neighbouring cut-offs agree within 20pp) passes for both recommendations: the largest neighbour gap is 7.5pp for D and 13.6pp for D-confirmed. Rules: a = at least 8 episodes; b = excess-hit >= 70% with mean and median no worse than normal; c = right sign in 2007-16 and 2017-26; e = right sign at 1M and the graded horizon. Graded horizon = 1M.

**In plain English:**
- **Your original rule does not work as a top signal.** After it fires, SPX rose more than normal: only 30% down after 1M. With CFTC at 85, "crowded + calm" is mostly just a strong bull market.
- **The superior version that catches events is the recommended D.**
  - Steep contango (VXTS >= 1.18) and low VIX (<= 15) while SPX is at its highs, which is literally a FOMO top.
  - It was active ahead of 12 of the 15 named events since 2009: Apr 2012, Sep 2014, Aug 2015, Dec 2015, Feb 2018 Volmageddon, Q4 2018, Aug 2019, COVID, Jan 2022, Aug 2023, Jul 2024 and Feb 2025. It missed Apr 2010, Jul 2011 and Sep 2020.
  - SPX is down 1M later 56% of the time, against 32% normally.
  - It works in both halves: the 1M mean beats normal by -1.09 in 2009-16 and -0.84 in 2017-26.
  - The VIX cut moving 13 to 15 is what adds Apr 2012, Dec 2015 and Feb 2025. VIX <= 15 is still below its median: 18.4 since 1990, 16.9 since mid-2009. The "at highs" filter removes the fires that come after a drop has already started.
- **Three honest caveats on the recommended D:**
  1. The CFTC leg decides very little: it is true on only 12% of fire days. In practice this is a "complacency at the highs" rule.
  2. It is on 15% of all days. It had one 21-month episode (Apr 2016 to Jan 2018) that ran right into Volmageddon.
  3. It predicts a soft next month (2W is about normal, 1M and 3M below normal). It does not predict a larger crash: the chance of a >=5% dip is no higher than normal.
- **D-confirmed passes every one of your rules a-e** and has the strongest return edge (64% down at 2W and 1M). But it fires on the *second leg* of a sell-off (Dec 2015, Mar 2018, Dec 2021, Mar 2025), not ahead of the named tops. It has only 11 episodes, so it is **flag only**. The suggestion is to show it as an escalation tier on top of D.

## 4. Same question for Combo G (Hidden Stress): "VXTS < 1.0, HY widening by more than +30bps over 4 weeks, and VIX < 20"

**Grid (pre-registered, 264 cells, all in `G_grid_all_cells.csv`):**
- VXTS < 0.95 / 0.97 / 1.00 / 1.02 / 1.05 / 1.10
- HY 4-week widening of +20 to +50bps, or 13-week widening of +40 to +100bps
- VIX <= 18 / 20 / 22 / 25
- plus a family that swaps the VXTS leg for a VIX 1-day jump of >= 15-30% within the last 5 sessions

| rule | episodes | per yr | days firing | SPX down 2W | 1M | 3M | mean 1M (vs normal) | **>=5% dip in 3M** | named events caught vs chance | rules a b c e |
|---|---|---|---|---|---|---|---|---|---|---|
| Current G (<1.00, HY 4w +30, VIX 20) | 10 | 0.50 | 0.4% | 10% | 20% | 20% | +3.01 (+2.17) | 40% | 4 vs 1.7 (p=0.07) | P F F F |
| **Recommended G** (VXTS **< 1.05**, HY **13-week** widening **>= +40bps**, VIX <= 20) | 14 | 0.71 | 1.1% | 38% | 38% | 23% | -0.17 (**-1.00**) | **62%** | **6 vs 2.4 (p=0.047)** | P F P P |
| Minimal-change alternative (< 1.05, HY 4w >= +50, VIX 20) | 12 | 0.60 | 0.7% | 33% | 25% | 25% | +0.67 (-0.16) | 58% | 5 vs 1.9 (p=0.02) | P F P P |
| Stronger, fewer (< 1.05, HY 13w >= +75, VIX 22) | 10 | 0.50 | 1.5% | 40% | 40% | 50% | -1.15 (-1.98) | 80% | 5 vs 2.1 (p=0.04) | P F P P |

**The VXTS cut on its own.** Columns are the VXTS cut; cells are the share of episodes followed by a >=5% dip within 3M, with HY 13w >= +40bps:

| VIX max | 0.95 | 0.97 | 1.00 | 1.02 | **1.05** | 1.10 |
|---|---|---|---|---|---|---|
| 20 | (0 ep) | 0% (1 ep) | 50% (6) | 56% (9) | **62% (14)** | 44% (17) |
| 22 | 50% (2) | 50% (2) | 50% (12) | 55% (12) | 63% (17) | 53% (16) |

The plateau sits at 1.02-1.05. Below 1.0 there are too few fires to say anything, and at 1.10 the edge fades.

**Recommended G episodes** (first fire; SPX 1M / max dip in 3M):
- Jul 2007: -4.3 / -7.4
- Sep 2007, before the Oct 2007 top: +0.1 / -7.3
- Jun 2011: +3.6 / -12.0
- Aug 2014: +4.0 / -3.3
- Sep 2014: +0.5 / -5.6
- Dec 2014: +0.1 / -2.6
- Jul 2015: +1.8 / -8.8
- Aug 2015: -3.4 / -8.3
- Nov 2018: -6.7 / -13.9
- Jan 2019: +4.8 / -0.1
- May 2019: +5.1 / -1.4
- Aug 2019: -0.9 / -3.1
- Mar 2025: -6.9 / -12.2
- **2 Nov 2026 (live)**: VXTS 1.046, VIX 19.96, HY +59bps over 13 weeks. Not matured.

**In plain English:**
- "Hidden stress" means credit has been getting worse for a while and the vol curve has gone flat, while VIX still looks calm. A 4-week HY jump is too noisy for that: it often fires right at the end of a small wobble. A 13-week widening of +40bps is a steadier sign that credit is deteriorating.
- With the curve flat (< 1.05, not necessarily inverted), the recommended G fires 0.7 times a year. A >=5% dip followed within 3 months 62% of the time, against 34% normally. It was right-signed in both halves.
- It caught Jul 2007, Oct 2007, Jul 2011, Sep 2014, Aug 2015 and Aug 2019. It does **not** catch COVID: in late Jan 2020 the 13-week HY change was too small. The current rule only caught COVID through a 4-week jump.
- G is a **dip warning, not a direction call**. The 3M close is not reliably lower (23% down against 28% normally). With 14 episodes it passes rule a, but it fails b (excess-hit is well below 70%).
- **Label: provisional / flag only** until more episodes mature.

**Selection note (disclosed).** The pre-registered G ranking (`prereg.json`) required only the sensitivity band, at least 5 episodes and a negative 1M mean. Its top cell was VXTS < 1.05 / HY 13w +50 / VIX 25, which fails rule c (wrong sign in 2017-26). I then applied the same rules c and d that D uses. The recommended cell is the top of that filtered list. The next two cells (VIX 22; VXTS 1.10 / VIX 22) tell the same story.

## Summary for Rohit

| Combo | Now | Recommended | Status |
|---|---|---|---|
| D | dev 2 of 3: VXTS >= 1.18 / CFTC >= 95 / VIX <= 13 | 2 of 3: VXTS >= 1.18 / CFTC >= 95 / **VIX <= 15**, **plus SPX within 2% of its 52-week high** | Passes a, c, d, e (fails b). 27 episodes. Caught 12 of 15 named events (chance 7.8). 1M down 56% vs 32% normally. Use as a 1M "soft month ahead" warning, not a crash call. |
| D-confirmed | none | 3 of 3: VXTS >= 1.10 / CFTC >= 95 / VIX <= 18 (your rule with CFTC at 95) | Passes a-e, but 11 episodes and fires on second legs. Flag only. |
| G | VXTS < 1.0 / HY 4w >= +30 / VIX <= 20 | **VXTS < 1.05 / HY 13w >= +40bps / VIX <= 20**, 3 of 3 | 14 episodes. >=5% dip in 3M 62% vs 34% normally. Provisional, flag only. Currently live (2 Nov 2026). |

Nothing in CONFIG or the detector has been changed. These are proposals.

## Files

| file | what |
|---|---|
| `combos_dg_study.py` | full grid, baselines, events, chance test, rules a-e, neighbour check |
| `build_tables.py` | current vs recommended rules with every episode; writes `tables.md`, `recommended_rules.json` |
| `g_fire_tables.py` | G fire details at < 0.95 / 1.00 / 1.05 / 1.10; writes `g_fire_tables.md` |
| `prereg.json` | grid and selection rules fixed before scoring |
| `results.json` | baselines, events, top-25 D and G cells, G fire details |
| `D_grid_all_cells.csv`, `G_grid_all_cells.csv` | every cell |
| `inputs_snapshot.csv` | frozen daily inputs (VIX, VXTS, HY and its changes, CFTC both measures, SPX forward returns) |

Caveats:
- CFTC starts 2009-06, so D cannot be tested on 2007-08.
- HY is ICE BofA OAS, read from the stored series.
- Episodes use a 4-week gap.
- Returns are close-to-close SPX price returns, without dividends.
- "Chance" shifts the real fire pattern in time, so how clustered the fires are is kept.

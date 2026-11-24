# Rohit 29 Oct: Combo C two-leg replay, CPI print table, base rates, low-n fact patterns

Run date 2026-11-04. Research artefact only: no engine, CONFIG or DB change. `runic.db` was opened read-only.

| What | Where |
|---|---|
| Fetch script (FRED spot WTI, Yahoo CL=F, ^GSPC, FRED CPIAUCSL with ALFRED first-release dates, FRED NFCI) | `fetch_data.py` → `data/*.csv` |
| Analysis (all four tasks) | `run_analysis.py` → `out/results.json` + `out/t*.csv` |
| Markdown tables | `make_tables.py` → `out/tables_*.md` (built into this README by `build_readme.py`) |

Rerun: `.venv/bin/python <dir>/fetch_data.py && .venv/bin/python <dir>/run_analysis.py && .venv/bin/python <dir>/make_tables.py && .venv/bin/python <dir>/build_readme.py`

**Conventions used in all tables.** Fridays are the SPX `W-FRI` weekly close (the same grid as `hit_rates.spx_base_rate`). Forward returns are 4 / 13 / 26 weekly closes later (1M / 3M / 6M). Episodes use the shared 4-week rule (`engine/episodes.collapse`, gap ≤ 4 weeks + 10 days), dated at the first fire. A "base" is the share of all Fridays in the stated sample on which SPX moved that way over the same horizon. `p` is a one-sided binomial tail: the chance of a result at least this lopsided if the episode hit rate were really the base. Below 8 episodes a result is labelled **fact pattern, not validated** (Rohit 15 Oct 3a).

---

## 1. Combo C two-leg replay from Dec 2002

> Rohit 29 Oct: "THE WTI AND WALCL LEGS DONT NEED CONSENSUS. SUGGEST RUN THE 2 LEG REPLAY FROM DEC 2002 NOW, LIST THE CANDIDATES DATES AND APPLY THE CPI LEG ONCE THE BBG DATA ARRIVES"
>
> Rohit 29 Oct on WTI: "SHIFT TO FRED SPOT ASSUMING IT IS RELIABLE AND STABLE"

**Label: 2 of 3 legs, CPI leg pending Bloomberg consensus.**

**Rule** (CONFIG `named_combos.C`, `combo_detector.py` lines 305-318, `combo_legs.py` C block). On each Friday close: WTI 28-calendar-day change ≥ +10% (same `calendar_pct_change(…, 28)` the engine uses), AND WALCL 4-week change < +0.8%. Flat (within ±0.8%) passes and shrinking passes (Rohit 17 Sep), so the test is simply "below +0.8%". The CPI-surprise ≥ +0.2pp leg is not applied.

**Sample.** FRED WALCL starts 18 Dec 2002, so the first Friday with a 4-week WALCL change is **31 Jan 2003**. That leaves 1,240 evaluable Fridays, 31 Jan 2003 to 30 Oct 2026.

**Spot vs CL=F.** The replay uses FRED spot DCOILWTICO. CL=F is shown next to it for comparison.

| | FRED spot (used) | Yahoo CL=F |
|---|---|---|
| Candidate Fridays | **133** | 131 |
| Episodes (4-week rule) | **56** | 59 |
| Fridays that fire on one and not the other | 12 spot-only, 10 CL=F-only | |
| 4-week change, spot minus CL=F | median abs gap 0.24pp, 95th pct 3.7pp, corr 0.985 | |

The two feeds mostly agree. They split around the gate on front-month roll weeks: 2003-05-23 is CL=F +11.0% vs spot +5.7%, and 2019-07-05 is spot +10.7% vs CL=F +6.5%. The 2020-04-20 negative print (−$36.98) in spot never lands in a Friday 28-day window. Spot looks usable as Rohit decided.

**Headline (spot, episodes dated at first fire):**

| Horizon | n matured | SPX down | Hit (down) | Median SPX | Base down (all 1,240 evaluable Fridays) | p |
|---|---|---|---|---|---|---|
| 1M | 56 | 23 | 41.1% | +1.0% | 35.2% | 0.21 |
| 3M | 56 | 15 | **26.8%** | +3.5% | **27.9%** | 0.62 |
| 6M | 54 | 14 | **25.9%** | +5.6% | **24.0%** | 0.42 |

On CL=F the result is the same: 3M down 25.4%, 6M 28.1%, on 59 episodes. The fire-window base (first to last fire) is within 0.2pp of the all-Fridays base.

**What it says.** With only two legs, C has no bearish edge. SPX was down after 26.8% of episodes at 3M against a 27.9% base. The reason is that the WALCL leg passes most weeks: about 70% of Fridays in 2003-07, 100% in 2015-18 and 90-100% in 2022-26 (outside QE, the Fed's balance sheet rarely grows 0.8% in a month). So two-leg C is close to "WTI up 10% in a month", which on its own does not predict SPX. Any edge would have to come from the CPI leg.

**Crude look at the CPI leg. This is a proxy, not the rule.** I flagged episodes where the CPI print just before or just after the entry Friday had an *actual* m/m ≥ 0.4%. That is roughly a +0.2pp surprise on a typical 0.2% consensus. Actuals are current-vintage FRED CPIAUCSL. Consensus is missing, so this is not the leg.

| Subset | n (3M) | SPX down 3M | median 3M | n (6M) | SPX down 6M | median 6M |
|---|---|---|---|---|---|---|
| Hot actual (≥0.4) | 21 | 8 (38%) | +1.8% | 20 | 8 (40%) | +2.0% |
| Not hot actual | 35 | 7 (20%) | +4.1% | 34 | 6 (18%) | +7.6% |

This suggests the CPI leg is where C's signal would come from. Mid-2008 and the three 2022 episodes all sit in the hot subset. It is not evidence about the +0.2pp *surprise* rule. Apply that once the Bloomberg consensus arrives.

**Stored C rows in `combo_fires`, for context.** The three hand-seeded `documented_analog` rows (2008-06-16, 2022-06-09, 2025-04-14) are not detector fires and are excluded by `episodes.py`. There are also live ACTIVE rows on 2026-03-20 and 2026-03-27, each stored twice, which is a duplicate worth cleaning up. Our replay has 2026-01-30 → 2026-04-03 as one two-leg episode, which covers those dates.

Files: `out/t1_combo_c_2leg_candidate_fridays.csv` has all 143 Fridays that fire on spot or CL=F, with WTI spot 4w, CL=F 4w and WALCL 4w. It also has the previous and next CPI release date, reference month and actual m/m, `cpi_consensus = MISSING (Bloomberg pending)`, and SPX 1M/3M/6M. `out/t1_combo_c_2leg_episodes_spot.csv` and `_clf.csv` hold the episodes. The full episode table is in Appendix A.

**To apply the CPI leg later:** join the Bloomberg consensus to `cpi_prev_release` (the governing print on the Friday), keep rows where actual − consensus ≥ +0.2pp, re-collapse, and compare against the same 1,240-Friday base.

---

## 2. The 7 CPI prints behind the withheld cancel probability

> Rohit: "lets look at the table of episodes"
>
> Rohit: "MENTION THE SOURCE AS ALWAYS AND NOTE WHERE/WHEN IT IS CHANGING"

**Code.** The code is `src/macro_intelligence/engine/combo_cancel_probability.py::cpi_not_hot_given_wti`. It reads `pending_releases` rows with `release_type='CPI'` that have both an actual and a consensus. For each row it takes WTI CL=F's change from the last close on or before the release date to the close 28 days earlier, and keeps the prints with that change < +5%. "Not hot" means actual ≤ consensus. The rate is withheld below `MIN_PAIRED_CPI_PRINTS = 30`. Recomputed today: **11 paired prints, 7 with WTI < +5%, 4 of the 7 not hot (57%)**. This matches the "only 7 clean prints" we told Rohit.

{{T2}}

**Problems found in the 7.** They are another reason, beyond n, not to publish a rate.
- 2024-01-10 and 2024-01-11 are **the same print** (Dec-2023 CPI, which BLS released on 11 Jan 2024). One row is m/m (0.2 vs 0.3) and the other is **year-on-year** (3.4 vs 3.1). The y/y row is not comparable with the m/m rows.
- 2024-02-10 is not a release date. Jan-2024 CPI came out on 13 Feb 2024. The stored 0.4 actual matches **Feb**-2024 m/m (0.41), not January (0.31). This row is outside the 7 anyway.
- 2026-05-20 (`csv` / `bls_manual`) is a second row for the Apr-2026 print released on 12 May. Its consensus is 0.3, while the TE row for the same print has 0.6. It is outside the 7.
- So the 7 contain at most **6 distinct prints**, and only **5 clean m/m prints from Trading Economics**: 2026-04-10, 06-10, 07-14, 08-12 and 10-14. 3 of those 5 were not hot.
- On FRED spot WTI the 2026-08-12 print is +5.25%, above the gate, so the set falls to 6.
- The TE actuals for 2026 all match FRED CPIAUCSL m/m to one decimal (0.87→0.9, 0.64→0.6, 0.47→0.5, −0.42→−0.4, 0.07→0.1, 0.40→0.4, 0.65→0.6).

**CPI consensus source by period:**

| Period | Consensus source | Notes |
|---|---|---|
| Dec 2002 – Dec 2023 | **none** | This is the gap the Bloomberg pull fills |
| Jan–Feb 2024 | **manual** (3 rows, entered 2026-06-05 and 2026-07-09) | Misdated and mixed m/m with y/y, as above. Not usable as is |
| Mar 2024 – Mar 2026 | **none** | |
| Apr 2026 (10 Apr release) onward | **Trading Economics** (`tradingeconomics.com`, live calendar scrape in `investing_cpi_consensus.py`; Investing.com blocks the server) | 7 releases so far, plus the 10 Nov consensus of 0.2 |
| 2026-05-20 | `csv` (`macro_intelligence/data/cpi_consensus.csv`, `bls_manual`) | Duplicate row, as above |
| **Change in the source tag on 2026-10-14** | The tag now reads `BLS`. When I first read the table during this run it read `tradingeconomics.com` | The BLS actuals pull (`bls_pull._attach_cpi_actual`) overwrites `source` when it fills the actual. The tag therefore records whoever wrote last, not where the consensus came from. Suggested fix: separate `actual_source` and `consensus_source` columns |
| Planned | **Bloomberg** (Rohit) | Backfill Dec 2002 → Mar 2026. From then on the source changes from TE to BBG for history, and probably for live too. That change should be stamped per row |

---

## 3. Base rates

### 3a. Combo A FEARFUL, "SPX down at 6M only 45.8% vs 25.0% base"

> Rohit: "explain precisely how 25% base was calculated? eg chance of a short trade in general succeeding on the spx? in any given year? starting any given month? any nuance here? what do YOU suggest should be the base? Do you think we have it right at the moment?"

**How the 25.0% is calculated.** The code is `engine/combo_a_split.py::_side_stats` → `engine/hit_rates.py::spx_base_rate`.
1. Take SPX daily closes (Yahoo ^GSPC) and resample to Friday closes (`W-FRI`).
2. For **every Friday** from the FEARFUL side's **first fire (15 Feb 2008)** to its **last fire (29 Nov 2024)**, compute SPX 26 Fridays later over SPX that Friday.
3. Base = the share of those Fridays where the 6-month return is negative. That is **219 of 877 Fridays = 24.97%**, with an average move of +5.16%.

In plain words: **if you shorted SPX on any Friday between Feb 2008 and Nov 2024 and held for 6 months, you would have made money 25% of the time.** It is a "short trade on a random Friday" base. It is not per year and not per month start.

**Nuances:**
- **The windows overlap.** The 877 Fridays are not 877 independent trades. Consecutive Fridays share 25 of their 26 weeks, so there are only about 34 non-overlapping 6-month blocks. Averaged over all 26 ways to cut the blocks, non-overlapping blocks give the same 25.0%, with a range of 18% to 32% depending on the starting week.
- **The sample ends are set by the fires.** The window starts and ends where FEARFUL happened to fire. That is a mild look-ahead. A neutral sample is every Friday on which A *could* fire.
- **The horizon does not match exactly.** The *hit* side uses the stored `forward_returns.spx_6m`, which is **126 NYSE trading days**. The *base* uses **26 Friday closes**. On the same window the trading-day base is 24.5% instead of 25.0%, a small difference, but the two sides should use the same measure.
- **The 45.8% is from the superseded episode rule.** It is 11 of 24 episodes under the old gap of ≤ 10 days. Under the shared 4-week rule now in `combo_a_split.json` it is **14 episodes, 5 down = 35.7%**. On the weekly 26-Friday measure it is 4 of 14 (28.6%). The old 24 episodes were also crowded into 2008-09 (12 of 24).
- **The base swings with the regime.** On rolling 5-year windows since 1990, the 6M-down share runs from **5% to 53%**: median 24%, 10th-90th percentile 13% to 49%. One number hides a lot.

**Alternatives computed** (6M SPX-down share):

| Base definition | Sample | n | Base |
|---|---|---|---|
| **Current**: Fridays in FEARFUL fire window, 26 Fridays | 2008-02-15 → 2024-11-29 | 877 | **25.0%** |
| Same window, 126 trading days (matches hit side) | 2008-02 → 2024-11 | 4,227 days | 24.5% |
| All matured Fridays since A replay start (first A row 2007-02-02) | 2007-02-02 → 2026-05-08 | 1,006 | **26.4%** |
| All matured Fridays since 2003 (WALCL start) | 2003-01-31 → 2026-05-08 | 1,215 | 24.0% |
| All matured Fridays since 1990 | 1990-01-05 → 2026-05-08 | 1,897 | 25.9% |
| Daily, 126 trading days, since replay start | 2007-02 → | 4,845 days | 26.0% |
| First trading day of each month, 6M, fire window | 2008-02 → 2024-11 | 201 | 24.4% |
| First trading day of each month, 6M, since 1990 | | 437 | 25.4% |
| Calendar year down ("any given year") | 1990–2025 | 36 years | 27.8% |
| Non-overlapping 26w blocks in fire window (mean of 26 phases) | | 34 blocks | 25.0% (18–32%) |
| Rolling 5y windows since 1990 | | | median 24.2% (p10 12.7%, p90 48.9%) |
| Rolling 5y windows ending inside fire window | | | median 25.4% (12.7–48.9%) |

**Significance of FEARFUL** (one-sided binomial, P(≥k down | base)):

| Episode rule | k / n (stored 126-td) | vs 20% | vs 25% | vs 30% |
|---|---|---|---|---|
| Old ≤10-day gap (the quoted 45.8%) | 11 / 24 | 0.004 | 0.021 | 0.074 |
| Current 4-week rule | 5 / 14 (35.7%) | 0.13 | 0.26 | 0.42 |

**My suggestion:**
1. **Base level.** About 25% is right whichever way it is measured: Friday, daily, month start, since 1990, since 2003, or since 2007. Every definition lands between 24% and 26.4%. The level is not what is wrong.
2. **Change the definition** to: *all Fridays on which the combo was evaluable, from the first replay date to the last Friday with a matured return, using the same horizon measure as the hit side (126 trading days).* For A FEARFUL that gives **about 26%** instead of 25.0%. This removes the dependence on fire dates and the 26-Friday vs 126-day mismatch. It needs a code change in `combo_fire_window` / `spx_base_rate`, which is not made here.
3. **Report a significance figure with it** (binomial p, or the rolling-5y range), so that 35.7% vs 26% on 14 episodes reads as "not distinguishable from base" (p ≈ 0.26 to 0.35).
4. **Are we right at the moment?** The base is fine. **The 45.8% headline is not.** It comes from the superseded 1-week episode rule. On the current 4-week rule FEARFUL is 35.7% on 14 episodes, which is a weak, unvalidated bearish tilt. It should not be quoted as an edge.

### 3b. MR-033: 29.4% over 1,893 Fridays, "whose 3-month window had closed"

> Rohit: "what does 'whose 3-month window had closed' mean? How do we know if a 3m window has closed on any given friday?"

**Plain meaning.** For each Friday we compare SPX that day with SPX 63 trading days (about 3 months) later. A Friday is counted only if that later day had **already happened** when the script ran, because only then is its 3-month-later price known. Recent Fridays whose 63rd trading day was still in the future had no answer yet, so they were left out instead of being guessed.

**How we know for a given Friday.** Count 63 NYSE sessions forward from it. If that session's date is on or before the last SPX close in the data, the window has closed. The 29.4% came from `scripts/f4_v2_steepening_driver_split.py::unconditional_down_rate`, run on 16 Jul 2026 with SPX data through 15/16 Jul:
- Friday **10 Apr 2026** → 63rd session **13 Jul 2026**, already in the data → **included** (last one).
- Friday **17 Apr 2026** → 63rd session **20 Jul 2026**, still in the future → **excluded**, along with every later Friday.

**Verified by recomputing** (`results.json → task3.mr033`): **1,893 Fridays, 5 Jan 1990 → 10 Apr 2026; SPX lower 63 trading days later on 29.42%; average move +2.41%.** This matches exactly.

The live nightly uses a slightly different version (`hit_rates.spx_base_rate`): "3 months" there means 13 Friday closes later, not 63 trading days. That version gives 29.85% down on the same 1,893 Fridays. Today it runs on 1,910 Fridays to 7 Aug 2026 with 70.4% up, i.e. 29.6% down. The two definitions differ by less than half a point, but they should be unified, as in 3a point 2.

---

## 4. Low-n fact patterns at the EXTREME tier

> Rohit: "did you even if less than 8 figure out suitable thresholds… where we have a fact pattern even if say 3 episodes which show extreme threshold based expected fwd S&P performance"

**Method.**
- Every Friday row in `daily_readings` is re-tiered with the live engine function `percentiles.evaluate_variable_tier` and the current CONFIG gates (listed below). The stored `signal_tier` column predates several gate fixes: it matches for only 202 of 1,922 CURVE Fridays and 775 of 1,524 HY Fridays.
- EXTREME Fridays are split by side and collapsed into episodes (4-week rule). SPX 1M/3M/6M is measured from the first fire.
- The base is all Fridays from that variable's data start.
- **NFCI**: CONFIG asks for a full-history percentile from 1973, but runic.db only holds NFCI from 1990. That made stored early-1990s percentiles meaningless (−0.86 scored 98.7th in May 1992), so NFCI was re-ranked on the FRED series from 1973 onward.
- **CURVE**: the engine's `steepen_4wk_bps` is the larger of the 4-week change and the rise from the post-inversion trough. That keeps CURVE "EXTREME UP" switched on for years: 1,413 of 1,922 Fridays. So I added `CURVE_4WK_ONLY`, a plain 4-Friday change ≥ +40bps.

EXTREME gates used: NFCI ≥95th/≤5th pctile · HY ≥500bps or ≥+2 SD (3y) · WALCL |4w| ≥2% · CNH, WTI |4w| ≥3.5%, ≥10% · GSR |4w| ≥8% · VIX ≥35 and ≥95th pctile, or 1-day jump ≥40% · VXTS ≥1.20 / ≤0.85 · CFTC ≥95th/≤5th (rolling 3y) · CURVE ≤−80bps or steepening ≥40bps · CPI |surprise| ≥0.4pp · CAPE ≥32 / ≤12.

Each cell shows median SPX % / share of episodes SPX up (base share up) / binomial p (n matured).

{{T4}}

**Patterns that hold even at low n.** All are *fact patterns, not validated*. With 22 rows × 3 horizons = 66 tests, about 3 would reach p < 0.05 by chance.

1. **VXTS ≤ 0.85 (deep backwardation), 4 episodes: short-term pain, then recovery.** At 1M, 3 of 4 were down (median −6.3% vs base 64% up): Oct-2008, Aug-2015, Feb-2020 and Apr-2025 entries. At 3M, 3 of 4 were up (median +4.5%). The pattern is to expect another leg down within a month, not to short for 3 to 6 months. 2008 is the exception and kept falling.
2. **VIX EXTREME (≥35 & ≥95th, or a ≥40% one-day jump), 9 episodes: large 6M rebounds.** Median 6M **+18.8%** against a +4.9% average for all Fridays. 7 of 9 were up. The losers were 2008-10 (−23%) and a spike-only 1994-02 entry with VIX at 15. The hit rate is not significant (78% vs 74%), but the size of the rebound is consistent.
3. **NFCI EXTREME-tight (≥95th since 1973): 1 episode only, Oct–Dec 2008**: −7.5% / −14.8% / −9.4%. Everything tighter since 1990 happened in 2008, so there is no fact pattern beyond one case. **NFCI EXTREME-loose (≤5th): 3 episodes, all 1991-94.** Up at 1M and 6M in all three, with modest 6M moves (+2.8% to +6.6%).
4. **CNH ≥ +3.5% in 4 weeks (yuan weakening), 3 episodes.** 2 of 3 were down at 6M (Jul-2018 −8.3%, Apr-2022 −5.6%; Sep-2022 +7.5%). Median −5.6% against a 79% up base (p = 0.11). This is a **bearish 6M lean on 3 cases**, worth watching. CNH weakening of −3.5% or more: 2 cases, no pattern.
5. **WALCL shrinking ≥ 2% in 4 weeks, 9 episodes.** 6M up only 56% (base 76%), median +2.6% (p = 0.15). That is a mild bearish tilt at 6M, mostly from the 2008-09 and 2004 runoff weeks.
6. **CURVE as tiered (EXTREME-UP, persistent post-inversion steepening), 8 episodes.** 6M up 50% vs 74%, median −0.6% (p = 0.13). The 6M losers were the 1990-07, 2000-12, 2007-08 and 2022-05 entries, mostly early-recession steepenings. The plain 4-week ≥40bps version (16 episodes) shows **no** edge (69% up vs 74%). Both CURVE DOWN cases (≤−80bps, 3 episodes) were up at 3M/6M in 2023, but down in 2000.
7. **CAPE ≥ 32, 5 episodes.** Very long episodes (one ran 213 Fridays, 1997-2001). The first-fire returns are positive. This is not a timing signal at these horizons.
8. **GSR 4w ≤ −8% (silver outrunning gold), 34 episodes.** 3M up 82% vs 68% (p = 0.05). This is the only near-significant row, and it has n ≥ 8.
9. **CPI |surprise| ≥ 0.4pp**: 1 episode on each side (Jul and Aug 2026) and no 6M results yet. There is no history until the Bloomberg backfill arrives.

Full episode lists for every row with n < 8 are in Appendix B. All episodes are in `out/t4_extreme_episodes.csv`.

**Caveats.**
- CFTC percentiles are rolling-3y from the first TFF report in Jun 2006, so 2006-2009 ranks rest on fewer than 3 years.
- HY z-scores were rebuilt from daily HY rows, not the stored ones.
- VIX one-day changes come from consecutive daily rows.
- Forward returns are first-fire only. Long episodes (CAPE, HY, CURVE) are a single observation each, however many Fridays they lasted.

---

## Appendix A. Combo C 2-leg episodes (FRED spot; CPI = current-vintage FRED m/m actual, consensus missing)

{{T1}}

## Appendix B. EXTREME-tier episodes for rows with fewer than 8 episodes

{{T4E}}

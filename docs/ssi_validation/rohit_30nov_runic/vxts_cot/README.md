# Rohit 30 Nov 2026: Test 6 (VXTS card gates) and Decision 6 (COT public at the week's close)

Research agent R3. Read-only on `runic.db`; nothing in `src/`, `api/` or `CONFIG.yaml` was changed.
Machine-readable outcome: `results/decisions.json`.

| File | What it is |
|------|-----------|
| `test6_vxts_gates.py` | Test 6. Episode lists, hit rates, base rates, p-values, and a neighbour grid around each level |
| `decision6_f_cot_public.py` | Decision 6. Re-derives Combo F under the "public at the close" rule and compares the result with the stored `combo_fires` |
| `data/vix_vix3m_daily.csv`, `data/spx_daily.csv` | Yahoo closes for ^VIX, ^VIX3M and ^GSPC, pulled 3 Dec 2026 |
| `results/test6_summary.csv`, `test6_episodes.csv`, `test6_neighbour_grid.csv`, `test6_results.json` | Test 6 outputs |
| `results/decision6_f_reclaim_weeks.csv`, `decision6_f_episodes.csv`, `decision6_f_pctile_attribution.csv`, `decision6_daily_readings_lookahead_dates.csv`, `decision6_f_results.json` | Decision 6 outputs |

---

## Test 6: VXTS card gates

**Method.** VXTS is the ^VIX3M close divided by the ^VIX close, taken daily from 3 Jan 2007 to 2 Dec 2026 (5,011 trading days). Any day the gate is met counts as a fire day. Fire days within 4 weeks of the previous fire join the same episode, which is dated at its first fire; this is `collapse()` in `engine/episodes.py`. Each episode is graded from its first day. 1M means 21 trading days and 3M means 63. The base is the same measure over every trading day in the sample: SPX was down at 1M on 34.7% of days, up at 3M on 71.6%, and down at 3M on 28.4%. Significance is a one-sided binomial test of hits against the base.

The full-history percentiles since 2007 are: p85 = **1.206**, p95 = **1.254**, median 1.116, p15 = 1.016, p05 = 0.956.

| Gate | Episodes | SPX down at 1M | SPX up at 3M (inverted) / down at 3M (steep) | Passes (>=8 eps, >=10pp) |
|------|---------:|----------------|----------------|--------|
| <= 1.00 | 46 | 24% vs 35% (-10.2pp, p 0.95) | 69% vs 72% (-2.7pp) | no |
| <= 0.95 | 29 | 29% vs 35% (-6.1pp, p 0.81) | 71% vs 72% (-0.1pp) | no |
| <= 0.90 | 18 | 24% vs 35% (-11.2pp) | 65% vs 72% (-6.9pp) | no |
| **<= 0.85** | **8** | **50% vs 35% (+15.3pp, p 0.29)** | 75% vs 72% (+3.4pp) | **yes, 1M down** |
| >= 1.206 (p85) | 34 | 44% vs 35% (+9.4pp, p 0.16) | 32% vs 28% (+3.9pp) | no |
| >= 1.254 (p95) | 25 | 32% vs 35% (-2.7pp) | 36% vs 28% (+7.6pp) | no |
| ref >= 1.10 | 15 | 27% vs 35% | 27% vs 28% | no |
| ref >= 1.20 | 35 | 46% vs 35% (+11.0pp, p 0.12) | 29% vs 28% | yes, but not a tested level |

The eight episodes at <= 0.85 are Sep 2008, May 2010, Aug 2011, Aug 2015, Feb 2018, Dec 2018, Feb 2020 and Apr 2025. Every episode list is in `results/test6_episodes.csv`.

**Under both readings (>=8 as written on 30 Nov, and >=3 with a LOW-N flag per the 7 Nov WhatsApp), the outcomes match:**

- **Inverted side:** only <= 0.85 clears the bar, on "SPX down at 1M". It is already the EXTREME level, so both levels stay at **0.95 / 0.85**.
  - The 0.85 card reads: *"short-term pain, no 3M rebound edge. Provisional (8 episodes, 50% vs 35% base)"*.
  - 0.95 reads *"context, no edge"*.
  - Rohit's example text "3M rebound" is not supported at any level.
- **Steep side:** p85 and p95 both fail. Per the fallback, **1.10 / 1.20 stay as colour only, labelled "context, no edge"**.

**Caveats:**

- The 0.85 pass is fragile. It rests on exactly 8 graded episodes with p = 0.29, and a single episode flips it: <= 0.81 to 0.83 gives +2.8pp and <= 0.87 gives +5.3pp.
- The current 1.20 reference clears the bar by 1pp, while p85 (1.206) misses by 0.6pp. Neither is robust: 1.21 gives +8.6pp and 1.22 gives -10.7pp.

---

## Decision 6: Combo F reads only the COT report that was public at the week's close

### Is it already live? **No.**

- CFTC data is keyed by the report's position date (a Tuesday). Every reading uses `s.loc[:as_of]` with no release-date filter. This happens in:
  - `pull_all.py:169-173`
  - `:183`, which calls `_cftc_net_oi_meta`, which ranks at `:215-221`
  - `cftc_pull.persist_cftc_snapshot`, `:843-853`
- `combo_detector.py:284` then uses that stored reading.
- The live nightly picks the right report on normal Fridays, but only because the ZIP file does not yet hold the unreleased report. It goes wrong in two cases:
  - Market-holiday Fridays on which CFTC still publishes, such as Good Friday 3 Apr 2026.
  - Every backfill and replay. All past fires were written this way.
- 159 stored CFTC `daily_readings` rows read a report that was not yet public: 77 Fridays in holiday-delayed weeks, plus 82 midweek rows. They are listed in `results/decision6_daily_readings_lookahead_dates.csv`.

### Release model

- CFTC publishes on Friday at 15:30 ET. That is before the 16:00 close, so a Friday release counts as public at that week's close.
- A federal holiday on Wednesday, Thursday or Friday of the release week moves the release to the next business day.
- This model reproduces all 52 published 2026 release dates with 0 mismatches.
- Not modelled:
  - The catch-up release dates after government shutdowns (2013, 2018-19, 2025). No F reclaim week falls inside one of those windows.
  - Ad-hoc executive-order closures.

### Code change for E1

1. **`cftc_pull.py`:** add two functions.
   - `cftc_release_date(pos)`, implementing the rule above, plus an override table for shutdown catch-up dates.
   - `cftc_public_series(series, as_of)`, which keeps only reports with release <= the last NYSE session on or before `as_of`.
2. **`pull_all.py:166-173`:** for CFTC, set `s = cftc_public_series(s, as_of_ts)`.
3. **`pull_all.py:183`:** pass the filtered `_CFTC_NET_OI` series.
4. **`cftc_pull.py:843-853`:** apply the same filter to `fm`, `rm` and both ratio series.
5. **`source_freshness.py:50-60` and `:63`:** use the release model instead of Tue+3. Holiday weeks then stop showing as stale, and the card shows the real release date.
6. **Rebuild and replay:**
   - Rebuild CFTC `daily_readings` on the 159 dates.
   - Run `scripts/replay_cftc_combo_fires.py` over the same dates (B, D, E and F).
   - Refill `forward_returns`.

### F re-derived

I tested 17 reclaim weeks: SPX back above its 50WMA with a weekly gain of at least 3%. My replay of the current rule reproduces the stored CFTC ranks exactly (`decision6_f_pctile_attribution.csv`).

- **Added by the rule: 2026-04-03.** That week's last close was Thursday 2 Apr (Good Friday). The 31 Mar report was released Friday 3 Apr, after the close. The report that was public at the close is 24 Mar, with a net/OI 3-year rank of 30.1, under the 50 ceiling, so F fires.
  - 6M later SPX was +17.3%; 3M later +13.7%.
  - **April 2026 comes back in**, as an episode with 26 weekly ACTIVE rows to 2026-09-25.
- **Removed by the rule:** none.
- **Changes the rule makes that do not change a decision:**
  - 2012-11-23: rank 76.4 becomes 89.7; no fire either way.
  - 2020-07-03: rank 1.3 becomes 0.6; fires either way.
  - 2026-11-27: rank 95.5 becomes 94.9; no fire either way. F is **not** firing now.
- **Not caused by the rule:** the stored F history starts 2010-07-23 and is missing the 2009-07-17 episode. The engine's own stored rank for that week is 47.1, which passes. It should be added in E1's replay.

| F, SPX up at 6M | Episodes | Hit rate | Base | Edge | p |
|---|---:|---:|---:|---:|---:|
| Stored table today | 7 | 6/7 = 86% | 79% | +7.2pp | 0.54 |
| **Public-at-close rule (2009-2026)** | **9** | **8/9 = 89%** | **79%** | **+9.9pp** | **0.41** |
| Public rule, from 2010 (stored span) | 8 | 7/8 = 88% | 80% | +7.5pp | 0.50 |

At 3M under the rule: 8/9 = 89% against a 75% base, +13.7pp. The only miss is 2015-11-20. The suggested card text is *"Provisional (9 episodes, 89% vs 79% base)"*.

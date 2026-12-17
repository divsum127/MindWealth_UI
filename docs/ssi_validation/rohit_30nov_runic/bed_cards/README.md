# Rohit 30 Nov 2026: tests 4 and 5 (CFTC in B and E), the D lists, and the per-card stats (decisions 9 and 10)

Research only. Nothing in `src/`, `api/` or `CONFIG.yaml` was changed. `runic.db` was opened read-only.

| File | What it is |
|---|---|
| `bed_cards_study.py` | The whole study. Rerun it from the repo root with `.venv/bin/python docs/ssi_validation/rohit_30nov_runic/bed_cards/bed_cards_study.py` (about 20 s) |
| `results/decisions.json` | The keys the engine reads: `b_variant`, `b_live_definition`, `e_cftc`, `combo_cards`, `conflicts`, plus `reference` |
| `results/combo_cards.csv` | One row per card, the same numbers as `combo_cards` |
| `results/test4_B_*.csv` | B episodes with and without the CFTC leg, for both definitions, and the add/remove tables |
| `results/test5_E_*.csv` | E episodes with and without the CFTC leg, and the add/remove table |
| `results/outstanding1_D_*.csv` | Dated lists for recommended D and D-confirmed, with the overlap columns |
| `results/card_*.csv` | A weekly fires, C two-leg episodes, G1/G2 episodes |
| `results/full_results.json` | Everything above, with first-fire dates for every card |
| `data/` | FRED NFCI, WTI spot and WALCL (fetched 3 Dec), the point-in-time CFTC series, and the daily panel used |

Data runs to the **2 Dec 2026** SPX close. The latest CFTC report is **24 Nov**, released Mon 30 Nov because of Thanksgiving. The latest NFCI is the week of 27 Nov.

## How everything is measured

These rules were fixed before any card was scored.

- **Checked every trading day at the SPX close** for B, D, D-confirmed, E, G1 and G2. A, C and F are weekly by definition and use the Friday close.
- **Episodes** follow the shared 4-week rule (`engine/episodes.collapse`). A fire within 4 weeks + 10 days of the previous fire day joins the same episode, and the episode is dated at its first fire. F also keeps its 26-week window.
- **Returns** are SPX close to close from the first fire: 1W = 5 sessions, 2W = 10, 1M = 21, 3M = 63, 6M = 126, 12M = 252.
- **Base** is the same measure taken on every trading day of the card's own sample, counting matured days only.
- **p** is the one-sided binomial test of hits against the base rate (`scipy binomtest`, `greater`).
- **CFTC** (decisions 2 and 6) is Leveraged Money net ÷ open interest, ranked over a rolling 3 years. It comes from the engine's own TFF loader. The rank is valid once 3 full years of reports exist, which is from **12 Jun 2009**, so every CFTC card's sample starts there.
  - **Point in time:** the Tuesday report is used from **that week's Friday close**, because it is released at 15:30 ET, before the close. In a week with a federal holiday, the release moves to the next Monday.
  - **Shutdown backlogs** (2013, 2018-19, 2025) are released one report every 3.5 days after the shutdown ends. This approximates CFTC's catch-up schedule. On any day, the newest report released so far is the one used.
- **NFCI** (decision 1) uses the file-09 tiers on the full-history percentile since 1973. "Not tight" means percentile < 85th AND 4-week change < +0.075. Each week's reading is used from the Wednesday it is published.
- **VIX and HY percentiles** are the stored rolling-3y `unconditional_pctile`, the value the live detector reads.

---

## 1. Test 4: CFTC in B

### What B is actually live as

Rohit's email defines B as "VIX ≥ 28 and ≥ 80th percentile, HY ≥ 400bps **or** ≥ 80th percentile, and CFTC ≤ 15th". The live code is different in two places. The live rule is in `src/macro_intelligence/engine/combo_detector.py::evaluate_combo_b_legs` with `CONFIG.yaml named_combos.B`:

| Leg | Rohit's 30 Nov text | Live detector today |
|---|---|---|
| VIX | ≥ **28** and ≥ 80th pctile | ≥ **25** (`vix_min: 25`) and ≥ 80th pctile (hard-coded 80) |
| HY | ≥ 400bps **OR** ≥ 80th pctile | ≥ 400bps **AND** ≥ 80th pctile (hard-coded 80) |
| CFTC | ≤ 15th | ≤ 15th (`cftc_max_pctile: 15`, net/OI 3y rank) |

Both definitions were tested. Rohit's stated definition is the primary one, because his rule was written for it.

### Results (sample 12 Jun 2009 to 2 Dec 2026; base = SPX up 3M on every trading day = 75.4%)

| Variant | Fire days | Episodes (matured) | SPX up at 3M | Edge vs base | p |
|---|---|---|---|---|---|
| **Rohit's B with CFTC** (as is) | 65 | 7 | **7 of 7 (100%)** | +24.6pp | 0.14 |
| **Rohit's B without CFTC** | 206 | 12 (11) | 9 of 11 (81.8%) | **+6.4pp** | 0.47 |
| Live-detector B with CFTC | 62 | 4 | 4 of 4 (100%) | +24.6pp | 0.32 |
| Live-detector B without CFTC | 178 | 8 | 7 of 8 (87.5%) | **+12.1pp** | 0.38 |
| *Context: Rohit's B without CFTC, 1997 on* | | 26 | 69.2% vs 68.2% base | +1.0pp | 0.55 |
| *Context: live B without CFTC, 1997 on* | | 20 | 60.0% vs 68.2% base | −8.2pp | 0.85 |

**Rule:** "if B without CFTC has at least 8 episodes and its 3M up rate beats base by 10 points or more, adopt it."

- **Rohit's definition:** 11 episodes, but only +6.4pp. It **fails** both the ≥ 8 bar (30 Nov) and the ≥ 3 LOW-N bar (7 Nov), because the problem is the edge, not the count. **Keep B as is.** `b_variant = "as_is"`.
- **Live-detector definition:** 8 episodes and +12.1pp. It **passes** both bars, so it would adopt B without CFTC. **The result depends on which B is meant.** This is logged in `conflicts` as a question for Rohit.
- Since 1997, B without CFTC has no edge under either definition: +1.0pp and −8.2pp. B with CFTC cannot be tested before 2009.

### Episodes the CFTC leg adds and removes (Rohit's definition)

The CFTC leg can only remove fire days, because the with-CFTC rule is a subset of the without-CFTC rule. Its "adds" are therefore **later entries**: a with-CFTC episode that starts after the no-CFTC episode has already begun, sometimes split into two.

| B without CFTC: first fire | last fire | VIX | HY bps | CFTC 3y pctile on first day | SPX 3M | CFTC leg effect | With-CFTC first fire | SPX 3M from it |
|---|---|---|---|---|---|---|---|---|
| 2010-05-07 | 2010-06-07 | 41.0 | 647 | 5.7 | +1.0% | kept, same date | 2010-05-07 | +1.0% |
| 2011-08-08 | 2011-11-09 | 48.0 | 684 | 50.3 | +12.0% | later entry | 2011-09-09 | +6.9% |
| 2015-08-21 | 2015-09-01 | 28.0 | 586 | 42.0 | +5.6% | **removed** | | |
| 2016-02-11 | 2016-02-11 | 28.1 | 887 | 21.7 | +12.9% | **removed** | | |
| 2018-12-20 | 2018-12-28 | 28.4 | 511 | 99.4 | +13.4% | **removed** | | |
| 2020-02-27 | 2020-07-16 | 39.2 | 462 | 24.8 | +1.7% | later entry | 2020-05-22 | +15.0% |
| 2020-09-03 | 2020-11-04 | 33.6 | 504 | 3.8 | +6.1% | kept, same date; plus a second with-CFTC episode on 2020-10-19 | 2020-09-03 | +6.1% (2020-10-19: +12.4%) |
| 2022-03-07 | 2022-03-15 | 36.5 | 401 | 91.1 | −1.9% | **removed** | | |
| 2022-05-02 | 2022-06-30 | 32.3 | 405 | 91.1 | −1.5% | later entry | 2022-06-13 | +4.9% |
| 2022-09-23 | 2022-10-24 | 29.9 | 512 | 6.4 | +3.5% | kept, same date | 2022-09-23 | +3.5% |
| 2025-04-03 | 2025-04-21 | 30.0 | 401 | 84.1 | +15.4% | **removed** | | |
| 2026-11-05 | 2026-11-25 | 28.2 | 348 | 19.7 | not matured | **removed** | | |

Of the 11 matured no-CFTC episodes, the CFTC leg removes 5. Four of the five were up at 3M: Aug 2015 +5.6%, Feb 2016 +12.9%, Dec 2018 +13.4% and Apr 2025 +15.4%. Only Mar 2022 (−1.9%) was down. So most of what the leg removes are good buy signals.

The leg also moves three entries later:

- 2020: +15.0% from the later entry, against +1.7% from the no-CFTC start.
- 2022: +4.9% against −1.5%.
- 2011: +6.9% against +12.0%, so the later entry did worse.

The with-CFTC version keeps a 100% hit rate on 7 episodes. The version without CFTC is at 82% on 11, which is not 10 points above base.

**Note:** under Rohit's stated wording, B **without** CFTC fired on 5 Nov 2026 (VIX 28.2, HY at the 89th percentile through the OR) and again on 19-25 Nov. With CFTC it did not fire: the leg read 19.7, then 66.9, then 94.9. The live-detector B did not fire either, because HY was below 400bps.

Files: `results/test4_B_rohit_stated_add_remove.csv` and `results/test4_B_live_detector_add_remove.csv`. The live-detector table shows 4 of 8 removed: Jan 2016, Jun 2016, Jan 2019 and Apr 2025, all up 6-24% at 3M. Every variant's episode list is in `results/test4_B_*_episodes.csv`.

---

## 2. Test 5: CFTC in E

E is CAPE ≥ 32, NFCI "not tight" (file-09: full-history percentile < 85th and 4-week change < +0.075), and CFTC ≥ 85th (3y net/OI). It is graded bearish at 12M.

| Variant | Sample | Episodes (12M matured) | SPX down at 12M | Base | Avg 12M return | Base avg |
|---|---|---|---|---|---|---|
| **E with CFTC ≥ 85** | 2009-06 on | 7 (5) | 2 of 5 (40%) | 12.9% | **+2.8%** | +13.0% |
| **E without CFTC** | 2007 on | 4 (4) | 0 of 4 (0%) | 20.5% | **+15.8%** | +10.2% |
| E without CFTC | 1997 on | 7 (7) | 0 of 7 (0%) | 22.4% | +17.8% | +9.0% |

**Rohit's two periods** (average 12M SPX return from the first fire):

| Period | With CFTC | Without CFTC | With minus without |
|---|---|---|---|
| 2007–16 | **no episodes** | **no episodes** | n/a |
| 2017–26 | +2.8% (5 matured of 7) | +15.8% (4 of 4) | **−13.1 pts** |

**Rule:** "keep it as a gate only if adding the CFTC leg lowers E's average 12M SPX return by 5 points or more in both 2007–16 and 2017–26."

- In 2017–26 the CFTC leg lowers the average by 13.1 points, which clears the bar easily.
- In 2007–16 E **never fires, with or without CFTC**. CAPE did not reach 32 between 2007 and 2016; the highest reading was 27.9. The "both periods" condition cannot be met, so the rule as written gives **flag only**. `e_cftc = "flag"`.
- The ≥ 8 vs ≥ 3 conflict does not apply here, because this rule has no episode bar.

**This is logged in `conflicts` for Rohit,** because the rule probably did not foresee an empty half. Two facts matter:

1. Without the CFTC gate, E (CAPE + NFCI) has been **on for 711 of the 733 trading days since January 2024** as one continuous episode starting 2 Feb 2024, and it was on almost continuously from Nov 2020 to May 2022. As a card it would be lit almost all the time.
2. The CFTC gate is what turns E into dated episodes.

**What the CFTC leg adds and removes** (common sample 2009-06 on). It removes **no** no-CFTC episode. It keeps the 2017-12-01 and 2018-08-03 entries unchanged. It replaces the two long runs with later entries:

| E without CFTC: first fire | last fire | Days on | CFTC on first day | With-CFTC episodes inside it | SPX 12M from the no-CFTC start |
|---|---|---|---|---|---|
| 2017-12-01 | 2018-03-01 | 61 | 93.6 | 2017-12-01 (same) | +5.6% |
| 2018-08-03 | 2018-10-04 | 44 | 89.2 | 2018-08-03 (same) | +1.5% |
| 2020-11-06 | 2022-05-05 | 351 | 37.6 | **2021-09-17** (12M −12.0%), **2022-04-29** (−0.3%) | +34.0% |
| 2024-02-02 | 2026-12-02 (still on) | 711 | 20.4 | **2025-03-14** (+19.1%), **2026-04-06** (not matured), **2026-11-20** (live now) | +22.2% |

The two graded episodes that rose are 2025-03-14 (+19.1%) and 2017-12-01 (+5.6%). The 2026-04-06 episode is up 17.6% at 6M and not yet graded at 12M.

**E with the CFTC gate is firing now.** It has fired since 20 Nov 2026, when the 17 Nov report was released at the 94.9th percentile. CAPE is 38.2 and NFCI sits at the 50th percentile with a 4-week change of +0.05.

Files: `results/test5_E_add_remove.csv`, `results/test5_E_with_cftc_episodes.csv`, `results/test5_E_without_cftc*_episodes.csv`.

---

## 3. Outstanding 1: D lists (refreshed to 2 Dec 2026)

- **Recommended D:** 2 of 3 from {VXTS ≥ 1.18, CFTC ≥ 95, VIX ≤ 15}, plus SPX within 2% of its 52-week high.
- **D-confirmed:** 3 of 3 from {VXTS ≥ 1.10, CFTC ≥ 95, VIX ≤ 18}.

CFTC is the 3y net/OI rank, public at the week's close. Sample from 2009-06-12. Returns are measured from the first fire.

### D-confirmed: 11 episodes (98 fire days). 64% down at 1M vs 32% base

| # | First fire | Last fire | Days | VXTS | VIX | CFTC | SPX 1W | 2W | 1M | 3M | Recommended D active on that day? | D fire days inside | D episode within 4 weeks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2013-12-23 | 2013-12-27 | 4 | 1.11 | 13.0 | 100.0 | +1.1% | +0.5% | −2.1% | +1.3% | **yes** | 4 | 2013-11-13 |
| 2 | 2014-12-19 | 2015-01-09 | 8 | 1.12 | 16.5 | 100.0 | +1.0% | −3.3% | −0.4% | +1.0% | no | 3 | 2014-11-06, 2015-02-13 |
| 3 | 2015-12-22 | 2015-12-24 | 3 | 1.20 | 16.6 | 97.5 | +1.2% | −4.7% | −7.9% | −0.2% | no (SPX 4.3% below high) | 0 | 2015-10-28 |
| 4 | 2016-11-14 | 2016-11-17 | 4 | 1.15 | 14.5 | 96.8 | +1.6% | +1.9% | +4.1% | +8.6% | **yes** | 4 | 2016-04-18 |
| 5 | 2017-01-09 | 2017-01-12 | 4 | 1.27 | 11.6 | 98.7 | −0.0% | +0.5% | +1.1% | +3.9% | **yes** | 4 | 2016-04-18 |
| 6 | 2017-03-10 | 2017-03-23 | 10 | 1.23 | 11.7 | 98.1 | +0.2% | −1.2% | −0.7% | +2.5% | **yes** | 8 | 2016-04-18 |
| 7 | 2017-07-10 | 2017-09-21 | 33 | 1.20 | 11.1 | 97.5 | +1.3% | +1.8% | +2.0% | +5.0% | **yes** | 43 | 2016-04-18 |
| 8 | 2017-11-27 | 2017-12-14 | 9 | 1.27 | 9.9 | 96.2 | +1.5% | +2.3% | +3.1% | +4.3% | **yes** | 12 | 2016-04-18 |
| 9 | 2018-03-09 | 2018-06-01 | 21 | 1.16 | 14.6 | 96.8 | −1.2% | −7.1% | −4.7% | −0.3% | no (SPX 3.0% below high) | 0 | none |
| 10 | 2021-12-23 | 2021-12-23 | 1 | 1.29 | 18.0 | 98.1 | +0.9% | −1.0% | −7.8% | −3.9% | **yes** | 1 | 2021-12-08 |
| 11 | 2025-03-25 | 2025-03-25 | 1 | 1.11 | 17.2 | 95.5 | −2.5% | −13.7% | −5.1% | +5.5% | no (SPX 6.0% below high) | 0 | none |

- **First fire:** 2013-12-23. **Last fire:** 2025-03-25.
- **Overlap:** recommended D was active on the first day of **7 of 11** D-confirmed episodes, and on at least one day inside **8 of 11**.
- **The 4 "no" cases:**
  - Three are second-leg fires with SPX already more than 2% off its high: Dec 2015, Mar 2018 and Mar 2025. All three were down at 1M.
  - Dec 2014 fired at the highs, but on D's stricter cuts only the CFTC leg was met: VIX 16.5 is above 15, and VXTS 1.12 is below 1.18.
- This compares with 6 of 11 on 16 Nov. The change comes from the CFTC measure, which is now net/OI and public at the week's close.

### Recommended D: 27 episodes (684 fire days). 56% down at 1M vs 32% base

| # | First fire | Last fire | Days | Legs on first fire | VXTS | VIX | CFTC | SPX 1W | 2W | 1M | 3M | D-confirmed inside |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2011-04-21 | 2011-04-29 | 3 | VXTS+VIX | 1.25 | 14.7 | 10.2 | +2.0% | +0.2% | −1.5% | +0.6% | no |
| 2 | 2012-03-13 | 2012-03-26 | 4 | VXTS+VIX | 1.32 | 14.8 | 35.0 | +0.7% | +1.2% | −0.6% | −5.1% | no |
| 3 | 2012-08-10 | 2012-10-08 | 13 | VXTS+VIX | 1.23 | 14.7 | 21.7 | +0.9% | +0.4% | +2.0% | −1.8% | no |
| 4 | 2013-01-04 | 2013-01-22 | 12 | VXTS+VIX | 1.18 | 13.8 | 71.3 | +0.4% | +1.3% | +3.1% | +6.6% | no |
| 5 | 2013-03-11 | 2013-03-15 | 5 | VXTS+VIX | 1.24 | 11.6 | 76.4 | −0.3% | −0.3% | +2.0% | +5.6% | no |
| 6 | 2013-05-13 | 2013-05-21 | 4 | VXTS+VIX | 1.20 | 12.6 | 80.3 | +2.0% | +1.6% | −1.3% | +3.4% | no |
| 7 | 2013-07-19 | 2013-08-13 | 4 | VXTS+VIX | 1.20 | 12.5 | 65.0 | −0.0% | +1.0% | −2.7% | +2.4% | no |
| 8 | 2013-11-13 | 2013-12-27 | 10 | VXTS+VIX | 1.18 | 12.5 | 91.1 | −0.0% | +1.4% | −0.4% | +3.2% | yes (4 days) |
| 9 | 2014-05-23 | 2014-07-03 | 11 | VXTS+VIX | 1.20 | 11.4 | 10.8 | +1.3% | +2.7% | +2.6% | +4.6% | no |
| 10 | 2014-08-27 | 2014-09-19 | 4 | VXTS+VIX | 1.18 | 11.8 | 15.3 | −0.1% | −0.1% | −0.9% | +3.4% | no |
| 11 | 2014-11-06 | 2014-12-26 | 19 | VXTS+VIX | 1.19 | 13.7 | 10.8 | +0.4% | +1.1% | +1.4% | +0.8% | yes (5) |
| 12 | 2015-02-13 | 2015-08-14 | 50 | VXTS+VIX | 1.23 | 14.7 | 85.4 | +0.6% | +1.0% | −1.1% | +1.2% | no |
| 13 | 2015-10-28 | 2015-12-04 | 7 | VXTS+VIX | 1.22 | 14.3 | 1.3 | +0.6% | −0.7% | −0.0% | −7.2% | no |
| 14 | 2016-04-18 | 2018-01-26 | 321 | VXTS+VIX | 1.24 | 13.4 | 56.1 | −0.3% | −0.6% | −2.3% | +3.5% | yes (60) |
| 15 | 2018-07-18 | 2018-10-03 | 31 | VXTS+VIX | 1.19 | 12.1 | 84.1 | +1.1% | −0.1% | +0.9% | −0.2% | no |
| 16 | 2019-04-12 | 2019-04-23 | 5 | VXTS+VIX | 1.20 | 12.0 | 45.9 | +0.0% | +1.2% | −2.5% | +3.7% | no |
| 17 | 2019-07-12 | 2019-07-26 | 7 | VXTS+VIX | 1.20 | 12.4 | 6.4 | −1.2% | +0.4% | −4.4% | −2.5% | no |
| 18 | 2019-09-12 | 2020-01-17 | 52 | VXTS+VIX | 1.18 | 14.2 | 5.1 | −0.1% | −1.1% | −1.3% | +4.4% | no |
| 19 | 2021-12-08 | 2021-12-23 | 8 | VXTS+CFTC | 1.19 | 19.9 | 98.7 | +0.2% | −0.1% | −0.5% | −9.4% | yes (1) |
| 20 | 2023-06-02 | 2023-09-14 | 29 | VXTS+VIX | 1.23 | 14.6 | 8.3 | +0.4% | +3.0% | +3.8% | +5.5% | no |
| 21 | 2023-11-22 | 2023-12-29 | 26 | VXTS+VIX | 1.20 | 12.9 | 38.9 | +0.3% | +0.6% | +4.4% | +11.3% | no |
| 22 | 2024-05-24 | 2024-06-18 | 3 | VXTS+VIX | 1.19 | 11.9 | 40.8 | −0.4% | +1.1% | +3.3% | +5.9% | no |
| 23 | 2024-08-16 | 2024-08-19 | 2 | VXTS+VIX | 1.20 | 14.8 | 53.5 | +1.5% | +1.7% | +1.5% | +7.1% | no |
| 24 | 2024-11-29 | 2025-02-14 | 15 | VXTS+VIX | 1.20 | 13.5 | 77.1 | +1.0% | +0.3% | −2.5% | −3.2% | no |
| 25 | 2025-07-25 | 2025-09-12 | 12 | VXTS+VIX | 1.23 | 14.9 | 28.0 | −2.4% | +0.0% | +0.8% | +5.5% | no |
| 26 | 2025-12-11 | 2026-01-09 | 13 | VXTS+VIX | 1.28 | 14.9 | 9.6 | −1.8% | +0.4% | +0.9% | −2.9% | no |
| 27 | 2026-08-07 | 2026-10-09 | 14 | VXTS+VIX | 1.26 | 14.9 | 51.6 | +0.4% | −1.1% | −1.1% | −5.2% | no |

- **First fire:** 2011-04-21. **Last fire:** 2026-10-09.
- CFTC is a leg on the first fire in only 1 of 27 episodes (Dec 2021). In practice D is "steep curve + low VIX at the highs", as reported on 16 Nov.
- **Today (2 Dec):** VXTS 1.10, VIX 18.4, CFTC 95.5, SPX 2.6% below its 52-week high. Neither card fires.
  - D-confirmed misses only on VIX: 18.4 against a gate of ≤ 18.
  - Recommended D needs SPX back within 2% of its high, and either VXTS ≥ 1.18 or VIX ≤ 15.

Files: `results/outstanding1_D_recommended_episodes.csv` and `results/outstanding1_D_confirmed_episodes.csv`. Both include the SPX-vs-high column.

---

## 4. Decisions 9 and 10: per-card stats

Each card is graded on its own horizon and direction from `CONFIG combo_hit_rates`; D and D-confirmed use 1M, per Rohit's 16 Nov wording. The base is the same measure on every trading day of that card's own sample. Definitions are the current CONFIG ones, with the decided changes applied: file-09 NFCI for A and E, CFTC as 3y net/OI public at the week's close, and the new D, D-confirmed, G1 and G2 rules.

| Card | Measure | Sample | Episodes | Hits | Hit rate | Base | p (one-sided) | LOW-N (< 8) | Card text |
|---|---|---|---|---|---|---|---|---|---|
| A BRAVE | SPX up at 6M | 2007-01-05 → | 13 | 11 | 85% | 74% | 0.30 | | Provisional (13 episodes, 85% vs 74% base) |
| A FEARFUL | SPX down at 6M | 2007-01-05 → | 15 | 4 | 27% | 26% | 0.58 | | Provisional (15 episodes, 27% vs 26% base) |
| B (as is, Rohit's definition) | SPX up at 3M | 2009-06-12 → | 7 | 7 | 100% | 75% | 0.14 | yes | Provisional (7 episodes, 100% vs 75% base) |
| C (2 of 3 legs) | SPX down at 6M | 2003-01-31 → | 55 | 14 | 25% | 24% | 0.43 | | Provisional (55 episodes, 25% vs 24% base) |
| **D** | SPX down at 1M | 2009-06-12 → | 27 | 15 | 56% | 32% | **0.011** | | Provisional (27 episodes, 56% vs 32% base) |
| **D-confirmed** | SPX down at 1M | 2009-06-12 → | 11 | 7 | 64% | 32% | **0.032** | | Provisional (11 episodes, 64% vs 32% base) |
| E (CFTC as flag, so CAPE + NFCI) | SPX down at 12M | 1997-01-02 → | 7 | 0 | 0% | 22% | 1.00 | yes | Provisional (7 episodes, 0% vs 22% base) |
| *E with the CFTC gate (reference)* | SPX down at 12M | 2009-06-12 → | 5 | 2 | 40% | 13% | 0.13 | yes | Provisional (5 episodes, 40% vs 13% base) |
| F | SPX up at 6M | 2009-06-12 → | 9 | 8 | 89% | 79% | 0.42 | | Provisional (9 episodes, 89% vs 79% base) |
| G1 | SPX fell 5% before rising 5% within 12M | 2007-01-03 → | 10 | 4 | 40% | 38% | 0.58 | | Provisional (10 episodes, 40% vs 38% base) |
| G2 | same | 2007-01-03 → | 14 | 8 | 57% | 38% | 0.12 | | Provisional (14 episodes, 57% vs 38% base) |

All samples run to 2 Dec 2026, and only matured episodes are counted. D, D-confirmed and G2 each have one episode or more still open.

**In plain words:**

- **D and D-confirmed** are the only cards whose edge is unlikely to be luck (p < 0.05). The re-derived numbers match the 16 Nov wording exactly: 27 episodes at 56% vs 32%, and 11 episodes at 64% vs 32%. Rohit's card text can stay as written.
- **G2** has a real-looking gap (57% vs 38%) but not enough episodes to be sure (p = 0.12). **G1** shows no edge.
  - R1's `g/results/decisions.json` is the authoritative source for G.
  - In this replay, G2's open episode started on **16 Oct 2026**, and 2 Nov falls inside it under the 4-week rule. R1 should confirm that date.
- **A BRAVE, B and F** are bullish cards in a market that rises most of the time. Their hit rates beat the base by 10-25 points, but none is significant on its own.
- **A FEARFUL and C** show no edge.
  - C is graded on 2 of its 3 legs only. The CPI-surprise consensus exists for just 12 prints (from 2024), so the CPI leg could not be replayed.
- **E** depends on the decision in test 5. Under "flag only", the card is CAPE + NFCI, which has never been followed by a lower SPX 12M later (0 of 7). With the CFTC gate it is 2 of 5 against a 13% base.

`decisions.json → combo_cards` holds these rows with the exact field names in the contract. `reference` holds the E-with-gate row and the live-detector B row.

---

## 5. Conflicts and questions for Rohit (also in `decisions.json → conflicts`)

1. **B definition.**
   - Under Rohit's stated B (VIX ≥ 28; HY 400bps **OR** 80th), the no-CFTC version fails: +6.4pp, so B stays as is.
   - Under the live detector's B (VIX ≥ 25; HY 400bps **AND** 80th), it passes: 8 episodes, +12.1pp, so B would drop CFTC to a side flag.
   - The live code and his email disagree on two legs. We have kept B as is and need him to say which definition is meant. Whichever he picks, CONFIG and the detector should be aligned to it: the 80th-percentile gates are hard-coded in the detector.
2. **E rule cannot be evaluated in 2007–16** because there are no E episodes in that half.
   - Read literally, the rule gives flag only, and that is what we applied.
   - The 2017–26 half shows the CFTC leg cutting the average 12M return by 13 points.
   - Without the gate, E has been continuously on since Feb 2024.
3. **≥ 8 vs ≥ 3 (7 Nov LOW-N rule):** the two readings agree on test 4 under both definitions, so no conflict arises there. Test 5 has no episode bar.

## 6. Caveats

- **HY timing:** HY is used on its own date (FRED posts it the next morning), the same as in the 29 Oct D/G study. This only affects HY-change legs on the exact fire day.
- **Shutdown timing:** the backlog release dates are approximate. They affect only reports dated Oct–Nov 2013, Dec 2018–Jan 2019 and Oct–Nov 2025.
- **NFCI vintage:** NFCI is today's FRED vintage. NFCI history is revised weekly, but the 4-week change, which drives the "tight" side, barely moves (see file 09).
- **A sample:** A uses the stored HY, WALCL and CNH tiers with the file-09 NFCI tier, and the NFCI vote stays at ±0.3. The sample starts in 2007 to match file 09, and the episode counts agree: BRAVE 13 and FEARFUL 15.
- **F ownership:** F is computed here with the same reclaim rule and the point-in-time CFTC so that every card is on one basis. R3's `vxts_cot` study owns the decision-6 F re-derive. If the two differ, R3's numbers stand.
- **CFTC rank difference:** the engine ranks over 3 years back from the reading date, while this study ranks back from the report date. The difference is at most one report in the window. On 17 Nov it gives 94.9 here against 94.87 in the DB, so it is the same reading.

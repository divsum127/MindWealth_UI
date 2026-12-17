# Reply draft: Rohit 17 Dec 2026, "PRIORITY by Thu 17 Dec: SSI v2 (−0.80) history, then Layer 3 / CFTC changes"

Status: **DRAFT, not sent.** Gmail thread `1a282d70bc3df911` (Rohit, 17 Dec 12:40 IST).
Everything below is on dev (API :8507, site :8514) only. Nothing committed, nothing on prod.

---

## A. Summary table (internal, not part of the reply)

| Mail item | MW key | Status | What changed | Files | Tests |
|---|---|---|---|---|---|
| P1 SSI v2 on main page | MW-44 | Done (dev) | SSI v2 card beside the composite, header chip, "below −0.60" flag, with/without COT box replaced by "COT effect on SSI" line, as-of date beside the score | Vue `server/utils/sentiment-mapper.ts`, `types/api.ts`, `pages/sentiment.vue`, `constants/regime-strip.ts` | vitest pass |
| P2 SSI v2 history | MW-44 | Done | Episode study at −0.60 to −1.00, live SSI at −0.80, chart | `scripts/ssi_v2_history_study.py`, `docs/ssi_validation/rohit_17dec_ssi_v2/` | fast PASS |
| 1 Fast Money background | — | No action | Figures verified in 5a | — | — |
| 2 Keep CFTC in D and B | — | No change | — | — | — |
| 3a–g CFTC fixes | MW-52 | Done (dev) | COT inputs on 156-week net/OI (row = card), RM sign, FM−RM −68, rename, liquidity exit two-leg provisional, unreleased-COT leak fixed, history rebuilt | `SSI_CONFIG.yaml`, `CONFIG.yaml`, `engine/superindex.py`, `engine/positioning.py`, `data/pull_all.py`, `data/cftc_ssi.py`, `data/cftc_patterns.py`, `api/services/reports_service.py`, `scripts/rebuild_ssi_history.py`, 6 test files, Vue mapper | SSI subset 452 pass, golden PASS |
| 4a–d RBSA checks | MW-53 | Done (dev) | Raw beta + window range on the row, bank CTA log, weekly sign check, tracking test | `data/rbsa_detail.py`, `jobs/daily_run.py`, `scripts/rbsa_tracking_test.py`, `data/ssi/cta_bank_estimates.csv`, `docs/ssi_validation/rohit_17dec_rbsa/` | 4 new pass |
| 5a–d new tests | MW-54 | Done (report) | Correlations, conditional Fast Money, Layer 3 variants, margin debt | `scripts/cot_positioning_tests.py`, `docs/ssi_validation/rohit_17dec_cot_tests/` | fast PASS |
| 6 Goldman prime scoping | MW-55 | Drafted | Reply only | — | — |
| 7 Dates on every row | MW-43 | Done (dev, both pages) | Sentiment: 17 of 21 rows; Macro: "Dates" column on all 13 variables (Macro chat) | `engine/row_dates.py`, `reports_service.py`, Vue mapper + `SentimentLayerDetail.vue`; Macro: `data/release_dates.py`, `RunicVariablesPanel.vue` | 2 + 3 new pass; Macro 34 pass |
| 8 USD index | MW-41 | Done (dev, Macro chat) | 13th Macro variable, display only | Macro `CONFIG.yaml`, `pull_all.py`, `percentiles.py`, `nightly_run.py` | Macro 20 pass |
| 9a VXTS band | MW-56 | Drafted → Waiting: Rohit once sent | Left as is | — | — |
| 9b SSI after signal batch | (9b card) | Done (dev) | 06:30 UTC re-run cron, banner text | crontab (dev), Vue mapper | — |

---

## B. Email reply (send as a reply on the same thread)

Subject: Re: PRIORITY by Thu 17 Dec: SSI v2 (−0.80) history, then Layer 3 / CFTC changes

hi sir

all the points in your 17 dec mail are done on dev (8514)..... two things need your call, **9a** and a go ahead on **5b**. point wise below

**P1. SSI v2 (shadow only)**

- up on the main page..... header chip next to the score and a second card next to the SSI composite with its 5y percentile, it turns green below -0.60
- with and without COT box is removed, layer 3 now has one line COT effect on SSI
- method is same as yours (0.40 x L1 + 0.35 x L2 + 0.25 x 15% x RBSA) / 0.7875, just each layer goes in at its effective weight which only differs on days an input is missing
- 16 dec close: SSI v2 is -0.80 (13th pctile 5y) and live SSI is now -0.30 not -0.51 becoz of the point 3 changes, so COT effect is +0.50

**P2. SSI v2 at or below -0.80 is no better than normal sir**

39 episodes since 2015, SPX after each episode start vs every day (base):

| horizon | episodes | hit | base | diff |
|---|---|---|---|---|
| 1 week | 38 | 55% | 60% | -4.7 |
| 4 weeks | 37 | 49% | 66% | -17.8 |
| 12 weeks | 37 | 59% | 74% | -14.3 |
| 26 weeks | 37 | 65% | 77% | -12.6 |

- stable..... -0.70, -0.80 and -0.90 all land in the same bucket (12w vs base: -0.60 -14.0, -0.70 -18.2, -0.90 -10.4, -1.00 -10.8)
- live SSI at -0.80 is 69% vs 74% (35 episodes) so v2 is 9.1 pts worse..... **I would keep the live SSI**
- only RBSA years (jul 2019 on) give the same answer, v2 57% vs 75% and live 71%
- data is 2015 to 16 dec. before jul 2019 there is no RBSA so v2 is L1 and L2 only, and put/call has gaps in 2019 and 2020
- CNN is the corrected histroy, HY is not an SSI input and percentiles are true ranks, so it uses corrected data
- the attached P2 summary has the tables, the chart and every episode

**1 and 2.** noted sir, no change in D and B..... your E-mini numbers match the raw CFTC file exactly

**3. CFTC fixes**

- (a) we pull TFF futures only, E-mini plus micro/10, which is exactly CFTCs S&P 500 Consolidated line (-212,747 on 8 dec)..... thats why it differs from the -228,878 E-mini line. your -9.7% net/OI is also the consolidated one (E-mini alone is -10.6%) so I kept consolidated
- (b) fast money now uses one window everywhere, 3 year (156 released weeks) rank of net/OI with the z from same window..... same window D and B were tested on. 8 dec is 96th on the row and the card, z +1.73
- (c) real money is on same basis, 27th so it now leans short as you said
- (d) FM-RM is now -68
- (e) true ranks confirmed on dev and prod
- (f) renamed Lev Funds net ES futures (hedge leg), with net = futures only
- (g) liquidity exit now needs RM below 20th and FM at or above 80th, shown only when both hold and marked provisional..... today RM is 27th so no flag
- one thing sir..... on this basis layer 3 reads more crowded (1.35 vs 0.50) so live SSI goes from -0.51 to -0.30. its the point 1 problem made bigger, v2 is not affected
- also fixed: the page was dating COT rows 14 dec before that report was due (18 dec), now it only uses released reports

**4. RBSA**

- (a) still the 21 day rolling lasso of DBMF on SPY, gold, oil and TLT. the row now shows raw beta +0.13 (about 13% net long S&P) with 3y range -0.59 (30 may 2024) to +1.09 (30 oct 2025)..... the -1 to +1 value is coef divided by its biggest absolute value in 3y so the sign is real, +0.21 is a small net long not middle of range
- (b) weekly log started with your goldman -$14bn start of dec..... pls send nomura whenever you have it
- (c) sign check runs nightly. today RBSA disagrees with goldman and nomura isnt logged, so it cant be suspect yet
- (d) weekly change correlation with fast money in $ is +0.02 (last 52 weeks -0.02) so **RBSA not tracking CTAs**..... kept in v2 for now, and neither of them predicts SPX (all within ±0.11)

**5. new tests**

- (a) lev funds mirror asset managers (rolling 1y median -0.57), not dealers (-0.09). AM vs dealers is -0.74..... dealers took the other side this autumn but over time its AM
- (b) fast money at or above 80th is 79% at 12 weeks vs 75% base (48 episodes)
    - with NAAIM it doesnt pass (73% and 86%)
    - with market conditions it passes..... case A VIX >= 20 or HY >= 400 is 90% (41 episodes, +11.5) and case B calm is 59% (29 episodes, -20.1), so **thats the candidate**
    - on the 4 week change nothing passes
    - today is case A (FM 96th, VIX 23, HY 376), the long leaning side, while the composite reads it as crowded..... I havent changed any weight, **need your go ahead sir**
- (c) layer 3 as now 69%, FM + RM 67%, FM only 67% vs 74% base..... so by your rule FM only (+ RBSA)
- (d) margin debt yoy top quintile is 88% at 12w (16 episodes, +16.8), bottom quintile 64% (11, -7.1), report only. ICI I couldnt test becoz their site blocks downloads, need a file saved by hand

**6. goldman prime**

easy as a weekly log like the CTA one..... one row per note with date, period, book, net and gross with their 1y percentile. you send the numbers, I enter them, and it shows as a display only row in layer 3 with the same three dates. about half a day, an admin entry form is 1 to 2 days more. internal page only and I will build it only when you say

**7. dates on every row**

done on both pages sir..... every row shows data for, published and picked up with the day gaps, eg COT: data for 8 dec, published 11 dec (+3d), picked up 14 dec (+3d). hand entered values say entered by hand (on macro thats the CPI consensus) and CAPE says source gives no publish date

**8. USD index**

done..... FRED DTWEXBGS is the 13th macro variable with full history percentile since 2006, 4 week change and your bands, on the map and the table and not in any combo. 11 dec is 125.16, 97th pctile, EXTREME HIGH, +2.05% in 4 weeks

**9. small items**

VXTS band 0.952 / 1.053 isnt from your spec sir..... its the old 1.05 / 0.95 VIX/VIX3M cut from when we built layer 2, I just inverted it on 2 dec when we moved to VXTS. it counts in the score without voting becoz layer 2 score is the average of all five z's (VXTS is 22%) and the vote only feeds the 2 of 5 gate for size. on 16 dec VXTS is 1.031 so no vote, but z is -1.14 so it adds -0.25. I left it as is, **which one you want:**

- (a) keep it
- (b) VXTS scores only on days it votes
- (c) VXTS votes on its z like the others

on (c), voting on z would change 591 of 3,005 days and the extra long days did worse (64% vs 74% at 12 weeks), so I lean (a) but your call

SSI date..... the signal batch ends around 11:20 IST and SSI for that close ran at 13:30 IST, so for 2 hours the page mixed two closes and your mail came in that window. SSI now runs right after the batch and the as-of date is next to the score

**choices I made where your mail left it open:** consolidated contract (3a), 156 weeks as 3 year (3b), outer edge 20 / 80 for liquidity exit (3g), FM level at 80th with the 4 week change as a check (5b), margin debt yoy dated about 20 days after month end (5d)

thanks
divyanshu

Attachments to add: docs/rohit_reply_attachments/rohit_17dec_priority/P2_SSI_v2_history_summary.pdf, item4d_RBSA_tracking_summary.pdf, item5_COT_positioning_tests_summary.pdf

---

### Note for Divyanshu (not part of the reply)
- The live SSI moved from −0.51 to −0.30 on dev because of item 3. It is in the reply, but make sure that is what you want to tell him before prod.
- Items 8 and the Macro half of 7 were built by the Macro chat; I checked both on the dev API (USD 125.16 EXTREME HIGH, Dates block present). Its log said one USD email-subject test was fixed with a rerun pending.
- Sending at 2 am IST: the figures are for the 16 Dec close and stay valid; the 17 Dec SSI row is written at 06:30 UTC (12:00 IST) on 18 Dec.
- Item 5b asks for his sign-off before anything changes; the reply says so.
- The 4b Goldman date (1 Dec) is approximate: his mail says "start of December".
- Prod still has none of this. The migration doc lists the steps: rebuild the prod SSI history, add the 06:30 cron, copy `cta_bank_estimates.csv`.

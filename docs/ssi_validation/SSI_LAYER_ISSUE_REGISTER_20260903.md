# SSI layer issues — what was mailed, what he answered, what is still silent

**Compiled:** 2026-09-03
**Method:** every issue traced to a specific mail via the Gmail API (sent folder and his replies), not to the hub's "asked" column. That column counts a doc or a sheet row as "asked"; this document does not.

---

## The three SSI mails that exist

Searching the entire sent folder for anything touching SSI, its layers, or its inputs returns **three** mails to Rohit sir on the subject, plus two tangential ones:

| # | Sent | Subject | Covers |
|---|---|---|---|
| **M1** | **2026-08-02 13:37** | *A few quick questions for Sentiment Layer 3 CFTC panel* | 6 numbered Layer 3 questions |
| **M2** | **2026-08-02 15:36** | *regime doubts* | HY OAS backfill, CNN Fear & Greed fix, regime-history bridge for Ahil |
| **M3** | **2026-08-04 19:40** | *CTFC grid results , SQUEEZE , LIQUIDITY EXIT thresholds for signoff* | Tests 3–4 grids for sign-off |
| — | 2026-07-22 23:29 | *Re: hi Divyanshu - I need this done as of two days ago…* | conviction engine, one SSI aside |
| — | 2026-08-27 20:37 | *Re: Making Claude more consistent with Payload…* | Claude prompt, not SSI |

## His four replies

| # | Received | Subject | What it did |
|---|---|---|---|
| **R1** | **2026-08-02 16:35** | *Re: A few quick questions for Sentiment Layer 3 CFTC panel* | Answered 5 of M1's 6 questions outright, made Q3 conditional, **and raised 7 new Sentiment items of his own** |
| **R2** | **2026-08-06 05:28** | *Re: regime doubts — answers on all three, plus portfolio/regime handoff (Ahil cc'd)* | Answered all three of M2's, confirmed the backfills, added the ceiling-table review |
| **R3** | **2026-08-04 15:58** | *Re: CTFC grid results , SQUEEZE , LIQUIDITY EXIT thresholds for signoff* | **Declined** to sign off either pattern in §6 |
| **R4** | **2026-08-24 23:17** | *Re: CTFC grid results…* | Re-opened it over the CFTC data break; ends *"let me know if you agree with all of the below"* — **still unanswered by us** |

---

## Layer 1 — 40% of the composite (AAII 30 / NAAIM 35 / Put-Call 20 / CNN 15)

| # | Issue | Mailed? | Answered? | State |
|---|---|---|---|---|
| L1-1 | **NAAIM feed withdrawn.** 35% of the layer. Last print 2026-07-29, now 36 days old and dropped by the staleness cap, so Layer 1 has run on 3 of 4 every day since. Membership ~$300/yr individual, ~$600/yr firm | **NO — never mailed.** Written into `SIGNOFF.md` item 8 and sheet row 142 only | — | **OPEN, and never actually put to him in a mail** |
| L1-2 | **CBOE put/call has a 284-day hole: 2019-10-04 → 2020-07-14.** The only gap over 5 days in a 5,550-row series, and it covers the entire COVID crash. Layer 1 ran at its bare 3-of-4 minimum throughout; for 2020-06-09 → 2020-07-08 it fell below the floor and those 21 sessions have no SSI value at all. CBOE stopped publishing the file; CNN's replacement starts July 2020; the documented fill is the paid Equibles API and no key is set | **NO — found 2026-09-03** | — | **OPEN** |
| L1-3 | **Put/Call absent from Layer 1 entirely** on prod — never wired into the config or the pull, so the remaining three weights were silently renormalised (AAII 37.5% against a spec 30%) | He raised it — R1, and sheet rows 24/35 | Implicitly: fix it | **FIXED on dev** |
| L1-4 | **% above 200DMA was being scored inside Layer 1**, not merely displayed there, so every historical `layer1_score` before 2026-08-02 was contaminated | He raised it — R1 ("% Above 200DMA sitting in Layer 1 instead of Layer 2"), sheet rows 23/37 | Implicitly: move it | **FIXED**, history rebuilt |
| L1-5 | **CNN Fear & Greed was the wrong index** (crypto proxy) for 974 rows, and had no history before 2018 | **YES — M2** | **YES — R2**: *"Good job on the backfills; your sanity figures are right"* | **FIXED + signed off** |
| L1-6 | **Staleness constants defined but never imported into scoring.** Carried-forward prints counted at full weight; a flat 5-day forward fill applied regardless of cadence | He raised it — R1 §4, sheet rows 43/44 | Caps are ours to set under sheet row 73 | **FIXED** — 8/3/30 + per-signal penalties (Test 21) |

**Layer 1: 6 issues. 1 mailed and answered. 3 he raised himself. 2 never communicated at all — and those two are the ones that still bite.**

---

## Layer 2 — 35% (McClellan, NH share, HYG/LQD, SKEW, VIX ratio, % > 200DMA)

| # | Issue | Mailed? | Answered? | State |
|---|---|---|---|---|
| L2-1 | **`pct_above_200dma` only existed from 2020-01-02**, so Layer 2 ran on **5 of its 6 signals for every date before 2020**. The 2026-08-07 status doc recorded this backfill as done with 2,968 rows from 2014; the file had 1,643 rows from 2020 and always had | **NO — found 2026-09-03** | — | **FIXED today** (3,186 rows from 2014-01-02) |
| L2-2 | **McClellan carried 16 exact-zero artefacts** — missing `net_advances` was `fillna(0)`-ed straight into the EMA | **NO — found 2026-09-03** | — | **FIXED today** |
| L2-3 | **The confirm count blended directions.** Header read "3/6 confirmed" while the three ticked signals pointed different ways; the rule is 2 of 6 the *same* way | Sheet row 39 only | — | **FIXED** — now "2 long / 1 short of 6" |
| L2-4 | **The confirm basis is still not uniform.** Four rows vote on the z-score norm, `hyg_lqd` votes on a percentile, `vix_ratio` on neither. A reader cannot tell which rule fired on which row | Sheet row 40 only. Marked *Completed* in the sheet — **it is not** | — | **OPEN** |
| L2-5 | **DBMF Beta and CNN F&G were showing as Layer 2 confirm votes** — one is Layer 3, one is Layer 1, neither is among the documented six | He raised it — R1 §1, with the right question: display-only or feeding the gate? | Implicitly: remove | **FIXED** — the six votes are now correct |
| L2-6 | **`min_confirmed = 2` and `gate_z_min = 0.5` have never been validated.** Test 22: the production cell fires on 50.2% of days with a **41.25%** 3-month hit rate and a **−1.20%** mean — worse than doing nothing | **He flagged it himself** in R1: *"the Layer 2 z > 0.5 confirmation threshold, which is also still unvalidated"*. The test has since run; **the result has never been mailed to him** | — | **OPEN — and we owe him the number** |
| L2-7 | **Layer 2's role**: hard gate or sizing overlay? | **NO — never asked** | — | **OPEN** |
| L2-8 | **VIX inside Layer 2** (open-questions Part 8) — currently waived | **NO — never asked** | — | **OPEN** |

**Layer 2: 8 issues. None ever mailed by us. 2 he raised. 4 still open, one of which the sheet wrongly marks Completed.**

---

## Layer 3 — 25% (DBMF beta + three COT series)

| # | Issue | Mailed? | Answered? | State |
|---|---|---|---|---|
| L3-1 | **"CFTC Layer Status: CONFIRMED" was ambiguous** — it meant the file arrived, not that a pattern fired | **YES — M1 Q1** | **YES — R1: "Split it. Two separate fields, data freshness and pattern status."** | **FIXED** |
| L3-2 | **Should SQUEEZE / LIQUIDITY EXIT be shown as flags?** | **YES — M1 Q2** | **YES — R1: "Yes, show them. Layer 3 panel plus headline banner plus Overwatch ping — option B. Display and alert only, not sizing"** (sizing stays with Layer 4, *"a Layer 3 pattern touching size would double-count"*) | **Answered — build allowed, thresholds are the blocker** |
| L3-3 | **Which FM/RM thresholds go to production?** | **YES — M1 Q3, then M3 with the grids** | **NO. R1 made it conditional** (*"send the results and I'll sign off"*), **R3 declined both** on 4 Aug, **R4 re-opened** it on 24 Aug over the data break | **OPEN — the single longest-running SSI question** |
| L3-4 | **What should users see Mon–Thu while COT is pending?** | **YES — M1 Q5** | **YES — R1: "Yes, be explicit"**, with his own wording | **FIXED** |
| L3-5 | **What else belongs on the panel?** | **YES — M1 Q6** | **YES — R1**: add gross-net divergence; plain English only if template-filled from the flag values, never generated | **FIXED** |
| L3-6 | **Is COT indexed to the Tuesday position date or the Friday release?** If Tuesday, the fill expires before Friday and Layer 3 goes null every Wed/Thu | **He asked US** — R1, 2026-08-02, verbatim: *"a 5-day fill expires before the next Friday print, so Layer 3 would go null every Wed/Thu… Worth checking whether that's been happening."* **We never replied** | — | **He was right. It had been happening. FIXED today** — availability and age now both measured from the release date. Sheet row 45 still reads *Waiting for Input*, which has it backwards: he was waiting on us |
| L3-7 | **Look-ahead in the same line of code.** Because selection was on the observation's own date, a Tuesday COT value was in use from Tuesday — three days before publication. Every historical Wed/Thu Layer 3 value used data the market had not seen | **NO — found 2026-09-03**, same root as L3-6 | — | **FIXED today** |
| L3-8 | **The CFTC Consolidated line changed definition on 2023-05-02**, so every pre-2023 value was 5× off and rolling percentiles spanning the seam were meaningless | **He raised it** — R4, 24 Aug, with his own charts and a June gap report | We fixed it 24–25 Aug and restated to E-mini equivalents. **His closing question, "let me know if you agree with all of the below", is still unanswered by us** | **FIXED, reply owed** |
| L3-9 | **LIQUIDITY EXIT cannot fire as written.** Its `RM_pct < 30` leg covered 49.7% of weeks before 2023-05-02 and **0.0%** after; last fired 2023-03-28 | **NO — never mailed** | — | **OPEN — needs a respec, not a threshold** |
| L3-10 | **The contrarian inversion on Fast Money has never been validated.** `invert=True` treats a low FM percentile as bullish. The regression he asked for now exists: **p = 0.295 / 0.216 / 0.533 / 0.777, R² ≤ 0.0015** — no detectable relationship | Sheet row 42 only. **The result has never been mailed** | — | **OPEN — we owe him the number** |
| L3-11 | **CFTC before 2006 does not exist.** Sheet row 75 asks for a rebuild from 2003 so 2008 enters the sample; the TFF report begins in 2006, and with a 156-week window the first rankable week is 2009-06-02 | Sheet row 75 is his ask; **our answer has never been mailed** | — | **OPEN — three options, all change what "percentile" means** |
| L3-12 | **DBMF only starts 2019** (fund inception), so Layer 3 runs on 3 of 4 before then | **NO** | — | Structural, disclosed in the data-health table |

**Layer 3: 12 issues. 5 mailed, 4 of those answered cleanly. 1 is a question he asked us a month ago that we never answered — and it was correct. 4 never communicated.**

---

## Layer 4 — regime multiplier (not a scored layer)

| # | Issue | Mailed? | Answered? | State |
|---|---|---|---|---|
| L4-1 | **`vix_bypass` was true while Combo B was inactive**, so the C++ sizing model forced `size_mult = 1.0` and discarded the SSI multiplier on ordinary days | He raised it — sheet row 90, tagged RUNIC CRITICAL | — | **FIXED and verified live on prod** (`vix_bypass: false`) |
| L4-2 | **The SSI multiplier was missing from the ceiling table**, and the Runic page showed SSI 1.00× in one panel and 1.20× in three others | **He raised it** — R2, 6 Aug: *"MISSING ROW: the SSI multiplier… we don't know whether portfolio_service reads it or what value arrives"* | He asked for it to be added | **Partially addressed — owes him the completed row** |
| L4-3 | **Historical rows carried today's regime.** `build_regime_block()` takes no as-of date, so a 2015 row reported 2026's VIX/trend/credit labels | **NO — found 2026-09-03** | — | **FIXED today** — historical rows return `available: false` |
| L4-4 | **The per-dimension multiplier table is v1 illustrative priors, not production-signed** | **NO** | — | **OPEN** |
| L4-5 | **The VIX ladder needs redesigning** — his own spec produces 32.5% equity in a crisis and a 104% ceiling in calm markets | **He raised and analysed it himself** — R2, proposing a U-shaped ladder | He proposed; we have not responded with an implementation | **OPEN — his design, our build** |

---

## Cross-layer

| # | Issue | Mailed? | State |
|---|---|---|---|
| X-1 | **The stored history was a 21 July vintage** and carried **421 weekend rows** with real SSI values | NO — found 2026-09-03 | **FIXED** — 2,935 rows, single vintage, trading days only |
| X-2 | **`margin_debt` was FRED `MDSP`** — mortgage debt service as a share of disposable income, published under the name margin debt. Test 21's margin-debt row is void | NO — found 2026-09-03 | **FIXED** (not scored, so no published number moved) |
| X-3 | **`/macro/ssi/history` capped at 90 rows**, which would have silently truncated any multi-year study | NO | **FIXED today** |

---

## Tally

| | Count |
|---|---|
| Layer issues identified in total | **34** |
| **Mailed to him by us** | **6** — all of them M1's numbered Layer 3 questions, plus the CNN/HY backfills in M2 |
| **Answered by him, clearly** | **5** (M1 Q1, Q2, Q4, Q5, Q6 in R1) **+ 3** in R2 |
| **Mailed and still unanswered** | **1** — the FM/RM thresholds (M1 Q3 → M3 → declined R3 → re-opened R4) |
| **He raised, we fixed** | **7** |
| **He asked us and we never answered** | **2** — the COT Tuesday-vs-Friday question (2 Aug) and *"do you agree with all of the below"* (24 Aug) |
| **Never communicated to him in any form** | **12** |
| **Recorded in a doc or the sheet but never mailed** | **6** — including NAAIM, which is 35% of Layer 1 and the most consequential open item |

**The pattern worth naming:** of 34 layer issues, six were ever put to him in a mail, and he answered five of those within three hours on the same day. He is not the bottleneck on anything he has actually been asked. The genuinely open items are open because they were written into `SIGNOFF.md` or the todo sheet — artifacts he does not read as a queue — rather than sent to him.

And the single most useful thing in this whole register: **on 2 August he diagnosed the Layer 3 Wed/Thu dropout from first principles, told us to check whether it was happening, and we never replied. It was happening. It is fixed today.**

---

## Security note, unrelated to the layers

The API key was sent to Ahil in plain text by email on **2026-09-03 15:27** (*Re: SSI Endpoints for Backtests*). It now sits in two mailboxes and Gmail's index. The repo's own rule is that the key moves over a secure channel and never through mail. Worth rotating it and re-sending over WhatsApp.

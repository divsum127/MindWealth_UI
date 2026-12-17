# Meeting brief: Rohit, Wed 25 Nov 2026

## Index

| # | Section | What is in it |
|---|---------|---------------|
| 0 | [Top 8 talking points](#0-top-8-talking-points) | Open with these: delay, prod merge, regression suite |
| 1 | [Issues register](#1-issues-register) | Every issue Rohit raised or we found, with date found and state |
| | [1.1 Fixed (29)](#11-fixed-on-dev) · [1.2 Pending, our side (23)](#12-pending-our-side) · [1.3 Pending on Rohit (11)](#13-pending-on-rohits-doubts-or-decisions) · [1.4 Pending from Ahil (6)](#14-pending-from-ahil) | |
| 2 | [SSI (Sentiment Super Index)](#2-ssi-sentiment-super-index) | Fixes, numbers, item 23, open items, NVDA |
| | [2.1 Fixed](#21-fixed-all-on-dev-only) · [2.2 Numbers](#22-numbers-read-from-ssidb-today-5y-percentile) · [2.3 Item 23 study](#23-item-23-study-daily-vs-weekly-done-24-nov-no-engine-change) · [2.4 Left open](#24-left-open) · [2.5 NVDA](#25-nvda-20-23-nov-users-question) | |
| 3 | [Macro engine](#3-macro-engine) | Status, his 12 Nov answers (held), doubts |
| | [3.1 Status](#31-status) · [3.2 His 12 Nov answers](#32-his-12-nov-answers-and-16-nov-built-no-held) · [3.3 Doubts](#33-doubts-and-questions-to-put-to-him) | |
| 4 | [Runic proactive scan agent](#4-runic-proactive-scan-agent) | What he asked, what we built, logic, parameters, gaps |
| | [4.1 Ask](#41-what-he-asked-whatsapp-15-nov-w40-w49-w50) · [4.2 Built](#42-what-we-built) · [4.3 How it works](#43-how-it-works-all-values-read-from-the-code) · [4.4 Tests](#44-test-results) · [4.5 Current cards](#45-what-it-shows-now-read-from-scan_findings-24-nov-run-data-to-23-nov) · [4.6 Known gaps](#46-known-gaps-say-these-before-he-finds-them) | |
| 5 | [Chatbot / AI Analyst](#5-chatbot--ai-analyst) | False-confession fix, reports, test batteries, today's golden failures |
| | [5.1 MSFT/META](#51-msftmeta-false-confession-w53-24-nov) · [5.2 Reports](#52-reports-verified-w54) · [5.3 Batteries](#53-test-batteries) · [5.4 Other fixes](#54-other-chatbot-fixes) · [5.5 Golden failures](#55-two-failures-in-todays-golden-run-do-not-hide) | |
| 6 | [Mobile](#6-mobile-w52-go-through-every-page-on-ios-and-android) | U1-U10 fixed on dev only; 6.1 issues and fixes ranked, 6.2 data issues left |
| 7 | [His questions since ~5 Nov](#7-his-questions-since-about-5-nov-with-our-answer-and-status) | Our answer and status per question |
| | [7.1 WhatsApp](#71-whatsapp) · [7.2 Email](#72-email) · [7.3 Sheet tabs](#73-from-the-sheet-tabs-open-items-he-is-still-owed) | |
| 8 | [Decisions we need from him](#8-decisions-we-need-from-him) | 10 decisions, each with context, his own words (date, channel, mail id) and a `/refer` verdict |
| | [8.1 SSI](#81-ssi-cot-layer-3-weight-in-ssi-keep-summed-in-or-let-it-only-veto) · [8.2 SSI](#82-ssi-adopt-design-4-for-longs) · [8.3 MACRO](#83-macro-d-and-g-as-flags-nfci-vote-b-leads-cot-as-of-close-d-confirmed-card) · [8.4 MACRO](#84-macro-move-the-nightly-macro-run-after-the-1600-et-close) · [8.5 MACRO](#85-macro-cape-which-percentile-window-and-a-better-measure) · [8.6 REPORTS](#86-reports-the-3-longs-listed-below-their-stop-vgt-bdgito-wpmto) · [8.7 DATA](#87-data-dram-w27) · [8.8 PLATFORM](#88-platform-prod-merge-plan-and-date) · [8.9 PLATFORM](#89-platform-migration-to-mindwealthco-and-hostinger) · [8.10 OTHER](#810-other-bombay-26-30-nov-w51) | |
| 9 | [Our commitments](#9-our-commitments-divyanshu-to-fill-before-or-during-the-call) | Blank table for Divyanshu; 9.1 process commitments |
| 10 | [Call agenda: SSI, thresholds, all outstanding issues](#10-wednesday-evening-call-agenda-a-ssi-b-macro-thresholds-c-all-outstanding-issues) | Completeness audit, 18+ SSI doubts, 17 threshold rows, 29 other items |
| 11 | [Do not raise: verified closed](#11-do-not-raise-items-verified-closed-or-answered) | 15 closed items |
| - | [Source notes, not verified](#source-notes-and-what-i-did-not-verify) | What was not checked |

**Before the call, fill:** prod-merge plan (section 0), Bombay answer W51 (section 7.1), commitments (section 9).

For Divyanshu, to walk Rohit through live. Built 25 Nov from the job-status files, the "mindwealth todos" sheet (read-only), Rohit's mails since 5 Nov, the code and the databases. Every number says where it comes from.

**Where things run.** **DEV** = UI :8514, API :8507 (all the Nov work). **PROD** = UI :8512, API :8506. Read-only check today: the prod clone is at `59e351294`, dated **2026-08-20**, branch `chatbot-prod`. **Nothing from 5-25 Nov is on prod.**
On dev: 367 changed or untracked paths in the working tree and 4 commits not pushed (`git log origin/chatbot-dev..chatbot-dev`, e.g. `8e5ed92db` Runic proactive scan). So "done" below means **done on dev**.

---

## 0. Top 8 talking points

| # | Point | Evidence |
|---|---|---|
| 1 | **Own the delay.** His 24 Nov words: "IF I DONT HAVE A RELIABLE PLATFORM END OF THIS WEEK, ITS ALL OVER" and "things are not getting pushed onto dev, old issues resurfacing, things are breaking" (sheet W55). He is right on the facts: prod has run the 20 Aug code for 97 days and most replies are still unsent. Say it first, plainly, then show what changed. | W55; prod HEAD `59e351294` (20 Aug); PROD_QUEUE: 55 blocks pending |
| 2 | **The MSFT/META chatbot scare (W53) was a real bug, but not what the bot claimed.** His first answer was correct (I checked the numbers against signal files and raw prices). The next reply, a dispute, was answered from chat history with the data stripped, so the bot "confessed" to fabricating. Fixed on dev, with tests. **Prod has the same flaw** (logic unchanged since April). | Job status 24 Nov entry 6; `chatbot/prior_turn_guard.py`; `tests/test_prior_turn_guard.py` (35 tests) |
| 3 | **New regression test suite so old issues cannot come back unseen.** Three tiers: *fast* (pre-commit, 134 tests, 22 s), *golden* (dev API plus data, 15 checks, 9 s), *live* (chatbot battery of 23 sessions / 32 messages, about $3). Plus a 21-session conversation suite (21/21). The nightly cron runs the free tiers only. | `tests/regression/README.md`; ran **fast: 134 passed** and **golden: 13 pass, 2 fail** today (the 2 fails are real, see 5.5) |
| 4 | **SSI: engine and data fixed on dev, five decisions or tasks left.** NAAIM back after 96 days, AAII from StockCharts checked, every input on the Fri 20 Nov close. 20 Nov = **8.0th percentile** (was 14.4). Open: COT Layer 3 weight, design 4, page display items. | Section 2; `ssi.db` read today |
| 5 | **Macro: his 7 Nov "wrong levels" complaint was right.** The nightly runs at 13:00 ET, before the close. Dropped the unfinished bar; CAPE now re-scraped nightly (36.4). The run time itself is **still wrong** and needs his OK to move. | W32; golden test fails today: Runic ran 2026-11-24T13:01-05:00 |
| 6 | **Runic proactive scan agent (his 15 Nov ask) is live on dev.** Scans 656 series nightly with no hand-defined patterns, publishes at most 2 new cards a week. Tab "RUNIC NOTICED". | Section 4; `src/macro_intelligence/engine/proactive_scan.py` |
| 7 | **Prod merge plan:** `[Divyanshu to fill: merge date, order (core / UI repo / Nuxt), who pushes, rollback]`. Prod DB steps already listed (SSI history rebuild, CFTC rebuild, CPI clean-up) in `docs/merge_readiness_checklist_20261025.md` and `dev_to_prod_migration_todos.md`. | He asked "what's the plan on merging" on 29 Oct (macro_tasks 7c), unanswered |
| 8 | **Decisions we need from him today, and a hard date:** Hostinger plan expires **29 Nov** (renewal declined 22 Nov), and mindwealth.co still serves the old WordPress site, so the alert link 404s. List in section 8. | Job status 24 Nov entry 4; `docs/rohit_reply_migration_alert_hostinger_draft_20261124.md` |

---

## 1. Issues register

Every issue Rohit raised or we found since about 5 Nov, with **when it was found, by whom, and where it stands**. Four buckets: fixed, pending on us, pending on Rohit's doubts or decisions, pending on Ahil.

- **"Fixed" means fixed on dev (:8514 / :8507). Prod (:8512 / :8506) is still the 20 Aug code, so none of these is live there.**
- IDs: `W#` = row in the sheet tab `latest_wttsp_tasks_oct_nov`; `[1e]`, `[10]` etc. = `macro_tasks`; `ssi [n]` = `ssi` tab; `cot [n]` = `cot_items_17_23`. "Detail" points to the section of this brief.
- "Found" = date Rohit wrote it (WhatsApp or mail) or the day we hit it. Where the sheet gives no date I say so rather than guess.

| Bucket | Count | Meaning |
|---|---|---|
| [1.1 Fixed](#11-fixed-on-dev) | 29 | Done and checked on dev |
| [1.2 Pending, our side](#12-pending-our-side) | 23 | Nothing needed from Rohit, we have not finished or started |
| [1.3 Pending on Rohit](#13-pending-on-rohits-doubts-or-decisions) | 11 | Waiting for his answer or decision |
| [1.4 Pending from Ahil](#14-pending-from-ahil) | 6 | Ahil's action |

### 1.1 Fixed (on dev)

| # | Issue | Found | Fixed | Detail |
|---|---|---|---|---|
| F1 | Korean names: target % wrong ("146.14%", correct +4.41%) | 5-6 Nov, Rohit (W1) | dev | 5.4 |
| F2 | BDGI.TO "system data stale" message | 5 Nov, Rohit (W2) | 5 Nov | 5.4 |
| F3 | Combo C false fire | Rohit (W22), before 5 Nov | 5 Nov | 3.1 |
| F4 | HY chip said RARE at 329 bps; he wants the SD value shown | 6 Nov, Rohit (W4) | dev, date not recorded | 7.1 |
| F5 | CBOE SKEW 160 should read as complacency | 6 Nov, Rohit (W8) | label done; "info only" confirmed by his 24 Nov mail | 2.1 |
| F6 | AAII proxy (asked three times) | 6 Nov, Rohit (W19) | 24 Nov: StockCharts `!AAIIBULL/BEAR`, -8.90 = aaii.com | 2.1 |
| F7 | NAAIM missing for 96 days (26 Aug to 18 Nov) | 24 Nov, us (input audit for W30) | 24 Nov: StockCharts `!NAAIM` | 2.1 |
| F8 | Not every SSI input on the Fri 20 Nov close; error strings on the Sentiment page | 23 Nov, Rohit (W30) | 24 Nov: 13 of 13 inputs live, 0 error strings | 2.1 |
| F9 | SSI multiplier mismatch (1.00x vs 0.80x) | Nov, us (SSI checks for W30) | 24 Nov | 2.1 |
| F10 | Runic SSI panel said NEUTRAL while the engine was long (20 Nov) | 23-24 Nov, us | 24 Nov | 2.1 |
| F11 | "SSI: Not provided" in the nightly Claude report, two months | 12 and 17 Nov, Rohit (W38) | fixed in core repo by 24 Nov; **verified 25 Nov**: the 24 Nov report (written 25 Nov 01:53 UTC) shows SSI -0.458, 19.6th pct, no "Not provided" | 2.1 |
| F12 | Q1 HYG/LQD scored on level (tracks duration) | 21 Oct, Rohit (item 3) | scored on 4-week change | 2.1 |
| F13 | Q2 CNN Fear and Greed fixed bands; VIX/VIX3M sign | Oct, Rohit (Q2) | plain z, cap +/-3; sign flipped | 2.1 |
| F14 | Separate daily / weekly / total SSI scores | Oct, Rohit (date not recorded) | stored since 2015, served by API | 2.1 |
| F15 | Low-n rule (<8 episodes is not a fail) | 7 Nov, Rohit | dev | 2.1 |
| F16 | Macro levels "wrong / rubbish" (CAPE above 40, VIX/VXTS intraday) | 7 Nov, Rohit (W32) | 24 Nov: unfinished bar dropped, CAPE re-scraped (36.44). **Run time still open: 1.3 Q2** | 3.1 |
| F17 | CAPE staleness limit 7 days | with W32 | 24 Nov: limit now 1 day | 3.1 |
| F18 | CURRENT column had no units; "how do you get 0.1%?" for CPI | 21 Nov, Rohit (W47) | 24 Nov | 3.1 |
| F19 | CPI surprise definition; consensus 0.2 vs 0.3 | Nov, Rohit (W29) | answered: actual minus consensus, stored 0.3 is right | 3.1 |
| F20 | D and D-confirmed episode tables | 16 Nov, Rohit | rebuilt by 24 Nov (11 and 27 episodes). **Reply unsent** | 3.1 |
| F21 | Macro alert link returns 404 | 24 Nov, us (migration check) | link default now the dev URL; **domain move is 1.3 Q10** | 3.1 |
| F22 | META chat: no ladder, E(R) or R/R | 11 Nov, Rohit (W23) | 11 Nov | 5.4 |
| F23 | SFTBY shown as "#2 BUY" (label only, it is a short) | 19 Nov, Rohit (W28) | dev. **Reply unsent** | 5.4 |
| F24 | Chatbot "confessed" to fabricating the MSFT/META analysis | 24 Nov, Rohit (W53) | 24 Nov: prior-turn guard, 35 tests. **Prod has the same flaw** | 5.1 |
| F25 | "Data as of" showed Sunday 22 Nov | 24 Nov, Rohit (W56) | 24 Nov: now last trading bar (Fri 20 Nov) | 5.1 |
| F26 | `exit_fired` rows listed as open | 24 Nov, Rohit (W57) | 24 Nov | 5.1 |
| F27 | AI Analyst quoted a stale price (META 560 vs market 601) | 23-24 Nov, Rohit (W59) | 24 Nov: live price check, 1% rule | 5.4 |
| F28 | Mobile pages broken or capped on iOS / Android | 24 Nov, Rohit (W52) | U1-U10 on dev, last commit `59e4255` | 6 |
| F29 | Our own regression runs found: conversation bug (macro question with history answered "no macro data"), first 19-question battery failed 4 | Nov, us | fixed in `llm_router.py`; batteries now pass | 5.3 |

Not a bug: **W54 "are the signal reports rubbish?"** (24 Nov). 80 of 80 checks match raw prices (section 5.2).

### 1.2 Pending, our side

No answer from Rohit is needed for these.

| # | Issue | Found | State | Detail |
|---|---|---|---|---|
| P1 | **His 12 Nov PART 4 answers not built** (NFCI tiers, D/G flags, COT as-of-close, B leads, D-confirmed card). He asked on 21 Nov (W48) if they were on dev: no | 12 and 16 Nov, Rohit | Not built; reply drafted | 3.2 |
| P2 | **Prod merge of all Nov dev work.** His 29 Oct question "what is the merge plan?" (`[7c]`) still unanswered | 29 Oct, Rohit | Placeholder in talking point 7 | 0 |
| P3 | Unsent replies: SSI 23 Nov, macro PART 4, D / D-confirmed, Hostinger, SFTBY, 9 and 12 Oct items, 5 Nov corrections | since 9 Oct | Drafts exist | 7.2 |
| P4 | W36: adjust stock prices for splits (SOXX 5 Nov) | 10 Nov, Rohit | Not started | 7.1 |
| P5 | W42: Claude report tables must show what is long and what is short | 15-17 Nov, Rohit | Not started | 7.1 |
| P6 | W31: date every report on the front page and in the file name | 25 Oct, Rohit | Not started | 7.1 |
| P7 | W21: session-expired message, make the sign-in link clickable | 24 Oct, Rohit | Not started | 7.1 |
| P8 | W35: does the chatbot have daily VXTS history, +/-0.10 moves, SPX forward returns? | 9 Nov, Rohit | Not answered | 7.1 |
| P9 | W37: site usability (macro page layout, enter an asset on the Conviction page) | 11 Nov, Rohit | Not started | 7.1 |
| P10 | W46: CCC high-yield spread at 11.35 (BCAUOAS) "worth looking at" | 20 Nov, Rohit | Not started | 7.1 |
| P11 | W24: "which 10 variables, how is closest measured?" (5d analogs) | 6 Nov, Rohit | Draft answer, unsent | 7.1 |
| P12 | W25 and `[14]`: threshold pack "never arrived"; resend attachments | 6 Nov, Rohit | Not re-sent | 7.1 |
| P13 | W41: two Loom videos (2:20 mark) | 17 Nov, Rohit | Not watched | 3.2 |
| P14 | W51: "any of you in India 26-30 Nov? Bombay?" | 17 Nov, Rohit | Open, Divyanshu answers | 8 |
| P15 | SSI Sentiment page items 19 and 20 (row reconciliation, raw z on FM and RBSA, "abstains from tally", define CONFIRMED) | 19 Oct, Rohit | API ready, page work left | 2.4 |
| P16 | Unrun SSI studies (per-input threshold and window re-tests) | 16 Oct call (C1016-A15) | Not run | 2.4 |
| P17 | CFTC B/D/E re-test reply owed (no threshold validates on 3y net/OI) | `[1e]`, tested 4 Nov | Reply not sent | 7.3 |
| P18 | **Today's SSI row is 26.1th, long off, 0.80x** (24 Nov was 19.6, long on). Cause found (breadth and CTA exposure, see 2.2); tell Rohit before he sees it | 25 Nov, us | Open | 2.2 |
| P19 | Golden check fails: `GRANULES.NS` Long 22 Nov (a Sunday), `today_date` disagrees with raw prices | 25 Nov, us | Not investigated | 5.5 |
| P20 | CSCO FRACTAL TRACK Short 23 Nov listed twice in the 23 Nov Outstanding report (core side) | 24 Nov, us | Not investigated | 5.2 |
| P21 | Runic proactive scan not wired into the chatbot; Nuxt `/macro/findings` on dev only; no out-of-sample test | 25 Nov, us | Known gaps | 4.6 |
| P22 | Sheet rows stale (`cot [23]` still Inprogress though the study ran 24 Nov; most J columns say "reply not sent") | 25 Nov, us | Update rows | 2.4 |
| P23 | Prod itself: old chatbot logic, NEUTRAL badge, no NAAIM fix | 20 Aug code | Fixed only by the merge in P2 | 0 |

### 1.3 Pending on Rohit's doubts or decisions

We cannot finish these until he answers. The question to put to him is in the last column. The ten decisions with full context, his own words and the `/refer` verdict are in section 8 (8.1 to 8.10). D and G flags (old Q5) is **answered** (12 Nov mail), so it is not here; the build is P1.

| # | Issue | Found | What we need from him |
|---|---|---|---|
| Q1 | **SSI Layer 3 (COT) weight** and **design 4** (item 23 study: 12 long episodes, 83% up at 12 weeks vs 73% base; no short edge) | 6 Nov (W9), 23 Nov (W30) | Keep COT summed (93rd pct, risk on; without Layer 3, 20 Nov = 5.6th and today = 15.8th) or make it a veto only? Adopt design 4 for longs? |
| Q2 | **Nightly macro run still at 13:00 ET**, before the close (golden test fails today) | 7 Nov (W32) | OK to move it after the 16:00 ET close (about 16:30)? |
| Q3 | **CAPE percentile window**: expanding since 1881 (36.44 = 96th) vs since 1990 (86th) vs 3y (40th) | 13 Nov (W39) | Which measure, and keep absolute gates (28 / 16 RARE, 32 / 12 EXTREME)? |
| Q4 | **NFCI**: -0.494 reads NORMAL vs the -0.3 gate; new EASY / TIGHT tiers proposed | 12 Nov and `[4.3]`, `[16]` | Is our reading of "keep A's NFCI vote at +/-0.3" right? |
| Q5 | **CFTC thresholds**: none of B/D/E validates | `[1e]`, 4 Nov | Which threshold to recommend; keep B/D/E as flags? |
| Q6 | **CPI consensus feed**: keep Trading Economics live, archive for history? Three-leg replay from Dec 2002 is blocked on a real CPI consensus archive | `[2e]`, `[2f]`, 29 Oct | OK on the feed; the Bloomberg history from his friend |
| Q7 | **DRAM is not in the universe** | 6 Nov (W27) | Which instrument (an ETF, or MU as proxy)? |
| Q8 | **3 longs listed below their stop** (VGT, BDGI.TO, WPM.TO) | 24 Nov, us (W54 check) | Drop, keep or flag? |
| Q9 | **SSI items 17 and 18** (19 Oct mail): vote cutoff sweep waits on "does the tally gate signals?" | 19 Oct, Rohit | His answer |
| Q10 | **Domain migration to mindwealth.co** (old WordPress site still live) and **Hostinger plan expires 29 Nov** (renewal declined 22 Nov) (8.9) | 14, 19, 22 Nov, mails | Cut-over day; keep or drop the old site; renew until then? |
| Q11 | **NAAIM paid feed** ($1,500/yr) | `ssi [13]` | Mostly moot now that StockCharts works; confirm drop. StockCharts terms for automated reads **not reviewed** |

### 1.4 Pending from Ahil

| # | Issue | Found | State |
|---|---|---|---|
| A1 | W45: Google doc of every entry and exit rule, wanted Friday | 20 Nov, Rohit | **Overdue** |
| A2 | W44: NVDA quarterly FRACTAL TRACK short "confirmed 17 Nov": how? | 18 Nov, Rohit | Waiting |
| A3 | W43: best measure of indiscriminate selling | 18 Nov, Rohit | Waiting |
| A4 | W34: test P on S&P 500 constituents as they stood each year | 8 Nov, Rohit | Waiting |
| A5 | `[3c]` C++ JSON forward fields on a no-combo day (written null on dev; Ahil to review) | 29 Oct, Rohit | Waiting |
| A6 | AWS card: Ahil to use his own card | 16 Nov, Rohit mail | Check |

---

## 2. SSI (Sentiment Super Index)

### 2.1 Fixed (all on dev only)

| Item | What changed | Evidence |
|---|---|---|
| **NAAIM missing for 96 days** | Restored from StockCharts `!NAAIM` (free, no login). 26 Aug to 4 Nov backfilled from the chart (approximate, worst fit error 0.12); 11 Nov 72.90 and 18 Nov 51.22 exact. | Job status 24 Nov entry 2; `src/sentiment_superindex/data/stockcharts.py`; `tests/test_ssi_stockcharts_sources.py` (9 pass) |
| **AAII from StockCharts (asked three times)** | Tested. `!AAIIBULL` 33.30, `!AAIIBEAR` 42.20, spread **-8.90**, same as aaii.com's 19 Nov -8.8889. Used as fallback when the Thursday survey is missing. | same entry |
| **All inputs on the Fri 20 Nov close** | Audit: every daily input dated 20 Nov, AAII 19 Nov, NAAIM 18 Nov, COT 17 Nov (released 20 Nov). 13 of 13 scored inputs live, no excluded input. | same entry |
| **Sentiment error messages gone** | API scan of positioning, summary, multiplier and regime found 0 error, unavailable, expired or stale strings. | same entry |
| **1.00x vs 0.80x multiplier mismatch** | `read_ssi_multiplier()` returned the long-leg size, not the gate multiplier. Now one multiplier everywhere. | `json_writer.py`; golden test "one SSI multiplier" passes |
| **"SSI: Not provided" in the nightly Claude report (W38)** | Root cause: no SSI block ever reached the Claude payload, for two months. Fixed in the core repo (`send_email.py`, `constant.py`). **Verified 25 Nov:** the Claude report dated 24 Nov (written 25 Nov 01:53 UTC) now has the SSI block (SSI -0.458, 19.6th percentile, long True, daily -0.948, weekly -0.195) and no "Not provided" text. | Job status 24 Nov entry 3 and entry 9; `tests/test_regime_context.py` (4 new) |
| **Q1 HYG/LQD** | Scored on its **4-week change**, not the level. The level tracks bond duration (daily changes correlate -0.85 with TLT, -0.22 with HY). Late Sep, HY widened about 270 to 310 bp while the ratio rose. | `docs/ssi_validation/rohit_21oct_item3_hyg_lqd/` (chart plus CSV) |
| **Q2 CNN Fear and Greed, VIX/VIX3M** | Fixed bands removed, plain z with a +/-3 cap. VIX/VIX3M sign flipped so backwardation = long. | `superindex.py`; `tests/test_ssi_spec_alignment.py` |
| **NEUTRAL badge on the Runic SSI panel** | The summary endpoint used the level only; the engine also fires long on the 5y percentile. 20 Nov was long but showed NEUTRAL. Now one rule. Prod `:8506` still says NEUTRAL (23 Nov, 16.5th). | `api/services/macro_service.py` `_ssi_posture`; `tests/test_ssi_summary_posture.py` |
| **SKEW (19 Oct item 22)** | Information only, out of score and tally; high reading labelled "complacency, risk-off prone". A bearish 10% score was tried on 24 Nov and **reverted** after his "per my email" message. | `SSI_CONFIG.yaml` `info_only_inputs`; sheet W8 |
| **Separate daily / weekly / total scores** | Stored since 2015, served by `/ssi/summary` and `/history`. | `superindex.py split_scores` |
| **Low-n rule** | 7 Nov: under 8 episodes is not a fail; 3 is OK, show analogs with a low-n flag. | `docs/memory/conversations/2026-11-07_whatsapp_rohit.md` |

### 2.2 Numbers (read from `ssi.db` today, 5y percentile)

| Date | Percentile | Layer 2 gate | Multiplier |
|---|---|---|---|
| Fri 20 Nov | **8.0** (14.4 before Q1 + Q2) | CONFIRMED | 1.20x |
| Mon 23 Nov | 19.5 | CONFIRMED | 1.20x |
| Tue 24 Nov | 19.6 | CONFIRMED | 1.20x |
| **Wed 25 Nov (today's dev row)** | **26.1** | **UNCONFIRMED** | **0.80x**, long signal **not active** |

**Heads-up:** the "long on at 1.20x" message was true 20 to 24 Nov. Today's dev row says long is off (above the 20th-percentile cut) and 0.80x. Do not repeat "long on" without refreshing.

**What a row means.** The row dated 25 Nov was built at 08:04 UTC on 25 Nov, so its daily inputs are the **Tue 24 Nov close** (CNN is 25 Nov). Weekly inputs are old: AAII 19 Nov, NAAIM 18 Nov, CFTC 17 Nov. The 20 and 23 Nov rows hold that day's own close.

**Why it moved** (read from `ssi_daily`, level = 0.40 x L1 + 0.35 x L2 + 0.25 x L3):

| Step | Level | Layer 1 | Layer 2 (breadth, VIX, credit) | Layer 3 (CTA, COT) | Main inputs |
|---|---|---|---|---|---|
| 20 to 23 Nov (rebound day, SPX 6910 to 7237) | -0.757 to -0.461 | -0.009 | **+0.298** | +0.007 | NH/NL ratio 0.00 to 0.67, McClellan -46 to -23, VIX/VIX3M 1.16 to 1.04 |
| 24 to 25 Nov row (23 to 24 Nov close) | -0.458 to -0.338 | -0.001 | **+0.099** | **+0.022** | NH/NL 0.67 to 0.92, McClellan -23 to -9.6, **RBSA CTA exposure 0.44 to 0.60** |

- Layer 1 sentiment (AAII, NAAIM, put/call, CNN) did not move: -0.73 to -0.75 throughout. All of the rise is Layer 2 breadth plus, on the last step, CTA exposure rising.
- The last step is **not** a market rebound: SPX fell 0.5% (7237 to 7201). Breadth kept healing and CTAs added exposure while the index slipped.
- Percentile maths reproduces: 20 Nov recomputed 7.97 = stored 7.97 (24 and 25 Nov within 0.1 of stored, window edge).
His expectation was 4th to 5th, max 8-9. The 20 Nov close is 8.0, inside his band. **Without Layer 3** (CTA exposure plus CFTC, not COT alone) it would be 5.6th. Today without Layer 3 is 15.8th.

### 2.3 Item 23 study (daily vs weekly), done 24 Nov, no engine change

3,102 business days, 2015-01-01 to 2026-11-20, long signals at episode level (base: 4w 66.6% up, 12w 73.0% up).

| Design | Long episodes | 4w up | 12w up | 12w avg |
|---|---|---|---|---|
| 1 today's 40/35/25 sum | 25 | 60% | 72% | +3.30% |
| 2 Layer 1 strategic + Layer 2 timing gate | 18 | 56% | 67% | +5.33% |
| 3 as 2 + Layer 3 merged | 17 | 65% | 71% | +4.77% |
| **4 as 2, Layer 3 only a veto** | **12** | **75%** | **83%** | **+8.34%** |

- **Design 4 is best for longs** (83% up at 12 weeks vs 73% base). Low n (12), so say so.
- **No design has a short edge** (e.g. design 3 short 4w right 27.3% vs 33.4% base).
- **COT (Layer 3) has no predictive power** at any horizon when summed in (rank correlations -0.10 to +0.05).
- "Daily" is not short-horizon: Layer 2 also peaks around 8 weeks.
- Source: job status 24 Nov entry 4; output in session scratchpad `item23/`. **Not in the repo**, copy it into `docs/ssi_validation/` if he wants the files.

### 2.4 Left open

| Item | State | Needs |
|---|---|---|
| **Q3 COT Layer 3 weight** | Keep summed (93rd pct, risk on) or move to design 4 (veto only)? | **Rohit** |
| Adopt design 4 | Study done, nothing changed | **Rohit** |
| Items 17 and 18 (19 Oct mail) | 17: vote cutoff sweep waits on "does the tally gate signals?". 18: one shrink, display fix | Rohit's answers (`cot_items_17_23` rows [17], [18]) |
| Items 19 and 20 (Sentiment page display) | Row reconciliation display, raw z on FM and RBSA, "abstains from tally" label, define CONFIRMED | Page work (Parth or Divyanshu); API side ready |
| Unrun studies | Per-input threshold re-tests and window retests from the 16 Oct call (C1016-A15) | Our time |
| Replies not sent | 9 and 12 Oct items, 5 Nov corrections draft, 23 Nov SSI reply (W30 human reply written) | Divyanshu sends |
| Sheet is stale in places | `cot_items_17_23` [23] still says Inprogress with a 5 Nov note, though the study ran 24 Nov | Update the row |
| Prod | Still old: NEUTRAL badge, old inputs, no NAAIM fix | Merge, then rebuild prod `ssi.db` (back up first) |

### 2.5 NVDA 20-23 Nov (user's question)

- NVDA 20 Nov **-14.0%** to 125.53; 23 Nov **+31.5%** to 165.05. SPX -3.7% then +4.7%.
- SSI was long-active on the 23 Nov pre-market row (market-wide extreme fear). It called the market bounce, **not NVDA specifically**.
- NVDA's own signals: FRACTAL TRACK short 18 Nov, DELTADRIFT long stopped 19 Nov (-16%), BASELINEDIVERGENCE long 23 Nov at 165.05 (the last one is from the user's brief; I did not re-check it in the signal files).
- NVDA 23 Nov move is the biggest 1-day rise since May 2003 (Runic speed watch, W49).

---

## 3. Macro engine

### 3.1 Status

| Item | State | Evidence |
|---|---|---|
| **W32 daily close, not intraday** | Fixed on dev: unfinished bar dropped (before 16:20 ET); CAPE re-scraped nightly, now **36.44** (DB held 39.95 on 20 Nov). **Open: the nightly still starts 13:00 ET (18:00 UTC), so the report holds the previous close.** Moving it needs his OK. | Job status 24 Nov entry 6; golden test `test_runic_run_uses_the_daily_close` **fails today**: "Runic ran before the 16:00 ET close: 2026-11-24T13:01-05:00" |
| **CAPE staleness rule** | `cape_max_lag_days` 7 to 1 | same |
| **W47 CURRENT units** | Every value has a unit; VXTS percentile capped 0-100 (a rank of 1.2 printed 120%); CPI shows "+0.10pp surprise (actual 0.4% vs consensus 0.3%)". WTI as a percentage per his ask. | `_fmt_current`, `_fmt_pctile`; sheet W47 Completed 24 Nov |
| **W39 CAPE percentile window** | Answered: expanding full history since 1881 (36.44 = 96th; since 1990 = 86th; rolling 3y = 40th). The brief and chatbot wrongly said "3y", fixed. **Waiting on his pick of a better measure.** | sheet W39 |
| **W29 CPI surprise** | It is **actual minus consensus, headline MoM**. 10 Nov print: actual 0.4, consensus 0.3 = **+0.1**. His own numbers (Oct 0.4, Sep 0.6) match ours. | sheet W29 H note: Trading Economics page |
| **CPI consensus doubt (0.2 vs 0.3)** | 5 Nov we stored 0.2 (that was the TE *forecast*, a pre-release fallback). TE's *Consensus* is 0.3. Stored 0.3 is right. Open: Rohit is asking a friend for Bloomberg consensus history (macro_tasks 2e), and the 10 Dec consensus is a placeholder 0.1 until TE publishes. | sheet W29, macro_tasks 2e |
| **Alert link 404** | `www.mindwealth.co/macro` returns 404: mindwealth.co is still the old Hostinger WordPress/PHP site (A record 191.101.79.86), not the EC2 app. Alert link default changed to the dev URL `http://51.20.53.218:8514/macro` (override `MACRO_SITE_URL`). Domain move is his call. | Job status 24 Nov entries 4 and 6; `tier_alerts.py:125` |
| **D / D-confirmed episode tables** | Rebuilt: D-confirmed 11 episodes, recommended D 27 episodes; D active on the first date of 6 of 11 D-confirmed fires. Reply drafted, **not sent**. | `docs/rohit_reply_macro_part4_dconfirmed_draft_20261124.md` |
| **Combo C false fire (W22)** | Fixed 5 Nov on dev. | sheet W22 Completed |
| **Combo B low-n (W13)** | B still shows when active; below the floor it lists the incidents with no hit rate (3 real episodes). | sheet W13 |
| **Regression after nightly** | Nightly free-tier run (cron 04:30 UTC Tue-Sat) | CLAUDE.md regression table |

### 3.2 His 12 Nov answers (and 16 Nov), **built? No, held**

He answered PART 4 on 12 Nov and D/D-confirmed on 16 Nov. We have not built them and the reply is unsent.

| His answer | Our plan |
|---|---|
| NFCI: "Keep A's NFCI vote at +/-0.3" | New EASY / TIGHT tiers for the NFCI row and E's leg; A's own vote stays +/-0.3. Proposal: EASY RARE <= 15th pct, EXTREME <= 5th; TIGHT RARE >= 85th or 4w rise >= 0.075, EXTREME >= 95th or >= 0.15. **We need to confirm this reading** (draft Q1). |
| D and G as **flags** now, with "Provisional (27 episodes, 56% hit rate vs 32% base)" label on every card | Build |
| COT: read only the report **public at that week's close**; re-derive all past combo fires | Build; F's April 2026 fire comes back (answers W14) |
| **B leads** when it fires (replaces the 6 Aug rule for B) | Build; incident table, no hit rate under the floor |
| 16 Nov: D and D-confirmed as **two separate cards**, D-confirmed labelled Provisional | Build |

Sheet: macro_tasks [16] NFCI = Not started. Two Loom videos he sent 17 Nov (2:20 mark) **not watched yet** (W41).

### 3.3 Doubts and questions to put to him

1. **Move the nightly run after the 16:00 ET close?** (suggested ~16:30 ET)
2. **CAPE:** keep absolute gates (RARE 28 or 16, EXTREME 32 or 12) as the signal and add percentile since 1990 or gap from the 20y median beside it. Which?
3. Is our reading of "Keep A's NFCI vote at +/-0.3" right?
4. CPI: OK to keep Trading Economics live and use an archive for history? (macro_tasks 2e)
5. ~~D and G: adopt as flags now, or wait for Tom?~~ **Answered 12 Nov** ("Yes, both as flags now", mail `1a1cea4da96bf640`, see 8.3). `macro_tasks [10]` still says Pending from Rohit sir and should move.
6. Which CFTC threshold do we recommend after the 1e re-test (no B/D/E threshold validated on 3y net/OI, 57 cells)?
7. 3 longs are listed below their stop in the Outstanding report (VGT, BDGI.TO, WPM.TO): drop, keep, or flag?
8. Resend of attachments that "did not arrive" (macro_tasks [14], Not started; W25 "threshold pack never arrived").

---

## 4. Runic proactive scan agent

> **New to this? Read the plain-language explanation first:** [runic_proactive_scan_explained_simple.md](runic_proactive_scan_explained_simple.md) (from scratch, no coding or finance knowledge needed).

### 4.1 What he asked (WhatsApp 15 Nov, W40, W49, W50)

- 8:58 AM: "a key intention of the runic agent was to find intra and inter asset historical relationships proactively without us needing to define it, and then publish the most interesting one from time to time."
- Example he pasted (Ned Davis): "The Technology sector trailed the S&P 500 by 11.8% over the 21 trading days ending November 5, marking its worst relative drawdown since 2001."
- Wanted "an initial sort that is discerning and all encompassing" before the hard computation.
- 9:02 AM (W49): RV of NVDA vs SOXX, NDX and S&P 500; "fast = change in price / change in time".

### 4.2 What we built

| Phase | What | State |
|---|---|---|
| **Phase 1 prototype** | `scripts/runic_scan_proto/{scan,run_scan,cards,ned}.py`. 710 series (38 tickers + 5 macro variables + 666 pair ratios) in about 9 s. | committed `4467c11af` (chore) |
| **Phase 2 live on dev** | Engine `src/macro_intelligence/engine/proactive_scan.py`; **nightly step**; `scan_findings` table in `runic.db`; API `GET /api/v1/macro/findings`; Nuxt tab **RUNIC NOTICED**; nightly brief section 6 "RUNIC NOTICED". | engine committed `8e5ed92db`; Nuxt `448ec6d`; **not pushed, not on prod** |
| **W49 NVDA speed watch** | NVDA vs SOXX, NDX, SPY on 1/5/10/21/63-day speed in the same tab, with analogs. Watch list, not cards, since no forward edge at the gate. | dev, uncommitted |
| **W50 Tech card + seasonality** | Tech vs S&P gets its own card when it passes the gate; "starting in November" seasonality test on every card. | dev, uncommitted |

### 4.3 How it works (all values read from the code)

**Universe.** About 40 ETFs and indices (sectors, regions, bonds, gold, oil, dollar, Bitcoin, VIX, 10y yield), 5 macro variables (HY, NFCI, CURVE, CAPE, GSR), 7 mega-cap stocks, and **every pair ratio** of the price series. Stocks are paired only with benchmarks (SPY, QQQ, ^NDX, SOXX, SMH, XLK). **656 series live** (710 in the prototype; Phase 2 dropped weekend rows so "21-day" windows are real trading days).

**Stage 1, cheap prefilter.** Per series: 5-, 10-, 21-, 63-, 252-day change, distance below the 1y high and above the 1y low, drawdown from all-time high (single series only), 21-day volatility vs its 1y norm. Needs 8+ years of history.
**Flag rule:** today is in the extreme **1%** of its own history (`PCT_CUT`), **or** is the most extreme reading in **5 or more years** (`MIN_YEARS_SINCE`).

**Stage 2, analog study on flagged items only.**
- **Episodes:** past dates beyond a threshold (the less extreme of today's value and the 2nd/98th percentile), at least **63 trading days apart** (`COOLDOWN`). Today's live episode is excluded.
- **Forward 1M / 3M / 6M** (21 / 63 / 126 trading days) vs the same series' average over all days (the baseline).
- **t-stat** = (episode mean minus baseline mean) / (baseline std / sqrt(n)); **hit** = share of episodes on the same side as the edge.
- **Score** = 0.5 x rarity + 0.3 x min(|t|, 3)/3 + 0.2 x consistency, with rarity = log(1 + years since last as extreme) / log(21), capped at 1, and consistency = (hit - 0.5) x 2. Best horizon wins.
- **Penalties:** fewer than 8 episodes (low-n) **x0.85**, shown with a flag, never dropped (min 3 episodes); cases bunched in fewer than 3 three-year buckets (single-era) **x0.75**; pair ratios not involving SPY rank at x0.85.
- **Publish gate: |t| >= 2.4** on the best of 1M/3M/6M (code constant `T_GATE`; Bonferroni-style cover for picking the best of three). **Note:** the Phase 1 prototype used |t| >= 2; Phase 2 raised it to 2.4.
- **Themes:** findings whose daily changes correlate above **0.6** (or share the same legs) merge into one theme; the card headline prefers a single series or an S&P-relative member.
- **Cadence:** a theme publishes at most once per **28 days**, at most **2 new themes per 7 days**; the rest show QUEUED or SEEN.
- **Timing:** the dev nightly starts mid-session, so the scan cuts the unfinished day (US close 21:15 UTC).
- **Caveat lines on every card:** LOW-N, single-era, "average leans on one case", "edge at one horizon only", "History is context, not a forecast."

### 4.4 Test results

- **Tech vs S&P replay (5 Nov):** XLK/SPY 21-day relative **-14.5%**, worst since Feb 2001 (Ned Davis: -11.8%, S&P IT index). Episodes <= -10%: XLK/SPY 2000-04-11, 2000-09-27, 2001-09-05, 2002-02-19. Against Ned Davis's 10 dates, **5 of 10 matched within about 2 weeks**. The scan ranks "tech vs S&P" as the top theme for that date.
- W50 replay card: SPY/XLK -14.5% in 21 days, since Oct 2001, 5 past cases (LOW-N), S&P/Tech +8.7% over the next 3M vs -0.2% all days; November seasonality +0.1% (up 52% of 27 years).
- Tests: `tests/test_proactive_scan.py` 10 pass (job status); Nuxt panel spec 6 pass.
- Logged-in browser check on dev was **not** done (dev audit login returned 401); screenshots from offline render only.

### 4.5 What it shows now (read from `scan_findings`, 24 Nov run, data to 23 Nov)

| Rank | Card | Numbers | Status |
|---|---|---|---|
| 1 | **Gold fell 22.2% over 63 days**, most extreme since Jul 2013 | 8 past cases; next 1M **+6.2% vs 0.9% base** (t 2.93); no edge at 3M or 6M; also covers GLD/IEF, GLD/TIP etc. | Published (NEW) |
| 2 | **India vs Technology, 40.2% above its 1-year low**, most extreme since Feb 2013 | 3 past cases (LOW-N); next 6M **-22.6% vs -6.0%** (t -2.57); episodes Dec 2018, Sep 2022, Apr 2025 | Published (NEW) |
| 3 | Alphabet vs Technology, 29.0% below 1y high | 6 cases; 1M +6.7% vs +0.4% (t 2.47) | QUEUED (weekly limit) |

Prototype run for 23 Nov showed different top themes (Semis vs Staples 63d -39%, Gold vs HY, India vs S&P): the card set changes as data and the universe change. W49 watch list: NVDA +31.5% on 23 Nov (since May 2003), NVDA/SOXX +15.7%, NVDA/NDX +23.0%, NVDA/SPY +25.6%; the 20 Nov crash NVDA -14.0% (0.26th percentile). 27-30 past cases each, no forward edge at the gate (best NVDA/SOXX 6M t 2.2).

### 4.6 Known gaps (say these before he finds them)

1. **Best-horizon selection bias.** The score picks the best of 3 horizons. The 2.4 gate softens it, it does not remove it (Gold has an edge at 1M only).
2. **Overlapping windows.** 63-day cooldown keeps episodes apart, but baseline windows overlap, so t-stats are optimistic.
3. **No out-of-sample test.** Nothing is validated on data the scan did not see.
4. **Low-n cards** (3 cases) are shown with a flag; the India vs Tech card is one.
5. Not wired into the chatbot yet (macro_context.py was being edited elsewhere).
6. Nuxt `/macro/findings` on dev only.

---

## 5. Chatbot / AI Analyst

### 5.1 MSFT/META false confession (W53, 24 Nov)

- **What he saw:** "I completely fabricated that entire analysis", plus "Data as of 2025-01-22".
- **Root cause (verified):** turn 1 (23 Nov 23:34 UTC) had 40 entry rows and every figure matched signal files and raw closes (e.g. DELTADRIFT 404.89, +19.67%; Sep TRENDPULSE entries -23 to -25%). Turns 2-3 ("you got confused") were routed CONVERSATIONAL and answered from history with the data stripped, so the bot saw its own numbers with nothing behind them. "2025-01-22" does not exist in the code.
- **Not new:** router and history logic unchanged since 18 Aug; **prod has it too**.
- **Fix (dev):** a dispute now triggers an INTERNAL re-fetch of the prior assets and re-checks each number; new `chatbot/prior_turn_guard.py`; stored session prompts refreshed; as-of date now the last trading bar (`chatbot/data_as_of.py`, W56: Sunday 22 Nov to Friday 20 Nov); `exit_fired` rows no longer listed as open (W57).

### 5.2 Reports verified (W54)

20 open signals across the 20 and 23 Nov reports against raw OHLC: **80 of 80 checks match**; signal price = close 12/12. Report CSV = the email's tables. So the reports are not "rubbish". One flag: **VGT, BDGI.TO and WPM.TO are listed while below their nearest stop** (question for him). Also seen: CSCO FRACTAL TRACK Short 2026-11-23 appears twice in the 23 Nov Outstanding report (core side).

### 5.3 Test batteries

- **19-question battery** (dev): first pass failed 4 (SSI read as breadth; count 60 vs 57; misleading message; Claude report not loaded). All pass after fixes: SSI -0.4187 / 14.38, count 57 (49 long / 8 short).
- **Live battery** 23 sessions / 32 messages: 22/23 then 23/23 after the SSI fix; 833K Claude tokens, about $3.13.
- **Conversation suite:** 21 sessions / 40 messages, first run 18/21, then **21/21**. It found a real bug: "what is the macro regime?" in a session with history was routed conversational and the bot said it had no macro data. Fixed in `chatbot/agents/llm_router.py` (10 new tests).
- `/test-chatbot` skill runs these on demand; the nightly cron runs only the free tiers.

### 5.4 Other chatbot fixes

| Item | Fix | Evidence |
|---|---|---|
| **Live price check (W59)** | Bot compared META 560 vs market 601. System 560.84 was the Fri 20 Nov close; the 23 Nov sync finished 22:15 ET so evening answers used Friday. Now checks yfinance live price against ours for every ticker it quotes; if they differ by 1% or more it shows both with dates and computes MTM, stop and target % on the market price. | `chatbot/live_price_check.py`; sheet W59 |
| **SFTBY "#2 BUY" (W28)** | Label bug: the model entry list (Long or Short, ranked by quality score) was headed "Ranked BUY candidates". SFTBY rank 2 is a FRACTAL TRACK Quarterly Short (65.6). No data mismatch. | `chatbot/conviction_context.py`; golden "SFTBY not a BUY" |
| **META open trade (W23)** | META chat was served from the virtual-trading book with no ladder, E(R) or R/R; fixed 11 Nov | sheet W23 |
| **KRW target % (W1)** | The LLM did the arithmetic itself: (227,614 - 213,000)/100 gave "146.14%". Correct: +4.41% vs signal. Now a PRECOMPUTED LEVEL DISTANCES block for every asset. | `build_entry_validation_section`; sheet W1 |
| **System-data-stale message (W2, BDGI.TO)** | fixed 5 Nov | sheet W2 |

### 5.5 Two failures in today's golden run (do not hide)

1. `test_runic_run_uses_the_daily_close`: Runic generated 13:01 ET (the W32 timing issue, still open).
2. `test_outstanding_spot_check_matches_raw_prices`: 1 of 10 rows, `FRACTAL TRACK GRANULES.NS Long 2026-11-22`, `today_date` disagrees with raw OHLC (mtm and price match). Likely an India calendar or date issue; **not investigated**. A 22 Nov signal date is a Sunday.

---

## 6. Mobile (W52, "go through every page on iOS and Android")

- **U1-U10 fixed on dev** (Nuxt `ui-dev`; last one committed `59e4255`). Phone shows the same lists as desktop: Outstanding 97, Claude Shortlisted 6, New Exits 21, All Signal Report 295; **no list capping**, no hidden pagination.
- Bubble chart on phones: 360x400 viewBox plus a tap list of all signals under the chart; Cross-Function Exit `nan` shown as a dash.
- Method: headless Chrome 390x844 and 360x800; vitest 163 pass.
- **Prod (:8512) has none of it.**

### 6.1 Mobile issues found and how each was fixed (biggest first)

Sources: our phone audit of dev :8514 on 8 Nov (390x844 and 360x800), and Rohit's own report from iPhone Safari on prod :8512 (21 Nov, U10). Sheet tab `phone_audit_nov` holds every row. Commits on Nuxt branch `ui-dev`: `1255c62` (U1-U9, 19 Nov), `59e4255` (U10, 23 Nov); neither pushed. Checked in headless Chrome at phone sizes, **not on a real iPhone or Android**.

| Rank | ID | Severity | Page | Issue found | How it was fixed |
|---|---|---|---|---|---|
| 1 | U10 | high | Signals, New Signals | Rohit on iPhone Safari: Surface chart showed an empty scatter cropped on the right and no list of the 10 new signals. The SVG had a desktop 800x480 viewBox with a 420px minimum height, so Safari made it about 700px wide and the card cut it off; new signals all sit at Window Remaining about 100%, in the cut part. Cross-Function Exit also printed "nan". | Phone viewBox 360x400 with smaller bubbles, minimum height removed. Tap list of all signals under the chart (ticker, function, interval, direction, quality, window %), tap opens the detail sheet with entry price. "nan" now shows a dash. Desktop unchanged. 10 of 10 points in view at 390 and 360. |
| 2 | U1 | high | Portfolio | AI Analyst sheet auto-opened full-screen about 1.5 s after load and covered the whole page; looked like a broken page. | On phones the alert no longer opens the sheet: a red dot and an "N alerts for this page, tap to view" pill, tap opens it. Desktop still auto-opens. |
| 3 | U2 | high | Signals, Conviction, Portfolio holdings, Macro variables | Tables showed 2-3 columns; direction, score and dates were off-screen with no hint. Conviction date clipped to "2026-". | "Swipe" pill and a right-edge fade on every wide table until swiped, sticky ticker column on holdings, Conviction dates no longer wrap. |
| 4 | U3 | med | Dashboard | Forward Win Rate chart cropped on the right (only 5 functions, axis title and legend cut). | The chart shows a "Swipe" pill and right-edge fade until swiped, and the legend is pinned to the card width. |
| 5 | U4 | med | Signals, Conviction, Portfolio | Header, strip and two chip rows took about 310 px at the top plus about 100 px at the bottom; only half the screen scrolled. | Regime strip and chip rows collapse on scroll down, agent strip hidden on phones. Content area starts 48 px from the top (751 of 844 px visible at 390). |
| 6 | U7 | med | Admin, Users | Table 617 px wide in a 390 px screen; Off and Disable buttons off-screen and 29 px tall. | At 640 px and below the table becomes cards, no overflow, buttons 44 px. |
| 7 | U6 | med | Conviction | Business types showed raw labels like High_margin_hardware; Avg conviction card tall and empty. | Readable labels on all screen sizes, card full width on phones, shorter Avg conviction. |
| 8 | U5 | med | Portfolio holdings | Badges ran over the row ("CROSS-FN EX..." clipped). | Badges wrap. |
| 9 | U8 | low | All Macro pages | Floating chat button covered content; "hover for detail" on the variable map does not work on touch. | Chat button 44 px, fades while scrolling down, 72 px bottom padding. Tapping a variable-map cell shows its detail. |
| 10 | U9 | low | All pages | Chip, refresh and user buttons 24-28 px tall, under the 44 px touch guideline. | Header logo, refresh and user 44 px; chips 32 px with an invisible 44 px tap area. |

**Check he asked for (his "everything limited" worry):** phone shows the same lists as desktop, so there is no cap or hidden pagination: Outstanding 97, Claude Shortlisted 6, New Exits 21, All Signal Report 295, New Entries 27. His screenshot was prod :8512, the older build ("New Signals 10" from the 20 Nov file).

### 6.2 Found in the same audit, not fixed (these are data, not layout)

| ID | Severity | Page | Issue | Status |
|---|---|---|---|---|
| D1 | high | Macro Overview | Regime Grid says SSI 1.00x UNCONFIRMED while the SSI card says 0.80x | Not started |
| D2 | high | Portfolio | "Positions 133 of 60", L/S "1,153 / 438", net +270.7%, Day MTM -24.0%, "OPEN 1045" vs 133 holdings | Not started |
| D3 | med | Portfolio | Repeated tickers (NVDA, ^STI, ASML); VIX shown as 25.3799991607666 | Not started |
| D4 | med | Overwatch | Cards with the same title "ALTITUDE ALPHA - LONG"; 60% vs 61% threshold wording | Not started |
| D5 | med | Macro Combo Tracker | Combo F window monitor shows an expired window (2023) | Not started |
| D6 | med | Sentiment | NAAIM stale since 5 Aug | **Fixed since** (NAAIM restored 23 Nov); sheet row still says Not started |
| D7 | med | Landing, platform, signals | Function count 9 vs 10 vs 7 | Not started |
| D8 | med | Signals, Portfolio | First load 25.5 s and a portfolio that never went idle in 60 s (iPhone run) | Not started; likely a cold API, needs a re-test |
| D9 | low | All Signal Report | 387 signals in one 16,000 px table; repeats look like duplicates | Not started |

D1-D9 were found on 8 Nov against older data; the numbers (133 holdings, 387 signals) may have changed and were **not re-checked today**.

---

## 7. His questions since about 5 Nov, with our answer and status

"Reply sent?" is **No** unless stated. The sheet's J column says "Reply to Rohit not yet sent" for most rows.

### 7.1 WhatsApp

| Date | His question (short quote) | Our answer | Status |
|---|---|---|---|
| 5-6 Nov | W1: "target pcnt formula wrong for these korean names" | LLM arithmetic on KRW prices; now precomputed distances | Done on dev |
| 6 Nov | W4: HY chip RARE at 329 bps, "just show the sd value" | Shows SD (and bp) per his format | Done on dev |
| 6 Nov | W8: CBOE SKEW 160 "should be complacency reading" | Info only, label "complacency, risk-off prone". Q: info only, or let high SKEW vote bearish in Layer 2? He answered 24 Nov: "per my email" = info only | Done on dev |
| 6 Nov | W9: "test an updated daily signal ... before changing" | Item 23 study: design 4 best for longs, no short edge | Done, his call to adopt |
| 6 Nov | W19: "AAII proxy ... stockcharts" (asked three times by 23 Nov) | StockCharts works; -8.9 = aaii.com; NAAIM back | Done on dev |
| 6 Nov | W24: "WHICH 10 VARIABLES? HOW IS CLOSEST MEASURED?" (5d analogs) | Drafted answer: RMS percentile gap, every day, inter-variable only | **Inprogress, unsent** |
| 6 Nov | W25: threshold evidence pack "never arrived"; what is the "new validated bar"? | Pack was zipped (`docs/rohit_reply_attachments/`); not re-sent | **Inprogress** |
| 6 Nov | W26: "this is an endless process ... things get lost" | Regression suite + sheet tracking (W55) | Inprogress |
| 6 Nov | W27: "please confirm DRAM is in our universe list" | Not in the universe today. Which instrument (ETF, or MU as proxy)? | **Pending from Rohit** |
| 7 Nov | W32: macro levels "wrong/rubbish" (CAPE above 40, VIX/VXTS intraday) | He was right; fixed on dev, nightly timing still open | Inprogress |
| 8 Nov | W34 (Ahil): test P on S&P 500 constituents as they stood each year | Needs Ahil | Pending from Ahil |
| 9 Nov | W35: does the chatbot have daily VXTS history, +/-0.10 moves, SPX forward returns? | Not answered | Not started |
| 10 Nov | W36: "IMPORTANT: adjust stock pricing when there is a split (SOXX 5 Nov)" | Not started | **Not started** |
| 11 Nov | W37: site usability (macro page layout, enter an asset on Conviction page) | Divyanshu now owns it | Not started |
| 11 Nov | W23: META chat "hold or reduce?" no ladder/E(R)/R:R | Fixed | Done on dev |
| 12/17 Nov | W38: "SSI: Not provided" for two months | Fixed in core; verified 25 Nov in the report dated 24 Nov | Done in core repo |
| 13 Nov | W39: CAPE percentile window? | Expanding since 1881 | Pending his measure choice |
| 15 Nov | W40, W49, W50: Runic proactive scan, NVDA RV, Tech vs S&P | Section 4 | Done on dev |
| 15-17 Nov | W42: "claude report ... should be clear in its tables what is long and what is short" | Not started | **Not started** |
| 17 Nov | W41: two Looms + "clarified D in an email" | D tables done, Looms not watched | Inprogress |
| 17 Nov | W51: "any of you in india nov 26-30? bombay?" | Ahil replied Pune; Divyanshu to answer | **Open** |
| 18 Nov | W43 (Ahil): best measure of indiscriminate selling | Needs Ahil | Pending from Ahil |
| 18 Nov | W44 (Ahil): NVDA quarterly FRACTAL TRACK short "confirmed 17 Nov": how? | Needs Ahil | Pending from Ahil |
| 19 Nov | W28: SFTBY "#2 BUY" vs short everywhere | Label bug | Done on dev, unsent |
| 20 Nov | W45 (Ahil): Google doc of every entry and exit rule, wanted Fri | Needs Ahil | Pending from Ahil, **overdue** |
| 20 Nov | W46: "CCC high-yield spread at 11.35 (BCAUOAS): worth looking at" | Not started | Not started |
| 21 Nov | W47: units in CURRENT column, CPI "how do you get 0.1%?" | Units added; CPI = surprise | Done on dev |
| 21 Nov | W48: "have decisions 1-4 and recent emails been incorporated on dev?" | Honest answer: his 12 Nov PART 4 is **not built** (section 3.2) | **Open** |
| 23 Nov | W30: SSI should be 4th-5th pct, all inputs on 20 Nov close, no errors | Section 2; 20 Nov = 8.0th | Pending his COT call |
| 24 Nov | W53/W54: chatbot fabrication, "are the signal reports rubbish?" | Section 5.1-5.2 | Done on dev |
| 24 Nov | W55: reliable platform by end of week | Talking point 1 and 7 | Inprogress |
| 23-24 Nov | W59: AI Analyst should check system price vs live market | Section 5.4 | Done on dev |
| 25 Oct | W31: "date every report on the front page and in the file name" | Not started | **Not started** |
| 24 Oct | W21: session-expired message, make sign-in link clickable | Not started | **Not started** |

### 7.2 Email

| Date | Mail | Our answer | Status |
|---|---|---|---|
| 12 Nov | "ANSWERS TO YOUR QUESTIONS" PART 4 (NFCI, D/G flags, COT as-of-close, B leads) | Section 3.2; reply drafted | **Not built, unsent** |
| 14 Nov | Fwd Hostinger "services auto-renew soon": "lets discuss" | Draft | **Unsent** |
| 16 Nov | "Macro Runic – D and D-confirmed (file 10)": two cards; send episode lists | Lists built (11 and 27 episodes) | Draft unsent |
| 16 Nov | Fwd AWS card: Ahil to use his card ending 4100 | Ahil's action | Check with Ahil |
| 18-24 Nov | "softbank chatbot" (24 Nov nudge: "?") | Label bug, W28 | Fixed on dev, **unsent** |
| 19 Nov | "Re: MindWealth macro alert": "when best to migrate mindwealth 8512/8514 site to mindwealth.co ... what should it look like" | Draft: move when happy with the pages; old site is a coaching page, keep or drop? | **Unsent, needs his decision** |
| 22 Nov | Hostinger "Payment failed" + "Your deal is in hPanel" ("should I ignore this one?") | Ignore the deal mail; renewal (USD 155.62 with tax) declined, plan expires **29 Nov** | **Unsent** |
| 24 Nov | "chatbot query today msft and meta and how to refresh price by doing a price check with tavily" | W53 and W59 | Done on dev |

### 7.3 From the sheet tabs (open items he is still owed)

| Tab / item | Question | State |
|---|---|---|
| macro_tasks 1e | CFTC B/D/E thresholds on restated series | No threshold validates (3y net/OI); keep B/D/E as flags. Reply owed |
| macro_tasks 2e | CPI +0.2pp test; consensus feed | OK to keep TE live? Waiting on him |
| macro_tasks 2f | Three-leg replay from Dec 2002, remove "83%" | 2-leg replay done (56 episodes, 26.8% vs 27.9% base); blocked on CPI consensus archive |
| macro_tasks 4.3 | NFCI -0.494 NORMAL vs -0.3 gate | Proposal ready, section 3.2 |
| macro_tasks 7c | "same build 8514 vs 8512; merge date?" | **Placeholder in talking point 7** |
| ssi [13] NAAIM | Pay $1,500/yr, replace, or drop? | Mostly moot (StockCharts); StockCharts terms for automated reads **not reviewed** |
| ssi [36] / item 19 | CNN and VIX bands | Replaced by plain z on dev (his 19 Oct item 19 asked for reconciliation) |
| cot_items 17-23 | See section 2.4 | 21, 22 Completed; 17, 18 pending him |

---

## 8. Decisions we need from him

**Section 8 holds the ten big decisions only. The complete agenda (every open doubt, every threshold, every open issue) is section 10.** How to read this section. Each decision has the question, the context he needs, our position, **what he has already said** (verbatim, with date, channel and where it lives) and a verdict from a `/refer` pass on 25 Nov over the sheet (all tabs), the memory layer, the two conversation records and Gmail (`rohit.malhotra1@gmail.com`, mails since 4 Nov). Gmail returned snippets only, so his mail wording below is the verbatim text stored in our sheet rows (they quote the mails), not re-read from Gmail. Verdicts: **ANSWERED** (he said it), **PARTIAL** (direction given, a detail still open), **ASK** (nothing from him).

Decisions are grouped by topic and tagged: **SSI**, **MACRO** (Runic and the macro engine), **REPORTS** (signal reports), **DATA** (asset universe), **PLATFORM** (merge, hosting, migration), **OTHER**.

| # | Tag | Decision | Verdict | Where he spoke |
|---|---|---|---|---|
| 8.1 | **SSI** | COT / Layer 3 weight in SSI | **ASK** | not answered; asset managers: leans exclude (16 Oct call) |
| 8.2 | **SSI** | Adopt design 4 for longs | **ASK** | asked to test 19 Oct and 6 Nov; result not yet sent |
| 8.3 | **MACRO** | D and G flags, NFCI, B leads, COT as-of-close | **ANSWERED** 12 and 16 Nov | mails `1a1cea4da96bf640`, `1a1e5c84ad8eb6b8`. We still owe the build |
| 8.4 | **MACRO** | Nightly run after the close | **PARTIAL** | 7 Nov WhatsApp: default everything to daily close |
| 8.5 | **MACRO** | CAPE percentile window / better measure | **PARTIAL** | 13 Nov WhatsApp: find a better measure |
| 8.6 | **REPORTS** | 3 longs listed below their stop | **ASK** | never raised by him; our finding |
| 8.7 | **DATA** | DRAM (W27) | **ASK** | 6 Nov WhatsApp only |
| 8.8 | **PLATFORM** | Prod merge plan and date | **PARTIAL** | sequence given 17 Sep; date asked 15 Oct and 29 Oct, never answered by us |
| 8.9 | **PLATFORM** | Migration, Hostinger, old site | **ASK** | 14, 19, 22 Nov mails: "lets discuss" |
| 8.10 | **OTHER** | Bombay 26-30 Nov (W51) | **Our answer owed** | 17 Nov WhatsApp, Ahil answered Pune |

### 8.1 [SSI] COT (Layer 3) weight in SSI: keep summed in, or let it only veto?

- **Question for him:** Layer 3 (CTA exposure plus CFTC positioning) is added into the SSI at 25%. Keep it summed in, or take it out of the score and let it only block a long (design 4)?
- **Context:**
  - On the Fri 20 Nov close Layer 3 reads **+0.66** (risk-on, about the 93rd percentile after the Q1 and Q2 changes). It is the main reason SSI is 8.0th and not lower. His expectation on 23 Nov was 4th to 5th, max 8-9.
  - Without Layer 3, recomputed 25 Nov from `ssi_daily`: **20 Nov = 5.6th** (the SSI hub's earlier what-if said 5.7th), **today = 15.8th** (with Layer 3 today is 26.1th). An earlier what-if before Q1 and Q2 said "no COT 9.4".
  - The item 23 study (8.2) found COT has no predictive power at any horizon when summed in (rank correlations -0.10 to +0.05).
  - Layer 3 holds two inputs: RBSA CTA exposure and the CFTC rows (Fast Money net, Real Money net, RM-FM gap). The gap is read as "liquidity exit" under his item 10.
- **Our position:** move Layer 3 to a veto only (design 4), which also removes it from the score. Low n (12 episodes), so we say so.
- **What he has said:**
  - 16 Oct call (T046-T049, record `docs/memory/conversations/2026-10-16_call_rohit.md`, C1016-A04, M05): Leveraged Money is the signal; Asset Managers "may be hedging, exclude". Whether to drop Real Money from SSI Layer 3 is **still his decision** (C1016-A04 PENDING ROHIT).
  - Nothing on the Layer 3 weight itself. Sheet note on W3 (23 Nov): "No SSI, SKEW or item 23 decision in mail or WhatsApp since 6 Nov." The 12 Nov mail "ANSWERS TO YOUR QUESTIONS" covers Macro Runic PART 4 only.
- **Recommendation (ours): take Layer 3 out of the score and keep it as a veto (design 4). Follow his 16 Oct lean and exclude Asset Managers.**
  - Why: summed in, COT has no predictive power at any horizon (rank correlations -0.10 to +0.05, item 23 study, job status 24 Nov). As a veto the long signal improves (see 8.2).
  - Effect on the page: 20 Nov goes from 8.0th to 5.6th, today from 26.1th to 15.8th (recomputed 25 Nov from `ssi_daily`). That is inside his 4th-5th, max 8-9 expectation for 20 Nov.
  - Evidence we hold: `macro_intelligence/data/ssi/ssi.db` table `ssi_daily`; item 23 entry in `docs/mindwealth_ui_job_status.md` (24 Nov); SSI hub Q11.
  - Not done: a test with Real Money dropped from the CFTC leg (needs his decision first), and any out-of-sample split. Say so on the call.
- **Tracked in:** `latest_wttsp_tasks_oct_nov` W30 (Q3) and W3; SSI hub `docs/instruction_docs/ssi_and_conviction_updates/_HUB.md` Q11 (NOT_ASKED until the reply is sent); `cot_items_17_23`.
- **Verdict: ASK.** The reply carrying this question (W30 human reply) is written but **not sent**.

### 8.2 [SSI] Adopt design 4 for longs?

- **Question for him:** after the item 23 study, use design 4 (Layer 1 strategic, Layer 2 as a timing gate, Layer 3 only a veto) for long signals? Shorts stay flags.
- **What design 4 is (plain English):** the SSI has three layers. Layer 1 = slow sentiment surveys (AAII, NAAIM, put/call, CNN). Layer 2 = daily timing and breadth (McClellan, new highs/lows, HYG/LQD, VIX, % above 200 DMA). Layer 3 = positioning (CTA exposure plus CFTC). Today they are summed 40/35/25 into one score. Item 23 compared four ways to build a long signal: (1) today's sum; (2) Layer 1 only, with Layer 2 as a go/no-go timing gate; (3) as 2 but Layer 3 folded into the strategic score; (4) as 2, but Layer 3 is not scored at all, it can only **block** a long if positioning disagrees (a veto). Design 4 gave the best result for longs. It is his 19 Oct item 23 ("daily vs weekly, test before we change anything").
- **Context (study 24 Nov, 3,102 business days 2015 to 20 Nov 2026, episodes, base 4w 66.6% up, 12w 73.0% up):**

| Design | Long episodes | 4w up | 12w up | 12w avg |
|---|---|---|---|---|
| 1 today's 40/35/25 sum | 25 | 60% | 72% | +3.30% |
| 2 Layer 1 strategic + Layer 2 gate | 18 | 56% | 67% | +5.33% |
| 3 as 2 + Layer 3 merged | 17 | 65% | 71% | +4.77% |
| **4 as 2, Layer 3 veto only** | **12** | **75%** | **83%** | **+8.34%** |

  - No design has a short edge. On 20 Nov only design 1 fires long. Live cut-offs were reused, no tuning, no holdout, so treat 12 episodes as low-n.
  - "Daily" is not short-horizon: Layer 2 also peaks around 8 weeks.
- **What he has said:**
  - 19 Oct mail (15:58 NZT, "Re: COT squeeze / liquidity exit — items 17–23 (follow-up to 11 Oct)"), item 23: "Daily vs weekly — test before we change anything. Today's composite adds daily timing (Layer 2) to weekly sentiment (Layer 1) and weekly positioning (Layer 3), so a daily overbought reading can cancel a weekly fear reading." He asked for four designs compared and "Recommend one design with a one-line reason."
  - 6 Nov WhatsApp, W9, `[06/11/26, 1:29:38 AM]`: "I think I made an error in my SSI formula by adding daily and weekly; that doesn't make sense because one can be long on daily, but short on weekly ... Before making a change, please test an updated daily signal as per my email thanks"
  - W3 (5-6 Nov): "we should create daily and weekly scores separately and also a total score so we have separate variables if we feel these have more predictive power and make the changes which meaningfully change the signals from layers 1-3". The three scores exist and are served by the API.
- **Recommendation (ours): adopt design 4 for longs, but run it beside today's score first, not instead of it. Shorts stay flags.**
  - Why: it is the only design that beats the base at every horizon (4w 75% vs 66.6%, 12w 83% vs 73.0%, 12w average +8.34% vs +2.94%).
  - Why beside, not instead: 12 episodes is low-n, the cut-offs were reused untuned, there is no holdout, and the gate votes SHORT_CONFIRMED on 1,915 of 2,990 days (so no short design can work). On 20 Nov only design 1 fires long, so switching changes today's signal; he should know that.
  - Evidence we hold: job status 24 Nov (item 23 numbers, all four designs); `docs/mindwealth_ui_repo_job_status_details.md` (design rules used, 'not done: threshold sweep, out-of-sample split').
  - Proposed next test, if he agrees: a time-split out-of-sample check on design 4 before it becomes the headline signal.
- **Tracked in:** W9 (Completed as a study), `ssi [40]` (Completed 25 Nov), `cot_items_17_23` [23], SSI hub Q13 (NOT_ASKED).
- **Verdict: ASK.** He asked for the test; the result and the recommendation have not reached him (reply unsent).

### 8.3 [MACRO] D and G as flags, NFCI vote, B leads, COT as-of-close, D-confirmed card

- **Status: ANSWERED, not a question any more. We owe the build** (listed as P1 in section 1.2). One small thing to confirm only.
- **What he said (12 Nov mail `1a1cea4da96bf640`, "ANSWERS TO YOUR QUESTIONS - Re: PART 3 response Re: Macro Runic – open items as of 14 Oct (page 8514, stamped 13 Oct 4 PM)", PART 4):**
  1. "OK. Keep A's NFCI vote at ±0.3."
  2. "Yes, both as flags now. On every combo card show the label with episodes, hit rate and base, e.g. "Provisional (27 episodes, 56% hit rate vs 32% base)""
  3. "OK. Re-derive all past combo fires and hit rates under this rule." (every combo reads only the COT report public at that week's close)
  4. "Let B lead when it fires; this replaces the 6 Aug rule for B."
- **16 Nov mail `1a1e5c84ad8eb6b8`, "Macro Runic – D and D-confirmed (file 10)":** "D: let's go with both, as two separate cards rather than one stacked on the other." He supplied the card wording and FIRED text and said "Please keep D-confirmed labelled provisional for now; I'll confirm separately whether it counts as validated." 17 Nov WhatsApp (W41): "Also clarified D recommended in an email. you can amend that too", plus two Loom videos (2:20 mark), not yet watched.
- **Earlier ask this closes:** 29 Oct PS (`macro_tasks [10]`): "IS THERE A SUPERIOR VERSION OF THIS RULE ... ILL THINK MORE ABOUT COMBOS D AND G AND EMAIL TOM". The 12 Nov answer ("both as flags now") settles "adopt or wait for Tom". `macro_tasks [10]` still says Pending from Rohit sir and should move.
- **Still to confirm with him:** our reading of "Keep A's NFCI vote at ±0.3" together with the new EASY / TIGHT tiers (EASY RARE ≤15th, EXTREME ≤5th; TIGHT RARE ≥85th or 4-week rise ≥0.075, EXTREME ≥95th or ≥0.15; E's leg becomes "NFCI not tight"). One yes or no.
- **21 Nov W48, `[21/11/26, 2:10:16 AM]`:** "has the logic of those decisions 1-4 you asked and the recent emails been incorporated on dev ?" and `2:10:21 AM` "i asked a few days ago". Honest answer: **no, not built.** `[21/11/26, 2:09:32 AM]` he also proposed a call "tomorrow ... my london morning say 9 a m roughly" (22 Nov; no record of it in our files).
- **Recommendation (ours): no question to ask. Build exactly what he specified, in this order, and give him a date.**
  1. COT as-of-close rule and re-derive all past combo fires and hit rates (his item 3), because it changes the numbers every other card reads.
  2. D and G as flags with the label line (episodes, hit rate, base), B leads when it fires, D and D-confirmed as two separate cards, D-confirmed labelled provisional.
  3. NFCI: keep A's vote at ±0.3 and add the EASY / TIGHT tiers. Our reading needs one yes from him (see above).
  - Evidence we hold: 4 Nov re-test on 3-year net/OI, 57 cells, no B/D/E CFTC threshold validates, D and E stay flags, E most useful (`macro_tasks [1e]`, `docs/ssi_validation/rohit_29oct_runic/cftc/`); NFCI proposal moves A's BRAVE from 12 to 13 episodes (`macro_tasks [4.3]`).
  - Be honest on the call: none of this is built on dev yet (his 21 Nov W48 question). Commit date: `[Divyanshu fills]`.
- **Tracked in:** `macro_tasks` [16], [17], [18], [19], [20], [21] (Not started except [21] Completed), W48, W41.

### 8.4 [MACRO] Move the nightly macro run after the 16:00 ET close?

- **Question for him:** the nightly starts 18:00 UTC (13:00 ET), before the US close, so the report holds the previous close. Move it to about 16:30 ET (21:30 UTC)?
- **Context:**
  - Dev already drops an unfinished bar (Yahoo bar before 16:20 ET) and re-scrapes CAPE nightly (now 36.44, DB held 39.95 on 20 Nov), so the numbers are right once the run is late enough.
  - The golden regression check `test_runic_run_uses_the_daily_close` **fails today**: "Runic ran before the 16:00 ET close: 2026-11-24T13:01-05:00". The Runic proactive scan also cuts the unfinished day at the US close (21:15 UTC).
  - Moving the cron also moves the emailed Claude report and the Runic scan.
- **What he has said (7 Nov WhatsApp, W32, he was reacting to wrong levels, 1:01 to 1:18 AM):**
  - `[07/11/26, 1:04:20 AM]` "i assume the report is as of 4 or 5 pm nov 5 NYC EST close"
  - `[07/11/26, 1:16:45 AM]` "the model / chatbot is picking up today's intra day vol - i dont mind that but it should not miss the closing data from yesterday where everyhtign else is beign measured.. ideally shd report both in chats"
  - `[07/11/26, 1:17:50 AM]` "at close"
  - `[07/11/26, 1:18:08 AM]` "defakutl shd b e everyhtign at daily close and i can quiery for intra day now if i want"
  - `[07/11/26, 1:18:19 AM]` "that may be easier and more logical and consistent with the model overall u agree?"
  - `[07/11/26, 1:05:24 AM]` "can you fix this urgently markts are on the move and i cant work liuke this"
- **Recommendation (ours): yes, move the nightly run to 16:30 ET, schedule it in the New York time zone so it follows daylight saving, and keep his 'show both in chat' rule.**
  - Why: today's run at 13:00 ET holds the previous close, which is what he complained about on 7 Nov. The golden test `test_runic_run_uses_the_daily_close` fails today for exactly this.
  - 16:30 ET is 21:30 UTC in winter and 20:30 UTC in summer; a fixed UTC cron would drift by an hour in March.
  - Side effects to tell him: the emailed Claude report and the Runic scan move with it. Not checked: that the nightly trade-data sync finishes before 16:30 ET data is needed; verify before changing the cron.
  - Evidence we hold: golden suite 13 of 15 (this test plus the GRANULES.NS Sunday-date case); his 7 Nov WhatsApp lines above.
- **Tracked in:** W32 (Inprogress), `macro_tasks` row for W32 (copy). Brief section 3.1.
- **Verdict: PARTIAL.** The principle (everything at the daily close, intraday on request, show both in chat) is his. He has not been asked the clock time. We only need his OK to move the cron and that it also moves the emailed report.

### 8.5 [MACRO] CAPE: which percentile window, and a better measure?

- **Question for him:** CAPE moves very slowly, so its percentile says little. Keep the absolute gates (RARE ≥28x or ≤16x, EXTREME ≥32x or ≤12x) as the signal and add either the **percentile since 1990** or the **gap from the 20-year median** beside it. Which?
- **Context:** the percentile uses the **expanding full history since 1881**, not a rolling 3 years. CAPE 36.44 reads 96th (since 1881), **86th since 1990**, **40th on a rolling 3 years**. The brief and the chatbot wrongly said "3y"; fixed on dev.
- **What he has said:**
  - 13 Nov WhatsApp, W39, `[13/11/26, 11:53:33 PM]`: "what is the period used for percentile check for cape? rolling 3 m or expanding window from begin-date? i forgot… the cape level is a very very slow movingg level so i may make sense to see where it is used and find a better measure or at least change the way we look at it…?"
  - `[13/11/26, 11:56:06 PM]` he pasted the report line: "CAPE EXTREME: absolute gate (level): RARE ≥28x or ≤16x, EXTREME ≥32x or ≤12x; percentile is context only"
  - 7 Nov, `[07/11/26, 1:17:48 AM]` on the stale value: "its not a complex calculation so one shd be able to calibrate the actual output to a calculated output and then measure daily" (done: nightly re-scrape).
- **Recommendation (ours): keep the absolute gates as the signal and show the percentile since 1990 beside it. Drop the rolling 3-year percentile from the page.**
  - Why: CAPE 36.44 is already EXTREME on the absolute gate (≥32x). The rolling 3-year percentile (40th) calls it ordinary, which is misleading for a very slow series. Since 1990 it is 86th, since 1881 it is 96th.
  - We have not computed the 'gap from the 20-year median' option; we can before the call if he prefers it.
  - Evidence we hold: CAPE nightly re-scrape on dev (36.44 vs 39.95 stored on 20 Nov); percentile windows computed 24 Nov (W39 note).
- **Tracked in:** W39 (Pending from Rohit sir). Window question answered 24 Nov in our notes; reply unsent.
- **Verdict: PARTIAL.** He asked us to find a better measure. The window question has our answer. His pick between the two proposals is open.

### 8.6 [REPORTS] The 3 longs listed below their stop (VGT, BDGI.TO, WPM.TO)

- **Question for him:** VGT, BDGI.TO and WPM.TO appear as open longs in the Outstanding report while their price is below the nearest stop. Drop them, keep them, or flag them?
- **Context:** found on 24 Nov while verifying the reports against raw prices (W54). All 80 of 80 checks matched raw OHLC, so the report is not wrong on prices; the question is policy for a signal whose stop was already breached. See brief section 5.2.
- **What he has said:** nothing on this. The trigger was `[24/11/26, 7:01:17 AM]` (W54): "so does tthis mean that all the sigal reports are also rubbish divyanshu or partly rubbish at least?"
- **Recommendation (ours): flag, do not silently drop. Show them in a separate 'stop breached' list and keep them out of the open-long count.**
  - Why: dropping hides a live position the user may still hold; keeping them in the open list overstates how many longs are healthy. All 80 of 80 report checks matched raw OHLC, so this is policy, not a price bug.
  - Evidence we hold: the 24 Nov verification of the Outstanding report (W54); the three tickers' last close and stop from the report.
  - When agreed: add a regression case for it in `tests/regression/live/cases.py` (rule in CLAUDE.md for report bugs). Not checked: whether older reports have more such cases.
- **Verdict: ASK.**

### 8.7 [DATA] DRAM (W27)

- **Question for him:** DRAM is not in our universe. Which instrument do you mean (an ETF, or a proxy such as MU), and should we add it?
- **Context (verified 19 Nov):** no match in `data/stake.csv`, `data/observationstake.csv`, `data/sp500_stake.csv` or `tickers_with_ipo.csv` (0 hits each). Not added; we did not guess. Adding is done through the update-asset-list flow once he confirms. The side chat `extra-dram-in-universe` is idle; its outcome was not checked here.
- **What he has said:** 6 Nov WhatsApp, W27, `[06/11/26, 10:09:23 PM]`: "please confirm DRAM is in our universe list of assets". Nothing since.
- **Recommendation (ours): ask which instrument; do not add anything until he names it.**
  - DRAM is in none of our lists. Micron (MU) is in `stake.csv` and `sp500_stake.csv`, so if he means memory-chip exposure, the answer may be MU.
  - If he names an ETF, add it through the update-asset-list flow, run the success_rate backtest, restart the app.
  - Evidence we hold: 19 Nov search, 0 hits for DRAM in the four lists. Not checked: the outcome of the `extra-dram-in-universe` side chat.
- **Verdict: ASK.**

### 8.8 [PLATFORM] Prod merge plan and date

- **Question for him:** is a staged merge with a smoke test OK, and should the nightly Claude report and the SSI changes be held until it passes?
- **Context:**
  - Prod (:8512 / :8506) is still at `59e351294` (20 Aug, branch `chatbot-prod`). Nothing from 5-25 Nov is on prod. Dev has 367 changed or untracked paths and 4 commits not pushed.
  - Prod DB steps (SSI history rebuild, CFTC rebuild, CPI clean-up) are in `docs/merge_readiness_checklist_20261025.md` and `docs/dev_to_prod_migration_todos.md`. Prod still has the chatbot false-confession flaw, the NEUTRAL badge and the old SSI inputs.
  - The new regression suite (fast, golden, full) must pass before the merge; today golden is 13 of 15.
- **What he has said:**
  - Sequence (17 Sep mail `1a0bc16e753bc753`, item 7, per `macro_tasks [7c]`): connect everything to live data, check the wiring, merge dev to prod, then Parth deploys the frontend in one go. He has **not** said to hold the merge for CFTC sign-off, though on 15 Oct he made CFTC top priority.
  - 28 Sep WhatsApp (sheet `wtssp replies`): "by when?" and 17 Sep "by this weekend".
  - 15 Oct mail `1a13e560e2803c7e`, item 7c: "are 8514 and 8512 the same build, and when does dev merge to prod?"
  - 29 Oct (sheet note on [7c]): "what's the plan on merging (8512 still on old line)?" **Answer owed.**
  - 16 Oct call, T165-T167 (C1016-A25, OPEN): wants some version live on IBKR with real money by end of Oct.
  - 24 Nov WhatsApp, W55: `[24/11/26, 6:54:17 AM]` "iF I DONT HAVE A RELIABLE PLATFORM END OF THIS WEEK, ITS ALL OVER"; `6:57:25 AM` "things are not getting pushed onto dev, old issues resurfacing, things are breaking"; `6:57:34 AM` "is there something i am doing wrong?"
- **Plan to fill:** `[Divyanshu fills: merge date, order (core repo / UI repo / Nuxt), who pushes, rollback, smoke test]`.
- **Recommendation (ours): staged merge with a smoke test, nightly report and SSI changes switched on only after it passes. We propose the date; he does not need to pick it.**
  1. Before merging: commit and push the dev work (367 paths changed or untracked, 4 commits unpushed), fix the two failing golden tests (nightly timing, GRANULES.NS Sunday date), run `scripts/regression_check.sh full`.
  2. Merge `chatbot-dev` into `chatbot-prod`, then core repo, UI repo, Nuxt build in that order; prod DB steps from `docs/merge_readiness_checklist_20261025.md` (SSI history rebuild, CFTC rebuild, CPI clean-up).
  3. Smoke test on :8512 / :8506, then enable the nightly send from prod. Rollback: the previous prod commit is `59e351294`; go back to it with a revert merge on `chatbot-prod` and redeploy.
  - Why now: prod still has the chatbot false-confession flaw, the NEUTRAL badge and the old SSI inputs; every day it stays unmerged, his 24 Nov complaint ('things are not getting pushed') stays true.
  - Date, who pushes: `[Divyanshu fills]`. The rollback line is our proposal, not tested.
- **Verdict: PARTIAL.** His sequence and urgency are on record. The date and the hold conditions are ours to propose.

### 8.9 [PLATFORM] Migration to mindwealth.co and Hostinger

- **Questions for him:** (a) when to cut over to mindwealth.co, and what it should look like (copy of 8512/8514, an improved version, or keep parts of the old site)? (b) Renew the Hostinger web hosting until then, or let it lapse? Either way the domain registration must stay active.
- **Context:**
  - mindwealth.co still serves the old Hostinger WordPress site (A record 191.101.79.86), not the EC2 app. `www.mindwealth.co/macro` returns 404, so the macro alert link failed; the default link is now the dev URL `http://51.20.53.218:8514/macro` (override `MACRO_SITE_URL`).
  - Hostinger renewal USD 155.62 with tax: **payment declined 22 Nov, plan expires 29 Nov 2026**. Hostinger's reply (forwarded 22 Nov): "still time to sort out the renewal with your tech person". A separate AWS card mail (16 Nov): Ahil to use his own card.
  - Draft reply: `docs/rohit_reply_migration_alert_hostinger_draft_20261124.md` (not sent).
- **What he has said:**
  - 14 Nov 22:00 -0700, mail `1a1dd94c80bc7ff8`, "Fwd: Your services auto-renew soon": "lets discuss"
  - 19 Nov 17:28 -0700, mail `1a1f65b199278ed3` (thread `1a1f4f8697f8697c`), "Re: MindWealth macro alert - WTI EXTREME, VIX RARE - 2026-11-19": "hi - lets discuss - when best to migrate mindwealth 8512/8514 site to mindwealth.co - wha mindwealth.co should look like - exampl,e exactly what we have in 8514/12 , some improved version of this, whether any aspects of past shd be retained and what is argument if any ofr that"
  - 22 Nov 15:18 -0700, mail `1a20557b12c8fe65`, "Fwd: Your deal is in hPanel": "am assumin g i shd ignroe this one?"
  - 22 Nov, mails `1a205580f83f9b97` ("Fwd: Payment failed - action needed") and `1a2057d7e5bde5b7` ("Fwd: Fwd: Premium Web Hosting renews on November 15, 2026"): forwarded with no comment.
- **Recommendation (ours): do the merge (8.8) first, then migrate. Cut over to a copy of 8512, improve later. Do not pay a full year of Hostinger.**
  - Why: mindwealth.co should point at a prod build that is stable; today prod is the 20 Aug line. A copy of 8512 after the merge gives him something reliable by the end of the week; redesign can follow.
  - Hostinger: keep the domain registration active. Back up the old WordPress content first. Renew the web hosting only for the shortest term offered if he wants the old site live until cut-over, else let it lapse on 29 Nov. Renewal quoted USD 155.62; the card was declined on 22 Nov.
  - Old pages to keep: ask him to name any; we have no list.
  - Not checked: whether the registration is on the same Hostinger account as the hosting plan, and what lapsing the plan does to the DNS.
- **Tracked in:** `macro_tasks` [22] (alert link, Completed), [23] (migration, Inprogress), [24] (Hostinger, Pending from Rohit sir).
- **Verdict: ASK.** He has opened the topic three times and asked us to propose; he has not decided.

### 8.10 [OTHER] Bombay 26-30 Nov (W51)

- **His question to us:** is any of us in India (Bombay) 26-30 Nov?
- **What was said (17 Nov WhatsApp):** `[17/11/26, 1:13:27 AM]` "any of you in india nov 26-30?" `1:13:34 AM` "i mean bombay?" `3:02:39 AM` Ahil Khan: "sir i am in pune" `3:09:02 AM` Rohit: "ok".
- **Answer owed from Divyanshu:** `[Divyanshu answers: ...]`. No reply from Divyanshu is recorded anywhere we searched.
- **Recommendation (ours): reply today, plainly, before the call.**
  - He asked on 17 Nov and only Ahil answered. Say where you are on 26-30 Nov, and if not in Bombay say so and offer a call slot instead.
  - Nothing to test or data to cite; the answer is yours: `[Divyanshu fills]`.
- **Verdict: this is our answer, not his.**


---

## 9. Our commitments (Divyanshu to fill before or during the call)

| What | Owner | Date |
|---|---|---|
| Prod merge of the Nov dev work | `[ ]` | `[ ]` |
| Send the unsent replies (SSI 23 Nov, macro 12 Nov PART 4, D / D-confirmed, Hostinger, SFTBY) | `[ ]` | `[ ]` |
| Build the 12 Nov answers (NFCI tiers, D/G flags, COT as-of-close re-derivation, B leads, D-confirmed card) | `[ ]` | `[ ]` |
| Move the nightly after the close; intraday beside the close in chat | `[ ]` | `[ ]` |
| Watch the two Looms and answer | `[ ]` | `[ ]` |
| W36 split adjustment, W42 Long/Short tables, W31 dated reports, W21 sign-in link | `[ ]` | `[ ]` |
| Ahil items: W45 rules doc, W44, W43, W34 | Ahil `[ ]` | `[ ]` |
| Domain cut-over to mindwealth.co | `[ ]` | `[ ]` |
| Reliable-platform checkpoint (his end-of-week deadline: Fri 27 Nov) | `[ ]` | `[ ]` |

### 9.1 Process commitments (his ask: speak twice a week, 10 minutes each at least)

| Commitment | Proposal | Owner | Fixed day and time |
|---|---|---|---|
| Two calls a week, at least 10 minutes each | One mid-week evening call (this Wednesday slot), one at the end of the week; written agenda from section 10 sent the day before | Divyanshu | `[day, time, time zone]` and `[day, time, time zone]` |
| Weekly written changelog | One mail a week: fixed on dev, live on prod, blocked on him, blocked on Ahil, with the sheet row ids | Divyanshu | `[day]` |
| Prod-merge date | Staged merge with smoke test (8.8); date and who pushes | Divyanshu | `[date]` |
| Regression suite before any release | `scripts/regression_check.sh full` must pass before any merge to `chatbot-prod`; today golden is 13 of 15 (nightly timing, `GRANULES.NS` Sunday date). The nightly free-tier run mails failures | Divyanshu | each release |
| One agreed question list per call | Section 10 lists; answered items are struck off in the next mail | Divyanshu | each call |

---

## 10. Wednesday-evening call agenda: (a) SSI, (b) macro thresholds, (c) all outstanding issues

His ask, as relayed to us: "lets go thro ssi, various macro threhsolds and all outstanding issues on our call on wesdnesday evening. Please dont ditch me again ! You are welcome to send emails but we need to speak twice a week even if for 10 min each". (Date and channel of this message not in our files; wording as passed on.) Section 8 holds the ten big decisions. This section is the **full agenda**: everything still open that needs his answer, what we show him, and what is open on our side. IDs: `S#` SSI, `T#` threshold, `O#` other.

### 10.0 Completeness audit (25 Nov): was section 8 complete? No.

Section 8 held 10 decisions. A cross-check of every non-Completed row in the sheet and every hub / migration list found the following were **not** in sections 7 and 8; they are now in 10.1 to 10.4.

| Source checked | Open rows | Cited by ID in the brief before | Added in section 10 |
|---|---|---|---|
| `latest_wttsp_tasks_oct_nov` (W1-W59) | 30 | 25 | W11, W18, W20, W33, W58; W60 and W42 sharpened |
| `macro_tasks` (11 of the 28 are duplicate W rows) | 28 | 14 of 17 own rows | `[5a.1]`, `[5g.2]`, `[7a.1]` and the threshold table |
| `ssi` | 39 | 7 | 30 rows (S3 to S25; `[64]` and `[W3]` duplicate W30) |
| `cot_items_17_23` | 5 | 5 | none new (S6, S7, S11 link to them) |
| `call tasks` | 10 | 3 | A01, A05, A13, A16, A24, A26, A27 |
| `conviction` | 13 | 0 | all 13 (O9 to O15, O29) |
| `phone_audit_nov` | 9 (D1-D9) | 9 (6.2) | none |
| Hubs, Open questions (SSI 13, macro 38, conviction engine 9) | 60 | a handful | the ones still NOT_ASKED or ASKED, in 10.1 to 10.3 (answered ones are in 11) |
| `dev_to_prod_migration_todos.md` | 55 PENDING blocks, 2 with a DEV-ONLY revert | only in prose | 10.3 table O16 |

Not audited: the 21 Not Started Yet and 16 Inprogress rows of `wtssp replies` (Aug to Oct, mostly duplicated by W rows and `ssi` / `macro_tasks`), `v2_TODOs` MR-001..MR-080 (status doc `docs/mr_status_email_draft_20261025.md`), `slack tasks` (empty).

### 10.1 (a) SSI

**Doubts we need his answer on** (the first two are 8.1 and 8.2):

| # | Question for him | Sheet / source | Our lean (from the sheet row) |
|---|---|---|---|
| S1 | Layer 3 (COT) in the score or veto only | 8.1, W30, `ssi [64]` | veto (design 4) |
| S2 | Adopt design 4 for longs | 8.2, `cot [23]` | yes, beside today's score first |
| S3 | **Asset Managers** are 50% of Layer 3 (RM 30% + RM-FM 20%) and of Liquidity Exit: drop them everywhere, or only from the Runic CFTC reading? He said on 16 Oct they may be hedging | `ssi [47]`, C1016-A04, macro hub Q28 | his 16 Oct lean: exclude; ours: test Layer 3 without them |
| S4 | **RBSA** (CTA exposure, 15%): remove from the score, context only? If yes does its 15% go pro rata to FM, RM, RM-FM, or does Layer 3 run at 85%? Also: cap 15% or 22.5% (his item 11 vs item 14; we run 15%) | `ssi [12]`, macro hub Q18, Q22 | our proposal from the 12 Oct tracking test: context only |
| S5 | CFTC FM percentile is **raw net** over rolling 156 weeks, not net/OI: switch live FM/RM percentiles to net/OI 3y (moves SSI short days 340 to 412)? On z or on percentile? | `ssi [48]`, SSI hub Q8 | his call; tied to S3 |
| S6 | Does the Layer 2 tally **gate** long/short signals (as in his April file) or stay sizing-only? Gating cuts long days 626 to 467. This decides the vote-cutoff sweep | `ssi [34]`, cot [17], SSI hub Q7 | needs his call |
| S7 | Layer 1 "shrink applied twice": keep one shrink and fix only the display? (3 signal days flip if removed) | `ssi [35]`, cot [18], SSI hub Q5 | our proposal: keep one shrink, fix display |
| S8 | Layer 4 sizing 1.20 / 1.00 / 0.80 (Layer 2 confirmation, no spec source found): keep, or revert to his VIX x trend? Also please send the `config.py` and `layer4_regime.py` he is reading (not in our repo) | `ssi [23]`, `[43]` | none found; we keep it |
| S9 | Credit label: code cuts at 300 bp, his April file at 350 bp (312 bp shows "Mild Stress"). Display only | `ssi [22]`, SSI hub Q9, macro hub Q20, A15 | 350 would match his April file |
| S10 | Composite triggers: move the long trigger to about -0.8 and make the short side a display-only caution flag? | `ssi [17]` | our proposal |
| S11 | Layer 2: switch VIX/VIX3M and HYG/LQD to z-voting like the other four rows (best at threshold 0.7, min 2)? CNN and VIX bands already removed for plain z on dev (24 Nov) | `ssi [21]`, `[36]`, cot [19] | our proposal |
| S12 | **Liquidity Exit** respec: the RM leg has not been reachable since 2023; respec (RM falling over N weeks, or RM vs its own 3y range)? | `ssi [32]`, macro hub Q10 | needs his call |
| S13 | Short rule "RM above 75th" is not in live code (live signals have no COT gate); add the April COT gates? | `ssi [38]` | ours: no, live signals use the composite only |
| S14 | **Old sign-off decisions never answered**: FM long gate FM <= 20 or <= 30 (3m +3.13% n=203 vs +2.78% n=274); short percentile gate 85 / 90 / 95 (only >= 95 gives a negative 3m average); Layer 2 min votes (2 of 6, never tested alone); TP x5 / SL x20 vs 10x / 15x; Bollinger overlay needed at all? percentile SSI instead of z (Test 9)? | `ssi [55]`, macro hub Q1-Q4, Q6, Q7, `SIGNOFF.md` | his call; he delegated thresholds (`ssi [58]`) |
| S15 | **NAAIM**: not paying ($1,500 a year, he said "not viable"); StockCharts now supplies it. Confirm drop of the paid feed and that the interim 3-input weighting is closed | `ssi [13]`, C1016-A13, macro hub Q8, Q19, Q21 | ours: close it |
| S16 | NH share at z -0.31: colour or grey (|z| >= 0.5 is the rule)? McClellan too? | C1016-A16 | rule says grey below 0.5 |
| S17 | Vote cut-offs per input and Layer 2 role (hard gate or sizing overlay) and VIX / NFCI back into SSI (currently waived) | macro hub Q11, Q12 | his call |
| S18 | SSI cut-offs: **long on at 20th pct, short at 85th** are still our reused live cut-offs. Confirm | `ssi [58]` | confirm |

**What we show him** (all on dev :8514): today's SSI row and the three scores (daily, weekly, total); the 20 to 25 Nov bridge (2.2); item 23 table (2.3); NAAIM restored after 96 days and AAII from StockCharts (2.1).

**Today's SSI on dev: 26.1th percentile, long signal off, size 0.80x** (24 Nov close: 19.6, long on). Why: the move is breadth plus CTA exposure rising while the S&P fell 0.5%; without Layer 3 today would be 15.8. Detail in 2.2. Tell him before he sees it.

**Open on our side:**

| # | Item | Where |
|---|---|---|
| S19 | Sentiment page items 19 and 20 (row reconciliation, raw z on FM and RBSA, "abstains from tally", define CONFIRMED) | P15, `ssi [37]` |
| S20 | Unrun studies: per-input threshold and window re-tests; stale tests 9, 12, 20, 22 after the 13 Oct rebuild; FM<15 VIX override, CNN F&G, SBI short results never reported | P16, `ssi [46]`, `[56]`, `[57]` |
| S21 | Trendline-break rule in Deterioration; GC=F / CL=F roll check; as-of dates on Signals and Portfolio | `ssi [53]`, `[52]`, `[54]` |
| S22 | Ahil: re-run SSI-as-portfolio-overlay on the corrected SSI | `ssi [59]`, C1016-A26 |
| S23 | Promote SSI dev work to prod and rebuild prod `ssi.db`; mail the 9 and 12 Oct answers (`ANSWERS_DRAFT.md`); copy his April `sentiment_superindex.py` | `ssi [60]`, `[61]`, `[62]` |
| S24 | Wording: "degraded coverage" to "one item missing", "contested" to "N long, M short"; unify the signal rule | `ssi [45]`, `[46]` |
| S25 | Older housekeeping: raw CSVs instead of Drive links, 4 Aug re-run spec, "TAC EASY MONEY" label vs v2 EASY_FLAT, COT card skipped the 25 Sep release, demonstrate SSI accuracy, cross-system status (SSI, portfolio, conviction) | `ssi [31]`, `[33]`, `[49]`, `[50]`, `[51]`, `[63]` |

### 10.2 (b) Macro thresholds, one row per threshold

Values read from `macro_intelligence/CONFIG.yaml` and `engine/proactive_scan.py` on 25 Nov. Percentile window in brackets.

| # | Threshold | Current value | Open question for him |
|---|---|---|---|
| T1 | **CFTC B leg** (FM net/OI percentile, 3y rolling) | B needs FM <= 15th, with VIX >= 25 and HY >= 400 bp | None validates on 3y net/OI (57 cells, 4 Nov). B CFTC leg stays a flag? (`[1e]`, reply owed) |
| T2 | **CFTC D and E** | D: FM >= 95th (2 of 3: VXTS >= 1.18, CFTC >= 95, VIX <= 13). E: FM >= 85th (3 of 3 with CAPE >= 32, NFCI <= -0.15) | He said both are flags (12 Nov). D-confirmed still Provisional (11 episodes, 64% vs 32% base); he will say if validated. A01 is closed by his 12 Nov mail |
| T3 | **CFTC RARE / EXTREME** (3y rolling) | RARE <= 15th or >= 85th; EXTREME <= 5th or >= 95th | Which COT report counts at a given Friday (W14: April 2026 F read the 31 Mar report, public only after the 2 Apr close). Answer is his 12 Nov rule: only the report public at that close. Build owed |
| T4 | **Combo F** | SPX weekly gain >= +3% reclaiming the 50-week average, CFTC <= 50th, active 26 weeks | Same as T3; confirm 50th |
| T5 | **HY spread** (3y rolling) | RARE >= 400 bp and >= 80th; EXTREME >= 500 bp and >= 95th; Combo A leg per his 4 Jun cheat row: 4-week change < -20 bp or > +30 bp (detector still on the 400 bp level, `[5a.1]`) | His "keep about 400, not 330": which HY reading did he mean? (macro hub Q30). Switch A's leg to the 4-week change? |
| T6 | **VIX** (3y rolling) | RARE >= 25 and >= 80th; EXTREME >= 35 and >= 95th; B needs >= 25, D <= 13, G <= 20 | Nothing raised; confirm. Intraday vs close is W32 (8.4) |
| T7 | **VXTS** (VIX3M / VIX, 3y rolling) | RARE < 0.95 or > 1.10; EXTREME < 0.85 or > 1.20; D >= 1.18, G <= 1.0 | W35: does the chatbot hold daily VXTS history, +/-0.10 moves, SPX forward returns? (not answered) |
| T8 | **CAPE** (full history since 1881) | RARE >= 28 or <= 16; EXTREME >= 32 or <= 12; reading 36.44 = 96th (86th since 1990, 40th on 3y) | Which percentile window, or gap from the 20-year median (8.5) |
| T9 | **CPI surprise, Combo C** | +0.2 pp, with WTI 4-week >= +10% and WALCL flat | Test the +0.2 threshold (`[2e]`): OK to keep Trading Economics live and an archive for history? Bloomberg history from his friend? 3-leg replay from Dec 2002 blocked. Two 2024 manual CPI rows (10 Jan, 10 Feb): keep or drop? C stored fire 20 Mar 2026: delete or keep with a note? |
| T10 | **NFCI** | RARE +/-0.3 (pct 20 / 80); EXTREME +/-0.8 (5 / 95); E leg <= -0.15; at -0.3 NFCI was RARE in 152 of the last 157 weeks | His "Keep A's NFCI vote at +/-0.3" plus our new EASY / TIGHT tiers (EASY RARE <= 15th, EXTREME <= 5th; TIGHT RARE >= 85th or 4-week rise >= 0.075, EXTREME >= 95th or >= 0.15): is that the right reading? (`[4.3]`, `[16]`, A05) |
| T11 | **Combo A** | 2 of 4 (NFCI, HY, WALCL, CNH); FEARFUL base rate 25% | Base for A FEARFUL: we recommend about 26% (4-week rule, 26 Fridays later); the 45.8% quoted 25 Oct used the old rule. OK? (macro hub Q32) |
| T12 | **Combo G** | VXTS <= 1.0, HY 4-week widening >= 30 bp, VIX <= 20 | Flag now (12 Nov). D / G label "episodes, hit rate, base" build owed |
| T13 | **A+ early warning** | GSR 4-week rise >= 8 and HY widening >= 30 bp; flag only | 20 episodes, SPX down at 3M 21% vs 31% base: no bearish edge, only deeper drawdowns. Keep as flag? |
| T14 | **Low-n rule** | Validated from 3 episodes; flagged low n below 8 (his 7 Nov: low n never fails) | Closed by him. B ranking under the old "<5 episodes ranks below validated" rule: replaced by "B leads when it fires" (12 Nov), build owed |
| T15 | **Runic proactive scan publish gate** | Publish at |t| >= 2.4 on the best of 1M / 3M / 6M (prototype was 2.0); max 2 new themes a week, 28-day republish gap, themes merge at correlation > 0.6 | OK to raise the gate to 2.4? Not wired into the chatbot yet |
| T16 | **Runic scan flag rule** | Today in the extreme 1% of its own history, or the most extreme in 5+ years (needs 8+ years of data); low n (< 8) x0.85, single-era x0.75 | Does he want these cut-offs, or fewer, bigger cards? |
| T17 | **Nightly timing** | Runs 13:00 ET; wants close data | 8.4 |

Not reviewed in this audit: WALCL, CNH, WTI, CURVE and GSR bands (no open question found for them).

### 10.3 (c) All outstanding issues

**Doubts for him not in section 8:**

| # | Question | Source |
|---|---|---|
| O1 | W11 / W25: threshold evidence pack "attached" never arrived. We resend the zip (`docs/rohit_reply_attachments/`); what is "the new validated bar"? | W11, W25, `[14]` |
| O2 | W24: "which 10 variables, how is closest measured": our answer is drafted (RMS percentile gap, inter-variable only). OK as written? | W24 |
| O3 | W18 / W37: enter any asset on the Conviction page and get BQ, valuation tax, FS, FD and deep dive: how far should it go, and is the on-demand research button ($5 a request, $20 a day caps) acceptable? | W18, conviction hub Q7 |
| O4 | W20: "too many things still suffer from lack of data: discuss on next call". Which data gaps does he mean? | W20 |
| O5 | W33: paste images into the chatbot (not urgent): schedule? | W33 |
| O6 | W46: CCC high-yield spread 11.35 (BCAUOAS) "worth looking at": add as a series or a note? | W46 |
| O7 | 5g.2 / `ssi [26]`: emailed PDF of the nightly report. He gets it daily since 16 Oct; keep this format or the five-part one? Move the send to prod after the merge | `[5g.2]` |
| O8 | IBKR: who owns the connection and what is the technical spec? He wanted some version live with real money by end of Oct | C1016-A25 |
| O9 | Dividend-cut penalty: switch on globally after the verified diff? | CE-04 |
| O10 | Mixed businesses by dominant segment (AVGO hardware, MSFT SaaS, AMZN compounder, DIS compounder) | CE-06 |
| O11 | Telco and regulated-utility framework: he said he is writing it; until then "COVERAGE INCOMPLETE" | CE-07, conviction hub Q3 |
| O12 | Paid data source (EODHD / FMP) and India / NZ / Canada P/E option; send the ticker list | CE-23, conviction hub Q1, Q2 |
| O13 | Agent model: Sonnet 5.5 matches Opus 5.5 on 9 of 10 values at about a third of the cost: switch the default? | CE-28 |
| O14 | Sell ladder: merge HARD and FULL EXIT (replay shows no difference)? Keep BQ cuts? | CE-30 |
| O15 | Which portfolio is "held": your holdings sheet, personal file, or the model book? Also buyback vote, 200 bp gross-margin trend, CEO-quality partial window | CE-35, conviction hub Q5, Q6, Q9 |

**What we show him:** the Runic RUNIC NOTICED tab and its cards; the new Outstanding and Claude reports verified against raw prices (80 of 80); the live-price check (before 560.84 vs market 597.60 for META); mobile fixes (6.1); regression results (10.4).

**Open on our side:**

| # | Item | Where |
|---|---|---|
| O16 | **Prod merge blockers**: 55 PENDING migration blocks (oldest 98 days), 2 with a DEV-ONLY revert (chat history endpoint 500 fix, Slack task bot / systemd); nothing from 5-25 Nov on prod | `docs/memory/PROD_QUEUE.md`, 8.8 |
| O17 | **W60 (reported by the orchestrator session, not re-checked here):** the Claude report shows an EXIT_LONG as reinforcing a LONG. Fix in progress. Not yet a sheet row | W60 |
| O18 | **W42**: every table and sentence in the Claude report must say Long or Short; not started | W42 |
| O19 | **W59 live-price check**: done on dev. One live regression case still fails (`live_price_meta_mtm`: web analyst targets flagged, no META entry rows on the HYBRID route) | 5.4 |
| O20 | **Two golden checks fail**: nightly timing (Runic ran 13:01 ET, before the close) and `GRANULES.NS` Long dated Sun 22 Nov | 5.5, P19 |
| O21 | W58: dev and prod UI get the nightly signal data about 45 minutes late (sync order) | W58 |
| O22 | W36 stock splits (SOXX 5 Nov), W31 dated reports, W21 sign-in link, W35 VXTS answer | P4, P6, P7, P8 |
| O23 | W26 / W55 process: things not pushed to dev, old issues resurfacing | 9 |
| O24 | Ahil: W45 (rules doc, overdue), W44, W43, W34, `[3c]` | 1.4 |
| O25 | Parth: does he have remaining tasks; split portfolio frontend and backend work | C1016-A24, A27 |
| O26 | Phone D1 to D9 data issues | 6.2 |
| O27 | `[7a.1]` item-by-item status for MR-001 to MR-080 (last refresh 25 Oct: 6 done dev and prod, 28 dev only, 31 open, 12 waiting on him); mail drafted, on hold | `[7a.1]` |
| O28 | W41: two Loom videos at the 2:20 mark not watched | W41 |
| O29 | Conviction, our side: override cases 1 and 2 repoint to `conviction_score`, conviction fields into the Claude payload and prompt merge (Ahil), section 5.7 correction, insurer and deep-value valuation modules, Ahil live test of the engine, verify status-unclear items | CE-08, CE-09, CE-21, CE-25, CE-27, CE-51 |

### 10.4 New items added today

| Item | State |
|---|---|
| Claude report EXIT_LONG shown as reinforcing a LONG (W60) | Fix in progress (per the orchestrator session) |
| W42 long / short clarity in report tables | Not started |
| W59 live-price check | Done on dev: META system 560.84 (20 Nov) vs market 597.60, gap +6.55%; 14 unit tests, fast regression 119 pass |
| Today's SSI | 26.1th, long off, 0.80x, see 10.1 |
| Golden regression | 13 of 15 pass; 2 fail (nightly timing, `GRANULES.NS` Sunday date) |

---

## 11. Do not raise: items verified closed or answered

Checked 25 Nov against sheet, hubs, mails and the dev code. If Rohit raises one, the answer is below.

| Item | Why it is closed | Evidence |
|---|---|---|
| D and G as flags, NFCI vote stays +/-0.3, COT as-of-close, B leads, D-confirmed second card | He answered 12 and 16 Nov. **Not closed on our side: build owed** (P1) | mails `1a1cea4da96bf640`, `1a1e5c84ad8eb6b8` |
| SKEW direction | He answered 24 Nov "per my email": information only | SSI hub Q12 |
| CNN and VIX bands in Layer 1 / Layer 2 | Removed for plain z on dev 24 Nov on the user's OK; only the reply is unsent | SSI hub Q6 |
| HYG/LQD as price-ratio level | Switched on dev 24 Nov (SSI 14.3 to 12.1 on 20 Nov) | SSI hub Q10 |
| Low-n episode floor (8 episodes) | He said on 7 Nov 3 episodes passes, below 8 flagged low n, never a fail | macro hub Q26; code `VALIDATED_MIN_EPISODES = 3`, `LOW_N_EPISODES = 8` |
| NAAIM missing for 96 days; AAII proxy | NAAIM restored (StockCharts, 23 Nov); AAII from StockCharts equals aaii.com (-8.90); he also said not to pay the $1,500 feed | job status 23 Nov, macro hub Q21 |
| CFTC percentile window (3y vs expanding) | Answered: 3y ratio percentile decides | macro hub Q23, Q29 |
| Layer 3 never above 15% when CFTC is stale | Answered 4 Oct | macro hub Q15 |
| Stale CAPE (39.95) and as-of dates in the prompt | Fixed on dev (CAPE 36.44 nightly; as-of is the last real close) | 5.1, 8.5 |
| META 560 vs 601 price gap | Live price check on dev (W59) | 5.4 |
| Chatbot false confessions, MSFT / META fabrication | Fixed on dev, regression cases added | 5.1 to 5.3 |
| Phone "new signals not showing / everything limited" | Phone lists equal desktop; his screenshot was prod :8512 (older build) | 6.1 |
| Squeeze / Liquidity Exit placeholders | His 9 Oct item 8 replaced the old cells; item 10 respec answered | macro hub Q5, Q10 |
| 2d CPI basis (17 Sep 3a-3d) | Done 25 Oct; he left it to us | `[2d]` |
| Nightly PDF to him | Goes daily since 16 Oct | `[5g.2]` note |

Rows that look open in the sheet but are answered or fixed (update them): `macro_tasks [10]`, `call tasks C1016-A01`, `phone_audit_nov` D6, `cot [23]`, `ssi [10]` (mapping answered), `ssi [36]`.

---

## Source notes and what I did not verify

- Sheet tabs read: `latest_wttsp_tasks_oct_nov` (W1-W59), `macro_tasks`, `ssi`, `cot_items_17_23`, `wtssp replies` (rows 44-60, mostly Sep-Oct items, only skimmed). Gmail: Rohit mails after 4 Nov (11 messages; bodies not shown by the filter, so mail content comes from the snippets and the reply drafts).
- **Checked today:** prod HEAD, `ssi.db` rows, `positioning.json`, `scan_findings` table, `proactive_scan.py` constants, regression fast (134 passed) and golden (13 passed, 2 failed).
- **Not re-checked:** the item 23 table, the Runic tech replay numbers, 80/80 report check and token costs (taken from the job-status entries); NVDA BASELINEDIVERGENCE 23 Nov signal; the GRANULES.NS date mismatch.
- Rohit's screenshots were not visible (images), so W29 "which 0.1" and the 404 page are reproductions, not his exact view.

### Added 25 Nov (sections 10 and 11): what I could not verify

- His "Wednesday evening, speak twice a week" message is quoted as relayed by the orchestrator session; its date and channel are not in our files.
- **W60** (EXIT_LONG shown as reinforcing a LONG) is not in the sheet or job status yet; state taken from the orchestrator's message.
- Threshold values are read from `macro_intelligence/CONFIG.yaml` and `engine/proactive_scan.py`; WALCL, CNH, WTI, CURVE and GSR bands were not reviewed, and I did not check that the page shows the same values.
- The "our lean" column in 10.1 uses the sheet row's own proposal where one exists; where none exists I wrote "his call".
- Not audited: `wtssp replies` older rows (Aug to Oct), `v2_TODOs` MR items, and whether each of the 55 PENDING migration blocks is still true.
- Hub status text (for example "ANSWERED") is taken as written; I did not re-read the mails behind each row.

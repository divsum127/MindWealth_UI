# MindWealth work summary: 7 to 16 December 2026

For the meeting on Wednesday 16 December.
Last week = Monday 7 to Sunday 13 December. This week = Monday 14 to Wednesday 16 December. The work falls cleanly into those two weeks, so no other boundary is needed.

**How the time figures were worked out.** They are approximate, taken from the timestamps of the Claude Code chats for each task, counting active stretches and leaving out any gap over 15 minutes. They do not include your own reading, thinking or calls. Several chats ran in parallel, so the per-task figures add up to more than the clock time. In total it is **about 6 hours of active clock time (~3h last week, ~3.5h this week), or roughly 12 hours if every chat is counted separately.**

**Dev and prod.** Dev = website :8514 and API :8507. Prod = website :8512 and API :8506. Unless a line says otherwise, **nothing below has been deployed to prod, and most of the code is not committed yet.**

---

# Section 1: Story overview

## The story in one minute

Last week started **(Mon 7 Dec)** with the Runic results going to Rohit sir, and then two things pulled us in different directions: the nightly Signals Report was reaching him empty **(his screenshots, Wed 9 Dec 8:10 AM and Thu 10 Dec 9:07 AM IST)**, and he came back with detailed feedback on Runic, especially that Combo B was not getting the market timing right **(Slack, Wed 9 Dec 1:22 to 1:30 PM IST)**. I fixed the report **(8 to 11 Dec, corrected 10 Dec report re-sent; last layout fix 15 Dec)**, took the CFTC condition out of B as he asked and studied B episode by episode **(Thu 10 Dec, deeper episode study 14 to 15 Dec)**. This week he had a 23-point email waiting **(sent Fri 11 Dec 8:19 AM IST)** plus corrections **(Sun 13 Dec 4:39 PM IST)** and a batch of questions on Slack about NVDA, the SSI page and the VIX label **(Mon 14 Dec 1:04 to 1:27 PM IST)**. I fixed the NVDA valuation bug **(Tue 15 Dec)**, built a large part of his Runic points on dev **(14 to 15 Dec)**, closed out the SSI review **(14 to 15 Dec)**, added the new stocks **(Tue 15 Dec)**, and answered him on Slack **(VIX and G2 on Tue 15 Dec around noon IST, the rest on Wed 16 Dec 12:48 to 1:23 PM IST)**. What is left **(as of Wed 16 Dec)** is the point-by-point email, the by-eye chart reviews, the B timing solution and a short list of decisions I need from him.

## Last week (7 to 13 December)

1. **Closed out the Runic results and turned the nightly macro email back on** (7 Dec, ~30 min). Finalised the 21-page PDF and CAPE Excel, and re-enabled the nightly macro email and alerts on dev. → [Details: Runic results mail and nightly macro email](#1-runic-results-mail-and-nightly-macro-email)
2. **Fixed a security hole on the dev site** (7 Dec, ~15 min). The data routes accepted any login cookie, even a made-up one. Fixed on dev; prod still has it. → [Details: Login cookie security hole](#2-login-cookie-security-hole)
3. **Aligned the VXTS wording on the Sentiment page with his 30 Nov email** (8 Dec, ~15 min). → [Details: VXTS wording on the Sentiment page](#3-vxts-wording-on-the-sentiment-page)
4. **Fixed the broken nightly Signals Report** (8 to 11 Dec, ~2h). He was receiving a report that said "Not available, 0 signals". There were three separate problems: a crash in the data sync, the AI output being cut off mid-answer, and the PDF renderer no longer recognising the report's layout. Fixed them and re-sent the 10 Dec report. → [Details: Nightly Signals Report showing "Not available, 0 signals"](#4-nightly-signals-report-showing-not-available-0-signals)
5. **Set up a proper way to track his Slack requests** (10 to 12 Dec, ~1h). Every ask of his is now a numbered row (S1 to S22) with owner and status in our task sheet. → [Details: Slack task tracking](#5-slack-task-tracking)
6. **Worked on his Combo B feedback** (10 Dec, ~45 min). Took CFTC out of B for now, wrote a fixed test for "timely bottom" with no curve fitting, built the episode table and charts for the by-eye review, and tested three ideas to improve it. → [Details: Combo B: CFTC, timing and episode study](#6-combo-b-cftc-timing-and-episode-study)
7. **Read his 11 Dec email and broke it into 23 work items** (11 Dec, ~30 min). → [Details: Rohit's 11 Dec email (23 points) and 13 Dec corrections](#7-rohits-11-dec-email-23-points-and-13-dec-corrections)

## This week (14 to 16 December)

8. **Built a large part of his 11 and 13 Dec Runic points on dev** (14 to 15 Dec, ~1h of tracked chat time; some of the build time is not tracked separately). Includes G2 at 7% over 6 months, a fixed Friday job, PPI against consensus, and cleaner wording on the cards. → [Details: Rohit's 11 Dec email (23 points) and 13 Dec corrections](#7-rohits-11-dec-email-23-points-and-13-dec-corrections)
9. **Built the 15-minute intraday scan** (14 to 15 Dec, ~50 min). Working in dry-run; not switched on. → [Details: 15-minute intraday scan (point 7 of his email)](#8-15-minute-intraday-scan-point-7-of-his-email)
10. **Fixed the NVDA P/E percentile bug he spotted** (15 Dec, ~30 min). Old earnings were not split-adjusted, so NVDA looked very expensive when it is cheap against its own history. NVDA conviction went from 7 to 11 (MAX). → [Details: NVDA P/E percentile (S18)](#12-nvda-pe-percentile-s18)
11. **Fixed the wrong "CANCEL" label on sell signals** (15 Dec, ~20 min). The site was showing "partial exit, keep half" as CANCEL. → [Details: Yield trap and the CANCEL chip (S19)](#13-yield-trap-and-the-cancel-chip-s19)
12. **Closed out his SSI page review from 2 Dec** (14 to 15 Dec, ~30 min). SKEW row, Layer 2 labels, HYG/LQD explained, and a new "with and without COT" figure. Two points are his decision. → [Details: SSI page, 2 Dec review (S21)](#9-ssi-page-2-dec-review-s21)
13. **Added seven new assets** (15 Dec, ~15 min): BKNG, ES3.SI, MELI, CIFR, WULF, VRT, DRAM, with backtests, and fixed our add-asset process. → [Details: New assets (S8)](#11-new-assets-s8)
14. **Smaller asks** (~25 min together): reviewed the X article on AI hedge-fund systems, checked a suspected $11 OpenAI cost spike, and researched where we could get forward-EPS history. → [Details: Smaller items](#14-smaller-items)
15. **Answered him on Slack and chased Ahil** (15 to 16 Dec, ~2.5h including drafting, checking and tracking). Eleven replies sent, plus a DM to Ahil on the three items with them. → [Details: Slack task tracking](#5-slack-task-tracking), [Details: G2 email question and VIX label (S20, S22)](#10-g2-email-question-and-vix-label-s20-s22)

## Where everything stands

### A. Delivered by mail or Slack

| What | When | Time |
|---|---|---|
| Mail: Runic results for his 30 Nov email, with the 21-page PDF | ~7 Dec | ~30 min for the final edits (the PDF itself was built the week before) |
| Mail: corrected 10 Dec Signals Report re-sent to the US recipients | 11 Dec | part of the ~2h report fix |
| Slack: how long the Runic PDF took ("around 6-7 hours") | 11 Dec | not tracked |
| Slack: G2, was an email sent on 19 Nov | 15 Dec | not tracked |
| Slack: why VIX reads NORMAL at the 90th percentile | 15 Dec | not tracked |
| Slack: B with or without CFTC, plus the HY timing question | 16 Dec | part of the ~2.5h Slack work |
| Slack: X article review | 16 Dec | ~10 min analysis |
| Slack: NVDA P/E percentile | 16 Dec | ~30 min fix |
| Slack: NVDA yield trap and the CANCEL chip | 16 Dec | ~20 min fix |
| Slack: acknowledged the by-eye chart reviews | 16 Dec | few minutes |
| Slack: all points from the 2 Dec SSI review, with two questions back | 16 Dec | ~30 min |
| Slack: holding reply on his 11 Dec mail and 13 Dec corrections | 16 Dec | few minutes |
| Slack: B test noted, solution to follow | 16 Dec | few minutes |
| Slack: A-G improvement ideas to follow after B | 16 Dec | few minutes |
| Slack DM to Ahil: status and ETA on f track vs f stack, the half-page PDF, and blank combo fields | 16 Dec (just after midnight IST) | few minutes |

### B. Done on dev (8507 / 8514), not on prod

| What | Time |
|---|---|
| Login-cookie security fix on the site | ~15 min |
| VXTS wording on the Sentiment page | ~15 min |
| Data sync crash fix + a nightly "is the data fresh?" alert | part of the ~2h report fix |
| Nightly macro email and alerts switched back on (dev cron) | ~10 min |
| Combo B without CFTC, with the new card text | ~45 min |
| Runic points from the 11 and 13 Dec emails (checked by tests; final look on 8514 still to do) | ~1h tracked |
| NVDA / SEC P/E history fix and recalculation of 48 tickers | ~30 min |
| CANCEL label fix on the Conviction page | ~20 min |
| SSI page fixes and the with/without COT line | ~30 min |
| Seven new assets (core engine and dev) | ~15 min |

The nightly report renderer fix is different: it lives in the core engine, so it already applies to the real nightly email.

### C. Ongoing, with me

| What | State | Time so far |
|---|---|---|
| Point-by-point email reply to his 11 Dec mail + 13 Dec corrections | Holding reply sent, full reply owed | ~30 min on reading and planning |
| B test: a solution for the market timing | Study done, solution promised to him | ~1.5h including CFTC and CAPE work |
| By-eye chart reviews: B, G2, E, A FEARFUL, C | Prep done, reviews not started. He wants these done by hand | ~20 min prep |
| A-G improvement ideas | Four draft ideas exist, promised after B | included in the B time |
| Intraday scan | Built in dry-run, cron not installed | ~50 min |
| Nightly report | 15 Dec PDF now shows 67 rows and 12 shortlisted, but the badge still says "Not available" and the headline is a placeholder. No "fixed" message sent yet | part of the ~2h |
| New assets | Added, but in the 15 Dec signal file I only see VRT and ES3.SI. BKNG, MELI, CIFR, WULF, DRAM need a check. Reply to him on BKNG not sent | ~15 min |
| 5-year forward CAPE | Answer drafted, not sent. Data sources researched | ~5 min research + part of B time |
| New from him this morning: an NVDA short in the Claude report that makes no sense (progress 0.70 with 0 days elapsed, entry price 50 vs 123.62, negative target) | Tagged to me and Ahil, not started | not started |
| Commit and deploy all of the above to prod | Not started | not tracked |

### D. Waiting on Rohit sir or Ahil

| What | Waiting on | Since | Time spent by us |
|---|---|---|---|
| Keep B as the live rule, given it drops to 6 episodes with HY known at the close? | Rohit | 16 Dec | part of the B time |
| Should VXTS vote on the z instead of the ratio? | Rohit | 16 Dec | part of the SSI ~30 min |
| Should HYG/LQD "risk off" stay a contrarian long vote? | Rohit | 16 Dec | part of the SSI ~30 min |
| Show "elevated" for VIX when only the percentile is high? | Rohit | 15 Dec | not tracked |
| f track vs f stack, and whether f track fired a buy on 20 Nov | Ahil | 10 Dec | none from us |
| Half-page PDF: 2006-2026 against each bear market, 4 portfolio versions | Ahil | 10 Dec | none from us |
| Are blank combo fields ever read as 0 in the C++ code? (point 17) | Ahil | 11 Dec | none from us |
| Editable start/end dates, bear-market comparison, shorting test | Ahil (his message of 16 Dec, 4:40 AM) | 16 Dec | none from us |
| Look further back for prior lows in support levels (Uber example), and coordinate with me | Ahil, with me | 16 Dec | none yet |

---

# Section 2: Technical detail

Grouped by task, in the order they happened.

## 1. Runic results mail and nightly macro email

- **Date / time taken:** 7 Dec, ~30 min.
- **What was needed:** finalise the reply to his 30 Nov email, and restart the nightly macro email that had been held since 3 Dec.
- **What was wrong:** in the CAPE Excel the gap columns were formulas with no cached values, so they showed blank in most viewers.
- **Fix:** the script now writes values (1,751 rows filled, largest gap 0.48). PDF trimmed to 21 pages. Cron line for `run_macro_nightly.py --email --tier-alerts` restored.
- **Files:** CAPE check script, `pdf/build_pdf.py`, dev crontab.
- **Status:** mail sent; nightly email live from dev.

## 2. Login cookie security hole

- **Date / time taken:** 7 Dec, ~15 min.
- **What was wrong:** every `/api/*` data route on the site returned live data to anyone sending `mw_access_token=<anything>`.
- **Root cause:** the middleware only checked that the cookie existed, then called FastAPI with the server's own API key.
- **Fix:** the cookie is now validated against `/api/v1/auth/me`, cached for 60 seconds. API outage returns 503 and is never treated as logged in.
- **Files:** `MindwealthUI_Vue/server/middleware/bff-auth.ts`, `server/utils/session-check.ts`, `test/bff-session-check.spec.ts`.
- **Tests / numbers:** 213 vitest tests pass; a placeholder cookie on 8514 now gets 401 (was 200).
- **Status:** dev. **Prod 8512 is still affected.** Not checked with a real logged-in session.

## 3. VXTS wording on the Sentiment page

- **Date / time taken:** 8 Dec, ~15 min.
- **What was wrong:** the Macro card followed his 30 Nov wording, but the Sentiment row still said contango/backwardation and showed an unlabelled 5-year percentile.
- **Fix:** the API now passes the Macro card's VXTS reading through, so the row reads for example `NORMAL · 13th pctile 3yr (context only) · as of 2026-12-07`, with INVERTED / STEEP at RARE or EXTREME.
- **Files:** `api/services/reports_service.py`, `tests/test_sentiment_vxts_macro_context.py`, Vue `server/utils/sentiment-mapper.ts`.
- **Tests:** 6 pytest, 214 vitest.
- **Status:** dev, uncommitted at the time of logging.

## 4. Nightly Signals Report showing "Not available, 0 signals"

- **Date / time taken:** 8 to 15 Dec, ~2h.
- **What he saw:** on 9 and 10 Dec he sent screenshots of the nightly email with 0 signals. We told him on 10 Dec it was fixed, and it wasn't yet.
- **Root causes, in the order we found them:**
  1. `update_trade_data.sh` crashed on every run from 1 Dec, because an empty shortlist CSV raised `EmptyDataError`. This also stopped the Conviction daily pipeline.
  2. The Claude calls hit their output token cap. Five of eight groups needed 23K to 35K tokens against a 20K cap, and a cut-off answer was counted as success.
  3. The PDF renderer matched the model's exact section headings. The model's layout had changed, so a complete report rendered as empty.
  4. The appendix was one fixed-height page, so long tables were clipped.
- **Fixes:** treat the empty CSV as an empty table; stream the Claude calls with a 64K limit and retry any group that is cut off; make the renderer find sections by content and fall back to our own signal rows; paginate the appendix. Added a nightly freshness alert that also checks the PDF.
- **Files:** UI `src/utils/atomic_io.py`, `scripts/check_data_freshness.py`; core `claudeai_agent.py`, `send_email.py`, plus their tests.
- **Tests:** renderer 11/11, freshness 9/9, fast regression pass (201).
- **Commits:** UI `176f70ecd`; core `46d3ef913`, `22688fd68`. The later 15 Dec renderer changes are uncommitted.
- **Status:** first run with the last fix was the 15 Dec report. I checked that PDF today: **67 rows analysed, 12 shortlisted, 12 long / 0 short, top composite 83 (UBER)**, so the empty front page is gone. **Still open:** the badge next to the title says "Not available" and "Tonight's headline" is the fallback sentence. The sync-crash fix is not on prod, so prod Conviction is still stuck at 30 Nov.

## 5. Slack task tracking

- **Date / time taken:** 10 to 16 Dec, ~1h for the tracking itself. Includes ~15 min to connect Slack to Claude Code on 10 Dec.
- **What was done:** read the channel and DMs, created rows S1 to S22 in the `slack tasks` tab with his exact messages, owner, status, open questions and reply text. Kept current daily. Also added two reusable skills for writing and sending Slack replies in thread.

## 6. Combo B: CFTC, timing and episode study

- **Date / time taken:** 10 to 16 Dec, ~1.5h, plus ~20 min for the episode prep.
- **What he asked (Slack, 9 Dec):** go with no-CFTC for now, and come back with a B rule that uses sensible logic, not fitting, and buys "not too early and not too late". He then asked whether each fire inside an episode catches a local bottom.
- **What was done:**
  - `named_combos.B.cftc_mode: flag`, so B = VIX ≥25 and in its top 20%, plus HY ≥400bps and in its top 20%. CFTC becomes a side flag. Episodes since June 2009 go from 4 to 8.
  - Fixed a timing test up front, with no parameter sweep, and scored every episode and every fire day against it.
- **Numbers:**

| Sample | Episodes | Timely | Early | Too early | Wrong |
|---|---|---|---|---|---|
| Since 2009 | 8 | 6 | 1 | 1 | 0 |
| Since 1997 | 20 | 7 | 1 | 2 | 10 |

  - All 10 wrong episodes are in the 2000-02 and 2007-08 bear markets. B's weakness is firing early in a real bear market, not firing late.
  - In the good episodes, 81% of fire days were at or near a local bottom. In the bear-market episodes, 34%.
  - If we use the HY value that was actually known at the close, live B goes from 8 episodes to 6 (5 of 6 up at 3 months, +7.9 points).
  - We tried a pre-2009 CFTC proxy. One version shows +11.8 points but drops to +6.8 with HY known at the close; the other shows no edge. We did not switch.
  - Three bear-versus-correction filters were tested. None beat current B.
- **A-G ideas (not built):** (1) a warning on B when SPX is more than 5% below the previous B fire within 12 months, (2) a stand-aside on B when the Chicago Fed financial conditions index is above zero, (3) suggest buying in steps on repeat fires, (4) flag E strongly only when HY spreads are also up 40bps over 13 weeks. All are on few episodes and not yet judged.
- **Files:** `macro_intelligence/CONFIG.yaml`, `combo_detector.py`, `combo_legs.py`, `combo_cards.py`, `nightly_run.py`, `macro_service.py`, `tests/test_combo_b_no_cftc.py`, `docs/ssi_validation/rohit_9dec_b_timing/`, episode table and 19 charts in `docs/ssi_validation/rohit_9dec_slack/`.
- **Status:** dev, uncommitted. By-eye verdicts are deliberately blank for me to fill in.

## 7. Rohit's 11 Dec email (23 points) and 13 Dec corrections

- **Date / time taken:** 11 Dec ~30 min for reading and mapping; 14 to 15 Dec ~1h of tracked chat time for the build. Some build time is not tracked separately.
- **Built on dev:** points 1, 3 (built, switched on for G1 only so far), 4, 5, 6, 9, 10, 14, 15, 18 (posture part), 21 and 22. In plain terms:
  - G2 measured at a 7% move over 6 months
  - the Friday job no longer runs before the US close, and 26 Fridays of fires were rebuilt from closing data
  - E, C and A FEARFUL taken out of the posture
  - F's missing 2009 episode added
  - PPI uses the Trading Economics consensus, and a bug that stored each print against the next month's release date is fixed
  - evidence wording on the cards rewritten in one place
- **Tests:** 628 macro tests pass, fast regression passes.
- **Files:** `src/macro_intelligence/` (engine, jobs, `evidence_wording.py`, `hy_release.py`), `CONFIG.yaml`, `macro_service.py`.
- **Status:** dev, uncommitted. Needs a look on 8514 to confirm it all renders. **The replacement Friday cron line is not installed and has to go in before Friday 18 Dec, 17:30 UTC.** The remaining points and the reply mail are pending. Point 13 refers to an audit doc link that was not in his mail.

## 8. 15-minute intraday scan (point 7 of his email)

- **Date / time taken:** 14 to 15 Dec, ~50 min.
- **What was built:** a scan of the macro variables every 15 minutes with its own store so intraday values never mix with closes, flash rules, and a held / faded result at the close. Backfilled 59 sessions.
- **Tests / numbers:** 17 new tests. On his rules as written it would have sent **83 emails on 25 of 59 sessions, up to 9 in one day**, and 39 of them only say a reading crossed back.
- **Status:** dry-run only. Cron not installed, no real email sent.

## 9. SSI page, 2 Dec review (S21)

- **Date / time taken:** 14 to 15 Dec, ~30 min.
- **Point by point:**
  - SKEW row is back as information only. It reads "high" at his 148.46 and "normal" at 143.61.
  - Layer 2 labels now say 5 signals, at least 2 of 5.
  - HYG/LQD: the -0.63 was the 4-week % change, not a z-score. The z is -0.68 on both sides, and the row now says so.
  - VXTS votes on the ratio (below 0.952 long, above 1.053 short), and the page says so. Voting on the z would have added long votes where SPX was up after 12 weeks 64% of the time against 74% normally.
  - HYG/LQD "risk off" is a contrarian long vote. Those episodes were followed by SPX up after 12 weeks 86% of the time against 74% normally.
  - New with/without COT figure:

| | With COT | Without COT | Without all of Layer 3 |
|---|---|---|---|
| His screen (30 Nov) | -0.10 | -0.27 | -0.37 |
| 14 Dec close | -0.52 | -0.81 | -0.85 |

- **Files:** `src/sentiment_superindex/engine/without_cot.py` (new), `api/services/reports_service.py`, `tests/test_ssi_without_cot.py` (6 pass), Vue mapper.
- **Status:** live on 8514 after the dev API restart on 15 Dec. Uncommitted. Answer sent 16 Dec with the two questions.

## 10. G2 email question and VIX label (S20, S22)

- **Date / time taken:** 14 to 15 Dec, not tracked separately.
- **G2:** no email went out on 19 Nov, because G2 in its current form only went live on 8514 around 3 Dec; the 19 Nov date is calculated backwards with the new rule. He replied "ok".
- **VIX:** NORMAL at the 90th percentile is per his May spec. RARE needs VIX above 25 **and** above the 80th percentile; EXTREME needs above 35 and the 95th. On 11 Dec it was 23.25. It did turn RARE on 10 Dec at 26.23. We offered to show "elevated" when only the percentile is high.

## 11. New assets (S8)

- **Date / time taken:** 15 Dec, ~15 min.
- **What was done:** added BKNG, ES3.SI, MELI, CIFR, WULF, VRT and DRAM to `data/stake.csv` (214 symbols) and `data/observationstake.csv`, ran success-rate backtests (also for CEG, VST, BE, TLN, NEE, GEV, CAT, GNRC), restarted the dashboard on 8505.
- **Also fixed:** the add-asset process was only writing India success-rate files. New script `scripts/run_success_rate_new_symbols.py`; a hard-coded end date in `fetch_missing_ipo_dates.py` removed.
- **Caveats:** DRAM (Roundhill memory ETF) listed on 2 Apr 2026, so several strategies have no results. GLXY.TO and BIPC.TO throw Yahoo errors.
- **Status:** core repo, uncommitted. In the 15 Dec signal file only VRT and ES3.SI appear; that may just mean the others had no signal, but it needs checking before we tell him they are live.

## 12. NVDA P/E percentile (S18)

- **Date / time taken:** 15 Dec, ~30 min.
- **What he saw:** NVDA at a P/E of 16 shown as the 93rd percentile of its own history.
- **Root causes:**
  1. SEC earnings per share were not split-adjusted, while Yahoo prices are. NVDA has split six times, so its old P/Es came out tiny.
  2. Some old 10-K tables were read in reverse column order (NVDA, MSFT, NKE, MAR, UPS).
  3. EPS was dated by period end instead of filing date.
  4. Trailing 12 months was being summed across a missing quarter, and stale EPS was carried forward.
- **Fix and result:** fixed all four and recalculated the 48 SEC-sourced tickers on dev. **NVDA: percentile 92.8 → 4.9, P/E 13.28, conviction 7 → 11 (MAX).** 9 tier changes in total: NVDA, AMZN, BRK-B, NKE, BAC, AVGO, DIS, BNS.TO, UBER. Some of those moved only because fundamentals were refreshed in the same run.
- **Files:** `pe_history_core.py`, `pe_history_sec.py`, `pe_history_sec_legacy.py`, `fundamentals_enriched.py`, `tests/test_pe_history_split_adjust.py` (new).
- **Tests:** 330 conviction tests pass. Store backed up before the recalc.
- **Status:** dev, uncommitted. Prod not recalculated. UBER went MAX to TACTICAL because its trailing EPS moved from 4.6 to 1.7, worth a sanity check.

## 13. Yield trap and the CANCEL chip (S19)

- **Date / time taken:** 15 Dec, ~20 min.
- **Findings:** NVDA is not a yield trap (yield 0.78% against a 6% line). The panel heading made it look like one.
- **Root cause of CANCEL:** the Vue verdict mapper turned any sell verdict it did not know into CANCEL, so "partial exit, keep 50%" on a short showed as CANCEL.
- **Fix:** sell verdicts shown as they are, with LONG / SHORT chips, "keep N%", a separate sell count, and "Yield trap gate · not fired".
- **Files:** Vue `server/utils/mindwealth-data.ts`, `utils/conviction-display.ts`, conviction components, `test/conviction-sell-verdicts.spec.ts`.
- **Tests:** 228 vitest pass, build OK.
- **Status:** dev 8514, uncommitted. Not prod.

## 14. Smaller items

| Task | Result | Time |
|---|---|---|
| X article, "How to Turn Your AI Into a Hedge-Fund Trading System" | Mostly a pitch for a paid tool. Four things worth taking: tighten the backtest, add trading costs, use data as known on that date, test on unseen years. About 2 to 3 weeks | ~10 min |
| OpenAI cost check ($11 in two days?) | Could not confirm or refute, we have no usage-level key. MindWealth shows almost no OpenAI calls since 3 Dec; nightly jobs run on Claude. Needs a look at the OpenAI dashboard by key and model | ~10 min |
| Forward-EPS history sources | Best option is one export from Bloomberg or LSEG (I/B/E/S). Best free option is old S&P estimates files on the Wayback Machine, from 2003 with gaps. For 20 years of testing we would need EPS from about 2001 | ~5 min |
| How long the Runic PDF took | Rebuilt from timestamps: about 2h on the PDF, about 4.5h for the whole 3 Dec build. Slack answer given as "around 6-7 hours"; he asked again by mail on 13 Dec, so the mail reply should say the same number | not tracked |

---

# Section 3: Doubts to ask

## Already asked, waiting for an answer

### 1. Should B stay the live rule, given the HY timing?
On 9 December Rohit sir wrote on Slack "for now lets go with no-cftc based on your tests", and his 13 December email confirmed the live rule as the live detector without CFTC. In the same set of emails (11 Dec, point 3) he asked us to use only values that were actually available at decision time. These two interact. The HY spread for a day is published later, so if we are strict and use the HY value known at the close, B drops from 8 episodes to 6 (5 of 6 up after three months, +7.9 points instead of +12.1). The episodes that drop out are 24 June 2016 and 3 January 2019, both good ones. I asked him on Slack today: should we still keep it as the live rule? The follow-on question is which HY value the B card and any future CFTC comparison should use.

### 2. Should VXTS vote on the z-score or on the ratio?
In his 14 December Slack message, forwarding the 2 December review, he pointed out that VIX/VIX3M has a signed z of -1.12, well past the 0.5 cut-off, and yet it shows as not voting. The reason is that this row votes on the raw ratio (long below 0.952, short above 1.053) and not on the z. We checked what would have happened if it voted on the z: it adds extra long votes, and after those SPX was up 12 weeks later only 64% of the time, against 74% normally. My recommendation is to leave it on the ratio, but it changes how the score is built, so it is his call. Asked on Slack today.

### 3. Is HYG/LQD "risk off" really meant to be a long vote?
Same message of 14 December. He noted that counting "risk off" as a long vote is a contrarian reading of credit stress, while the spec treats a falling HYG/LQD as a stress warning (it is part of Combo G), and asked us to confirm that is intended. Historically the contrarian reading has held up: after those episodes SPX was up 12 weeks later 86% of the time against 74% normally. We have left it as a long vote until he says otherwise. Asked on Slack today.

### 4. Should VIX show "elevated" when only the percentile is high?
On 14 December he asked "had we speccd to call VIX NORMAL at a reading like 90th percentile?" We had: his May spec needs VIX above 25 and above the 80th percentile to call it RARE, and on 11 December VIX was 23.25. The label is correct but it looks odd next to a 90th percentile. On 15 December I offered to add a middle label, "elevated", for when the percentile is high but the level is still under 25. No answer yet.

## To raise with him, not asked yet

### 5. Confirm the call, and its date and time
On 9 December he wrote "ill call you thursday india evebning to discuss each episode under 4 if youve not found a soluti0on by then". That Thursday was 10 December and has passed. We have been preparing for **Thursday 17 December, India evening, but that date is our assumption; he has not confirmed it.** On 13 December he also emailed: "As we have discussed before it's your responsibility to organize calls regularly, not me asking for it." So the right move is for me to propose the slot today.

### 6. The live B rule and the B rule as he wrote it are not the same
His 30 November text describes B with VIX at 28 or more and HY as an OR condition. The live detector uses VIX at 25 or more and in its top 20%, AND HY at 400bps or more and in its top 20%. His 13 December mail picked the live detector, so we are building on that. It is worth saying this out loud once on the call, so that when he reviews episodes by eye we are both looking at the same set of dates.

### 7. What cut-offs decide the verdict on a B episode?
He gave the definition in words on 9 December: early is fine, too early is not, late is not, and an important bottom is one after which price "sustainably rises". To score episodes we had to pick numbers: timely means SPX never fell more than 5% below the first fire price and was higher later, early means a dip of 5 to 10%, too early means more than 10%. These cut-offs are ours. They matter, because 1998 and 2020 are marked too early only because the dip was deep, even though the actual low came 6 and 19 days after the first fire. Does he agree with 5% and 10%, or would he judge those two as good calls?

### 8. The four ideas for improving A-G
He wrote on 9 December "you should feel free to improve A-G and feel free to check with me any rationale / variable you are using". Before building anything, these are the four I would check:
1. On B, show a warning if SPX is more than 5% below the previous B fire within the last 12 months. It would have flagged 6 of the 10 wrong episodes and none of the timely ones.
2. On B, stand aside when the Chicago Fed financial conditions index is above zero. It catches the 2007-08 fires, and together with idea 1 flags 8 of the 10 wrong episodes.
3. On the B card, suggest buying in steps on repeat fires instead of all at once on the first one, since later fires are often the local bottoms.
4. On E, only flag it strongly when HY spreads are also up 40bps or more over 13 weeks (5 of 11 followed by a lower market a year later, against 0 of 7 for E today).

All four are tested on the same history we found them in and rest on few episodes, so they are "not yet judged". The question is whether the reasoning makes sense to him.

### 9. Does CFTC stay out of B for good, or only for now?
His own words on 9 December were "for now lets go with no-cftc" and "with the understanding that its not exactly what we want". On 11 December he sent a comparison and called it "a genuine trade-off, not a clear win either way": CFTC gives fewer and cleaner signals, without it we catch more but have no edge back to 1997. It would help to know what evidence he would need to see to bring CFTC back, otherwise this stays open indefinitely.

### 10. How long should G2 stay on screen: 3 months or 6?
In his 11 December email, point 5 says G2 stays on screen for 3 months after the last fire, but point 1 moves G2's test to a 7% fall within 6 months. With 3 months the current G2 card would disappear on 9 February 2027, before its own test window has finished. With 6 it stays until 9 May 2027. I have used 6 on dev. Which does he want?

### 11. F now grades "No better than normal". Should it still move the posture?
After we added the missing 2009 episode, F is right in 8 of 9 cases. That sounds strong, but the market was up 79% of the time anyway, so the edge is just under the +10 points his grading needs. By his rules it is now "No better than normal". He asked for E, C and A FEARFUL to come out of the posture; does F come out too, or stay?

### 12. Is he happy with the new name for Combo D?
Combo D used to display as "FOMO Top". In rewriting the cards on 14 December we renamed it to "Complacency (dip warning)". That wording was chosen by us and did not come from him, so he should see it and approve or change it before it goes to prod.

### 13. Which combos should send their own alert email?
On 14 December he asked why he got no email when G2 fired, and reminded us that he wants subject lines with a clear action, for example "Combo D fired, temporary correction likely". We told him that D and D-confirmed get their own alert on the day they fire. B, C, E and F do not have that today. Does he want a same-day alert for those as well, or is the nightly email enough for them? B seems the most obvious yes.

### 14. How noisy can the intraday alerts be?
We built the 15-minute scan he asked for in point 7 of his 11 December email and replayed his rules over the last 59 sessions. They would have sent 83 emails on 25 days, up to 9 in a single day, and 39 of those only say that a reading crossed back. Before we switch it on: can a cross-back email wait until it has held for two scans, or does he want every one?

### 15. The forward-EPS data: does he have Bloomberg, LSEG or FactSet?
On 10 December he asked whether we can look at 5-year forward CAPE, after a Jurrien Timmer post. To test that we need the history of analysts' earnings estimates as they stood at the time, which we do not have and cannot get properly for free. A paid terminal is roughly $12k to $32k a year, but if he already has access to one, a single Excel export of S&P 500 forward EPS from about 2001 would be enough. (He probably meant test 5, Combo E; test 4 is B and has no CAPE.) The reply to him on this is drafted and has not been sent.

### 16. Where is the audit doc link?
Point 13 of his 11 December email says "Audit doc (link below): read sections A to J", but there is no link in the mail. Point 12, the refreshed cheat sheet, depends on Table J from that doc, so both are blocked until he sends it.

## To decide internally (with Ahil, or my own call)

### 17. How often should EPS be refreshed after earnings?
Part of why NVDA looked wrong is that the daily conviction update never refreshes EPS. Most records had their last full recalculation on 25 October. After the next earnings season this will drift again unless we schedule a full recalculation after companies report. Do we automate that, and how often?

### 18. When do we switch on the intraday scan and install the new Friday cron?
Two schedule changes are ready and not installed. The intraday scan cron can wait for the answer to doubt 14. The Friday job cannot: **the new cron line has to be in before Friday 18 December, 17:30 UTC (11:00 PM IST), or this week's Friday job stores nothing.**

### 19. What goes to prod, and when?
Almost all of the last two weeks is on dev only and uncommitted. Two items should not wait for a big release: the login-cookie security hole is still open on prod 8512, and prod's Conviction data has been stuck at 30 November because the sync-crash fix is not deployed there. I would propose shipping those two first.

### 20. Ahil's three items have no dates yet
f track vs f stack (10 Dec), the half-page bear-market PDF (10 Dec) and the one-line confirmation on blank combo fields in the C++ code (11 Dec). I messaged Ahil on 16 December asking for status and an ETA; the only reply so far is "Ok". Rohit sir has since added more for Ahil (editable dates, bear-market comparison, a shorting test, prior lows for support levels), so this list is growing.

## Older questions still open in our records

These are from earlier months and are still marked open in the feature hubs. They are not for today unless there is time.

| Topic | Question | Asked | State |
|---|---|---|---|
| SSI | Short signal gate: 85th, 90th or 95th percentile? | 12 Aug | No reply |
| SSI | Move SSI from z-score to 3-year percentile? | 12 Aug | No reply |
| SSI | Change take-profit / stop-loss to TP×5, SL×20? | 12 Aug | No reply |
| SSI | COT Fast Money long gate: below 20 or below 30? | 12 Aug | No reply |
| SSI | Is the Bollinger overlay a requirement at all? | 12 Aug | No reply |
| SSI | RBSA cap: his mail says both 15% and 22.5% in different items | Not asked | We use 15% |
| SSI | Drop Asset Manager positions from CFTC signals, as he suggested on the 16 Oct call? His own specs still use them | Not asked | Needs confirmation |
| Macro | Is D-confirmed "validated"? He said he would confirm separately | 16 Nov | Waiting on him |
| Macro | G's VXTS threshold: he thought the triggers were 1.1 and 0.9 | 30 Oct | Answer drafted, never sent |
| Conviction | Valuation framework for telcos and utilities | 1 Sep | He owes the spec; marked "not covered" until then |
| Portfolio | Formal sign-off on $10M book and N=60 positions | 20 Jul | Research answers it, his sign-off pending |
| Portfolio | IBKR integration: owner and technical spec | 21 Jul | Discussed on mail, spec not written |
| Signals | Qualification design (day-count, floors, Tier A cut) before the prompt merge | 14 Sep | Pending from Ahil |

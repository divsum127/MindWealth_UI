# Rohit 30 Nov 2026 email: checks (agent R4)

Evidence date 2026-12-03. Scripts in this folder rebuild every number (`a_cftc.py`, `a_cftc_leak.py`, `b_cape.py`, `c_cape_xlsx.py`); raw output in `results/`. Nothing outside `checks/` was written. Machine summary: `results/checks.json`.

## A. CFTC reading on 26 Nov (-225,274)

**Short answer.** The 95th shown next to -225,274 is the 3-year rank of net/OI (94.87, rounded to 95). The tier uses the unrounded number, so it was RARE (needs 95.00 for EXTREME). The next report (24 Nov, released Fri 27 Nov) ranked 95.51 and the tier became EXTREME on 30 Nov. The 27 Oct to 17 Nov move is real positioning, not a unit break.

Raw fast-money net, open interest (OI), net/OI, and ranks for each weekly report (positions dated Tuesday, public the Friday after). All series use the restated E-mini-equivalent units (`cftc.unit_basis`), so there is no seam.

| Report (Tue) | Public (Fri) | FM net | Open interest | Net/OI | 3y rank of net/OI (decides) | Full-history rank of net/OI (context) | 3y rank of raw net | Full-history rank of raw net |
|---|---|---|---|---|---|---|---|---|
| 6 Oct | 9 Oct | -415,910 | 1,949,777 | -21.33% | 10.2 | 2.5 | 19.1 | 30.9 |
| 13 Oct | 16 Oct | -410,518 | 1,948,056 | -21.07% | 12.1 | 2.8 | 22.3 | 31.9 |
| 20 Oct | 23 Oct | -372,870 | 1,954,969 | -19.07% | 26.8 | 6.0 | 35.0 | 39.6 |
| 27 Oct | 30 Oct | -399,879 | 1,978,590 | -20.21% | 19.7 | 4.5 | 26.8 | 34.0 |
| 3 Nov | 6 Nov | -366,870 | 2,013,852 | -18.22% | 34.4 | 8.0 | 38.2 | 40.8 |
| 10 Nov | 13 Nov | -294,691 | 2,048,000 | -14.39% | 66.9 | 19.9 | 75.2 | 57.2 |
| **17 Nov** | **20 Nov** (on the page 23 Nov to 27 Nov) | **-225,274** | 2,129,804 | **-10.58%** | **94.90** | **44.8** | 95.54 | 72.0 |
| 24 Nov | 27 Nov (page from 30 Nov) | -216,622 | 2,213,110 | -9.79% | 95.54 | 50.7 | 95.54 | 73.2 |

(Rank = share of readings at or below today's, 0 to 100. 3y window = 157 weekly readings. Full table incl. Sep: `results/a_cftc_weekly.csv`. The stored page ranks were 94.87 and 95.51; this table recomputes on the current series, so the 17 Nov rank differs in the second decimal (window edge), same conclusion.)

- **Rounding.** Stored 26 Nov value: `net_oi_pctile_3y` = 94.8718 (runic.db `daily_readings`, var CFTC, 2026-11-26), tier RARE. Display rounds to 95; tier compares the unrounded value to `extreme.high_pctile: 95` (`CONFIG.yaml` CFTC block). So it is 94.9, not 95.0. First EXTREME row is 2026-11-30 (95.51).
- **What the number says.** The 3y window runs from -23.5% to -7.1% net/OI, every reading net short. 95th percentile means "less net short than 95% of the last 3 years" (level about -10.4%). It is not a net-long reading. Full-history rank is only 44.8 to 50.7, which is why the full rank is context only.
- **Real positioning, not unit/data.** Net short shrank 44% in three weeks (-399,879 to -225,274) while OI rose 7.6% (1.979M to 2.130M). No weekly jump of the kind a contract redefinition makes (a redefinition scales net and OI together; here OI moved a few percent per week). The raw-net rank agrees (95.5), so the answer does not depend on using net/OI. Caveat: one OI outlier sits on 15 Sep (2.48M, quarterly roll week), which gave an 81.5th reading that week; it is not in the Oct to Nov window.
- **Found while checking (needs a decision, not Rohit's question).** The stored `daily_readings` rank for CFTC used the position date, not the public date, from 16 Jun to 30 Oct 2026: 62 of 151 rows show a net/OI belonging to a report not yet public (e.g. dated Tue 27 Oct, `source_date` 20 Oct, raw net -372,870 but net/OI -20.21% and rank 19.7, which are the unreleased 27 Oct report). From 2 Nov the rows are consistent (net, OI, rank all from the same public report). This is exactly Rohit's decision 6 (F: only the COT public at that week's close) and is why he saw -399,879 at the 20th on 27 Oct (he was looking at a figure that was public only on 30 Oct). Rows listed in `results/a_leak_rows.json`. Re-derive needed for any hit rate built on these readings (R3 owns F).

## B. CAPE percentile window

- **Window used:** full history. `CONFIG.yaml` CAPE: `pctile_window: full`, `pctile_start: 1881-01-01`. Stored 26 Nov value 97.7 = full-history rank (3y rank is 64.9). So the numbers in the alert were always full history; only the label said 3yr (hard-coded in `tier_alerts.py`).
- **Label fix:** `_window_labels()` in `src/macro_intelligence/output/tier_alerts.py` reads the window from CONFIG ("since 1881", "3yr" only for rolling variables, "(net/OI)" for CFTC). That change is in the working tree (uncommitted); the 23 Nov ledger entry fixed the briefing header and chatbot only. The next nightly run on this tree (3 Dec 21:30 UTC) should be the first alert to carry the correct label, if the change stays in the tree; the last sent alerts (to 2 Dec) predate it.
- **Distribution (Jan 1881 to 23 Nov 2026, 1,752 monthly points; the last two are 1 Nov 39.82 and the 23 Nov live estimate 38.21):**

| Item | Value |
|---|---|
| Mean | 17.83 |
| Standard deviation (sample) | 7.67 |
| Median (50th percentile) | 16.63 |
| 2nd percentile | 6.36 |
| 5th / 95th percentile | 7.96 / 33.18 |
| Current CAPE (23 Nov, multpl) | 38.21 |
| Current percentile (full history) | 97.7th |
| Same value on 3y window | 64.9th |

Source `results/b_cape_stats.json`. Series file `macro_intelligence/data/cape_history.csv` holds one value per month (dated the 1st) from 1871; 1871 to 1880 is excluded by `pctile_start`.

## C. CAPE Excel

`cape_multpl_vs_shiller.xlsx` (this folder). Sheet "Side by side": month, multpl CAPE, Shiller CAPE, gap (formula = multpl minus Shiller), gap %. Sheet "Summary": stats and decade table.

- Shiller file fetched 3 Dec 2026 from the shillerdata.com download link (the econ.yale.edu URL answers but is an old copy ending Sep 2023). Latest Shiller point is Nov 2026 = 39.37 (price is the 12 Nov close).
- Overlap: Jan 1881 to Nov 2026, 1,751 months. Mean gap -0.0002, mean absolute gap 0.005, largest 0.48 (Oct 2026). Correlation 0.999996. Not a single month differs by 1 point. Before 2026 the two are identical to rounding. The Oct and Nov 2026 gaps (+0.48, +0.45) come from the latest months where multpl uses a newer price and Shiller's file is a month-average/12 Nov price.
- Important wording point for the reply: our file has no true daily history. multpl publishes one value per month in the page we scrape, plus a live current-day estimate. So "multpl daily vs Shiller monthly" can only be compared monthly. The one intramonth point we hold is 23 Nov = 38.21 (vs Shiller Nov 39.37, whose price is 12 Nov).

## D. WTI FRED spot (DCOILWTICO)

- **Live on dev:** from the nightly of 4 Nov 2026. First stored row with source "FRED: DCOILWTICO (WTI spot, Cushing)" is `daily_readings` 2026-11-04 (3 Nov was the last CL=F row). Job status "macro_tasks 4.6 ... SUCCESSFUL (dev; prod pending)", section dated 2026-11-04. Code (`fred_pull.fetch_wti_spot`, `WTI_SPOT_SERIES`) was committed on 24 Nov in 19b7bdede (it ran from the working tree for 20 days before that).
- **On prod: no.** `/home/ubuntu/uiv2/prod/MindWealth_UI` is at 59e351294 (20 Aug); it has no `WTI_SPOT` code and still uses CL=F with DCOILWTICO only as the fallback in `pull_all`. It lands with the dev to prod merge.
- Caveat: FRED publishes with a lag; the 2 Dec row uses the 1 Dec print (`source_date`), and falls back if FRED is stale more than 7 days.

## E. Report timing

**Schedules (server clock is UTC, IST = UTC + 5:30; US ET is UTC-5 now, EST):**

| Job | Where | Cron (UTC) | ET (winter) | IST |
|---|---|---|---|---|
| Nightly macro, emails PDF + tier alerts | dev `run_macro_nightly.py --email --tier-alerts` | 21:30 Mon to Fri | 16:30 | 03:00 next morning |
| Emission vectors | dev | 21:45 | 16:45 | 03:15 |
| Old macro nightly (no email) | prod clone | 18:00 | 13:00 | 23:30 |
| Claude / signals emails (`emailscript.sh`, runs `send_email.py` first) | MindWealth core | 22:00 every day | 17:00 | 03:30 start |

No systemd timers exist for these. `CONFIG.yaml aws.nightly_et: "18:00"` is stale and nothing in the code reads it.

**Last sends (macro PDF file time = email send; Claude = end of `send_email.py`, when `virtual_trading.py` starts, since the Claude email is its last step):**

| Trading day | Macro report (UTC / IST) | Claude and signals emails done (UTC / IST) | Gap |
|---|---|---|---|
| 24 Nov | 18:01 / 23:31 | 25 Nov 01:53 / 07:23 | 7.9 h |
| 25 Nov | 18:02 / 23:32 | 25 Nov 23:27 / 04:57 (26 Nov) | 5.4 h |
| 26 Nov | 18:01 / 23:31 | 27 Nov 02:54 / 08:24 | 8.9 h |
| 27 Nov | 18:01 / 23:31 | 28 Nov 02:51 / 08:21 | 8.8 h |
| 30 Nov | 21:31 / 03:01 | 1 Dec 06:36 / 12:06 | 9.1 h (regenerated by hand 15:43 UTC, `claude_regen_2026-11-30.log`) |
| 1 Dec | 21:31 / 03:01 | 2 Dec 02:31 / 08:01 | 5.0 h |
| 2 Dec | 21:31 / 03:01 | 3 Dec 02:27 / 07:57 | 4.9 h |

(Only seven nights are in `emailscript_cron.log`; earlier nights have report-file times only: Claude CSV/lock files 13 to 23 Nov finished 02:45 to 04:36 UTC.)

**Answers.**
1. After the move, expect the nightly macro report at about 03:00 to 03:05 IST (21:31 UTC), three of three runs since 30 Nov. The 16:30 ET target holds only in winter.
2. The Claude report is later because it is the last stage of a separate chain: it starts 22:00 UTC (03:30 IST), builds and sends the All Signals, New Signals, Outstanding and Portfolio Risk emails first, then calls Claude (the regen log says the call takes about 8 to 10 minutes), then sends; the order of the earlier steps is read from the code, not timed. The chain takes 4.5 to 5 h on a normal night, so it lands about 07:30 to 08:30 IST. The 9 h gap Rohit sees was real before the move (macro 23:31 IST vs Claude about 08:15 IST, 8 to 9 h). With the macro at 03:01 IST the normal gap is now about 5 h. Stage timings are not logged (`error.txt` has no timestamps), so the split between plots and the Claude call is an estimate.
3. Reliability: macro, good (on the minute except 4 and 5 Nov, 19:49 and 20:27 UTC, manual re-runs). Claude chain, not reliable to the hour: finish time ranged 23:27 UTC to 06:36 UTC in the last 7 nights; on 30 Nov it needed a manual regeneration; one earlier night logged `CLAUDE_API_ERROR NotFoundError` and sent no Claude report. 
4. DST: the cron is in UTC, so IST stays 03:00 all year but ET drifts: from 14 Mar 2027 21:30 UTC is 17:30 ET. To keep 16:30 ET in summer the cron has to be 20:30 UTC (02:00 IST). The 16:20 ET unfinished-bar guard is calendar-based so data stays right either way. Prod is still on 18:00 UTC with no email.

## F. PPI

- **Not ingested.** `pending_releases` has release types CPI (12 rows), FOMC (502), NFP (867); zero PPI. `fetch_ppi_cooling_flag` (`bls_pull.py:211`) pulls BLS WPSFD49207 month-on-month and returns a true/false `ppi_cooling` into the JSON; it stores nothing and does not feed C. It needs `BLS_API_KEY` (set).
- **What the Friday C sequence expects** (`combo_c_cancel.py:84-95`): if no CPI that week, `_release_in_window("PPI", friday)` looks for a `pending_releases` row `release_type='PPI'` released in the Sat to Fri window with both `actual` and `consensus`, then passes the data leg if actual <= consensus. With no rows it falls through to "data leg passes, WTI alone decides" (the code says so itself).
- **Minimal ingestion** (not implemented): (1) add `PPI` to `scheduled.fred_release_ids` in CONFIG (FRED release id for Producer Price Index is 46; `macro_calendar.fetch_fred_release_dates` already reads this map; check the id before use) so release dates land in `pending_releases`; (2) actual = month-on-month % of FRED `PPIFIS` (final demand) taken at the release date; tested today: FRED returns `PPIFIS` to Oct 2026 (+0.35% m/m), `PPIACO` (all commodities, -0.19%) and `WPSFD49207` (+0.56%); PPIFIS is the headline-like one, PPIACO is not what the market quotes; (3) consensus: the existing Trading Economics scraper (`investing_cpi_consensus.py`, `_te_event_matches_series`) is CPI-specific; a PPI page (producer-prices-change) would need its own URL and event match. Without a consensus the leg cannot use the "actual <= consensus" rule. Alternative if no consensus source is accepted: use the rule on the sign of the m/m (that is what `ppi_cooling` already does) and tell Rohit it is not surprise-based.

## G. Misc for the reply

| Item | Finding |
|---|---|
| Chatbot history lookup (weekly low, intraday beside close) | Commit 0683872e5, **1 Dec 2026 15:32 UTC**, branch chatbot-dev (`chatbot/macro_history.py` + engine hook + 212 lines of tests). Dev API :8507 (pid 3828310) started **2 Dec 09:26 UTC**, after the commit, so it runs this code. Prod :8506 uses the 20 Aug tree and does not have it. |
| Mobile phone-width audit | Not "every page" in the sense Rohit asked on 26 Nov. What exists: our audit of dev :8514 on 8 Nov (390x844 and 360x800, headless Chrome, no real device) plus his iPhone report on prod (21 Nov), summarised in `docs/meeting_brief_rohit_20261125.md` section 6. Fixed on dev (Nuxt `ui-dev` commits 1255c62, 59e4255, neither pushed, prod has none): U10 chart empty/cropped on iPhone Safari (new-signals list missing), U1 AI Analyst sheet auto-opens full screen, U2 tables show 2 to 3 columns with no swipe hint, U3 Forward Win Rate chart cropped, U4 header takes 310 px of screen, U5 holdings badges overflow, U6 conviction labels raw, U7 admin users table 617 px wide, U8 chat button covers content and no touch detail on variable map, U9 buttons 24 to 28 px. **Found, not fixed (data):** D1 Regime Grid shows SSI 1.00x UNCONFIRMED while the SSI card says 0.80x; D2 portfolio "Positions 133 of 60", L/S 1,153/438, OPEN 1045; D3 repeated tickers and VIX shown as 25.3799991607666; D4 duplicate Overwatch titles and 60 vs 61% wording; D5 Combo F monitor shows an expired 2023 window; D6 NAAIM stale (fixed 23 Nov); D7 function count 9 vs 10 vs 7; D8 first load 25.5 s on iPhone; D9 387 signals in one 16,000 px table. D1 to D9 were found 8 Nov and not re-checked. No phone-width pass after 26 Nov is recorded in the job status. |
| Ahil, C++ forward-return and hit-rate fields (3c) | **Not confirmed.** Our side is done (JSON fields written); sheet row `macro_tasks` 3c is "Pending from Ahil" since 25 Oct, and Rohit's 29 Oct note asks us to talk to Ahil directly. No record of a conversation or his sign-off anywhere in docs or the memory layer. MR-001 (C++ bypass flag) is also "not verifiable from repo": the strings are not in `/home/ubuntu/MindWealth` C/C++ sources. Do not tell Rohit it is agreed. |
| Production merge state | chatbot-dev is 67 commits ahead of chatbot-prod (5 of them since 1 Nov); chatbot-prod last merged 20 Aug (59e351294), 105 days. `PROD_QUEUE.md`: 55 pending blocks, oldest 98 days, 2 with a DEV-ONLY revert (chat history endpoint block; Slack task bot). The merge plan in `meeting_brief_rohit_20261125.md` still reads "[Divyanshu to fill: merge date, order, who pushes, rollback]"; rollback commit named: 59e351294. No merge date is recorded. The Nuxt repo `ui-dev` is 33 commits ahead of origin, unpushed. |

## H. Rohit's items still open or unanswered (last two months)

From the macro hub "Open questions" table and `CONVERSATIONS.md`. Items the 30 Nov email itself settles (NFCI tiers = our #36; CFTC net/OI = decided; G and D definitions) are left out.

| Date | Item | State |
|---|---|---|
| 16 Oct (call) | A04 / hub #28: drop Asset Manager from the Runic CFTC reading? | Study done 4 Nov (corr -0.53 weekly); no answer from him |
| 16 Oct (call) | A01 D and E thresholds (95th / 85th) validated? | Study done 4 and 5 Nov; D settled by his 16 and 30 Nov definitions; E's CFTC leg is now his test 5, not yet run in this check |
| 16 Oct (call) | A05 NFCI never "easy" | Closed by 30 Nov decision 1 |
| 16 Oct (call) | A13 NAAIM proxies (put/call, McClellan, AAII); A15 SSI window re-tests; A16 NH share grey display rule | Studies sent or ready 5 Nov; no reply recorded |
| 16 Oct (call) | A24 tell Rohit whether Parth has work left; A27 portfolio page front/back split; A25 IBKR live by end Oct | Open (A25 date has passed) |
| 29 Oct (WhatsApp) | A02 "Threshold evidence: attached" never re-sent; A01/A03/A05 answers in unsent drafts (single vs multi-variable analogs, B/D/E CFTC thresholds, April F) | Unsent |
| 30 Oct (WhatsApp) | A01/A02 G's VXTS threshold answer (he thought 1.1 and 0.9) and the 5f details (attachment 06) never reached him; A03/A04 5d analogs and 5e flip conditions built, answer unsent; A06 MCD earnings awareness (4 Nov); A07 "too many things lack data" | Unsent / unanswered |
| 7 Nov (WhatsApp) | A02 correct the 5 Nov reply that used the 8-episode bar (he said 3 is fine). His 30 Nov email writes "at least 8" again in tests 2, 4, 6, so this needs a straight question | Correction drafted, not sent |
| 16 Nov (email) | #37 is D-confirmed "validated"? He said he would confirm separately | Waiting on him |
| 19 Nov (email) | #38 mindwealth.co migration (what 8512/8514 become, what to keep); the "OPEN THE MACRO PAGE" alert link showed him an error page | Owed a reply with options and the link fix |
| 25 Oct / 29 Oct | Hub #32 base rate for A FEARFUL (26% vs recomputed 35.7% on the 4-week rule) | Answer owed with correction; the 30 Nov decision 10 (own-horizon bases) supersedes the 26% |
| 6 Nov | 8512 stays old until merge, date? (30 Nov outstanding item 2) | No date recorded, see G |
| 28 Nov | Our CAPE question to Rohit | Answered here by the Excel; he decides |

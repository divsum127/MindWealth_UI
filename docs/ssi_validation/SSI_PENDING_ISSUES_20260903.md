# SSI — everything still pending, with context

**Compiled:** 2026-09-03, after the day's fixes
**Scope:** only what is *still open*. Everything fixed today is in the job status entry and is excluded here.
**Companion:** [`SSI_LAYER_ISSUE_REGISTER_20260903.md`](SSI_LAYER_ISSUE_REGISTER_20260903.md) — which of these was ever actually mailed to Rohit sir, and what he answered.

---

## 0. Read this first — 8 of today's re-runs are already stale again

Two chats worked the SSI in parallel today. One re-ran the validation suite; this one changed the
inputs underneath it. The publication-lag fix landed in `staleness.py` at **14:05** and the
rebuilt history finished at **14:21**, which moved Layer 3 and therefore the composite.

| Re-run at | Tests | Verdict |
|---|---|---|
| 13:07–13:09 | **06** CNN, **13** stoch/McClellan | **Valid.** Layer 1 / breadth only, no composite dependency |
| 10:31 | **16** Friday pull | **Valid.** A freshness checklist, not composite-scored |
| 13:13–14:02 | **10**, **20**, **22**, **01/02**, **09**, **12**, **14**, **21** | **STALE AGAIN.** All ran on the pre-lag Layer 3 and composite. Test 21 most definitively — it is the staleness study itself, and the staleness basis changed 3 minutes after it finished |
| 14:43–15:00 | **03**, **04**, **18**, **19**, CFTC regression + robustness | **Valid.** Ran after the rebuild |

This is Rohit sir's 6 August warning arriving in a form he did not anticipate: not two people
re-running the same grid, but one person moving the ground under the other's grid. **Anyone
citing a 13:xx artifact from today is citing a number that no longer reproduces.** Re-run
10, 20, 22, 01/02, 09, 12, 14, 21 before any of them is quoted or signed off.

Test **05** (TP/SL) has no re-run at all today and remains stale from the earlier list.

---

## A. Blocked on Rohit sir — data and spend

### A1. NAAIM is gone, and it is 35% of Layer 1
- **What:** The NAAIM Exposure Index moved behind a member login around July 2026. Our last print is **2026-07-29**, now 36 days old, so the staleness cap drops it and **Layer 1 has run on 3 of its 4 signals every single day since**, with weights renormalised to AAII 46.2 / Put-Call 30.8 / CNN 23.1 against a spec of 30 / 20 / 15.
- **Verified closed routes** (re-checked 2026-08-20 and again today): the exposure-index page dropped the table; `index.naaim.org` is a sign-in page; both public iframes are frozen at 2026-05-13 and 2026-05-06, *older than our own cache*; the Wayback Machine has no snapshot after June 2026; the WordPress REST API exposes newsletters only; FRED carries no NAAIM series.
- **Cost:** roughly **$300/yr individual, $600/yr firm**.
- **Options:** (a) buy membership; (b) manual weekly entry — the cache already reserves a `manual` provenance tag for exactly this; (c) re-spec Layer 1 to three signals.
- **Recommendation:** (a). Option (b) will be forgotten inside a month. Option (c) changes what the index *is* and invalidates every threshold calibrated against the four-signal version.
- **Communication status:** **never put to him in a mail.** It sits in `SIGNOFF.md` item 8 and sheet row 142. This is the most consequential open item and the least communicated.

### A2. CBOE put/call has a 284-day hole across COVID
- **What:** nothing between **2019-10-04 and 2020-07-14**. The only gap over five days in a 5,550-row series, and it covers the entire crash.
- **Consequence:** Put/Call is 20% of Layer 1, so **Layer 1 ran at its bare 3-of-4 minimum right through COVID**. For **2020-06-09 → 2020-07-08** it fell below the coverage floor entirely and those **21 sessions have no SSI value at all** — visible as a gap in any export.
- **Why:** CBOE stopped publishing `totalpc.csv` after 2019-10-04; the CNN graphdata replacement starts 2020-07-14. The module names the Equibles API as the fill and **`EQUIBLES_API_KEY` is not set**.
- **Why it matters beyond tidiness:** Tests 1, 2 and 9 lean on COVID. Test 9's whole finding is that percentile beats z-score *in the 2020 and 2022 crises*.
- **Communication status:** never mailed; found today.

### A3. CFTC before 2006 does not exist
- **What:** sheet row 75 asks to rebuild COT history from 2003 so percentiles are valid from 2006 and forward returns include 2008. The Traders in Financial Futures report **begins in 2006** — the CFTC's own bulk file is `fin_fut_txt_2006_2016.zip`. There is nothing to download.
- **Consequence:** with a 156-week rolling window the first rankable week is **2009-06-02**. That is precisely why 2008 is absent from every CFTC grid.
- **Options:** (a) shorten the window — but the 26 Aug out-of-sample check showed the FM<5 result **inverts** on a 104-week window, so window length is itself a live sensitivity, not a free parameter; (b) expanding window from 2006, so early weeks rank against what existed; (c) map the legacy non-commercial/commercial COT report (1986+) onto FM/RM — a different definition, not a backfill.
- **Communication status:** his ask, our answer never mailed.

---

## B. Blocked on Rohit sir — thresholds and product decisions

### B1. The FM/RM thresholds — the longest-running SSI question
- **History:** asked 2026-08-02 (M1 Q3); he made it conditional — *"send the results and I'll sign off the thresholds from that"*; we sent the grids 2026-08-04; he **declined both patterns** the same day on the merits; he **re-opened** it 2026-08-24 over the CFTC data break.
- **Where it stands:** on the corrected mean−median-gap ranking, the old FM<20/RM>45 pick is **below PAR** (gap −1.96%). The best candidate is FM<10/RM>55 at 21 episodes, gap +0.411%. **No cell is statistically distinguishable from null** — the FM-percentile regression gives p = 0.295 / 0.216 / 0.533 / 0.777, R² ≤ 0.0015.
- **Our standing recommendation:** hold. The 26 Aug report says no candidate survives.

### B2. The SQUEEZE / LIQUIDITY EXIT flags are now suppressed — restoring them needs B1
- **What changed today:** all three publication paths (the positioning payload, the API's `layer3_flags`, and the Overwatch alert) now return `null` with a `pattern_signoff: {status: HELD}` block instead of booleans computed at unapproved cuts. Config gate: `cftc.positioning_patterns_signoff`, defaulting to `held`.
- **Important nuance, and I had this wrong earlier:** he did **not** say no to the flags. On 2026-08-02 he said *"Yes, show them. Layer 3 panel plus headline banner plus Overwatch ping — option B. Display and alert only, not sizing"*, adding that a Layer 3 pattern touching size *"would double-count"*. What he declined was the **thresholds**. So this is a hold pending B1, not a rejection — one line from him flips the config back on.

### B3. LIQUIDITY EXIT cannot fire as written
- **What:** its `RM_pct < 30` leg covered **49.7% of weeks before 2023-05-02 and 0.0% after**. It last fired **2023-03-28**. Asset managers have been persistently net long since, so a rolling rank never reaches its floor.
- **Why:** this is downstream of the unit-basis restatement — the same definition change that broke the percentiles also moved RM into a range where the rule is unreachable.
- **This is a respec, not a threshold:** absolute-level cut, longer window, or retire the pattern. Not covered by the row-73 delegation.
- **Communication status:** never mailed.

### B4. Layer 2's role: hard gate or sizing overlay?
- **The number that forces the question:** the production cell (z ≥ 0.5, min 2 of 6) fires on **50.2% of days**, with a 3-month hit rate of **41.25%** and a mean of **−1.20%**. It is worse than doing nothing while gating half of all days.
- **Options:** keep as a gate, tighten to 3 of 6, or demote to a sizing overlay.
- **Communication status:** **he raised the underlying concern himself** on 2026-08-02 — *"the Layer 2 z > 0.5 confirmation threshold, which is also still unvalidated"*. Test 22 has since produced the number. **The number has never been sent to him.** Architecture is his call.

### B5. `layer2.min_confirmed` — decision D-7
- The "at least 2 of 6" count has never been tested in isolation and was not in the original threshold list. Test 22 grids it jointly with `gate_z_min` because they interact. Feeds B4.

### B6. The five parked threshold decisions
All in `SIGNOFF.md` §"Decisions needed from Rohit", all asked 2026-08-12 via the doc, **none mailed**, none answered. Sheet row 73 delegates thresholds to us *"unless it's not obvious or you need my opinion"*, so several of these are arguably ours to close once the numbers are current — but the doc still lists them as his.

| ID | Decision | Current | What the evidence says |
|---|---|---|---|
| D-1 | Short percentile gate | 85 | Only ≥95 gives a negative 3m average (n=326); 85 is caution, not a short trigger |
| D-2 | Percentile vs z-score composite (Test 9) | z-score | Percentile catches crisis days z-score misses — **done, never deployed** |
| D-3 | TP/SL | 10×/15× | TP×5 / SL×20, Sharpe 4.06 vs 0.91 |
| D-4 | `cot_fast_money_max_pct` | 30 | FM<20: 3m +3.13% (n=203) vs +2.78% (n=274) |
| D-6 | Bollinger overlay (Test 12) | advisory | Combo fires at **n=1** — product requirement, or drop? |

### B7. Open-questions Part 8 — never asked at all
- Remove VIX from Layer 2? Put NFCI into the SSI? Both carry waivers (`WAIVER-VIX-L2`, `WAIVER-NFCI-SSI`) that record a deferral, not a decision.

### B8. Re-run authorisation
- His 6 August rule: *"send me the LIST of which backtests are affected and who owns each. I'd rather agree the list than discover halfway through that two of you re-ran the same grid."* The list has gone from 11 to 16 and has never been sent in its current form. Section 0 above shows the risk was real.

### B9. Test 15 ownership
- He asked for SBI-as-a-function-of-SSI and said Ahil should run short tests. We are running Test 15 ourselves right now. Unclear whether that is duplicated effort.

---

## C. Layer 4 — regime, still open

### C1. The multiplier table is not production-signed
- Per-dimension multipliers are **v1 illustrative economic priors**, documented as such in `docs/plans/multiplier_signoff_request_2026-07-29.md`. Every row the regime feed serves carries `multiplier_version` for this reason. Ahil's backtests are told to stamp `live_v2` only after sign-off.

### C2. The VIX ladder needs redesigning — his own analysis
- On 2026-08-06 he worked it through himself: his June spec cuts to ×0.50 above VIX 35, which is Combo B territory, the capitulation buy. Stress cap 65% × 0.50 = **32.5% equity** under the spec versus **58.5%** under the code, *"and neither number was chosen deliberately."* At the other end: low-vol cap 85% × 1.20 (VIX) × 1.20 (SSI) = **104% equity ceiling** — *"my own spec produces a levered book in calm markets."*
- **His proposal:** make the ladder U-shaped — cut through 25–35, then re-expand above ~40 once washout is confirmed (VXTS below 1.0, VIX above the 95th 3yr percentile, HY above 500bps, CFTC below the 15th), scaling in tranches.
- **Status:** he designed it; we have not built or costed it. He also flagged that our VXTS feed must use prior-day accurate closes — *"when I met a hedge fund, our feed was wrong."*

### C3. The SSI multiplier row is missing from the ceiling table
- His 6 August words: *"MISSING ROW: the SSI multiplier. It's the fifth term in the formula and it isn't in your table, so we don't know whether portfolio_service reads it or what value arrives."* Relevant because the Runic page showed SSI 1.00× in one panel and 1.20× in three others. Partially addressed; the completed row is still owed.

### C4. Layer 4 is not point-in-time
- `build_regime_block()` takes no as-of date. Historical rows now honestly return `{"available": false}` rather than stamping today's labels, but that is a refusal, not a fix. Making it point-in-time needs historical VIX percentile and HY OAS as-of, which is real work on the macro side.

---

## D. Ours — engineering and analysis

### D1. The Layer 2 confirm basis is still not uniform
- Four gate rows vote on the z-score norm; `hyg_lqd` votes on a **percentile** (99.95 today); `vix_ratio` votes on **neither** — just a raw value and a verdict. A reader cannot tell which rule fired on which row.
- **The sheet marks this row Completed. It is not.** The half that was true is that the gate does read the norm, so no vote was being dropped — that part was correctly diagnosed. The inconsistency itself was never fixed, and unifying it changes vote behaviour, so it needs a decision rather than a tidy-up.

### D2. Eleven tests to re-run
- 10, 20, 22, 01/02, 09, 12, 14, 21 (stale again per section 0) plus **05**, which never ran today. Roughly 4–6 hours of compute, mostly unattended.
- **Trap to avoid:** `scripts/run_ssi_validation_suite.py` wires test `03_04` to `analysis.cftc_grid` — **v1** — and its `_merge_docs()` overwrites `03_squeeze_grid.md` and `04_liquidity_exit_grid.md` with v1 output. That would silently undo the method overhaul Rohit sir demanded on 4 August: episode collapse, mean−median gap ranking, the PAR row, excess-over-market. Use `scripts/run_cftc_rohit_rerun.py` for that pair, or fix the runner's mapping first. The suite's `--start` also defaults to 2010-01-01 while Test 22's window is 2015.

### D3. Test 15 is mid-flight
- Four shards, 2015→2026, roughly half done, **0 scan errors**, and **7 short entries found so far** — which already disproves the recorded n=0. Result due tonight.

### D4. `margin_debt` has no source
- Quarantined today because it was serving FRED `MDSP` (mortgage debt service as a share of disposable income) under the name margin debt. Not scored anywhere in the SSI, so nothing published moved, but **Test 21's `margin_debt` row is void** and a real source has to be chosen — FINRA publishes the monthly margin statistics on finra.org; the Z.1 broker-dealer lines on FRED are quarterly and measure something else. **Deliberately not substituted by guesswork**, because guessing a plausible-looking series id is what caused the original defect.

### D5. `SIGNOFF.md` has never been signed
- Twelve empty cells in the Approve column. The file was corrected today so it no longer *reads* as though the suite is finished, but the substantive point stands: nothing has ever been approved.

### D6. Deferred performance work
- `build_ssi_history` computes every date's composite and discards it; caching those would make the rebuild loop nearly free (a further ~3× on top of today's 868×). **Not taken**, because that cache is read by the live API and its failure mode is serving a stale composite for today — the same class of silent-wrong-value bug this whole exercise has been clearing out.

### D7. `$SATS` fails in every breadth pull
- One S&P 500 constituent returns "possibly delisted" on every download. Negligible effect on the counts, but the constituent file needs a review pass.

---

## E. Communication debt — things computed but never sent

| # | Owed | Since |
|---|---|---|
| E1 | **Answer to his COT indexing question.** On 2026-08-02 he asked whether COT is indexed to the Tuesday position date or the Friday release, and predicted that if it were the Tuesday, *"Layer 3 would go null every Wed/Thu."* **We never replied. He was right. It was happening. It is fixed today.** Sheet row 45 records this as *Waiting for Input* — backwards; he was waiting on us | **32 days** |
| E2 | **Reply to his 24 August CFTC mail**, which ends *"let me know if you agree with all of the below."* | 10 days |
| E3 | **Test 22's Layer 2 gate numbers** (41.25% hit, −1.20% mean) — he raised the concern, the answer exists, it has never been mailed | 22 days |
| E4 | **The FM-inversion regression** (p 0.295–0.777, R² ≤ 0.0015) — sheet row 42 asked for exactly this test | 32 days |
| E5 | **The CFTC six-point answers** — done and written up, sheet rows 74–88 still blank | 14 days |
| E6 | **The completed ceiling-table SSI multiplier row** (C3) | 28 days |

---

## F. Deployment — everything above is dev-only

| # | Item |
|---|---|
| F1 | **Prod has none of today's work.** Its `ssi.db` holds 49 days; its CNN file starts 2018 with the backfill missing; its CFTC series still carries the 2023 unit break. A merge plus `rebuild_ssi_history.py` on prod is required, in that order, and the rebuild only after the input files are correct there |
| F2 | **The prod Nuxt checkout is 23 commits behind** and has no `components/sentiment/`. Even after the API merges, the Sentiment page will not show the new fields until Parth deploys. Anyone told "it's fixed" who then opens the website will not see it |
| F3 | **`ssi.db` is untracked**, so no git merge fixes prod's history. It has to be rebuilt there |

---

## G. Operational rules worth writing down

| # | Rule | Why |
|---|---|---|
| G1 | **Never run `run_ssi_daily.py` by hand during market hours on prod.** | The cron is `0 8 * * 1-5` — 08:00 UTC, 04:00 ET, pre-open — so the published figure is built off the prior close. Running it mid-session overwrites that with an intraday snapshot. I did exactly this on dev today at 15:30 UTC and the multiplier moved 1.2 → 1.0 as a Layer 2 vote flipped intraday |
| G2 | **Rotate the API key.** | It was sent to Ahil in plain text by email on 2026-09-03 15:27. It now sits in two mailboxes and Gmail's index, against the repo's own rule that it moves over a secure channel |
| G3 | **A backtest result of zero is a claim that needs proving, not a default.** | Test 15's n=0 survived three weeks because a silent environment failure and a genuine "no signal fired" produced identical output, and the failed run left caches marked complete so every re-run reproduced it in 25 seconds. The scan now refuses to emit a result when zero dates evaluated |
| G4 | **Check input coverage before scoring logic.** | Three of the four defects found this week were data-shaped, not logic-shaped: a series that silently began in 2020, a series that was silently the wrong economic quantity, and an import that silently resolved to an empty module. In each case the maths was correct and the failure was invisible because something returned a plausible value instead of raising |

---

## Count

| Bucket | Open items |
|---|---|
| A — Rohit sir, data and spend | 3 |
| B — Rohit sir, thresholds and product | 9 (B6 holds 5 sub-decisions) |
| C — Layer 4 | 4 |
| D — ours, engineering and analysis | 7 |
| E — communication debt | 6 |
| F — deployment | 3 |
| G — operational rules | 4 |
| **Total** | **36** |

Of the items needing Rohit sir, **the majority have never been put to him in a mail** — they live in `SIGNOFF.md` and the todo sheet. On the six that were mailed, he answered five within three hours on the same day.

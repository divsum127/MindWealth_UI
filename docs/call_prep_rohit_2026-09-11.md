# Call prep — Rohit sir, 11 Sep 2026

Sources checked: Rohit sir's mails of 24 Aug (`1a035711a90c0af0`, `1a0379158d5dc323`), 26 Aug
(`1a03fa4b34f09d14`, `1a03d598b7f60b3f`, `1a040e09e8d2b5b7`), 1 Sep (`1a05bedfe8ea89a8`), the 10 Sep
forward (`1a08a5d1b0ac373a`), his 27 Aug / 1 Sep / 3 Sep WhatsApp messages as recorded in job status,
`docs/mindwealth_ui_job_status.md` (24 Aug → 11 Sep), git history of both repos, stored conviction
records, and the `v2_TODOs` sheet (read-only).

**One-line status:** nearly everything from his 24 Aug, 26 Aug and 1 Sep mails is built and verified
on dev. What remains is sending him the outputs, the conviction universe recalc, the prod merge, and a
set of decisions only he can make.

---

## 1. What was done (24 Aug → 3 Sep)

### CFTC (his two 24 Aug mails)
- Root cause of the 2023 break: CFTC redefined the S&P 500 Consolidated TFF line on 2 May 2023
  (unit and micro inclusion both changed), verified contract by contract against the raw files.
- Series rebuilt from component contracts at fixed notional weights: 1054 weeks from 2006-06-13
  (was 834 from 2010), one unit, no stitch. `analysis_start` = 2009-06-02 (first full 156-week window).
- Standing unit-break test and pre/post-seam split added (his items 2 and 4). Both grids re-run, and
  every item on his fix list done (robustness on the ranked cell, PAR n per horizon, best/worst naming,
  table formatting, duplicate-episode flag, FM ÷ OI cuts, fm_regression in the executive summary).
- His conclusion holds on clean data: no SQUEEZE cell beats par; FM<5 cells fail placebo,
  window-sensitivity and walk-forward.
- New finding: LIQUIDITY EXIT's four-year silence is the RM leg, not the units (post-seam RM percentile
  never below 42.3).
- Stored history rebuilt (`daily_readings`, `emission_vectors`) and CFTC-crossing combo fires replayed;
  hit rates moved (B 74.3 → 71.5, D 70.3 → 68.0, E 76.6 → 75.0).
- June data-gap report corrected in writing.

### Signals / Claude report (26 Aug "Payload" mail, Signal Quality Section I, v3 Addendum)
- All six go-ahead items done; prompt text untouched per the freeze (pending text parked in
  `instruction_docs_2/signals_master_spec/pending_prompt_merge.md`).
- Section I items 7, 8, 10, 11, 12 done; Addendum §2 checks CC1/CC2/CC3 in the live prompt.
- Found and fixed while checking: `exit_fired` true on every CSV row; a second CSV tier implementation;
  `fwd_wr` never written; four annualisation columns empty daily; description block silently dropping
  Targets / Stop Loss / sub-score text and both footnotes; Parth's site rendering all 103 shortlist rows
  as Tier A (fix on `ui-dev` @ `9235f1c`).
- MCY.NZ R:R card (27 Aug WhatsApp): stale duplicate rows served beside a live price; now collapsed and
  recomputed, and matches his hand arithmetic.

### Conviction engine (26 Aug mail, 1 Sep reply)
- B1–B4 adjusted-EPS hierarchy with `adjusted_eps_source`; SPK reads 11.9c / 18.4x.
- Agentic dimensions record provenance, confidence, sources and evidence-against (E1).
- Dividend series by covered period, month-end, 60 obs, frequency as a history (C2); policy-reset rule
  (C3); sell ladder + `sell_reason_code` (C4); deal-delay tax gated at EV/fwd rev ≥ 4x (C5);
  continuous margin-normalised EV/Revenue (E2); buyback trigger (E4, was dead universe-wide); framework
  coverage cap at +4 (F).
- GOOGL adjusted EPS came off yfinance unusual items (148.8B vs 244.2B net income), not XBRL.
- E3 (Gartner/G2 search-first, G2 excluded for hardware) and E5 (`supply_constraint_flag`) were already
  built on 2 Aug (`b75c344c6`) — he lists them as not addressed.

### SSI (3 Sep WhatsApp)
- `ssi.db` rebuilt: 2,935 rows, 2015-01-01 → 2026-09-03, single vintage. History endpoint takes
  `start`/`end` (no 90-day cap on that path).
- Found and fixed: `pct_above_200dma` could never reach before 2020 (Layer 2 ran on 5 of 6 signals
  pre-2020); `margin_debt` was a mortgage series (quarantined); Test 15's three silent-failure causes.
- 15 of 16 stale tests re-run on 3 Sep. Changed conclusions: Layer 2 min=3 beats min=2 at every z;
  CNN F&G sample halved and cleaner once the proxy rows were gone.
- **Test 15 (SBI short), landed 3 Sep 19:30, not yet reported:** 15 short entries 2018–2025; market
  rose on average afterwards (+1.6% at 4w and 8w); short right 40% / 33% / 27% at 1w / 4w / 8w. Thin
  sample, but it does not work as a short trigger.
- **Test 05 (TP/SL), landed 3 Sep 19:41:** TP×5 / SL×20 confirmed, n=440, Sharpe 4.12, win 97.7%.
- Ahil handoff ready: `docs/ssi_validation/AHIL_SSI_HANDOFF_20260903/`. Prod must not be used for his
  study (prod `ssi.db` has 49 rows on pre-fix inputs).

### Other
- Dev API unreachable externally → AWS security group; opened.
- Both repos' backlog committed by work stream; memory index (`docs/memory/`) and asset maps built.

---

## 2. Plan, in order

1. **Reply to his 1 Sep mail** with what is done, plus: the 25-name frequency-change list and the feed
   check (C2), the dividend-cut diff with a recommendation (C3), the GOOGL answer, E3/E5 status.
2. **Dev conviction universe recalc** — hold the dividend-cut penalty until he approves the diff (no
   switch holds it back today), then send the full-universe CSV (G1) and the what-changes list (G3).
   Only 3 of 197 stored records carry the new fields today.
3. **NVDA and GOOGL re-run on the 15-dimension structure**, and the engine universe vs his Google Sheet
   ticker list (E6).
4. **Paid-provider shortlist** with prices for point-in-time P/E history and dividend periods (D, C2).
5. **Live testing session with Ahil** (10 Sep forward).
6. **SSI:** send Ahil's handoff with the Test 15 result; send the nine-decision mail
   (`docs/ssi_validation/ROHIT_SSI_OPEN_QUESTIONS_20260903.md`).
7. **Commit the 3 Sep work, then dev → prod** (27 blocks pending): prod SSI rebuild, CFTC rebuild
   `--align-from` then combo replay `--baseline`, prod conviction recalc (by hand), a missing migration
   block for `2a804c709`; Parth to promote the tier fix and the sentiment page.
8. **Open Section I answers:** addendum merged vs appended and the deployed prompt revision; live
   non-equity threshold values and their origin; `rejected=0` vs 68 in the 25 Aug report;
   `cross_function_exit_*` wired or display-only.
9. **Macro combos:** HY-OAS leg still scored on the BAA10Y proxy; re-run on real ICE data.

---

## 3. Decisions to get on the call

**Conviction**
- Approve the dividend-cut diff before the penalty feeds scores.
- API spend for a universe run with agentic dimensions on.
- Data-provider budget.
- Telco/utility spec timing.
- HARD vs FULL EXIT execution difference, or merge them.

**SSI / CFTC**
- Layer 3 flags stay hidden until sign-off.
- Layer 2: demote to sizing overlay, or min=3.
- Drop the Bollinger overlay.
- LIQUIDITY EXIT respec.
- Pre-2009 CFTC window option.
- Equibles (COVID Put/Call gap) and NAAIM purchase.
- COT staleness counted from the Friday release (row 45).
- Test 15 owner.
- What MR-006 / MR-063 refer to.

**Signals**
- A2e flag-only vs hard exclusion (26 Aug mail says both).
- The 12 questions of 27 Aug — especially the tier gate's R:R field, override cases 1/2 field, surface
  JSON mandatory.
- Sign-off to run `scripts/repair_consolidated_quality_columns.py`.

**Deploy**
- Merge date; Parth follow-up.

---

## 4. `v2_TODOs` sheet (142 rows)

Status count at 11 Sep: 47 Completed, 22 Not Started, 11 In Progress, 16 Waiting, 41 blank.
The sheet trails the work. Rows done per the job-status log but not marked:

| Rows | Actual state |
|---|---|
| 74–84, 88 | CFTC grid rework delivered 25–26 Aug (85 regime conditioning deliberately not run; 86 clickable panel is UI work) |
| 94–100, 102, 108, 112, 114–116, 120, 130 | Addendum / composite work done 26–27 Aug |
| 32, 62, 65 | SSI tests re-run, Layer 1 history rebuilt (3 Sep) |
| 17, 51, 52 | Liquidity exit / squeeze: cause found, flags hidden until sign-off on dev |
| 90 | VIX bypass sizing fixed and verified on prod; banner text still to confirm |

Need his answer (evidence ready): 45 (COT Tuesday indexing), 53 (FM≤20 beats FM≤30, +2.69% vs
+2.40%), 54/55/57 (Layer 2 min=3), 59 (long gate ≤20 holds), 73 (threshold finalisation → nine-decision
mail), 142 (NAAIM).

Other owners: Ahil 16, 18, 31, 89, 118, 119; Parth 10, 19. Calibration rows 135, 138, 140, 141 wait on
Ahil's day-count decision (Rohit sir: do not run the recalibration ourselves).

Sheet edits need a confirmed write — not done here.

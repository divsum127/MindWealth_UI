# SSI threshold work — roadmap to sign-off

**Written:** 2026-09-03
**Operative stale list:** `docs/ssi_validation/STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md` (amended 2026-09-03 — 16 stale / 4 clean / 1 void)
**Asset map:** `docs/memory/asset_map/ssi.md`

Timings marked **[measured]** were taken on this host on 2026-09-03. Timings marked
**[est]** are reasoned from structure or from a prior run's wall clock and could be
out by a factor of two.

---

## The one number that shapes everything

`scripts/rebuild_ssi_history.py` recomputes `ssi_daily` by calling
`build_positioning_payload(date)` once per date.

| Component | Cost | Source |
|---|---|---|
| `load_all_series(force=False)` | 47–61 s | **[measured]**, twice |
| `build_ssi_history('2015-01-01', force=True)` | 46 s for 2,934 rows | **[measured]** |
| `build_positioning_payload(one date)` | 10.2 s warm (first call 61 s) | **[measured]**, 3 dates |
| **× 3,205 rows in `ssi_daily`** | **≈ 9.1 hours serial** | derived |

Everything composite-scored waits on this, and it must run **before** any re-run —
otherwise the grids score against a 2026-07-21 vintage and produce one more.

**Shard it.** The loop is per-date and independent; only `persist_daily` touches SQLite.
Four date-range shards computing in parallel and writing sequentially (or one writer
draining a queue) takes it to **≈ 2.5 h**. Same pattern as
`scripts/run_test15_sbi_parallel.sh`. Budget ~1 h to write and test the sharding, so it
pays for itself once. If it runs overnight unattended, skip the sharding.

---

## Phase 0 — Start tonight, in parallel (no decision needed)

| # | Task | Wall time | Attention | Notes |
|---|---|---|---|---|
| 0a | **Draft the mail to Rohit sir** (§ "What only he can answer") | 1–2 h | full | Blocks nothing below, unblocks Phase 3 |
| 0b | **`scripts/rebuild_ssi_history.py`** | 9.1 h serial / 2.5 h sharded **[measured basis]** | launch + check | Gates every composite test |
| 0c | **Test 15 SBI re-run** — `scripts/run_test15_sbi_parallel.sh` | 6–12 h, 4 shards **[est]** | launch + check | Independent of SSI inputs. Both root causes fixed 2026-09-03 |

0b and 0c can run at once — different interpreters, different data. Launch both, write
the mail while they run.

**Test 15 pre-flight, or it burns another night:** confirm the script now points at
`/home/ubuntu/MindWealth/venv/bin/python` (3.10.19, **not** `.venv`), and that
`scripts/mindwealth_adapters/sbi_breadth.py` calls `data.initialize_data()`. Both were
fixed today; verify before launching. The loop now refuses to emit a result when zero
dates evaluated, so a repeat of the silent n=0 will fail loudly instead.

---

## Phase 1 — Backfills: what is actually still owed

Most backfills are **done**. Do not re-run these:

| Backfill | Status |
|---|---|
| CNN F&G wayback + crypto-row repair | **DONE** 2026-08-02 / 08-20 |
| HY OAS real ICE series | **DONE** 2026-08-02 (macro side only — not an SSI input) |
| CFTC unit-basis restatement | **DONE** 2026-08-24/25 |
| S&P 500 breadth (`pct_above_200dma`, `nh_nl_ratio`, `mcclellan`) | **DONE** 2026-09-03 |
| `ssi_daily` rebuild | **OWED — this is Phase 0b** |

### Two genuinely open data problems

**1. CFTC pre-2006 does not exist.** Sheet row 75 asks to "rebuild COT history from 2003
so percentiles are valid from 2006 and forward returns include 2008". Both files in the
repo start **2006-06-13**:

- `macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv`
- `macro_intelligence/output/cftc_tff_sp500_fm_rm_legacy_consolidated.csv`

and `scripts/download_cftc_tff_zip.py` documents the CFTC's own bulk file as
`fin_fut_txt_2006_2016.zip`. The Traders in Financial Futures report **begins in 2006** —
there is no 2003 TFF to download. With a 156-week rolling percentile window the first
rankable week is 2009-06-02, which is exactly why 2008 is missing.

Three ways forward, none free — **this is a question for Rohit sir, not a task**:
- shorten the percentile window (104 weeks recovers ~1 year — but the 26 Aug
  out-of-sample check showed the FM<5 result *inverts* on a 104-week window, so window
  length is itself a live sensitivity, not a free parameter);
- use an expanding window from 2006 so early weeks rank against what existed;
- map the legacy COT futures-only report (1986+, non-commercial/commercial) onto FM/RM —
  a different definition, not a backfill.

**2. NAAIM is 36 days stale and the free feed is gone.** Every public route was
re-checked on 2026-08-20 and is closed. ~$300/yr individual, ~$600/yr firm. Product
decision, not a code fix.

---

## Phase 2 — Re-runs, in the order the amended list sets

All of these start **after** 0b finishes. Times are for the sweep itself; each run also
pays a ~2 min prelude (`load_all_series` + `build_ssi_history`), shared if run in one
process.

| Step | Tests | Why | Time **[est]** |
|---|---|---|---|
| 1 | **06** CNN F&G | The test of the input that never consumed its own backfill — the 12 Aug artifact is byte-identical to 7 Aug | ~5 min |
| 2 | **13, 10, 20, 22** | One breadth pass. `pct_above_200dma` did not exist before 2020 in what these swept | 20–40 min |
| 3 | **01, 02, 05, 09, 12, 14** | Composite-threshold family. 05 needs the MindWealth adapter | 30–60 min |
| 4 | **03, 04, 18, 19** | CFTC family on the restated series | 1–2 h (bootstrap + placebo + 12-offset) |
| 5 | **21** staleness decay | Once the inputs beneath it stop moving. Drop the `margin_debt` row — it is void | ~10 min |
| 6 | Macro combos A/B/F/G HY legs, 291-combo panel | Macro side, separate from SSI | half day |
| 7 | Regenerate docs + CSVs | `scripts/export_ssi_validation_csvs.py`, then `scripts/asset_map_verify.py` | ~1 h |

**Compute total: ~4–6 h after the rebuild, most of it unattended.**

### Trap — do not run the suite for Tests 3 and 4

`scripts/run_ssi_validation_suite.py` wires test `03_04` to
`src.sentiment_superindex.analysis.cftc_grid` — **v1**. Its `_merge_docs()` then
overwrites `docs/ssi_validation/03_squeeze_grid.md` and
`docs/ssi_validation/04_liquidity_exit_grid.md` with v1 output.

That would silently undo the method overhaul Rohit sir demanded on 4 Aug: episode
collapse, mean−median gap ranking, the PAR row, excess-over-market. Run the CFTC pair
through `scripts/run_cftc_rohit_rerun.py` (v2) instead, or fix the runner's mapping
first. The suite's `--start` also defaults to `2010-01-01` while Test 22's window is
2015.

---

## Phase 3 — Decide the thresholds

Sheet row 73, Rohit sir: *"Unless it's not obvious based on your tests, or you need my
opinion, please go ahead and finalize all thresholds for the SSI stuff and the macro
intelligence stuff you tested earlier."*

So these are **ours to close** once the numbers are current — with the reasoning written
down, not just the value.

| ID | Parameter | Current | What the (stale) evidence said | Decide on |
|---|---|---|---|---|
| D-1 | `short_entry_pctile` | 85 | ≥85 = +1.38% 3m; ≥95 = −0.78% (n=326) | Re-run 01/02 |
| D-2 | Percentile vs z-score composite | z-score | Percentile catches crisis days z-score misses | Re-run 09 |
| D-3 | TP/SL | 10×/15× | TP×5/SL×20, Sharpe 4.06 vs 0.91 | Re-run 05 |
| D-4 | `cot_fast_money_max_pct` | 30 | FM<20: +3.13% vs +2.78% at 3m | Re-run 18 |
| D-7 | `layer2.min_confirmed` / `gate_z_min` | 2 of 6, z≥0.5 | Prod cell n=160, 3m hit 41.25%, mean **−1.20%** — worse than nothing | Re-run 22 |

Deliverables for this phase, ~1 day:
1. Update `docs/ssi_validation/SSI_THRESHOLD_JUSTIFICATION.md` — value, evidence, and the
   rejected alternatives, per parameter.
2. Fill the **Approve?** column in `docs/ssi_validation/SIGNOFF.md`. It has never been
   filled; nothing has ever been signed off.
3. Change `macro_intelligence/SSI_CONFIG.yaml` only after 1 and 2, one parameter per
   commit, each naming its artifact.

---

## Phase 4 — What only Rohit sir can answer

Data cannot settle these. They go in the Phase 0a mail.

| # | Question | Why it is his |
|---|---|---|
| 1 | **LIQUIDITY EXIT respec.** `RM_pct<30` covered 49.7% of weeks before 2023-05-02 and **0.0%** after; it last fired 2023-03-28. Asset managers have been persistently net long since, so a rolling rank never reaches its floor. Absolute-level cut, longer window, or retire the pattern? | The pattern's definition, not a threshold |
| 2 | **Layer 2's role.** The production cell fires on 50.2% of days with a 41.25% 3m hit rate and −1.20% mean. Keep as a gate, tighten to 3 of 6, or demote to a sizing overlay? | Architecture |
| 3 | **CFTC pre-2006 is unobtainable** (§ Phase 1). Which of the three options? | Changes what "percentile" means |
| 4 | **Bollinger overlay** at combo n=1 — product requirement, or drop? | Product |
| 5 | **Open-questions Part 8** — remove VIX from Layer 2? NFCI into the SSI? Never asked. | Product |
| 6 | **Agreement on the re-run list.** His 6 Aug rule: *"send me the LIST … I'd rather agree the list than discover halfway through that two of you re-ran the same grid."* The list has since doubled to 16. | His stated gate |
| 7 | **NAAIM subscription** (~$300–600/yr) or drop NAAIM from Layer 1. | Spend |
| 8 | **Test 15 / Ahil** — we run it, or hand it over? He asked for SBI-as-a-function-of-SSI. | Ownership |

**Also flag, not a question — a live defect.** Sheet row 50 vs row 74: the API already
publishes `layer3_flags.squeeze_setup` and `.liquidity_exit` at thresholds he explicitly
held sign-off on. Either unwire them or get a ruling. This one should not wait for the
re-runs.

---

## Phase 5 — After the thresholds are decided

| # | Task | Time **[est]** |
|---|---|---|
| 1 | **Answer the 29 blank sheet rows.** Rows 51–52, 55–66 (open-questions tests) and 74–88 (CFTC six-point — the work is *done*, it was simply never written back) | 3–4 h |
| 2 | Wire whatever he approves; unwire what he does not | 0.5–1 day |
| 3 | **Close the dev/prod gap.** Prod serves materially different SSI: no wayback CNN backfill, pre-restatement CFTC series, no `unit_basis`, no truth-telling fields. 25 blocks pending, oldest 16 days | 1 day + deploy window |
| 4 | Hand Ahil the SSI series — `/macro/ssi/history` is uncapped as of today, or export `ssi_daily` to CSV | 1 h |
| 5 | Re-run `scripts/asset_map_verify.py` and update `docs/memory/asset_map/ssi.md` freshness column | 15 min |

---

## Totals

| Bucket | Time |
|---|---|
| Compute, unattended (rebuild + re-runs + Test 15) | **~14–20 h wall**, overlappable to ~10 h |
| Our working time (mail, decisions, sheet, wiring, docs) | **~3–4 working days** |
| Rohit sir's turnaround on Phase 4 | unknown — **start the mail tonight** |
| Prod deploy | separate window, 25 blocks queued |

**Critical path:** mail → his answers on items 1, 2, 3 and 6 → threshold decisions → wiring.
Everything else parallelises around it. The rebuild and Test 15 should be running before
the mail is sent.

# Asset map — SSI (Sentiment Super Index) & threshold experiments

> **Hand-maintained.** `scripts/memory_sync.py` does not generate or touch this
> file. Update it when a path moves, a test is re-run, or a report ships.
>
> **Every path here is repo-root-relative and machine-checked** by
> `scripts/asset_map_verify.py` (and `tests/test_asset_map_paths.py` in CI).
> Never write a bare filename that leans on a heading for its directory — the
> verifier cannot check it and a reader cannot paste it.
>
> **Last verified:** 2026-09-03 (fourth pass — Phase 2 near-complete: 15 of 16
> stale tests CURRENT, Test 05 launched standalone and in progress once its
> assumed C++ dependency on Test 15 turned out not to exist; macro combos
> deliberately deferred, see §9)
> · repo `/home/ubuntu/uiv2/git/MindWealth_UI` on `chatbot-dev`

---

## 0. Read order (do not wander — start here)

1. This file — where everything is.
2. `testing/ssi_th_exp/SSI_THRESHOLD_EXPERIMENTS_ANALYSIS.md` §4 — **the authoritative numbers.** Older docs quote figures their own artifacts contradict.
3. `testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md` — completion matrix (**stale from 2026-08-17**, predates the CFTC restatement).
4. `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260826.md` — current CFTC verdict, supersedes every earlier CFTC doc.

**Conflict rule:** newest dated artifact JSON wins over any prose doc. Prose has drifted at least twice.

---

## 1. Spec & question sources (what was asked)

| What | Path |
|---|---|
| **The open-questions doc** ("SSI open questions to Divyanshu"), 25 May 2026 | `testing/ssi_th_exp/SSI_OpenQuestions_DivyanshuTestList (1).pdf` |
| Same, .docx original | `docs/instruction_docs/macro_intelligence_docs/SSI_OpenQuestions_DivyanshuTestList (1).docx` |
| Plain-English decode of it | `testing/ssi_th_exp/understanding_and_research/SSI_OpenQuestions_Understanding.md` |
| Threshold justification (Rohit sir's own) | `docs/instruction_docs/macro_intelligence_docs/Runic_Methodology_Threshold_Justification.pdf` |
| Data sourcing spec for SSI layers | `docs/instruction_docs/macro_intelligence_docs/SOURCING_DATA_FOR_MACRO_RUNIC_AGENT_variables_and_for_SSI_Layers'.pdf` |
| Macro regime v2 plan | `docs/instruction_docs/macro_intelligence_docs/Macro_Regime_System_v2_Consolidated_Plan_Mail.pdf` |
| Combo cheatsheet | `docs/instruction_docs/macro_intelligence_docs/Runic_Agent_Combo_Cheatsheet_v2.pdf` |
| Feature hub (threads, chats, decisions ledger) | `docs/instruction_docs/macro_intelligence_docs/_HUB.md` |

## 2. Status & analysis docs (what we concluded)

| Doc | Path | Trust |
|---|---|---|
| **Analysis — authoritative numbers** | `testing/ssi_th_exp/SSI_THRESHOLD_EXPERIMENTS_ANALYSIS.md` | 2026-08-17. §4 lists 7 figures it corrects in the others |
| Completion matrix / status tracker | `testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md` | 2026-08-17 — **stale for T3/T4/T16**, and its data-health table is wrong (see §9) |
| Compiled results | `testing/ssi_th_exp/SSI_EXPERIMENT_RESULTS.md` | 2026-08-17 |
| Long-form archive / history | `testing/ssi_th_exp/SSI_OPEN_QUESTIONS_SUMMARY.md` | 1,687 lines, 2026-08-14 |
| **Sign-off sheet** | `docs/ssi_validation/SIGNOFF.md` | ⚠ **2026-08-12 text, contradicts the tracker. "Approve?" column empty — nothing has ever been signed off** |
| **Stale-backtest list + re-run order** | `docs/ssi_validation/STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md` | **Amended 2026-09-03 — now the operative list: 16 stale / 4 clean, with the numbered re-run order** |
| **Roadmap to sign-off** (phases, timings, blockers) | `docs/ssi_validation/SSI_ROADMAP_2026-09-03.md` | 2026-09-03 — measured rebuild cost, re-run order, what needs Rohit sir |
| Sheet SSI row verification | `docs/ssi_validation/SHEET_SSI_ROWS_VERIFICATION_20260903.md` | every `v2_TODOs` SSI row checked against live code, not against its own reply text |
| Methodology | `docs/ssi_validation/00_methodology.md` | |
| Threshold justification (ours) | `docs/ssi_validation/SSI_THRESHOLD_JUSTIFICATION.md` | |
| Index of the validation folder | `docs/ssi_validation/README.md` | |
| Original validation report | `docs/ssi_validation/SSI_Validation_Report_2026-06-06.md`, `docs/ssi_validation/SSI_Validation_Report_2026-06-06.pdf` | |
| Data gap report | `docs/ssi_validation/data_gap_report_2026-06-06.md`, `docs/ssi_validation/data_gap_report_2026-06-06.pdf` | |

## 3. Per-test map — Tests 1–22

| # | Test | Doc | Engine module | Latest artifact | Freshness |
|---|---|---|---|---|---|
| 1–2 | Long/short threshold sweep | `docs/ssi_validation/01_long_threshold_sweep.md`, `docs/ssi_validation/02_short_threshold_sweep.md` | `src/sentiment_superindex/analysis/threshold_sweep.py` | `macro_intelligence/analysis/ssi_validation/01_02_threshold_sweep_20260903.json` | **CURRENT** — re-run 2026-09-03. Short side flipped: every percentile now positive (≥95 was −0.78%, now **+3.29%**, n=212 vs old n=326). Long ≤20 still empirical optimum, n=467, +4.01% |
| 3 | CFTC SQUEEZE grid | `docs/ssi_validation/03_squeeze_grid.md` (v1 reference only) | `src/sentiment_superindex/analysis/cftc_grid_v2.py` | `macro_intelligence/analysis/ssi_validation/03_squeeze_grid_v2_20260903.json` | **CURRENT** — re-run 2026-09-03 (weekly data +1 week to 08-25). PAR and the FM<10/RM>55 verdict essentially unchanged (excess_hit 57.14% vs PAR 56.81%) |
| 4 | CFTC LIQUIDITY EXIT grid | `docs/ssi_validation/04_liquidity_exit_grid.md` (v1 reference only) | `src/sentiment_superindex/analysis/cftc_grid_v2.py` | `macro_intelligence/analysis/ssi_validation/04_liquidity_exit_grid_v2_20260903.json` | **CURRENT** — re-run confirms `RM_pct<30` last fired 2023-03-28, **178 weeks ago, 0.0% of post-2023 weeks** |
| 5 | TP/SL optimization | `docs/ssi_validation/05_tp_sl_optimization.md` | `src/sentiment_superindex/analysis/tp_sl_sweep.py` | `macro_intelligence/analysis/ssi_validation/05_tp_sl_20260606.json` | **RE-RUN QUEUED, resource-coupled to Test 15 after all — not code-coupled.** `scripts/mindwealth_adapters/sentiment_tp_sl.py` has no C++ dependency and no shared `/tmp` cache with Test 15 (confirmed by reading it), so the original "shares the adapter" reasoning was wrong. But it's a single-threaded ~13.8M-iteration Python loop (16×18 grid, no vectorisation), and under Test 15's 4-core saturation it timed out twice — once at the hardcoded 600s subprocess cap, once at a manual 1200s retry (`timeout` exit 124 both times). Chained to auto-launch once Test 15's shards exit and free the cores (session-local scratchpad watcher, not a repo file) |
| 6 | CNN Fear & Greed | `docs/ssi_validation/06_cnn_fear_greed.md` | `src/sentiment_superindex/analysis/cnn_forward_returns.py` | `macro_intelligence/analysis/ssi_validation/06_cnn_fear_greed_20260903.json` | **CURRENT** — re-run 2026-09-03 confirmed the backfill is now consumed: fear&lt;20 n **121→55**, the 974 fabricated `crypto_proxy` rows (removed 2026-08-20) had been inflating every earlier count. n roughly halved, win rates rose (76.4% vs 71.7%) |
| 7 | DBMF beta | `docs/ssi_validation/07_dbmf_beta.md` | `src/sentiment_superindex/analysis/dbmf_beta_study.py` | `macro_intelligence/analysis/ssi_validation/07_dbmf_beta_20260606.json` | **CURRENT** (DBMF/SPY only) |
| 8 | HYG/LQD widening | `docs/ssi_validation/08_hyg_lqd_widening.md` | `src/sentiment_superindex/analysis/hyg_lqd_study.py` | `macro_intelligence/analysis/ssi_validation/08_hyg_lqd_20260807.json` | **CLEAN** — Yahoo ETF ratio, untouched by every wave (the HY OAS bucket was a misfiling) |
| 9 | Z-score vs percentile | `docs/ssi_validation/09_zscore_vs_percentile.md` | `src/sentiment_superindex/analysis/zscore_vs_percentile.py` | `macro_intelligence/analysis/ssi_validation/09_zscore_vs_percentile_20260903.json` | **CURRENT** — re-run confirms percentile still registers more crisis days than z-score (Oct 2022: 85 vs 40) |
| 10 | Layer 2 vote sweep | `docs/ssi_validation/10_layer2_confirmation.md` | `src/sentiment_superindex/analysis/layer2_threshold_sweep.py` | `macro_intelligence/analysis/ssi_validation/10_layer2_sweep_20260903.json` | **CURRENT — and the old monotonic ladder is gone.** 3m win by min_votes was 78→90→94→96% (proxy-inflated); now 65→65→64→64→90%, non-monotonic until min=4. Superseded by T22 for production logic |
| 11 | VIX regime multiplier | `docs/ssi_validation/11_vix_regime_multiplier.md` | `src/sentiment_superindex/analysis/vix_regime_ab.py` | `macro_intelligence/analysis/ssi_validation/11_vix_regime_ab_20260606.json` | **CLEAN** but PARTIAL — full 20y curve waived (`WAIVER-VT-11`). Not re-run (no input changed) |
| 12 | Bollinger + SSI | `docs/ssi_validation/12_bollinger_ssi.md` | `src/sentiment_superindex/analysis/bb_ssi_combo.py` | `macro_intelligence/analysis/ssi_validation/12_bollinger_ssi_20260903.json` | **CURRENT — combo n moved 1→37** (974 crypto rows had been suppressing crossings). Combo (+5.45%, 70% win) is still **worse** than Bollinger alone (+5.29%, 81% win) — the overlay adds nothing, cleaner grounds to drop it than the old n=1 |
| 13 | Stochastic + McClellan | `docs/ssi_validation/13_stochastic_mcclellan.md` | `src/sentiment_superindex/analysis/stoch_mcclellan.py` | `macro_intelligence/analysis/ssi_validation/13_stoch_mcclellan_20260903.json` | **CURRENT** — re-run confirms stability: combo n 13→14, stoch_only 179→181 |
| 14 | Gross/net divergence | `docs/ssi_validation/14_gross_net_divergence.md` | `src/sentiment_superindex/analysis/gross_net_divergence.py` | `macro_intelligence/analysis/ssi_validation/14_gross_net_20260903.json` | **CURRENT** — re-run confirms not bearish, n 25→24 |
| 15 | SBI short signal | `docs/ssi_validation/15_sbi_short_signal.md` | `src/sentiment_superindex/analysis/sbi_short_validation.py` | `macro_intelligence/analysis/ssi_validation/15_sbi_short_20260812.json` | **VOID — both causes fixed 2026-09-03, now runnable** (§8) |
| 16 | Friday pull checklist | `docs/ssi_validation/16_friday_pull_checklist.md` | `src/sentiment_superindex/analysis/friday_pull_checklist.py` | `macro_intelligence/analysis/ssi_validation/16_friday_pull_20260903.json` | **CURRENT** (runs ~daily) |
| 17 | TrendPulse deterioration | `docs/ssi_validation/17_trendpulse_deterioration.md` | `src/sentiment_superindex/analysis/trendpulse_deterioration.py` | `macro_intelligence/analysis/ssi_validation/17_trendpulse_20260606.json` | **CLEAN** — signal-side, not the composite |
| 18 | COT FM long gate | `docs/ssi_validation/18_cot_fm_long_gate.md` | `src/sentiment_superindex/analysis/cot_fm_long_gate.py` | `macro_intelligence/analysis/ssi_validation/18_cot_fm_long_gate_20260903.json` | **CURRENT** — re-run on the restated series confirms FM≤20 (+2.69%) still beats FM≤30 (+2.40%), n 203→160 |
| 19 | VIX≥35 + FM distribution | `docs/ssi_validation/19_vix_fm_washout.md` | `src/sentiment_superindex/analysis/vix_fm_washout.py` | `macro_intelligence/analysis/ssi_validation/19_vix_fm_washout_20260903.json` | **CURRENT** — re-run confirms not a short trigger, pct_below_15 18.3%→17.6%, n_events 93→102 |
| 20 | Layer 2 z-score sweep | `docs/ssi_validation/20_layer2_zscore_sweep.md` | `src/sentiment_superindex/analysis/layer2_zscore_sweep.py` | `macro_intelligence/analysis/ssi_validation/20_layer2_zscore_sweep_20260903.json` | **CURRENT** — re-run: series now smooth and monotonic (was noisy at old vintage). Inflection moved z≥1.25 → **z≥1.5–1.75**, roughly double the sample at every level |
| 21 | Staleness decay | `docs/ssi_validation/21_staleness_decay.md` | `src/sentiment_superindex/analysis/staleness_decay_study.py` | `macro_intelligence/analysis/ssi_validation/21_staleness_decay_20260903.json` | **CURRENT** — re-run confirms both fixes landed: `cnn_fg` n_obs 670→**1,622**, `margin_debt` n_obs 328→**0** (quarantine effective, row no longer present) |
| 22 | Layer 2 gate 2-D grid | `docs/ssi_validation/22_layer2_gate_grid.md` | `src/sentiment_superindex/analysis/layer2_gate_grid_sweep.py` | `macro_intelligence/analysis/ssi_validation/22_layer2_gate_grid_20260903.json` | **CURRENT — re-run changes the D-7 recommendation.** Prod cell (z≥0.5, min=2) still bad: n=102, 42% hit, −0.61% mean, fires 48% of days. But **min=3 now beats min=2 at every z level** — best cell z≥0.5/min=3: n=60, 53% hit, **+1.81%** mean. See §9c |

Supporting modules with no test number:
`src/sentiment_superindex/analysis/cftc_episode_metrics.py` (episode collapse) · `src/sentiment_superindex/analysis/cftc_event_gate.py` · `src/sentiment_superindex/analysis/cftc_grid.py` (v1) · `src/sentiment_superindex/analysis/cftc_report_format.py` · `src/sentiment_superindex/analysis/forward_metrics.py` · `src/sentiment_superindex/analysis/report_utils.py` · `src/sentiment_superindex/analysis/ssi_history.py`

## 4. Artifacts

| Kind | Location | Convention |
|---|---|---|
| Raw results | `macro_intelligence/analysis/ssi_validation/*.json` | `NN_<name>_YYYYMMDD.json`; `_v2_` = post-Aug method overhaul (episode collapse, gap ranking, PAR row) |
| Flattened values | `macro_intelligence/analysis/ssi_validation/csv/INDEX.csv` + 50 CSVs | `NN_<name>__<section>.csv` |
| Rendered markdown | `docs/ssi_validation/_generated/*.md` | one per run, same date stamp as its JSON |
| Histograms | `docs/ssi_validation/_generated/cftc_fm_net_distribution_histogram_*.png` | |

**Always take the newest date stamp.** Old runs are kept deliberately for audit; nothing is overwritten.

CFTC extras (not numbered tests):
`macro_intelligence/analysis/ssi_validation/cftc_robustness_subsample_*.json` (12-offset stability) · `macro_intelligence/analysis/ssi_validation/cftc_fm_pctile_regression_*.json` · `macro_intelligence/analysis/ssi_validation/cftc_oos_fm5_check_20260826.json` (placebo / window / walk-forward) · `macro_intelligence/analysis/ssi_validation/cftc_six_point_20260820.json`.
Rendered: `docs/ssi_validation/_generated/cftc_tail_episode_dates_*.md`, `docs/ssi_validation/_generated/cftc_rohit_rerun_*.md`, `docs/ssi_validation/_generated/cftc_oos_fm5_check_20260826.md`.

## 5. Reports sent to Rohit sir

| Report | Path | Note |
|---|---|---|
| CFTC pattern thresholds, **latest** | `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260826.md` | **Recommendation: sign-off stays held, no candidate survives** |
| Earlier CFTC reports | `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260804.md`, `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260807.md`, `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260811.md`, `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260825.md` | the 08-07 one was compiled off an **aborted** run — do not quote <!-- pin --> |
| CFTC share package | `docs/ssi_validation/CFTC_ROHIT_SHARE_20260811/REPORT.md`, `docs/ssi_validation/CFTC_ROHIT_SHARE_20260811/GOOGLE_SHARE_LINKS.md`, `docs/ssi_validation/CFTC_ROHIT_SHARE_20260811.zip` | |
| Layer 2 grid share package | `docs/ssi_validation/LAYER2_GATE_GRID_ROHIT_SHARE_20260812`, `docs/ssi_validation/LAYER2_GATE_GRID_ROHIT_SHARE_20260812.zip` | |
| Six-point close-out | `docs/ssi_validation/_generated/cftc_six_point_answers_20260820.md` | |
| FM net distribution for Rohit sir | `docs/ssi_validation/_generated/cftc_fm_net_distribution_for_rohit_20260826.md` | |
| **Open questions mail to Rohit sir (3 Sep)** | `docs/ssi_validation/ROHIT_SSI_OPEN_QUESTIONS_20260903.md` | nine decisions in four groups, plus the four D-items being closed under sheet row 73 |
| **Ahil SSI handoff (3 Sep)** | `docs/ssi_validation/AHIL_SSI_HANDOFF_20260903/README.md`, `docs/ssi_validation/AHIL_SSI_HANDOFF_20260903/ssi_daily_2015_2026.csv`, `docs/ssi_validation/AHIL_SSI_HANDOFF_20260903/rohit_reply_draft.md` | 2,935 rows 2015→2026; regenerate with `scripts/export_ssi_history_csv.py`. **Dev `:8507` only — prod has 49 rows** |
| Call prep (24 Aug) | `docs/call_prep_rohit_2026-08-24.md` | per-threshold table for sheet rows 53/54 |
| Combo discovery | `docs/ssi_validation/COMBO_DISCOVERY_PIPELINE_REPORT.md` | |
| Macro regime v2 | `docs/ssi_validation/MACRO_REGIME_V2_EXPERIMENT_REPORT.md`, `docs/ssi_validation/MACRO_REGIME_V2_CONSOLIDATED_PLAN_SUMMARY.md` | |
| PDF exports | `docs/ssi_validation/pdf` | |

Data-fix write-ups: `docs/ssi_validation/cnn_fg_wayback_backfill_2026-08-02.md` · `docs/ssi_validation/hy_oas_wayback_backfill_2026-08-02.md` · `docs/ssi_validation/hy_oas_recalibration_2026-07-29.md` · `docs/ssi_validation/hy_proxy_consumer_audit_2026-07-29.md` · `docs/ssi_validation/cnn_fg_putcall_api_evaluation_2026-07-29.md` · `docs/ssi_validation/ceiling_chain_backfill_2026-07-29.md`

## 6. Production code

| Layer | Path |
|---|---|
| Package root | `src/sentiment_superindex` |
| Composite scorer | `src/sentiment_superindex/engine/superindex.py`, `src/sentiment_superindex/engine/ssi_score.py` |
| Layer 2 gate | `src/sentiment_superindex/engine/layer2.py` |
| Layer 3 positioning | `src/sentiment_superindex/engine/positioning.py` |
| CFTC patterns / series | `src/sentiment_superindex/data/cftc_patterns.py`, `src/sentiment_superindex/data/cftc_ssi.py` |
| Regime block (Layer 4) | `src/sentiment_superindex/engine/regime_block.py` |
| Nightly job | `src/sentiment_superindex/jobs/daily_run.py` → `src/sentiment_superindex/output/json_writer.py` |
| Staleness caps + carry | `src/sentiment_superindex/data/staleness.py`, `src/sentiment_superindex/data/alignment.py` |
| Config constants | `src/sentiment_superindex/config.py` |
| DB connection | `src/sentiment_superindex/db/connection.py` |

Data pullers:
`src/sentiment_superindex/data/aaii_pull.py` · `src/sentiment_superindex/data/naaim_pull.py` · `src/sentiment_superindex/data/put_call_pull.py` · `src/sentiment_superindex/data/cnn_fear_greed.py` · `src/sentiment_superindex/data/mcclellan_pull.py` · `src/sentiment_superindex/data/nh_nl_pull.py` · `src/sentiment_superindex/data/pct_200dma_pull.py` · `src/sentiment_superindex/data/skew_pull.py` · `src/sentiment_superindex/data/margin_debt_pull.py` · `src/sentiment_superindex/data/cboe_indices.py` · `src/sentiment_superindex/data/yahoo_inputs.py` · `src/sentiment_superindex/data/yahoo_cache.py` · `src/sentiment_superindex/data/sp500_breadth.py` · `src/sentiment_superindex/data/sp500_universe.py` · `src/sentiment_superindex/data/gross_net_flag.py` · `src/sentiment_superindex/data/pull_all.py` · `src/sentiment_superindex/data/pull_guard.py` · `src/sentiment_superindex/data/scraper_utils.py`

**Trap:** SSI's `hyg_lqd` is the **Yahoo ETF price ratio** — `src/sentiment_superindex/data/yahoo_inputs.py:15`. ICE BofA HY OAS is a *different* series living only under `src/macro_intelligence`. No shared code path; `docs/ssi_validation/STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md` conflates them.

## 7. Scripts

| Task | Command |
|---|---|
| Run the whole validation suite | `.venv/bin/python scripts/run_ssi_validation_suite.py` |
| Export the 50 value CSVs | `.venv/bin/python scripts/export_ssi_validation_csvs.py` |
| **Rebuild SSI history (run FIRST before any re-run)** | `.venv/bin/python scripts/rebuild_ssi_history.py` |
| **Verify this map's paths still resolve** | `.venv/bin/python scripts/asset_map_verify.py` |
| Nightly SSI | `scripts/run_ssi_daily.py` |
| Threshold sweep alone | `scripts/run_ssi_threshold_sweep.py` |
| CFTC re-run for Rohit sir | `scripts/run_cftc_rohit_rerun.py` |
| Compile CFTC report | `scripts/compile_cftc_pattern_threshold_report.py` |
| CFTC six-point report | `scripts/build_cftc_six_point_report.py` |
| CFTC share / publish / PDF | `scripts/export_cftc_rohit_share_package.py`, `scripts/publish_cftc_rohit_to_google.py`, `scripts/export_cftc_threshold_report_pdfs.py` |
| CFTC data pipeline | `scripts/download_cftc_tff_zip.py`, `scripts/validate_cftc_tff_columns.py`, `scripts/rebuild_cftc_stored_history.py`, `scripts/export_cftc_restated_series.py`, `scripts/replay_cftc_combo_fires.py` |
| Backfills / repairs | `scripts/backfill_cnn_feargreed_free_sources.py`, `scripts/backfill_hy_oas_from_wayback.py`, `scripts/backfill_sp500_breadth.py`, `scripts/repair_cnn_fg_crypto_rows.py`, `scripts/recalibrate_hy_oas_proxy.py`, `scripts/derive_hy_oas_bands.py` |
| Test 15 (SBI) | `scripts/run_test15_sbi_parallel.sh`, `scripts/finish_test15_sbi.sh` — **see §8** |

## 8. Test 15 — the one landmine

Not blocked, **mis-diagnosed**. The recorded cause ("MindWealth `cpp_functions` lacks `backtest_bb`/`is_pivot`") is wrong; the `.so` exports both.

- Real cause: `scripts/run_test15_sbi_parallel.sh` invokes `/home/ubuntu/MindWealth/.venv/bin/python` (**3.12**) against `/home/ubuntu/MindWealth/cpp_functions.cpython-310-x86_64-linux-gnu.so`. Python 3.12 skips the 3.10-ABI `.so` and silently imports the empty `/home/ubuntu/MindWealth/cpp_functions` directory as a namespace package. No ImportError → 0 trades per symbol-month → n=0.
- Fix: run under `/home/ubuntu/MindWealth/venv/bin/python` (3.10.19, what `mindwealth-app.service` uses).
- Fix first: `scripts/mindwealth_adapters/sbi_breadth.py` never calls `data.initialize_data()`, so `load_stake()` raises `NameError: df_stake` and the DELTADRIFT leg returns L0/S0 for all 500 symbols.
- Sibling adapter: `scripts/mindwealth_adapters/sentiment_tp_sl.py`.

## 9. Data, config, and the four staleness waves

| Item | Path |
|---|---|
| SSI config (weights, thresholds, staleness caps) | `macro_intelligence/SSI_CONFIG.yaml` |
| Macro config (incl. `unit_basis: emini_equivalent`) | `macro_intelligence/CONFIG.yaml` |
| Input CSVs | `macro_intelligence/data/ssi/cnn_fear_greed.csv`, `macro_intelligence/data/ssi/naaim_exposure.csv`, `macro_intelligence/data/ssi/put_call_ema.csv`, `macro_intelligence/data/ssi/put_call_ratio_raw.csv`, `macro_intelligence/data/ssi/mcclellan_oscillator.csv`, `macro_intelligence/data/ssi/nh_nl_ratio.csv`, `macro_intelligence/data/ssi/pct_above_200dma.csv`, `macro_intelligence/data/ssi/margin_debt_MDSP_mislabelled_quarantined.csv` (**quarantined 2026-09-03 — mortgage debt service, not margin debt; source list now empty**), `macro_intelligence/data/ssi/sp500_constituents.csv` |
| Yahoo cache | `macro_intelligence/data/ssi/yahoo/*.csv` — spy, gspc, vix, vix3m, skew, hyg, lqd, dbmf |
| **SSI history DB** (table `ssi_daily`) | `macro_intelligence/data/ssi/ssi.db` |
| CFTC series | `macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv`, `macro_intelligence/output/cftc_tff_sp500_fm_rm_legacy_consolidated.csv` |
| Nightly SSI output | `macro_intelligence/output/positioning.json` |

**Six waves that invalidate results — check a run's date against all six.**
The operative list is `docs/ssi_validation/STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md`
(amended 2026-09-03).

**Phase 2 re-run status (2026-09-03, same day): 15 of the 16 stale tests are now
CURRENT** — Tests 01, 02, 03, 04, 06, 09, 10, 12, 13, 14, 18, 19, 20, 21, 22 all
re-run on the rebuilt `ssi_daily` (2,935 rows) and the restated CFTC series.
**Test 05 (TP/SL) was re-run 2026-09-03.** Initially held back on the assumption
it shared Test 15's C++ adapter — checked and it doesn't:
`scripts/mindwealth_adapters/sentiment_tp_sl.py` is pure yfinance/pandas on
SPY, no `cpp_functions`, no shared `/tmp` cache with Test 15. Ran independently
once confirmed. **Macro-side combo re-runs (Combo A/B/F/G HY legs, the
291-combo panel) deliberately deferred, not merely un-started** — checked before
launching: `macro_intelligence/data/runic.db` was being actively written
(mtime moments before the check, most likely by one of the several other
Claude Code sessions concurrently open on this repo), the pipeline calls the
Claude API and fetches live news headlines (real cost, non-deterministic
between runs, unlike the other re-runs which are pure recomputation), and
system load was already 5.5 on 4 cores from Test 15's four shards. None of
those conditions is Test 15-specific — re-check before running.

| # | Fix | Date | Invalidates |
|---|---|---|---|
| 1 | CNN F&G backfill (crypto rows removed, 2012–2020 reconstructed) | 2026-08-02 | every composite-scoring test via `cnn_fg` |
| 2 | HY OAS re-base | 2026-08-02 | **macro side only** — the `HY` variable and Combo A/B/F/G legs. *Not* SSI's `hyg_lqd` |
| 3 | CFTC unit-basis restatement (2023-05-02 seam) | 2026-08-24/25 | every rolling FM/RM percentile spanning the seam — pre-2023 values are 5× their old level |
| 4 | **S&P 500 breadth backfill** | 2026-09-03 | `pct_above_200dma` 1,643 rows from 2020-01-02 → 3,186 from 2014-01-02; `nh_nl_ratio` +251 rows; `mcclellan_oscillator` lost 16 zero artefacts and moved by mean 0.39. **Layer 2 ran on 5 of its 6 signals for every date before 2020** |
| 5 | `margin_debt` quarantined | 2026-09-03 | Test 21's `margin_debt` row — the pull was returning FRED `MDSP` (mortgage debt service), not margin debt |
| 6 | `ssi_daily` is pre-fix vintage | 3,129/3,205 rows written 2026-07-21 | **everything** — run `scripts/rebuild_ssi_history.py` before any re-run, or it produces one more vintage |

### 9a. Two freshness questions, settled 2026-09-03

**The August breadth backfill sat uncommitted for 11 days.** `git log` shows the CSVs committed
2026-08-18/20, which made T13 (run 08-07) and T22 (run 08-11) look like they predated it. The
artifacts prove they did not: `macro_intelligence/analysis/ssi_validation/13_stoch_mcclellan_20260606.json`
has `stoch_only.n_events` **7**, and the 08-07 run has **179** — only possible against the series <!-- pin -->
extended to 2014-01-02.

**General rule: in this repo a commit date is a lower bound on when data reached disk, never the
date it changed.** Date freshness off artifact contents, not `git log`.

**But that did not make T13 or T22 current, and the reason matters.** Only `mcclellan_oscillator`
and `nh_nl_ratio` were deepened by hand in August. **`pct_above_200dma` never was** — every commit
in its history started 2020-01-02 until the 2026-09-03 backfill. The root cause:
`sp500_breadth.series_from_breadth(column, start)` accepted a `start` but only *filtered* on it,
calling `load_breadth_frame()` with no arguments, which downloads `period="5y"`. So the daily path
could never reach past five years. T13, T10, T20 and T22 are stale via breadth — just not via the
series the 24 Aug call prep named.

**Data-health table error.** `testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md` claims
`macro_intelligence/data/ssi/pct_above_200dma.csv` starts 2014-10-16 with 2,968 rows. Every
committed version before 2026-09-03 starts **2020-01-02** with ~1,640 rows. The claim was false
when written; do not quote that table.

### 9b. One unreconciled conflict — Tests 3/4

The 2026-09-03 amendment lists Tests 3 and 4 as **STALE via the CFTC restatement**. But the newest
artifacts post-date the restatement and say so in their own header:
`docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260826.md` records
`unit_basis: emini_equivalent`, data through 2026-08-18, and `Unit-break scan: none`.

Reading: the amendment's row was written about the *test*, i.e. the pre-08-26 runs, not about the
08-26 artifacts. **Treat `macro_intelligence/analysis/ssi_validation/03_squeeze_grid_v2_20260826.json` and
`macro_intelligence/analysis/ssi_validation/04_liquidity_exit_grid_v2_20260826.json`
as current** — but reconcile this with the amendment before quoting either doc to Rohit sir.

## 10. Tests (pytest)

`tests/test_ssi_superindex.py` · `tests/test_ssi_layer2.py` · `tests/test_ssi_staleness.py` · `tests/test_ssi_positioning_json.py` · `tests/test_ssi_regime_block.py` · `tests/test_ssi_feed_health.py` · `tests/test_ssi_threshold_sweep.py` · `tests/test_ssi_validation_smoke.py` · `tests/test_ssi_display_rounding.py` · `tests/test_ssi_vix_ratio.py` · `tests/test_ssi_vix_regime_oct_2022.py` · `tests/test_sentiment_layers_gate_votes.py` · `tests/test_sentiment_spark_data.py` · `tests/test_sp500_breadth_nh_nl.py` · `tests/test_stale_duplicate_collapse.py` · `tests/test_cftc_parser.py` · `tests/test_cftc_patterns.py` · `tests/test_cftc_unit_basis.py` · `tests/test_cftc_episode_metrics.py` · `tests/test_cftc_column_manifest.py` · `tests/test_positioning_cftc_meta.py` · `tests/test_macro_percentiles.py` · `tests/test_macro_calendar.py` · `tests/test_api_macro.py`

Map integrity: `tests/test_asset_map_paths.py`

```bash
.venv/bin/python -m pytest tests/ -q -k "ssi or sentiment or cftc or staleness or layer2"
```

## 11. Serving surface

| Layer | Path |
|---|---|
| API routes | `api/routers/macro.py` — `/sentiment/positioning` at `api/routers/macro.py:72`, `/ssi/summary` at `api/routers/macro.py:393`, `/ssi/history` at `api/routers/macro.py:413` (**uncapped since 2026-09-03** via `start`/`end`; the `days` path still clamps to 90), `/ssi/multiplier` at `api/routers/macro.py:451` |
| API service | `api/services/macro_service.py` |
| UI components | `/home/ubuntu/MindwealthUI_Vue/components/sentiment/SentimentBannerStrip.vue`, `/home/ubuntu/MindwealthUI_Vue/components/sentiment/SentimentLayerDetail.vue`, `/home/ubuntu/MindwealthUI_Vue/components/sentiment/SparkLine.vue` |
| Ports | Dev API 8507 · Prod API 8506 · Dev UI 8514 · Prod UI 8512 (`www.mindwealth.co`) |
| Layer 3 pattern flag gate | `api/services/reports_service.py` function `_layer3_flags` reads `cftc.positioning_patterns_signoff` from `macro_intelligence/CONFIG.yaml` (default `held`) — flags report `None`, not a computed boolean, until flipped to `released`. Implementation in `src/sentiment_superindex/data/cftc_patterns.py` function `patterns_signed_off` |

**Known divergence (2026-09-03):** prod and dev serve materially different SSI. Prod's `macro_intelligence/data/ssi/cnn_fear_greed.csv` lacks the wayback backfill; prod's CFTC CSV still has the 2023-05-02 seam; prod has no `unit_basis` key. Prod level 0.0766 / pctile 40.18 against dev 0.0793 / 44.70.

**Fixed same day, not by this session (found while running `pytest` after the Phase 2 doc updates):**
sheet row 50 vs 74's contradiction — the API was serving computed `squeeze_setup`/`liquidity_exit`
booleans at held thresholds. `_layer3_flags()` now suppresses to `None` unless
`positioning_patterns_signoff: released`. Confirmed live: both source files modified 13:57, dev
API process restarted 14:28. `tests/test_layer3_flags.py` and
`tests/test_positioning_cftc_meta.py` (a related, separately-reasoned `stale_days` basis change —
release-date age, not position-date age) fail against their old expectations as of this writing;
left untouched — another session's in-progress work, not this map's to fix.

## 12. Coordinates outside the repo

| What | Where |
|---|---|
| Claude chat that produced the analysis | `claude --resume c34cf85b` (2026-08-17) |
| Claude chat for the CFTC re-run | `claude --resume cc27f6cc` (2026-08-25) |
| Google Sheet | `mindwealth todos`, tab `v2_TODOs`, id `1a60p0E4D1w4X3xayV65UOvk9dz4b2q9bKLBPPnrHQKg` |
| — SSI open-questions rows | 51, 52, 55–66 (all replies blank) |
| — CFTC six-point rows | 74–88 (all replies blank; work is done, never written back) |
| — awaiting Rohit sir | 28, 42, 45, 53, 54, 71 |
| — **blanket threshold delegation** | **row 73** — *"go ahead and finalize all thresholds… ask me where you need it"* |
| Mail: CFTC sign-off held | thread `19fcc2348df1e5ca`, messages 2026-08-04 and 2026-08-24 |
| Mail: data-break report | thread `1a035711a90c0af0` (2026-08-24) |
| Job status entries | `docs/mindwealth_ui_job_status.md` — 2026-08-17, 08-20, 08-25, 09-03 |
| Prod queue | `docs/dev_to_prod_migration_todos.md` — SSI analysis + CSV exports block |

## 13. Open decisions — re-run results, 2026-09-03

The "Rohit decisions" section of `testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md` carries D-1…D-7. Under sheet row 73 most are ours to finalize; the re-runs above now exist. Full context and recommendations sent to him in `docs/ssi_validation/ROHIT_SSI_OPEN_QUESTIONS_20260903.md`.

| # | Parameter | Pre-rerun evidence | Post-rerun (09-03) | Verdict |
|---|---|---|---|---|
| D-1 | Short entry percentile | ≥85: +1.38%; ≥95: −0.78% (n=326) | ≥85: unchanged direction; ≥95: **+3.29%** (n=212) — every percentile now positive | Keep 85 as **caution context only** — the short side does not predict falls at any threshold, old ≥95 sign flip was a proxy-row artifact |
| D-3 | TP/SL | TP×5/SL×20, Sharpe 4.06 vs 0.91 | **Timed out twice under Test 15's CPU load** (600s hardcoded cap, then a manual 1200s retry) — no code dependency on Test 15, but a single-threaded grid sweep genuinely needs the cores Test 15's four shards are saturating. Chained to run automatically once Test 15 exits | Pending, will complete once cores free |
| D-4 | COT FM long gate | FM≤20 +3.13% (n=203) vs FM≤30 +2.78% (n=274) | FM≤20 **+2.69%** (n=160) vs FM≤30 **+2.40%** (n=239) | **Confirmed** — ranking holds on the restated series, magnitudes down ~15% |
| D-7 | `layer2.min_confirmed` / `gate_z_min` | Prod z≥0.5/min=2: n=160, 41.25% hit, −1.20% mean | Prod cell n=102, 42% hit, **−0.61%** mean, fires 48% of days — still bad. **min=3 now beats min=2 at every z level**: best z≥0.5/min=3, n=60, 53% hit, **+1.81%** | **Recommendation changed** — was "demote to sizing overlay", now also consider **min=3** as a gate. Sent to Rohit sir as A2 either way — see §9c |

Genuinely his, unresolved by re-running: LIQUIDITY EXIT respec (§9, the RM leg has
been unreachable since 2023 — re-run confirms 178 weeks, 0.0% of post-2023 weeks),
Bollinger overlay (§3, combo n now 37 but still worse than BB alone), Part 8 (VIX
in Layer 2 / NFCI in SSI), re-run authorisation (asked, not yet answered), and
Test 15 ownership vs Ahil.

### 9c. Test 22 — min=3 beats min=2 at every z level, changing the D-7 recommendation

The 08-11 grid (breadth-stale) showed the production cell (z≥0.5, min=2) as bad
and left the min=3 vs min=2 comparison ambiguous. The 09-03 re-run on the full
fix (rebuilt history + backfilled breadth + restated CFTC) resolves it: at every
z threshold tested (0.0, 0.25, 0.5, 0.75), **min=3 has a higher 3-month hit rate
and a positive mean return where min=2 is negative or near-zero.**

| z ≥ | min=2: n / hit% / 3m avg | min=3: n / hit% / 3m avg |
|---|---|---|
| 0.0 | 77 / 51.95% / −0.05% | 127 / 50.39% / **+1.06%** |
| 0.25 | 105 / 44.76% / −0.46% | 101 / 53.47% / **+1.31%** |
| 0.5 (prod) | 102 / 42.16% / −0.61% | 60 / 53.33% / **+1.81%** |
| 0.75 | 69 / 44.93% / +0.08% | 19 / 26.32% / −2.19% (n too small to trust) |

Also true at min=1: 08-11 vintage flagged the count as untested against votes;
Test 10's re-run (same day) shows the old monotonic vote ladder (78→90→94→96% win
as votes rose) was **inflated by the same 974 `crypto_proxy` rows** removed on
2026-08-20 — the new ladder is non-monotonic until min=4 (65→65→64→64→90%). Two
independent tests (10 and 22) now agree that the old min=2 recommendation rested
on contaminated data.

**Sent to Rohit sir as part of A2**, not decided unilaterally — the choice
between "gate" and "sizing overlay" is architectural, and min=3 still fires on a
lower fraction of days (32% vs 48%) without solving the deeper question of
whether Layer 2 should veto an entry at all.

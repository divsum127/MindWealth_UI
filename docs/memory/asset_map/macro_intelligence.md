# Macro intelligence (Runic) — asset map

**Last verified:** 2026-09-03

Where every spec, module, script, artifact and test for the **macro / Runic**
side lives, and which of them is still true.

> **Scope split.** The Sentiment Super Index has its own, deeper map:
> [`docs/memory/asset_map/ssi.md`](ssi.md) — SSI layers, Tests 1–22, the
> threshold experiments and the CFTC validation reports all live there.
> This file covers the **Runic agent**: combos A–G, the regime engine, the
> nightly briefing, the macro data pulls, and the serving surface.
> The two share the CFTC pipeline and `macro_intelligence/data/runic.db`, so cross-check both
> before changing anything under `src/macro_intelligence/data/`.

Feature hub: [`docs/instruction_docs/macro_intelligence_docs/_HUB.md`](../../instruction_docs/macro_intelligence_docs/_HUB.md)

---

## 0. Read order (do not wander — start here)

1. [`macro_intelligence/SYSTEM_DOCUMENTATION.md`](../../../macro_intelligence/SYSTEM_DOCUMENTATION.md)
   — what the Runic agent is and how the pieces connect.
2. [`macro_intelligence/CONFIG.yaml`](../../../macro_intelligence/CONFIG.yaml)
   — the live thresholds. This is the source of truth for what production does,
   not any PDF.
3. [`docs/ssi_validation/MACRO_REGIME_V2_CONSOLIDATED_PLAN_SUMMARY.md`](../../ssi_validation/MACRO_REGIME_V2_CONSOLIDATED_PLAN_SUMMARY.md)
   — the regime v2 plan, and §6 for its open items.
4. [`macro_intelligence/README_MAINTENANCE.md`](../../../macro_intelligence/README_MAINTENANCE.md)
   — the operational runbook: pulls, backfills, DB snapshots.

**Conflict rule:** `macro_intelligence/CONFIG.yaml` (what runs) >
`docs/ssi_validation/MACRO_REGIME_V2_EXPERIMENT_REPORT.md` (what we measured) >
`docs/instruction_docs/macro_intelligence_docs/Runic_Agent_Combo_Cheatsheet_v2.pdf`
(what was specified) > the sample briefings. The cheatsheet has been wrong about
Combo D and E thresholds before — see Traps.

---

## 1. Spec sources (what was asked)

| File | What it is |
|---|---|
| `docs/instruction_docs/macro_intelligence_docs/Divyanshu Instructions to Build Macro Intelligence agent.pdf` | The original build brief |
| `docs/instruction_docs/macro_intelligence_docs/Divyanshu_Addendum_MacroAgent.docx` | Addendum to it |
| `docs/instruction_docs/macro_intelligence_docs/28_May_2026_Divyanshu_Runic_Integration_Note_v3.docx` | Runic integration note v3 |
| `docs/instruction_docs/macro_intelligence_docs/Runic_Agent_Combo_Cheatsheet_v2.pdf` | Combo definitions A–G — **check against CONFIG before quoting** |
| `docs/instruction_docs/macro_intelligence_docs/Runic_Methodology_Threshold_Justification.pdf` | Why the thresholds are what they are |
| `docs/instruction_docs/macro_intelligence_docs/Macro_Regime_System_v2_Consolidated_Plan_Mail.pdf` | Regime v2 plan |
| `docs/instruction_docs/macro_intelligence_docs/SOURCING_DATA_FOR_MACRO_RUNIC_AGENT_variables_and_for_SSI_Layers'.pdf` | Which variable comes from which source |
| `docs/instruction_docs/macro_intelligence_docs/Runic_Sample_Nightly_Intelligence Briefing.pdf`, `docs/instruction_docs/macro_intelligence_docs/Runic_Sample_Nightly_Intelligence Briefing (2).pdf` | Target output format |
| `docs/instruction_docs/macro_intelligence_docs/MindWealth_Macro_Runic_Latest.html` | UI reference |
| `docs/instruction_docs/macro_intelligence_docs/SSI_OpenQuestions_DivyanshuTestList (1).docx` | The SSI test list — belongs to [`ssi.md`](ssi.md) |

---

## 2. Status and analysis docs (what we concluded)

| Doc | Covers | Trust |
|---|---|---|
| `docs/ssi_validation/MACRO_REGIME_V2_EXPERIMENT_REPORT.md` | Regime v2 experiment results, §12 open-questions closure | Current |
| `docs/ssi_validation/MACRO_REGIME_V2_CONSOLIDATED_PLAN_SUMMARY.md` | The plan, and §6 open questions / action items | Current |
| `docs/ssi_validation/COMBO_DISCOVERY_PIPELINE_REPORT.md` | Combo discovery run | ⚠ **Wrong — dated 2026-06-06, was labelled Current, corrected 2026-09-03.** Predates the HY OAS proxy→real fix (Aug 2), the CFTC restatement (Aug 24/25), and every other data fix this repo has had since June. The 298-signature panel has never been re-run against any of them <!-- pin --> |
| `docs/ssi_validation/11_vix_regime_multiplier.md` | VIX regime multiplier | Current |
| `testing/macro_th_exp/MACRO_TH_EXP_STATUS_ANALYSIS.md` | Threshold-experiment status, §5 open-question closure | Check date |
| `testing/macro_th_exp/MACRO_TH_EXP_PIPELINE_REPORT_2026-06-09.md` | Pipeline report, with the §6 closure table | Dated — pinned to 2026-06-09 |
| `testing/macro_report_updates/MACRO_REPORT_UPDATE_REQUIREMENTS.md` | R-1…R-10 report requirements, incl. the Combo G/B validation open questions | Current |
| `macro_intelligence/SYSTEM_DOCUMENTATION.md`, `macro_intelligence/README_MAINTENANCE.md` | System + runbook | Current |

---

## 3. Production code

### Engine

| Module | Role |
|---|---|
| `src/macro_intelligence/engine/combo_detector.py` | Fires combos A–G |
| `src/macro_intelligence/engine/combo_c_cancel.py`, `src/macro_intelligence/engine/combo_cancel_probability.py` | Combo C cancel logic and cancel probability |
| `src/macro_intelligence/engine/regime_rules.py` | Regime classification rules |
| `src/macro_intelligence/engine/regime_v2_shadow.py` | v2 shadow run alongside v1 |
| `src/macro_intelligence/engine/vix_bypass.py` | VIX bypass — the Addendum A6 path |
| `src/macro_intelligence/engine/percentiles.py`, `src/macro_intelligence/engine/hit_rates.py`, `src/macro_intelligence/engine/forward_returns.py` | Scoring primitives |
| `src/macro_intelligence/engine/prefilter.py`, `src/macro_intelligence/engine/persistence.py` | Candidate prefilter, state persistence |
| `src/macro_intelligence/engine/pre_catalyst_fragility.py`, `src/macro_intelligence/engine/post_event_transition.py` | Event-window logic |

### Data pulls

| Module | Source |
|---|---|
| `src/macro_intelligence/data/cftc_pull.py` | CFTC TFF — shared with SSI |
| `src/macro_intelligence/data/fred_pull.py` | FRED series |
| `src/macro_intelligence/data/yahoo_pull.py` | Yahoo price/vol series |
| `src/macro_intelligence/data/cpi_pull.py`, `src/macro_intelligence/data/investing_cpi_consensus.py`, `src/macro_intelligence/data/bls_pull.py` | CPI actual + consensus |
| `src/macro_intelligence/data/cape_scrape.py` | CAPE |
| `src/macro_intelligence/data/macro_calendar.py` | Event calendar |
| `src/macro_intelligence/data/source_freshness.py`, `src/macro_intelligence/data/retry_cache.py` | Staleness and retry plumbing |
| `src/macro_intelligence/data/pull_all.py`, `src/macro_intelligence/data/yield_window.py` | Orchestration |

### Model-backed and output

| Module | Role |
|---|---|
| `src/macro_intelligence/claude/regime_classifier.py` | Regime classification |
| `src/macro_intelligence/claude/nightly_briefing.py` | Nightly briefing copy |
| `src/macro_intelligence/claude/geo_news.py` | Geopolitical news |
| `src/macro_intelligence/output/json_writer.py` | Nightly JSON — **writes the `historical_analogs` block the AI Analyst reads** |
| `src/macro_intelligence/output/briefing_renderer.py` | HTML briefing |
| `src/macro_intelligence/output/regime_feed_export.py` | Regime feed |
| `src/macro_intelligence/jobs/nightly_run.py`, `src/macro_intelligence/jobs/friday_pull.py`, `src/macro_intelligence/jobs/monthly_threshold_review.py` | Scheduled jobs |
| `src/macro_intelligence/db/connection.py`, `src/macro_intelligence/db/migrate.py`, `src/macro_intelligence/db/regime_log.py` | `macro_intelligence/data/runic.db` access |
| `src/macro_intelligence/v3_traceability.py` | v3 traceability |

**Serving surface:** `api/routers/macro.py` → `api/services/macro_service.py`;
`api/services/macro_override.py` holds `compute_macro_override()`, shared with
the portfolio and analyst paths.

---

## 4. Scripts

| Group | Scripts |
|---|---|
| Run | `scripts/run_macro_nightly.py`, `scripts/run_macro_friday_pull.py`, `scripts/sync_macro_calendar.py` |
| CFTC | `scripts/download_cftc_tff_zip.py`, `scripts/validate_cftc_tff_columns.py`, `scripts/rebuild_cftc_stored_history.py`, `scripts/export_cftc_restated_series.py`, `scripts/replay_cftc_combo_fires.py`, `scripts/run_cftc_rohit_rerun.py` |
| CFTC reporting | `scripts/compile_cftc_pattern_threshold_report.py`, `scripts/build_cftc_six_point_report.py`, `scripts/export_cftc_threshold_report_pdfs.py`, `scripts/export_cftc_rohit_share_package.py`, `scripts/publish_cftc_rohit_to_google.py` |
| Combos | `scripts/run_combo_discovery_pipeline.py`, `scripts/combo_gate_sweep_v2.py`, `scripts/combo_d_threshold_sweep_export.py`, `scripts/combo_e_horizon_sweep.py`, `scripts/export_combo_de_per_fire_returns.py`, `scripts/export_combo_classification_history.py`, `scripts/show_combo_promotion_candidates.py`, `scripts/analyze_combo_g_b_cascade.py`, `scripts/combo_validated_horizons_table.py` |
| Backfill / repair | `scripts/backfill_macro_history.py`, `scripts/backfill_named_combo_fires.py`, `scripts/rebackfill_cpi_combos.py`, `scripts/retag_combo_fires_v2_regimes.py`, `scripts/wipe_runic_db.py` |

---

## 5. Config, data, artifacts

| Path | What |
|---|---|
| `macro_intelligence/CONFIG.yaml` | **Live thresholds** — the source of truth |
| `macro_intelligence/SSI_CONFIG.yaml` | SSI config — see [`ssi.md`](ssi.md) |
| `macro_intelligence/CFTC_TFF_COLUMNS.yaml` | Column manifest the parser validates against |
| `macro_intelligence/DATA_SOURCES.yaml` | Source registry |
| `macro_intelligence/data/runic.db` | The live Runic DB |
| `macro_intelligence/data/runic.pre_cftc_restate_20260825_180931.db`, `macro_intelligence/data/runic.pre_cftc_restate_20260826_173824.db`, `macro_intelligence/data/runic.pre_cftc_restate_20260827_104333.db`, `macro_intelligence/data/runic.pre_combo_replay_20260827_114053.db` | Pre-restatement snapshots, kept deliberately as evidence <!-- pin --> |
| `macro_intelligence/data/cpi_surprises.csv`, `macro_intelligence/data/cpi_consensus.csv`, `macro_intelligence/data/cape_history.csv`, `macro_intelligence/data/aaii_sentiment.csv` | Series |
| `macro_intelligence/output/` | Nightly JSON, briefings, validation checklists, the CFTC FM/RM exports |
| `testing/macro_th_exp/`, `testing/combo_all_thresholds/`, `testing/combo_de_thresholds/`, `testing/291_combo_tests/`, `testing/5_regime_uplift/`, `testing/macro_report_updates/`, `testing/scheduled_event_regime_intelligence/` | Experiment programs, one directory each |

---

## 6. Tests

| Area | Files |
|---|---|
| Combos | `tests/test_combo_a_vote.py`, `tests/test_combo_b_hy_dual.py`, `tests/test_combo_b_oct_2022.py`, `tests/test_combo_c_fire.py`, `tests/test_combo_c_cancel.py`, `tests/test_combo_cancel_probability.py`, `tests/test_combo_d_thresholds.py`, `tests/test_combo_e_thresholds.py`, `tests/test_combo_f_jun_2020.py`, `tests/test_combo_g.py`, `tests/test_combo_metadata.py`, `tests/test_combo_discovery_pipeline.py` |
| CFTC | `tests/test_cftc_parser.py`, `tests/test_cftc_patterns.py`, `tests/test_cftc_column_manifest.py`, `tests/test_cftc_episode_metrics.py`, `tests/test_cftc_unit_basis.py`, `tests/test_positioning_cftc_meta.py` |
| Regime | `tests/test_regime_classifier_fixtures.py`, `tests/test_regime_source_of_truth.py`, `tests/test_regime_v2_experiments.py`, `tests/test_ssi_vix_regime_oct_2022.py` |
| Output / API | `tests/test_runic_output_schema.py`, `tests/test_api_macro.py`, `tests/test_api_macro_analogs.py`, `tests/test_macro_calendar.py`, `tests/test_macro_percentiles.py` |

---

## 7. Traps

- **`pytest` has clobbered the live `macro_intelligence/output/runic_output.json`.** A test run rolled the
  macro page's date back. There is a `[PENDING]` prod block for it — check it
  before running the suite against a live output directory.
- **The cheatsheet is not the config.** Combo D and E were both re-thresholded
  after the cheatsheet was written (D → `VXTS≥1.18 / CFTC≥95 / VIX≤13` on true
  2-of-3; E → `CAPE≥32 / NFCI≤−0.15 / CFTC≥85` on 3-of-3). Quote
  `macro_intelligence/CONFIG.yaml`, not the PDF.
- **`POST /macro/run-nightly` could clobber the live snapshot.** Also a pending
  prod block. Do not call it casually against prod.
- **The CFTC restatement invalidated downstream tests.** Tests 3 and 4 in
  [`ssi.md`](ssi.md) are marked STALE for exactly this reason; the pre-restate
  DB snapshots above exist so the old numbers can still be reproduced.
- **"DRIFT", not "DEGRADATION".** The alert fires on a monthly-fall trend, not a
  static BT−FWD gap. The old rule fired while forward performance was healthy.
- **Two Fear & Greed-shaped things exist.** CNN Fear & Greed is an SSI Layer-1
  input; the regime engine has its own reads. Test 6's artifact was never
  actually re-run — see [`ssi.md`](ssi.md).
- **Combo staleness has two separate legs, and only one is fixed.** The CFTC
  leg (Combo B/D/E/F's CFTC-percentile input) was corrected 2026-08-27 by
  `scripts/replay_cftc_combo_fires.py` — real result, published hit rates moved
  (B 74.3→71.5, D 70.3→68.0, E 76.6→75.0, F unchanged at 73.7). **The HY-OAS
  leg was deliberately left untouched by that same replay** — its own commit
  message says re-deriving on HY OAS/CNN F&G/CPI changes too would have folded
  unrelated fixes into a commit labelled as a CFTC fix. So Combo A/F/G's HY
  legs, and the whole 298-signature discovery panel, are still scored on the
  **proxy** HY series (BAA10Y, R²≈0.40), not the real ICE BofA OAS backfilled
  2026-08-02. `macro_intelligence/output/runic_output.json`'s live `dominant_reason` cites Combo F's
  "80% 6M hit rate" today — that stat's HY leg has never been recalculated.

---

## 8. Open decisions

The hub's **Open questions** table is the ledger —
[`_HUB.md`](../../instruction_docs/macro_intelligence_docs/_HUB.md). The nine
items in `docs/ssi_validation/SIGNOFF.md` §"Decisions needed from Rohit" are all
still unanswered and the sign-off line is unsigned, so **nothing there may be
treated as approved**. Sheet row 73 delegates threshold finalisation to us; it
does not cover those nine.

---

## 9. Coordinates outside the repo

| What | Where |
|---|---|
| Google Sheet | `mindwealth todos`, tab `v2_TODOs`, id `1a60p0E4D1w4X3xayV65UOvk9dz4b2q9bKLBPPnrHQKg` |
| — CFTC six-point rows | 74–88 (work done, never written back) |
| — blanket threshold delegation | row 73 |
| Mail — CFTC sign-off held | thread `19fcc2348df1e5ca` |
| Mail — data-break report | thread `1a035711a90c0af0` |
| Chats | 20 classified to this feature — see the hub's Claude chats table |
| Prod queue | `docs/dev_to_prod_migration_todos.md` — 9 pending blocks |
| Job status | `docs/mindwealth_ui_job_status.md` — 141 entries, the largest of any feature |

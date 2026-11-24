# Macro Runic — architecture changes, 24–25 Oct 2026

What changed in the Macro Runic system while closing the `macro_tasks` sheet rows from Rohit's
15 Oct mail ("Macro Runic – open items as of 14 Oct", msg `1a13e560e2803c7e`). This is the
engineering view: which layer moved, what the new contracts are, what was deliberately left alone,
and what prod needs.

**State:** all of it is on dev only and **uncommitted**:
- backend: `/home/ubuntu/uiv2/git/MindWealth_UI`, branch `chatbot-dev`, served by `mindwealth-api-dev` on :8507;
- frontend: `/home/ubuntu/MindwealthUI_Vue`, branch `ui-dev`, served by `mindwealth-ui-dev` on :8514.

Prod (:8506 / :8512) is untouched.

Rows covered: 1a, 1e, 1g.2, 1g.4, 2c.2, 2f, 3a.4, 4.4, 4.10, 4.12, 5c.2, 5e, 7a.1.

---

## 1. The pipeline, and where each change landed

```
 DATA PULLS                 TIER ENGINE               COMBO ENGINE                 NIGHTLY JOB                 SERVING
 ───────────                ───────────               ────────────                 ───────────                 ───────
 fred_pull.curve_features ─┐                          combo_detector               nightly_run                 macro_service
   [4.10 steepen = plain   │  percentiles              [5e F = reclaim rule]        ._variables_dashboard       ._enrich_variable_display
    4-week change]         ├─► .evaluate_variable_tier  combo_legs                   [sd_3y_*, change_4wk_bps,   [HY "3.16% (316bps)", SD,
 pull_all._reading_for_var │   [4.4 HY bps + SD leg]    [F legs, flip conditions]    tier_basis, history start] tier_basis fallback,
   [4.4 HY 3y mean/SD/z    │   [4.10 CURVE key fix]     combo_a_split [3a.4]       ._base_rates                  CFTC history dates]
    into meta_json]        │  .compute_sd_stats         combo_metadata              [refresh A split JSON]       ._combo_evidence
 cftc_pull (unchanged) ────┘  .tier_basis [5c.2]        [A two_way → PROVISIONAL]   flip_conditions payload     [PROVISIONAL + split]
                                                       combo_cancel_probability    combo_c_cancel model_*      get_combo_c_cancel_tracker
 runic.db                                               [2c.2 conditional,          [hide when C inactive]      [probability_status/note]
   daily_readings.CFTC  ◄── backfill_runic_cftc_2006    withheld when thin]        nightly_briefing (LLM)        │
   cftc_positioning         [1g.2, 209 rows]                                         [FLIP CONDITIONS, F rule,    ▼
 combo_a_split.json  ◄── written each nightly                                         tier basis, CURVE rule]    Nuxt (ui-dev)
                                                                                    briefing_renderer           runic-mappers.ts, types/api.ts
                                                                                     [HTML/PDF tier-basis note]  RunicVariablesPanel.vue
                                                                                                                main.css [4.12 pu-glow]
```

Data flows left to right, once per nightly run (18:00 UTC cron):
1. The pulls write `daily_readings`.
2. The tier engine assigns NORMAL/RARE/EXTREME.
3. The combo engine fires combos.
4. `nightly_run` assembles the payload and writes `macro_intelligence/output/runic_output.json`.
5. `macro_service` enriches that JSON per request.
6. The Nuxt BFF maps it to the page.

**Timing:**
- Changes in steps 1–4 reach the page at the next nightly run.
- Changes in step 5 (`macro_service`) are live as soon as the dev API restarts. That happened three times: 24 Oct twice, 25 Oct once.

---

## 2. Changes by layer

### 2.1 Data store (`macro_intelligence/data/runic.db`)

| Change | Row | Detail |
|---|---|---|
| CFTC stored history back-filled 2006-06-16 → 2010-06-11 | 1g.2 | 209 weekly rows inserted into `daily_readings` (var `CFTC`) and `cftc_positioning` with `INSERT OR IGNORE`; existing rows untouched. The source is the same restated E-mini-equivalent series the Aug rebuild used (`rebuild_cftc_stored_history.build_reference`). Row date = the Tuesday position date + 3 days, the existing convention (checked against 846 existing rows, 839 raw matches). `pctile_rank_3yr` / `unconditional_pctile` stay NULL until the first full 156-week window (row 2009-06-05). Backup: `runic.pre_cftc_backfill2006_20261025_002359.db`. Result: 1,146 rows 2006-06-16 → 2026-10-23, no gap over 8 days. |
| HY `meta_json` gains `sd_3y_z`, `sd_3y_mean`, `sd_3y` | 4.4 | Written by the nightly pull from now on; history not rewritten. |
| CURVE `meta_json.steepen_4wk_bps` changes meaning | 4.10 | It is now the plain 20-observation change, no longer max(rise from trough, 4w change). Old rows keep the old value. |
| No schema change | — | No new tables or columns. |
| Deliberately **not** rewritten | 4.4, 4.10, 5e | Historical HY tiers (about 2,100 days would change), CURVE regime labels (3,059 STEEPENING days would become NORMAL), Combo F `combo_fires` (the stored 679 rows match neither the old nor the new rule), and any `combo_fires` that depend on them. Each needs a decision before a replay. |

There is also a new generated artifact, `macro_intelligence/data/combo_a_split.json` (3a.4). It is rewritten on every nightly by `_base_rates()` and read by `combo_metadata`.

### 2.2 Ingestion / features

- **`src/macro_intelligence/data/fred_pull.py` — `curve_features()` (4.10)**
  - `steepen_4wk_bps` = `spread_bps.diff(20)`, the plain 4-week change (Rohit's F2a rule).
  - New column `steepen_from_trough_bps` holds the old post-inversion-trough metric. It is kept for the parked F4 research and is read by nothing in the label or tier path.
  - `steepen_bps_post_inversion_trough()` is unchanged.
- **`src/macro_intelligence/data/pull_all.py` (4.4)**
  - For HY, computes `compute_sd_stats()` (trailing 3 calendar years, sample SD).
  - Puts `sd_3y_z / sd_3y_mean / sd_3y` into the tier meta and `meta_json`.
- **CFTC pull: no change.** `fetch_cftc_fast_money_net(2006)` already fed both Runic and Sentiment from 2006-06-13 (1a verified).

### 2.3 Tier engine — `src/macro_intelligence/engine/percentiles.py`

| Function | Before | After | Row |
|---|---|---|---|
| `evaluate_variable_tier("HY")` | `raw >= 400/500` with `raw` in **percent** (3.16), so the bps leg could never fire; the only live path was percentile ≥ 80/95; the "+1/+2 SD" gate on the page was not coded | `bps = raw*100`; RARE = bps ≥ 400 **OR** z(3y) ≥ +1.0; EXTREME = bps ≥ 500 **OR** z ≥ +2.0. The undocumented percentile leg is removed so code matches the gate text | 4.4 |
| `evaluate_variable_tier("CURVE")` | read `meta["steepen_4wk"]`, but the pull passes `steepen_4wk_bps`, so the steepening leg was always 0 | reads `steepen_4wk_bps` (falls back to the old key, NaN-safe) | 4.10 |
| `compute_sd_stats()` | — | new: trailing-N-year mean / SD / z; returns None under 30 obs | 4.4 |
| `tier_basis()` | — | new: a one-line statement of what drives each variable's tier, generated from live CONFIG gates (absolute gate / abs-OR-SD / abs-AND-percentile / percentile) | 5c.2 |

### 2.4 Combo engine

- **`combo_detector.py` — Combo F entry (5e)**
  - Old: a level test, weekly close ≥ 3% above the 50WMA.
  - New: Rohit's reclaim rule, all of:
    - this week closes above the 50WMA;
    - the previous weekly close was below it (no minimum depth);
    - the weekly gain is ≥ +3% (`spx_50wma_reclaim_weekly_pct`);
    - CFTC is at or below the 50th percentile.
  - The weekly gain is computed from closes, so it works on any SPX frame.
  - The 26-week window logic (`evaluate_combo_f_window`) is unchanged.
  - The `evaluate_combo_f_at_date()` validation helper's `OR` became `AND`.
- **`combo_legs.py` (5e)**
  - F legs now mirror the reclaim rule: reclaim week, weekly gain, CFTC; 3 required. The old helper `_spx_vs_50wma` was replaced by `_spx_weekly_state`.
  - New `posture_side()` and `build_flip_conditions(leg_table, posture, a_vote)`, which produce:
    - `flip`: combos that would move the posture to the other side;
    - `strengthen`: present only for BULLISH/BEARISH, so a NEUTRAL posture gets no "strengthen" text;
    - `timing_warning_G`;
    - fixed `rules`.
  - Direction sets: B and F are bullish; C, D and E are bearish; A is two-way, and its note carries the current leg vote; G is a timing warning only.
- **`combo_a_split.py` (new, 3a.4)**
  - Scores Combo A as BRAVE (easy money, bullish) and FEARFUL (tight money, bearish) separately.
  - Side = the A leg vote on the stored readings of each fire date. Ties are CONTESTED (9 of 174 rows) and counted in neither side.
  - Episodes: consecutive Fridays (gap ≤ 10 days) on the same side are one episode, dated at the first fire. The break length is still open with Rohit (3a.1).
  - Per side: episode n, period, 6M/3M hit, mean, median, and a baseline from `spx_base_rate()` with edge.
  - Status is always PROVISIONAL.
- **`combo_metadata.py` (3a.4)**
  - With `combo_hit_rates.A.two_way: true`, `combo_hit_rate_stats('A')` returns `publication_status: PROVISIONAL`, no single hit rate, plus `split`.
  - The reason, short and display helpers render "provisional split" instead of 83.3%.
- **`combo_cancel_probability.py` (2c.2)**
  - New `cpi_not_hot_given_wti()`: pairs each real CPI print (both actual and consensus present) with the WTI 28-day change on its release date, and returns P(not hot | WTI < +5%) only when there are at least `MIN_PAIRED_CPI_PRINTS = 30` conditioned prints.
  - `combo_c_total_cancel_prob()` uses that rate by default:
    - below the minimum, the CPI leg and the combined probability are **None**, with `prob_status: WITHHELD_INSUFFICIENT_CPI_HISTORY` and `prob_note`;
    - with no print left in the window, the governing print decides the leg (1.0 / 0.0).
  - No prior is substituted. On dev today there are 7 conditioned prints out of 11, so the probability is withheld.
  - The legacy `cpi_not_hot_rate()` (50% prior) stays for old callers only.

### 2.5 Nightly job — `src/macro_intelligence/jobs/nightly_run.py`

New or changed `variables_dashboard` row fields:

| Field | Variable | Row |
|---|---|---|
| `sd_3y_z`, `sd_3y_mean`, `sd_3y` | HY | 4.4 |
| `change_4wk_bps` | CURVE | 4.10 |
| `tier_basis` | all 12 | 5c.2 |
| `pctile_source_history_start` = `cftc.first_report_date` (was the hard-coded `"2006-01-01"`); new `pctile_first_full_window`; `pctile_note` rewritten (no more "2006 (A4b)") | CFTC | 1g.4 |

Other changes:
- **`payload["flip_conditions"]`** (5e): built after the leg table, from `brave` and `_combo_a_direction_vote()`. Failure-safe, returning `{}`.
- **`payload["combo_c_cancel"]`** (2c.2):
  - `model_cancel_prob`, `model_wti_leg_prob` and `model_cpi_leg_prob` are None unless C is active;
  - new `model_prob_status` (`HIDDEN_COMBO_C_INACTIVE` or the model status), `model_prob_note`, `model_cpi_conditional_n` and `model_cpi_prints_with_consensus`.
- **`_base_rates()`** (3a.4): rewrites `combo_a_split.json` before the per-combo baselines. Failure-safe.

### 2.6 Briefing — LLM prompt and renderer

- **`claude/nightly_briefing.py`**
  - Variable guide:
    - new TIER BASIS rule: name the basis for RARE/EXTREME, never the percentile when the gate is absolute;
    - CURVE: STEEPENING = 4-week change ≥ +15bps, and the brief must quote the change;
    - F: described as a reclaim, not a level test.
  - SECTION 5 now has to use only the code-built FLIP CONDITIONS: no durations, no extra combos, no "strengthen" without a strengthen list.
  - The prompt payload gains a `FLIP CONDITIONS` JSON block, and the variable summary entries gain `tier_basis` and `change_4wk_bps`.
- **`output/briefing_renderer.py`**: variable rows carry `tier_basis`. The HTML and PDF briefs print a "Tier basis" footnote for RARE/EXTREME rows; the table layout is unchanged.

### 2.7 Serving — `api/services/macro_service.py`

| Area | Change | Row |
|---|---|---|
| HY row | `current_display` = `"3.16% (316bps)"`; new `sd_display` (`"+0.18 SD vs 3y mean 3.09% (SD 0.39pp)"`); `pctile_display` gets `" · +0.18 SD (3y)"` appended so the existing UI shows it without a frontend change | 4.4 |
| All variable rows | `tier_basis` filled from CONFIG when the snapshot predates it; the heatmap passes `tier_basis` through | 5c.2 |
| CFTC row | `pctile_source_history_start` / `pctile_first_full_window` read from `cftc.*` config on every request, so they are right before the next nightly | 1g.2 / 1g.4 |
| Combo evidence | `_combo_evidence()` handles `PROVISIONAL`: no hit rate, plus `split` and `summary`. `_description_with_evidence()` appends the summary for A. **This changed the A card text on dev immediately.** | 3a.4 |
| C cancel tracker | `probability_model` gains `probability_status`, `probability_note`, `cpi_conditional_n`, `cpi_prints_with_consensus` | 2c.2 |

### 2.8 Configuration — `macro_intelligence/CONFIG.yaml`

| Key | Value | Row |
|---|---|---|
| `variables[HY].rare.sd_3y` / `.extreme.sd_3y` | 1.0 / 2.0 | 4.4 |
| `variables[CFTC].pctile_start` | `"2006-01-01"` → `"2006-06-13"` | 1g.4 |
| `cftc.first_report_date` | `"2006-06-13"` | 1g.2 / 1g.4 |
| `cftc.full_history_warmup_weeks` | 52 | 1g.4 |
| `cftc.first_full_window_date` | `"2009-06-02"` | 1g.4 |
| `combo_hit_rates.A.two_way` | `true` | 3a.4 |
| `briefing.combo_direction.A` | `"BEARISH"` → `"TWO-WAY"` | 5e |

The B4 window audit still passes 12/12 after these.

### 2.9 Frontend — Nuxt dev tree (`/home/ubuntu/MindwealthUI_Vue`, `ui-dev`)

| File | Change | Row |
|---|---|---|
| `assets/css/main.css` | `.heat-ext` animation `pu` (opacity 1 → 0.15) → new `pu-glow` (border colour + box-shadow only); `pu` kept for the live dots | 4.12 |
| `types/api.ts` | `tier_basis?: string` on the variable row type | 5c.2 |
| `server/utils/runic-mappers.ts` | maps `tier_basis` from the heatmap API | 5c.2 |
| `components/runic/RunicVariablesPanel.vue` | basis line under the tier in the "Today" cell | 5c.2 |
| `test/runic-15oct-bindings.spec.ts` | `tier_basis` pass-through test | 5c.2 |

The frontend was built by hand (`npm run build` with Node 20) and `mindwealth-ui-dev` was restarted. I did not use `fetch-and-reload-dev.sh`, because its `git pull` would touch a tree with other sessions' uncommitted work.

### 2.10 Research and analysis modules (report only; no live effect)

| Module | Purpose | Row |
|---|---|---|
| `src/sentiment_superindex/analysis/cftc_runic_bde_retest.py` | B < 15th / D ≥ 95th / E ≥ 85th on restated FM net/OI, under the full-history and rolling-3y windows, graded on rules a–e (Q16 translation). Result: nothing passes under either window | 1e |
| `cftc_netoi_rerun.full_history_pctile()` | now enforces the 52-week warm-up (first ranked week 2007-06-12); published Q16 and B/D/E results unchanged, since the analysis starts 2009-06-02 | 1g.4 |
| `scripts/combo_f_reclaim_rule_compare.py` | old level rule vs reclaim rule on the same CFTC series: 11 episodes, 81.0% 6M vs 8 episodes, 88.4% | 5e |
| `scripts/combo_a_brave_fearful_split.py` | builds `combo_a_split.json` by hand | 3a.4 |
| `scripts/backfill_runic_cftc_2006.py` | the 1g.2 back-fill (dry run by default) | 1g.2 |

---

## 3. New contracts at a glance

**New status values**

| Value | Where | Meaning |
|---|---|---|
| `PROVISIONAL` | combo evidence `status` / `publication_status` | Shown with numbers but not validated (Combo A) |
| `WITHHELD_INSUFFICIENT_CPI_HISTORY` | `combo_c_cancel.model_prob_status` | Too few clean CPI prints for the conditional; no number |
| `HIDDEN_COMBO_C_INACTIVE` | same | C not active, so nothing to cancel |
| `TWO-WAY` | `briefing.combo_direction.A` | A has no fixed direction |

**New payload and API keys:**
- `flip_conditions{posture_side, flip[], strengthen[]?, timing_warning_G, rules}`
- `variables_dashboard[].tier_basis | sd_3y_* | change_4wk_bps | pctile_first_full_window`
- `sd_display`
- `evidence.split | evidence.summary`
- `probability_model.probability_status | probability_note | cpi_conditional_n | cpi_prints_with_consensus`

All of them are additive. No existing key was removed or renamed. `combined_cancel_prob` / `model_cancel_prob` can now be `None`; the renderer and API already guard for None.

---

## 4. What a user will see change

| Where | Change | When |
|---|---|---|
| 12-variable table, HY | `3.16% (316bps)`, percentile + SD; tier may drop RARE → NORMAL (3.40%, z +0.85 is NORMAL under the spec) | API display now; tier at the next nightly |
| CURVE | STEEPENING → NORMAL (4-week change 0bps on 23 Oct) | next nightly |
| Each tier | basis line under the tier; brief footnote | page now (API fallback + Nuxt); brief at the next nightly |
| CAPE / any EXTREME tile | glow pulse, no fade | now (dev UI rebuilt) |
| Combo A card | "PROVISIONAL, not validated: BRAVE … ; FEARFUL …", no 83.3% | now |
| C cancel probability | hidden while C is inactive; withheld with a reason when C is active | next nightly |
| Brief section 5 | code-built flip list, A two-way, no NEUTRAL "strengthen" | next nightly with Claude |
| Combo F | fires only on a reclaim week | next F reclaim; history unchanged |
| CFTC row note | "history starts 2006-06-13, first full window 2009-06-02" | now |

---

## 5. Deliberately not changed

- **Stored history rewrites:** HY tiers, CURVE labels, F `combo_fires`, and anything downstream. These are decisions for Rohit or Divyanshu.
- **Live CFTC ranking:** still raw Lev Money net over a rolling 156 weeks. Net/OI and full-history ranking wait on the window question (1d/1e).
- **NFCI tier:** still percentile-only. The level gates wait on Rohit (4.3; NFCI would sit at RARE in 152 of the last 157 weeks).
- **`cftc_pull.MIN_PCTILE_WINDOW_OBS = 100`:** the live engine still publishes a CFTC rank from 100 weeks, while stored history and studies use the full 156-week rule.
- **`emission_vectors`:** not back-filled; every variable there starts 2010-01 by design.
- **Combo G:** the HY 4-week leg still reads FRED live (3-year cap).
- **2f three-leg replay:** blocked on a real CPI consensus archive from 2002. Investing.com returns 403 to the server and Firecrawl has no credits; nothing was fabricated.

---

## 6. Ops and runtime record

- Dev API restarted on 24 Oct (twice) and 25 Oct (once). Dev UI rebuilt and restarted on 24 Oct.
- `runic.db` backup before the back-fill: `macro_intelligence/data/runic.pre_cftc_backfill2006_20261025_002359.db`.
- A full pytest run added harmless rows to `runic.db` (`data_pull_log` × 8, `regime_multipliers` × 2). `runic_output.json` was unchanged.
- Tests:
  - backend 1131 passed in the full run; frontend 140 passed;
  - the 3 SSI stored-history tests (regime labels on 13–19 Oct rows) fail; I changed no SSI code, but I didn't run them on a clean checkout;
  - new tests: `test_flip_conditions.py`, plus additions to `test_macro_percentiles.py`, `test_curve_steepen.py`, `test_briefing_renderer.py`, `test_combo_cancel_probability.py` and `test_cftc_unit_basis.py`; `test_combo_legs.py` was patched.

---

## 7. Prod migration order

The full list is in `docs/dev_to_prod_migration_todos.md`, block "2026-10-24 — Macro Runic `macro_tasks` not-started rows". Order:

1. Commit and push `chatbot-dev` and `ui-dev`; review the open prod queue.
2. Merge `chatbot-dev` → `chatbot-prod`. Deploy with `scripts/prod-pull-and-restart.sh`, which restarts `mindwealth-api`.
3. Prod data, in order:
   1. CFTC restatement re-export;
   2. `scripts/rebuild_cftc_stored_history.py --apply`;
   3. **`scripts/backfill_runic_cftc_2006.py --apply`**;
   4. clean the fabricated CPI rows in prod `runic.db` (from the 15 Oct block) **before** the conditional cancel probability can be meaningful.
   Back up first each time.
4. Merge `ui-dev` → `presentation-prod`, `npm ci && npm run build`, restart `mindwealth-ui`. This needs the user's confirmation.
5. Let one nightly run, then check: HY / CURVE tiers, `flip_conditions`, `combo_c_cancel.model_prob_status`, the A card, `combo_a_split.json`.

---

## 8. Open decisions that would change this architecture

| Decision | Owner | Effect if answered |
|---|---|---|
| CFTC window (1d/1e) | Rohit | switch the live CFTC leg to net/OI; full history would use `full_history_pctile` with the 52-week warm-up |
| Replace the stored F history (5e) | Rohit | replay F `combo_fires` with the reclaim rule; published F hit rate moves |
| Episode gap tolerance (3a.1) | Rohit | rerun `combo_a_split` and the B/F episode counts |
| NFCI level gates (4.3 / MR-016) | Rohit | NFCI tier logic in `percentiles.py`; Combo A leg counts |
| Replay HY / CURVE history | Divyanshu / Rohit | rewrite stored tiers and labels, then the dependent combo fires |
| CPI consensus archive (2f / 2e) | Rohit / Ahil | unblocks the C cancel probability and the 2002 replay with no code change |

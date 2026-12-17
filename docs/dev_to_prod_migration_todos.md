# Dev → Prod migration todos

Living checklist for moving **`chatbot-dev`** work from the git clone to **`chatbot-prod`** / production.

**Dev clone:** `/home/ubuntu/uiv2/git/MindWealth_UI` (branch `chatbot-dev`, API `:8507`)  
**Prod clone:** `/home/ubuntu/uiv2/prod/MindWealth_UI` (branch `chatbot-prod`, API `:8506`)  
**Nuxt UI:** `/home/ubuntu/MindwealthUI_Vue` (`:8512`) — **separate repo**, not deployed via `prod-pull-and-restart.sh`

Update this file **after every meaningful dev change** with what to merge, revert, copy, or configure for prod.

Reference deploy skill: `.cursor/skills/prod-pull-and-details/SKILL.md`

---

## Status legend

| Tag | Meaning |
|-----|---------|
| `[PENDING]` | Not yet on prod |
| `[DEV-ONLY]` | Intentional dev shortcut — **revert** before/at prod cutover |
| `[PROD-ACTION]` | Manual step on server after git merge (secrets, systemd, bootstrap) |
| `[DONE]` | Completed on prod (date in notes) |

## 2026-12-17 — Reply-status Slack bot (private app MW Replies, repo divsum127/mw-slack-bots) `[PENDING]`

Host-side ops tool, not part of the API/Nuxt deploy. Code lives in its own private repo checked out at `MindWealth_UI/slackbot/` (gitignored here). Runs from the git clone.
- MindWealth_UI git files: `.claude/settings.json` (PostToolUse hook), `.claude/skills/slack-*/SKILL.md`, `deploy/systemd/mindwealth-replybot.service`, `.gitignore`, `.env.example`.
- Runtime (never in git): `.env` REPLYBOT_USER_TOKEN (xoxp-), REPLYBOT_APP_TOKEN (xapp-), JIRA_EMAIL, JIRA_API_TOKEN (scoped, read:jira-work) via `bash slackbot/set-tokens.sh`; `~/.mw-replies/registry.db`.
- systemd: `/etc/systemd/system/mindwealth-replybot.service` installed 2026-12-17, not enabled. Go live: `sudo systemctl enable --now mindwealth-replybot`.
- Slack: app A0CTM9L9U76 → Install App (user token) + App-Level Token (connections:write). No bot user, nothing to invite.
- Smoke: in your self-DM type `? help`; forward Rohit's 17 Dec 9:25 AM message to yourself -> expect READY 2026-12-17#7 with both versions in a thread; `python3 -m slackbot.replies health`; `python3 -m slackbot.replies jira-check MW-38`.

## 2026-12-16 — Claude report F-Track short fixes: level parse, entry anchor, target > 0, reference dates, break-level field (MW-38) `[PENDING]`

- **Core repo `/home/ubuntu/MindWealth` (branch `main`, uncommitted):** `helper_functions/claude_lateness_metrics.py`, `util.py` (additive hunks only), `helper_functions/fib_ret.py`, `constant.py` (one prompt glossary entry, additive), `tests/test_ftrack_short_report_fixes.py` (new), `tests/test_claude_lateness_metrics.py`. Commit only these hunks; `util.py`, `constant.py` and `send_email.py` carry other sessions' uncommitted work.
- **No UI repo code change:** the API (`api/services/signal_enrichment_service.py`, `src/utils/quality_refresh.py`) imports `claude_lateness_metrics` from core, so it picks the fix up on the next API restart.
- **Live already:** the core nightly cron (22:00 UTC, `emailscript.sh`) runs from the same tree, so the 16 Dec nightly uses these changes. `[PROD-ACTION]` restart `mindwealth-api.service` so the API's in-process copy reloads.
- **Open-bar re-dating (follow-up, same day):** new `helper_functions/open_bar_signal_dates.py` + `tests/test_open_bar_signal_dates.py`, one hook at the top of `util.final_reorder_column`. Runtime store `trade_store/US/open_bar_signals/*.json` created and seeded on the core host (gitignored, never commit). INDIA store starts empty.
- **Smoke tests:** `cd /home/ubuntu/MindWealth && venv/bin/python -m pytest -p no:dash tests/test_ftrack_short_report_fixes.py tests/test_claude_lateness_metrics.py tests/test_open_bar_signal_dates.py`. 16 Dec new-signal list: NVDA Q short not listed as new; outstanding shows it dated 2026-12-14. In the 16 Dec Claude report: no theoretical_entry_price of 50 / 78.6 / 88.6, no negative function target, F-Track rows state level and price vs level, reference high dated on its real day.

## 2026-12-16 — Rohit 11 Dec unblocked cards: Friday/nightly cron timing, stage log, hit rates, D wording, macro-watch in signal emails, intraday dry run `[PENDING]`

- **Git files (UI repo, merge chatbot-dev → chatbot-prod):** `api/services/macro_service.py` (list + detail combo record), `testing/macro_th_exp/run_d6_smoke_tests.py`, `src/macro_intelligence/output/structured_brief.py`, `src/macro_intelligence/engine/combo_detector.py`, `src/macro_intelligence/jobs/stage_log.py` (new), `src/macro_intelligence/jobs/nightly_run.py`, `scripts/run_macro_nightly.py`, `scripts/install_aws_cron.sh`, `scripts/install_aws_cron_dual.sh`, `tests/test_nightly_stage_log.py` (new), `tests/conftest.py`. Needs the 14 Dec engine block (`friday_pull.py` session guard) merged with it.
- **Vue (`MindwealthUI_Vue`, ui-dev → prod):** `utils/runic-g-display.ts`, `utils/runic-combo-display.ts`, `utils/runic-regime.ts`, `types/api.ts`, `constants/terminal-configs.ts`, `server/utils/runic-mock-data.ts`; Nuxt rebuild.
- **Core repo `/home/ubuntu/MindWealth/send_email.py`:** macro-watch block, OFF until `export MW_MACRO_WATCH_BLOCK=1` is added to `emailscript.sh` (user's yes). `[PROD-ACTION]` after the UI merge, point `MW_MACRO_WATCH_MODULE` at `/home/ubuntu/uiv2/prod/MindWealth_UI/api/services/macro_watch.py` so the block reads prod's runic_output.json. `[DEV-ONLY]` until then it reads the dev clone.
- **Crontab `[PROD-ACTION]`:** prod lines still `30 17 * * 5` (Friday, before the close) and `0 18 * * 1-5` (nightly, mid-session). After merge: Friday `45 22 * * 5`, nightly `30 20,21 * * 1-5 ... --at-et 16:30` (decide whether prod nightly also emails). Dev lines changed 16 Dec.
- **Intraday scan:** dev cron in `--dry-run`. `[PROD-ACTION]` prod line only after live switch-on is approved; one emitter only (dev or prod, not both) to avoid double flash emails.
- **Smoke tests:** `pytest tests/test_nightly_stage_log.py`; after the first prod nightly, `nightly_stages.jsonl` has one run with `email_report ok`; Fri 22:45 UTC `friday_pull.log` shows a stored date (not SKIPPED); `/macro/combos` B shows 0.875 n=8 TESTED; macro page has no "crowded fast money" / "FOMO".

## 2026-12-08 — Sentiment VXTS row in Rohit's 30 Nov wording `[PENDING]`

- **MindWealth_UI (chatbot-dev → chatbot-prod):** `api/services/reports_service.py`, `tests/test_sentiment_vxts_macro_context.py`.
- **Vue (ui-dev → main):** `server/utils/sentiment-mapper.ts`, `test/sentiment-page-fixes-20261206.spec.ts`, `test/sentiment-audit-regressions.spec.ts`.
- **Depends on:** the 2026-12-06 Sentiment page and SSI blocks, and Runic `edge_text` / `tier_basis` on prod.
- **Host:** API restart; Nuxt build + restart.
- **No DEV-ONLY revert.**
- **Smoke:** the Sentiment VXTS row has no "contango"; it shows "(context only)"; at RARE/EXTREME it carries the Macro edge sentence.

## 2026-12-07 — SECURITY: BFF routes must validate the session cookie `[PENDING]` (urgent)

- **Prod is exposed now:** `curl -b 'mw_access_token=x' https://www.mindwealth.co/api/<route>` returns live data (8512 confirmed 2026-12-07 with a placeholder cookie).
- **Vue (ui-dev → main):** `server/middleware/bff-auth.ts`, `server/utils/session-check.ts`, `test/bff-session-check.spec.ts`.
- **Host:** prod Nuxt `npm run build` + restart. No env change: it uses the existing `NUXT_API_BASE_URL` / `NUXT_API_KEY`.
- **No DEV-ONLY revert.**
- **Smoke:** a placeholder cookie gives 401 on `/api/sentiment`; a real login loads Dashboard, Sentiment and Portfolio; `/api/landing-stats` is still public.

## 2026-12-06 — SSI rows stamped with their close, COT release calendar, CNN pre-open guard `[PENDING]`

- **Git (chatbot-dev → chatbot-prod):** `src/sentiment_superindex/engine/positioning.py`, `src/sentiment_superindex/data/staleness.py`, `src/sentiment_superindex/engine/superindex.py`, `src/sentiment_superindex/data/cnn_fear_greed.py`, `tests/test_ssi_regime_block.py`, `tests/test_cftc_patterns.py`, `docs/mindwealth-api-docs/changelog.md`, `docs/ssi_validation/rohit_cot_layer3_decision_20261206/`.
- **Prod data step (after merge):** back up prod `macro_intelligence/data/ssi/ssi.db`, run `scripts/rebuild_ssi_history.py --start 2015-01-01` in the prod clone (deploy step), then `scripts/run_ssi_daily.py`; re-attach live Layer 4 blocks one session back if wanted (dev used a scratchpad script). Needs Divyanshu's go-ahead: it moves every stored prod SSI value.
- **Cron:** unchanged (08:00 UTC Mon-Fri); the job now writes the previous session.
- **No DEV-ONLY revert.**
- **Smoke:** `positioning.date` equals the last NYSE close; `inputs_meta.layer3_cftc.release_date` is the Monday in a Thanksgiving week; `missed_releases` 0 on a Friday-morning run.

## 2026-12-06 — SSI Sentiment page display-only fixes (template rows, Liquidity Exit HELD, per-leg size, of 5, SKEW row, COT release date) `[PENDING]`

- **MindWealth_UI (chatbot-dev → chatbot-prod):** `src/sentiment_superindex/engine/superindex.py` (`history_stats` → `hist_pctile`), `src/sentiment_superindex/engine/positioning.py` and `src/sentiment_superindex/data/cftc_patterns.py` (holiday-aware COT `release_date` / `next_release`), tests `tests/test_cftc_patterns.py`, `tests/test_positioning_cftc_meta.py`. Display fields only; no score change.
- **MindwealthUI_Vue (ui-dev → main):** `server/utils/sentiment-mapper.ts`, `components/sentiment/SentimentLayerDetail.vue`, `pages/sentiment.vue`, `constants/terminal-configs.ts`, `types/api.ts`, tests `test/sentiment-mapper.spec.ts`, `test/sentiment-audit-regressions.spec.ts`, new `test/sentiment-page-fixes-20261206.spec.ts`, fixture `test/fixtures/sentiment-layers-dev-20261204.json`.
- **Depends on:** the 2026-12-02 VXTS block (labels and `structure`/`tier` fields) and prod running the current SSI code (prod still shows "of 6", COVERAGE_INCOMPLETE and SKEW voting).
- **Host:** Nuxt `npm run build` + restart the prod UI service; API restart; percentile and release-date fields appear after the next 08:00 UTC SSI run.
- **No DEV-ONLY revert.**
- **Smoke:** Sentiment page Layer 3 shows Liquidity exit HELD; composite header shows the per-leg size; Layer 2 header "≥2 OF 5"; SKEW row shows its value; every Layer 1/2/3 row has "as of" and an ⓘ.

## 2026-12-03 — Rohit 30 Nov Macro Runic email (NFCI tiers, CFTC card, D/D_CONF, G1/G2 lifecycle, COT release rule, PPI, intraday scan, site banner) `[PENDING]`

- Git files (UI repo): `macro_intelligence/CONFIG.yaml`; `src/macro_intelligence/` engine/data/db/jobs/output files listed in job status 2026-12-03 #1; `api/routers/macro.py`, `api/services/{macro_service,macro_watch,macro_intraday_scan,analyst_service}.py`; `chatbot/{macro_context,llm_router}.py`; `scripts/macro_intraday_scan.py`; tests; `docs/ssi_validation/rohit_30nov_runic/**` (research results the engine reads: `g/`, `bed_cards/`, `vxts_cot/` `results/decisions.json`). Vue repo: new `components/runic/{RunicGTracker,RunicGSignalCard,RunicGChips,RunicComboEvidence,RunicComboExtraCard,RunicIntradayFlash,RunicVolCftcStrip}.vue`, `components/SiteMacroBanner.vue`, `components/analyst/AnalystMacroAdvisoryCard.vue`, `composables/useRunicG.ts`, `server/api/macro/{runic-g,site-banner}.get.ts`, `server/utils/runic-g-mappers.ts`, `utils/macro-advisory.ts`, plus edits to `pages/macro.vue`, `layouts/terminal.vue`, `RunicOverviewPanel.vue`, `RunicCombosPanel.vue`, `RunicVariablesPanel.vue`, `runic-mappers.ts`, `types/api.ts`, `composables/useOverwatch.ts`, `AnalystAlertsView.vue`, `utils/{macro-tier-flags,tier-notify}.ts`, `test/runic-30nov-g.spec.ts`. Ship API and Nuxt together.
- Core repo (`/home/ubuntu/MindWealth`): macro watch block in `send_email.py` is NOT live; tested in `dev_email/send_email_dev.py`. Copy into live `send_email.py` only on the user's go.
- Dev-only to revert: none. (`.output.prev` in the Vue repo is a local backup, delete after sign-off.)
- Runtime on prod: back up `runic.db`; run `db/migrate.py` (new G lifecycle tables) and the G backfill; run the CFTC release-date replay (159 rows) and PPI backfill; run `scripts/run_macro_nightly.py` once; restart `mindwealth-api`; build Nuxt, restart `mindwealth-ui`. Optional cron (market hours): `*/15 13-21 * * 1-5 cd <repo> && .venv/bin/python scripts/macro_intraday_scan.py >> macro_intelligence/logs/intraday_scan.log 2>&1`. Set `MACRO_SITE_URL` as for tier alerts.
- Smoke tests: `/macro` shows G2 card with state/legs/history and G1 grey; D and D-confirmed separate cards; CFTC card four values + full rank; `/api/v1/macro/site-banner` 200; `/api/v1/macro/intraday/vol` shows close + intraday with times; briefing NFCI NORMAL row has no signal; chatbot "is G2 live" answers with confirm date 19 Nov.

## 2026-12-02 — SSI VIX ratio is VXTS (VIX3M ÷ VIX) `[PENDING]`

- Git files: see job status 2026-12-02 #1 (SSI engine, `SSI_CONFIG.yaml`, tests, API docs) and the Nuxt files in `MindwealthUI_Vue`. Ship API and Nuxt together: the field name `vix_ratio` is unchanged but its value is the reciprocal.
- Dev-only to revert: none.
- Runtime on prod: back up `ssi.db`, run `scripts/rebuild_ssi_history.py` then `scripts/run_ssi_daily.py`, restart `mindwealth-api`, build Nuxt, restart `mindwealth-ui`.
- Smoke test: Sentiment Layer 2 row reads `VXTS (VIX3M ÷ VIX)` and equals the Macro VXTS for the same close; below 1 reads backwardation.

## 2026-12-01 — [W64] CEG, VST, BE, TLN, NEE, GEV, CAT added to the asset universe (core repo) `[PENDING]`

- Git files (MindWealth_UI): none. Core repo `/home/ubuntu/MindWealth` (uncommitted): `data/stake.csv`, `data/observationstake.csv`, `fetch_missing_ipo_dates.py`, `success_rates/INDIA/*-Forward-Testing.json`.
- Dev-only to revert: none. The core repo is the live host, so the change is already live; no prod-clone merge needed.
- Runtime / host: `mindwealth-app.service` restarted 2026-12-01 (Dash, port 8505).
- Smoke test: tonight's 22:00 UTC nightly run (emailscript.sh) lists signals for the seven; Dash shows them. Mark `[DONE]` after that.

## 2026-12-01 — Tier alert percentile label shows each variable's real window (CAPE "since 1881", CFTC "(net/OI)") `[PENDING]`

- Git files (modified): `src/macro_intelligence/output/tier_alerts.py`, `tests/test_macro_tier_flags.py`.
- Why: Rohit 26 Nov / 1 Dec: the alert and AI Analyst flag printed "pctile 3yr" for every variable; CAPE, NFCI, WALCL, CURVE rank on full history.
- Runtime / host: none. Takes effect on the next nightly macro run (alert email, AI Analyst `tier_flags`, chatbot flag lines).
- Smoke test: after the next run, the alert or AI Analyst shows `CAPE ... 98th pctile since 18xx` and `CFTC ... pctile 3yr (net/OI)`.

## 2026-12-01 — Retired Claude model id -> claude-sonnet-5-5 `[PENDING]`

- **URGENT, prod chatbot is failing now**: prod default `CLAUDE_MODEL` (`chatbot/config.py`) is the retired `claude-sonnet-4-5-20250929` and prod `.env` has `MACRO_CLAUDE_MODEL=claude-sonnet-4-20250514` (also 404).
- Git files to merge: `chatbot/config.py`, `chatbot/chatbot_engine.py`, `chatbot/memory_manager.py`, `src/macro_intelligence/claude/_client.py`, `api/services/analyst_copy_service.py`, `macro_intelligence/CONFIG.yaml`, `.env.example`.
- `[PROD-ACTION]` edit prod `.env`: set `MACRO_CLAUDE_MODEL=claude-sonnet-5-5` (not in git); check no `CLAUDE_MODEL` override. Then `bash scripts/prod-pull-and-restart.sh`.
- Core repo `/home/ubuntu/MindWealth` changes are on the host already (not part of this branch).
- Smoke: one chatbot question on prod, macro nightly run, `journalctl -u mindwealth-api` shows `Calling claude-sonnet-5-5`, no 404/400.

## 2026-11-24 — Chatbot live price check: system price vs market price ([W59]) `[PENDING]`

- **Git files (MindWealth_UI, chatbot-dev, uncommitted):** new `chatbot/live_price_check.py`; `chatbot/chatbot_engine.py` (block appended in the single-query path after the closed-trade section and in the HYBRID path before SOURCE C; `live_price_check` added to both metadata dicts); new `tests/test_live_price_check.py` (14); `tests/conftest.py` (`LIVE_PRICE_CHECK_ENABLED=false` default for unit tests); `scripts/regression_check.sh` (fast tier list); `tests/regression/live/cases.py` (cases `live_price_meta_mtm`, `live_price_multi`, `live_price` check on `hold_reduce_meta`); `tests/regression/live/test_chatbot_battery.py` (`live_price` check, live prices count as grounded).
- **Runtime / env:** none required. Optional env knobs: `LIVE_PRICE_CHECK_ENABLED` (default true), `LIVE_PRICE_MATERIAL_PCT` (1.0), `LIVE_PRICE_CACHE_TTL_SECS` (600), `LIVE_PRICE_TIMEOUT_SECS` (4), `LIVE_PRICE_TOTAL_BUDGET_SECS` (6), `LIVE_PRICE_MAX_TICKERS` (8), `LIVE_PRICE_TAVILY_FALLBACK` (true). Needs outbound access to Yahoo (yfinance already in requirements) and the existing `TAVILY_API_KEY`.
- **Host:** restart `mindwealth-api.service` after the merge (deploy step).
- **Depends on:** the same merge as the 24 Nov chatbot fixes (engine file carries both); do not cherry-pick this hunk alone.
- **Smoke:** on prod, ask "should I hold or reduce META?" in the evening ET before the nightly sync finishes: the answer must show System price (last sync close) and Market price (yfinance, date) and MTM on the market price; `live_price_check` in the job metadata lists META. After the sync it shows IN_LINE.

## 2026-11-24 — SSI Q1 HYG/LQD 4-week change + Q2 plain z for CNN F&G and VIX/VIX3M + /ssi/summary posture follows the level-or-percentile rule (SKEW stays information only) `[PENDING]`
- Git files (merge `chatbot-dev` -> `chatbot-prod`): `src/sentiment_superindex/data/pull_all.py`, `src/sentiment_superindex/engine/superindex.py`, `src/sentiment_superindex/engine/layer2.py`, `macro_intelligence/SSI_CONFIG.yaml`, `api/services/macro_service.py`, `tests/test_ssi_spec_alignment.py`, `tests/test_ssi_contract.py`, `tests/test_ssi_layer2.py`, `tests/test_sentiment_layers_gate_votes.py`. Merge after (or with) the 2026-11-23 SSI block.
- Runtime: back up prod `ssi.db`, then run `scripts/rebuild_ssi_history.py` (history changes from 2015) and `scripts/run_ssi_daily.py`; the score of every stored date moves. No DEV-ONLY revert, no systemd change; restart `mindwealth-api.service`.
- Frontend (Parth, Nuxt repo): HYG/LQD row label "4-week change", raw value is a % change; CNN/VIX rows no longer band-mapped (`band_mapped` false).
- Also `tests/test_ssi_summary_posture.py` (new).
- Smoke: `/api/v1/macro/ssi/summary` posture RISK_ON and long_signal_active true whenever positioning.json long is active (e.g. pct <= 20); ssi_percentile_5y for 2026-11-20 in `/history` = 8.0; skew row `info_only` with the complacency reading; `layers.layer2.components.hyg_lqd.label` = "HYG/LQD 4-week change"; `vix_ratio.sign_flipped` true; multiplier equals Regime Grid.
- Status: dev done 2026-11-24, uncommitted.

## 2026-11-23 — Macro daily close, CAPE refresh, CURRENT units, percentile labels, alert link (W32, W47, W39, macro_tasks [22]) `[PENDING]`

- **Git files (MindWealth_UI, chatbot-dev, uncommitted):** `src/macro_intelligence/data/yahoo_pull.py` (drops today's unfinished Yahoo bar before 16:20 ET), `macro_intelligence/CONFIG.yaml` (`source_freshness.cape_max_lag_days` 7 to 1), `src/macro_intelligence/output/briefing_renderer.py` (units in CURRENT for all 12, percentile capped 0 to 100, window label per variable, header "Percentile (window)"), `src/macro_intelligence/output/tier_alerts.py` (alert link), `chatbot/macro_context.py` (percentile window labelled per variable, CAPE no longer "3 years"), tests in `tests/test_macro_tier_flags.py` and `tests/test_chatbot_macro_regime_context.py`. Data work: `docs/ssi_validation/rohit_29oct_runic/combos_dg/build_overlap_tables.py` and `d_dconfirmed_episode_tables.md`.
- **DEV-ONLY, revert at prod cutover:** the alert email link defaults to `http://51.20.53.218:8514/macro` (dev Nuxt, the only reachable app). When `www.mindwealth.co` points at the Nuxt app, set `MACRO_SITE_URL=https://www.mindwealth.co/macro` in the nightly environment (or change `DEFAULT_MACRO_PAGE_URL`). www.mindwealth.co/macro still returns 404 (Hostinger WordPress); DNS not touched.
- **Host/cron:** the nightly runs at 18:00 UTC (13:00 ET), before the close. With the bar drop it now stores the previous close; the **dev** cron was moved to 21:30 UTC (nightly) and 21:45 UTC (emission vectors) on 2026-11-27, which gives same-day closes. **Prod cron still 18:00 / 18:15 UTC: change both prod lines at cutover** (do not run `install_aws_cron_dual.sh` for this, it rewrites everything). The nightly email on dev now arrives about 03:00 IST.
- **Restart:** dev API for the chatbot context change; the briefing and yahoo changes load on the next nightly run.
- **Smoke:** next nightly PDF/email Current column shows units for every row, VXTS percentile at most 100%, CAPE/NFCI/WALCL/CURVE show "(since YYYY)"; alert email link opens the dev Macro page.

## 2026-11-23 — [W38] SSI block in the Claude nightly report (core repo) `[PENDING]`
- Core `/home/ubuntu/MindWealth`: `send_email.py`, `constant.py`, `tests/test_regime_context.py`. Core has one checkout, so the 22:00 UTC cron uses it immediately; no chatbot-prod merge needed. It reads the dev clone's `positioning.json`.
- No DEV-ONLY revert, no systemd change. Smoke: next `trade_store/US/<date>_claude_signals_report.txt` Section A shows "SSI SCORE: … | 5Y PERCENTILE: …" and no "Not provided".
- Status: code done 2026-11-23, waits on the first cron run; commit pending the user's OK.

## 2026-11-23 — SSI: StockCharts NAAIM/AAII, NAAIM restored, macro SSI multiplier = gate value, live-regime stamp `[PENDING]`
- Git files (merge `chatbot-dev` -> `chatbot-prod`): `src/sentiment_superindex/data/stockcharts.py` (new), `src/sentiment_superindex/data/naaim_pull.py`, `src/sentiment_superindex/data/aaii_pull.py`, `src/sentiment_superindex/engine/positioning.py`, `src/macro_intelligence/output/json_writer.py`, `src/macro_intelligence/output/briefing_renderer.py`, `tests/test_ssi_stockcharts_sources.py` (new), `tests/test_ssi_contract.py`, `tests/test_ssi_known_gaps.py`. Depends on the 2026-11-05 SSI block above.
- Data: `macro_intelligence/data/ssi/naaim_exposure.csv` is tracked in git, so the NAAIM backfill (2026-08-26..2026-11-18) travels with the merge; commit it with the code. `ssi.db` is not tracked: back up prod `ssi.db`, then let the 08:00 UTC `run_ssi_daily.py` cron write the new row.
- No DEV-ONLY revert. No systemd change. Restart `mindwealth-api.service` after the pull.
- Smoke: `/api/v1/macro/sentiment/positioning` -> `layers.layer1.components.naaim_exposure.excluded_from_score` false, `inputs_meta.layer1.naaim_exposure.source` absent/as_of a Wednesday within 13 days; `/macro/ssi/summary` multiplier == Regime Grid SSI pill on `/macro`; no "expired" string in the payload.
- Status: dev done 2026-11-23; user said no prod push for now.

## 2026-11-19 — Slack task bot (`slackbot/`, systemd `mindwealth-slackbot`) `[PENDING]`
- **Git files (new, uncommitted on chatbot-dev):** `slackbot/__init__.py`, `app.py`, `cli.py`, `config.py`, `extract.py`, `prompt.md`, `rows.py`, `service.py`, `sheet.py`, `manifest.yaml`, `requirements.txt`, `slackbot/tests/test_rows.py`, `slackbot/tests/test_extract.py`, `deploy/systemd/mindwealth-slackbot.service`.
- `[PROD-ACTION]` **Runtime, not in git:** `.env` keys `SLACK_BOT_TOKEN` (xoxb), `SLACK_APP_TOKEN` (xapp, `connections:write`), `SLACKBOT_ALLOWED_USERS`; optional `SLACKBOT_MODEL`, `SLACKBOT_SHEET_TAB`. Uses existing `ANTHROPIC_API_KEY` and `~/.google-sheets-mcp/token.json`. Venv: `python3 -m venv slackbot/.venv && slackbot/.venv/bin/pip install -r slackbot/requirements.txt` in the clone that runs it.
- `[PROD-ACTION]` **systemd:** `sudo cp deploy/systemd/mindwealth-slackbot.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now mindwealth-slackbot`.
- `[DEV-ONLY]` **Unit paths point at the git clone.** At cutover: stop the dev unit, point `WorkingDirectory`/`EnvironmentFile`/`ExecStart` at `/home/ubuntu/uiv2/prod/MindWealth_UI`, build its venv, restart. Never run both: one Slack app = one Socket Mode process.
- **Sheet:** `slack tasks` tab already exists (gid 2097631878); nothing to create on prod.
- **Smoke test:** `slackbot/.venv/bin/python -m pytest -q slackbot/tests`; `python -m slackbot.cli --text "test" ` (dry run); `journalctl -u mindwealth-slackbot -n 20` shows "starting Slack task bot"; tag the bot in a test thread → ✅ reply with `[S1]` link, row coloured red (Not started).

## 2026-11-19 — Chatbot SOURCE C: entry list labelled Long/Short, not "BUY candidates" `[PENDING]`
- **Git files (uncommitted on chatbot-dev):** `chatbot/conviction_context.py`, `tests/test_conviction_context_labels.py` (new).
- **Dev-only to revert:** none.
- **[PROD-ACTION]:** none beyond merge + `prod-pull-and-restart.sh` (chatbot runs in the API process). Prod currently has the same "Ranked BUY candidates" label.
- **Smoke test:** ask the prod chatbot "sftby what is the view" → it says "#2 among … SHORT entry candidates" (or the current rank) and never "BUY candidates"; conviction shown in its own section.

## 2026-11-05 — Combo C live-state guard (`persist_state`) `[PENDING]`
- **Git files, UI repo (uncommitted on chatbot-dev):** `src/macro_intelligence/engine/combo_detector.py`, `src/macro_intelligence/engine/post_event_transition.py`, `scripts/replay_cftc_combo_fires.py`, `scripts/backfill_named_combo_fires.py`, `scripts/rebackfill_cpi_combos.py`, `scripts/backfill_macro_history.py`, `scripts/analyze_combo_g_b_cascade.py`, `tests/test_combo_c_entry_invariant.py`.
- **Prod data:** prod `combo_c_cancel` has no entry_date column yet (older schema) and prod shows only F active — no data fix needed on prod. **Dev-only to revert:** none.
- **Host:** none beyond the normal API restart. **Smoke test:** after the next prod nightly, `GET /api/v1/macro/combos/C` → INACTIVE unless WTI >+10%, CPI ≥+0.2 and WALCL <+0.8% all hold.

## 2026-11-05 — 16 Oct call tasks: Runic/SSI/signals display fixes + layer-crossing alert `[PENDING]`
- **Git files, UI repo (uncommitted on chatbot-dev):** `api/services/macro_service.py` (HY SD in bps, CONTESTED display as counts, combo `episode_check` in description), `api/services/analyst_service.py` (`layer_crossings` alert), `api/schemas/analyst.py`, `src/macro_intelligence/engine/analogs.py` (untracked; `last_fire`, `history_through`, 9M/12M), `src/macro_intelligence/engine/combo_metadata.py`, `tests/test_call_1016_followups.py` (new), `tests/test_macro_overview_issue_regressions.py`. Studies/scripts are docs only.
- **Git files, Nuxt repo `/home/ubuntu/MindwealthUI_Vue` (uncommitted on ui-dev → presentation-prod):** `server/utils/runic-mappers.ts`, `server/utils/sentiment-mapper.ts`, `utils/signals.ts`, `utils/tier-notify.ts`, `utils/runic-analog.ts`, `composables/useOverwatch.ts`, `components/runic/RunicOverviewPanel.vue`, `components/runic/RunicVariablesPanel.vue`, `components/runic/PercentileTrack.vue` (new), `components/sentiment/SentimentLayerDetail.vue`, `pages/signals.vue`, `types/api.ts`, `test/call-1016-followups.spec.ts` (new), `test/sentiment-audit-regressions.spec.ts`.
- **Dev-only to revert:** none. **Runtime:** none.
- **Host:** restart `mindwealth-api.service`; Nuxt `npm run build` + restart `mindwealth-ui.service`.
- **Smoke test:** `GET /api/v1/macro/analogs/A` → `analog_table.last_fire` 2024-11-29 and `history_through`; `GET /api/v1/analytics/analyst/alerts` contains a `layer_crossings` alert when L2 confirms; site: Macro → Analog shows one row per episode, no LIVE; Overview opens with combos; 12 Variables shows sliders; Signals 68.2% is gold; Sentiment banner says "Data quality".

## 2026-11-05 — Conviction on-demand research (agents + Tavily) `[PENDING]`
- **Git files, UI repo (uncommitted on chatbot-dev):** `src/conviction_engine/on_demand_research.py` (new), `src/conviction_engine/engine.py` (company_name, provenance `on_demand`), `api/routers/conviction.py`, `api/services/conviction_service.py`, `api/schemas/conviction.py` (`ResearchRequest`), `tests/test_conviction_on_demand_research.py` (new). Depends on the FD-votes block below.
- **Git files, Nuxt repo `/home/ubuntu/MindwealthUI_Vue` (uncommitted on ui-dev → presentation-prod):** `components/conviction/ConvictionResearchButton.vue` (new), `components/conviction/ConvictionFdVoteResearch.vue` (new), `server/api/conviction/research/[ticker].post.ts`, `server/api/conviction/research/job/[id].get.ts`, `server/api/conviction/research/estimate.get.ts` (new), `components/conviction/ConvictionBqDimGrid.vue`, `ConvictionRowDrawer.vue`, `ConvictionDepthPanel.vue`, `server/utils/mindwealth-data.ts`, `types/conviction.ts`.
- **Dev-only to revert:** none.
- **[PROD-ACTION]:** prod `.env` needs `ANTHROPIC_API_KEY` and `TAVILY_API_KEY` (check, do not copy dev values blindly); optional `CONVICTION_RESEARCH_JOB_USD` / `CONVICTION_RESEARCH_DAILY_USD` (defaults 5 / 20). Prod API must run a single worker (job threads live in-process; state is on disk, so multi-worker polling works but a restart kills a running job). `conviction_store/research_jobs/` and `research_spend.jsonl` are runtime data, not git. Restart `mindwealth-api.service`; Nuxt `npm run build` + restart `mindwealth-ui.service`.
- **Decide before prod:** who may spend (no per-user auth on the button yet).
- **Smoke test:** `GET /api/v1/conviction/research/estimate?dimensions=ceo_quality` → `typical_usd`; `POST .../tickers/AMD/research {"fields":["fcf"]}` → 202, poll `GET /research/{id}` to `done`, record has `fd_research_context.fcf.sources`. On the site: AMD card → BQ tab shows Research on not-run tiles; FD tab shows Check source under votes.

## 2026-11-05 — Conviction FD votes: SEC quarterly depth, margin in bp, buyback label `[PENDING]`
- **Git files (uncommitted on chatbot-dev):** `src/conviction_engine/sec_quarterly.py` (new), `src/conviction_engine/fundamentals_enriched.py`, `src/conviction_engine/fd_votes.py`, `tests/test_sec_quarterly.py` (new).
- **Dev-only to revert:** none.
- **[PROD-ACTION]:** none beyond merge + `prod-pull-and-restart.sh`. Optional: set `SEC_EDGAR_USER_AGENT` with a real contact (already read by `pe_history_sec`). Stored FD votes refresh on next full recalc; force with `POST /api/v1/conviction/tickers/{t}/recalculate` or the nightly run.
- **Behaviour change:** BQ `gross_margin_trend` threshold ±0.02 now means ±200bp absolute (was relative). Some names move ±1 BQ.
- **Smoke test:** `GET /api/v1/conviction/tickers/AMD?fields=full` → `fd_votes.margins.rationale` contains "bp vs prior year"; `fd_votes.fcf.rationale` starts "FCF $"; `fd_votes.buybacks.rationale` contains "repurchased".

## 2026-11-07 — Rules a-e: 3-episode floor + low-n flag (Runic combos, CFTC studies) `[PENDING]`
- **Git files (uncommitted on chatbot-dev):** `src/macro_intelligence/engine/episodes.py`, `src/macro_intelligence/engine/combo_metadata.py`, `api/services/macro_service.py` (episode-floor lines only), `src/sentiment_superindex/analysis/{cftc_netoi_rerun,cftc_runic_bde_retest}.py`, `scripts/cot_item8_rerun.py`, `docs/ssi_validation/rohit_29oct_runic/cftc/cftc_29oct_analysis.py`, study outputs under `docs/ssi_validation/`.
- **Dev-only to revert:** none.
- **Runtime:** none. Restart `mindwealth-api.service` after merge.
- **Nuxt (separate repo, not done):** show `low_n_flag` ("low n, n episodes") on combo cards.
- **Smoke test:** Runic combo `evidence` block (`macro_service._combo_evidence`, served with the macro summary) has `validated_minimum_n: 3`, `low_n_below: 8`, `low_n_flag` true for a combo with 3-7 matured episodes; no text "below the 8-episode floor".

## 2026-11-05 — SSI: daily / weekly / total scores + CBOE SKEW information-only `[PENDING]`
- **Git files (uncommitted on chatbot-dev):** `macro_intelligence/SSI_CONFIG.yaml`, `src/sentiment_superindex/engine/{superindex,layer2,positioning}.py`, `src/sentiment_superindex/db/{schema.sql,connection.py}`, `api/services/macro_service.py` (`get_ssi_summary`, `get_ssi_history` only), `scripts/export_ssi_history_csv.py`, `tests/test_ssi_split_scores.py` (new), `tests/test_ssi_{spec_alignment,layer2,contract}.py`, `tests/test_sentiment_layers_gate_votes.py`.
- **Depends on:** the 2026-09-28 "SSI sign, weights and normalized CTA RBSA" and 2026-10-13 "SSI Rohit 12 Oct" blocks below. Prod is on the 2026-08-20 code, so promote those first; this block assumes their config.
- **Dev-only to revert:** none.
- **[PROD-ACTION]:** back up prod `macro_intelligence/data/ssi/ssi.db`; the score columns are added in place on first write; then `python scripts/rebuild_ssi_history.py --start 2015-01-01` so history carries the new scores and the 5-gate Layer 2. Restart `mindwealth-api.service`.
- **Nuxt (separate repo, not done):** SKEW row label "information only" and "tail-hedging demand high/low"; optional daily/weekly score tiles.
- **Smoke test:** `GET /api/v1/macro/ssi/summary` has `ssi_daily_score`, `ssi_weekly_score`, `ssi_total_score` (= `ssi_level`); `/macro/ssi/history?days=5` rows carry them; `layer2_gate_label` reads "of 5"; SKEW vote has `info_only: true`.

## 2026-11-05 — Nightly PDF signals table headers + Fwd/Target/Stop (core repo) `[PENDING]`
- **Repo:** core `/home/ubuntu/MindWealth` (not the UI repo). File: `send_email.py` (uncommitted; shares the file with other uncommitted edits there).
- **Prod step:** commit/deploy `send_email.py` wherever the nightly cron runs it; no `chatbot-prod` merge, no restart, no env/systemd change. DEV-ONLY revert: none.
- **Smoke test:** next nightly PDF p.3 shows a header row and filled Fwd WR / Target / Stop; compare R:R with (Target−Price)/(Price−Stop).

## 2026-11-05 — Chatbot: exited trades no longer served as open + serve-time repricing + DATA AS-OF `[PENDING]`

- **Git files (uncommitted on chatbot-dev):** `chatbot/smart_data_fetcher.py`, `src/utils/mtm_pricing.py`, `chatbot/chatbot_engine.py`, `chatbot/agents/synthesis_agent.py`, `prompts/engine.py`, `tests/test_exited_entry_rows.py` (new). `smart_data_fetcher.py` / `chatbot_engine.py` also hold another session's canonical-outstanding hunks — commit together or split by hunk.
- **Dev-only to revert:** none. **Runtime artifacts:** none.
- **Host:** restart `mindwealth-api.service` after pull (system prompt is a module constant).
- **Smoke test:** ask "BDGI.TO DELTADRIFT long — profit and stop exit?" → answer says closed 2026-10-28 at 89.08, no "pipeline stale" claim; a ticker with open signals shows the latest close as Today. `[PENDING]`
- **Open-book rule and prune: REVERTED on dev 2026-11-11, do NOT ship.** Merge only the batch upsert + dedup-key fix in `chatbot/convert_signals_to_data_structure.py` and the core `/home/ubuntu/MindWealth/yahoo.py` Date header (core repo, shared by every clone). No `entry_closed_archive.csv` on prod and no prune. Prod `entry.csv` was never pruned and still holds the trades past core's 5-day window (e.g. META DELTADRIFT 2026-10-27). Smoke: converter step finishes in minutes; META question on prod serves `entry_csv` with ladder. `[PENDING]`
- **Added same day (closed-trade presentation):** `chatbot/signal_level_validator.py`, `chatbot/chatbot_engine.py`, `prompts/engine.py`, `tests/test_closed_trade_presentation.py`, `tests/test_signal_level_validator.py` also merge. Restart `mindwealth-api.service`. Smoke: BDGI.TO question → "+4.76% realized in 2 days", F-Stack 1 stop 1.49% below entry, no today-based stop distance. `[PENDING]`

## 2026-11-05 — Chatbot target % precompute (KRW/JPY/INR high-price fix) `[PENDING]`

- **Git files (uncommitted on chatbot-dev):** `chatbot/signal_level_validator.py`, `prompts/chatbot_system.txt`, `tests/test_signal_level_validator.py`.
- **Dev-only to revert:** none.
- **Runtime artifacts:** none. **Host:** restart `mindwealth-api.service` after pull (prompt file read at start).
- **Smoke test:** ask chatbot for DELTADRIFT longs incl. `005930.KS`, `000660.KS`; target % must be single-digit and match the PRECOMPUTED block. `[PENDING]`

## 2026-11-04 — Macro Runic: Rohit 29 Oct decisions (CFTC net/OI, WTI spot, A+, incident tables, similar conditions, CPI source) `[PENDING]`

- **Git files (MindWealth_UI, uncommitted on chatbot-dev):** `src/macro_intelligence/data/{fred_pull,pull_all,cftc_pull,macro_calendar}.py`, `src/macro_intelligence/engine/{combo_detector,combo_cancel_probability,analogs}.py`, `src/macro_intelligence/engine/early_warning.py` (new), `src/macro_intelligence/jobs/nightly_run.py`, `src/macro_intelligence/output/structured_brief.py`, `api/services/macro_service.py`, `api/routers/macro.py` (new `GET /macro/similar-conditions`), `macro_intelligence/CONFIG.yaml` (`early_warnings.A_PLUS`), `scripts/rebuild_cftc_netoi_pctiles.py` (new), `scripts/backfill_named_combo_fires.py` (`--only`), `tests/test_macro_29oct_rohit.py` (new). Depends on the earlier uncommitted macro_tasks blocks (analogs.py, structured_brief.py etc.).
- **Nuxt (`/home/ubuntu/MindwealthUI_Vue`, ui-dev, uncommitted):** `server/api/macro/similar-conditions.get.ts`, `utils/runic-early-warning.ts`, `test/runic-29oct-bindings.spec.ts` (new); `types/api.ts`, `server/utils/{runic-mappers,mindwealth-data}.ts`, `composables/useRunicMacro.ts`, `utils/runic-combo-display.ts`, `constants/regime-strip.ts`, `components/runic/{RunicCombosPanel,RunicOverviewPanel,RunicAnalogPanel,RunicVariablesPanel,RunicStructuredBrief,RunicTrackerPanel,MacroTierFlags}.vue`.
- **[PROD-ACTION] data, in order, after merge (back up prod runic.db first):** `python scripts/rebuild_cftc_netoi_pctiles.py --apply` → `python scripts/backfill_named_combo_fires.py --from 2007-01-05 --only G` → `python scripts/replay_cftc_combo_fires.py --db macro_intelligence/data/runic.db --apply`. Remove CPI rows 2024-01-11 and 2026-05-20 from `pending_releases` and the 2026-05-20 line from prod's untracked `macro_intelligence/data/cpi_consensus.csv` / `cpi_surprises.csv` if present.
- **Restarts:** `sudo systemctl restart mindwealth-api.service`; Nuxt prod build + restart per fetch-and-reload skill.
- **Smoke:** `/api/v1/macro/combos` has `early_warnings["A+"]` and `incident_table` on B/C/G; `/api/v1/macro/similar-conditions` available after one nightly; 12 Variables CFTC row shows "% of open interest" and "net/OI … decides · full history … (context)"; WTI source "FRED: DCOILWTICO"; CPI `source_note` lists consensus sources by period.
- No DEV-ONLY shortcuts.

## 2026-09-02 — Conviction: agentic dimension provenance, issuer adjusted EPS, dividend series rebuild (`2a804c709`) `[PENDING]`

Back-filled 2026-10-25 (this commit never had a block; gap flagged 11 Sep).

- **Git files:** `src/conviction_engine/{adjusted_eps,adjusted_eps_sources,agent_dims,capital_allocation,dividend_series,dividend_yield,engine,fundamentals_enriched,models,scoring}.py`, `api/services/conviction_service.py`, `scripts/conviction_coverage_report.py`, `scripts/dividend_cut_diff_report.py`, tests. Nuxt companion `a9b94a6` (agent provenance in the dimension grid).
- **What it brings:** agent-dimension provenance (ran / skipped / no_api_key), B1–B4 adjusted EPS with `adjusted_eps_source`, the 20% unidentified-income size cap, month-end dividend yield series with frequency history, sell ladder with `sell_reason_code`, deal-delay 4x gate, policy_reset half penalty.
- **Prod:** ships with the 2026-10-25 conviction block below (same files, later state). Prod data changes only after the ops recalculation listed there.
- **No env keys, no DEV-ONLY reverts.** Smoke test: a prod record after recalc carries `agent_dim_provenance` and `adjusted_eps_source`.

## 2026-10-25 — Conviction Engine: Rohit 21/24 Sep decisions, dividend specials, P/E tiers, any-ticker lookup (dev) `[PENDING]`

Uncommitted on dev as of 2026-10-25.

- **Git files:** `config/conviction_business_type_overrides.json` (new), `src/conviction_engine/{models,scoring,engine,fundamentals,fundamentals_enriched,dividend_series,capital_allocation,pe_history_core,agent_dims}.py`, `api/services/conviction_service.py`, `api/routers/conviction.py`, `scripts/{dividend_cut_diff_report,conviction_store_diff,conviction_universe_export,conviction_agent_pilot}.py`, tests (`test_conviction_business_type_overrides.py`, `test_conviction_pe_history_tiers.py`, `test_conviction_dividend_specials.py`, `test_conviction_agent_request.py`, `test_api_conviction_lookup.py`, `test_conviction_engine.py`), `reports/conviction_recalc_2026-10-25/`.
- **Depends on:** the earlier conviction blocks (27 Aug adjusted EPS, 2 Sep `2a804c709`, 17/19/22 Sep audit API) — prod is still on the 20 Aug merge, so promote together.
- **Prod actions (human/ops — agents may not write prod data):**
  1. Merge `chatbot-dev` → `chatbot-prod`; `bash scripts/prod-pull-and-restart.sh`.
  2. Snapshot prod `conviction_store/*.json`, move `conviction_store/pe_history_cache/*_sec.json` aside, then `python scripts/update_conviction_fundamentals.py --mode full --include-existing-records --pe-history-report`.
  3. `python scripts/conviction_store_diff.py --before <snapshot> --after conviction_store --out-dir reports/conviction_recalc_prod_<date>` and send the list to Rohit (his G3 ask) before relying on prod numbers.
- **Core repo (`/home/ubuntu/MindWealth`, ships separately):** `send_email.py` `_load_conviction_lookup` now maps `market_cap`, `pe_ratio`, `fundamental_anomaly_flag`, `fundamental_anomaly_reasons` (CE-10). Additive; the same file also carries ~800 lines of unrelated uncommitted work — commit only these lines, or coordinate.
- **Overlay CSV columns added (CE-10):** `market_cap`, `pe_ttm`, `pe_ttm_adjusted`, `adjusted_eps_basis`, `one_off_pct_of_ni`, `one_off_review_needed`, `pe_history_confidence`, `fundamental_anomaly_flag`, `fundamental_anomaly_reasons`. First nightly after deploy fills them.
- **Added 2026-10-26:** `src/conviction_engine/segments.py`, `src/conviction_engine/ceo_tenure.py` (SEC 10-K segment mix, DEF 14A CEO start dates). The prod full recalc will call SEC (≈3 requests per US equity, rate-limited, cached in `conviction_store/pe_history_cache/`); set `SEC_EDGAR_USER_AGENT` on prod if not already. CEO quality starts scoring TSR for names with a dated CEO change — expect BQ moves of −1/+2 on ~10 US names (see `reports/conviction_recalc_2026-10-25/ce24_ce06_us_pass/`).
- **Nuxt (2026-10-26, uncommitted on `ui-dev`):** conviction-page changes listed in `docs/instruction_docs/conviction_engine_issues/parth_conviction_ui_handoff_2026-10-25.md` (Update section); Parth to review, commit and build for 8512.
- **Do NOT** set `apply_dividend_cut_penalty` or `CONVICTION_RUN_AGENT_DIMS=1` on prod until Rohit approves the dividend diff / agent pilot result.
- **No DEV-ONLY reverts.** No new env keys (optional `CONVICTION_AGENT_MODEL`, `CONVICTION_AGENT_EFFORT`).
- **Nuxt (Parth):** COVERAGE INCOMPLETE chip for `telco`/`regulated_utility`/`holding_company`, provisional P/E label from `pe_history_confidence`, `business_type_label`, lookup input calling `GET /api/v1/conviction/lookup/{ticker}`.
- **Smoke tests:** `GET /api/v1/conviction/lookup/SBUX` → `business_type_label` "mature/transitioning compounder"; `/lookup/CNU.NZ` → `if_buy_signal.verdict` "COVERAGE INCOMPLETE"; `/conviction/audit` → `policies.short_history_pe_policy` = `tiered_20y_full_10y_provisional_under_10y_neutral`; prod PYPL no longer shows `last_full_recalc=None`.

## 2026-10-24 — Macro Runic `macro_tasks` not-started rows (dev) `[PENDING]`

Uncommitted on dev as of 2026-10-24. One bullet group per sheet row; all prod-pending.

### Row 4.4 HY units + SD leg
- Git files: `src/macro_intelligence/engine/percentiles.py`, `src/macro_intelligence/data/pull_all.py`, `src/macro_intelligence/jobs/nightly_run.py`, `api/services/macro_service.py`, `macro_intelligence/CONFIG.yaml` (HY `sd_3y`), `tests/test_macro_percentiles.py`.
- Prod: restart `mindwealth-api.service`; HY tier/SD fields appear after next nightly. Stored HY tiers are not rewritten.

### Row 4.10 CURVE
- Git files: `src/macro_intelligence/data/fred_pull.py`, `src/macro_intelligence/engine/percentiles.py`, `src/macro_intelligence/jobs/nightly_run.py`, `src/macro_intelligence/claude/nightly_briefing.py`, `tests/test_curve_steepen.py`.
- Prod: restart `mindwealth-api.service`; effect from next nightly. Historical regime labels not rewritten.

### Row 5c.2 tier basis label
- Git files: `src/macro_intelligence/engine/percentiles.py`, `src/macro_intelligence/jobs/nightly_run.py`, `src/macro_intelligence/claude/nightly_briefing.py`, `src/macro_intelligence/output/briefing_renderer.py`, `api/services/macro_service.py`, `tests/test_briefing_renderer.py`.
- Frontend (Nuxt, done on dev 2026-10-24, uncommitted on ui-dev): `types/api.ts`, `server/utils/runic-mappers.ts`, `components/runic/RunicVariablesPanel.vue`, `test/runic-15oct-bindings.spec.ts` — merge ui-dev to presentation-prod, `npm ci && npm run build`, restart `mindwealth-ui` (confirm with user first).
- Prod: restart `mindwealth-api.service`; effect from next nightly.

### Row 4.12 CAPE tile
- No backend files. Frontend `assets/css/main.css` change by Parth, then dev->prod Nuxt build; see the Parth doc.
- Done on dev 2026-10-24 (uncommitted on ui-dev): `assets/css/main.css` `pu-glow` pulse for `.heat-ext`. Promote with the Nuxt files above.

### Row 5e flip conditions + Combo F
- Git files: `src/macro_intelligence/engine/combo_legs.py`, `src/macro_intelligence/engine/combo_detector.py`, `src/macro_intelligence/jobs/nightly_run.py`, `src/macro_intelligence/claude/nightly_briefing.py`, `macro_intelligence/CONFIG.yaml` (briefing.combo_direction.A), `scripts/combo_f_reclaim_rule_compare.py`, `tests/test_flip_conditions.py`, `tests/test_combo_legs.py`.
- Prod: restart API; F entry rule changes live behaviour at the next F reclaim. Stored F history unchanged.

### Row 3a.4 Combo A split
- Git files: `src/macro_intelligence/engine/combo_a_split.py`, `src/macro_intelligence/engine/combo_metadata.py`, `api/services/macro_service.py`, `src/macro_intelligence/jobs/nightly_run.py`, `macro_intelligence/CONFIG.yaml`, `scripts/combo_a_brave_fearful_split.py`, `src/macro_intelligence/engine/combo_detector.py`.
- Runtime: `macro_intelligence/data/combo_a_split.json` is generated (run the script once on prod or wait for nightly); verify it is not git-ignored before relying on it.
- Prod: restart `mindwealth-api.service`.

### Row 2c.2 C cancel probability
- Git files: `src/macro_intelligence/engine/combo_cancel_probability.py`, `src/macro_intelligence/jobs/nightly_run.py`, `api/services/macro_service.py`, `tests/test_combo_cancel_probability.py`.
- Prod: restart `mindwealth-api.service`; prod runic.db still has the fabricated CPI rows (see 15 Oct block) so clean them first or the conditional would count them.

### Row 1e B/D/E CFTC re-test
- Analysis only; zero prod impact (new module + report docs).
- Docs: `docs/ssi_validation/rohit_15oct_runic/bde_cftc_retest.md`.

### Row 2f three-leg replay
- No files changed; zero prod impact.

### Row 7a.1 MR-001..MR-080 status
- Docs only; zero prod impact.

### Row 1g.2 Runic stored CFTC history back-fill
- Runtime step (not git): run `scripts/backfill_runic_cftc_2006.py --apply` against the prod `runic.db` after the CFTC restatement and `rebuild_cftc_stored_history.py` are on prod; back up first.
- Git files: `scripts/backfill_runic_cftc_2006.py`, `api/services/macro_service.py`, `src/macro_intelligence/jobs/nightly_run.py`, `macro_intelligence/CONFIG.yaml`.

### Row 1g.4 one sample start + warm-up
- Git files: `docs/ssi_validation/SAMPLE_START.md`, `src/sentiment_superindex/analysis/cftc_netoi_rerun.py`, `macro_intelligence/CONFIG.yaml`, `src/macro_intelligence/jobs/nightly_run.py`, `api/services/macro_service.py`, `tests/test_cftc_unit_basis.py`.

### Row 1a CFTC restated / same pull
- No new files. Prod order: merge, re-export CSV, rebuild stored history, back-fill 2006-2010, restart API.

### Row 7a.1 MR status re-verified, mail drafted
- Docs only; zero prod impact.

### Row 2b Recently Resolved + C monitor
- Git: files above (backend + Nuxt). Prod: restart API, rebuild Nuxt; recently_resolved follows the next nightly snapshot.

### Row 2d CPI/PPI data-leg pairing
- Git: `src/macro_intelligence/engine/combo_c_cancel.py`, `tests/test_combo_c_cancel.py`. Prod: clean CPI rows first (15 Oct block).

### Rows 3a.1/3a.2/3a.3 episode rule + PROVISIONAL
- Git: files above. Prod: B card and dominance change as described; restart API.

### Row 5e F history + MR-052
- Prod data: run `replace_combo_f_history_reclaim.py --apply` after the CFTC rebuild and back-fill (back up first).

### Row 5f Combo G
- Git: files above. Prod: restart API.

### Rows 5d + 5g.1 analogs and five-part brief
- Git: files above (backend + Nuxt). Prod: restart API + rebuild Nuxt; brief appears after the first nightly.

### Row 7b daily export
- Git: files above. Prod: only if the email moves to the prod cron (see merge checklist).

### Rows 4.5, 7a.2, 7c, 2f (prepared, not executed)
- Docs only; zero prod impact.

### Row 7a.2 MR rows into v2_TODOs
- Sheet only; zero prod impact.


## 2026-10-15 — Macro Runic 14 Oct mail: engine, API and CPI data fixes `[PENDING]`

Uncommitted on dev as of 2026-10-15.

### Git files to promote (MindWealth_UI, chatbot-dev → chatbot-prod)
- `api/services/macro_service.py` (CFTC schedule note, data/signal status, variable display fields, `runic_stamp`, base-rate block, C/F text removals, F week cap + MTM), `api/services/reports_service.py` (`load_runic_nightly` uses the enriched loader)
- `src/macro_intelligence/data/source_freshness.py` (`cot_release_schedule`), `src/macro_intelligence/jobs/nightly_run.py` (schedule note, F MTM, no Combo C fallback, `spx_forward_source`, `combo_leg_table`, base rates)
- `src/macro_intelligence/engine/combo_detector.py` (C WALCL flat-or-shrinking), `src/macro_intelligence/engine/combo_legs.py` (new), `src/macro_intelligence/engine/hit_rates.py` (base-rate helpers)
- `src/macro_intelligence/claude/nightly_briefing.py` (leg table, base rates, no-combo line, guide fixes)
- `src/macro_intelligence/data/bls_pull.py`, `src/macro_intelligence/data/investing_cpi_consensus.py` (no fabricated CPI rows, no consensus pre-fill)
- `scripts/runic_cftc_decile_report.py` (new); tests `test_cot_release_schedule.py`, `test_combo_legs.py`, `test_cpi_actual_attach.py`, `test_spx_base_rate.py` (new), `test_combo_c_fire.py`, `test_macro_overview_issue_regressions.py`
- Docs: `docs/MACRO_INTELLIGENCE_MASTER.md`, `docs/ssi_validation/SAMPLE_START.md`, `docs/ssi_validation/00_methodology.md`, `docs/ssi_validation/rohit_15oct_runic/`

### Runtime steps on prod (not in git) `[PROD-ACTION]`
- Clean prod `macro_intelligence/data/runic.db` CPI rows the same way, **after a backup**: delete `pending_releases` CPI rows with source `BLS+investing_consensus` or `FRED_PROXY`; null `actual`/`surprise_pp` on CPI rows dated after today; set 2026-09-11 consensus to 0.4. Review the 2026-05-20 `csv` and 2024-01-11 rows with the user first.
- Restart `mindwealth-api.service`; the nightly-only fields appear after the next 18:00 UTC run.

### Frontend (`/home/ubuntu/MindwealthUI_Vue` ui-dev → `/home/ubuntu/MindwealthUI_Vue_prod`) — done on dev 2026-10-15
- Modified: `server/utils/runic-mappers.ts`, `types/api.ts`, `utils/macro-variables.ts`, `utils/runic-combo-display.ts`, `constants/regime-strip.ts`, `components/AppTopbar.vue`, `components/runic/RunicVariablesPanel.vue`, `RunicBriefPanel.vue`, `RunicTrackerPanel.vue`, `RunicCombosPanel.vue`, `RunicOverviewPanel.vue`; new `test/runic-15oct-bindings.spec.ts`.
- Binds: 12 Variables display fields; CFTC data/signal labels (top strip + brief); `runic_stamp` in topbar on macro tab; F EXPIRED badge + final move; base rate + edge on combo cards and overview; overview KPI cards (NONE / C leg facts / F EXPIRED).
- Promote together with the backend block above (the mappers read the new API fields). Prod build: `npm run build` in the prod tree, restart `mindwealth-ui`.
- Dev-only, do not promote: test account `claude-dev-check@dev.mindwealth.co` in dev `config/users.json`.

### Smoke tests
- `GET /api/v1/macro/data/freshness` CFTC note reads "positions as of Tue …, released Fri …, next release Fri …".
- `GET /api/v1/macro/combo-c/cancel` → `if_cancelled` null; `GET /api/v1/macro/combo-f/window` → `weeks_elapsed` 26, `cancel_condition` null.
- After a nightly: `runic_output.json` has `combo_leg_table` (7 rows), `base_rates`, `combo_f_mtm_pct`; `spx_3m_hit_rate` null when no combo is active.
- `SELECT source, COUNT(*) FROM pending_releases WHERE release_type='CPI' GROUP BY source` has no `BLS+investing_consensus` rows after a nightly.

## 2026-10-15 — Rohit WhatsApp 15 Oct: web Nightly Brief formatting, RARE/EXTREME flags, tier alerts `[PENDING]`

Uncommitted on dev (both repos) as of 2026-10-15.

### Git files to promote (MindWealth_UI, chatbot-dev → chatbot-prod)
- `api/services/analyst_service.py` (new `tier_flags` macro alert), `api/schemas/analyst.py` (`tier_flags` literal — required or `/analytics/analyst/alerts` returns 500)
- `chatbot/macro_context.py` (all RARE/EXTREME variables in SOURCE D)
- `src/macro_intelligence/claude/nightly_briefing.py` (VXTS contango/backwardation wording rule)
- `src/macro_intelligence/output/tier_alerts.py` (new), `scripts/run_macro_nightly.py` (`--tier-alerts`)
- `tests/test_macro_tier_flags.py` (new), `.gitignore` (`tier_alert_state.json`)

### Frontend (`/home/ubuntu/MindwealthUI_Vue`, ui-dev → prod tree `/home/ubuntu/MindwealthUI_Vue_prod`)
- New: `utils/nightly-brief-format.ts`, `utils/macro-tier-flags.ts`, `utils/tier-notify.ts`, `components/runic/NightlyBriefNarrative.vue`, `components/runic/MacroTierFlags.vue`, `test/nightly-brief-format.spec.ts`, `test/tier-notify.spec.ts`, `test/fixtures-nightly-narrative-20261014.json`
- Modified: `components/runic/RunicBriefPanel.vue`, `components/runic/RunicOverviewPanel.vue`, `components/analyst/AnalystMacroAlertCard.vue`, `composables/useOverwatch.ts`, `types/api.ts`, `assets/css/main.css`
- Promote together with the backend (the frontend reads `tier_flags` from the alert payload).

### Runtime steps on prod (not in git) `[PROD-ACTION]`
- Optional `.env`: `MACRO_TIER_ALERT_RECIPIENTS=<comma list>` (defaults to the macro report recipients file).
- Cron: 2026-10-15 user approved `--email --tier-alerts` on the **dev** nightly line (the dev clone is the single sender for now). At prod cutover, **move** both flags to the prod line and remove them from dev, never both. Prod needs its own `MACRO_EMAIL_RECIPIENTS` in `.env`. Its first run emails every current RARE/EXTREME flag once (no state file yet); to avoid that, copy dev's `tier_alert_state.json`.
- Restart `mindwealth-api.service`; rebuild + restart `mindwealth-ui.service` (confirm with user).

### Smoke tests `[PENDING]`
- `GET /api/v1/analytics/analyst/alerts?channel=macro` → contains `type: tier_flags` with `tier_flags[]` (no 500).
- Macro > Overview: "RARE / EXTREME readings" strip under the regime pills; "Enable desktop alerts" button.
- Macro > Nightly Brief: narrative shows five titled sections, one line per combo with a status badge, RARE/EXTREME badges.
- AI Analyst → Macro tab: the narrative is formatted the same way, and the RARE/EXTREME card is present.
- `python scripts/run_macro_nightly.py --no-claude --tier-alerts` with `MINDWEALTH_SKIP_EMAIL=1` → `--- tier alerts ---` status `skipped`/`no_change`.

### Status: `[PENDING]` dev verified 2026-10-15 (API :8507 + UI :8514 rebuilt); nothing committed; prod not started.

## 2026-10-13 — SSI Rohit 12 Oct: RM directional, missed-release staleness, capped redistribution, per-leg multiplier `[PENDING]`

Depends on the `2026-10-03 — SSI sign, weights and normalized CTA RBSA` block (promote together, same files).

### Git files to promote (MindWealth_UI, chatbot-dev → chatbot-prod)
- `macro_intelligence/SSI_CONFIG.yaml` (weekly cap 13, penalties 1.0, `release_period_days`, `redistribution:`)
- `src/sentiment_superindex/config.py`, `src/sentiment_superindex/data/staleness.py`, `scraper_utils.py`, `yahoo_inputs.py`, `gross_net_flag.py`
- `src/sentiment_superindex/engine/superindex.py`, `src/sentiment_superindex/engine/positioning.py`
- `src/sentiment_superindex/analysis/hyg_lqd_study.py`, `gross_net_divergence.py`
- tests: `test_ssi_staleness.py`, `test_ssi_superindex.py`, `test_ssi_contract.py`, `test_positioning_cftc_meta.py`, `test_ssi_leg_size_mult.py` (new)
- docs/scripts (no runtime effect): `docs/ssi_validation/{08,14,SAMPLE_START}.md`, `docs/ssi_validation/rohit_12oct/`, `scripts/ssi_redistribution_cap_sweep.py`, `scripts/ssi_rohit12oct_*.py`

### Frontend (`/home/ubuntu/MindwealthUI_Vue`, ui-dev → presentation-prod)
- `server/utils/sentiment-mapper.ts`, `components/sentiment/SentimentLayerDetail.vue`, `types/api.ts`, `test/sentiment-mapper.spec.ts`

### Runtime steps on prod (not in git)
- Back up prod `macro_intelligence/data/ssi/ssi.db`, then `scripts/rebuild_ssi_history.py` and `scripts/run_ssi_daily.py` (history must be recomputed — Rohit item 16).
- Prod CFTC CSV is still the pre-restatement series: run `scripts/export_cftc_restated_series.py` (needs the 2026-10-03 block's restatement code) before rebuilding.
- Restart `mindwealth-api.service`; rebuild + restart `mindwealth-ui.service` (confirm with user).

### Smoke tests `[PENDING]`
- `GET /api/v1/macro/sentiment/positioning`: `layers.layer3.signal_coverage.effective_weights.rbsa_cta == 0.15`; `cftc_rm_net.norm < 0` when `z_raw > 0`; `staleness_policy.redistribution.cap_multiple == 1.5`; `signals.size_mult_basis` present.
- Sentiment page: RM row reads negative signed value with raw z; Put/Call row shows 5-year mean/SD; Layer 1 header shows layer share; Layer 4 multiplier row text; gross/net card "4-week change".

### Status: `[PENDING]` dev verified 2026-10-13; prod not started (GitHub token invalid, needs approval).

## 2026-10-07 — R:R flag-only tiering and shortlist payload tiers `[PENDING]`

### Dev state

- [x] MindWealth core: `compute_signal_tier()` no longer consumes `rr_static`; the live Claude prompt treats low/missing `rr_dynamic` as a review flag and never as a Tier-A exclusion or downgrade. `rr_original`, `rr_dynamic` and the deprecated `rr_static` compatibility field remain available.
- [x] MindWealth API: fallback tier computation uses composite, remaining window, alpha and forward WR only. Canonical API docs describe R:R as informational.
- [x] MindwealthUI_Vue: existing commit `9235f1c` renders the payload tier rather than hardcoding every shortlist row to `tA`.
- [x] Dev API `:8507` and Nuxt `:8514` rebuilt/restarted. Live smoke: API 1.18.1 health `ok`; shortlist `110` rows with `tA=12`, `best=22`, `tierc=22`, `exit=54`; AMZN/WPM retain Tier A at `rr_dynamic=0.76/0.70`; UI HTTP 200; no warning-level service logs.

### Files to promote

| Repository | Paths / commit | Notes |
|---|---|---|
| MindWealth core | local commit `a591f1c91` | Core cron working tree is already using this on dev/runtime; upstream push is outside the allowlisted dev workflow. |
| MindWealth_UI | `api/services/signal_enrichment_service.py`, `tests/test_api_signals_surface.py`, canonical signals API docs | Behavior change only; response field shapes remain additive/unchanged. |
| MindwealthUI_Vue | commit `9235f1c` | Preserve payload tier aliases and the mixed-distribution regression fixture. |

### Verification and production smoke `[PENDING]`

- Core: 108/108 maintained tests passed. API focused: 40 passed, 1 data-dependent skip. Vue: 121 passed, 1 documented TODO; `npm run build` passed.
- Broad API: 1,073 passed; three unrelated SSI-history results remain red in the shared dirty dev tree. Vue typecheck also has pre-existing unrelated shared-tree errors; neither set touches the tier path.
- [ ] After promotion, confirm at least one row from each available tier renders the matching pill and exit rows remain exits.
- [ ] Confirm a Tier-A row with `rr_dynamic < 1.0` keeps Tier A while displaying the review warning.
- [ ] Confirm shortlist membership count is unchanged and no browser-side composite threshold determines tier.
- [ ] Confirm production API and Nuxt continue to use production data/config; do not copy dev runtime databases or `.env` files.

**Dev-only configuration:** none introduced. **Production is untouched.**

**Repository sync:** Vue commit `9235f1c` is already on remote `ui-dev`; API docs commit `bff2539` is pushed. Core commit `a591f1c91` is local/live but deliberately not pushed to protected `ahiliitb` upstream. Backend commits `394a63ce8` and `c00de197f` are committed locally and live on `:8507`, but remote push is pending refreshed `divsum127/MindWealth_UI` write credentials (both stored PATs were rejected; available SSH access is read-only for that repo). **Update 2026-10-25:** `git push --dry-run origin chatbot-dev` now authenticates for `divsum127/MindWealth_UI` (would push `b8569b024..c00de197f`), so backend pushes are unblocked. The Vue `ui-dev` PAT notes below were not re-tested.

## 2026-10-08 — Macro nightly PDF email delivery `[DEV-ONLY — AWAITING APPROVAL]`

### Dev files staged

- [x] `src/macro_intelligence/output/email_delivery.py`: multipart HTML + validated PDF attachment, environment/file credential loading, Gmail SSL/TLS transport.
- [x] `scripts/run_macro_nightly.py`: opt-in `--email` delivery after successful persisted generation.
- [x] `src/macro_intelligence/claude/nightly_briefing.py`: completion marker and bounded retry; never publish a token-truncated narrative.
- [x] `.env.example`, `macro_intelligence/README_MAINTENANCE.md`, `tests/test_macro_email_delivery.py`.
- [x] One-recipient approval send to Divyanshu completed over SMTP SSL with the 7 October four-page PDF.

### Approval and dev activation boundary

- [x] Divyanshu approved switching on (2026-10-15).
- [x] 2026-10-15: user approved. `--email` added to the **dev** 18:00 nightly cron only. NOTE: host TZ is UTC, so it runs at 18:00 UTC (14:00 ET). Recipients come from dev `.env` `MACRO_EMAIL_RECIPIENTS` (Rohit, mindwealth0011, Divyanshu), not `receiver.txt`.
- [ ] Run the first scheduled dev delivery smoke check (Fri 2026-10-16 18:00 UTC): one message only, correct report date, PDF opens, final Section 5 sentence and dashboard present.
- [x] Checked-in cron installers and the live host crontab remain unchanged during the approval test; no full-recipient mail was sent.

### Production later (explicitly deferred)

- [ ] Merge the listed source/tests/docs from `chatbot-dev` to `chatbot-prod` only after dev approval and a clean scheduled smoke check.
- [ ] Decide whether prod replaces dev as the single email authority before adding `--email`; never enable both schedules at once.
- [ ] Confirm the production runtime can read the sender/recipient files or configure `MACRO_EMAIL_SENDER`, `MACRO_EMAIL_PASSWORD`, and `MACRO_EMAIL_RECIPIENTS` outside git.
- [ ] Production smoke: generate current HTML/PDF, validate the PDF, send one message, and confirm no duplicate from dev.

### Status: `[DEV-ONLY — AWAITING APPROVAL]` Code and direct test delivery are complete in dev; all-recipient scheduling and every production action are intentionally pending.

## 2026-10-08 — Nightly PDF human-readable appendix `[DONE — CORE RUNTIME]`

### MindWealth core runtime

- [x] `/home/ubuntu/MindWealth/send_email.py`: add structured Section B–D extraction and PDF-only appendix pagination for detailed Tier A theses/action steps, the Tier A summary table, non-Tier-A watchlist and Tier C review.
- [x] `/home/ubuntu/MindWealth/send_email.py`: keep the HTML email on the concise eight-page path with `include_appendix=False`; render the attached PDF with `include_appendix=True`.
- [x] `/home/ubuntu/MindWealth/tests/test_claude_report_pdf.py`: cover appendix completeness, dynamic numbering, machine-payload exclusion and concise email/PDF separation.
- [x] No UI/API source, database, cache, environment variable, systemd unit, Nuxt build or protected production-checkout change is required. The installed nightly cron executes the MindWealth core working tree directly.

### Verification and smoke check

- [x] Focused PDF suite passed 7/7; maintained core suite passed 107/107.
- [x] Real 2026-10-06 data rendered a 29-page full PDF containing 11 Tier A action narratives, 15 non-Tier-A exclusion explanations and the Tier C summary, with no machine JSON/schema/glossary.
- [x] Separate email-body render remained eight pages; representative appendix and index pages were visually inspected without clipping.
- [ ] Confirm the next scheduled recipient attachment opens with the appendix ranges shown on the index and reaches the final Tier C page. This is an operational delivery check only.

### Status: `[DONE — CORE RUNTIME]` No merge or service restart is needed; the next nightly run uses the updated core source. The scheduled-delivery smoke check remains pending.

## 2026-10-07 — Nightly Claude report PDF attachment `[DONE — CORE RUNTIME]`

### MindWealth core runtime

- [x] `/home/ubuntu/MindWealth/send_email.py`: render a fixed-layout institutional brief with dynamic index, overview KPIs, executive/regime dashboard, one-page ranked shortlist, three-per-page signal profiles, deterministic risk register, methodology/disclaimer, branding and page numbers; exclude machine JSON/routing data and the raw ~90-column export.
- [x] `/home/ubuntu/MindWealth/util.py`: add backward-compatible generic MIME file attachments.
- [x] `/home/ubuntu/MindWealth/tests/test_claude_report_pdf.py`: cover Markdown/routing cleanup, real Chrome PDF generation and decoded MIME attachment bytes.
- [x] No MindWealth UI/API source, database, cache, environment variable, systemd unit or Nuxt build is required.
- [x] No protected production checkout was edited. The installed cron runs `/home/ubuntu/MindWealth/emailscript.sh`, which executes this core working tree directly.

### Runtime prerequisites and smoke check

- [x] `/usr/bin/google-chrome` is installed and produced a valid PDF from the real 2026-10-06 report.
- [x] `scripts/verify_email_cron.sh` confirms `0 22 * * * ... emailscript.sh` is installed (18:00 US Eastern during daylight time).
- [x] Focused tests passed 10/10; maintained core suite passed 106/106. The 6 October fixture renders eight A4-landscape pages, 285,175 bytes, all 11 authoritative shortlist symbols, valid title metadata, no machine JSON/raw schema, and no clipped table/profile content.
- [ ] After the next US trading-day run, confirm the recipient received `YYYY-MM-DD_claude_signals_report.pdf`, open it, and verify the first page plus the last ranked signal. This is a delivery smoke check, not a code promotion step.

### Status: `[DONE — CORE RUNTIME]` Source and scheduler are active in the cron-executed core tree. SMTP/PDF attachment delivery was confirmed through two user-requested test messages; the final eight-page redesign still needs its first scheduled-delivery smoke check.

## 2026-10-03 — SSI sign, weights and normalized CTA RBSA `[PENDING]`

### Git changes to promote together

**MindWealth_UI, `chatbot-dev` to `chatbot-prod`:**

- `macro_intelligence/SSI_CONFIG.yaml`, `requirements.txt`
- `src/sentiment_superindex/config.py`
- `src/sentiment_superindex/data/{cftc_ssi,pull_all,yahoo_inputs}.py`
- `src/sentiment_superindex/db/connection.py`
- `src/sentiment_superindex/engine/{layer2,positioning,superindex}.py`
- `api/main.py`, `api/routers/macro.py`, `api/services/macro_service.py`
- SSI regression tests, memory/master docs and `docs/ssi_validation/rbsa_cta_last_12m_2026-10-02.csv`
- canonical API docs submodule changes for API 1.18.1

**MindwealthUI_Vue, `ui-dev` to the production UI branch:**

- `server/utils/sentiment-mapper.ts`
- `test/sentiment-mapper.spec.ts`

### Production actions and smoke checks

- [ ] Install the updated Python requirements so `scikit-learn` is available.
- [ ] Run the SSI daily job once to create/update the `GC=F`, `CL=F`, and `TLT` Yahoo caches.
- [ ] Back up production `ssi.db`, then rebuild all history from 2015-01-01. This is retroactive: old SSI levels, percentiles, Layer 2 tallies and Layer 3 values change.
- [ ] Build/restart production API and Nuxt only after both code repos and API docs are promoted together.
- [ ] Verify 2026-09-28 shows 3 long / 2 short, exact nominal weights, normalized RBSA label/method, and separate effective weight.
- [ ] Verify fresh-Friday Layer 3 uses 15% RBSA effective weight and stale CFTC dates explain any renormalization.
- [ ] Run stored-history contract, API health/layers/history curls, Nuxt mapper suite/build and prod isolation smoke.

### Boundary and known caveats

- Dev is fixed and live on 8507/8514; production is untouched.
- Do not copy the dev database or Yahoo cache blindly to prod. Rebuild against the promoted production code after backup.
- The NAAIM public feed remains a separate known Layer 1 gap. Yahoo continuous futures have no source-specified roll adjustment.
- No scoped task commit exists yet because the shared dev trees contain overlapping unrelated changes. Separate/stage carefully before promotion.

## 2026-09-25 — Signals audit fixes and regression suite `[PENDING]`

### Frontend files to promote

**MindwealthUI_Vue, `ui-dev` to the production UI branch:**

- `pages/signals.vue`
- `composables/useApi.ts`
- `server/utils/signal-parsers.ts`
- `utils/{signal-detail,signal-filters,signals}.ts`
- `test/signals-audit-regressions.spec.ts`

### Behaviour and deployment boundary

- New Exits uses the existing authenticated model exit endpoint and renders its own view; no backend
  route, runtime data or portfolio state change is included.
- Rich shortlist rows map their real performance/date fields; missing performance displays as
  unavailable rather than 0%.
- Inactive Signals report resources are lazy-loaded on first selection and active-only refresh is
  preserved. Global terminal-layout preload remains a separate open issue (MW-036).
- MW-009 is intentionally not implemented. Before production or a later dev fix, Rohit must define
  the canonical Signals/Conviction feed, as-of precedence and composite deduplication key.

### Production smoke checklist

- [ ] `npm test` → 76 passing + the documented MW-009 TODO or better; `npm run build` passes.
- [ ] New Exits count/as-of/first rows match `/api/v1/signals/exits?book_id=model`; Outstanding rows
      do not remain visible.
- [ ] Claude Shortlisted source and UI agree for BT WR, FWD WR and signal date; missing metrics show
      an unavailable dash, never 0%.
- [ ] Cold Outstanding load omits inactive `/new`, `/shortlist`, `/all`, breadth, horizontal and
      performance requests; each appears only after its view is selected.
- [ ] Repeat desktop and 390x844 checks; require no body overflow or new console errors.
- [ ] Keep production Nuxt pointed at API 8506 and do not modify backend/runtime/prod data.

### Status: `[PENDING]` — dev fixed and live at frontend commit `543ab3a`; MW-009 awaits Rohit's contract and remote push awaits a valid PAT

## 2026-09-25 — Dashboard audit fixes and regression suite `[PENDING]`

### Frontend files to promote

**MindwealthUI_Vue, `ui-dev` to the production UI branch:**

- `app.vue`, `nuxt.config.ts`
- `assets/css/{main,mobile}.css`
- `components/{AppTopbar,ImagePopup}.vue`
- `components/mobile/MobileTerminalLayout.vue`
- `components/portfolio/PortfolioOverviewView.vue`
- `constants/{page-meta,regime-strip}.ts`
- `pages/{dashboard,index,macro}.vue`
- `composables/useLandingStats.ts`
- `server/api/landing-stats.get.ts`
- `server/utils/{mindwealth-data,mock-data,unavailable-data}.ts`
- `types/api.ts`, `utils/performance-aggregates.ts`
- `test/dashboard-audit-regressions.spec.ts`
- `docs/{DASHBOARD_BACKEND_REQUIREMENTS,URGENT_ITEMS_BACKEND_VS_FRONTEND}.md`, `hardcoded-stuff.md`

### Deployment boundary

- Dev UI `:8514` is rebuilt/restarted and verified; production UI/service remains untouched.
- No backend merge, environment variable, runtime-data migration or systemd definition change is
  required. Promote the frontend commit as one unit so contracts and display changes stay aligned.
- MW-035 changes an investor-facing methodology presentation. Before production, Rohit must choose
  simple approved-gate mean (currently 71.82%) or trade-weighted mean (73.95% over 4,208 trades).
  Both are visible on dev; if weighting changes, update the label/test and preserve count/as-of date.

### Production smoke checklist

- [ ] `npm test` → 73/73 or better; `npm run build` passes.
- [ ] Authenticated `/dashboard`: VIX and valuation regimes are independently correct; chart title
      says “Forward Win Rate by Function”; KPI reconciles to the dated gate payload.
- [ ] Desktop 1440x900 and mobile 390x844: one main/H1, unique title, `lang=en`, no visible control
      below 24px, chart/regime/macro scrollers keyboard-focus and scroll.
- [ ] All seven terminal routes retain exactly one main/H1 after Portfolio's nested main removal.
- [ ] Restart production Nuxt only after the production build; do not change API 8506.

### Status: `[PENDING]` — dev fixed, green and live-retested at frontend commit `06399d3`; awaiting MW-035 methodology sign-off, a valid GitHub PAT to push the local commits, and production promotion

## 2026-09-22 — Conviction audit semantics and provenance, API 1.17.0 `[PENDING]`

### Git files to merge

**MindWealth_UI, `chatbot-dev` to `chatbot-prod`:**

- `api/main.py`
- `api/services/conviction_service.py`
- `src/conviction_engine/{agent_dims,capital_allocation,data_coverage,engine,fundamentals_enriched}.py`
- `tests/test_api_conviction.py`
- `tests/test_conviction_engine_v2_fixes.py`
- `docs/mindwealth-api-docs/` release 1.17.0

**MindwealthUI_Vue, `ui-dev` to the production UI branch:**

- `components/conviction/ConvictionAuditPanel.vue`
- `server/utils/{mindwealth-data,conviction-mock-data,unavailable-data}.ts`
- `types/conviction.ts`
- `test/conviction-audit.spec.ts`

### Deployment boundary

- No new environment variables, runtime files, systemd definitions or dev-only source settings.
- Keep production Nuxt pointed at API 8506; do not copy the dev `conviction_store` to prod.
- Merge/deploy backend and frontend together so the UI sees the expanded audit contract.
- This release changes audit wording and provenance only. Do not bulk-recalculate, enable the
  dividend rollout, buy/enable a provider, change P/E scoring, or change SELL behavior without the
  outstanding Rohit decisions.

### Smoke tests

- [ ] Production health reports API 1.17.0 and the production store path.
- [ ] Authenticated production Conviction audit loads and shows the six P/E bands.
- [ ] Policy card says rollout approval, event verification and incoming-SELL-only behavior.
- [ ] Production API/UI tests and store isolation pass; verify dev still points to 8507.

### Status: `[PENDING]` — verified on dev 2026-09-22; production untouched

## 2026-09-19 — Conviction Engine live audit API and Nuxt verification view `[PENDING]`

### Git files to merge

**MindWealth_UI, `chatbot-dev` to `chatbot-prod`:**

- `api/main.py`
- `api/routers/conviction.py`
- `api/services/conviction_service.py`
- `tests/test_api_conviction.py`
- `docs/mindwealth-api-docs/` release 1.16.0, including the OpenAPI snapshot
- The 17 Sep Conviction safety-fix files listed in the block immediately below

**MindwealthUI_Vue, `ui-dev` to the production UI branch:**

- `components/conviction/ConvictionAuditPanel.vue`
- `constants/terminal-configs.ts`
- `pages/conviction.vue`
- `server/utils/{mindwealth-data,conviction-mock-data,unavailable-data}.ts`
- `types/conviction.ts`
- `test/conviction-audit.spec.ts`

### Behaviour and data boundary

- New `GET /api/v1/conviction/audit` is read-only and exposes live safeguard policy plus compact
  per-ticker audit state.
- The Nuxt page adds **Safeguards & audit**, backed by the real API. Dev runs with mock fallback
  disabled.
- Do not copy dev `conviction_store` or the isolated report `targeted_store` into production.
- No dev-only source config needs reverting. At cutover the production Nuxt service must continue
  pointing to production API 8506, not dev 8507.
- Most shared dev records still show `not_recorded` for September audit fields. This is intentional
  until the approved controlled recalculation; do not relabel it as unavailable.

### `[PROD-ACTION]`

1. Merge both dev branches and the API-docs release.
2. Build the production Nuxt tree and restart its production service.
3. Restart `mindwealth-api.service` through the standard prod pull workflow.
4. Run the approved production Conviction recalculation only after the SBUX/multi-segment policy is
   settled. Do not enable dividend penalties without ticker-level approval.

### Smoke tests

- `[DONE 2026-09-19 dev]` API 1.16.0 audit returns 197 records and both dividend gates `true`.
- `[DONE 2026-09-19 dev]` authenticated 8514 browser check renders 197 audit rows with no errors.
- `[DONE 2026-09-19 dev]` Vue 63 tests, Nuxt build, backend targeted 166, API 195.
- `[DONE 2026-09-19 dev]` prod isolation verified: prod 8506 remains API 1.12.0 and uses the prod
  store.
- `[PENDING prod]` repeat audit endpoint, authenticated UI, store-path isolation and ticker search.

## 2026-09-17 — Conviction Engine approval gates, confidence hardening and audit provenance `[PENDING]`

### Git files to merge (`chatbot-dev` → `chatbot-prod`)

- `src/conviction_engine/engine.py`
- `src/conviction_engine/fundamentals_enriched.py`
- `src/conviction_engine/agent_dims.py`
- `src/conviction_engine/ceo_quality.py`
- `src/conviction_engine/models.py`
- `scripts/conviction_coverage_report.py`
- `scripts/dividend_cut_diff_report.py`
- `tests/test_conviction_engine_v2_fixes.py`
- `reports/conviction_engine_closeout_2026-09-17/` (decision/audit artifacts; runtime records in
  `targeted_store/` are test evidence, not production seed data)

### Behaviour changes

- Dividend-cut candidates remain visible but contribute no BQ penalty and cannot fire the dividend
  HARD EXIT unless `apply_dividend_cut_penalty=true` is explicitly approved.
- All-neutral automatic BQ calculations retain their audit fields instead of falling back to the
  legacy component map.
- Explicitly low-confidence (<70%) CEO/moat evidence is neutral even if an older stored answer
  contains a numeric score.
- Agent model and actual API usage are recorded for future cost/model audits.
- Coverage reporting distinguishes legacy `not_recorded` data from real fetch unavailability.

### Pre-prod decisions/actions

1. Obtain Rohit's seven remaining decisions in the close-out report, especially dividend approval,
   classification tie-break, P/E policy and agent budget/model.
2. Run the Ahil live-test pack and fix accepted defects.
3. Run the full development-universe recalculation only after the SBUX/tie-break rule is approved.
4. Do not copy `reports/.../targeted_store/*.json` into the production `conviction_store`.

### `[PROD-ACTION]` after merge

Run the reviewed full recalculation against production runtime data through the standard controlled
workflow, restart `mindwealth-api.service`, and compare dividend approval fields, framework
coverage, BQ/FS/conviction, and position-layer exit output against the signed-off dev sample.

### Verification

- `[DONE 2026-09-17 on dev source]` conviction/API regression set: **164 passed**.
- `[DONE 2026-09-17 isolated store]` NVDA and GOOGL full updates: 2 updated, 0 errors.
- `[PENDING]` shared dev universe, Ahil acceptance, prod smoke tests and prod runtime recalculation.

## 2026-09-15 — Macro Runic overview and Combo E/F/SSI semantics `[PENDING]`

### Git files to merge (`chatbot-dev` → `chatbot-prod`)

- `api/services/macro_service.py`
- `src/macro_intelligence/engine/combo_detector.py`
- `src/macro_intelligence/jobs/nightly_run.py`
- `src/macro_intelligence/output/briefing_renderer.py`
- `scripts/rebuild_ssi_history.py`
- `tests/test_macro_overview_issue_regressions.py`
- `tests/test_rebuild_ssi_history_cleanup.py`
- Relevant updates in `tests/test_api_macro.py`, `tests/test_mcclellan_pull.py`, and
  `tests/test_ssi_known_gaps.py`
- `docs/MACRO_INTELLIGENCE_MASTER.md` and `docs/mindwealth-api-docs/`

### Contract and behavior changes

- `/macro/status`: `watch_combos` is now an ID list; use new `watch_combo_details` for objects.
- `/macro/overview/kpis`: adds `simultaneous_active_combos`, `ssi_layer2`, and structured `combo_e`.
- `/macro/regime` and `/macro/narrative`: recommendation text is rebuilt from current state.
- `/macro/combo-c/cancel`: adds sigma units/source and labelled probability components.
- `/macro/combo-f/window`: adds `lifecycle_status` and `window_message`; F expires after week 26
  and cannot restart in the same uninterrupted above-50WMA episode.
- Combo E remains a strict three-of-three rule: CAPE ≥32, NFCI ≤−0.15, CFTC ≥85th percentile.

### Dev-only / revert before prod

None.

### `[PROD-ACTION]` after merge

1. Run `python scripts/run_macro_nightly.py` to write `combo_f_status`, the F episode anchor,
   updated WATCH metadata, and current recommendation text into `runic_output.json`.
2. Restart `mindwealth-api.service` using the standard deploy workflow.
3. Run `python scripts/rebuild_ssi_history.py --limit 20` if prod contains historical SSI rows
   written since the 2026-09-03 no-lookahead guard; the new cleanup removes obsolete non-engine
   dates only inside that exact rebuilt range. Do not copy dev's untracked `ssi.db` to prod.
4. Verify the separate Nuxt repo maps `watch_combos` as IDs and uses `watch_combo_details`,
   `simultaneous_active_combos`, `ssi_layer2.display_status`, and `combo_e` for visible labels.

### Smoke tests

- `[DONE 2026-09-15 on dev source]` new issue regressions: **15 passed**.
- `[DONE 2026-09-15 on dev source]` Macro/API/SSI compatibility suite: **98 passed, 1 skipped**.
- `[DONE 2026-09-15 on dev source]` full suite: **1,028 passed, 12 skipped, 10 xfailed,
  40 subtests passed**, zero failures.
- `[PENDING prod]` Confirm status renders WATCH `E`, not `[object Object]`; dominant F also lists
  active C; SSI reads CONTESTED with votes; E reads WATCH 2/3 with CFTC not met; cancel sigma says
  WTI annualised volatility; F reports EXPIRED after week 26 without a new episode.

## 2026-09-03 — SSI dev remediation: breadth backfill, history endpoint, margin-debt quarantine, Test 15 unblock `[PENDING]`

All of this is on `chatbot-dev`. Prod is deliberately **not** being touched in this pass — the
prod-side SSI defects are logged in the separate 2026-09-03 block below and wait for a merge.

### Git files to merge (`chatbot-dev` → `chatbot-prod`)

| File | Change |
|---|---|
| `scripts/backfill_sp500_breadth.py` | **new.** Downloads one long S&P 500 window explicitly and merges all three breadth series. The daily path still uses `period="5y"` |
| `macro_intelligence/data/ssi/pct_above_200dma.csv` | 1,643 → **3,186 rows**, now starts 2014-01-02 (was 2020-01-02) |
| `macro_intelligence/data/ssi/nh_nl_ratio.csv` | 2,925 → **3,176 rows**, now starts 2014-01-02 |
| `macro_intelligence/data/ssi/mcclellan_oscillator.csv` | recomputed; 16 exact-zero artefacts removed |
| `api/routers/macro.py` | `/macro/ssi/history` accepts `start`/`end` and returns the full window uncapped; the `days` path keeps its 90 clamp |
| `api/services/macro_service.py` | `get_ssi_history(start=, end=)` date-range query; `_round2` collapses negative zero |
| `src/sentiment_superindex/data/margin_debt_pull.py` | source quarantined — see below |
| `src/macro_intelligence/data/cftc_pull.py` | `_parse_report_dates` legacy-format fast path + `_TFF_SERIES_CACHE` for the derived FM/RM series. **24.3s → 0.028s per positioning payload build.** Speeds the live Sentiment path too, not just the rebuild |
| `src/sentiment_superindex/engine/positioning.py` | `_regime_block_for()` — Layer 4 regime is attached only when `as_of` is today, so backdated rows stop carrying today's labels |
| `src/sentiment_superindex/engine/ssi_score.py` | `compute_ssi_at_date(..., superindex=)` so the caller's composite is reused |
| `macro_intelligence/data/ssi/margin_debt.csv` | **renamed** to `margin_debt_MDSP_mislabelled_quarantined.csv` |
| `scripts/mindwealth_adapters/sbi_breadth.py` | `data.initialize_data()` added; scan errors surfaced instead of swallowed; refuses to report a result when 0 dates evaluated |
| `scripts/run_test15_sbi_parallel.sh` | interpreter `${MW}/.venv` (3.12) → `${MW}/venv` (3.10); clears `/tmp/sbi_shard_*.json` unless `RESUME=1` |
| `tests/test_api_macro.py`, `tests/test_margin_debt_pull.py`, `tests/test_ssi_display_rounding.py`, `tests/test_cftc_unit_basis.py`, `tests/test_ssi_regime_block.py`, `tests/test_ssi_superindex.py`, `tests/test_ssi_staleness.py`, `tests/test_ssi_layer2.py` | new regression tests for each of the above |
| `tests/test_ssi_contract.py` | **new** — 43 invariant + end-to-end tests pinning everything fixed today |
| `tests/test_ssi_known_gaps.py` | **new** — 11 `xfail(strict=True)` tests encoding what is still broken; each becomes a hard failure the day it starts passing |
| `tests/conftest.py` | registers the `e2e` marker |
| `src/sentiment_superindex/data/pct_200dma_pull.py`, `nh_nl_pull.py`, `mcclellan_pull.py` | stop filtering their own cache by the caller's `start` — that silently reverted the breadth backfill on every daily run. `mcclellan` additionally stops zero-filling missing days into the EMA (a fabricated neutral market reading) |
| `src/sentiment_superindex/engine/superindex.py` | `_no_negative_zero` applied to `norm` and `contribution` — 118 stored negative zeros, all `dbmf_beta` |
| `macro_intelligence/CONFIG.yaml` | `cftc.positioning_patterns_signoff: held` — gates the SQUEEZE / LIQUIDITY EXIT flags |
| `macro_intelligence/SSI_CONFIG.yaml` | `staleness.publication_lag_days` for the three COT series |
| `docs/ssi_validation/SIGNOFF.md`, `STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md`, `SHEET_SSI_ROWS_VERIFICATION_20260903.md`, `testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md` | corrections + the new sheet verification |

### `[PROD-ACTION]` after the merge

1. **`scripts/rebuild_ssi_history.py` on prod.** `ssi.db` is untracked, so no merge fixes it. Prod
   currently holds **49 rows** (2026-06-30 →). Run it only after the CNN and CFTC input files are
   correct on prod, or it just bakes the wrong inputs into a longer series.
2. Re-run `run_ssi_daily.py` and restart `mindwealth-api.service` so `positioning.json` and the
   endpoints pick up the new shape.
3. Nothing to do for `margin_debt` beyond the merge — it is not scored.

### `[BLOCKER — not a deploy step]` Dev API is not reachable from the internet

`mindwealth-api-dev.service` binds `0.0.0.0:8507` and answers on the box, but
`51.20.53.218:8507` times out from outside while `:8506` returns 401. `ufw` is inactive and the
`iptables` INPUT policy is ACCEPT, so this is the **AWS security group**: 8506 has an inbound rule
and 8507 does not. Needs someone with EC2 console access. Until it exists, Ahil cannot use the dev
API and has to go through an SSH tunnel or a CSV export.

### Smoke tests

- `[DONE 2026-09-03 on dev :8507]` `GET /macro/ssi/history?start=2015-01-01&end=2026-09-03` →
  `days_available: 3201`, `days_requested: null`. `?days=999` → clamped to 90. API restarted, active.
- `[DONE 2026-09-03]` full suite `pytest tests/ -q` → **958 passed, 3 skipped, 0 failed**.
- `[DONE 2026-09-03]` `ssi.db` rebuilt and reconciled: **2,935 rows, 2015-01-01 → 2026-09-03**,
  zero old-vintage rows, NYSE sessions only. 465 pre-fix rows removed (444 non-sessions incl. 420
  Saturdays; 21 sessions the engine declines to score inside the put/call gap). Served over HTTP:
  `days_available: 2935`.
- `[IN PROGRESS 2026-09-03]` Test 15 re-run under the 3.10 interpreter. Note the runner also needed
  `rm -f /tmp/sbi_shard_*.json` — the 2026-08-11 shard caches carried `scan_complete: true` with
  zero short dates, so every re-run since had been replaying that failure in ~25 seconds without
  scanning anything.

---

## 2026-09-03 — SSI data on prod is wrong in three ways (audit finding, no code change) `[PENDING]`

Found while answering Rohit sir's 3 Sep question. No new dev code — these are
**prod data/deploy defects** that make prod's published SSI differ from dev's.
Live proof today: `GET /macro/ssi/summary` returns `ssi_level 0.0766 / pctile
40.18` on `:8506` and `0.0793 / 44.70` on `:8507`.

| # | Defect on prod | Evidence | Fix |
|---|---|---|---|
| 1 | `macro_intelligence/data/ssi/cnn_fear_greed.csv` starts **2018-02-01** (3,182 rows, all `real_cnn_api`) — the 2012 wayback backfill is gone. Lost when the 2026-08-20 merge resolved this file "in favour of prod's own fresher cron data". | `cut -d, -f3 … \| uniq -c` on both clones | Merge the dev CSV **and** confirm the nightly CNN pull appends rather than overwrites, or it will be lost again |
| 2 | `macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv` is the pre-restatement file — the 2023-05-02 unit seam is intact (`FM_Net −95,014 → −457,123` in one week) and `unit_basis: emini_equivalent` is absent from prod's `CONFIG.yaml`. | prod file dated 29 Jun, 835 rows, no `Unit` column; dev 1,055 rows from 2006 | Ships with the 2026-08-20/24 CFTC entries; regenerate on prod after the merge |
| 3 | `macro_intelligence/data/ssi/ssi.db` holds **49 rows** (2026-06-30 → today) vs dev's 3,196 (2015-01-01 →). `ssi.db` is untracked, so no merge fixes this. | `select count(*), min(date), max(date) from ssi_daily` | `[PROD-ACTION]` run `scripts/rebuild_ssi_history.py` on prod **after** defects 1 and 2 are closed |

**`[PROD-ACTION]` on dev first — the SSI history is pre-fix vintage on *both*
clones.** `ssi_daily.created_at` shows 3,129 of dev's 3,196 rows written in a
single pass on **2026-07-21**; everything since is a one-row daily append. That
series therefore predates the CNN backfill (Aug 2), the staleness caps (Aug 7),
the McClellan / %>200DMA repairs (Aug 7), the truth-telling fields (Aug 20) and
the CFTC restatement (Aug 24–25). Old rows carry no `staleness_policy`,
`coverage_ok` or `partial_score`; today's row carries all three. Run
`scripts/rebuild_ssi_history.py` on dev, re-run the SSI validation suite against
the rebuilt series, then repeat on prod. Until that happens **no SSI backtest —
ours or Ahil's — is running on the fixed numbers.**

**Not a deploy item, but blocking the same question:** `GET /macro/ssi/history`
is clamped to 90 days (`api/routers/macro.py:415`), so the endpoint cannot serve
a multi-year SSI series to an external backtest. Either raise the clamp or hand
over a CSV export of `ssi_daily`.

**Already verified fixed and live on prod** (do not re-open): the A6
`vix_bypass` defect — prod `runic_output.json` reads `vix_bypass: false` today —
and the staleness caps 8/3/30, present in prod's `SSI_CONFIG.yaml` and stamped
into prod's `positioning.json`.

---

## 2026-09-02 — `instruction_docs/` nested under `docs/` + harness memory layer `[PENDING]`

The rename is the part that matters for prod: it moves a path that
`src/portfolio_nav/workbook_provider.py` resolves at runtime. The memory layer
itself is scripts and docs and runs nowhere in the prod serving path.

### Git files to merge (`chatbot-dev` → `chatbot-prod`)

**Renamed — 58 files (`fa3299f87`)**
- `instruction_docs/**` → `docs/instruction_docs/**`

**Modified — reference repoint**
- `config/portfolio_nav.yaml` — **load-bearing.** The two Ahil NAV workbook
  paths are joined to BASE_DIR by `src/portfolio_nav/workbook_provider.py:35`.
  If this file merges without the rename, or the rename lands without this file,
  the NAV history endpoint raises FileNotFoundError. **They must merge together.**
- `config/portfolio_policy.yaml`, `tests/test_conviction_engine_v2_fixes.py` — comments only
- `docs/dev_to_prod_migration_todos.md`, `docs/mindwealth_ui_job_status.md`,
  `docs/mindwealth_ui_repo_job_status_details.md`, `docs/rohit_6aug_answers_2026-08-17.md`,
  `presentation_doc/week_of_13-17_july_2026_work_overview.md`, and six files inside
  the moved tree — prose references
- `.gitignore` — adds `docs/memory/.mail_cache.json`

**New — memory layer**
- `scripts/memory_sync.py`, `scripts/gmail_fetch.py`
- `.claude/skills/sync-memory/SKILL.md`, `.claude/skills/link-thread/SKILL.md`
- `.claude/hooks/memory_status.sh`, `.claude/settings.json`
- `docs/memory/{index.jsonl, MAP.md, PROD_QUEUE.md, features_index.md, .sync_state.json}`
- `docs/instruction_docs/*/_HUB.md` — 7 hubs

**Added 2026-09-03 — memory-layer emptiness repair (same block, still `[PENDING]`)**
- `docs/memory/UNASSIGNED.md` — new generated view for records no feature claimed
- `docs/memory/asset_map/{README.md, ssi.md, macro_intelligence.md, conviction_engine.md, portfolio_page.md}`
- `scripts/asset_map_verify.py`, `scripts/asset_map_sync.py`, `tests/test_asset_map_paths.py`
- `.claude/skills/sync-asset-map/SKILL.md`
- `scripts/memory_sync.py` — widened `FEATURES` keywords, `render_unassigned()`,
  `reclassify()` and the `--reclassify` flag. Still dev-box only; nothing here
  runs in the API serving path.
- `CLAUDE.md`, `.claude/skills/sync-memory/SKILL.md` — document the new view and flag

### Dev-only / revert before prod

None. No dev shortcut was taken.

### Prod runtime (not in git)

Nothing required. The memory layer is not part of the API serving path and is
never invoked by `mindwealth-api.service`. `scripts/gmail_fetch.py` needs
`~/.gmail_mcp/token.json` and the gmail-mcp virtualenv, **neither of which
exists on prod and neither of which should be created there** — sync runs on the
dev box only.

### systemd / Nuxt

No changes. No new Python dependency: the Google client libraries are used via
the gmail-mcp virtualenv, so `requirements.txt` is untouched and the prod
install is unchanged.

### Smoke tests `[PENDING]`

1. After merge, confirm the NAV workbooks still resolve on prod:
   `python -c "from src.portfolio_nav.workbook_provider import _workbook_path; print(_workbook_path('mtm'))"`
   — must print a path under `docs/instruction_docs/portfolio_page/ahil_analysis/` that exists.
2. Hit the portfolio NAV history endpoint and confirm no FileNotFoundError.
3. `grep -rn "[^/]instruction_docs/" --include='*.py' --include='*.yaml' .` on the
   prod clone must return nothing outside `instruction_docs_2` references.

---

## 2026-08-27 — Stale quality columns served beside a live price (R:R, timeliness, reward remaining) `[PENDING]`

From Rohit's 27 Aug R:R questions on the MCY.NZ card. Touches both repos. **Numbers move on this** — R:R, Timeliness and Reward Remaining change on any signal older than its last quality computation, and aged signals lose timeliness, which can move tier.

### Git files to merge (`chatbot-dev` → `chatbot-prod`)

**New**
- `src/utils/quality_refresh.py`
- `scripts/repair_consolidated_quality_columns.py`
- `tests/test_quality_refresh.py`
- `tests/test_stale_duplicate_collapse.py`

**Modified**
- `chatbot/convert_signals_to_data_structure.py` — price job now recomputes quality columns after refreshing prices
- `chatbot/smart_data_fetcher.py` — collapses same-identity rows to the freshest vintage, recomputes served rows, merges the R:R audit legs into the payload columns
- `api/services/signal_enrichment_service.py` — audit legs and `quality_as_of` on the surface (split across two commits: most of it was swept into a concurrent session's conviction commit `29fff0c61`, `bt_avg_exit_basis` landed with the rest of this work in `e4df75841`)
- `prompts/engine.py` + `chatbot/config.py` — new `RISK_REWARD_REPORTING_RULES` in the **answering** system prompt: R:R printed with the stop it used, `stop_distance_pct` read in both directions, `rr_null_reason` quoted, stale vintages declared, MTM banned as an entry reason
- `prompts/chatbot_system.txt` — same rules for the column selector, so the audit columns get picked
- `chatbot/prompt_changelog.json` — prompt version 13 auto-registered
- `docs/mindwealth_ui_job_status.md`, `docs/mindwealth_ui_repo_job_status_details.md` (partly in `29fff0c61`)


### Commits carrying this work on `chatbot-dev`

| Commit | Carries |
|---|---|
| `e4df75841` | the fix — `quality_refresh.py`, the price job, the fetcher collapse + recompute, the audit legs on the API surface, both test files |
| `b3d25fcb6` | `scripts/repair_consolidated_quality_columns.py` (sign-off gated, see `[PROD-ACTION]` below) |
| `959a90b9e` | the prompt rules — `prompts/engine.py`, `chatbot/config.py`, `prompts/chatbot_system.txt`, `chatbot/prompt_changelog.json` |
| `29fff0c61` | the three status docs, plus most of `signal_enrichment_service.py` (swept in by a concurrent session) |

### Core repo (`/home/ubuntu/MindWealth`, not this git remote)
- `helper_functions/claude_lateness_metrics.py` — both today-price header spellings; unit-aware `parse_elapsed_days`; new `stop_distance_pct`; NaN-safe cell reads; **average-win exit anchored on the signal price** (was Signal Open Price), published as `bt_avg_exit_basis` — this moves every `rr_dynamic`
- `helper_functions/enrich_pipeline.py` — `ENRICHED_AUDIT_COLUMNS` exported into the report CSV
- `tests/test_stale_quality_fixes.py` (new)
- Goes live on the **next nightly run** (cron reads the working tree). Adds seven columns to the report CSV and changes `Timeliness Score` on roughly two thirds of rows.

### `[PROD-ACTION]` after merge
- Restart the API so the new prompt and fetcher load: `sudo systemctl restart mindwealth-api.service`
- **Do not** run `scripts/repair_consolidated_quality_columns.py` without Rohit's sign-off — it collapses ~90% of the rows of `chatbot/data/{entry,exit,portfolio_target_achieved}.csv` (runtime data, not in git). It writes a `.prerepair` backup beside each file. Serving is already correct without it.
- `API_VERSION` bump due on the next `robust-test-and-dev-deploy` run: the signals surface gains `nearest_support_stop`, `nearest_support_stop_type`, `risk_to_nearest_stop`, `proposed_reward`, `bt_avg_exit_price`, `stop_distance_pct`, `rr_null_reason`, `quality_as_of`. **Not bumped here.**

### Smoke tests `[PENDING]`
- Ask the analyst for an aged open signal and confirm the printed R:R reproduces from the printed stop and reward on the same card
- Confirm no card presents current MTM as a reason to buy
- Confirm `Timeliness Score` on a signal older than its interval cutoff is no longer 100
- Confirm `bt_avg_exit_price` equals the Avg % Gain slot of the same row's target ladder

---

## 2026-08-27 — Nuxt frontend: shortlist rows no longer relabelled Tier A `[PENDING]`

**Different repo, different promotion path.** `/home/ubuntu/MindwealthUI_Vue` on `ui-dev`. This does
**not** go through `prod-pull-and-restart.sh`; it is merged `ui-dev` → `presentation-prod` in that repo
and rebuilt. `/home/ubuntu/MindwealthUI_Vue_prod` and `mindwealth-ui.service` (:8512) were not touched.

| File | Change | Prod effect |
|------|--------|-------------|
| `server/utils/signal-parsers.ts` | `normalizeShortlistRecord()` carries the payload tier instead of hardcoding `tier: 'tA'` | **User-visible and large.** On the 26 Aug report the shortlist page showed 103 Tier A rows; the payload says tA 5, best 16, tierc 12, exit 70. After this, the page shows the payload's own split |
| `test/shortlist-tier.spec.ts`, `test/fixtures/shortlist-records-2026-08-26.json` (both new) | 8 cases incl. the real 103-record distribution | None |

**Expect the Tier A count on the shortlist page to drop sharply after deploy.** That is the correction,
not a regression. Rows the payload never rated (regex-fallback shape only) render with no tier badge.

**Pushed 2026-08-27:** `ui-dev` @ `9235f1c`, authored `divsum127` on `D-ParthChauhan/MindwealthUI_Vue`.
Rohit sir asked for this to go through Parth, so it sits on the dev branch for him to review and
promote; it has **not** been merged to `presentation-prod`.

Smoke tests `[PENDING]`: after deploy, open the shortlist page and confirm the tier pills show a mix
rather than Tier A only; confirm an `exit` row is not badged Tier A; confirm the "CLAUDE SHORTLISTED"
count tile is unchanged (it counts shortlist membership, not tier).

---

## 2026-08-27 — Conviction engine: adjusted-EPS coverage, yield-trap dividend basis, two dividend-window bugs `[PENDING]`

From Rohit's 26 Aug "checking your conviction engine implementation" mail, spec gaps 1 and 4.
Touches both repos. **Numbers move on this one** — see the recalculation requirement below.

**UI repo files to merge (`chatbot-dev` → `chatbot-prod`)**

| File | Change | Prod effect |
|------|--------|-------------|
| `src/conviction_engine/dividend_yield.py` | cadence-based trailing-dividend windows + cadence-based 5Y yield statistics | **Numeric.** 5Y mean/std yield change for every semi-annual payer (SPK.NZ 11.5% → 8.66%). Feeds the yield-trap z-score. |
| `src/conviction_engine/adjusted_eps.py` | annual-statement fallback, basis label, unclassified-residual review | **Numeric** for semi-annual filers, which previously produced no adjusted EPS at all |
| `src/conviction_engine/engine.py` | `derive_dividend_yield_basis()` extracted; adjusted-EPS metadata onto the record; `dividend_basis_conflict` alert flag | New record keys; new daily alert flag value |
| `src/conviction_engine/scoring.py` | `yield_trap_breakdown()` returns both bases + conflict | Additive keys in the breakdown object |
| `src/conviction_engine/models.py` | new default record keys | Additive |
| `src/conviction_engine/fundamentals.py`, `fundamentals_enriched.py` | forward/trailing dividend split; annual income statement fetched; new fields mapped through | One extra yfinance property read per ticker (`income_stmt`) |
| `src/conviction_engine/formatting.py` | `pe_ttm`, `pe_ttm_adjusted`, `adjusted_eps_basis`, `one_off_pct_of_ni`, `one_off_review_needed` in `CONVICTION_COLUMNS` | **Overlay CSV gains five columns.** Anything reading that CSV positionally breaks; by name is fine. |
| `api/services/conviction_service.py` | list endpoint returns both multiples + review flag | Additive response keys |
| `api/services/signal_enrichment_service.py` | signal surface carries `pe_ttm`, `pe_ttm_adjusted`, `adjusted_eps_basis`, `one_off_review_needed`, `er_loss_basis` | Additive response keys |
| `src/pages/conviction_engine_page.py` | raw vs adjusted P/E row, dividend-basis panel, two warnings | Streamlit display only |
| `tests/test_conviction_engine_v2_fixes.py`, `tests/test_conviction_engine.py` | 20 new cases; two updated | None |

**`API_VERSION` bumped to `1.14.0`** (was 1.13.0) — the signals surface and the conviction list both
gain response keys. This bump also covers the `cash (IRX)` → `mirrored B&H` wording change queued in
the entry below, which was deliberately left unbumped at the time. OpenAPI snapshot regenerated
(`scripts/export_openapi.py`), and the API docs updated on the `mindwealth-api-docs` submodule
(`main`): `changelog.md`, `services/conviction/endpoints/list-tickers.md`, `get-ticker.md`,
`services/signals/endpoints/get-surface.md`. **Prod is still on 1.12.0** — this ships at cutover.

**Dev deploy done 2026-08-27** — `mindwealth-api-dev.service` restarted and active, `smoke-test-apis.sh`
all PASS, dev reporting `version=1.14.0` with `conviction_store` correctly isolated to the dev clone
and prod still pointing at `/home/ubuntu/uiv2/prod/MindWealth_UI/conviction_store` on 1.12.0.

**Dev recalculation status: partial `[PENDING]`.** `SPK.NZ` and `MCY.NZ` were recalculated as
verification and now carry the full block live on dev (`dividend_yield_basis=forward_declared`,
`dividend_yield_forward=0.074419`, `dividend_yield_trailing=0.095349`, `zscore=0.3593` vs
`zscore_trailing=1.5358`, `dividend_basis_conflict=true`, `adjusted_eps_basis=annual_fy`,
`one_off_review_needed=true`). **The other ~194 dev records are still stale** and show none of the
new fields. The full dev run has not been completed — `--mode full` is slow per ticker because it
also runs the agentic dimensions, so it needs to be run with a long window rather than inside a
short command timeout.

**Note on the dividend-cut penalty, checked rather than assumed.** The corrected windows do feed
`detect_dividend_cut` properly now (SPK reads 20.5c current against 26.5c prior, a 22.64% decline,
where the broken window had it as a raise). But 22.64% sits **below the 25% first tier** of Rohit's
own penalty structure, so **no penalty fires on SPK** and `capital_return_penalty` stays 0.0. Other
semi-annual payers may cross 25% once recalculated — worth diffing the flag across the universe
after the full run rather than letting it move scores unannounced.

**Core repo changes (no git merge — the nightly cron reads the working tree)**

| File | Change | Effect on the next nightly run |
|------|--------|-------------------------------|
| `helper_functions/claude_lateness_metrics.py` | `compute_er_with_basis()` + `er_loss_basis` published to the row and the surface JSON | New payload/CSV field. **E[R] itself is unchanged** — verified identical on all 126 rows of the 26 Aug file. |
| `helper_functions/enrich_pipeline.py` | `er_loss_basis` in the emitted column list | One new CSV column |
| `send_email.py` | conviction overlay merge carries `pe_ttm`, `pe_ttm_adjusted`, `adjusted_eps_basis`, `one_off_pct_of_ni`, `one_off_review_needed` | Five new keys in the Claude payload |
| `constant.py` | `Expected Return E[R] [%]` description rewritten around `er_loss_basis`; **`er_loss_basis` reverted out of `GOOD_SIGNAL_QUERY`** | Column-description block only. The prompt is unchanged, per the freeze. |
| `instruction_docs_2/signals_master_spec/pending_prompt_merge.md` (new) | parked prompt text for the merge | None until the freeze lifts |
| `instruction_docs_2/signals_master_spec/additional_details.md` | SUPERSEDED banner | None |

**REQUIRED after merge — full conviction recalculation `[PENDING]`**

Every stored record was written with the inflated dividend statistics and without the
adjusted-EPS metadata, so none of the corrected numbers appear until a full recalculation runs:

```bash
.venv/bin/python scripts/update_conviction_fundamentals.py --mode full --include-existing-records
```

Dev first, then prod. **On prod this is a human/ops action** — writing `conviction_store/` under
`/home/ubuntu/uiv2/prod/` is forbidden for an agent, same rule as the PE-history rollouts.
Expect `dividend_yield_5y_mean` / `_std`, `dividend_yield_zscore` and any `yield_trap_warning`
derived from them to move on every dividend payer, and `dividend_cut_flag` to change on
semi-annual payers whose cut was previously read as a raise.

**Smoke tests after the recalculation `[PENDING]`**

1. `GET /conviction/tickers/SPK.NZ` — `dividend_yield_basis` = `forward_declared`, `adjusted_eps_basis` = `annual_fy`, `one_off_review_needed` true. **`[DONE]` on dev 2026-08-27.**
2. `GET /conviction?limit=5` — every row carries `pe_ttm` and `pe_ttm_adjusted` keys.
3. `GET /signals/surface?report=outstanding-signals` — rows carry `er_loss_basis`; spot-check that a 100%-win-rate row reads `no_losing_trades`, not `max_loss_proxy`. **Currently null on all 113 rows and that is correct**: the API treats a CSV carrying the MasterSpec columns as pre-computed and does not re-derive it (Rohit's 2.2a rule), so the field populates only once the nightly pipeline writes the new column. Verified separately that the core fallback path does produce it — an all-signal row with the pre-computed columns stripped returns `er_loss_basis="no_losing_trades"` with an unchanged `er` of 12.69. **Re-check after the next nightly run.**
4. Streamlit conviction page for SPK.NZ — both P/E metrics render and the one-off review warning shows.
5. Confirm the daily overlay CSV header contains the five new columns and that `daily_run` still writes.

---

## 2026-08-27 — Rohit's 26 Aug go-ahead items + the four empty annualisation columns `[PENDING]`

Most of this lands in the **core repo** (`/home/ubuntu/MindWealth`), which has its own deploy path —
the nightly cron reads the working tree directly, so those changes are live on the next run and are
**not** part of a `chatbot-dev` → `chatbot-prod` merge. Only the two UI-repo files below merge normally.

**UI repo files to merge (`chatbot-dev` → `chatbot-prod`)**

| File | Change | Prod effect |
|------|--------|-------------|
| `api/services/signal_enrichment_service.py` | short `alpha_interpretation` benchmark label `cash (IRX)` → `mirrored B&H` | Response **string** changes for short signals with negative CAGR_diff. No numeric change. Any client asserting on the old wording breaks. |
| `src/utils/signal_quality.py` | emits `rr_original` alongside `rr_static` | New key in the bubble-chart quality row. Additive. |
| `docs/mindwealth_ui_job_status.md`, `docs/mindwealth_ui_repo_job_status_details.md`, this file | logging | None |

**`API_VERSION` bump due — deliberately NOT bumped here.** The response wording change qualifies.
Bump on the next `robust-test-and-dev-deploy` run and regenerate the OpenAPI snapshot.

**Core repo changes (no git merge — nightly cron reads the working tree)**

| File | Change | Effect on the next nightly run |
|------|--------|-------------------------------|
| `helper_functions/claude_lateness_metrics.py` | publishes `avg_hold_days` + `days_elapsed` to the row; short alpha label reworded | Two previously-empty CSV columns start carrying values |
| `helper_functions/enrich_pipeline.py` | duplicate compounding `_annualize()` and mirrored `TRADING_DAYS_PER_YEAR` deleted; carries the upstream annualized values | `er_annualized` / `signal_alpha_annualized` go from **0/113 to 113/113**. Values are the *simple* annualization the composite already consumed, so nothing rescored — verified tier split unchanged at exit 56 / best 24 / tierc 23 / tA 10 |
| `send_email.py` | new `R:R Original` column in the emailed report table | **The daily report gains a column.** Null for signals outstanding before `rr_original` shipped (84 of 113 on the 26 Aug file). Anything indexing that table positionally rather than by header will shift |
| `constant.py` | column-descriptions block only — E[R] proxy sentence corrected. **`GOOD_SIGNAL_QUERY` untouched** | Field spec in the daily email reads accurately |
| `instruction_docs_2/signals_master_spec/additional_details.md`, `status_v5.md` | Section C marked SUPERSEDED; stale range corrected | Docs only |
| `tests/test_signals_masterspec_g3.py` | +5 tests | — |

**Second pass, same day — Column Descriptions block (core repo only, no UI merge)**

| File | Change | Effect on the next nightly run |
|------|--------|-------------------------------|
| `constant.py` | two dead description keys re-keyed `Moving Avg` → `EMA 200`; four sub-score keys re-keyed to their new report column names | **Targets and Stop Loss gain descriptions** in the daily email for the first time |
| `send_email.py` | four new columns `Composite C1 (E[R]) [pts]` … `Composite C4 (CAGR Diff) [pts]` | **The daily report gains four columns.** Positional readers of that table shift; by-header readers are fine |
| `util.py` | `generate_column_descriptions_table()` keeps `Note:`-prefixed entries through the column filter | **Two general notes appear for the first time**, including "all days … are calendar days" |
| `tests/test_signals_masterspec_g3.py` | +3 integrity tests | — |

Smoke tests `[PENDING]`: after the next nightly run, confirm the emailed description table contains
rows for the Targets column, the Stop Loss column, all four `Composite C…` columns, and both
`Note:` footnotes.

**Do NOT deploy alongside this**

- `GOOD_SIGNAL_QUERY` is **frozen** by Rohit sir's explicit instruction until Ahil signs off on the prompt
  design. No prompt edit ships until that clears.
- `rr_static` is **not** retired and must not be, while the payload tier gate still reads it.

**Smoke tests `[PENDING]`**

1. After the next nightly run, confirm on the new outstanding CSV: `er_annualized`, `signal_alpha_annualized`,
   `avg_hold_days`, `days_elapsed` all non-null on every row.
2. Confirm the tier distribution has not moved beyond normal day-to-day change.
3. Confirm the emailed report renders the `R:R Original` column and that its description is present in the
   Column Descriptions block.
4. `grep -r "cash (IRX)"` over both repos returns only comments.
5. After the UI merge, hit the signals surface endpoint for a short signal and confirm the
   `alpha_interpretation.detail` string reads `mirrored B&H`.

---

## 2026-08-20 — CFTC six-point close-out: date-parse fix, FOMC calendar fix, placeholder flag cuts `[PENDING]`

**Pushed 2026-08-20:** `chatbot-dev` @ `18d572586`, `ui-dev` @ `c17c5c6`, docs submodule `main` @ `d91ab61`
(all authored `divsum127`). `API_VERSION` bumped **1.12.0 → 1.12.1**; OpenAPI snapshot regenerated.
The parent commit carries the submodule pointer, so a prod merge picks up the API docs with it.

**Two of these are data-correctness fixes, not features. They change numbers on prod.**

| File | Change | Prod effect |
|------|--------|-------------|
| `src/macro_intelligence/data/cftc_pull.py` | `_parse_report_dates` parses per-row leftovers instead of all-or-nothing; new legacy COT reader + `compare_legacy_to_tff` | **CFTC history goes from 2017-01-03 back to 2006-06-13** (483 → 1034 analysis weeks). Every FM/RM percentile on prod is currently ranked against a short window and will move after deploy. |
| `src/macro_intelligence/data/macro_calendar.py` | FOMC dropped from FRED ids (19 was H.3 reserves), `fetch_fred_release_dates` paged | FOMC-dated features stop keying off weekly reserve prints. Pre-catalyst / post-event transitions change. |
| `macro_intelligence/CONFIG.yaml` | `positioning_patterns` → squeeze `{fm_pctile_max: 10}`, liquidity_exit `{fm_pctile_min: 80}`; FOMC release id removed | Flag firing changes: squeeze 181 → 169 weeks, liquidity exit 162 → 214 weeks over the full sample. |
| `src/sentiment_superindex/data/cftc_patterns.py` | optional rule legs, `pattern_rules()` published | Page can describe the live cut. |
| `src/sentiment_superindex/engine/positioning.py` | `pattern_rules` into `inputs_meta.layer3_cftc` | New API field. |
| `src/sentiment_superindex/analysis/cftc_grid_v2.py` | RM + joint regressions, RM-increment cells, corrected GFC boilerplate | Analysis only. |
| **new** `src/sentiment_superindex/analysis/cftc_event_gate.py`, `scripts/build_cftc_six_point_report.py` | event gating + report builder | Analysis only. |
| `tests/test_cftc_patterns.py` | cuts updated, leg/boundary tests added | — |
| Frontend (`MindwealthUI_Vue`, `ui-dev`) | `sentiment-mapper.ts` flag sub-lines from API thresholds; `test/sentiment-mapper.spec.ts` | Flag rows stop printing the retired "FM <20th · RM >45th pct". |

**`[PROD-ACTION]`**
1. Deploy, then **rebuild the CFTC-dependent artefacts** — the percentile history changes materially with the date fix. Rebuild `positioning.json` and restart `mindwealth-api.service`.
2. `macro_intelligence/data_cache/cftc/deacot*.zip` (legacy 2003-2010) and `macro_event_dates.json` are caches, not git content; they regenerate on first call.
3. Any SSI or CFTC backtest run on prod before this deploy sits on the truncated 2017+ sample. That list belongs in the stale-backtest note Rohit sir asked for before re-runs.

**Smoke tests** `[DONE]` 2026-08-20 on dev:
- `fetch_cftc_fast_money_net(2006)` → 1053 weekly prints from 2006-06-13 (was 502 from 2017-01-03).
- `/api/v1/analytics/sentiment/layers` → `inputs_meta.layer3_cftc.pattern_rules` = `{squeeze: {fm_pctile_max: 10}, liquidity_exit: {fm_pctile_min: 80}}`.
- Sentiment page Layer 3: flag rows read `FM <10th pct (unvalidated threshold)` / `FM ≥80th pct (unvalidated threshold)`.
- `pytest -k "cftc or macro_calendar or regime_source or event"` → 61 passed. `vitest` → 53 passed.

---

## 2026-08-20 — SSI truth-telling fixes (partial score, exclusion labels, CNN crypto rows, multiplier persistence) `[PENDING]`

Lands **after** the merge closure below, so these are new commits on `chatbot-dev`.

**Backend files to merge (`chatbot-dev` → `chatbot-prod`)**

| File | Change |
|------|--------|
| `src/sentiment_superindex/engine/superindex.py` | `partial_score` on a suppressed layer; `excluded_from_score` / `excluded_reason` per component |
| `src/sentiment_superindex/engine/positioning.py` | carries `partial_score` through; `inputs_meta.layer3_cftc` gains `scored_in_ssi` / `excluded_from_score` / `excluded_reason` |
| `src/sentiment_superindex/data/cnn_fear_greed.py` | `CRYPTO_PROXY_WINDOW_END` guard on `backfill_cnn_from_altme()` |
| `src/sentiment_superindex/data/naaim_pull.py` | docstring only — 2026-08-20 source re-check |
| `src/macro_intelligence/output/regime_feed_export.py` | multipliers persisted per `(date, multiplier_version)` in new `regime_multipliers` table |
| `tests/test_regime_source_of_truth.py` | new immutability test |
| `scripts/repair_cnn_fg_crypto_rows.py` | **new** one-shot data repair |

**Frontend (`/home/ubuntu/MindwealthUI_Vue`, branch `ui-dev` — separate repo, Parth's deploy)**

`server/utils/sentiment-mapper.ts`, `pages/sentiment.vue`, `types/api.ts`, `test/sentiment-mapper.spec.ts`. The prod Nuxt checkout `/home/ubuntu/MindwealthUI_Vue_prod` is still on `ba2bcfd` with **no `components/sentiment/`**, so none of the Sentiment page work (this change, the Layer 2 confirm-driver rows, the AAII Weekly label) nor the UTC-safe `formatSignalDate` is on the public build. **This, not the API merge, is what blocks Rohit sir's "is it on the website" items.**

**`[PROD-ACTION]` after the merge**

1. Run the data repair once on prod — it edits a tracked-in-dev CSV, so either merge the repaired `macro_intelligence/data/ssi/cnn_fear_greed.csv` or rerun `.venv/bin/python scripts/repair_cnn_fg_crypto_rows.py --apply`. Audit first without `--apply`; expect 974 rows removed, 0 recoverable from CNN.
2. Rebuild `positioning.json` (`build_positioning_payload` + `write_positioning_json`) and restart `mindwealth-api.service`, or the endpoint keeps serving the pre-change shape.
3. `regime_multipliers` is created on first read — no migration step, but the first `/macro/regime/history` call after deploy writes ~1,911 rows.

**Smoke tests** `[PENDING]` on prod, `[DONE]` 2026-08-20 on dev `:8507` / `:8514`:

- `GET /api/v1/analytics/sentiment/layers` → `layer3.partial_score` present when `score` is null; `excluded_reason` on each dropped component; `inputs_meta.layer3_cftc.excluded_from_score` true.
- Sentiment page Layer 3 tab: score reads `+0.863 · partial z-score, layer not scored` (never `+0.300`), CFTC rows amber with `excluded from score`, COT badge `Not in SSI score`.
- `pytest tests/ -q` → 859 passed, 4 skipped. `vitest test/sentiment-mapper.spec.ts` → 14 passed.

**Not shipped, needs Rohit sir**: the CFTC carry cap (`staleness.max_stale_days.weekly: 8`) that drops COT from Layer 3 every Wed–Thu, and the NAAIM source decision.

---

## 2026-08-20 — MERGE CLOSURE: `chatbot-dev` → `chatbot-prod`, 74 commits / 438 files `[DONE]` 2026-08-20

**This closes the git-merge portion of every dated entry below whose commits land in the range `64e17ca26..59e351294` on `chatbot-prod`** (in practice: everything from **2026-08-02** ["SSI Layer 2 gate votes + NH share label"] through **2026-08-18/19** ["chatbot verification sweep"] — i.e. essentially the whole backlog accumulated since the last prod merge on 2026-07-26).

**What actually happened, in order:**
1. Local `chatbot-prod` was found **5 commits ahead of `origin/chatbot-prod`** (pulled onto the prod clone directly at some point, never pushed) — used local `chatbot-prod` (`64e17ca26`) as the merge base instead of stale `origin`, so those 5 commits are preserved, not reverted.
2. Committed and pushed the dev clone's own outstanding work first: `730c2a4b0` (docs), `9e4758159` (chore: track `do-task`/`refer` skills), `249a6ac71` (chore: SSI cache + `monitored_trades.json` refresh) → `chatbot-dev` @ `249a6ac71`.
3. Merged `origin/chatbot-dev` into `chatbot-prod` in an isolated `git worktree` (clean, 0 conflicts) → pushed `chatbot-prod` @ **`59e351294`**.
4. Prod clone (`/home/ubuntu/uiv2/prod/MindWealth_UI`): stashed 7 dirty cron-output files → `git pull` (clean fast-forward to `59e351294`) → `git stash pop`, resolved 6 conflicts in favour of prod's own fresher cron data (verified newer by embedded timestamp in each file) → left as ordinary uncommitted working-tree changes, nothing committed from prod.
5. `requirements.txt` unchanged by the merge → no `pip install`. `sudo systemctl restart mindwealth-api.service` → active, clean.
6. Verified: `smoke-test-apis.sh` 11/11 PASS (prod `:8506` v1.12.0, isolated + writable store; dev `:8507` v1.12.0, isolated + writable store); public `http://51.20.53.218:8506/api/v1/health` with `X-API-Key` → `ok`; Nuxt `:8512` → HTTP 200.

**What this does NOT close — read before assuming an entry below is fully done:**
- **`[PROD-ACTION]` runtime/config steps inside each historical entry are UNVERIFIED by this task** — e.g. `.env` keys, `config/users.json`, `overwatch_store/alert_state.json` bootstrap, systemd unit edits, cron installs. Only the **git-file merge** and an **API restart** happened tonight. Any entry whose `[PROD-ACTION]` table lists something beyond "the code is now present" should be treated as still open until someone checks it explicitly on the server.
- **Core-repo (`/home/ubuntu/MindWealth`) entries are entirely out of scope** — that repo is not part of this git merge and deploys via its own nightly-cron-reads-working-tree path (see the 2026-08-20 Claude v3 Addendum §1/§2/§3 entries immediately below — those are **not** affected by this closure and remain `[PENDING]` on their own terms).
- **`MindwealthUI_Vue` (Nuxt, `:8512`/`:8514`) is a separate repo, not touched by this deploy.** Any entry describing a Nuxt-side change (BFF routes, components, `ui-dev` → `presentation-prod`) is still open.
- Full per-entry re-tagging of all 71 dated sections below to `[DONE]` was **not** performed — that would risk mis-marking `[PROD-ACTION]` steps as complete when they were not individually re-verified tonight. Treat "commits are now on `chatbot-prod`" as proven; treat every other checkbox in each entry as still needing its own confirmation.

Full details: `docs/mindwealth_ui_job_status.md` (2026-08-20, entry "chatbot-dev → chatbot-prod merge + prod deploy") and `docs/mindwealth_ui_repo_job_status_details.md` (same date/title).

---

## 2026-08-20 — Claude v3 Addendum §3: closed seven-case tier-override list + regime stance in the payload `[PENDING]`

**Repo:** `/home/ubuntu/MindWealth` (core repo, branch `main`) — **not** the UI repo, so nothing here merges `chatbot-dev` → `chatbot-prod`.

| File | Change |
|------|--------|
| `constant.py` | `GOOD_SIGNAL_QUERY`: new section **4.8 Tier override — CLOSED LIST of seven judgment cases** (after 4.7, before section 5); new `IMPORTANT — DO NOT` bullet forbidding any override outside the list; new per-row bullet in output section 9C printing payload tier / applied tier / override case number |
| `send_email.py` | `_fetch_regime_context()` now emits `Runic dominant combo` (`dominant_signal`) and `Regime stance` (`brave_fearful`); `claude_box_prompt()` prepends the regime block to **every** box prompt, not just the synthesis prompt |
| `tests/test_signals_masterspec_g3.py` | 4 new prompt-contract tests for 4.8 (27 passed total) |

- **No UI-repo code changed.** No API surface, systemd, Nuxt or `.env` change. Nothing to copy to `/home/ubuntu/uiv2/prod/`.
- **Live on the next nightly run without any deploy step:** the core-repo cron (`0 22 * * * cd /home/ubuntu/MindWealth && bash emailscript.sh`) executes the working tree directly.
- Smoke test after the next 22:00 run `[PENDING]`: in `trade_store/US/<date>_claude_signals_report.txt` — (a) the regime preamble must show `Regime stance: <one of TACTICAL_EASY_MONEY | TACTICAL_TIGHT_MONEY | STRATEGIC_CAUTIOUS | TACTICAL_TIGHT_MONEY_STRATEGIC_EASY_MONEY | NEUTRAL>` and `Runic dominant combo:`; (b) every `Tier override` line must carry a `[case {1-7} — ...]` tag and both `payload tier=` and `applied tier=`; (c) no override line may cite a reason outside the seven cases. Combo C is ACTIVE as of 2026-08-19, so case 3 (new long entries downgraded tA → best) is the likeliest to fire — check it does not misfire on shorts or on already-held rows.
- Open with Rohit sir before this is considered final (see the job-status entry for the numbers): the case-1 threshold, whether case 2's `≥ +8` is on the `bq_raw` or `conviction_score` scale, the 30–40 "borderline composite" band, and the `TACTICAL_FEARFUL`/`STRATEGIC_BULLISH` → real-vocabulary mapping.

---

## 2026-08-20 — Claude v3 Addendum §1 follow-ups: 9H schema parity + NaN conviction guard `[PENDING]`

**Repo:** `/home/ubuntu/MindWealth` (core repo, branch `main`) — **not** the UI repo, so nothing here merges `chatbot-dev` → `chatbot-prod`.

| File | Change |
|------|--------|
| `constant.py` | `GOOD_SIGNAL_QUERY` 9H: `conviction_bq_score` / `conviction_fs_class` added to the `<surface_json>` example and to the field definitions; the "emit null + tier tierc + missing-field sentence" rule scoped to the four model-output fields, with the two conviction fields routed to the 2.2a applicability carve-out |
| `send_email.py` | `_merge_conviction_into_signal` now skips NaN as well as `None`, so blank overlay `fs_class` cells no longer reach the payload as a non-null value |

- **No UI-repo code changed.** No API, systemd, Nuxt or `.env` change. Nothing to copy to `/home/ubuntu/uiv2/prod/`.
- **Live on the next nightly run without any deploy step:** the core-repo cron (`0 22 * * * cd /home/ubuntu/MindWealth && bash emailscript.sh`) executes the working tree directly. Both files are **uncommitted** on `main`, in a tree that already carried unrelated uncommitted work.
- Smoke test after the next 22:00 run `[PENDING]`: in `trade_store/US/<date>_claude_signals_report.txt`, the `<surface_json>` block must contain `conviction_bq_score` / `conviction_fs_class` on every row, must contain **no** `NaN` literal, and both fields must be `null` on ETF / index / FX / crypto rows.

---

## 2026-08-26 — Design-review Section I fixes + exit_fired / tier bugs `[PENDING]`

Corrects two pipeline bugs and adds fields Rohit sir's 26 Aug design review asked for. Report values
change (CSV `tier`, `exit_fired`, `alpha_interpretation`), new columns appear, and composite scores
move for reclassified ETFs, so this is a real prod change on both sides.

### 1. Files to merge — **core repo `/home/ubuntu/MindWealth`**

| File | Change |
|------|--------|
| `helper_functions/claude_lateness_metrics.py` | `has_exit_signal()` + filtered `build_exit_lookup()` (Bug A); `compute_composite_components()` with er/alpha/sharpe/cagr sub-scores; `rr_original` snapshot store (`resolve_rr_original`, `record_rr_original`, `RR_ORIGINAL_STORE_PATH`); `fwd_wr` now written to the row; ETF entries + `.HK/.SI/.PA/.F/.DE` suffix rules in `derive_asset_class`; sub-scores and `rr_original` in `signal_to_surface_row()` |
| `helper_functions/enrich_pipeline.py` | Local `_compute_tier()` deleted — CSV now carries the payload tier; `alpha_interpretation` serialised as the object; new columns in `new_cols`; `persist_rr_original=True` on the nightly path |
| `helper_functions/cross_function_exit.py` | `cross_function_exit_avg_hold_days`; `cross_function_opposite_entry_*`; `ANNOTATION_COLUMNS` so the DataFrame wrapper cannot drop new fields |
| `constant.py` | Prompt 2.2a updated for the four sub-scores; field definitions for `rr_original`, sub-scores and the new cross-function fields; `Signal Quality Composite Score` description corrected to v4; `R:R Static` marked deprecated; `R:R Original` + sub-score description entries |
| `scripts/audit_asset_class_map.py` | **new** — repeatable ASSET_CLASS_MAP completeness audit |
| `tests/test_signals_masterspec_g3.py`, `tests/test_cross_function_exit.py` | 8 new tests; suite 66 passed |

### 2. Files to merge — UI repo (`chatbot-dev` → `chatbot-prod`)

| File | Change |
|------|--------|
| `api/services/signal_enrichment_service.py` | Emits `er_score` / `alpha_score` / `sharpe_score` / `cagr_score` and `rr_original`, reading the nightly columns when present |

### 3. Dev-only / revert before prod

None.

### 4. Prod runtime (not in git)

- `trade_store/rr_original_store.json` is created on first nightly run. **Do not copy dev's file to
  prod** — the keys are per signal date and prod will build its own. No schema, no secret.

### 5. systemd / Nuxt

None. **`API_VERSION` bump is due** (the signals response gained fields) — not done here, belongs to
the next `robust-test-and-dev-deploy` run along with OpenAPI regeneration.

### 6. Smoke tests `[PENDING]`

- After the next nightly: `exit_fired` true count in `trade_store/US/{date}_outstanding_signal.csv`
  must be far below the row count and must match the number of rows with a real value in
  `Exit Signal Date/Price[$]`. On 25 Aug data the corrected figure is 52 of 111 (was 111 of 111).
- `tier` column must contain only `tA` / `best` / `tierc` / `exit`; any `ok` or `watch` means a stale
  build. Every row with `exit_fired=true` must read `tier=exit`.
- `fwd_wr` column must be populated (was null on every row).
- `er_score + alpha_score + sharpe_score + cagr_score` must equal `composite_score` per row.
- `rr_original` populated only for rows whose signal date is the report date; null elsewhere.
- Asset class: EFA and MSE.PA must read `equity_etf`, and their composite scores will differ from the
  25 Aug run.

## 2026-08-26 — Claude v3 Addendum §2 mechanical consistency checks (CC1/CC2/CC3) `[PENDING]`

The nightly Claude signals prompt now carries three read-only consistency checks against the
pre-computed payload: `exit_fired` true must imply `tier='exit'` (CC1), `tier='tA'` must be
consistent with `rr_dynamic >= 1.0` (CC2, flag — no silent downgrade), and Gate A3 lateness is
restated as the one check that stays a live computation (CC3). The old `Gate A2e` heading is
relabelled `R:R Consistency Check (CC2)`; **its hard Tier A exclusion is unchanged**, so Tier A
membership does not move on this change — only report wording and the new integrity flags.

### 1. Files to merge — **core repo `/home/ubuntu/MindWealth`**, not the UI repo

| File | Change |
|------|--------|
| `constant.py` | `GOOD_SIGNAL_QUERY`: new section **4.7** (CC1/CC2/CC3); Section 4 gate heading `Gate A2e` → `R:R Consistency Check (CC2)` with the "no Gate A2e in the base list" note; failure strings `R:R gate fail:` → `R:R check fail:`. Also `OUTSTANDING_NEW_SIGNAL_COLUMN_DESCRIPTIONS["R:R Dynamic"]` tooltip re-worded |
| `tests/test_signals_masterspec_g3.py` | 3 new prompt-content tests (CC1 wording, CC2 no-silent-downgrade, CC3 + no `Gate A2e —` heading). Suite → 23 passed |

> **Same git caveat as the §1 entry below:** `constant.py` is tracked and modified in a tree that
> already carried unrelated uncommitted work; nothing was committed.

> **No deploy step exists for this.** The nightly cron runs from the `/home/ubuntu/MindWealth`
> working tree, so the edited prompt is live on the **next nightly run** with no merge or restart.

### 2. Dev-only / revert before prod

None.

### 3. Prod runtime (not in git)

None — CC1/CC2 read `exit_fired`, `tier` and `rr_dynamic`, all already in the payload.

### 4. systemd / Nuxt

None — no API or UI code changed.

### 5. Smoke tests `[PENDING]`

- After the next nightly run, grep the report for `exit_fired true but tier=` — expect **zero** hits
  in a healthy run; any hit is a real upstream bug in `compute_signal_tier()`, not a prompt problem.
- Grep for `reported tier='tA' conflicts with reported rr_dynamic` — hits are expected only where
  price moved after the payload was built; cross-check the row's `rr_dynamic` in
  `trade_store/US/{date}_outstanding_signal.csv`.
- Confirm no row was silently re-tiered: every narrative `tier` still equals the payload `tier`
  unless the report explicitly cites the "price has moved since pre-computation" case.
- Confirm `Gate A2e` no longer appears anywhere in the generated report text.

## 2026-08-20 — Claude v3 Addendum §1 hard rule in the live signals prompt `[PENDING]`

The nightly Claude signals prompt now forbids recomputing `composite_score`, `tier`,
`alpha_interpretation`, `exit_fired`, `conviction_bq_score`, `conviction_fs_class`, and two
conviction fields were added to the Claude payload so the rule is satisfiable. Report wording and
tiering behaviour change, so this is a real prod change.

### 1. Files to merge — **core repo `/home/ubuntu/MindWealth`**, not the UI repo

| File | Change |
|------|--------|
| `constant.py` | `GOOD_SIGNAL_QUERY`: new section **2.2a** hard rule + fixed missing-field wording + conviction NOT_APPLICABLE carve-out; new bullet in section 0 "IMPORTANT — DO NOT"; 9H Composite v4 formula re-labelled "REFERENCE ONLY — DO NOT COMPUTE"; `surface_json` echo-verbatim rule; four field definitions annotated |
| `send_email.py` | `_load_conviction_lookup()` now maps `bq_raw` → `conviction_bq_score`, `fs_class` → `conviction_fs_class` (legacy `fs_class` key kept), plus `coverage_incomplete` |
| `helper_functions/claude_lateness_metrics.py` | `signal_to_surface_row()` emits `conviction_bq_score` / `conviction_fs_class`, matching the API surface builder |

> **Same git caveat as the Q4 entry below:** in `/home/ubuntu/MindWealth`,
> `helper_functions/claude_lateness_metrics.py` is **untracked**; `constant.py` and `send_email.py`
> are tracked and modified, and that tree already carried unrelated uncommitted work before this
> task. Nothing was committed.

> **No deploy step exists for this.** The nightly cron runs from the `/home/ubuntu/MindWealth`
> working tree, so the edited prompt is live on the **next nightly run** with no merge or restart.
> Reverting means editing the file back, not rolling back a deploy.

### 2. Dev-only / revert before prod

None.

### 3. Prod runtime (not in git)

None. The conviction overlay CSVs already carry `bq_raw`, `fs_class` and `coverage_incomplete`
(`conviction_store/overlays/{date}_*_conviction.csv`) — no new file, key or schema.

### 4. systemd / Nuxt

None — no API or UI code changed.

### 5. Smoke tests `[PENDING]`

- After the next nightly run, grep the generated report for the fixed sentence
  `Not available in model output — {field} missing for` and confirm it appears **only** with a real
  field name, never for a conviction field on an ETF/index row.
- Confirm the report no longer restates the Composite v4 arithmetic or invents `er_score` /
  `alpha_score` / `sharpe_score` / `cagr_score`.
- Spot-check that a `tier` printed in the narrative equals the payload `tier` for the same row
  (`trade_store/US/{date}_outstanding_signal.csv`, column `tier`).

### 6. Follow-ups

- Second half of addendum §1 (deprecate Gates A2 / A2b / A2d and the 9H `quality_score`
  arithmetic) is **not done** — blocked on Rohit sir's unanswered Q5.
- The conviction NOT_APPLICABLE carve-out is a deliberate deviation from a literal reading of §1;
  confirm with Rohit sir.
- `derive_asset_class` defaults 9 ETFs/indices (ACWX, EFA, IHI, XLE, MSE.PA,
  NIFTY_MIDCAP_100.NS) to `equity`, so they are gated against equity E[R] floors and `R_ref`.
  Separate fix.

### Status: `[PENDING]` — nothing committed; the prompt is nevertheless live for the next nightly run from the working tree.

---

## 2026-08-20 — Short-signal alpha benchmark corrected (Claude v3 Addendum Q4) `[PENDING]`

Short signals were scored with `signal_alpha = er` (no benchmark subtracted). They are now
scored against the mirrored random-short baseline `−(B&H_CAGR / 252 × avg_hold_days)`, per
addendum Correction 2. This changes emitted numbers, so it is a real prod change, not a refactor.

### 1. Files to merge — **core repo `/home/ubuntu/MindWealth`**, not the UI repo

| File | Change |
|------|--------|
| `helper_functions/claude_lateness_metrics.py` | `compute_random_window_return()` takes `direction` and negates the baseline for shorts; the Long/Short branch in `enrich_signal_dict` collapses to one subtraction; stale "reserved for future IRX-specific short benchmarks" comment corrected |
| `constant.py` | Claude prompt field definitions for `random_window_return` and `signal_alpha_per_trade` rewritten to state both directions; `Signal Alpha Per Trade [%]` glossary tooltip updated |
| `tests/test_signals_masterspec_g3.py` | new `test_short_signal_alpha_uses_random_short_benchmark` |

> **Git caveat:** in `/home/ubuntu/MindWealth`, `helper_functions/claude_lateness_metrics.py` and
> `tests/test_signals_masterspec_g3.py` are **untracked** (`??`) — they have never been committed to
> that repo. Only `constant.py` is tracked and modified. A `git pull` on the prod host will therefore
> **not** carry the alpha fix; those two files must be copied across (or committed first). Verify with
> `git status --porcelain helper_functions/claude_lateness_metrics.py` before assuming a pull is enough.

**No `MindWealth_UI` git file changed.** `api/services/signal_enrichment_service.py` imports
`enrich_signal_dict` from the core repo and otherwise reads the pre-computed CSV column, so it
picks the fix up for free — but only once the core repo on the prod host is updated.

### 2. `[PROD-ACTION]` Host steps

1. Update `/home/ubuntu/MindWealth` on the prod host (this repo deploys separately from the UI clone).
2. Restart `mindwealth-api.service` — `enrich_signal_dict` is imported lazily per process, so a
   running API keeps the old function object until restart.
3. **Regenerate the signal CSVs** (nightly pipeline / `send_email.py`). Until that runs,
   `Signal Alpha Per Trade [%]` on disk still holds the old short values and the API prefers the
   CSV column over the freshly-computed one — so prod would serve stale short alpha with new code.

### 3. Dev-only config to revert

None. No flags, no temporary config, no `:8507` shortcuts involved.

### 4. Runtime files to create/copy on prod

None. No `.env` key, no secret, no `config/users.json` change.

### 5. Smoke tests

- [ ] `[PENDING]` `pytest tests/test_claude_lateness_metrics.py tests/test_signals_masterspec_g3.py` on the prod host → 39 passed.
- [ ] `[PENDING]` Pick a Short row from the regenerated outstanding CSV and confirm
      `signal_alpha_per_trade ≈ er + (B&H_CAGR / 252 × avg_hold_days)` (not `er`).
- [ ] `[PENDING]` `GET /signals/surface` — a short signal's `signal_alpha_annualized` and
      `composite_score` differ from the pre-cutover values; confirm the UI renders the new numbers.
- [ ] `[PENDING]` Confirm long signals are byte-identical to before (regression guard).

### Known follow-up

Composite v4's calibrated `R_REF` / `ALPHA_CLIP` / `CAGR_CLIP` thresholds were fitted **before**
this change and every short row's C2 now moves. The 80th-percentile recalibration Rohit sir asked
for has **not** been re-run. Prod cutover does not depend on it, but short-signal tiering will be
slightly off-calibration until it is.

### Status: `[PENDING]` — fixed and tested in the core repo dev tree; prod host update outstanding.

---

## 2026-08-18 — AI Analyst panel: audit defects FIXED on dev, awaiting prod cutover `[PENDING]`

**Committed + pushed 2026-08-18** (all as `divsum127`):

| Repo | Branch | SHA | Remote |
|------|--------|-----|--------|
| MindWealth_UI | `chatbot-dev` | `d624be4cf` | `divsum127/MindWealth_UI` |
| `docs/mindwealth-api-docs` | `main` | `1a4e0ac` | `divsum127/mindwealth-api-docs` |
| MindwealthUI_Vue | `ui-dev` | `f49ef8b` | `D-ParthChauhan/MindwealthUI_Vue` |

**API version bumped `1.10.9` → `1.11.0`** — the alerts response gained a type. Frontend and
backend must cut over together: a client that switches on `type` and does not know `position_risk`
will silently drop 237 of 249 alerts.

API docs updated on the submodule `main` and the pointer committed in the parent:
`changelog.md` (v1.11.0), `services/analyst/README.md`, `endpoints/get-analyst-alerts.md`,
`get-analyst-brief.md`, `get-overwatch-stream.md`, and a regenerated
`openapi/mindwealth-v1.json`.

**Also on the Nuxt side (not analyst-specific but shipped in `f49ef8b`):** `vitest` +
`@vue/test-utils` + `@vitejs/plugin-vue` + `happy-dom` + `vue-tsc` added as devDependencies, with
`test` / `test:watch` / `typecheck` scripts. `npm ci` on the prod Nuxt tree will pull these —
they are devDependencies only and do not enter the bundle. vitest is pinned to `^4` so it resolves
the same vite as Nuxt (7.x); vitest 2 shipped a nested vite 5 and broke the plugin's types.


Supersedes the audit entry below — those defects are now fixed on `chatbot-dev` + `ui-dev`.
**Nothing is deployed.** Backend and Nuxt changes must ship **together**: the panel renders a
`position_risk` alert type the current prod API does not emit.

### Backend — merge `chatbot-dev` → `chatbot-prod`

| File | Change |
|------|--------|
| `api/services/analyst_service.py` | New `position_risk` type + `_portfolio_to_panel_alert`; `above_floor` honours `floor_pct`; `_first_sentence()` brief fix; schedule in `meta`; split signals badge |
| `api/services/degradation_service.py` | Cache is floor-aware; portfolio alerts carry `entry_date`/`exit_date` |
| `api/services/overwatch_event_bus.py` | `bind_loop()` — lets a scan thread publish to live SSE subscribers |
| `api/schemas/analyst.py` | `position_risk` in the type literal; `OverwatchPanelPositionDetail`; `drift_count`/`position_count` on the badge |
| `api/main.py` | Starts/cancels the Overwatch scan loops in `lifespan` |
| **new** `api/services/overwatch_schedule.py` | Scan times, shared by the runner and `meta` |
| **new** `api/services/overwatch_runner.py` | In-process scan loops (replaces cron for SSE) |
| **new** `scripts/smoke_analyst.sh` | 12-assertion contract smoke test |
| **new** `tests/test_analyst_position_split.py`, `tests/test_overwatch_runner.py` | 21 tests |

### Nuxt — merge `ui-dev` → the prod Nuxt branch (`presentation-prod`)

`server/api/overwatch.get.ts`, `server/utils/overwatch-panel.ts`, `server/utils/mindwealth-data.ts`,
`server/utils/signal-parsers.ts`, `composables/useOverwatch.ts`, `composables/useClaudePanel.ts`,
`components/AnalystPanelInner.vue`, `components/analyst/AnalystAlertsView.vue`,
`components/analyst/AnalystMacroAlertCard.vue`, `types/api.ts`, `package.json`, plus **new**
`server/api/page-alerts.get.ts`, `composables/usePageAlerts.ts`,
`components/analyst/AnalystPositionRiskCard.vue`, `components/analyst/AnalystPageAlertCard.vue`,
`vitest.config.ts`, `test/*.spec.ts`, `test/fixtures/analyst-alerts.json`.

Note the prod Nuxt tree is `/home/ubuntu/MindwealthUI_Vue_prod` (branch `presentation-prod`,
currently `ba2bcfd`, 20 Jul) and is **22+ commits behind** `ui-dev`. This merge is not analyst-only.

### `[PROD-ACTION]` Host steps — required, in this order

1. **Warm the degradation cache after deploying the backend**, before the first panel load:
   `.venv/bin/python -c "from api.services.degradation_service import warm_degradation_cache; warm_degradation_cache()"`
   A cache written by the old code has no `entry_date`, so position-alert ids fall back and collide.
   Alternative: delete `overwatch_store/degradation_result.json` and let the first request rebuild it
   (slow — that request pays the full ~1,990-CSV scan).
2. **Confirm the API runs `--workers 1`.** `mindwealth-api.service` does today. The SSE bus is
   per-process; with N workers each client sees 1/N of alerts.
3. **Do NOT install the Overwatch crontab.** `scripts/install_aws_cron_dual.sh:40-42` is now redundant —
   the scans run inside the API. Leaving cron installed is safe (`alert_state.json` dedupes) but
   rebuilds the degradation cache twice a day for nothing. If cron is preferred, set
   `OVERWATCH_SCHEDULER=0` in the service environment — but note SSE will then deliver nothing,
   which is the pre-existing behaviour.
4. **Rebuild the prod Nuxt bundle in its own tree** — `cd /home/ubuntu/MindwealthUI_Vue_prod && npm ci && npm run build`, then `sudo systemctl restart mindwealth-ui.service`.
5. Optional: `ANALYST_USE_CLAUDE_COPY` is still absent from both `.env` files, so alert copy stays
   template-generated. If it is ever enabled, re-check the model id in `analyst_copy_service.py:72`
   (`claude-sonnet-4-5-20250929`) — a dead Claude model id was already retired elsewhere on 2026-08-17.

### `[PENDING]` Latent, pre-existing — running prod Nuxt process is from the old tree

`mindwealth-ui.service` was corrected on 2026-08-17 to `WorkingDirectory=/home/ubuntu/MindwealthUI_Vue_prod`
with an absolute `ExecStart`, but the **running** process (pid 1540211) predates that and still has
`cwd=/home/ubuntu/MindwealthUI_Vue`. Its next restart — planned or not — will switch www.mindwealth.co
to the prod checkout at `ba2bcfd` (20 Jul). Whoever restarts it should expect a visible content jump.
Verified today: the two `.output` trees have different inodes and different content, and the prod
bundle contains none of the analyst work, so a dev `npm run build` can no longer reach prod.

### Smoke tests

- [DONE 2026-08-18] `scripts/smoke_analyst.sh http://127.0.0.1:8507 $KEY` → **12/12 PASS** on dev.
- [PENDING] Same script against `http://127.0.0.1:8506` after the prod API deploy.
- [PENDING] Logged-in `GET :8512/api/overwatch` — assert `system_checks` has 7 named checks for an
  admin, one card per Combo, and `panel_alerts[].type` includes `position_risk`.
- [PENDING] Confirm `journalctl -u mindwealth-api` logs `overwatch scheduler started (3 loops)` on boot.

---

## 2026-08-18 — AI Analyst panel wiring audit: defects found, **nothing fixed yet** `[PENDING]`

Audit only — **no code changed in either repo**, so there is nothing to merge from this entry today.
Recorded here because every defect below is in code that **prod already runs**, so each fix will need a
`chatbot-dev` → `chatbot-prod` merge **plus** a `MindwealthUI_Vue` rebuild + restart, shipped together.

**Prod is affected the same way dev is.** These are not dev-only shortcuts.

### Backend files that will change when fixed (`chatbot-dev` → `chatbot-prod`)

| File | Defect |
|------|--------|
| `api/services/analyst_service.py:101` | Portfolio `profit_pct` (live MTM %) coalesced into the `fwd_wr` win-rate field — 237 of 249 alerts render "FWD WR −23.7%" and "BELOW 60% FLOOR" |
| `api/services/analyst_service.py:151` | `above_floor` hardcoded `>= 61.0`; the `floor_pct` argument is accepted and never read |
| `api/services/analyst_service.py:637` | `/analyst/brief` splits the narrative on the first `.` → snippet truncates mid-number (`"…with a 78."`) |
| `api/services/degradation_service.py:397` | `check_degradation(floor_pct=…)` returns the disk cache before the parameter reaches `_compute_degradation`, so `?floor_pct=` is inert |
| *(new)* `/analytics/analyst/fwd-trend` | P0 in `docs/AI_ANALYST_BACKEND_REQUIREMENTS.md` §5.2 — returns **404**, never implemented; 237/242 alerts have `fwd_trend: null` because of it |

### Nuxt files that will change when fixed (`MindwealthUI_Vue`, `ui-dev` → prod branch)

| File | Defect |
|------|--------|
| `components/analyst/AnalystMacroAlertCard.vue` | Never renders `alert.html` or `macro.historical_analogs` — the **Analog Finder block is invisible** despite the backend building it |
| `types/api.ts:371` | `OverwatchAlertType` omits `runic_watch` / `regime_warning` / `persistence` |
| `composables/useOverwatch.ts:36` | MACRO tab filter drops those 3 types; ALERTS badge counts 245 while ALL renders 249 |
| `composables/useOverwatch.ts:44` | ALL badge reads `'Overwatch · Claude triggered'` — **spec requires `'Overwatch · auto-triggered'`**; backend already returns the correct string |
| `server/api/overwatch.get.ts:31` | `include_system: 'false'` hardcoded — SYSTEM tab never calls the real `/system/health` |
| `server/api/overwatch.get.ts:17-20` | BFF still emits `runic-dominant-<combo>` alongside the backend's `runic-<combo>` → **Combo F card renders twice** |
| `server/utils/overwatch-panel.ts:125` | `buildSystemChecks()` hardcodes India CSV / Claude API / Tavily as `warn` + "unavailable"; "Google Sheets sync" just echoes `meta.data_updated_at` |
| `server/utils/overwatch-panel.ts:32-61` | Dead code (`parseForwardTestingRows` always returns `[]`) incl. a fabricated `fwdTrend` interpolation — delete rather than leave live-looking |
| `components/analyst/AnalystAlertsView.vue` | No cap/pagination — renders all 249 cards in a 360px column |

### Backend endpoints live on prod with **zero frontend consumers**

`GET /api/v1/analytics/analyst/context` · `GET /api/v1/analytics/analyst/brief` · `GET /api/v1/system/health` ·
`GET /api/v1/overwatch/stream` (SSE) · all `/analyst/alerts` query params (`channel`, `since`, `include_persistence`, `gap_threshold_pp`) ·
all chat presets (`analyze_asset`, `signal_insights`, `breadth_analysis`, `deep_research_enabled`).
Wiring these is `docs/AI_ANALYST_BACKEND_REQUIREMENTS.md` §6, still unstarted.

### Host / runtime actions needed (**not** git)

1. **Overwatch cron is not scheduled on any host** — `scripts/overwatch/run_overwatch_{signals,macro,system}.py` have no crontab entry and no systemd timer, on dev or prod.
2. **Scheduling them alone will not work.** `api/services/overwatch_event_bus.py:59` is an in-process asyncio bus; a cron process publishes into its own empty subscriber set. SSE needs Redis pub/sub (spec open question 2, never answered) or an in-API scheduler. Decide before wiring `EventSource` in Nuxt.
3. `ANALYST_USE_CLAUDE_COPY` is absent from dev `.env` (`ANTHROPIC_API_KEY` **is** set) — all alert copy is template. If Claude copy is wanted on prod, add the flag to the prod `.env` **and** confirm the model id in `analyst_copy_service.py:72` (`claude-sonnet-4-5-20250929`) is still valid — a dead Claude model id was already retired elsewhere on 2026-08-17.
4. `MindwealthUI_Vue/.env:1` still reads `NUXT_API_BASE_URL=http://51.20.53.218:8514` — points a Nuxt at itself. Harmless while systemd supplies the real value (`:8514`→`127.0.0.1:8507`, `:8512`→`127.0.0.1:8506`), but wrong for anyone running the app from a shell. Fix or delete the line.

### Smoke tests

- [PENDING] After any fix: `GET :8507/api/v1/analytics/analyst/alerts?include_system=false` — assert no `signal.fwd_wr < 0`, and that `type` distinguishes position-risk alerts from win-rate drift.
- [PENDING] `GET :8507/api/v1/analytics/analyst/brief` — assert the snippet does not end mid-number.
- [PENDING] Logged-in `GET :8514/api/overwatch` — assert exactly one card per Combo, and `system_checks` sourced from `/system/health`.

---

## 2026-08-18 — `POST /macro/run-nightly` could clobber the live snapshot (API 1.10.9) `[PENDING]`

Closes the half of the 2026-08-17 snapshot bug that the `persist` flag did **not** cover. `trigger_nightly_run()` passed any `as_of` into `run_nightly()`, which persists, so a single call like `{"as_of": "2024-09-18"}` reproduced the exact corruption over HTTP.

**Fix:** persist only when `as_of` is unset or equals today; response gains `persisted` and `persist_skipped_reason`, and `output_path` is `null` when skipped. Also isolated the runic schema test's DB writes via a throwaway `MACRO_INTEL_DB` copy.

### 1. Files to merge `chatbot-dev` → `chatbot-prod` (commit `40fda07de`)

| Path | Kind |
|---|---|
| `api/services/macro_service.py` | modified — `persist` guard in `trigger_nightly_run()` |
| `api/routers/macro.py` | modified — docstring documents the guard |
| `api/main.py` | modified — `API_VERSION` 1.10.8 → **1.10.9** |
| `tests/test_api_macro.py` | modified — `test_backdated_nightly_run_does_not_persist` |
| `tests/test_runic_output_schema.py` | modified — tmp-DB isolation in `setUp`/`tearDown` |
| `docs/mindwealth-api-docs` | submodule pointer → `1121b3e` (pushed to `divsum127/mindwealth-api-docs` `main`) |

**Careful when merging:** `api/services/macro_service.py` and `api/routers/macro.py` still carry **uncommitted work from other tasks** in this worktree (≈238 further lines). Only the hunks in `40fda07de` belong to this change.

- **Dev-only / revert:** none. **Runtime artifacts:** none. **`.env` / secrets:** unchanged. **systemd / Nuxt:** no change, no rebuild.
- **Response-shape change:** additive only (`persisted`, `persist_skipped_reason`); `output_path` becomes nullable. No Nuxt consumer reads this endpoint.

### 2. Smoke tests

- `[DONE 2026-08-18]` `pytest tests/ -q` → **818 passed, 4 skipped, 0 failed** (249s). The long-standing Monday-only `test_shortlist_mtm_not_stale_zero_for_aged_signals` failure is **gone** now that the 2026-08-17 pull landed.
- `[DONE 2026-08-18]` Live proof on dev `:8507`: `POST /macro/run-nightly {"as_of":"2024-09-18"}` → `persisted: false`, `output_path: null`, reason string present; `runic_output.json` mtime **unchanged**, `date` still `2026-08-17`, no `runic_briefing_2024-09-18.*` produced.
- `[DONE 2026-08-18]` `smoke-test-apis.sh` 11/11 PASS, dev reports **v1.10.9**, prod v1.8.1 isolated.
- `[PENDING]` After the prod merge: same backdated call against `:8506` must return `persisted: false`.

### Status: `[PENDING]` — done and verified on dev; prod merge outstanding.

---

## 2026-08-17 — Nuxt stamped report dates at midnight UTC (topbar read one evening early) `[PROD-ACTION]`

**Repo:** `MindwealthUI_Vue` (separate remote `D-ParthChauhan/MindwealthUI_Vue`), branch `ui-dev` @ `fe7ebf1`, author `divsum127`.

**Defect:** `server/utils/mindwealth-data.ts` built `data_updated_at.datetime` as `<report-date>T00:00:00Z` in three places (`metaFromSource()`, signals-list meta, shortlist meta). Midnight UTC renders as 8:00 PM the previous evening in `America/New_York`, so a 2026-08-14 report displayed as **Aug 13, 08:00 PM EDT**. The FastAPI `/api/v1/meta` was correct throughout (`2026-08-14T16:00:00-04:00`) and simply unused — `loadMeta()` derived meta from the overlay filename instead.

**Fix:** all three sites use the existing DST-safe `buildMarketCloseDataUpdatedAt()` (16:00 America/New_York); `loadMeta()` now calls the backend `/meta` and merges via `mergeApiMeta()`, keeping filename derivation as fallback.

### 1. Files to merge

| Path | Kind |
|---|---|
| `MindwealthUI_Vue/server/utils/mindwealth-data.ts` | modified — market-close stamps + backend `/meta` preference |

No `MindWealth_UI` code file changed. Docs updated here: `docs/mindwealth_ui_job_status.md` (entry 17), `docs/mindwealth_ui_repo_job_status_details.md`, this file.

- **Dev-only / revert:** none.
- **Runtime artifacts:** none. `.env` / secrets / `config/users.json` unchanged.
- **API:** no route, schema or response-shape change. No OpenAPI export, no docs-submodule commit.

### 2. `[PROD-ACTION]` — already half-applied, read before restarting prod UI

`mindwealth-ui-dev` (`:8514`) and `mindwealth-ui` (`:8512`, public `www.mindwealth.co`) share **one** `WorkingDirectory=/home/ubuntu/MindwealthUI_Vue` and **one** `.output`. The `npm run build` run for dev has **already replaced the bundle prod serves**; `:8512` keeps executing the previously-loaded code until it restarts, then picks this change up with no merge step.

Consequence: `sudo systemctl restart mindwealth-ui` deploys this fix to production. That is the intended outcome here, but treat any future dev build in this repo as a staged prod deploy.

### 3. Smoke tests

- `[DONE 2026-08-17]` `rg "T00:00:00Z"` across `server/ components/ pages/ composables/ utils/` → no matches.
- `[DONE 2026-08-17]` `npm run build` clean (Node 20); `mindwealth-ui-dev` restarted, active, `:8514` → 200.
- `[DONE 2026-08-17]` Render proof in Node: old stamp → `Aug 13, 08:00 PM EDT`, new stamp → `Aug 14, 04:00 PM EDT`.
- `[DONE 2026-08-17]` End-to-end BFF check on dev: `GET :8514/api/meta` → `datetime: 2026-08-14T16:00:00-04:00`, `data_source: live`.
- `[DONE 2026-08-17]` `smoke-test-apis.sh` all PASS; `pytest tests/test_api_*.py` 187 passed / 1 known failure; `mindwealth-ui-dev` journal clean.
- `[PENDING]` **Prod still serving the bug:** `GET :8512/api/meta` → `2026-08-14T00:00:00Z`. `www.mindwealth.co` will keep showing `Aug 13, 08:00 PM EDT` until `sudo systemctl restart mindwealth-ui`. Not done — needs the user's go-ahead (public deploy).
- `[PENDING]` Logged-in browser check on `:8514` (visual confirmation of the topbar string).

### Status: `[PROD-ACTION]` — dev verified end to end; prod fix is one restart away and awaiting go-ahead.

### Related follow-up (separate task, pre-existing)

`server/utils/require-auth.ts` `requireAuth()` checks only that the `mw_access_token` cookie exists, never that it is valid, while `mindwealth-client.ts` authenticates upstream with the server-side `NUXT_API_KEY`. Any fabricated cookie therefore reaches live BFF data on both `:8514` and public `:8512`. Not introduced by this change and not fixed here.

---

## 2026-08-17 — `pytest` clobbers the live `runic_output.json` (macro page date rollback) `[PENDING]`

**Fix applied on dev 2026-08-17** (see §1 below for the final shape — it differs from the originally proposed env-var monkeypatch). Dev snapshot restored and verified. Still `[PENDING]` for prod: the defective test file is in prod's tree and must be replaced by the merge.

**Defect:** `tests/test_runic_output_schema.py:34` calls `run_nightly(as_of="2024-09-18")`; `run_nightly` unconditionally persists at `src/macro_intelligence/jobs/nightly_run.py:262` → `write_runic_json()` → `json_output_path()` → the live, **gitignored** `macro_intelligence/output/runic_output.json` (plus `runic_briefing_<as_of>.html/pdf`). Running the suite rolls every runic-JSON-backed endpoint back to `date: 2024-09-18` (`/macro/status`, `/macro/regime`, `/macro/runic/*`, `/macro/overview/kpis`, `/macro/combos`, `/macro/combo-*`, `/macro/narrative`, `/macro/persistence`, `/macro/variables/heatmap`, `/macro/data/freshness`, `/macro/events/*`, `/portfolio/sizer`, `/portfolio/sizing`).

**Prod exposure today: none** — `pytest` is not run in `/home/ubuntu/uiv2/prod/MindWealth_UI`, and its `runic_output.json` is written only by the prod nightly cron (`0 18 * * 1-5`). The risk is latent: the first time anyone runs the suite there, the prod macro page silently reverts.

### 1. `[PENDING]` Files to merge `chatbot-dev` → `chatbot-prod` (fix written 2026-08-17)

| Path | Kind |
|---|---|
| `src/macro_intelligence/jobs/nightly_run.py` | modified — `run_nightly(..., persist: bool = True)`; `persist=False` returns the payload without calling `write_runic_json()` / `write_briefing()` |
| `tests/test_runic_output_schema.py` | modified — passes `persist=False`, plus new `test_nightly_does_not_touch_live_snapshot` asserting the live JSON's mtime is unchanged |

Chose the `persist` flag over the `MACRO_INTEL_JSON_PATH` tmpdir monkeypatch first proposed: `write_briefing()` has **no** env override (its dir comes from `CONFIG.yaml briefing.output_dir`), so the env route would have isolated the JSON and still emitted stray `runic_briefing_2024-09-18.html/pdf`. The optional `json_writer.py` date-monotonic guard was **not** implemented — it would block legitimate backfills, and with `persist=False` there is no remaining writer of a stale date.

Both production callers keep the default `persist=True` and are unchanged: `scripts/run_macro_nightly.py:23` (cron) and `api/services/macro_service.py:1197`.

Modified now (docs only): `docs/mindwealth_ui_job_status.md`, `docs/mindwealth_ui_repo_job_status_details.md`, this file.

- **Dev-only / revert:** none.
- **Runtime artifacts to create on prod:** none. `runic_output.json` is gitignored (`.gitignore:43`) and is regenerated by cron, never merged.
- **`.env` / secrets / `config/users.json`:** unchanged.
- **systemd / Nuxt:** no change, no rebuild. An API restart is **not** required — `macro_service._load_runic()` re-reads the JSON per request.

### 2. `[PROD-ACTION]` Recovery command (only if a prod snapshot is ever clobbered)

```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI && .venv/bin/python scripts/run_macro_nightly.py --no-claude
```

Deploy-step only; this is the same script prod cron already runs. Nothing else in the prod clone is to be written.

### 3. Smoke tests

- `[DONE 2026-08-17]` Dev restore — `.venv/bin/python scripts/run_macro_nightly.py --no-claude` → `runic_output.json` `date: 2026-08-17`, Combo F week 20 of 26, `runic_briefing_2026-08-17.html/pdf` regenerated.
- `[DONE 2026-08-17]` `curl -H "X-API-Key: $KEY" localhost:8507/api/v1/macro/status` → `date: 2026-08-17`. Same on `:8506` → `2026-08-17`. No API restart performed or needed.
- `[DONE 2026-08-17]` Regression proof — `pytest tests/test_runic_output_schema.py -q` → **2 passed**; live JSON mtime unchanged across the run (asserted by the new test itself).
- `[PENDING]` After the prod merge: `curl -s -H "X-API-Key: $KEY" localhost:8506/api/v1/macro/status | jq -r .date` → latest weekday, **not** `2024-09-18`.

### Status: `[PENDING]` — fix done and verified on dev; prod merge outstanding (prod exposure remains latent, not active).

---

## 2026-08-17 — SSI threshold experiments: analysis doc + CSV value exports `[PENDING]`

Analysis artifacts only. **No runtime, API, CONFIG, systemd or Nuxt surface is touched, and no threshold value changes.** Safe to merge with any batch.

### 1. `[PENDING]` New files to merge `chatbot-dev` → `chatbot-prod`

| Path | Kind |
|---|---|
| `scripts/export_ssi_validation_csvs.py` | new script (read-only over artifacts) |
| `testing/ssi_th_exp/SSI_THRESHOLD_EXPERIMENTS_ANALYSIS.md` | new analysis doc |
| `macro_intelligence/analysis/ssi_validation/csv/` | new dir — 50 CSVs + `INDEX.csv`, regenerable |

Modified: `docs/mindwealth_ui_job_status.md`, `docs/mindwealth_ui_repo_job_status_details.md`, this file.

- **Runtime artifacts to create on prod:** none.
- **`.env` / secrets / `config/users.json`:** unchanged.
- **systemd / Nuxt:** no change, no restart needed.
- The CSV dir is fully regenerable — if the merge is noisy, `.venv/bin/python scripts/export_ssi_validation_csvs.py` recreates it from the tracked JSON artifacts.

### 2. `[DONE]` 2026-08-17 — Two untracked status docs added to git **and** corrected

`testing/ssi_th_exp/SSI_EXPERIMENT_RESULTS.md` and `testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md` were the two most-cited SSI status docs and were **untracked** — they would not have merged to prod. Both are now staged and corrected in place: C-1…C-7 fixed inline and marked `[corrected 08-17]`, all artifact citations re-pointed to the newest file per stem, Tests 3–4 re-labelled SIGN-OFF HELD, Test 15 VOID-but-runnable, Test 6 STALE, and decision D-7 (`min_confirmed`) added. Staged, **not committed**.

### 3. `[PENDING]` Amend the staleness list before any re-run is authorised

`docs/ssi_validation/STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md` buckets Tests 8/10/20/22 as stale "via `hyg_lqd`" from the HY OAS fix. SSI's `hyg_lqd` is a Yahoo ETF price ratio (`src/sentiment_superindex/data/yahoo_inputs.py:15`); HY OAS is consumed only under `src/macro_intelligence/`. No shared path — those tests are stale via `cnn_fg` in the composite gate instead. The list is the agreed gate for re-runs, so amend it before step 2–4 of its re-run order starts.

### 4. Smoke test `[DONE]` 2026-08-17

`.venv/bin/python scripts/export_ssi_validation_csvs.py` → exit 0, 23 artifact families, 50 CSVs + `INDEX.csv` (64 index rows). Three values hand-checked against source JSON (Test 3 `FM<10/RM>55` n_ep=21 / gap +0.4111; Test 22 prod cell n=160 / hit 41.25; Test 15 `n_short_entries=0`). Every path cited in the analysis doc resolves.

### 5. Robust test + dev deploy `[DONE]` 2026-08-17

- `pytest tests/` → **809 passed, 1 failed, 3 skipped**. The single failure is the pre-existing `test_shortlist_mtm_not_stale_zero_for_aged_signals` calendar-vs-trading-day bug (see §"Known pre-existing test failure" below) — unrelated to this change.
- `pytest tests/test_api_*.py` → 186 passed, same 1 pre-existing failure.
- Targeted `-k "ssi or cftc or staleness or layer2"` → **124 passed**.
- `smoke-test-apis.sh` → **all PASS**. Dev `:8507` v1.10.8, `conviction_store` = git clone, writable. Prod `:8506` v1.8.1 still isolated at the prod clone path — **prod service not restarted** (`ActiveEnterTimestamp` still 2026-08-02).
- Mock audit on the one changed `.py`: clean — no mocks, placeholders, `temporary`/`for now` markers, or clone-specific absolute paths. **No importers**, so zero runtime blast radius.
- Export re-run after the dev restart → byte-identical, 0-line diff vs the committed CSVs (deterministic).
- Pushed `chatbot-dev` → `divsum127/MindWealth_UI` @ `26c4dabeb`, author `divsum127`. `upstream` (`ahiliitb/*`) untouched.

**Known pre-existing test failure (not introduced here, do not treat as a regression):** `tests/test_api_signals_surface.py::test_shortlist_mtm_not_stale_zero_for_aged_signals` gates on **calendar** age (`>= 3` days) then asserts on `days_elapsed`, which is **trading** days sourced from the `Trading Days between Signal and Today Date` column in `trade_store`. All 10 failing records are dated **Fri 2026-08-14** and today is **Mon 2026-08-17**, so `days_elapsed=0` is correct. The guard's own docstring targets "0% MTM **with** 0 holding days", and `mtm_pct` is live and non-zero (1.77, 2.42, 8.04…), so the staleness it exists to catch is absent. **It will fail every Monday** for any Friday signal. Left unfixed by prior decision (`global_repo_todos.md` 2026-08-17 #2) — relaxing the assertion would weaken a genuine stale-MTM guard, so the fix needs a call on whether the gate should use trading-day age or additionally require `mtm_pct == 0`.

---

## 2026-08-17 — Nuxt frontend: prod and dev share ONE build dir; `www.mindwealth.co` outage post-mortem `[PENDING]`

Applies to the **Nuxt frontend repo** `/home/ubuntu/MindwealthUI_Vue`, not `MindWealth_UI`. Docs-only change in git here.

### 1. `[PENDING]` **`mindwealth-ui.service` (prod) and `mindwealth-ui-dev.service` share one working tree and one `.output`**

| Unit | Port | Public entry | `NUXT_API_BASE_URL` | WorkingDirectory |
|---|---|---|---|---|
| `mindwealth-ui.service` | 8512 | `www.mindwealth.co` (nginx) | `127.0.0.1:8506` (prod API v1.8.1) | `/home/ubuntu/MindwealthUI_Vue` |
| `mindwealth-ui-dev.service` | 8514 | `http://51.20.53.218` (nginx) | `127.0.0.1:8507` (dev API v1.10.8) | `/home/ubuntu/MindwealthUI_Vue` |

SSR byte sizes on both ports are **identical (115,614)** — they serve the same `.output`. Consequences:

- **`www.mindwealth.co` serves whatever the `ui-dev` branch last built.** There is no separate prod build. `presentation-prod` (`ba2bcfd`) is *not* what the public site runs.
- Any `npm run build` in that directory silently stages a public-site redeploy, applied at the next restart.
- A rebuild **without** an immediate restart breaks the live site's asset loading — Nitro serves hashed files from `.output/public`, and the running process references hashes the rebuild deleted.
- The only prod/dev isolation is the systemd `NUXT_API_BASE_URL` (8506 vs 8507). The repo's tracked `.env` (pointing at `:8514`) is **not** used by either service — systemd `Environment=` wins, and `.output` does not read `.env`.
- Action: give prod its own clone (or its own worktree + build dir) checked out to the intended prod branch, so a dev build cannot redeploy the public site. Until then, treat `npm run build` in that directory as a production action.

### 2. `[PENDING]` Deployed artifact is a mid-edit snapshot — clean rebuild wanted

Current `.output` (mtime `12:11:14` 2026-08-17) was built while another operator was mid-save on 6 files (written 12:09:48–12:10:31, later committed as `0921dd3`). The built bundle *does* contain `0921dd3`'s new symbols (`mapComboPriorityOrder`, `SIGMA_SOURCE_LABELS`, `demoted_for_low_n`, `model_barrier_basis`, `min_matured_episodes`), so it is not stale — but it is **not provably identical to any commit**.

- Action (restarts the public site — schedule it): with the tree clean at `0921dd3`, `npm run build` then `sudo systemctl restart mindwealth-ui.service mindwealth-ui-dev.service`, and re-verify `https://www.mindwealth.co/` → 200 plus one `/_nuxt/*.js` asset → 200.
- Note the `fetch-and-reload` skill builds from **`origin/main`**, not `ui-dev`, so it is not the right tool for this branch as configured.

### 3. `[DONE]` Outage post-mortem — 14m50s on `www.mindwealth.co` (2026-08-17)

`pkill -f ".output/server/index.mjs"`, intended for a local `:3007` smoke-test server, also matched **both** systemd Nuxt units (same entrypoint, same WorkingDirectory). Both exited cleanly at **12:14:06 UTC**; because the units are `Restart=on-failure` and a clean SIGTERM is not a failure, **systemd did not restart either** (`NRestarts=0`). Dev was started by another operator at 12:18:57; prod stayed down until `sudo systemctl start mindwealth-ui.service` at **12:28:56** — **14m50s public outage**. Restored and verified (`:8512` listening, `https://www.mindwealth.co/` → 200).

- **Standing rule:** never `pkill -f` a generic Node/Nitro entrypoint on this host. Stop test servers by PID or by port, and run `systemctl list-units | grep -i nuxt` **before** any pattern kill. Consider adding `Restart=always` to both units so a stray SIGTERM self-heals.

---

## 2026-08-17 — `MindwealthUI_Vue` `ui-dev` synced + pushed; public-repo API key exposure `[PENDING]`

Git ops in the **Nuxt frontend repo** (`/home/ubuntu/MindwealthUI_Vue`, remote `github.com/D-ParthChauhan/MindwealthUI_Vue`) — a separate repo that is **not** deployed by `scripts/prod-pull-and-restart.sh`. No `MindWealth_UI` code was touched.

**Git files to merge** (`chatbot-dev` → `chatbot-prod`): docs only — `docs/mindwealth_ui_job_status.md`, `docs/mindwealth_ui_repo_job_status_details.md`, `docs/dev_to_prod_migration_todos.md`. **Zero runtime, API, schema, systemd, or Nuxt impact for `MindWealth_UI`.**

Vue-side state: `ui-dev` was diverged (local `73e196a` vs remote `f99e9d4`); merged clean (`0502751`, 144 files, +19,240/−609) and pushed to `origin/ui-dev`. Build verified (`npm run build` exit 0), built server boots, auth gate and `/api/v1` proxy correct, all 10 upstream endpoints 200. Type errors 55 post-merge vs 56 pre-merge — merge introduced none.

### 1. `[PENDING]` **SECURITY — dev API key published in a public repo**

`.env` containing `NUXT_API_BASE_URL=http://51.20.53.218:8514` and `NUXT_API_KEY` is **tracked in git**, `.gitignore` does not exclude it, and it is already on `origin/ui-dev` via upstream commit `f99e9d4`. Repo visibility is **public** (`private: false`, GitHub API). The dev API key for `:8514` is world-readable and persists in history after any plain delete. Pre-existing — not introduced by the 2026-08-17 merge/push, which added no new exposure.

- Action (needs Parth coordination — rewrites `ui-dev`):
  1. **Rotate `NUXT_API_KEY`** on the API side; treat the current value as compromised. Check `api/dependencies.py::require_api_key` consumers before rotating.
  2. Add `.env` to `.gitignore`, then `git rm --cached .env`.
  3. Purge from history: `git filter-repo --path .env --invert-paths` (or BFG) + coordinated force-push.
- Also committed by `f99e9d4` and worth removing: `mindwealth-api-docs-main (2).zip` (128 KB binary) and `mindwealth-api-docs-main 7/` — a full duplicate of the API docs incl. a 9,498-line OpenAPI JSON. **This duplicates `docs/mindwealth-api-docs/` and is exactly the drift CLAUDE.md's "never create `docs/api/`" rule guards against.**

### 2. `[PENDING]` Authenticated render of the new portfolio views never tested

The merge brought in `PortfolioOverviewView.vue` (638 lines), `PortfolioNavChart.vue`, `PortfolioActualPnlView.vue`, `PortfolioContributionList.vue`, `PortfolioRailBlock.vue`, `PortfolioOverviewStat.vue`, a rewritten `ConvictionRowDrawer.vue` / `ConvictionSignalsPanel.vue`, and reshaped `server/utils/mindwealth-data.ts` / `portfolio-mappers.ts` / `types/api.ts`. All of it runs only behind a `mw_access_token` session; `config/users.json` stores bcrypt hashes, so no login was possible during verification. Build-time and endpoint-contract correctness confirmed; **render-time correctness is unverified.**

- Action: log in on the dev UI and click through Portfolio (overview / NAV / actual P&L / sized alloc / risk), Conviction (row drawer + signals panel), and Sentiment before any `presentation-prod` promotion.
- Related: `server/utils/mindwealth-data.ts:1618,1620` — `Property 'ticker'` and `Property 'direction'` do not exist on type `Signal` (possible runtime `undefined`); `:886` — `Cannot find name 'PerformanceRow'`. Pre-existing, unblocked by the build since Nitro does not typecheck.

### 3. `[PENDING]` `ui-dev` promotions still open

`ui-dev` is **11 commits ahead of `main`**; `presentation-prod` sits at `ba2bcfd`. Neither promotion was performed (user chose sync-only). Also: 6 files in the Vue working tree (`assets/css/main.css`, `components/runic/*.vue` ×3, `server/utils/runic-mappers.ts`, `types/api.ts`, +180 lines) are **uncommitted** from concurrent live editing — commit or stash before promoting.

### 4. Note on the required frontend follow-up from the AI Analyst fix

The chatbot 503 fix (job status 2026-08-17 #7) still needs its `MindwealthUI_Vue` client-side change (poll budget / 30 s GET cache). **Not addressed by this merge** — `DEEP_RESEARCH_TOTAL_TIMEOUT_SECONDS` 120 → 300 raises the server budget only; without the client change the 503 can still recur.

---

## 2026-08-17 — Rohit 21 Jul email audit: three live prod defects found `[PENDING]`

Documentation-only change in git (`docs/instruction_docs/chat_ques/21July_Rohit_feedback_and_priorities - STATUS.md`), but the audit surfaced **three prod-affecting problems that need action outside a normal merge**.

**Git files to merge** (`chatbot-dev` → `chatbot-prod`):
- `docs/instruction_docs/chat_ques/21July_Rohit_feedback_and_priorities - STATUS.md` (new)
- `docs/mindwealth_ui_job_status.md`, `docs/mindwealth_ui_repo_job_status_details.md`, `docs/dev_to_prod_migration_todos.md` (modified)

### 1. `[PENDING]` The merge itself is overdue — 23 commits, 22 days

`origin/chatbot-prod` is at `0fb433521` (2026-07-26); prod API reports **v1.8.1**, dev **v1.10.8**. Everything in the 2026-07-26 → 2026-08-17 window is invisible to Rohit. **Hard evidence:** `conviction_store/PYPL.json` reads `valuation_tax=-1.0` on dev and **`-4.0` / `pe_percentile_20y=100.0` on prod** — the exact bug Rohit reported on 21 Jul, still live on the site.

- Action: `bash scripts/prod-pull-and-restart.sh` after merge, then re-verify `/api/v1/health` reports the new version.

### 2. `[PROD-ACTION]` Conviction P/E rollout (PE-01b) — still never run

Merging the code is **not sufficient**. The prod `conviction_store/` records must be regenerated on the prod host (an agent may not write prod runtime data). Runbook already in the TODO section of `docs/mindwealth_ui_job_status.md`:

```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI
rm -f conviction_store/pe_history_cache/*_sec.json
python scripts/update_conviction_fundamentals.py --mode full --include-existing-records --pe-history-report
```

Sanity check: PYPL must move off `pe_percentile_20y=100.0` / `valuation_tax=-4.0`.

### 3. `[PENDING]` Code fix — `pnl_usd` is direction-blind on shorts (affects dev **and** prod)

`api/services/portfolio_service.py:985` computes `pnl_usd = market_value_usd - allocation_usd` without using `direction` (bound at `:960`). Every SHORT reports the opposite sign to `mtm_pct`. Verified live: BABA short `mtm_pct=-1.35` / `pnl_usd=+471.96`; 000660.KS short `mtm_pct=+24.78` / `pnl_usd=-16617.50`.

Propagates into `day_mtm_usd` (`portfolio_pipeline_service.py:722`) and the top-5 gainers/losers (`:742-746`) — **Live P&L winners and losers are inverted for shorts, client-visible.** Fix + regression test before the next demo.

### 4. `[PROD-ACTION]` Nightly cron fires before the US cash close

Server TZ is `Etc/UTC`. Both clones run `run_macro_nightly.py` at `0 18 * * 1-5` = **14:00 ET**, two hours before the 16:00 ET close and 2h15m before VIX settlement — so VIX / VXTS / WTI / CNH / CURVE are intraday prints, never official closes. Prod's 2026-08-14 nightly holds `VIX=14.34` vs Yahoo close `14.25`, `VXTS=1.288` vs `1.2381`. **This is the mechanical cause of the VIX mismatch Rohit reported and it feeds Combo A/D/G thresholds.**

- Action: move both crontab entries to **≥ `15 21 * * 1-5`** (21:15 UTC = 17:15 ET), or pin the pull explicitly to the prior completed session's close. `run_ssi_daily.py` at `0 8` (04:00 ET, pre-open) needs the same review.
- Applies to **both** the dev and prod crontab lines.

### 5. `[PENDING]` Freshness gap — 10 of 12 macro variables have no `source_date`

`GET /macro/data/freshness` on prod returns `source_date: null` for NFCI, HY, WALCL, CNH, WTI, VIX, VXTS, CURVE, CPI, GSR. Only CFTC and CAPE are stamped. Rohit asked to "check the live-ness for all macro variables" — there is currently nothing to check against.

### 6. `[PENDING]` 8D rounding rule not applied to the Runic variables endpoint

`_round2()` / `_display_decimals()` cover `/macro/ssi/summary` and `/macro/ssi/history` only. `/macro/runic/variables/current` still returns float32 noise (`VIX = 14.34000015258789`).

---

## 2026-08-18 — Chatbot vocabulary + macro data (audit gaps 5, 6, 8) `[PENDING]`

Closes the three routing/data gaps found in the usage audit. Same defect class as the NZ complaint: the assistant could not reach or name data we already compute.

**Git files to merge** (`chatbot-dev` → `chatbot-prod`), commit **`f694f73f8`**:
- `chatbot/agents/llm_router.py` — `_PLATFORM_VOCAB_RE` + `_MACRO_QUERY_RE` overrides, and demotion of platform-vocab questions out of CONVERSATIONAL
- `chatbot/macro_context.py` — **new**, SOURCE D (Runic regime, combos, SSI, portfolio risk)
- `chatbot/platform_context.py` — **new**, SOURCE E (signal-type taxonomy + live function list)
- `chatbot/chatbot_engine.py` — injects SOURCE D/E on the hybrid, internal **and** conversational paths
- `chatbot/config.py` — `ENABLE_MACRO_CONTEXT`, `MACRO_CONTEXT_BOOK_ID`, `ENABLE_PLATFORM_CONTEXT`
- `chatbot/tests/test_platform_and_macro_context.py` — **new**, 17 cases

`[PROD-ACTION]` restart `mindwealth-api.service` after merge — config and prompt wiring are read at process start. No new env keys required (all three default on). No API surface change, so no OpenAPI or docs-submodule update.

`[PROD-ACTION]` **Verify `API_PORT=8506` is set on the prod unit.** SOURCE D self-calls over HTTP and derives its base URL from `API_PORT`; the client's fallback is also `8506`, so this is a check rather than a change. Sharp edge worth knowing: any invocation *outside* the service (a shell script, a cron job) inherits no `API_PORT` and will silently query **prod** even when run from the dev clone.

**Smoke tests:**
- `[DONE]` 2026-08-18 — `pytest tests/ chatbot/tests -q` → **900 passed, 4 skipped**.
- `[DONE]` 2026-08-18 — "give me a short summry about claude report" → INTERNAL, extractor selects `claude_report`, answer summarises the real 2026-08-17 report (VIX 15.19, 72 signals). Previously CONVERSATIONAL asking whether Claude was a ticker.
- `[DONE]` 2026-08-18 — "What signal types exist?" → INTERNAL, `Platform Capabilities` in the flow, all five types selected, answer names TRENDPULSE / DELTADRIFT / FRACTAL TRACK / BASELINEDIVERGENCE / BAND MATRIX. Previously a textbook LONG/SHORT answer.
- `[DONE]` 2026-08-18 — "what is the current macro regime and which combo is dominant?" → **HYBRID** with a `Macro Overlay` step, leads with Combo F week 20 of 26 and the real regime components. Previously `WEB_RAG` contradicting our own engine.
- `[PENDING]` prod: repeat all three after merge + restart.

**Dev-environment hazard — `[DONE 2026-08-18]`, fixed.** `mindwealth-api-dev.service` ran uvicorn with `--reload`, so every file save restarted the API and killed in-flight chat answers (chat jobs run in worker threads inside that process, so a reload is indistinguishable from a crash). Three replays died this way while another session edited `api/`. `--reload` removed from the host unit **and** the tracked copy `scripts/mindwealth-api-dev.service` (commit `14adc93be`), `daemon-reload` + restart applied. Proof: touched `api/main.py`, `chatbot/config.py` and `api/services/analyst_service.py` mid-answer — **zero restarts**, answer completed at 125.6s / 16,271 chars. Prod never had `--reload`, so **no prod action is required**; the tracked file merges for consistency only.

---

## 2026-08-17 — "Could not reach the analyst" — permanent fix, **two repos, ship together** `[PENDING]`

**Both halves must deploy together.** The backend's 330s answer budget is only safe because the client now resumes a job by id instead of holding one socket open and 503-ing. Shipping the backend alone re-exposes the original failure.

**`MindWealth_UI`** (`chatbot-dev` → `chatbot-prod`), commit **`6c893e309`**:
- `api/jobs/store.py` — `JobStore.fail_orphaned()`
- `api/main.py` — lifespan calls it at startup
- `tests/test_api_chatbot.py` — 2 new cases

**`MindwealthUI_Vue`** (`ui-dev` → prod UI branch), commit **`bd18d42`**:
- `server/utils/mindwealth-client.ts` — never cache `/chatbot/*`; cache key carries a bearer-token fingerprint
- `server/utils/mindwealth-data.ts` — poll tolerates 8 consecutive failures; 45s handoff; empty-content jobs reported immediately
- `server/api/chat.post.ts` — returns `{pending, job_id}` instead of throwing 503
- `server/api/chat/job/[jobId].get.ts` — **new** resume route
- `composables/useClaudePanel.ts` — browser-side resume loop, job id persisted, error messages differentiated
- `types/api.ts` — `pending` / `job_id` on `ChatResponse`

`[PROD-ACTION]` prod host: `npm run build` **and** restart the prod UI service — a merge alone does not update the running bundle. Note the still-open finding that prod and dev share one Nuxt build dir.
`[PROD-ACTION]` restart `mindwealth-api.service` so `fail_orphaned()` runs and clears any jobs stranded by earlier restarts.

**Security note worth calling out separately:** the GET cache key had no caller identity, so user-scoped responses could be served across signed-in users for up to 30s. Fixed in the same commit. Prod carries this defect until the UI ships.

**Smoke tests:**
- `[DONE]` 2026-08-17 — through the Nuxt BFF on `:8514` with a real `mw_access_token`: NZ question `pending` at 45.1s → one resume poll → **5,501 chars at 60.1s, no 503**; signals+quality **7,647 chars at 57.8s**; short AAPL question **inline at 25.1s**.
- `[DONE]` 2026-08-17 — poll cadence in the API log went from **3 polls/30s apart** to **24 polls at ~2.5s** (the first patch was an anchored regex that silently matched nothing — caught by this check, not by review).
- `[DONE]` 2026-08-17 — `pytest tests/` **817 passed, 4 skipped, 0 failed**; `npm run build` clean; `smoke-test-apis.sh` 11/11.
- `[PENDING]` prod: after both deploys, send a long question and confirm no red banner, then hard-refresh mid-answer and confirm the answer still lands.

**Not fixed, reported:**
- `[PENDING]` **Macro questions still route to the web.** "What is the current macro regime / which combo is dominant" → `WEB_RAG`, answered "transitional, mixed signals" from web sources while Runic says Combo F dominant, week 20 of 26, TACTICAL EASY MONEY. Same defect class as the original NZ complaint. Needs macro wording in `_RECOMMENDATION_QUERY_RE` **and** a new SOURCE D runic feed — a data source, not a regex.
- `[PENDING]` Per-ticker questions ("how is AAPL doing") miss `_CONVICTION_RELEVANT_RE`, so no conviction/fundamentals block.
- `[PENDING]` History-restore-on-refresh (`useClaudePanel.ts:82`) and the hardcoded SYSTEM tab rows remain.

---

## 2026-08-17 — Dead Claude model id + permanent "CPI pending" flag `[PENDING]`

**Highest-value item in this file right now.** Prod has been serving **template** macro narratives, not Claude ones, for as long as `claude-sonnet-4-20250514` has been retired. Every Claude call outside the chatbot 404s and falls back silently.

**Git files to merge** (`chatbot-dev` → `chatbot-prod`), commit **`87b5f1a83`**:
- `src/macro_intelligence/claude/_client.py` — default model
- `macro_intelligence/CONFIG.yaml` — `claude.model` and `geo_model`
- `src/conviction_engine/agent_dims.py` — `_DEFAULT_MODEL`
- `api/services/analyst_copy_service.py` — `ANALYST_CLAUDE_MODEL` default
- `src/macro_intelligence/output/json_writer.py` — `_pending_cpi_release` strictly-forward window
- `.env.example`, `tests/test_pending_cpi_release.py` (new)

`[PROD-ACTION]` **`.env` edit required on prod — the merge alone is not enough.** Prod `.env` pins `MACRO_CLAUDE_MODEL=claude-sonnet-4-20250514`; the env var beats both the YAML and the code default, so without this edit prod keeps producing template briefings even after merging:
```
MACRO_CLAUDE_MODEL=claude-sonnet-4-5-20250929
```
`[PROD-ACTION]` after the merge + `.env` edit, re-run the nightly on prod so the live snapshot carries a real Claude narrative instead of the template one currently on the page: `.venv/bin/python scripts/run_macro_nightly.py`. Then restart `mindwealth-api.service`.

`[PROD-ACTION]` check for the same dead id anywhere else in the prod environment: `grep -rn "claude-sonnet-4-20250514" /home/ubuntu/uiv2/prod/MindWealth_UI --include=*.py --include=*.yaml` plus its `.env`.

**Smoke tests:**
- `[DONE]` 2026-08-17 — `call_claude()` returns a real completion (was `404 not_found_error`).
- `[DONE]` 2026-08-17 — regenerated `runic_briefing_2026-08-17`; narrative is **7,233 chars of genuine Claude analysis**, reports CPI surprise **−0.026pp "not hot"**, and no longer claims a pending release.
- `[DONE]` 2026-08-17 — `GET /macro/runic/nightly` on `:8507` → `date 2026-08-17`, `pending_cpi_release: false`.
- `[DONE]` 2026-08-17 — `pytest tests/ -q` → **814 passed / 1 known Monday-only failure / 3 skipped**; `smoke-test-apis.sh` **11/11 PASS**.
- `[PENDING]` prod: after the `.env` edit + nightly re-run, confirm the MACRO tab narrative is multi-section Claude prose and carries no "A CPI release is pending this week" sentence.

**Open, needs Rohit's decision — do not silently patch:**
- `[PENDING]` `bls_pull.try_bls_cpi_pull()` stamps `release_date = datetime.now()`, so `pending_releases` records "the day the nightly ran" rather than the real CPI release date (identical `actual` rows on 08-10, 08-11, 08-13, 08-14, 08-17). This feeds `fetch_cpi_surprise_series()` **and** `get_upcoming_event()`, which is why `pre_catalyst` reports a CPI catalyst at `days_to_event: 0` with `HIGH — REGIME SENSITIVE TO CATALYST` every single day. Fixing it changes the meaning of a table the surprise series depends on.
- `[PENDING]` Two independent Claude model constants (`chatbot/config.py` vs the macro/conviction/analyst defaults) with no shared source of truth — the reason half the product kept working while the other half silently degraded. Consolidate.
- `[PENDING]` **`MindwealthUI_Vue` hardcodes the SYSTEM tab** — `server/utils/overwatch-panel.ts:141-155` returns `India CSV pipeline`, `Claude API` and `Tavily` as literal `status:'warn', detail:'Could not fetch from server'`; the UI never calls `GET /system/health`. The tab has never reflected real service state. Backend endpoint is correct and ready to wire.
- `[PENDING]` The regenerated Claude narrative contradicts itself once ("CPI came in hot" vs "−0.026pp, not hot") — prompt-level issue, newly visible now that Claude output actually reaches the page.

---

## 2026-08-17 — Chat history endpoint 500 (pandas metadata) + India health check casing `[PENDING]`

**⚠️ Merge-ordering constraint — read before the entry below.** These two files must merge **together with** the AI Analyst entry below, never after it. Prod does not 500 on `GET /chatbot/sessions/{id}/history` today only because prod still has the history-corruption bug that hides the defect: corrupt file → `load_history` returns `[]` → nothing to serialize. Shipping the durability fix alone turns prod's **silent history wipe into a hard 500 on every chat open**.

**Git files to merge** (`chatbot-dev` → `chatbot-prod`), commit **`a0e84384b`**:
- `api/services/chatbot_service.py` — `_jsonable` / `_jsonable_message` sanitizer applied in `get_history` for both `display` modes
- `api/services/system_health_service.py` — `_india_datetime_json()` tries `India` and `INDIA`
- `tests/test_api_chatbot.py` — `TestHistorySerialization` regression guard

`[PROD-ACTION]` restart `mindwealth-api.service` after merge. No env key, no runtime artifact, no dev-only config, **no API surface change** (same routes, same field names — only the value types inside `metadata.full_signal_tables` change from unserializable objects to JSON records, so no OpenAPI or API-doc update).

**Smoke tests:**
- `[DONE]` 2026-08-17 — `pytest tests/test_api_chatbot.py -q` → **9 passed**; `pytest tests/ -q` → **811 passed / 1 known Monday-only failure / 3 skipped**.
- `[DONE]` 2026-08-17 — dev `:8507` restarted, `smoke-test-apis.sh` all PASS, prod `:8506` isolation intact.
- `[DONE]` 2026-08-17 — live HTTP with a minted admin token: history **200** with `display=true` (367 KB) and **200** raw; `GET /system/health` → Tavily `ok`, Claude API `ok`, India `4503.3h ago`.
- `[PENDING]` prod: after merge, open a chat that has fetched signals and hard-refresh — history must return 200, not 500.

**Findings recorded, not fixed here:**
- `[PROD-ACTION]` **India pipeline is 6 months stale** — `trade_store/INDIA/data_fetch_datetime.json` last written **2026-02-11**. The casing bug was masking this behind "path not found". Core-repo cron issue; needs an owner.
- `[PENDING]` **`GET /system/health` is admin-only** (`require_admin`) — 7 of the 9 users in `config/users.json` are role `user`, so the SYSTEM tab can only render as unknown/offline for them. Needs a product decision: non-admin-safe summary endpoint, or hide the tab for non-admins.
- `[PENDING]` **Nuxt sends no `book_id`** to `GET /portfolio/nav` and `GET /signals/reports/portfolio-risk/latest` → repeated 422s. `MindwealthUI_Vue`, out of scope.
- `[PENDING]` 87 × `GET /auth/me` 401 in 3h — expired/missing browser token; may be a token-lifetime issue or just a stale tab.

---

## 2026-08-17 — AI Analyst: recommendation routing + conviction feed + 503 + history durability

**Git files to merge** (`chatbot-dev` → `chatbot-prod`):

*New files:*
- `chatbot/conviction_context.py` — SOURCE C block builder
- `chatbot/tools/mindwealth_api_client.py` — localhost HTTP client for our own API
- `chatbot/ticker_resolver.py` — bare-symbol → canonical symbol resolution
- `chatbot/tests/test_recommendation_routing.py`, `chatbot/tests/test_history_durability.py`

*Modified:*
- `prompts/engine.py` — `ROUTER_SYSTEM` rules 9-10; `ROUTER_USER_TEMPLATE` gains `{today}`
- `chatbot/agents/llm_router.py` — `apply_recommendation_internal_override` + current date
- `chatbot/chatbot_engine.py` — `_build_conviction_block`, SOURCE C injection on both paths, `assets` added to fetch metadata
- `chatbot/unified_extractor.py` — full ticker universe in prompt (was truncated at 100), ticker resolution
- `chatbot/smart_data_fetcher.py` — base-symbol match fallback, `_mentions_closed_position` relaxes open-only
- `chatbot/history_manager.py` — atomic `default=str` writes, corrupt-file quarantine, per-session locks
- `chatbot/config.py` — conviction flags; `DEEP_RESEARCH_TOTAL_TIMEOUT_SECONDS` 120 → 300
- `api/jobs/runner.py` — persist failed turns to history
- `chatbot/prompt_changelog.json` — `LLM_ROUTER_SYSTEM` v3

`[PENDING]` merge. **`[PROD-ACTION]`** restart `mindwealth-api.service` after merge — `chatbot/config.py` and prompt changes are read at process start.

**New env keys — all optional, safe defaults, nothing to copy:**

| Key | Default | Note |
|-----|---------|------|
| `ENABLE_CONVICTION_CONTEXT` | `true` | set `false` to disable the SOURCE C feed |
| `MINDWEALTH_API_BASE_URL` | *(empty)* | empty → derived from `API_PORT`; set explicitly if `API_PORT` is ever unset |
| `CONVICTION_CONTEXT_TIMEOUT_SECONDS` | `8` | per-HTTP-call cap |
| `CONVICTION_CONTEXT_MAX_ROWS` | `25` | rows per SOURCE C section |
| `CONVICTION_BOOK_ID` | `model` | only book exposing Sizer entries/exits |
| `DEEP_RESEARCH_TOTAL_TIMEOUT_SECONDS` | **300** (was 120) | also the UI's poll budget — see below |

`[PROD-ACTION]` **Verify `API_PORT=8506` stays set on `mindwealth-api.service`.** The conviction client derives its base URL from it. It is currently set, and the fallback is also `8506`, so this is a check rather than a change — but if the base URL is ever wrong the conviction sections silently degrade to omitted (by design, they never raise).

`[PROD-ACTION]` **No API-key change needed, but note the coupling:** the client sends `X-API-Key` read from the `API_KEY` env of its own process, calling `optional_api_key` (which is an alias for `require_api_key`, `api/dependencies.py:38-53`). Same process, same key — self-consistent. If prod ever splits the key per service, this breaks.

**No dev-only shortcuts in this change.** Nothing to revert at cutover.

### ⚠️ Required frontend follow-up — NOT fixed by this merge

The chat UI lives in `/home/ubuntu/MindwealthUI_Vue` (branch `ui-dev`, GitHub `D-ParthChauhan/MindwealthUI_Vue`), a **separate repo outside CLAUDE.md's editable scope**. This task was scoped backend-only by the user, so these remain open:

1. `[PENDING]` **Job polling is cached for 30 s** — `server/utils/mindwealth-client.ts:13-14,50-56` caches *all* GETs for `GET_CACHE_MS = 30_000`, including `GET /chatbot/jobs/<id>`. The 2.5 s poll loop in `mindwealth-data.ts:1319-1347` therefore only reaches the API once per 30 s. **This is the true cause of "Could not reach the analyst"**: job `4326975d` completed at 147 s, but the cached "running" response from 01:52:54 was still being served at the 01:53:24 deadline. Raising the backend timeout to 300 widens the budget to ~330 s and makes this rare — **it does not fix it.** Fix: exclude job-poll paths from the cache.
2. `[PENDING]` **On budget exhaustion the client 503s and loses the answer** — `server/api/chat.post.ts:50-53` maps `null` to a 503; the job id is not surfaced, so the client cannot resume polling for an answer that is still coming (or already finished). Fix: return the job id and keep polling.
3. `[PENDING]` **History not restored on hard refresh** — `useClaudePanel.ts:82` guards `loadSessionHistory` behind `sessionId`, and `restoreSessionFromStorage()` is only called from `toggle()`. With the panel embedded, a refresh shows an empty chat until the panel is toggled. Server-side history is now durable, so this is purely a client restore gap.
4. `[PENDING]` **Orphan sessions** — `persistSession()` runs only on success (`useClaudePanel.ts:176`), so a first-message failure in a new session leaves the server-created session id unknown to the client.
5. `[PENDING]` **All failures render one generic string** — the blanket `catch` at `useClaudePanel.ts:191-200` cannot distinguish timeout from network loss from a 500, which is why a *successful* answer surfaced as "check your connection".

**Smoke tests:**
- `[DONE]` 2026-08-17 — dev `:8507` restarted, all modules import, `GET /chatbot/config` → `deep_research_total_timeout_seconds: 300`.
- `[DONE]` 2026-08-17 — SOURCE C built all 5 sections against live dev API (buy list 19 rows, exit list 14, signal quality, conviction score sheet 19, fundamentals for FPH.NZ/MFT.NZ).
- `[DONE]` 2026-08-17 — `pytest chatbot/tests` → **44 passed** (14 new). Bare `['FPH','MFT']` filter now returns **665 rows** (was 0). `Timestamp`-in-metadata history payload round-trips.
- `[PENDING]` **Live end-to-end LLM replay of both original questions** — declined during implementation (paid call). Run this on dev before prod merge and confirm `result.metadata.route == "HYBRID"`, `flow_steps` contain `Conviction Overlay`, and the answer quotes real `Signal Quality Composite Score` values.
- `[PENDING]` Manual UI check on `:8514` after the above.

**Robust test + dev deploy `[DONE]` 2026-08-17** (the fix above was written but left uncommitted and unverified against a restarted service; this closes that gap):

- Committed as **`3547f7950`** on `chatbot-dev`, author `divsum127`, 15 files. **`chatbot/agents/synthesis_agent.py` was added to the merge set** — it is not part of this fix (dated 2026-08-02) but imports `build_signal_data_source_legend` from `chatbot/smart_data_fetcher.py`, which was itself uncommitted; the pair must move together or prod lands a consumer without its producer.
- `[DONE]` `pytest chatbot/tests -q` → **44 passed**; `pytest tests/ -q` → **810 passed, 1 failed, 3 skipped**. The failure is the pre-existing Monday-after-a-Friday-signal `test_shortlist_mtm_not_stale_zero_for_aged_signals` guard already documented above — unrelated, not a regression from this change.
- `[DONE]` Mock audit over all 15 committed files — no unintended mocks, no placeholder data, no stale-source shortcuts.
- `[DONE]` **No HTTP surface change** — the conviction feed only *consumes* existing endpoints, so no router/schema edit, no OpenAPI re-export, no API-doc page, no docs-submodule commit. `api/jobs/runner.py` gained error-persistence only. (The dirty `api/routers/macro.py` in the tree belongs to a different task and was deliberately left uncommitted.)
- `[DONE]` `mindwealth-api-dev.service` restarted 19:54:43 UTC; `smoke-test-apis.sh` **all PASS** — dev `:8507` `status=ok` v1.10.8, `conviction_store` isolated to the git clone and writable; **prod `:8506` untouched and still isolated** (v1.8.1).
- `[DONE]` Re-verified **against the restarted process**: all five consumed endpoints return `200` with the `.env` `X-API-Key`; SOURCE C rebuilds **5/5 sections, 10,027 chars** with `FPH.NZ` at rank 1 of the exit list; the recommendation override on Rohit's exact sentence yields `(internal=True, web=True)` ⇒ HYBRID; `resolve_tickers(['FPH','MFT','FRE'])` → `['FPH.NZ','MFT.NZ']` + `FRE` correctly reported as outside the universe.
- `[DONE]` Nuxt untouched — no `MindwealthUI_Vue` file in this change, so no `npm run build` and no `mindwealth-ui-dev` restart. The five frontend items above stay `[PENDING]`.

---

## 2026-08-17 — Rohit 6 Aug email status audit (docs-only) + prod defect escalation

**Git files to merge** (`chatbot-dev` → `chatbot-prod`) — documentation only, zero runtime impact:
- `docs/mindwealth_ui_job_status.md`
- `docs/mindwealth_ui_repo_job_status_details.md`
- `docs/dev_to_prod_migration_todos.md` (this entry)

`[PENDING]` merge only. No systemd change, no runtime artifact, no dev-only config, no API surface change, no Nuxt rebuild.

**Why it is listed here anyway — the audit escalated one live prod defect:**

`[PROD-ACTION]` **The 2026-08-07 `vix_bypass` A6 fix is still not on prod (see the entry immediately below).** Prod `:8506` continues to publish `vix_bypass: true` while Combo B is INACTIVE, and the C++ sizing model reads `macro_intelligence/output/runic_output.json` **from disk** — so on prod, `size_mult` is being forced to `1.0` and the SSI multiplier is discarded on ordinary days. Rohit flagged this specifically in the 6 Aug email ("we may be switching off the one overlay showing real risk value, every ordinary day") because the SSI overlay is the strongest risk contributor in Ahil's decomposition (Sharpe 0.82 → 1.04, drawdown −17.09% → −13.41%). This is now **10 days** stale on prod. Merge + nightly rerun + API restart, in that order — the checklist is in the 2026-08-07 entry below.

**Also surfaced by the audit, tracked but not prod-blocking:**
- `[PENDING]` Jun 18 spec doc still records SPX-below-200DMA as ×0.80 while both dev and prod code run ×0.90 (`docs/instruction_docs/portfolio_page/portfolio_sizer_v2_18June.md:65`, `:257`). Rohit's instruction was "adopt ×0.90 and update the spec" — the code half is already correct on both environments, so this is a doc fix, not a cutover risk.
- `[PENDING]` Combo dominance priority still `C(100) > B(90) > F(80) > E > D > G > A` (`testing/5_regime_uplift/README.md:30`) against Rohit's explicit "move B above C". Research-path file, not read by the live sizing chain — but D1 regime buckets derived from it will need regenerating whenever the swap lands.
- `[PENDING]` Analog tables still served on both environments (`GET /macro/analogs/{combo_id}`, `src/pages/runic_page.py:90-95`) with stub data — Rohit asked for it pulled from the nav until rebuilt. Removing it is a prod-visible surface change and needs its own entry when done.
- `[PROD-ACTION]` Composite-score `401` for Ahil is a credential handoff, not a deploy: `X-API-Key` against `api/dependencies.py::require_api_key`. No git change; key must be shared over a secure channel (never in git, chat or logs).

**Environment drift noted for the next cutover:** dev is **22 commits ahead** of `origin/chatbot-prod` as of 2026-08-17 (dev `3a634b468`, prod clone `64e17ca26` from 2026-08-02). Nuxt `:8514` (dev, `ui-dev`) and `:8512` (prod) are therefore different builds — this is the cause of the two environments disagreeing about whether Combo C is firing, which Rohit asked about directly.

**Smoke test `[DONE]`** 2026-08-17 dev `:8507` — `smoke-test-apis.sh` **PASS** (dev v1.10.8 `status=ok`, `conviction_store` isolated to the git clone and writable; prod `:8506` v1.8.1 isolation intact). `pytest tests/` → **771 passed, 1 failed, 3 skipped**. The single failure is **pre-existing and unrelated to this docs change**: `tests/test_api_signals_surface.py::test_shortlist_mtm_not_stale_zero_for_aged_signals` compares a signal's **calendar** age against `days_elapsed`, which is sourced from the CSV column `Trading Days between Signal and Today Date` (`api/services/signal_enrichment_service.py:415`). PLTR fired Fri 2026-08-14 and `chatbot/data/entry.csv` correctly records `0 days` of *trading* days as of Mon 2026-08-17, so the guard trips on any Friday signal over a weekend. Upstream data is right; the test's threshold is calendar-based. **Left unfixed pending sign-off** — making it trading-day-aware changes what the guard catches (its purpose is catching genuinely stale MTM), so it should not be relaxed silently.

---

## 2026-08-07 — vix_bypass A6 fix (Combo B only)

**Git files to merge** (`chatbot-dev` → `chatbot-prod`):
- `src/macro_intelligence/engine/vix_bypass.py`
- `src/macro_intelligence/output/json_writer.py`
- `src/macro_intelligence/jobs/nightly_run.py`
- `macro_intelligence/CONFIG.yaml`
- `api/services/macro_service.py`
- `src/macro_intelligence/output/briefing_renderer.py`
- `src/pages/runic_page.py`
- `tests/test_ssi_vix_regime_oct_2022.py`

**Runtime (prod host, not git):**
- [ ] `cd /home/ubuntu/uiv2/prod/MindWealth_UI && git pull origin chatbot-prod`
- [ ] `.venv/bin/python scripts/run_macro_nightly.py` (regenerates `macro_intelligence/output/runic_output.json` with `vix_bypass: false` when Combo B inactive)
- [ ] `sudo systemctl restart mindwealth-api.service`
- [ ] Verify: `jq '{date,vix_bypass,active: [.active_combos[].combo]}' macro_intelligence/output/runic_output.json`
- [ ] Verify API: `GET /api/v1/macro/status` → `vix_bypass: false`, `vix_bypass_banner: null` (current prod state: F+E active, B inactive)

**Smoke test `[DONE]`** 2026-08-07 dev `:8507` — API v1.10.7; `GET /macro/status` → `vix_bypass: false`, `vix_bypass_banner: null`; `pytest` 761 passed; `smoke-test-apis.sh` PASS. **Prod `[PENDING]`** — merge + nightly + API restart.

---

## 2026-08-07 — Sentiment Layer 1–4 sidebar detail panels + regime block

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; re-run `run_ssi_daily.py`; Nuxt rebuild.

| Area | Files |
|------|--------|
| Regime block (Layer 4) | `src/sentiment_superindex/engine/regime_block.py`, `src/sentiment_superindex/engine/positioning.py` |
| Spark history API | `api/services/reports_service.py` |
| Tests | `tests/test_ssi_regime_block.py`, `tests/test_sentiment_spark_data.py` |
| Nuxt UI | `MindwealthUI_Vue/pages/sentiment.vue`, `components/sentiment/SentimentLayerDetail.vue`, `components/sentiment/SparkLine.vue`, `server/utils/sentiment-mapper.ts`, `types/api.ts` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` after merge so `positioning.json` includes `regime`.

**Smoke test `[DONE]`** 2026-08-07 dev `:8507` — `GET /analytics/sentiment/layers` → `regime.size_mult=1.2`, `spark_data.layer1` length 60; Nuxt `:8514` rebuilt + `mindwealth-ui-dev` active; sidebar L1–L4 panel switch pending manual UI click check.

---

## 2026-08-12 — Row 46 staleness calibration complete (per-signal penalties + margin debt)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; `run_ssi_daily.py`.

| Area | Files |
|------|--------|
| Caps + per-signal penalties | `macro_intelligence/SSI_CONFIG.yaml`, `src/sentiment_superindex/config.py`, `data/staleness.py`, `engine/superindex.py` |
| Margin debt fetch | `src/sentiment_superindex/data/margin_debt_pull.py`, `data/pull_all.py` |
| Test 21 + tests | `analysis/staleness_decay_study.py`, `tests/test_ssi_staleness.py`, `tests/test_margin_debt_pull.py`, `docs/ssi_validation/21_staleness_decay.md` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` after merge.

**Smoke test `[PENDING]`:** stale AAII at 2d → weight_multiplier 1.0 (no penalty); stale COT FM at 7d → 0.18; CNN &gt;3d dropped.

**Ahil `[PENDING]`** rows 32/65 portfolio re-run after CNN/HY OAS (not blocking Row 46 code).

---

## 2026-08-07 — SSI staleness calibration (MAX_STALE_DAYS 8/3/30 + Test 21)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; re-run `run_ssi_daily.py`.

| Area | Files |
|------|--------|
| Staleness caps | `macro_intelligence/SSI_CONFIG.yaml`, `src/sentiment_superindex/config.py` |
| Test 21 study | `src/sentiment_superindex/analysis/staleness_decay_study.py`, `scripts/run_ssi_validation_suite.py` |
| Tests / docs | `tests/test_ssi_staleness.py`, `docs/ssi_validation/21_staleness_decay.md` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` after merge so live scoring uses weekly=8, daily=3, monthly=30.

**Smoke test `[PENDING]`:** AAII 6d stale still carries (penalty); 9d dropped. CFTC 7d stale carries. CNN missing &gt;3d dropped.

**Deferred `[DONE]` 2026-08-12:** Per-signal `weight_penalty_by_signal` wired (Test 21 values). Rohit sign-off still needed before prod cutover.

---

## 2026-08-07 — SSI staleness calibration (MAX_STALE_DAYS 8/3/30 + Test 21) — superseded by 2026-08-12 Row 46 complete entry above

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; Nuxt rebuild.

| Area | Files |
|------|--------|
| Staleness meta | `src/sentiment_superindex/engine/positioning.py`, `src/sentiment_superindex/data/cftc_patterns.py` |
| Shared freshness util + component | `MindwealthUI_Vue/utils/signal-freshness.ts`, `MindwealthUI_Vue/components/SignalFreshnessAnnotation.vue` |
| Sentiment mapper + detail UI | `MindwealthUI_Vue/server/utils/sentiment-mapper.ts`, `MindwealthUI_Vue/components/sentiment/SentimentLayerDetail.vue`, `MindwealthUI_Vue/types/api.ts` |
| Runic variables notes | `MindwealthUI_Vue/utils/macro-variables.ts` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` so `inputs_meta.*` includes `max_stale_days` and `layer3_cftc.release_date`.

**Smoke test `[DONE]` 2026-08-12:** Nuxt `npm run build` PASS; `SentimentLayerDetail` renders `SignalFreshnessAnnotation` on tiles with `freshness` from mapper.

**Dev deploy `[DONE]` 2026-08-12:** `mindwealth-api-dev` + `mindwealth-ui-dev` restarted; `smoke-test-apis.sh` PASS; `GET /api/v1/macro/sentiment/positioning` returns `inputs_meta.layer1.*.max_stale_days` and `layer3_cftc.release_date`. Browser visual check on Sentiment tiles `[PENDING]` (human).

---

## 2026-08-07 — SSI layer detail scoring transparency (z / weight / contribution)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; Nuxt rebuild.

| Area | Files |
|------|--------|
| Superindex scoring | `src/sentiment_superindex/engine/superindex.py` |
| Tests | `tests/test_ssi_superindex.py` |
| Vue mapper | `MindwealthUI_Vue/server/utils/sentiment-mapper.ts` |
| API docs | `docs/mindwealth-api-docs/services/analytics/endpoints/get-sentiment-layers.md` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` so `positioning.json` includes `contribution` + `effective_weight` on each component.

**Smoke test `[DONE]`** 2026-08-07 dev `:8507` — `GET /analytics/sentiment/layers` → `aaii_spread.contribution=0.0374`, `effective_weight=0.4364`, contributions sum to `layer1.score=0.0177`; API v1.10.6; `pytest` SSI/sentiment 29/29; full suite 759 passed (1 flaky `test_ssi_regime_block` in full run, passes isolated); `smoke-test-apis.sh` PASS; `run_ssi_daily.py` refreshed `positioning.json`; Nuxt `:8514` rebuilt + `mindwealth-ui-dev` active.

---

## 2026-08-07 — Layer 3 CFTC pattern flags (display + Overwatch, not sizing)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; Nuxt rebuild.

| Area | Files |
|------|--------|
| CFTC patterns | `src/sentiment_superindex/data/cftc_patterns.py`, `gross_net_flag.py`, `cftc_ssi.py` |
| Positioning + API | `src/sentiment_superindex/engine/positioning.py`, `api/services/reports_service.py`, `api/services/analyst_service.py` |
| Tests | `tests/test_cftc_patterns.py`, `tests/test_layer3_flags.py` |
| Nuxt | `MindwealthUI_Vue/server/utils/sentiment-mapper.ts`, `pages/sentiment.vue`, `constants/regime-strip.ts`, `server/api/overwatch.get.ts`, `composables/useOverwatch.ts`, `components/analyst/*`, `types/api.ts` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` so `positioning.json` / `ssi.db` include `squeeze_setup`, `liquidity_exit`, `gross_net_divergence_active` on `layer3_cftc`.

**Smoke test `[PENDING]`:** `GET /analytics/sentiment/layers` → `layer3_flags.liquidity_exit` true when RM&lt;30 &amp; FM&gt;60; Sentiment page shows gold banner + Layer 3 ACTIVE rows; Overwatch MACRO tab shows `sentiment_warning` CFTC alert. Thresholds unvalidated until Rohit grid sign-off.

**🚫 `[MERGE-BLOCKER]` (added 2026-08-17)** — **do not promote this block to prod.** Sign-off is **HELD** on both patterns: §6 of `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260811.md` is unsigned, and the wired values (`CONFIG.yaml:344-345` — squeeze FM&lt;20/RM&gt;45, liquidity RM&lt;30/FM&gt;60) are the cells the 11 Aug re-run scores at **negative mean−median gap** (FM&lt;20/RM&gt;45 = −1.99% at 12w, i.e. market beta). Prod is currently clean (`cftc_patterns.py` absent from the prod clone), so the exposure only opens on merge + the `run_ssi_daily.py` PROD-ACTION above. Either hold the whole block, or merge the code with the pattern detector feature-flagged off until Rohit signs §6.

---

## 2026-08-04 — CFTC fm_pctile true rank audit (docstrings + tests)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`.

| Area | Files |
|------|--------|
| Percentile engine | `src/macro_intelligence/engine/percentiles.py` |
| CFTC pull (diagnostic helper + docstrings) | `src/macro_intelligence/data/cftc_pull.py` |
| Tests | `tests/test_macro_percentiles.py` |

**Notes:** No formula change — `_rolling_pctile()` already used true `percentile_rank()`. This batch adds explicit docstrings, `describe_cftc_pctile_window()` diagnostic, and regression tests (rank ≠ min–max under outliers).

**Smoke tests:** `[DONE]` 2026-08-07 — `pytest tests/test_macro_percentiles.py` 11 passed; full suite 753 passed; `smoke-test-apis.sh` PASS on `:8507`.

---

## 2026-08-04 — Layer 1 `pct_above_200dma` history contamination fix

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`.

| Area | Files |
|------|--------|
| SSI metadata | `src/sentiment_superindex/engine/positioning.py` |
| Tests | `tests/test_ssi_display_rounding.py` |

**`[PROD-ACTION]`** After deploy on prod host:
```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI
python scripts/rebuild_ssi_history.py          # ~32 min; recomputes 3,173 dates
sqlite3 macro_intelligence/data/ssi/ssi.db \
  "DELETE FROM ssi_daily WHERE json_extract(payload_json, '\$.layers.layer1.components.pct_above_200dma') IS NOT NULL;"
python scripts/run_ssi_daily.py
```

**Smoke test `[PENDING]`:**
- `GET /api/v1/analytics/sentiment/layers` → `inputs_meta.layer1` has no `pct_above_200dma`; `inputs.layer2.pct_above_200dma` populated.
- `ssi.db`: zero rows with `pct_above_200dma` in `layers.layer1.components`.

**Retroactive warning:** All `layer1_score` / composite percentiles derived from pre-fix `ssi.db` history were inflated by 200DMA in Layer 1 (~mean |Δ| 0.10 on layer1).

---

## 2026-08-04 — SSI VERIFY pointers 1–5 (completion plan)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; rebuild/restart Nuxt prod.

| Area | Files |
|------|--------|
| API / SSI | `src/sentiment_superindex/engine/layer2.py`, `positioning.py`, `data/cftc_patterns.py`, `data/cftc_ssi.py`, `macro_intelligence/data/cftc_pull.py`, `macro_intelligence/CONFIG.yaml`, `api/services/macro_service.py`, `api/services/analyst_service.py`, `tests/test_ssi_layer2.py`, `tests/test_cftc_patterns.py`, `tests/test_positioning_cftc_meta.py`, `tests/test_ssi_display_rounding.py` |
| Nuxt (separate repo) | `MindwealthUI_Vue/server/utils/sentiment-mapper.ts`, `utils/signal-freshness.ts`, `utils/macro-variables.ts`, `components/runic/MacroSsiPanel.vue`, `components/runic/RunicBriefPanel.vue`, `types/api.ts`, `server/utils/runic-mappers.ts` |
| API docs | `docs/mindwealth-api-docs/changelog.md`, `services/analytics/endpoints/get-sentiment-layers.md` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` after API deploy (refreshes `ssi_multiplier` from 6-gate sizing + CFTC pattern fields in `positioning.json` / `ssi.db`).

**Smoke tests `[DONE]` 2026-08-04 (dev):**
- pytest targeted SSI: 64 pass; **full suite: 753 passed, 2 skipped**
- `smoke-test-apis.sh`: PASS (dev `:8507` version **1.10.5**, conviction_store isolated)
- Live `GET /analytics/sentiment/layers`: 6 gate keys (no dbmf/cnn); `layer3_cftc.data_freshness` + `inputs_meta.layer3_cftc` present; L2 `UNCONFIRMED` / mult `0.8` from 6-gate sizing
- Live `GET /macro/ssi/summary`: `layer2_gate_label` + 6-gate `inputs` keys
- `run_ssi_daily.py` refreshed `positioning.json` + `ssi.db`
- Nuxt: `mindwealth-ui-dev` restarted (prior `npm run build` OK)
- **Note:** `nh_nl_ratio` raw/norm `null` on 2026-08-04 live payload (upstream series gap — pre-existing data, not deploy regression)

**Smoke tests `[PENDING]` (prod):** Sentiment page COT two lines; MacroSsiPanel `layer2_gate_label`; `GET /analytics/sentiment/layers` JSON shape on `:8506`.

**Google Sheet:** rows C67–C71 — update to Completed pending explicit user OK to write sheet.

---

## 2026-08-04 — SSI Layer 2 directional gate counts (CRITICAL)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; rebuild/restart Nuxt.

| Area | Files |
|------|--------|
| API / SSI | `src/sentiment_superindex/engine/layer2.py`, `positioning.py`, `api/services/reports_service.py`, `tests/test_ssi_layer2.py`, `tests/test_sentiment_layers_gate_votes.py` |
| Nuxt (separate repo) | `MindwealthUI_Vue/server/utils/sentiment-mapper.ts` |

**`[PROD-ACTION]`** `python scripts/run_ssi_daily.py` (or rely on API `_ensure_layer2_gate_votes` backfill on next `GET /analytics/sentiment/layers`).

**Smoke test `[DONE]`** 2026-08-04 dev `:8507` — `GET /analytics/sentiment/layers` returns `layer2_gate_conf_long=3`, `layer2_gate_conf_short=0`, `layer2_gate_direction=LONG_CONFIRMED`, `layer2_gate_label` set; `pytest tests/test_ssi_layer2.py tests/test_sentiment_layers_gate_votes.py` 8/8; full suite 753 passed; `smoke-test-apis.sh` PASS; Nuxt `:8514` rebuilt + `mindwealth-ui-dev` active.

---

## 2026-08-04 — NH Share gate row shows z-score not raw share

`[DONE]` 2026-08-04 — Nuxt rebuild + `mindwealth-ui-dev` restart (`MindwealthUI_Vue`). Backend gate logic unchanged.

| Area | Files |
|------|--------|
| Nuxt | `MindwealthUI_Vue/server/utils/sentiment-mapper.ts` — norm-gated Layer 2 rows display `norm` (aligned z) so badge direction matches printed value |
| Tests | `tests/test_ssi_layer2.py` — nh_nl raw-high/norm-negative → bearish gate |

**Smoke test `[DONE]` 2026-08-04:** Live API `nh_nl_ratio` gate `raw=0.571`, `norm=-0.598`, `signal=bearish`. Post-rebuild `mapSentimentLayers()` → NH Share row **`-0.60 ✓ bearish`** (not `+0.57 ✓ bearish`). Build `.output/server/index.mjs` 2026-08-04T09:33:30Z; `mindwealth-ui-dev` active on `:8514`.

---

## 2026-08-04 — SSI partial layer signal coverage UI

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; rebuild/restart Nuxt (`mindwealth-ui-dev` or prod UI service).

| Area | Files |
|------|--------|
| API / SSI | `src/sentiment_superindex/engine/positioning.py`, `tests/test_ssi_superindex.py` |
| Nuxt (separate repo) | `MindwealthUI_Vue/server/utils/sentiment-mapper.ts`, `pages/sentiment.vue`, `types/api.ts` |

**`[PROD-ACTION]`** After API deploy: `python scripts/run_ssi_daily.py` so `positioning.json` includes `layers.*.signal_coverage`.

**Smoke test `[DONE]`** 2026-08-04 dev `:8507` — `GET /analytics/sentiment/layers` → `positioning.layers.layer1.signal_coverage.weights_renormalized=true`, `available_count=3`, `configured_count=4` (today `naaim_exposure` expired, not put/call); `run_ssi_daily.py` refreshed `positioning.json`; `pytest` SSI/sentiment 17/17 + API 174/174; `smoke-test-apis.sh` PASS; Nuxt `:8514` rebuilt + `mindwealth-ui-dev` active.

---

## 2026-08-02 — Conviction Engine Fixes v2 (bank/hardware business types, coverage-incomplete gate, FS-score slice rebuild, CRM bug fix)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. Pure application code, **no new `.env`/secrets/config needed**. After merge, prod's existing `conviction_store/*.json` records will keep using their old `business_type`/`fs_score`/`valuation_tax` values until each ticker's next full recalculation — run the classification-only pass (cheap) or a full universe recalc (thorough) as a `[PROD-ACTION]` follow-up:

```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI
# Cheap option: classify-only, auto-queues full recalc ONLY for tickers that flip into
# bank / high_margin_hardware / coverage_incomplete (see item 12 of the plan):
.venv/bin/python scripts/run_universe_classification_pass.py
# Thorough option: full recalc for every ticker (also picks up the FS-score-slice
# rebuild, the growth-fragility/floor bugfix, and adjusted-EPS for ALL tickers, not
# just the 3 flipped buckets — recommended once, to fully retire the pre-fix formulas
# universe-wide; the classification pass alone leaves non-flipped tickers on the old
# FS-score/valuation-tax numbers until their own natural recalc cadence):
.venv/bin/python scripts/update_conviction_fundamentals.py --mode full --include-existing-records
```

| Path | Notes |
|------|-------|
| `src/conviction_engine/models.py` | **modified** — `BANK`/`HIGH_MARGIN_HARDWARE` business types, `KNOWN_BUSINESS_TYPES`, new record fields, `SignalModification.coverage_incomplete` |
| `src/conviction_engine/scoring.py` | **modified** — bank/hardware detection + valuation-tax substitutions, universal floor/fragility bugfixes, rebuilt `fs_score_breakdown()`, `coverage_incomplete` hard gate, KR/JP/CN undefined yield-trap thresholds |
| `src/conviction_engine/engine.py` | **modified** — wires all of the above into `daily_update()`/`full_recalculation()`/`modify_signal()`/`run_daily_universe()` |
| `src/conviction_engine/agent_dims.py` | **modified** — G2 source exclusion for hardware/semi sector, new deal-delay agent, TAM three-tier sourcing prompt |
| `src/conviction_engine/capital_allocation.py` | **modified** — standalone buyback-suspension/dividend-cut tiered penalty flags |
| `src/conviction_engine/fundamentals_enriched.py` | **modified** — bank/hardware fundamentals fetch, capital-return flags wiring, adjusted-EPS wiring, Tier 2 non-US PE-history fallback wiring |
| `src/conviction_engine/fundamentals.py` | **modified** — new classification-only universe diff pass (`classify_universe_diff`/`run_universe_classification_pass`) |
| `src/conviction_engine/bq_scoring.py` | **modified** — `score_deal_delay_risk()` prefers live agent detail over legacy binary flag |
| `src/conviction_engine/pe_history_core.py` | **modified** — `reconstruct_quarterly_eps_from_net_income()` Tier 2 fallback |
| `src/conviction_engine/bank_valuation.py` | **new** — efficiency-ratio margin quality, equity/assets balance sheet, P/TBV-vs-ROE valuation tax + FS slice |
| `src/conviction_engine/adjusted_eps.py` | **new** — trailing effective-tax-rate adjusted EPS + materiality-gated adjusted PE |
| `src/conviction_engine/tam_sourcing.py` | **new** — SEC XBRL `RevenueRemainingPerformanceObligation` Tier 1 TAM fetch |
| `scripts/run_universe_classification_pass.py` | **new** CLI — see prod-action commands above |
| `src/pages/conviction_engine_page.py` | **modified** — FS-cap/yield-trap breakdown display + agentic-dimension sourcing transparency (Streamlit UI, dev-only tool, no prod-user-facing impact) |
| `api/schemas/conviction.py` | **modified** — `SignalModificationResponse.coverage_incomplete` field |
| `docs/instruction_docs/conviction_engine_issues/conviction_fixes_decisions.md` | **new** — decisions/rationale log, docs only |
| `tests/test_conviction_engine_v2_fixes.py` | **new** — 49 tests |
| `tests/test_conviction_engine.py` | **modified** — 1-field fixture fix (`test_fs_cap_differs_by_timeframe`) |

**Parth's Vue frontend (separate repo, not in this migration's scope but flagged for him):** new `COVERAGE INCOMPLETE` verdict string needs a color/label case; `yield_trap_breakdown.fired` vs `.watching` and `run_daily_universe()`'s `yield_trap_watching` alert-map flag are now available to reconcile the Yield-Traps panel's count-vs-list display; `fs_cap_breakdown`/`valuation_tax_breakdown` are on every record returned by `GET /conviction/tickers/{ticker}` for the Engine Layers click-through panels shown in `engine_layers_spec.html`.

**Smoke test `[DONE]` 2026-08-02:** dev `:8507` — `smoke-test-apis.sh` all PASS; `GET /conviction/tickers/JPM` shows `business_type=bank` + `bank_ptbv_detail`; `POST /conviction/signals/evaluate` on `BRK-B` returns `COVERAGE INCOMPLETE` + `coverage_incomplete=true`; `GET /conviction/alerts/daily` includes `coverage_incomplete`/`yield_trap_watching` flags. Full dev recalc already run: 195/195, 0 errors.

---

## 2026-08-02 — Layer 2 gate votes (McClellan confirm badge)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; `scripts/run_ssi_daily.py`; Nuxt rebuild + restart `mindwealth-ui-dev`.

| Path | Notes |
|------|-------|
| `src/sentiment_superindex/engine/layer2.py` | `evaluate_layer2_gates()` — 6-input gate votes |
| `src/sentiment_superindex/engine/positioning.py` | `inputs.layer2_gate_votes`, `layer2_gate_confirmed_count` |
| `api/services/reports_service.py` | `_ensure_layer2_gate_votes()` backfill when positioning.json stale |
| `macro_intelligence/SSI_CONFIG.yaml` | `layer2.gate_z_min: 0.5` |
| `tests/test_ssi_layer2.py` | Gate vote regression (McClellan included) |
| `tests/test_sentiment_layers_gate_votes.py` | API backfill regression |
| `MindwealthUI_Vue/server/utils/sentiment-mapper.ts` | Inline ✓/✗ on all 6 Layer 2 rows; NH label → `NH Share (NH/(NH+NL))` |
| `docs/mindwealth-api-docs/services/analytics/endpoints/get-sentiment-layers.md` | Field reference for gate votes |

**Smoke:** `[DONE]` 2026-08-02 dev `:8507` — `GET /analytics/sentiment/layers` returns `layer2_gate_votes` length 6 (`mcclellan` … `pct_above_200dma`), `layer2_gate_confirmed_count=3`; `pytest tests/test_sentiment_layers_gate_votes.py` 4/4; `smoke-test-apis.sh` PASS; Nuxt `:8514` rebuilt + `mindwealth-ui-dev` active.

---

## 2026-08-04 — Weekly staleness cap 5→10 (Super Sentiment unavailable fix)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; rerun `scripts/run_ssi_daily.py`.

| Path | Notes |
|------|-------|
| `macro_intelligence/SSI_CONFIG.yaml` | `staleness.max_stale_days.weekly` **5 → 10** |
| `src/sentiment_superindex/config.py` | Default `MAX_STALE_DAYS["weekly"]` **10** |
| `src/sentiment_superindex/engine/positioning.py` | `_layer3_display_value()` CFTC snapshot fallback |
| `tests/test_ssi_staleness.py` | CFTC 7d carry regression; align weekly ffill 10d |

**Smoke test `[DONE]`** 2026-08-04 dev `:8507` — `GET /analytics/sentiment/layers` → `layer3.cftc_fm_net=-302372`, `naaim_exposure=79.7`; `mapSentimentLayers()` 0 unavailable; `pytest test_ssi_staleness test_sentiment_layers_gate_votes` 13/13; `smoke-test-apis.sh` PASS; `mindwealth-api-dev` restarted.

---

## 2026-08-04 — SSI staleness policy wired to live scoring (MAX_STALE_DAYS / STALE_WEIGHT_PENALTY)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; rerun `scripts/run_ssi_daily.py`.

| Path | Notes |
|------|-------|
| `macro_intelligence/SSI_CONFIG.yaml` | New `staleness.max_stale_days` (weekly **10** / daily 1 / monthly 25) + `weight_penalty: 0.8` |
| `src/sentiment_superindex/config.py` | `MAX_STALE_DAYS`, `STALE_WEIGHT_PENALTY`, `SSI_INPUT_CADENCE`, `staleness_policy()` |
| `src/sentiment_superindex/data/staleness.py` | **new** — `observation_as_of`, `effective_input_weights` |
| `src/sentiment_superindex/engine/superindex.py` | Live scoring uses staleness caps + weight penalty |
| `src/sentiment_superindex/data/alignment.py` | Cadence-aware default ffill limits from config |
| `src/sentiment_superindex/data/pull_all.py` | `values_as_of` aligned to staleness policy |
| `tests/test_ssi_staleness.py` | **new** regression (monthly 25d, AAII penalty renorm) |

**Smoke test `[PENDING]`:** `build_superindex(today)` → stale AAII mid-week shows `signal_coverage.stale` includes `aaii_spread` and `effective_weights.aaii_spread` < nominal 0.30; monthly `align_to_daily(..., cadence="monthly")` carries 25 rows not 5.

---

## 2026-08-04 — Put/Call Layer 1 restore + spec weights (30/35/20/15)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; rerun SSI daily; rebuild Nuxt UI.

| Path | Notes |
|------|-------|
| `src/sentiment_superindex/data/put_call_pull.py` | **new** — CBOE total P/C CSV + CNN gap fill; 10-week EMA |
| `macro_intelligence/data/ssi/put_call_ema.csv` | **new** runtime cache (commit or bootstrap on deploy host) |
| `macro_intelligence/data/ssi/put_call_ratio_raw.csv` | **new** raw cache |
| `macro_intelligence/SSI_CONFIG.yaml` | `put_call_ema` in layer1; `layer1_input_weights` 30/35/20/15 |
| `src/sentiment_superindex/data/pull_all.py` | `fetch_put_call_ema()` |
| `src/sentiment_superindex/engine/superindex.py` | Spec-weight Layer 1 composite + `signal_coverage` |
| `macro_intelligence/DATA_SOURCES.yaml` | `PUT_CALL_EMA` var |
| `tests/test_put_call_pull.py`, `tests/test_ssi_superindex.py` | Regression incl. missing-P/C renormalization |
| `MindwealthUI_Vue/server/utils/sentiment-mapper.ts` | Layer 1 header "N of 4 signals"; Put/Call row always shown |

**Smoke test `[PENDING]`:** `GET /api/v1/analytics/sentiment/layers` → `positioning.layers.layer1.components.put_call_ema.raw` populated; `signal_coverage.available_count == 4`; Sentiment Layer 1 header not "3 weekly inputs".

**Smoke test `[DONE]`** 2026-08-04 dev `:8507` — `put_call_ema.raw` ≈ 0.766; `signal_coverage.configured_count=4`; `nominal_weights` 30/35/20/15; `pytest tests/test_ssi_superindex.py tests/test_put_call_pull.py tests/test_ssi_staleness.py` 20/20; full `pytest tests/` 753 passed; `smoke-test-apis.sh` PASS (dev v1.10.5). NAAIM may show `expired` when `stale_days > 5` (weekly cap) — separate staleness policy, not Put/Call fetch failure.

---

## 2026-08-02 — AAII weekly cadence metadata (Sentiment Layer 1)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`; deploy Vue `ui-dev` for label change.

| Path | Notes |
|------|-------|
| `src/sentiment_superindex/engine/positioning.py` | New `inputs_meta.layer1` (`cadence`, `as_of`, `schedule_et`, `stale_days`, AAII `source`) |
| `tests/test_ssi_display_rounding.py` | Regression for AAII weekly `as_of` |
| `MindwealthUI_Vue/server/utils/sentiment-mapper.ts` | Layer 1 sub-label: `Weekly (Thu) · as of YYYY-MM-DD` instead of `Live` |

**`[PROD-ACTION]`** After deploy: `python scripts/run_ssi_daily.py` to refresh `positioning.json` with `inputs_meta`.

**Smoke test `[PENDING]`:** `GET /api/v1/analytics/sentiment/layers` → `positioning.inputs_meta.layer1.aaii_spread.cadence == "weekly"`, `as_of` is latest Thursday; Sentiment page AAII row sub-label shows `Weekly`, not `Live`.

---

## 2026-08-02 — Move % Above 200DMA to SSI Layer 2

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. SSI layer grouping fix; rerun SSI daily job after deploy so `positioning.json` reflects new layer components.

| Path | Notes |
|------|-------|
| `macro_intelligence/SSI_CONFIG.yaml` | `pct_above_200dma` moved layer1 → layer2 |
| `src/sentiment_superindex/engine/superindex.py` | `DEFAULT_LAYER_INPUTS` layer assignment |
| `src/sentiment_superindex/engine/positioning.py` | Display inputs bucket `inputs.layer2` |
| `macro_intelligence/DATA_SOURCES.yaml` | `PCT_ABOVE_200DMA.system` → `ssi_layer2` |
| `docs/mindwealth-api-docs/services/analytics/endpoints/get-sentiment-layers.md` | Example payload |
| `tests/test_ssi_superindex.py` | Layer assignment regression |
| `tests/test_ssi_display_rounding.py` | Display bucket regression |

| `api/main.py` | `API_VERSION` → `1.10.3` |
| `docs/mindwealth-api-docs/changelog.md` | v1.10.3 layer-assignment fix note |
| `docs/mindwealth-api-docs/openapi/mindwealth-v1.json` | Regenerated |

**`[PROD-ACTION]`** After deploy: `python scripts/run_ssi_daily.py` (or wait for cron) to refresh `macro_intelligence/output/positioning.json`.

**Smoke test `[DONE]`** 2026-08-02 dev `:8507` — `GET /analytics/sentiment/layers`: `pct_above_200dma` under `positioning.inputs.layer2` only (value 67.86); `positioning.layers.layer2.components.pct_above_200dma` populated; `pytest tests/test_ssi_superindex.py tests/test_ssi_display_rounding.py tests/test_sentiment_layers_gate_votes.py` 14/14; full `pytest tests/` 721 passed; `smoke-test-apis.sh` PASS (dev version 1.10.3).

---

## 2026-07-31 — Fix: chatbot pulls in wrong web "resistance" levels for signal queries

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. Chatbot/prompt-only; no new `.env` keys, no systemd or API route changes.

| Path | Notes |
|------|-------|
| `chatbot/agents/llm_router.py` | New `_INTERNAL_LEVEL_QUERY_RE` / `_WEB_ONLY_SIGNAL_RE` regexes + `apply_internal_level_override()` pure function; wired into `LLMRouter.route()` to force `needs_web_search=False` for entry/exit/target/stop/resistance/pivot/F-Stack queries unless genuine web-only wording (news/earnings/macro) is also present |
| `prompts/engine.py` | `ROUTER_SYSTEM` rule 8 added (internal-only for level/resistance/take-profit/stop-loss questions); new `SYNTHESIS_INSTRUCTIONS_LEVELS_GUARD` block, unconditionally wired into `build_synthesis_instructions()` |
| `chatbot/chatbot_engine.py` | `_TARGETS_STOP_QUERY_RE` widened (adds `resistance`, `support level`, `entry level`, `exit level`, `recent entry`, `recent exit`, `pivot`) |
| `chatbot/smart_data_fetcher.py` | Duplicate `_TARGETS_STOP_QUERY_RE` widened identically (kept in sync with the copy above) |
| `tests/test_llm_router_guardrails.py` | **new** — 13 tests (6 with subtests) covering the override, non-override cases, and both widened regex copies |

**`[DEV-ONLY]` / config note:** none — pure logic/prompt change, no dev-only shortcuts or hardcoded `:8507`-style URLs introduced.

**Prod runtime action needed:** none beyond the standard git merge + `prod-pull-and-restart.sh` (no new secrets, no DB/CSV migration).

**Smoke test `[DONE 2026-07-31, dev only]`:** Replayed Rohit's exact query "recent exit levels and entry levels for Google and NVDA" directly against `ChatbotEngine.smart_followup_query` on dev (real OpenAI + Tavily clients). Router log showed `conv=False internal=True web=False`, `route=INTERNAL`; response metadata `web_search_used=false`, `web_sources=[]` — no web search executed, so no web "Resistance Levels Context" section can appear. Fetched entry columns included `Targets (...)` and `Stop Loss (...)`. **`[PENDING]` re-run same smoke test on prod after this merge + restart** to confirm identical routing behavior there.

**Known unrelated blocker found during this smoke test (separate from this fix, also needs prod verification before/at cutover):** dev's `.env` `ANTHROPIC_API_KEY` / `CLAUDE_API_KEY` currently point at an Anthropic account with insufficient credit (`Your credit balance is too low to access the Anthropic API`), which blocks all chatbot final-answer generation in dev right now. Confirm prod's Anthropic key/account has available credit before relying on prod smoke-test output; if prod shares the same billing account this will also block prod chatbot answers until a human tops up/rotates the key.

---

## 2026-07-30 — Chatbot Signal Data Source labels on entry rows

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. Chatbot-only; no API route or systemd changes.

| Path | Notes |
|------|-------|
| `chatbot/smart_data_fetcher.py` | `Signal Data Source` column on entry rows; `build_signal_data_source_legend()` |
| `chatbot/chatbot_engine.py` | Legend injected into smart_query prompt |
| `chatbot/agents/synthesis_agent.py` | Legend injected into synthesis prompt |
| `tests/test_smart_data_fetcher_dates.py` | Updated tests |

**Smoke test `[PENDING]`:** Ask chatbot "outstanding signals for NVDA" — JSON context rows should include `Signal Data Source` field; legend block should state only `outstanding` = UI page.

---

## 2026-07-29 — Macro Regime System Fix-to-Spec Plan (HY OAS recalibration, CNN F&G evaluation, regime-history bridge)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. All-code/docs/data-recalibration change; no new runtime secrets or `.env` keys required. Safe to bundle with other pending `chatbot-dev` entries below.

**Context:** full plan implementation — see job status 2026-07-29 entry #7 and job status details same date for the complete breakdown. Three in-scope items: HY OAS proxy recalibration, HY-consumer proxy-tier audit, and a new historical regime-history API bridge for Ahil's backtest engine.

| Path | Notes |
|------|-------|
| `scripts/recalibrate_hy_oas_proxy.py` | **new** — one-off/rerunnable script that recalibrated all `PROXY`-tier `HY` rows in `runic.db` (`daily_readings` table) to the new VIX-amplified Model v2. **Already run against dev's `runic.db`** — this is a data-layer change, not a git-file merge in the usual sense. Prod's `runic.db` (or equivalent nightly-refreshed DB) needs this script run once against it too, or needs to inherit the recalibrated rows via whatever the normal `runic.db` sync/copy mechanism is — confirm with whoever owns the prod nightly-data refresh path before assuming a plain `git merge` covers this (the DB itself is very likely **not** tracked in git). |
| `src/macro_intelligence/output/regime_feed_export.py` | **new** — maintained regime feed module backing the new API endpoint |
| `api/routers/macro.py` | new `GET /macro/regime/history` route |
| `api/services/portfolio_service.py` | `_compute_ceiling` now returns `hy_tier`/`hy_is_proxy`; `hy_note` gets a `[PROXY: ...]` suffix when applicable — **additive fields only, no existing response field changed shape**, safe non-breaking merge |
| `src/macro_intelligence/engine/combo_detector.py` | docstring-only changes (documents 2 known HY-PROXY blind spots), **zero logic change** — trivially safe to merge |
| `src/portfolio_nav/four_book_engine.py` | 4 new standalone functions (`load_vix_mult_series`, `load_spx_trend_mult_series`, `load_hy_mult_series`, `load_full_ceiling_chain_series`) + docstring update; **not wired into any existing endpoint**, so zero behavior change to anything currently live |
| `tests/test_api_macro.py` | 2 new tests (`test_regime_history`, `test_regime_history_empty_range`) |
| `docs/ssi_validation/*.md` (4 new files), `docs/plans/*.md` (3 new files), `docs/MACRO_INTELLIGENCE_MASTER.md`, `docs/ssi_validation/data_gap_report_2026-06-06.md` | docs only |
| `docs/mindwealth-api-docs/services/macro/endpoints/get-regime-history.md`, `services/macro/README.md`, `changelog.md` (`v1.10.0`) | API docs — also mirrored to the separate `mindwealth-api-docs` GitHub repo per that repo's own publish step, not yet pushed there (only committed/updated in this working copy so far) |

**`[DEV-ONLY]` / config note:** none — no dev-only shortcuts, feature flags, or hardcoded `:8507`-style URLs introduced by this change.

**Two items intentionally NOT deployed anywhere yet (awaiting Rohit sign-off, tracked separately, not a deploy blocker for the rest):**
- `docs/plans/regime_source_of_truth_decision_2026-07-29.md` — `macro_regime_log_v2` is not yet designated the production regime source; new code ships tagged `regime_source="macro_regime_log_v2"` so this is safe to deploy either way.
- `docs/plans/multiplier_signoff_request_2026-07-29.md` — dimension-multiplier table ships tagged `multiplier_version="v1_illustrative_unsigned"`; no production code path consumes it yet (only the new history endpoint and the pre-existing Test 5 script), so this is also safe to deploy pending sign-off.

**Smoke tests** `[PENDING]`:
- `GET /api/v1/macro/regime/history?start=2020-01-01&end=2020-01-10` on prod returns 200 with 5-10 rows, each tagged `regime_source`/`multiplier_version`.
- `GET /api/v1/portfolio/nav` (or any endpoint touching `_compute_ceiling`) on prod still returns 200 with the existing response shape plus the new `hy_tier`/`hy_is_proxy` keys — confirm nothing downstream (Nuxt BFF) chokes on the two new keys.
- Confirm prod's `runic.db` `daily_readings` HY rows reflect the Model v2 recalibration (spot-check a known PROXY-era date, e.g. `2022-06-13`, for a wider/more-stressed raw value than the old flat-linear proxy) — **only after** the data-layer question above (script rerun vs DB sync) is resolved with the DB owner.

---

## 2026-07-31 — New Signals SIGNAL DATE timezone display fix (Nuxt BFF)

`[PENDING]` — rebuild + restart Nuxt UI on host (`MindwealthUI_Vue` separate repo)

| Path | Notes |
|------|--------|
| `MindwealthUI_Vue/utils/signals.ts` | `formatSignalDate()` — parse YYYY-MM-DD as calendar date, not UTC midnight |

**Smoke tests** `[PENDING]`:
- New Signals: header report date and SIGNAL DATE column show same trading day (e.g. both Jul 28 in US Eastern)
- Outstanding / All Signal tables show correct signal dates

---

## 2026-07-29 — Conviction page timestamp alignment (Nuxt BFF)

`[PENDING]` — rebuild + restart Nuxt UI on host (`MindwealthUI_Vue` separate repo)

| Path | Notes |
|------|--------|
| `MindwealthUI_Vue/server/utils/mindwealth-data.ts` | `loadConviction()` `asOf` now uses `loadMeta().data_updated_at.date` (matches top bar) instead of `max(last_daily_update, overlay date)` |

**Smoke tests** `[PENDING]`:
- On `/conviction`, top-bar date and regime-strip `SOURCE … as of YYYY-MM-DD` refer to the same trading day
- After conviction daily cron runs mid-day, strip date does not jump ahead of header until trade-store batch updates

---

## 2026-07-27 — Sizer `cross_function_exit`/`asset_class`/`status` fields + `_parse_signal_meta` interval fix (HANDOFF §7 / DATA_ISSUES §6, §11 gaps)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. Small, self-contained diff (2 service files + 2 test files) — does **not** need to be bundled with anything else, but note it lands on top of the still-`[PENDING]` 2026-07-22/24 entries below (all uncommitted on the same `chatbot-dev` tree as of this entry).

**Context:** analyzed `docs/instruction_docs/portfolio_page/PORTFOLIO_API_HANDOFF_02.md` + `PORTFOLIO_DATA_ISSUES.md` per user request. Confirmed prod (`:8506`) genuinely 404s on `/portfolio/nav`, `/portfolio/holdings`, `/signals/entries`, `/signals/exits` — this is the *real* remaining Overview blocker, but it's a deploy gap (all of it already exists on `chatbot-dev`, most from earlier uncommitted sessions), not a new code change. See job status details 2026-07-27 for the full analysis (incl. why `:8507` "Squid 503" doesn't reproduce, and why the legacy-vs-`d1_slots` position-count issue is a known Rohit-gated decision, not a bug). **This migration entry only covers the two small code fixes actually made in this pass.**

| Path | Notes |
|------|--------|
| `api/services/portfolio_service.py` | new `_ASSET_CLASS_LABELS`, `_asset_class_label()`, `_cross_function_conflict_tickers()`; `sized_row` (backs both `pnl_rows[]` and `clusters[].positions[]`) now carries `cross_function_exit`/`asset_class`/`status` |
| `api/services/portfolio_pipeline_service.py` | `_parse_signal_meta()` interval fallback fix — plain `"Interval"` column now checked (was only compound `"Interval, Confirmation Status"` / lowercase `"interval"`), fixes `implied_natural_exit_date` always being `null` on `/signals/reports/portfolio-risk/latest` |
| `tests/test_api_portfolio.py` | **new** — `test_sizer_pnl_rows_have_cross_function_asset_class_status`, `test_asset_class_label_mapping` |
| `tests/test_api_signals_surface.py` | **new** — `test_parse_signal_meta_reads_plain_interval_column` |

**`[DEV-ONLY]` / runtime secret:** none — no new env vars, no new files outside git.

**Regression `[DONE]` 2026-07-27:**
```bash
.venv/bin/python -m pytest tests/test_api_portfolio.py tests/test_portfolio_backend_engines.py tests/test_api_signals_surface.py -q
# 153 passed
.venv/bin/python -m pytest tests/ -q
# 585 passed, 2 skipped, 1 failed (test_d6_smoke.py — pre-existing, unrelated git-conflict-marker
# SyntaxError in /home/ubuntu/MindWealth/testing.py, a different repo, not touched by this change)
```

**Smoke test `[PENDING]` — run after deploy to `:8506`:**
```bash
curl -s -H "X-API-Key: $KEY" "http://127.0.0.1:8506/api/v1/portfolio/sizer?scenario=normal" \
  | python3 -c "import json,sys; r=json.load(sys.stdin)['pnl_rows'][0]; print(r['cross_function_exit'], r['asset_class'], r['status'])"
# expect: <bool> <non-empty str> Open|Blocked

curl -s -H "X-API-Key: $KEY" "http://127.0.0.1:8506/api/v1/signals/reports/portfolio-risk/latest?book_id=model" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print([op.get('implied_natural_exit_date') for c in d['cross_function_conflicts'] for op in c['open_positions']])"
# expect: at least some non-null dates (was unconditionally all-null before this fix)
```

**Overview unblock — DONE:** user asked to proceed with commit + push + merge + deploy. Committed the full accumulated `chatbot-dev` tree (279 files, commit `6bc1343e6`) and pushed `docs/mindwealth-api-docs` (`1026c45`, SSH `ahiliitb`). `git push origin chatbot-dev` initially failed (no HTTPS credential helper; SSH key `ahiliitb` lacks write access to canonical `divsum127/MindWealth_UI`). User supplied a GitHub PAT with write access; used it for a single one-off `git push https://<PAT>@github.com/divsum127/MindWealth_UI.git chatbot-dev` (never persisted to git config/remote) — succeeded (`a5b6a960f`). Merged `chatbot-dev` → `chatbot-prod` locally (clean, zero conflicts, commit `2d922fe3f`), pushed to `origin/chatbot-prod`, then ran `scripts/prod-pull-and-restart.sh` in the prod clone (`/home/ubuntu/uiv2/prod/MindWealth_UI`) — fast-forwarded to `2d922fe3f`, `pip install` (no new deps), `systemctl restart mindwealth-api.service` restarted cleanly. **Live-verified on prod (:8506):** `/health` ok + isolated conviction_store; `/portfolio/nav?book_id=model&book=base` now returns full payload (previously 404 — headline blocker closed); `/portfolio/sizer` carries `cross_function_exit`/`asset_class`/`status`; `/signals/reports/portfolio-risk/latest` resolves real `implied_natural_exit_date` values. `smoke-test-apis.sh` all `PASS`.

### Status: `[DONE]` — deployed to prod, live-verified 2026-07-27

---

## 2026-07-24 — FMP PE History Fix (replaces Macrotrends fallback, extends the 2026-07-22 "PE neutral" fix above)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. **Bundle with the still-pending 2026-07-22 "Fundamental Agent Update" entry above** — this depends on the same `engine.py`/`fundamentals_enriched.py`/`scoring.py` insufficient-history plumbing already staged there.

| Path | Notes |
|------|--------|
| `src/conviction_engine/pe_history_fmp.py` | **new** — `is_us_ticker()`, `fetch_pe_history_fmp()` (FMP `/stable/ratios` fetch, backoff, on-disk cache, `FMP_API_KEY` env-gated no-op) |
| `src/conviction_engine/fundamentals_enriched.py` | wire-in: calls FMP only when yfinance `insufficient_20y=True` + US ticker; tags `pe_history_meta.source` |
| `scripts/set_manual_pe_history.py` | **new** — non-US manual P/E entry CLI (CSV → `conviction_store/{TICKER}.json`, `source="manual"`) |
| `tests/test_pe_history_fmp.py` | **new** — 20 tests (module + wire-in, all mocked, no real network) |
| `tests/test_set_manual_pe_history.py` | **new** — 8 tests incl. full round trip through `daily_update`/`calculate_valuation_tax_components` |
| `.env.example` | **new placeholder** — `FMP_API_KEY=` (commented, with explanation) |

**`[DEV-ONLY]` / runtime secret — not in git:**
- `.env` (local, gitignored) has a commented `# FMP_API_KEY=` placeholder — **not a real key**. A real key must be provisioned separately by a human (free sign-up at financialmodelingprep.com) and added to **both** dev's and prod's `.env` — this is a brand-new runtime secret, not currently present anywhere.
- `conviction_store/pe_history_cache/` — new on-disk cache directory, created lazily on first successful FMP fetch. Not tracked in git (matches `conviction_store/` convention); safe to delete to force a re-fetch.

**`[PROD-ACTION]` at cutover:** add `FMP_API_KEY=` to prod `.env` once provisioned (see smoke test below); no systemd/service changes needed (module only activates on-demand from `full_recalculation`, not a new service).

**Regression `[DONE]` 2026-07-24:**
```bash
.venv/bin/python3 -m pytest tests/test_conviction_engine.py tests/test_api_conviction.py tests/test_pe_history_fmp.py tests/test_set_manual_pe_history.py -q
# 87 passed
.venv/bin/python3 -m pytest tests/ -q
# 560 passed, 2 skipped, 1 failed (test_d6_smoke.py — pre-existing, unrelated git-conflict-marker
# SyntaxError in /home/ubuntu/MindWealth/testing.py, a different repo, not touched by this change)
```

**Smoke test `[PENDING]` — blocked on `FMP_API_KEY` provisioning (human action required, not agent-completable):**
```bash
# 1. Confirm field-name assumption + basic connectivity against a real response:
.venv/bin/python3 -c "from src.conviction_engine.pe_history_fmp import fetch_pe_history_fmp; print(fetch_pe_history_fmp('PYPL', target_years=20))"
# expect: non-None dict, meta['source']=='fmp', meta['point_count']>0

# 2. Full recalc smoke test on PYPL + 2-3 other thin-history US names, confirm:
#    pe_history_meta.source == 'fmp', years_available up from ~0.5 to ~5 (free tier caveat:
#    insufficient_20y will likely STILL be True under PE_HISTORY_TARGET_YEARS=20 — expected,
#    not a bug, see plan's "Data source decision" caveat).
```

**Universe rollout `[PENDING]` — blocked on smoke test above + a business-provided priority non-US ticker list:**
- Once smoke test passes: full recalc across all 121 US tickers (single batch; well under FMP's 250-calls/day free-tier cap since FMP is only called for `insufficient_20y=True` tickers).
- Separately: get a prioritized list of ~15-20 non-US holdings from Rohit/Ahil, source P/E history per ticker from Gurufocus/TIKR/Screener.in, run `python scripts/set_manual_pe_history.py TICKER --csv path/to/pe_history.csv` for each.

**Open product decision carried over (unchanged from 2026-07-22 entry):** FMP's free tier is 5y EOD history, not 20-30y — this improves the worst cases but most tickers will still show `insufficient_20y=True` under the current `PE_HISTORY_TARGET_YEARS=20`. Shipped as the plan's "safe, additive" option; whether to lower the threshold (so a 5y FMP series drives a labeled lower-confidence percentile) or upgrade to FMP's paid Premium plan ($59/mo, true 20-30y) remains an open call for Rohit/Ahil. **Superseded below** — SEC EDGAR now sits ahead of FMP and gets most US tickers to ~15-19y for free with no key at all.

---

## 2026-07-24 — SEC EDGAR PE History pivot (supersedes FMP as primary fallback, same day as entry above)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. **Bundle with the still-pending 2026-07-22 "Fundamental Agent Update" and the FMP entry directly above** — same `fundamentals_enriched.py`/`engine.py`/`scoring.py` insufficient-history chain.

User explicitly asked for a free 20-30y solution after learning FMP's free tier caps at 5y. Researched + live-verified SEC EDGAR's own XBRL API (`data.sec.gov`) as the best free option: no key, no daily cap, ~17-19y real depth for large-caps (AAPL/MSFT to FY2007, NVDA to FY2008, PYPL to 2013). Now tried **before** FMP; FMP only runs if SEC returns nothing at all for a ticker.

| Path | Notes |
|------|--------|
| `src/conviction_engine/pe_history_core.py` | **new** — `compute_pe_history()`, `PE_HISTORY_TARGET_YEARS`, `PE_HISTORY_MAX_STORED_POINTS`, `_empty_pe_history_bundle()` extracted out of `fundamentals_enriched.py` (re-exported from there for backward compat) so `pe_history_sec.py` can reuse it without a circular import |
| `src/conviction_engine/pe_history_sec.py` | **new** — `get_cik_for_ticker()` (SEC bulk ticker map, cached), `build_quarterly_eps_series()` (first-filed dedup + Q4-plug reconstruction), `fetch_pe_history_sec()` (no API key needed, just a `User-Agent`) |
| `src/conviction_engine/fundamentals_enriched.py` | rewire: SEC EDGAR tried first when `insufficient_20y=True` + US ticker; FMP now only tried when SEC returns `None` outright |
| `tests/test_pe_history_sec.py` | **new** — 20 tests (dedup, Q4-plug math, CIK caching, mocked fetch paths, all no real network) |
| `tests/test_pe_history_fmp.py` | `TestFundamentalsEnrichedWireIn` rewritten (6 tests) to lock in SEC-first/FMP-only-on-`None` ordering |
| `.env.example` | **new optional var** — `SEC_EDGAR_USER_AGENT=` (module has a working built-in default; override recommended for prod so SEC has a real contact) |

**`[DEV-ONLY]` / runtime secret — not in git:**
- `SEC_EDGAR_USER_AGENT` is **optional** — unlike `FMP_API_KEY`, there is nothing to provision; the module works out of the box. Recommended to set a real contact email before high-volume/production use (SEC's own Fair Access policy asks for a real contact in the User-Agent, not a functional requirement).
- `conviction_store/pe_history_cache/{TICKER}_sec.json` — new cache files alongside the existing `{TICKER}.json` (FMP) ones in the same directory, created lazily. Not tracked in git; safe to delete individually to force a re-fetch for one ticker.

**`[PROD-ACTION]` at cutover:** optionally add `SEC_EDGAR_USER_AGENT=...` to prod `.env` with a real contact (not required — module works with its built-in default). No systemd/service changes needed.

**Regression `[DONE]` 2026-07-24:**
```bash
.venv/bin/python3 -m pytest tests/test_conviction_engine.py tests/test_api_conviction.py tests/test_pe_history_fmp.py tests/test_pe_history_sec.py tests/test_set_manual_pe_history.py -q
# 109 passed
.venv/bin/python3 -m pytest tests/ -q
# 581 passed, 2 skipped, 2 failed (both pre-existing/unrelated: test_d6_smoke.py's
# git-conflict-marker SyntaxError in /home/ubuntu/MindWealth/testing.py, a different repo;
# test_dominant_reason.py::test_live_f_e_reason_contract, a live-data-dependent
# macro_intelligence assertion unrelated to this change -- macro_intelligence/ untouched)
```

**Live smoke test `[DONE]` 2026-07-24 (manual, not part of automated suite — SEC needs no key so this was runnable immediately, unlike the FMP smoke test above):**
```bash
# Ran fetch_pe_history_sec() against the real data.sec.gov API with real yfinance price
# history for AAPL, PYPL, NVDA, MSFT. Results (years_available / eps_quarters):
#   AAPL 17.07y / 71q   PYPL 11.05y / 49q   NVDA 16.22y / 72q   MSFT 18.06y / 75q
# All still insufficient_20y=True under the strict 20y bar (real ceiling: XBRL only
# mandated from ~2009), but a dramatic improvement over the pre-fix yfinance baseline
# (~0.5-2y) and the FMP-only 5y cap.
```

**Universe rollout — dev `[DONE]` 2026-07-29, prod `[PENDING — requires human/ops action, not agent-executable]`:**
- **Dev**: ran `python scripts/update_conviction_fundamentals.py --mode full --include-existing-records --pe-history-report` — refreshed all 193 dev `conviction_store` records, zero fetch errors. 32 equities now carry ≥10y real P/E history (MSFT/ADBE/GS/JPM/MCD/NKE/ORCL/PG/UPS ~17y, AAPL 190pts, NVDA 178pts, PYPL 133pts). PYPL's original bug confirmed fixed on dev: `pe_hist_percentile` −3.0→0.0, `valuation_tax` −4.0→−1.0. One known remaining edge case: `SONY` (bare ticker misclassified as US by `is_us_ticker()`, but is a Japanese 20-F filer with no SEC XBRL EPS data — falls through to the old thin yfinance path, still shows the pre-fix bug pattern). See job-status-details 2026-07-29 entry for full root-cause.
- **Prod**: **NOT run, and cannot be run by an agent** — `conviction_store/` writes are explicitly forbidden runtime-data edits under the prod-clone repo rule (same category as `.env`/`secrets.toml`), regardless of how routine the action is. Prod is still on stale data (171/193 records predate the fix as of the 2026-07-29 status check). **Runbook for whoever runs it (human/ops, directly on the prod host):**
  ```bash
  cd /home/ubuntu/uiv2/prod/MindWealth_UI
  python scripts/update_conviction_fundamentals.py --mode full --include-existing-records --pe-history-report
  ```
  Sanity-check afterward: `PYPL.json`'s `pe_percentile_20y` should move off `100.0` and `valuation_tax` off `-4.0`, same shift verified on dev. Expect this to take several minutes with no console output until the batch completes (normal — network-bound on yfinance + SEC EDGAR calls per ticker, confirmed via live socket inspection during the dev run, not a hang).
- Non-US manual entry track unchanged/still blocked on a business-prioritized ~15-20 ticker list (see FMP entry above) — SEC EDGAR is US-GAAP only, doesn't help non-US tickers.

**Open caveat carried forward:** even with SEC EDGAR, most tickers will still show `insufficient_20y=True` under `PE_HISTORY_TARGET_YEARS=20` (real ceiling ~15-19y for large-caps that existed pre-2009, less for newer listings/spinoffs) — a genuine free 20-30y source does not exist for most companies (XBRL structured data simply didn't exist before ~2009). Whether to lower the threshold to better reflect what's actually achievable for free remains the same open product decision carried over from the previous two entries.

**New follow-up from the 2026-07-29 rollout:** `SONY`-style bare-ticker foreign filers silently fall through `is_us_ticker()`'s suffix heuristic and keep the pre-fix bug — needs either an explicit exception list in `is_us_ticker()` or manual-entry routing via `scripts/set_manual_pe_history.py`. Only 1 instance found in the current 193-ticker universe; not fixed in this pass.

---

## 2026-07-29 — SEC pre-2009 legacy-filing PE-history extension (EX-27 + Selected Financial Data; extends the SEC EDGAR entry directly above, same day)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. **Bundle with the SEC EDGAR pivot entry directly above and the still-pending 2026-07-22 "Fundamental Agent Update"** — same `fundamentals_enriched.py`/`engine.py`/`scoring.py` insufficient-history chain, this is an additive extension to `pe_history_sec.py`'s fetch path, not a separate system.

User was told even the best-covered dev tickers only reached ~17y from XBRL alone (XBRL only mandated from ~2009) and explicitly asked to research free alternatives for real 20-30y depth. Live-tested Alpha Vantage (30y depth, but free-tier ToS explicitly excludes investment-advisor/money-manager research use — rejected on legal grounds, not technical), Finnhub (paid-only for historical fundamentals), stockanalysis.com (5y free / 10y paid — worse than SEC already). User chose to invest in a pre-2009 EDGAR full-text extractor over the other 3 options (accept ceiling / pay vendor / Alpha Vantage commercial license).

| Path | Notes |
|------|--------|
| `src/conviction_engine/pe_history_sec_legacy.py` | **new** — `parse_ex27_annual_eps()` (1994-2001 tag-delimited Financial Data Schedule exhibit), `parse_selected_financial_data()` (Item 6 5-year comparative table, bridges 2001→XBRL start), `_list_all_10k_filings()` (paginated `submissions/CIK{cik}.json`), `fetch_legacy_annual_eps()` (orchestration, 365-day disk cache, 12-filing/ticker cap) |
| `src/conviction_engine/pe_history_core.py` | refactor: `compute_pe_history()` split into `_rolling_ttm_from_quarterly()` + `_pe_from_ttm_series()` (zero behavior change, existing tests pass unmodified); **new** `compute_pe_history_with_legacy_annual()` merges pre-2009 annual points (already TTM by construction) with the modern rolling-TTM series, legacy points restricted to strictly before modern coverage starts; **`PE_HISTORY_MAX_STORED_POINTS` raised 240→360** — needed so the deeper real coverage this extension produces isn't silently truncated back to a 20y stored/ranked window |
| `src/conviction_engine/pe_history_sec.py` | `_try_legacy_extension()` — called only when the XBRL-only bundle is still `insufficient_20y`; broad `try/except` so a legacy-parsing failure can never regress a ticker below its already-working XBRL-only result; tags `pe_history_meta.source = "sec_edgar+legacy"` when it contributes |
| `tests/test_pe_history_sec_legacy.py` | **new** — 32 tests (EX-27 parsing incl. zero-diluted fallback + bank-holding-co. variant, Selected Financial Data table parsing incl. accounting-change-line skip, SGML extraction, filing pagination, full orchestration — all network mocked) |
| `tests/test_pe_history_sec.py` | `TestLegacyExtension` (+4 tests) — gating logic in isolation |
| `tests/test_conviction_engine.py` | `TestPeHistoryWithLegacyAnnual` (+4 tests) — core merge function, incl. empty-series tz edge case and overlap dedup |

**`[DEV-ONLY]` / runtime — not in git:** no new env vars. New cache files `conviction_store/pe_history_cache/{TICKER}_sec_legacy.json` alongside the existing `{TICKER}_sec.json` (XBRL) cache files, created lazily, 365-day TTL (legacy filings never change). Not tracked in git; safe to delete individually to force a re-fetch for one ticker (relevant if a stale/empty cache is ever suspected — hit exactly this during development for MSFT, see job-status-details for the debugging story).

**`[PROD-ACTION]` at cutover:** none beyond the code merge — no new env vars, no systemd/service changes.

**Regression `[DONE]` 2026-07-29:**
```bash
.venv/bin/python3 -m pytest tests/test_conviction_engine.py tests/test_api_conviction.py tests/test_pe_history_fmp.py tests/test_pe_history_sec.py tests/test_pe_history_sec_legacy.py tests/test_set_manual_pe_history.py -q
.venv/bin/python3 -m pytest tests/ -q
# 627 passed, 2 skipped, 1 failed (pre-existing/unrelated: test_d6_smoke.py's
# git-conflict-marker SyntaxError in /home/ubuntu/MindWealth/testing.py, a different repo,
# first documented 2026-07-24/27)
```

**Live smoke test `[DONE]` 2026-07-29 (manual, real network against real SEC filings):**
```bash
# fetch_pe_history_sec() with the legacy extension active, real data.sec.gov + yfinance:
#   MSFT 18.08y -> 32.08y   JPM 17.06y -> 31.57y   GS 17.07y -> 26.67y (correctly stops
#   at GS's 1999 IPO)   PG 17.06y -> 32.08y   NKE 17.14y -> 31.16y
# PYPL (2015 spinoff, no pre-2009 filings exist): unchanged, no legacy contribution --
#   expected, not an error.
# Spot-checked MSFT FY1997 EX-27 EPS-DILUTED=2.63 against Microsoft's own contemporaneous
# IR figures -- exact match. Apparent EPS discontinuity across the 1996 2-for-1 split
# boundary confirmed to be the known split adjustment, not a parsing bug.
```

**Universe rollout — dev `[DONE]` 2026-07-29 (corrected after catching a stale-cache bug on the first pass), prod `[PENDING — requires human/ops action, not agent-executable]`:**
- **Dev**: ran `update_conviction_fundamentals.py --mode full --include-existing-records --pe-history-report`. **First pass reported only 5 extended tickers** (MSFT/JPM/GS/PG/NKE) — investigated because that suspiciously matched exactly the 5 tickers manually re-fetched during live validation minutes earlier, not a fresh universe-wide result. **Root cause**: `fetch_pe_history_sec()`'s on-disk XBRL cache (`{TICKER}_sec.json`, 80-day TTL) returns early on a cache hit, *before* reaching the new `insufficient_20y` → legacy-extension gate — 42 tickers still had valid unexpired caches from the 2026-07-24 rollout above, so the brand-new legacy code silently never ran for them (no error, identical `"status": "updated"` either way). **Fix**: `rm -f conviction_store/pe_history_cache/*_sec.json` (all 42; left `*_sec_legacy.json` alone, those cache immutable historical filing content) then reran the same command. **Corrected result**: 193/193 updated, 0 errors, **18 tickers** now `sec_edgar+legacy` — AAPL 31.83y, ADBE 31.67y, BAC 31.57y, CSCO 31.0y, CVS 31.57y, GS 26.67y, JPM 31.57y, MAR 25.58y, MCD 31.57y, MSFT 32.08y, MU 31.91y, NKE 31.16y, NVDA 27.49y, PFE 31.57y, PG 32.08y, SBUX 29.83y, UPS 26.58y, WMT 31.49y. `sufficient_20y_count` 0→18 (13.5%), `insufficient_20y_count` 133→115 (86.5%), "15-20y" bucket 22→9. `pe_percentile_20y` now populated for all 18 for the first time (e.g. AAPL 100.0, WMT 97.22, NVDA 95.39). PYPL unaffected as expected (`source=yfinance`, `0.57y`, `valuation_tax=-1.0` — already-fixed neutral value, unrelated SEC-empty-facts quirk documented above).
- **MANDATORY pre-step for prod, learned from the dev bug above**: before running prod's `full_recalculation`, run `rm -f conviction_store/pe_history_cache/*_sec.json` first if prod's `pe_history_cache/` directory already has any XBRL-era cache files in it (e.g. from a previous partial/earlier rollout) — otherwise prod will silently repeat the exact same false-negative first pass dev just hit. If prod has never run any PE-history rollout before, this is a no-op (empty/nonexistent dir) and can be skipped.
- **Prod**: **NOT run, and cannot be run by an agent** — same `conviction_store/` runtime-write restriction as the entry above. Full runbook:
  ```bash
  cd /home/ubuntu/uiv2/prod/MindWealth_UI
  rm -f conviction_store/pe_history_cache/*_sec.json   # see mandatory pre-step above
  python scripts/update_conviction_fundamentals.py --mode full --include-existing-records --pe-history-report
  ```
  Should run **after** this code is merged to `chatbot-prod`, in the same pass as (or immediately after) the still-pending XBRL-only rollout from the entry above — no need for prod to do two separate `full_recalculation` passes if both merges land together. Sanity-check: `sufficient_20y_count` in the `--pe-history-report` output should land near dev's 18/193 (13.5%), not 0 or 5 (the two "looks-plausible-but-wrong" numbers dev hit before the fix).

**Open caveat carried forward, refined:** the pre-2009 legacy extension helps specifically large-cap tickers that (a) existed and filed with the SEC before 2001-06-15 (EX-27 era) or before ~2009 (Selected Financial Data bridge), and (b) are already close to the 20y bar from XBRL alone — confirmed on dev at 18/193 tickers (13.5%), roughly in line with the ~20-30 candidate estimate from the previous entry. It does **not** help newer listings/spinoffs (PYPL, and most of the universe) — those remain capped at whatever their own IPO/spinoff date + XBRL start allows. A handful of long-tenured filers that intuitively should have qualified (AMD 15.59y, ORCL 17.16y, AVGO 8.74y) did not extend on this pass — not investigated further, flagged as a genuine open item (possibly the 12-filing/ticker cap in `fetch_legacy_annual_eps()`, possibly real gaps in their indexed filing history) rather than a repeat of the cache bug above (their caches were fresh-fetched in the corrected pass, same as the 18 that did extend). The "lower the 20y threshold" product decision from the previous two entries is now less urgent for the 18 tickers this extension reaches, but remains fully open for everyone else (86.5% of the dev universe is still `insufficient_20y`).

**New hard operational rule, added 2026-07-29 (applies to all future PE-history code changes, not just this one):** on-disk PE-history caches (`conviction_store/pe_history_cache/*_sec.json` and any future equivalents) are keyed only on data age (80-day TTL), not code version. Any change to fetch/computation *logic* must be paired with purging the relevant cache files before the next `full_recalculation`, or stale caches will silently serve results computed under the old logic with zero visible signal that anything is wrong (identical `"status": "updated"` in the output either way) — exactly what happened on this rollout's first pass.

---

## 2026-07-29 — Canada MJDS/IFRS PE-history extension for dual-listed TSX names (extends the two SEC EDGAR entries directly above, same day)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. **Bundle with the two SEC EDGAR entries directly above** — same `pe_history_sec.py`/`fundamentals_enriched.py` chain, purely additive (a new allowlist-gated code path, zero change to existing US-ticker behavior). No new env vars, no new runtime secrets.

User asked for a solution to close the PE-history gap for the ~86.5%-still-insufficient dev universe, most of which is non-US. Live research found 6 major TSX names (TD, RY, BNS, CNQ, TRI, BN) are dual-listed on a US exchange and file `40-F`/`6-K` with the SEC under the MJDS regime, with real `ifrs-full`-taxonomy EPS data SEC's API already serves — just never previously checked by this codebase (which only looked at `us-gaap` + `10-K`/`10-Q`).

| Path | Notes |
|------|--------|
| `src/conviction_engine/pe_history_sec.py` | **new**: `FOREIGN_PRIVATE_ISSUER_ALIASES` (manually-verified `{"TD.TO": {"sec_ticker": "TD", "currency": "CAD"}, ...}` allowlist — 4 entries: TD.TO/RY.TO/BNS.TO/CNQ.TO), `_fetch_foreign_private_issuer()`, `_build_annual_only_eps_series()` (for CNQ, which has zero quarter-duration facts), currency-aware `_fetch_concept_facts(..., taxonomy=, currency=)`, `_FPI_VALID_FORMS = {"40-F","40-F/A","6-K"}`, `_FPI_EPS_TAXONOMY_CONCEPTS` (ifrs-full diluted/basic). Checked *before* the `is_us_ticker()` gate in `fetch_pe_history_sec()` since `.TO` tickers otherwise fail that check immediately. |
| `src/conviction_engine/pe_history_core.py` | Minor: filter empty series before `pd.concat` in `compute_pe_history_with_legacy_annual()` (fixes a `FutureWarning` surfaced during this work's live validation; zero behavior change) |
| `src/conviction_engine/fundamentals_enriched.py` | Call-site gate: `if pe_bundle["meta"].get("insufficient_20y") and ticker and (is_us_ticker(ticker) or is_fpi_alias):` — without this, the alias list in `pe_history_sec.py` would exist but never be reached from the real pipeline (only from tests calling `fetch_pe_history_sec()` directly) |
| `tests/test_pe_history_sec.py` | **+11 tests**: `TestForeignPrivateIssuerAlias` (8 — quarterly path, annual-only path, diluted→basic fallback, currency-mismatch-returns-None, cache round-trip, non-aliased-`.TO`-ticker regression guard), `TestBuildAnnualOnlyEpsSeries` (3) |

**Deliberately NOT a blanket "any bare foreign ticker" rule** — SEC's ticker→CIK map has real collisions (bare "NA"/"SJ" resolve to unrelated OTC shell companies, not National Bank of Canada/Stella-Jones); every allowlist entry was individually name-verified via a live `companyconcept` fetch before being added. **TRI.TO/BN.TO deliberately excluded** despite having real SEC IFRS data — both report EPS in USD only but trade in CAD on the TSX, and this codebase has no FX-conversion capability yet (see PE-05 in job-status TODO for the follow-up if pursued).

**Regression `[DONE]` 2026-07-29:**
```bash
.venv/bin/python3 -m pytest tests/test_pe_history_sec.py -q   # 34 passed
.venv/bin/python3 -m pytest tests/ -q
# 637 passed, 2 skipped, 1 failed (pre-existing/unrelated: test_d6_smoke.py,
# passes standalone, zero references to pe_history/conviction_engine in that file)
```

**Live smoke test `[DONE]` 2026-07-29 (manual, real network against real SEC + yfinance):**
```bash
# fetch_pe_history_sec() with the Canada MJDS alias active:
#   TD.TO/RY.TO/BNS.TO: 0.48-0.83y -> 7.74y each (source=sec_edgar_40f)
#   CNQ.TO: 0.57y -> 8.57y (source=sec_edgar_40f, annual-only path)
```

**Universe rollout — dev `[DONE]` 2026-07-29, prod `[PENDING — requires human/ops action, not agent-executable]`:**
- **Dev**: ran `update_conviction_fundamentals.py --mode full --tickers "TD.TO,RY.TO,BNS.TO,CNQ.TO" --include-existing-records --pe-history-report`. **Gotcha**: `--include-existing-records` reprocesses the *entire* store regardless of `--tickers` (confirmed by reading `discover_universe()`'s call site) — this run touched all 193 records, not just the 4 named. Harmless here (verified via before/after distribution-bucket counts matching the expected ±4 shift exactly, spot-checked AAPL/MSFT/PYPL unchanged) but worth knowing for future targeted reruns — omit `--include-existing-records` if you want to touch *only* the named tickers. On-disk confirmed: TD.TO/RY.TO/BNS.TO/CNQ.TO all now `source=sec_edgar_40f` with the expected years.
- **Prod**: **NOT run, cannot be run by an agent** — same restriction as the entries above. Bundle into the same prod `full_recalculation` pass as PE-01b (no need for a separate rollout — this is additive to the same script/command).

**Not pursued this pass (see job-status TODO PE-05/PE-06/PE-07 for the decision points):**
- TRI.TO/BN.TO (Canada, FX conversion needed)
- SEDAR+ for the other ~24 Canada-only names — **researched and ruled out**: SEDAR+ is PDF-only, no XBRL, no official API; would need a bespoke per-issuer PDF parser with no structured schedule to lean on, worse effort/value than the SEC EX-27 extractor. Manual entry (PE-03) is the realistic path for these.
- India NSE/BSE — **researched, decision deferred to user**: NSE's real XBRL data sits behind Akamai bot-protection needing manual cookie refresh (same risk class that ruled out Macrotrends) and only covers 2024+ even if bypassed; BSE's structured data is paid-only via Deutsche Börse.
- New Zealand NZX — **researched in an earlier pass, decision deferred to user**: NZXplorer has real structured data but its free-tier ToS bars the bulk/production use this integration would need; paid tier (~$29/mo) or manual entry (PE-03) are the options.

---

## 2026-07-24 — Super Sentiment dashboard layer-score display bug + 3dp precision bump (Nuxt-only, no API/backend change)

`[PENDING]` — **separate Nuxt repo, not this repo's script.** No `MindWealth_UI` files changed.

Two passes same day: (1) fix the 1dp rounding + negative-zero display bug → 2dp, then (2) user
asked to bump readability further → 3dp. Table below reflects the **final** state (3dp); the
intermediate 2dp step is superseded.

| Path (`MindwealthUI_Vue` repo) | Notes |
|------|--------|
| `server/utils/sentiment-mapper.ts` | `roundLayerScore()` 1dp → 2dp → **3dp** (`Math.round(score * 1000) / 1000`); new `formatSignedScore()` helper; `compositeFromApi()` composite display 1dp → 2dp → **3dp** with rounded-then-sign logic |
| `pages/sentiment.vue` | `formatLayerScore()` rounded-then-sign logic, 1dp → 2dp → **3dp** (`.toFixed(3)`, fallback `+0.000`) |

**Root cause (pass 1):** display-only bug, not a calc bug — composite `ssi_level` already
correctly equals the weighted mean of the 3 layer scores (verified `0.4×0.5871 + 0.35×0.0047 +
0.25×(-0.0318) = 0.2285`, matches exactly). 1dp rounding was too coarse to verify by eye, and
rounding a small negative layer score to 1dp could produce JS negative zero (`-0`), which
`score >= 0` treats as non-negative — so Layer 3's genuinely negative z-score showed `+0.0`
instead of `-0.03`.

**Pass 2:** pure readability request ("show upto 3 decimal places, would look better") — no
bug, just bumped 2dp → 3dp on the same 4 fields. The `-0`-safe rounded-then-sign logic from
pass 1 is decimal-place-agnostic and needed no changes.

**`[PROD-ACTION]`** at cutover: `npm run build` + restart the prod Nuxt UI service (whichever
host serves prod `MindwealthUI_Vue` — not `mindwealth-ui-dev`).

**Smoke tests:**
- `[DONE]` 2026-07-24 (pass 1, 2dp) — verified corrected formatting logic against live payload
  numbers via standalone Node script: `composite +0.23`, `layer1 +0.59`, `layer2 +0.00`,
  `layer3 -0.03` (math check: `0.4×0.59 + 0.35×0.00 + 0.25×(-0.03) = 0.2285 ≈ 0.23`, matches).
- `[DONE]` 2026-07-24 (pass 2, 3dp) — same live payload still current, re-verified via Node
  script: `composite +0.229`, `layer1 +0.587`, `layer2 +0.005`, `layer3 -0.032` (math check:
  `0.4×0.587 + 0.35×0.005 + 0.25×(-0.032) = 0.22855 ≈ 0.229`, matches). `npm run build` +
  `mindwealth-ui-dev` restart on `:8514` completed. Full browser verification blocked by
  dev-UI session auth not available in this shell — recommend the user hard-refresh the Super
  Sentiment page to visually confirm.
- `[PENDING]` prod Nuxt UI — same visual check after deploy.

---

## 2026-07-23 — SSI display-rounding policy (SKEW/NH-NL/HYG-LQD/VIX-ratio/DBMF-beta → 2dp)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`

| Path | Notes |
|------|--------|
| `src/sentiment_superindex/engine/positioning.py` | `_display_decimals()`/`_CURRENCY_PAIR_KEYS` policy; `nh_nl_ratio`/`hyg_lqd`/`vix_ratio`/`dbmf_beta`/CFTC fields now 2dp (was 4dp) |
| `api/services/macro_service.py` | `_round2()` applied to `get_ssi_summary()` and `get_ssi_history()` legacy-input fields |
| `tests/test_ssi_display_rounding.py` | **new** |

**Separate Nuxt repo (`MindwealthUI_Vue`, not deployed via this repo's script):**
- `server/utils/sentiment-mapper.ts` — removed 3/4dp overrides for `nh_nl_ratio`/`hyg_lqd`/`vix_ratio`, vote sub-label now 2dp
- `components/runic/MacroSsiPanel.vue` — `inputRows.raw` now `.toFixed(2)` (was `.toFixed(3)`)
- Nuxt dev already rebuilt + `mindwealth-ui-dev` restarted on `:8514`; **prod Nuxt host needs its own `npm run build` + restart** at cutover

**`[PROD-ACTION]`** after deploy:
- No `ssi.db` backfill needed — rounding is applied at API-response time, not stored data.
- Re-run `scripts/run_ssi_daily.py` (or wait for the daily cron) to refresh `positioning.json` with 2dp values on prod.

**Smoke tests:**
- `[DONE]` 2026-07-23 dev `:8507` — `/analytics/sentiment/layers` and `/macro/ssi/summary` both return 2dp for `nh_nl_ratio`, `hyg_lqd`, `vix_ratio`, `dbmf_beta`, `skew`, `mcclellan`
- `[PENDING]` prod `:8506` — same check after merge/deploy

---

## 2026-07-22 — macro_intelligence Priority-1 audit fixes (T-01 Fed PAUSING, T-03 VIX spike)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. No runtime data
migration — pure classification-logic fixes, no backfill of historical `macro_regime_log`/
`daily_readings` rows written under the old buggy logic.

| Path | Notes |
|------|-------|
| `src/macro_intelligence/engine/fed_cycle.py` | `fed_cycle_at_date()` no longer resurrects a stale HIKING/CUTTING label during an active PAUSE |
| `src/macro_intelligence/engine/percentiles.py` | VIX tier escalates on `single_day_pct_change` alone (RARE ≥25%, EXTREME ≥40%) |
| `src/macro_intelligence/data/pull_all.py` | `_single_day_change_meta()` computes prior-close/spike-% for VIX, persisted in `meta_json` |
| `macro_intelligence/CONFIG.yaml` | VIX `rare`/`extreme` blocks gain `single_day_pct_change` thresholds |
| `tests/test_fed_cycle_fixtures.py`, `tests/test_macro_percentiles.py` | new regression tests |

**Smoke test** `[PENDING]`:
```bash
.venv/bin/python -c "from src.macro_intelligence.engine.fed_cycle import fed_cycle_at_date, clear_fed_cycle_cache; clear_fed_cycle_cache(); print(fed_cycle_at_date('$(date +%F)'))"
# expect ('PAUSING', 'FRED_DFF') while the Fed is actually on hold — not a stale CUTTING_LATE/HIKING_LATE
.venv/bin/python -m pytest tests/test_fed_cycle_fixtures.py tests/test_macro_percentiles.py -q   # expect 11 passed
```

### Status: `[PENDING]` merge/deploy only (code + 11 tests verified on dev 2026-07-22)

---

## 2026-07-22 — Daily personal-book snapshot job (`book_id=personal` NAV history)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`, **then install
the new cron line on prod**.

**New files:**

| Path | Notes |
|------|-------|
| `scripts/run_personal_book_snapshot_daily.py` | Daily job — writes today's personal-book live snapshot to `book_snapshots.db` |

**Modified files:**

| Path | Notes |
|------|-------|
| `src/portfolio_nav/book_snapshot_store.py` | New `personal_book_snapshot_daily` table + write/read/earliest-date functions |
| `api/services/personal_book_service.py` | `get_personal_nav_history()`; `get_personal_nav_payload()` serves real `mtm`/`mtm_daily` once history exists |
| `scripts/install_aws_cron.sh` | Adds `run_personal_book_snapshot_daily.py` at 19:10 ET weekdays |
| `tests/test_portfolio_backend_engines.py`, `tests/test_api_portfolio.py` | new/updated tests |
| `docs/mindwealth-api-docs/services/portfolio/endpoints/personal-book.md` | documents the new history behavior |

### Prod runtime (not in git)

| Item | Action |
|------|--------|
| `portfolio_store/book_snapshots.db` (`personal_book_snapshot_daily` table) | Auto-created by the cron job on first run — starts empty on prod, no backfill possible, same as the model-book snapshot table |
| Cron | **Must re-run** `scripts/install_aws_cron.sh` on prod after merge — this adds a *new* cron line; simply pulling code does not install it |

### systemd / Nuxt

None — no systemd unit edits. `sudo systemctl restart mindwealth-api.service` after pull is sufficient; the cron install is the only extra manual step.

**Smoke test** `[PENDING]`:
```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI && .venv/bin/python scripts/run_personal_book_snapshot_daily.py   # manual first run so today isn't missed
crontab -l | grep run_personal_book_snapshot_daily   # confirm cron installed
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/nav?book_id=personal" | jq '.data_status'   # expect live_from_snapshot_start after the manual run above
.venv/bin/python -m pytest tests/test_portfolio_backend_engines.py tests/test_api_portfolio.py -q   # expect 129 passed
```

### Status: `[PENDING]` merge/deploy + cron install (code + 129 tests verified on dev 2026-07-22; live-smoke-tested against dev's own store)

---

## 2026-07-22 — Move `resolve_auto_scenario()` thresholds into `portfolio_policy.yaml`

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. Zero behavior
change (same threshold values, just relocated) — safe to merge alongside anything else.

| Path | Notes |
|------|-------|
| `config/portfolio_policy.yaml` | New `auto_scenario` block, `status: interim` (not yet Rohit-reviewed) |
| `api/services/policy_service.py` | `get_auto_scenario_thresholds()` / `get_auto_scenario_status()`; added to `policy_meta()` |
| `api/services/portfolio_service.py` | `resolve_auto_scenario()` reads thresholds from policy instead of hardcoding |
| `tests/test_portfolio_backend_engines.py` | new tests incl. a policy-driven-behavior regression |

### Dev-only / revert before prod

None — no dev-only shortcuts; same defaults ship to prod as-is.

**Smoke test** `[PENDING]`:
```bash
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/sizer?scenario=auto" | jq '.policy_source.auto_scenario_thresholds'   # expect "interim"
.venv/bin/python -m pytest tests/test_portfolio_backend_engines.py -q -k "auto_scenario or AutoScenario"   # expect 6 passed
```

### Status: `[PENDING]` merge/deploy only (code + tests verified on dev 2026-07-22)

---

## 2026-07-22 — `_df_row`/`_df_ttm_sum` sort-order fix (fundamentals TTM/balance-sheet fields)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`, **then run full
recalc on prod separately** (same pattern as the revenue-growth YoY fix below — this is its
direct follow-up, closing the "Deferred follow-up" item noted in that entry).

| Path | Notes |
|------|--------|
| `src/conviction_engine/fundamentals_enriched.py` | `_df_row()`/`_df_ttm_sum()` sort quarterly columns ascending before `iloc[]` indexing; same fix applied to the prior-year FCF/revenue block (`ocf_row`/`capex_row`/`rev_prior`) |
| `tests/test_conviction_engine.py` | new regression test with an explicit newest-first mock DataFrame |

**Runtime data — NOT in git, must regenerate on prod (not a file copy):**
- After merging the code fix, run on prod: `python3 scripts/run_conviction_engine_daily.py --fundamentals-mode full --overlay-reports virtual_trading_long.csv,virtual_trading_short.csv,new_signal.csv,outstanding_signal.csv`
- Rewrites `conviction_store/*.json` (193 tickers) — do **not** copy dev's files to prod (prod
  fetches its own live yfinance data independently).

**Smoke tests** `[PENDING]`:
- `GET /api/v1/conviction/tickers/AMZN` → `fcf_ttm` should reflect AMZN's real (currently
  negative, AI-capex-driven) TTM free cash flow, not the old ~$7.7B figure from the unsorted bug
- `.venv/bin/python -m pytest tests/test_conviction_engine.py -q` → expect 53 passed

### Status: `[PENDING]` merge/deploy only (code + full recalc verified on dev 2026-07-22)

---

## 2026-07-22 — Portfolio Backend Remaining Build — Phases 0-9

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`. Full 9-phase plan
(`portfolio_backend_remaining_build_ace8e43a.plan.md`) — config layer, D1 sizing, eviction engine,
Axiom 2 rebalance mode, four-book NAV replay, real AUTO/MANUAL scenarios, alerts, regime history,
personal book CRUD. See `docs/mindwealth-api-docs/changelog.md` v1.9.0 for the full change table.

### Git (chatbot-dev → chatbot-prod)

**New files:**

| Path | Notes |
|------|-------|
| `config/portfolio_policy.yaml` | 5 open Rohit decisions, `status: interim\|confirmed` |
| `api/services/policy_service.py` | Policy YAML reader + env overrides |
| `api/services/sizing_engine.py` | D1 NAV/N slot sizing (opt-in, `SIZING_ENGINE_VERSION`) |
| `src/portfolio_nav/eviction_engine.py` | 1C/A2/A3 pure decision functions |
| `src/portfolio_nav/four_book_engine.py` | BASE/SSI/CV/ENHANCED replay + attribution |
| `src/portfolio_nav/book_snapshot_store.py` | SQLite daily book-state/regime/eviction store |
| `scripts/run_portfolio_book_snapshot_daily.py` | Daily snapshot job |
| `api/services/manual_overrides_service.py` | MANUAL scenario $ override CRUD (JSON store) |
| `api/services/personal_book_service.py` | Personal book CRUD + live snapshot (JSON store) |
| `api/services/alerts_service.py` | Cross-page alert aggregator |
| `tests/test_portfolio_backend_engines.py` | 52 new unit tests |
| `docs/mindwealth-api-docs/services/portfolio/endpoints/get-alerts.md` | |
| `docs/mindwealth-api-docs/services/portfolio/endpoints/get-regime-history.md` | |
| `docs/mindwealth-api-docs/services/portfolio/endpoints/manual-overrides.md` | |
| `docs/mindwealth-api-docs/services/portfolio/endpoints/personal-book.md` | |

**Modified files:**

| Path | Notes |
|------|-------|
| `api/services/portfolio_service.py` | D1 sizing branch, `resolve_auto_scenario`, manual dispatch |
| `api/services/portfolio_pipeline_service.py` | `run_eviction_check`, eviction exit-type, `get_regime_history`, personal branch |
| `api/services/portfolio_book.py` | `book_id=personal` allowed on nav/holdings only |
| `api/routers/portfolio.py` | manual-overrides, alerts, regime-history, personal/* routes; `auto\|manual` scenario patterns |
| `src/portfolio_nav/ahil_nav_engine_core.py` | `rebalance_mode`/`n_target` params, `hold_original` logic |
| `src/portfolio_nav/ahil_nav_engine.py` | Policy resolution, real four-book wiring + attribution |
| `src/config_paths.py` | `PORTFOLIO_STORE_DIR`, `BOOK_SNAPSHOTS_DB`, `PERSONAL_HOLDINGS_JSON` |
| `scripts/install_aws_cron.sh` | Adds daily book-snapshot job |
| `.gitignore` | `portfolio_store/`, `config/personal_holdings.json`, `config/manual_sizing_overrides.json` |
| `tests/test_api_portfolio.py` | +22 integration tests |
| `docs/instruction_docs/portfolio_page/OPEN_QUESTIONS_FOR_ROHIT.md` | Ask 3 status note (brokerage still deferred) |
| `docs/instruction_docs/portfolio_page/PORTFOLIO_API_HANDOFF.md` | New §15 status section, §13 checkbox updates |
| `docs/mindwealth-api-docs/changelog.md`, `services/portfolio/README.md`, `endpoints/get-{nav,holdings,sizer,sizing,risk}.md` | v1.9.0 |
| `docs/mindwealth-api-docs/openapi/mindwealth-v1.json` | Re-exported |

### Dev-only / revert before prod

- `SIZING_ENGINE_VERSION` — **not set** (legacy sizing stays default). Leave unset on prod too
  until Rohit confirms SLEEVES table + N (Ask 1/4) — do **not** flip this at cutover by default.
- No other dev-only shortcuts — policy defaults (`hold_original` rebalance, $100M notional unless
  `PORTFOLIO_USE_RESEARCH_NOTIONAL=1`) are the same on dev and prod.

### Prod runtime (not in git)

| Item | Action |
|------|--------|
| `portfolio_store/book_snapshots.db` | Auto-created by the cron job on first run — starts empty on prod, no backfill possible |
| `config/personal_holdings.json` | Auto-created on first personal-book write; empty until a user adds holdings |
| `config/manual_sizing_overrides.json` | Auto-created on first MANUAL override write |
| Cron | Run `scripts/install_aws_cron.sh` (or re-run if already installed) to add the daily book-snapshot job |

### systemd / Nuxt

None — API-only change, no systemd unit edits. `sudo systemctl restart mindwealth-api.service` after pull is sufficient.

### Smoke tests `[PENDING]`

```bash
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/sizer?scenario=auto" | jq '.auto_resolved_scenario,.auto_resolution_reason'
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/nav?book_id=model&book=cv" | jq '.data_status'
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/alerts" | jq '.alert_count'
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/regime-history" | jq '.data_status'
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/nav?book_id=personal" | jq '.data_status'
curl -s -o /dev/null -w "%{http_code}\n" -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/nav?book_id=brokerage&book=enhanced"   # expect 422
.venv/bin/python -m pytest tests/test_portfolio_backend_engines.py tests/test_api_portfolio.py -q   # expect 124 passed
```

### Status: `[PENDING]` merge/deploy only (code + 124 tests verified on dev 2026-07-22)

---

## 2026-07-22 — Conviction Engine revenue-growth YoY fix + full recalc

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`, **then run full recalc on prod separately**

| Path | Notes |
|------|--------|
| `src/conviction_engine/fundamentals_enriched.py` | `revenue_growth_yoy` / `gross_margin_trend`: sort yfinance quarterly columns ascending before `iloc[]` indexing (previous code assumed oldest-first; yfinance returns newest-first, inverting YoY sign) |

**Runtime data — NOT in git, must regenerate on prod (not a file copy):**
- After merging the code fix, run on prod: `python3 scripts/run_conviction_engine_daily.py --fundamentals-mode full --overlay-reports virtual_trading_long.csv,virtual_trading_short.csv,new_signal.csv,outstanding_signal.csv`
- This rewrites `conviction_store/*.json` (193 tickers), `conviction_store/daily/{date}/*`, `conviction_store/overlays/*` from live yfinance data — do **not** copy dev's `conviction_store/` files to prod (prod fetches its own live data independently, and dev/prod `bq_components` should each reflect their own fetch time).

**Smoke tests** `[PENDING]`:
- `GET /api/v1/conviction/tickers/AMZN` → `bq_raw` ≥ +5 (was +3.5), `bq_components.growth_trajectory` = +2 (was −1)
- `GET /api/v1/conviction/tickers/AAPL` → `bq_raw` ≥ +8 MAX tier (was 0.0 BLOCKED) — this was the most dramatic case, verify carefully post-merge
- Portfolio sizer picks up new tiers on next `update_trade_data.sh` run (VT overlay `max_conviction`/`tactical_plus` counts should rise vs pre-fix baseline)

**Deferred follow-up (not in this change, flagged for later):** `_df_row()` and `_df_ttm_sum()` in the same file have the same unsorted-quarter-order assumption for balance sheet / TTM cashflow fields (net_debt, FCF, EBITDA) — see `docs/mindwealth_ui_repo_job_status_details.md` 2026-07-22 entry for details. Needs a separate fix + recalc pass before it's fully resolved.

---

## 2026-07-22 — Claude shortlist live MTM refresh

`[DONE]` — deployed 2026-07-31 via local merge + prod fetch (remote push blocked; see deploy note)

| Path | Notes |
|------|--------|
| `src/utils/mtm_pricing.py` | `refresh_dataframe_current_prices()`, `refresh_claude_shortlist_trade_store_csv()` |
| `api/services/reports_service.py` | `get_shortlist_report()` calls refresh before enrich |
| `chatbot/convert_signals_to_data_structure.py` | Nightly refresh of latest `claude_signals_report.csv` |
| `src/pages/text_file_page.py` | Streamlit Claude page refreshes MTM on load |
| `tests/test_mtm_pricing.py` | Unit tests for in-memory + trade_store refresh |
| `tests/test_api_signals_surface.py` | Guard: aged shortlist signals must not show 0d / 0% MTM |

**Smoke tests** `[DONE]` (API, 2026-07-22):
- `GET /api/v1/signals/shortlist` — MCHI/TLT/BRK-B `mtm_pct` non-zero; `days_elapsed` > 0

**Smoke tests** `[PENDING]` (after next prod deploy):
- Nightly `convert_signals_to_data_structure.py` updates `*_claude_signals_report.csv` on disk
- Streamlit Claude page shows live MTM

---

## 2026-07-22 — Signals KPI counts fix (Nuxt)

`[PENDING]` — rebuild + restart Nuxt UI (`MindwealthUI_Vue`)

| Path | Notes |
|------|--------|
| `MindwealthUI_Vue/pages/signals.vue` | KPI from `/signals/counts`, not filtered table |
| `MindwealthUI_Vue/utils/signal-filters.ts` | `summaryWithCountBucket()` |
| `MindwealthUI_Vue/server/utils/mindwealth-data.ts` | BFF summary + dashboard counts |

**Smoke tests** `[PENDING]`:
- Outstanding + TrendPulse filter: KPI LONG **112**, SHORT **9**; table **55** rows; hint `55 of 121`
- NEW TODAY KPI: **7** (4L / 3S)
- New Signals: LONG **4**, SHORT **3**

---

## 2026-07-22 — New Signals page BFF fix (Nuxt)

`[PENDING]` — rebuild + restart Nuxt UI on host (`MindwealthUI_Vue` separate repo)

| Path | Notes |
|------|--------|
| `MindwealthUI_Vue/server/utils/mindwealth-data.ts` | `loadNewSignals` / `loadOutstandingSignals` use reports API first |

**Smoke tests** `[PENDING]`:
- Nav badge `NEW 7` matches New Signals table row count and KPI cards
- Outstanding Signals table loads when overlay POST unavailable

---

## 2026-07-22 — DRIFT ALERT trigger fix (email spec 5D)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`

| Path | Notes |
|------|--------|
| `api/services/degradation_service.py` | Monthly-fall drift rules; DRIFT ALERT labels |
| `api/services/analyst_service.py` | Panel label strings |
| `api/services/analyst_copy_service.py` | Claude copy prompt wording |
| `api/routers/signals.py` | `/signals/check-degradation` docstring |
| `tests/test_api_analyst.py` | Drift rule unit tests |

**Smoke tests** `[PENDING]`:
- `GET /api/v1/analytics/analyst/alerts?include_degradation=true` — labels contain `DRIFT ALERT`, not `DEGRADATION`
- Combo with FWD ~70% and BT ~82% should **not** appear in `panel_alerts`
- Cron: `scripts/overwatch/run_overwatch_signals.py` completes; cache refresh

---

## 2026-07-21 — SSI 3-layer superindex composite

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`

| Path | Notes |
|------|--------|
| `src/sentiment_superindex/engine/superindex.py` | **new** — `build_layer1/2/3`, `build_superindex` |
| `src/sentiment_superindex/engine/ssi_score.py` | Composite via superindex |
| `src/sentiment_superindex/engine/positioning.py` | `layers` block; layer1/2/3 raw inputs |
| `src/sentiment_superindex/data/pull_all.py` | CFTC FM/RM/gross_net series |
| `src/sentiment_superindex/data/mcclellan_pull.py` | McClellan formula fix |
| `src/sentiment_superindex/data/sp500_breadth.py` | NH/NL ratio fix |
| `macro_intelligence/SSI_CONFIG.yaml` | 40/35/25 layer weights + inputs |
| `api/services/reports_service.py` | `composite.layers` in sentiment/layers |
| `tests/test_ssi_superindex.py` | **new** |

**`[PROD-ACTION]`** after deploy:
- Run SSI daily job or `build_positioning_payload` to refresh `positioning.json` and `ssi.db` (composite levels will shift).
- Delete stale CSV caches optional: `macro_intelligence/data/ssi/mcclellan_oscillator.csv`, `nh_nl_ratio.csv` (rebuilt on next pull).

**Smoke tests:**
- `[DONE]` 2026-07-21 dev `:8507` — `composite.ssi_level` 0.2173 = weighted layer scores
- `[PENDING]` prod deploy — same check on `:8506`

---

---

## 2026-07-22 — Fundamental Agent Update (conviction engine)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`

| Path | Notes |
|------|--------|
| `src/conviction_engine/engine.py` | Auto-fetch fundamentals, divergence persistence, PE neutral, FD sizing fix |
| `src/conviction_engine/divergence.py` | **new** — `days_below_high` state |
| `src/conviction_engine/ceo_quality.py` | **new** — TSR vs SPY + new-CEO penalty |
| `src/conviction_engine/capital_allocation.py` | **new** — buyback float scoring |
| `src/conviction_engine/ma_activity.py` | **new** — M&A scan + store flags |
| `src/conviction_engine/db/schema.sql` | **new** — `ma_activity` table (SQLite aux DB) |
| `src/conviction_engine/fundamentals_enriched.py` | PE/FCF cascades, revenue YoY accel, shares TTM |
| `src/conviction_engine/agent_dims.py` | Adversarial moat + reinvestment TAM agent |
| `src/conviction_engine/fd_votes.py`, `scoring.py`, `bq_scoring.py` | FD vote fixes, reinvestment >10× threshold |
| `api/services/conviction_service.py` | `recalculate_ticker` → full enriched fetch |
| `scripts/run_ma_activity_weekly.py` | **new** — weekly M&A cron |
| `tests/test_conviction_engine.py` | `TestJuly2026FundamentalUpdates` |
| `docs/api/services/conviction/*` | API docs July 2026 fields |

**Runtime (prod, not in git):** `conviction_aux.db` created on first M&A scan; optional cron for `scripts/run_ma_activity_weekly.py`.

**Smoke tests `[PENDING]`:**

```bash
curl -s -X POST -H "X-API-Key: $API_KEY" http://127.0.0.1:8506/api/v1/conviction/tickers/PYPL/recalculate | jq '.bq_raw,.conviction_score,.days_below_high,.owner_earnings_yield'
.venv/bin/python -m pytest tests/test_conviction_engine.py tests/test_api_conviction.py -q
```

**Universe backfill `[PENDING]`:** full recalc all conviction tickers after deploy.

**⚠️ 2026-07-24 verification — confirmed live business-impact bug on prod, still `[PENDING]`:**
A stakeholder chat reported "Valuation Tax wrong for all assets, PYPL should be 0" — re-checked directly against `/home/ubuntu/uiv2/prod/MindWealth_UI/conviction_store/` (read-only) and confirmed this is exactly the "PE neutral" fix above, **not yet deployed**: prod PYPL shows `pe_percentile_20y=83.33` (ranked off only 8 points / 0.0–0.56y of history) → `pe_hist_percentile=-2.0` → `valuation_tax=-3.0`; dev PYPL (with the uncommitted fix) shows `pe_percentile_20y=null`, `pe_hist_percentile=0.0`, `valuation_tax=-1.0`. Prod-wide: 35/132 equities show a literal `0.0` percentile, 27 show `100.0`, 34 take the full `-3.0` PE-tax hit — all artifacts of the same insufficient-history ranking bug. `git status` on `chatbot-dev` confirms `engine.py`/`scoring.py` are **still uncommitted** — this fix hasn't even reached git yet, let alone `chatbot-prod`. **Raises priority of this entry** — recommend committing + merging + deploying before the next stakeholder review of conviction output.
- **New side-effect to resolve before/at deploy:** `PE_HISTORY_TARGET_YEARS=20` (`fundamentals_enriched.py`) means almost no yfinance ticker ever has "sufficient" history, so after this fix `pe_percentile_20y` is `None` for ~97% of the dev universe and the PE-percentile tax component fires for only 1 ticker (SONY) store-wide. This stops the false-positive taxing but effectively disables the mechanism for nearly everyone — needs a product decision (accept full neutrality vs. lower the minimum-history bar) before/soon after deploy, not silently shipped as-is without sign-off.
- **2026-07-24 addendum — the real spec'd fix was never built, "null it out" is a stopgap:** `ConvictionEngine_v5_FINAL.pdf` §10.2 explicitly specifies `fetch_pe_history_macrotrends(ticker, slug)`, auto-called inside `full_recalculation` whenever PE history is thin (<20 points) for a US ticker — pulling real multi-year PE history from Macrotrends instead of nulling the percentile. Confirmed **never implemented**: zero hits for `macrotrends`/`fetch_pe_history_macrotrends` anywhere in `src/`; explicitly listed as "Not implemented" in `docs/updates_and_fixes/conviction_engine_v6_updates.md` (table row + "Not done (follow-up)" list) and as an open gap in `/home/ubuntu/.cursor/plans/conviction_engine_v6_b411d996.plan.md` line 47. Recommend prioritizing this before/alongside the prod deploy — implementing the Macrotrends fetch would let most of the universe get a genuine percentile instead of permanent `None`, making the "lower the minimum-history bar" product decision above moot.

---

## 2026-07-22 — Portfolio NAV history (workbook ingest + nav_engine adapter)

`[PENDING]` — merge with portfolio HANDOFF slice above

| Path | Notes |
|------|--------|
| `src/portfolio_nav/` | **new** — workbook provider, engine adapter, stats, service |
| `config/portfolio_nav.yaml` | **new** — $10M research notional, workbook paths, proxy attribution |
| `api/services/portfolio_book.py` | `validate_nav_book_access()` — all MODEL books on `/portfolio/nav` |
| `api/services/portfolio_pipeline_service.py` | Merge history into `get_portfolio_nav()` |
| `tests/test_portfolio_nav.py` | **new** — workbook + stats unit tests |

**Smoke after deploy:**

```bash
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/nav?book_id=model&book=enhanced" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print('mtm',len(d.get('mtm',[])),'vol',d.get('realized_vol_pct'),'source',d.get('nav_series_source'))"
```

**nav_engine:** `[DONE on dev 2026-07-22]` — Ahil script ported; default `/portfolio/nav` source. Daily series: `mtm_daily[]` / `closed_daily[]` (912 trading days when engine active).

**Notional flip prep:** `[PENDING prod]` — set `PORTFOLIO_USE_RESEARCH_NOTIONAL=1` on API host after Rohit sign-off ($10M sizer). Default remains $100M.

**Smoke after deploy:**

```bash
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/nav?book_id=model&book=enhanced" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print('monthly',len(d.get('mtm',[])),'daily',len(d.get('mtm_daily',[])),'source',d.get('nav_series_source'),'notional',d.get('portfolio_notional_usd'))"
```

**Still blocked:** live four-book sizing on holdings/sizer, brokerage/personal, D1 slots.

---

## 2026-07-20 — Portfolio HANDOFF endpoints (unblocked slice)

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`

| Path | Notes |
|------|--------|
| `api/services/portfolio_book.py` | **new** — book_id / valuation-book validation |
| `api/services/portfolio_pipeline_service.py` | **new** — entries, exits, holdings, portfolio-risk HANDOFF adapter |
| `update_trade_data.sh` | **modified** — conviction pipeline now overlays VT long/short + outstanding (not just new_signal) |
| `api/services/portfolio_service.py` | D2 NaN fix + on-demand conviction merge for missing overlay tickers |
| `src/conviction_engine/scoring.py` | Expanded COMMON_ETFS (TLT, MCHI, EFA, bond ETFs) |
| `api/services/signal_enrichment_service.py` | Expose `rr_dynamic` in enrichment output |
| `api/routers/portfolio.py` | `/holdings`, `/sizing` alias, `book_id` on sizer/risk |
| `api/routers/signals.py` | `/entries`, `/exits`, HANDOFF `/reports/portfolio-risk/latest` |
| `tests/test_api_portfolio.py`, `tests/test_api_signals_surface.py` | New endpoint tests |

**Smoke tests after deploy:**

```bash
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/holdings?book_id=model&book=enhanced" | python3 -c "import sys,json; d=json.load(sys.stdin); print('holdings',len(d.get('holdings',[])))"
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/signals/entries?book_id=model" | python3 -c "import sys,json; d=json.load(sys.stdin); print('entries',len(d.get('entries',[])))"
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/sizer?scenario=normal" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); na=[p for c in d['clusters'] for p in c['positions'] if p.get('not_applicable')]; print('na_count',len(na),'blocked',sum(1 for p in na if p.get('blocked')),'sample',[(p['ticker'],p['allocation_usd']) for p in na[:3]])"
```

**Nuxt follow-up `[DONE on ui-dev branch]`:** `MindwealthUI_Vue` — `conviction n/a` label when `not_applicable`; dev UI on **:8514** (`mindwealth-ui-dev.service`, API **:8507**). Review on ac2 before push/merge to prod UI (:8512).

**Blocked on prod until Rohit/Ahil:** daily NAV from nav_engine, live four-book on holdings/sizer, `book_id=brokerage|personal`, D1 sleeve slots. (`/portfolio/nav` monthly series **unblocked** on dev.)

---

## 2026-07-18 — Portfolio cluster sizing fix

`[PENDING]` — merge `chatbot-dev` → `chatbot-prod` → `prod-pull-and-restart.sh`

| Path | Notes |
|------|--------|
| `api/services/portfolio_service.py` | Cluster budgets = % of equity ceiling ($80M); split budget across positions by BQ rank weight |
| `tests/test_api_portfolio.py` | `test_sizer_cluster_deployed_within_equity_ceiling` |

**Smoke test after deploy:**

```bash
curl -s -H "X-API-Key: $API_KEY" "http://127.0.0.1:8506/api/v1/portfolio/sizer?scenario=normal" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); cap=round(d['ceiling']['final_ceiling_pct']/100*d['ceiling']['portfolio_notional']); s=sum(c['deployed_usd'] for c in d['clusters']); print('cap',cap,'cluster_sum',s,'ok',s==cap and s==d['summary']['deployed_usd'])"
```

---

## Temporary dev-only config (revert for production)

These are **not** in git on the server; they live in **`/etc/systemd/system/`** and must be corrected when prod auth ships.

| Item | Current (dev testing) | Prod target | Status |
|------|----------------------|-------------|--------|
| Nuxt `NUXT_API_BASE_URL` | `http://127.0.0.1:8507` (dev API) | `http://127.0.0.1:8506` (prod API) | `[DONE]` 2026-07-11 |
| Nuxt systemd `After` / `Wants` | `mindwealth-api-dev.service` | `mindwealth-api.service` | `[DONE]` 2026-07-11 |
| Nuxt `NUXT_PUBLIC_ADMIN_MODE` | `true` | `false` (optional; admin comes from JWT role) | `[DONE]` 2026-07-11 |
| Prod API `:8506` | Still **pre-auth** code (no `X-API-Key` / JWT routes) | Auth-enabled code after merge + pull | `[DONE]` 2026-07-11 |
| Dev API `:8507` | Auth **enabled**, `0.0.0.0`, `.env` with keys | Keep as dev; no change | OK |

**Revert commands (after prod API has auth code):**

```bash
# Edit /etc/systemd/system/mindwealth-ui.service
#   NUXT_API_BASE_URL=http://127.0.0.1:8506
#   After=network.target mindwealth-api.service
#   Wants=mindwealth-api.service
#   NUXT_PUBLIC_ADMIN_MODE=false   # optional

sudo systemctl daemon-reload
sudo systemctl restart mindwealth-api mindwealth-ui
```

---

## 2026-06-30 — Auth & security hardening (invite-only login)

### 1. Git merge (MindWealth_UI)

`[DONE]` 2026-07-11 — merged `1f84f86ad` on `chatbot-prod`, prod pull + restart.

**New files (track in git):**

| Path |
|------|
| `api/routers/auth.py` |
| `api/schemas/auth.py` |
| `api/services/auth_service.py` |
| `api/routers/activity.py` |
| `api/schemas/activity.py` |
| `api/services/activity_log_service.py` |
| `src/auth/streamlit_gate.py` |
| `config/users.json.example` |
| `scripts/bootstrap_admin.py` |
| `scripts/invite_user.py` |
| `tests/test_api_auth.py` |
| `tests/test_activity_log.py` |

**Modified files (merge carefully):**

| Path | Notes |
|------|--------|
| `api/dependencies.py` | `require_api_key`, `get_current_user`, `require_admin`, `require_chatbot_user` |
| `api/main.py` | `auth` + `activity` routers; CORS `:8512`; `DOCS_ENABLED` |
| `api/routers/chatbot.py` | JWT required; session ownership; activity chat log hook |
| `api/services/chatbot_service.py` | Owner-scoped sessions/jobs |
| `chatbot/session_manager.py` | `owner_email` on sessions |
| `app.py` | `ensure_streamlit_login()` gate |
| `requirements.txt` | `bcrypt`, `python-jose[cryptography]`, `email-validator` |
| `scripts/mindwealth-api.service` | `EnvironmentFile=-.../.env`; prod paths in **installed** unit |
| `scripts/mindwealth-api-dev.service` | `EnvironmentFile`; `0.0.0.0:8507` |
| `.gitignore` | `config/users.json`, `activity_logs/` |
| `.env.example` | Auth env var comments |
| `tests/test_api_chatbot.py`, `tests/test_api_conviction.py`, `tests/test_api_integration.py` | API key / auth test fixes |

### 2. Runtime files — copy/create on prod (NOT in git)

`[DONE]` 2026-07-11 — prod `.env` updated; admin bootstrapped `admin@mindwealth.co`; password in `config/.bootstrap_admin_password` (prod only, chmod 600).

| File / dir | Action |
|------------|--------|
| `config/users.json` | **Create** via `scripts/bootstrap_admin.py` on prod (do not copy from dev) |
| `.env` | **Add** vars below to `/home/ubuntu/uiv2/prod/MindWealth_UI/.env` (generate **new** prod secrets or copy policy-approved keys) |
| `activity_logs/` | Auto-created when logging enabled; ensure directory writable |
| `config/.bootstrap_admin_password` | Dev-only helper; **do not** copy to prod |

**Required `.env` keys (prod API):**

```bash
API_KEY=<strong-random>              # same value as NUXT_API_KEY on :8512
JWT_SECRET=<strong-random>
USERS_FILE=config/users.json
INVITE_BASE_URL=http://51.20.53.218:8512
DOCS_ENABLED=false
CHATBOT_REQUIRE_USER=true
JWT_ACCESS_MINUTES=480               # 8h session; match Nuxt cookie
ACTIVITY_LOGS_DIR=activity_logs      # optional override
```

**Streamlit** (`mindwealth-streamlit.service` or env): add `API_KEY`, `MW_AUTH_API_BASE=http://127.0.0.1:8506` after prod auth deploy.

### 3. systemd — prod API

`[DONE]` 2026-07-11 — `prod-pull-and-restart.sh`; health 401 without key, 200 with `X-API-Key`.

- `WorkingDirectory=/home/ubuntu/uiv2/prod/MindWealth_UI`
- `EnvironmentFile=-/home/ubuntu/uiv2/prod/MindWealth_UI/.env`
- `ExecStart` → `0.0.0.0:8506` (already public; now requires `X-API-Key`)

Template in git: `scripts/mindwealth-api.service` (paths in template still point at git clone — **installed prod unit** uses prod paths).

```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI
bash scripts/prod-pull-and-restart.sh
# or: git pull origin chatbot-prod && .venv/bin/pip install -r requirements.txt && sudo systemctl restart mindwealth-api
```

### 4. Bootstrap prod admin

`[DONE]` 2026-07-11

```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI
USERS_FILE=config/users.json JWT_SECRET=... .venv/bin/python scripts/bootstrap_admin.py \
  --email admin@mindwealth.co --name "Admin"
```

### 5. Nuxt frontend (`/home/ubuntu/MindwealthUI_Vue`)

`[DONE]` 2026-07-11 — commit `7661255` on `presentation-prod`; Nuxt rebuilt; `mindwealth-ui` → `:8506`.

**Auth-related files to have in Nuxt tree:**

| Path | Purpose |
|------|---------|
| `server/routes/api/v1/[...].ts` | Proxy to FastAPI; JWT cookie on login |
| `composables/useAuth.ts` | Login, session, `useRequestFetch` |
| `middleware/auth.global.ts` | Route protection |
| `plugins/auth-session.ts` | Hydrate session on load |
| `plugins/activity-log.client.ts` | Page/click tracking when enabled |
| `composables/useActivityLog.ts` | Activity batching |
| `pages/login.vue`, `pages/accept-invite.vue`, `pages/admin/users.vue` | Auth UI |
| `components/UserMenu.vue` | Profile + sign out |
| `utils/api-error.ts`, `utils/copy-text.ts` | UX helpers |
| `nuxt.config.ts` | `authSessionMaxAge`, `apiKey`, `apiBaseUrl` |

**Nuxt prod systemd** (`/etc/systemd/system/mindwealth-ui.service`):

```ini
Environment="NUXT_API_BASE_URL=http://127.0.0.1:8506"
Environment="NUXT_API_KEY=<same as prod API_KEY>"
Environment="NUXT_AUTH_SESSION_MAX_AGE=28800"
Environment="NUXT_PUBLIC_ADMIN_MODE=false"
```

```bash
cd /home/ubuntu/MindwealthUI_Vue
npm run build
sudo systemctl restart mindwealth-ui
```

### 6. Post-deploy smoke tests

`[DONE]` 2026-07-11 — all checks pass (401/200 health, login, BFF 401/200, chatbot 401 without JWT).

```bash
# Prod API — key required
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8506/api/v1/health          # expect 401
curl -s -H "X-API-Key: $API_KEY" http://127.0.0.1:8506/api/v1/health                 # expect 200

# Login via Nuxt proxy
curl -s -c /tmp/c.jar -X POST http://127.0.0.1:8512/api/v1/auth/login \
  -H 'Content-Type: application/json' -d '{"email":"...","password":"..."}'
curl -s -b /tmp/c.jar http://127.0.0.1:8512/api/v1/auth/me

# Chatbot requires JWT
curl -s -o /dev/null -w "%{http_code}\n" -H "X-API-Key: $API_KEY" \
  -X POST http://127.0.0.1:8506/api/v1/chatbot/sessions -H 'Content-Type: application/json' -d '{}'  # 401
```

### 7. Security follow-ups (not blocking merge)

| Item | Status |
|------|--------|
| Rotate leaked keys in `MindWealth/constant.py` | `[PENDING]` |
| AWS SG: keep `8506`/`8507` open only with API key | OK |
| Share `API_KEY` with teammates securely for curl testing | `[PROD-ACTION]` |

---

## 2026-06-30 — Per-user activity logging

Bundled with auth deploy above.

| Area | Prod action |
|------|-------------|
| `activity_logging_enabled` on users | Admin toggles on `/admin/users`; stored in `config/users.json` |
| Log storage | `activity_logs/{email_slug}/navigation.jsonl`, `clicks.jsonl`, `chat.jsonl` |
| Nuxt plugin | `activity-log.client.ts` — only sends when `/auth/me` reports logging on |
| Chat logs | Written in `api/routers/chatbot.py` on message enqueue |

No extra prod steps beyond auth deploy + writable `activity_logs/`.

---

## 2026-06-30 — API rate limiting + Nuxt BFF defense-in-depth

Ship **with auth deploy** on prod `:8506`. Limits are identity-aware (`user:{email}` → `apikey:{hash}` → `ip:{ip}`) so Nuxt proxy traffic from `127.0.0.1` is not collapsed into one IP bucket.

### Git (MindWealth_UI — `chatbot-dev`)

`[DONE]` 2026-07-11 — merged with Release A on prod `:8506`.

| Path | Notes |
|------|--------|
| `api/rate_limit.py` | Middleware + slowapi limiter, 429 + `Retry-After` |
| `api/rate_limit_config.py` | Env-backed tier defaults |
| `api/main.py` | `RateLimitMiddleware`, exception handler |
| `requirements.txt` | `slowapi` |
| `tests/test_rate_limit.py` | Burst tests |
| `tests/api_test_helpers.py` | `disable_rate_limits()` for existing suites |
| `.env.example` | `RATE_LIMIT_*` vars |

### Git (Nuxt — `/home/ubuntu/MindwealthUI_Vue`)

| Path | Notes |
|------|--------|
| `server/utils/require-auth.ts` | Cookie gate helper |
| `server/middleware/bff-auth.ts` | 401 on `/api/*` without session (excludes `/api/v1` proxy) |
| `server/middleware/bff-rate-limit.ts` | 100/min per IP on BFF; 5/min on `POST /api/chat` |

Optional Nuxt env:

```bash
NUXT_BFF_RATE_LIMIT_PER_MINUTE=100
NUXT_BFF_CHAT_RATE_LIMIT_PER_MINUTE=5
```

### Prod runtime (not in git)

`[PROD-ACTION]` Add to prod API `.env` (after auth keys):

```bash
RATE_LIMIT_ENABLED=true
# Optional overrides — defaults match plan
RATE_LIMIT_READ_USER=30/10seconds;300/minute
RATE_LIMIT_CHAT_MESSAGES=3/minute;30/hour
RATE_LIMIT_LOGIN_PER_MINUTE=10/minute
```

`[PENDING]` Set `RATE_LIMIT_ENABLED=false` in test/CI only.

### Smoke tests (dev `:8507` + Nuxt `:8512`)

```bash
# Login IP bucket — expect 429 on 6th attempt (email bucket 5/min) or 11th (IP 10/min)
for i in $(seq 1 12); do curl -s -o /dev/null -w "%{http_code}\n" \
  -H "X-API-Key: $API_KEY" -H 'Content-Type: application/json' \
  -d '{"email":"admin@mindwealth.co","password":"wrong"}' \
  http://127.0.0.1:8507/api/v1/auth/login; done

# BFF without cookie — expect 401
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8512/api/dashboard

# BFF with cookie — expect 200 (after browser login)
# curl -b "mw_access_token=..." http://127.0.0.1:8512/api/dashboard
```

### Revert / disable

```bash
# Emergency disable API limits
RATE_LIMIT_ENABLED=false
sudo systemctl restart mindwealth-api-dev   # or mindwealth-api on prod
```

v1 uses **in-memory** counters (single uvicorn worker). Document Redis upgrade if multi-worker later.

### Status: `[DONE]` 2026-07-11 (prod `:8506` + Nuxt BFF on `:8512`)

### Curated commit — Release A (auth + rate limits + test fixes)

**Verified:** `349 passed` pytest on `chatbot-dev` (2026-07-09).

Stage **only** these paths for the prod-bound release (exclude macro combo sweeps, data CSV drift, unrelated WIP):

| Area | Paths |
|------|--------|
| Auth | `api/routers/auth.py`, `api/schemas/auth.py`, `api/services/auth_service.py`, `api/dependencies.py`, `config/users.json.example`, `scripts/bootstrap_admin.py`, `scripts/invite_user.py`, `src/auth/streamlit_gate.py`, `app.py` |
| Activity | `api/routers/activity.py`, `api/schemas/activity.py`, `api/services/activity_log_service.py` |
| Rate limits | `api/rate_limit.py`, `api/rate_limit_config.py`, `config/rate_limits.yaml`, `api/main.py`, `requirements.txt`, `.env.example` |
| Chatbot ownership | `api/routers/chatbot.py`, `api/services/chatbot_service.py`, `chatbot/session_manager.py` |
| Tests | `tests/conftest.py`, `tests/api_test_helpers.py`, `tests/test_api_auth.py`, `tests/test_activity_log.py`, `tests/test_rate_limit.py`, `tests/test_api_chatbot.py`, `tests/test_api_integration.py`, `tests/test_api_conviction.py`, `tests/test_api_macro.py`, `tests/test_api_portfolio.py`, `tests/test_api_signals_surface.py`, `tests/test_combo_c_cancel.py` |
| Bug fixes (ship with release) | `src/config_paths.py` (`load_dotenv(override=False)`), `chatbot/config.py`, `chatbot/smart_data_fetcher.py` (entry_or_exit collapse), `api/services/signal_enrichment_service.py` (`function`/`interval` on enrich) |
| Docs | `docs/dev_to_prod_migration_todos.md`, `.gitignore` (activity_logs, users.json) |
| Systemd templates | `scripts/mindwealth-api.service`, `scripts/mindwealth-api-dev.service` |

**Nuxt** (separate repo `/home/ubuntu/MindwealthUI_Vue`): commit `server/utils/require-auth.ts`, `server/middleware/bff-auth.ts`, `server/middleware/bff-rate-limit.ts`, then `sudo systemctl restart mindwealth-ui`.

**Do not stage** for this release unless intentional: `macro_intelligence/data/*`, `monitored_trades.json`, `testing/combo_all_thresholds/`, macro calendar scripts unless already merged separately.

### Merge order

1. Commit Release A on `chatbot-dev` → push
2. Merge `chatbot-dev` → `chatbot-prod`
3. Prod clone: `git pull` + `prod-pull-and-restart.sh`
4. Prod `.env`: `API_KEY`, `JWT_SECRET`, `RATE_LIMIT_ENABLED=true`
5. Bootstrap `config/users.json` on prod
6. Nuxt: commit BFF middleware → restart `mindwealth-ui` → revert `NUXT_API_BASE_URL` to `:8506`
7. Smoke tests (login, BFF 401, rate-limit curl in section above)

---

## 2026-07-21 — Combo D fed-cycle slices (QE n=9 USE)

### Git (chatbot-dev → chatbot-prod)

**Modified files:**
- `macro_intelligence/CONFIG.yaml` — `combo_hit_rates.D.fed_cycle_slices` (min_episodes=9, validated CUTTING_LATE/HIKING_LATE/QE @ 1W/2W)
- `src/macro_intelligence/engine/combo_metadata.py` — `combo_fed_cycle_slice_stats()`
- `api/services/macro_service.py` — `fed_cycle_slices` on `get_combo_detail`
- `tests/test_combo_metadata.py`

### Dev-only / revert before prod

None.

### Prod runtime

None — CONFIG + API field ship with git merge.

### Smoke tests `[PENDING]`

- [ ] `GET /api/v1/macro/combos/D` → `fed_cycle_slices.slices` includes QE with `verdict: USE`, 1W hit_rate 0.4444, avg_return 0.649
- [ ] Combo B/E detail → `fed_cycle_slices` null/absent

---

### Git (chatbot-dev → chatbot-prod)

**Modified files:**
- `src/macro_intelligence/engine/regime_v2_shadow.py` — `fed_cycle_v2_analytics`, `collapse_liquidity_v2_analytics`, `regime_value_for_analytics`
- `src/macro_intelligence/analysis/regime_experiments/metrics.py` — analytics collapse in `slice_by_regime`
- `src/macro_intelligence/analysis/regime_experiments/fm_events.py` — analytics fed labels
- `src/macro_intelligence/engine/combo_metadata.py` — min-n guard, `insufficient episodes` display
- `macro_intelligence/CONFIG.yaml` — `combo_hit_rates.C.min_episodes_for_hit_rate: 5`
- `tests/test_regime_v2_experiments.py`, `tests/test_combo_metadata.py`

**Research / verification (new):**
- `testing/macro_th_exp/run_d6_regime_analytics_reslice.py`
- `testing/macro_th_exp/run_d6_smoke_tests.py`
- `testing/macro_th_exp/D6_regime_analytics_2026-07-17.{md,json}` + 4 CSVs
- `testing/macro_th_exp/D6_smoke_tests_2026-07-17.{md,json}`

### Dev-only / revert before prod

None.

### Prod runtime

None — CONFIG change ships with git merge.

### Smoke tests `[DONE]` 2026-07-17

- [x] Combo C: `combo_hit_rate_stats` + briefing rows show `insufficient episodes` (n=3 at 6M, min=5)
- [x] API `macro_service.get_combo_detail('C')` → `insufficient_episodes: true`
- [x] FM `fed_cycle_v2` slice: no PIVOTING bucket; liquidity analytics ≤4 buckets
- [x] Artifacts: `testing/macro_th_exp/D6_smoke_tests_2026-07-17.{md,json}`

### Regime re-slice `[DONE]` 2026-07-17

- [x] `run_d6_regime_analytics_reslice.py` — PIVOTING n=27 merged into EASING; 9→4 liquidity
- [x] CSVs: `D6_fm_regime_slices_analytics_2026-07-17.csv`, `D6_combo_fed_cycle_analytics_2026-07-17.csv`, `D6_liquidity_*_2026-07-17.csv`

### Status: `[PENDING]` merge/deploy only (code + smoke on dev)

---

## 2026-07-17 — B4 window fix (HY/VIX/VXTS → rolling_3y)

### Git (chatbot-dev → chatbot-prod)
- [ ] Modified: `macro_intelligence/CONFIG.yaml` (`pctile_window` for HY, VIX, VXTS → `rolling_3y`)
- [ ] New: `testing/macro_th_exp/run_b4_window_fix_pipeline.py`
- [ ] New: `testing/macro_th_exp/B4_window_fix_pipeline_2026-07-17.{md,json}`
- [ ] New: `macro_intelligence/analysis/regime_v2_experiments/threshold_sweep_v2_b4_fix/*`
- [ ] Modified: `macro_intelligence/analysis/regime_v2_experiments/B_twy_and_percentiles.json`

### Dev-only / revert before prod
- None — intentional CONFIG alignment to original B4 spec.

### Prod runtime (not in git)
- [ ] After deploy: nightly run will use rolling_3y pctiles for HY/VIX/VXTS (ranks may shift vs pre-fix prod)
- [ ] Optional: one-time `run_b4_window_fix_pipeline.py` recompute on prod DB if shadow/backfill DB diverges

### Smoke tests `[PENDING]`
- [ ] `B4_window_audit` pass=true in Part B JSON
- [ ] Combo B/D detector still fires on recent dates with new pctile ranks
- [ ] Briefing HY/VIX/VXTS pctile columns reflect rolling_3y window

### Status: `[PENDING]` merge/deploy

---

## 2026-07-17 — Combo E BEST PRODUCTION SCORE + CFTC escalation alert

### Git (chatbot-dev → chatbot-prod)
- [ ] Modified: `macro_intelligence/CONFIG.yaml` (E: CAPE≥32, NFCI≤−0.15, CFTC≥85, min_of_three=3 + escalation keys)
- [ ] Modified: `src/macro_intelligence/engine/combo_detector.py`, `dominant.py`, `jobs/nightly_run.py`
- [ ] Modified: `src/macro_intelligence/output/briefing_renderer.py`, `claude/nightly_briefing.py`
- [ ] Modified: `api/services/macro_service.py` (E cheatsheet)
- [ ] New: `tests/test_combo_e_thresholds.py`

### Dev-only / revert before prod
- None — intended production gate change.

### Prod runtime (not in git)
- None for thresholds (CONFIG is in git). Optional: replay named-combo backfill so `combo_fires` / hit rates reflect new E gates.

### systemd / Nuxt
- [ ] After merge: `bash scripts/prod-pull-and-restart.sh` (or pip + `systemctl restart mindwealth-api.service`)

### Smoke tests `[PENDING]`
- [ ] Nightly / `detect_named_combos`: E only ACTIVE at 3/3 with new gates; 2/3 → WATCH
- [ ] With rising CFTC pctile history: status `ESCALATION_ALERT` + duration note
- [ ] API combo E cheatsheet shows 3-of-3 / CAPE 32 / NFCI −0.15 / CFTC 85

### Status: `[PENDING]`

---

## 2026-07-17 — Combo D BEST PRODUCTION SCORE + 2-of-3

### Git (chatbot-dev → chatbot-prod)
- [ ] Modified: `macro_intelligence/CONFIG.yaml` (D: VXTS≥1.18, CFTC≥95, VIX≤13, min_of_three=2; hit_rates D secondary spx_2w, E secondary spx_6m)
- [ ] Modified: `src/macro_intelligence/engine/combo_detector.py` (true 2-of-3 ACTIVE/WATCH)
- [ ] Modified: `src/macro_intelligence/claude/nightly_briefing.py`, `api/services/macro_service.py`
- [ ] New: `tests/test_combo_d_thresholds.py`

### Dev-only / revert before prod
- None.

### Prod runtime (not in git)
- Optional: replay D combo_fires backfill under new gates for hit-rate tables.

### systemd / Nuxt
- [ ] Same restart as E promotion above.

### Smoke tests `[PENDING]`
- [ ] D ACTIVE on any 2 of {VXTS≥1.18, VIX≤13, CFTC≥95}; WATCH at 1 leg
- [ ] Legacy-loose readings (VXTS 1.12 / VIX 17 / CFTC 86) do **not** fire D
- [ ] Briefing / API cheatsheet show new D gates + 1W primary

### Status: `[PENDING]`

---

## 2026-07-18 — AI Analyst backend (Overwatch)

### Git merge (`chatbot-dev` → `chatbot-prod`) `[PENDING]`

**New files:**

| Path |
|------|
| `api/schemas/analyst.py` |
| `api/services/analyst_service.py` |
| `api/services/system_health_service.py` |
| `api/services/overwatch_event_bus.py` |
| `api/routers/overwatch.py` |
| `api/routers/system.py` |
| `scripts/overwatch/run_overwatch_signals.py` |
| `scripts/overwatch/run_overwatch_macro.py` |
| `scripts/overwatch/run_overwatch_system.py` |
| `api/services/degradation_cache.py` | Parquet + result cache |
| `api/services/integration_health_store.py` | Tavily/Sheets markers |
| `api/services/analyst_copy_service.py` | Optional Claude copy |
| `tests/test_degradation_cache.py` | Cache perf tests |

**Modified files:**

| Path | Notes |
|------|--------|
| `api/services/degradation_service.py` | 60% watch/breach + weekly trend |
| `api/routers/analytics.py` | `/analyst/alerts`, `/analyst/brief` |
| `api/routers/signals.py` | Docstring aligned to spec |
| `api/main.py` | v1.8.0, register overwatch + system routers |
| `api/rate_limit.py` | SSE + system health rate rules |
| `src/macro_intelligence/output/json_writer.py` | `historical_analogs` block |
| `scripts/install_aws_cron_dual.sh` | Overwatch cron lines |
| `.gitignore` | `overwatch_store/` |
| `docs/api/openapi/mindwealth-v1.json` | OpenAPI export |
| `docs/mindwealth-api-docs/` | v1.8.2 portfolio HANDOFF docs — **pushed `1efaa09` 2026-07-22** |
| `api/routers/portfolio.py`, `portfolio_pipeline_service.py`, etc. | v1.8.2 portfolio HANDOFF — commit `2531daf9a` **local only** (push blocked) |
| `docs/api/changelog.md` | v1.8.0 entry |

### Prod runtime `[PROD-ACTION]`

| Item | Action |
|------|--------|
| `overwatch_store/alert_state.json` | Create `{}` on first deploy (auto-created by cron) |
| `.env` | Confirm `MINDWEALTH_TRADE_STORE`, `ANTHROPIC_API_KEY`, `TAVILY_API_KEY` |
| `config/users.json` | Admin JWT for SYSTEM tab |

### systemd `[PROD-ACTION]`

| Service | Change |
|---------|--------|
| `mindwealth-api.service` | Ensure **1 worker** (in-process SSE bus) |
| `mindwealth-api-dev.service` | Same |

### Cron `[PROD-ACTION]`

```bash
bash scripts/install_aws_cron_dual.sh
```

Adds: signals daily 19:00 ET, macro 18:30 ET Mon–Fri, system every 15m.

### Smoke tests `[PENDING]`

```bash
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8506/api/v1/analytics/analyst/alerts | jq '.count'
curl -s -H "X-API-Key: $KEY" -H "Authorization: Bearer $JWT" http://127.0.0.1:8506/api/v1/system/health | jq '.checks[].status'
curl -N -H "X-API-Key: $KEY" http://127.0.0.1:8506/api/v1/overwatch/stream
```

### Nuxt follow-up (separate repo)

- Point BFF `overwatch.get.ts` at `GET /analytics/analyst/alerts`
- Switch `useOverwatch.ts` to SSE proxy

### Status: `[PENDING]`

---

## 2026-08-17 — Sheet-reply truth audit: live feed defects + dev/prod SSI gap

Investigation only — **no git files to merge from this entry**. It records prod-affecting state found while verifying the 45 `v2_TODOs` replies against dev `:8507` / `:8514`.

### Git (chatbot-dev → chatbot-prod)

None from this audit. The SSI surfaces below are already covered by earlier entries (six-gate votes, `signal_coverage`, freshness annotations, Layer 4 panel, `vix_bypass` A6).

### Live data-feed defects `[PROD-ACTION]` — affect dev **and** prod equally

| # | Defect | Evidence | Effect on the page |
|---|--------|----------|--------------------|
| 1 | **NAAIM scrape returns 0 rows** | `_scrape_naaim()` → empty; `macro_intelligence/data/ssi/naaim_exposure.csv` last row `2026-07-29`; `stale_days=19` | Layer 1 runs **3 of 4**, weights renormalised (AAII 46.2% vs nominal 30%) |
| 2 | **`vix_ratio` NULL since 2026-08-04** | `ssi.db.ssi_daily.vix_ratio` null every date after 4 Aug; `vix_ratio_series()` called directly still returns `0.798` today | `VIX Term Structure | unavailable`; Layer 2 runs **5 of 6** |
| 3 | **CFTC one release behind while data is on disk** | `fetch_cftc_fast_money_net()` → `2026-08-11 = -286,505`; API/positioning still `2026-08-04 = -333,099`, `stale_days=13` | All three CFTC inputs dropped; **Layer 3 = DBMF at 100% weight**; tile reads `Waiting for Friday release` and `next release Fri 14 Aug` (past) |

Likely cause for #3: SSI cron is `0 8 * * 1-5` (04:00 ET) but the TFF ZIP for the Friday 15:30 ET release is refreshed later the same morning (`fut_fin_txt_2026.zip` mtime 10:56 today), so `positioning.json` is written before the new week exists. Fix is scheduling/ordering, not parsing.

No error for #1 or #2 appears in `macro_intelligence/logs/ssi_daily.log` — the pulls fail silently to cache. **Any health check must call the pull functions, not read the log.**

### Dev/prod divergence to resolve before quoting numbers to Rohit

- **CFTC percentile mismatch:** identical `fm_net = -333,099` ranks `fm_pctile 52.9 / rm_pctile 55.5` on dev `:8507` but `87.1 / 35.5` on prod `:8506`. One window is wrong; diff the two `cftc_positioning` tables before either figure is used.
- **Prod payload is missing** `signal_coverage`, `layer2_gate_label` / `conf_long` / `conf_short`, `regime`, `inputs_meta.layer3_cftc` and `spark_data`. Consequence: the "running on N of M · weights renormalised" disclosure and the long/short vote split (sheet rows 35/36/39) **do not exist on the live site**, so those rows cannot be closed on the strength of dev.

### Nuxt follow-up (separate repo `MindwealthUI_Vue`, `ui-dev`)

- Sheet row 72 promised a **stale-date banner + clearer labeling on the SSI page**; not built. Sentiment stamps the topbar from `signal_report_date` (14 Aug) while the SSI body is 17 Aug, with nothing explaining the split.
- CFTC raw rows show 13-day-old values with no freshness marker (only the `COT data` row has one).
- `buildCotFreshnessAnnotation` prints `next_release` verbatim with no future-date check → `next release Fri 14 Aug`.
- Cosmetic: duplicated `z` in Layer 2 sub-lines; `83th` / `53th` / `55th` ordinals; Sentiment `meta.source_files` still `2026-05-12_*`; dead `pct_above_200dma` key in `LAYER1_LABELS`.

### Smoke tests `[PENDING]`

```bash
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8506/api/v1/analytics/sentiment/layers | jq '.positioning.layers.layer1.signal_coverage, .positioning.layer2_gate_label'
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8506/api/v1/analytics/sentiment/layers | jq '.positioning.inputs.layer3_cftc | {fm_net, fm_pctile, position_date, stale}'
.venv/bin/python -c "from src.sentiment_superindex.data.naaim_pull import _scrape_naaim; print(len(_scrape_naaim()))"
```

### Status: `[PENDING]`

---

## 2026-08-18 — Landing page public BFF route (`/api/landing-stats`) — Nuxt repo

**Repo:** `/home/ubuntu/MindwealthUI_Vue` (branch `ui-dev`) — **separate repo**, not `chatbot-dev` → `chatbot-prod`. No files in `MindWealth_UI` change.

**Why:** the Nitro auth gate (commit `7661255`) shipped `isPublicBffPath()` as `return false`, so the public landing page's SSR calls to `/api/performance` and `/api/runic/nightly` returned 401 and all four hero tiles rendered "Could not fetch from server". **Prod `:8512` (www.mindwealth.co) is affected identically.**

### Files to ship (Nuxt repo, currently uncommitted)

| File | Change |
|------|--------|
| `server/api/landing-stats.get.ts` | **new** — public scalars-only route (5 numbers), in-process cache 5 min live / 30 s unavailable |
| `server/utils/require-auth.ts` | `isPublicBffPath()` allowlists `/api/landing-stats` only |
| `composables/useLandingStats.ts` | reads `/api/landing-stats` instead of `/api/performance` + `/api/runic/nightly` |
| `types/api.ts` | adds `LandingStatsResponse` |

### Deploy steps

1. Commit + push on `ui-dev` (not done yet).
2. `npm run build` in `/home/ubuntu/MindwealthUI_Vue` (Node 20 via nvm).
3. `sudo systemctl restart mindwealth-ui.service` (prod `:8512`).
4. Smoke: `curl -s http://127.0.0.1:8512/api/landing-stats` → 200 with `data_source":"live"`; `curl -o /dev/null -w "%{http_code}" http://127.0.0.1:8512/api/performance` → **401**; `curl -s http://127.0.0.1:8512/ | grep -c "Could not fetch from server"` → **0**.

### Status

- Dev `:8514` — `[DONE]` 2026-08-18. Built, restarted, verified: landing-stats 200 live (`avg_win_rate 75.92`, `avg_cagr 11.9`, `function_count 9`, `macro_combo_count 7`), gated routes still 401, landing HTML clean.
- Prod `:8512` — `[PENDING]`. Not restarted; awaiting go-ahead.

### ⚠️ Deploy hazard found while doing this

`mindwealth-ui-dev.service` and `mindwealth-ui.service` share **one** `WorkingDirectory` (`/home/ubuntu/MindwealthUI_Vue`) and therefore **one `.output`**. Building for dev overwrites the prod bundle on disk; prod only keeps serving old code until its process restarts. Any restart — including systemd's `Restart=on-failure` — promotes whatever dev last built, unreviewed. Prod needs its own checkout or its own build output. `[PENDING]` — separate task.

### Env / systemd / secrets

None. No `.env`, no new env var, no unit-file change, no runtime file to copy.

---

## 2026-08-18 — SSI resilience, coverage gate, CFTC completeness, regime feed (W1–W7)

Fixes the 8 findings from the sheet-reply truth audit. **This is a live sizing path** — the
coverage gate can change `ssi_multiplier`, and the CFTC fix changes published percentiles on prod.

### Git (chatbot-dev → chatbot-prod)

**New files**

- `src/sentiment_superindex/data/yahoo_cache.py` — per-ticker close cache with provenance
- `src/sentiment_superindex/data/pull_guard.py` — pull failure/empty logging
- `src/sentiment_superindex/data/cboe_indices.py` — CBOE primary source for VIX / VIX3M / SKEW
- `tests/test_ssi_feed_health.py`

**Modified**

- `macro_intelligence/SSI_CONFIG.yaml` — **new `coverage:` block (required)**
- `src/sentiment_superindex/config.py` — YAML is now the only source; `staleness_policy()` **raises** if the block is missing
- `src/sentiment_superindex/engine/{superindex,positioning,regime_block}.py`
- `src/sentiment_superindex/data/{yahoo_inputs,naaim_pull,put_call_pull,cnn_fear_greed,sp500_breadth,margin_debt_pull,cftc_patterns,pull_all,alignment}.py`
- `src/sentiment_superindex/jobs/daily_run.py`, `scripts/run_ssi_daily.py` (exit 2 when degraded)
- `src/macro_intelligence/data/{cftc_pull,retry_cache}.py`
- `src/macro_intelligence/{output/regime_feed_export.py,jobs/friday_pull.py,analysis/regime_experiments/shadow_backfill.py}`
- `src/portfolio_nav/four_book_engine.py`
- `api/routers/macro.py`, `api/services/{reports_service,macro_service,analyst_service}.py`
- `scripts/export_data_validation.py`

### ⚠ Blocking prerequisite

`SSI_CONFIG.yaml` on prod currently has **no `staleness:` block** and prod's `config.py` has no
`staleness_policy()` at all. After this merge the SSI job **will raise** unless the YAML lands
with it. That is intentional — scoring on a silent code default is what caused the drift. Confirm
`macro_intelligence/SSI_CONFIG.yaml` merged cleanly **before** running the daily job.

### Prod runtime (not in git)

- **CFTC zip cache: no manual action.** Prod holds only `fut_fin_txt_2026.zip`, which is why its
  percentiles rank against ~31 weekly prints (87.1st) where dev uses 156 (52.9th). The
  `_download_frames` completeness fix makes prod **fetch the missing years itself on first run**.
  Expect the first post-deploy run to download ~10 zips (~5 MB) and take longer than usual.
- Expect `fm_pctile` / `rm_pctile` on prod to **change materially** at that point. That is the bug
  being fixed, not a regression — but it is visible, so it is worth telling Rohit before deploy.

### systemd / Nuxt

```bash
sudo systemctl restart mindwealth-api.service
```

Nuxt prod is now a **separate tree** (`/home/ubuntu/MindwealthUI_Vue_prod`, branch
`presentation-prod`, port 8512) — a dev build no longer overwrites the prod bundle, so the Vue
changes need their own merge into that branch plus `npm run build` and a
`mindwealth-ui.service` restart.

### Smoke tests `[PENDING]`

```bash
cd /home/ubuntu/uiv2/prod/MindWealth_UI && .venv/bin/python scripts/run_ssi_daily.py; echo "exit=$?"
```

```bash
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8506/api/v1/analytics/sentiment/layers | jq '{mult: .composite.ssi_multiplier, ok: .composite.coverage_ok, policy: .staleness_policy.max_stale_days, l2: .positioning.layers.layer2.signal_coverage.available_count}'
```

```bash
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8506/api/v1/analytics/sentiment/layers | jq '.positioning.inputs.layer3_cftc | {fm_net, fm_pctile, position_date}'
```

Expect `fm_pctile` on prod to match dev for the same `fm_net` once the zip backfill completes.

### Follow-ups

- **NAAIM has no free source** (public feed moved behind a login 2026-08). Layer 1 runs 3 of 4 on
  both clones until Rohit picks: membership, manual entry, or re-specced weights.
- Coverage thresholds in `SSI_CONFIG.yaml` are **proposed defaults pending sign-off**.
- Trading-day vs calendar-day staleness for daily inputs — open question for Rohit (his C43).
- FRED `BOGZFL224066003Q` 404s for margin debt (no layer uses it).

### Status: `[PENDING]` — not committed or deployed; the dev working tree carries unrelated pre-existing changes, so the commit/merge is the user's call.

---

## 2026-08-25 — CFTC series restated into one unit (E-mini equivalents)

### Git (chatbot-dev → chatbot-prod)
- [ ] New files: `scripts/export_cftc_restated_series.py`, `tests/test_cftc_unit_basis.py`,
      `tests/fixtures/cftc/tff_unit_break_sample.csv`
- [ ] **Not in git:** `macro_intelligence/output/` is gitignored, so the regenerated
      `cftc_tff_sp500_fm_rm_2006_2026.csv` and the new `cftc_tff_sp500_fm_rm_legacy_consolidated.csv`
      do **not** travel with the merge. Run `python scripts/export_cftc_restated_series.py` on prod
      after deploy, or the stale June export stays on disk in the old unit.
- [ ] Modified files: `macro_intelligence/CONFIG.yaml` (`cftc.unit_basis`, `cftc.contract_weights`,
      `cftc.unit_break_ratio`), `src/macro_intelligence/data/cftc_pull.py`
      (`_emini_equivalent_series`, `_positioning_series`, `fetch_cftc_open_interest`,
      `detect_unit_break`), `src/sentiment_superindex/analysis/cftc_episode_metrics.py`
      (`weekly_pctile_series` full-window default), regenerated
      `macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv`

### Dev-only / revert before prod
- [ ] None. `cftc.unit_basis` ships as `emini_equivalent`; `consolidated_line` exists only as a
      documented fallback for regression comparison.

### Prod runtime (not in git)
- [ ] `.env` keys: none.
- [ ] **`macro_intelligence/data_cache/cftc/` must be complete on prod before the first nightly
      after this merge.** The restatement reads the component contract lines, not just the
      Consolidated one, so a partial zip cache now changes the *level* of the series rather than
      only shortening the percentile window. `fut_fin_txt_2006_2016.zip` through the current year
      must all be present. `macro_intelligence/data_cache/` is untracked (not gitignored) — it is
      runtime data and should stay out of the commit; confirm nothing sweeps it in with `git add -A`.

### systemd / Nuxt
- [ ] No unit or Nuxt changes. `mindwealth-api.service` restart on deploy as usual.

### Prod data impact — read before merging
- [ ] **`fm_net` / `rm_net` change scale for every date before 2023-05-02** (x5, plus micro from
      2020-07). Anything storing raw contract counts historically — `cftc_positioning` rows in
      `runic.db`, cached grid outputs, any hard-coded threshold in contracts rather than
      percentile — is in the old unit and must be rebuilt, not merged alongside.
- [ ] **`fm_pctile` / `rm_pctile` will move on prod** for recent dates: the window no longer spans
      a unit change. Expect the Sentiment Layer 3 panel and any combo leg reading
      `cot_fast_money` to shift on the first nightly. This is the fix, not a regression — but it
      should not surprise anyone on the call.
- [ ] The displayed positioning cuts (`squeeze fm_pctile_max: 10`, `liquidity_exit
      fm_pctile_min: 80`) are unchanged, and remain **unvalidated** — Rohit sir is still holding
      sign-off and has asked that no placeholder ships.

### Smoke tests
- [ ] `pytest tests/ -k cftc` → 44 + 9 new pass
- [ ] `python scripts/export_cftc_restated_series.py` → 1054 weeks, 2006-06-13 → latest,
      `unit breaks: none`, first ranked week 2009-06-02
- [ ] After deploy:
      `curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8506/api/v1/analytics/sentiment/layers | jq '.positioning.inputs.layer3_cftc'`
      → `fm_net` in E-mini equivalents (order 10^5-10^6, negative), `fm_pctile` present

### Grid re-run (2026-08-25, same change set)
- [ ] Modified: `src/sentiment_superindex/analysis/cftc_grid_v2.py`, `cftc_episode_metrics.py`,
      `cftc_report_format.py`, `scripts/compile_cftc_pattern_threshold_report.py`,
      `scripts/export_cftc_threshold_report_pdfs.py`, `scripts/build_cftc_six_point_report.py`,
      `docs/ssi_validation/data_gap_report_2026-06-06.md`
- [ ] Regenerated docs: `docs/ssi_validation/CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260825.md`,
      `docs/ssi_validation/_generated/cftc_*_20260825.md`, and the grid JSONs under
      `macro_intelligence/analysis/ssi_validation/`
- [ ] **No display change ships from this.** Sign-off is still held: the recommended cell runs at par
      (excess-hit 57.14% vs PAR 56.82%) and LIQUIDITY EXIT cannot fire while the RM leg stays high.
      The positioning panel keeps its current cuts and its unvalidated label.
- [ ] Block bootstrap still to run (`scripts/run_cftc_rohit_rerun.py` without `--no-bootstrap`).

### Stored-history rebuild (2026-08-25) — REQUIRED ON PROD, not optional
- [ ] New file: `scripts/rebuild_cftc_stored_history.py`
- [ ] **`runic.db` on prod carries the 2023-05-02 unit seam in stored rows.** Fixing the pull does not
      repair rows already written. On dev: 0 of 672 pre-2023 `daily_readings.CFTC` rows matched the
      restated series, stored percentiles were off by a mean of 5.2 points (20% of days >10 points),
      and Combo E's `CFTC >= 85th` leg flipped on 22 days. Prod will show the same.
- [ ] After the code merge and before trusting any CFTC-derived output on prod, run:
      `python scripts/rebuild_cftc_stored_history.py --db <prod runic.db>` (dry run first, it prints
      the diff and writes nothing), then re-run with `--apply`. It takes a timestamped backup itself
      and refuses to run if the source series still has a unit break.
- [ ] Expected after: raw 100% match both sides of the seam, percentile error 0.0, Combo E leg
      disagreement 0 days.
- [ ] **Order matters:** code merge → `export_cftc_restated_series.py` → `rebuild_cftc_stored_history.py`
      → restart. Running the rebuild against the old code would write the old units back.

### 2026-08-26 additions
- [ ] New file: `scripts/oos_check_fm5_cells.py`
- [ ] Modified: `api/main.py` (**API 1.13.0**), `src/sentiment_superindex/analysis/cot_fm_long_gate.py`,
      `vix_fm_washout.py`, `scripts/rebuild_cftc_stored_history.py`,
      `scripts/compile_cftc_pattern_threshold_report.py`
- [ ] **API docs submodule pushed** (`divsum127/mindwealth-api-docs` `main` @ `5c45368`) — parent pointer
      travels with the `chatbot-dev` commit. Documents the unit change as **breaking for cached client
      history** despite the response shape being unchanged.
- [ ] **The rebuild script now covers four columns, not two.** Combo detection reads
      `unconditional_pctile`, not `pctile_rank_3yr`. On dev, 473 `daily_readings` rows and 478
      `emission_vectors` rows were still on old-unit percentiles after the first pass. Use the current
      version of the script on prod — an earlier copy would leave combo detection wrong.
- [ ] **`combo_fires` is NOT repaired by the script and prod will have the same problem.** 4,599 rows
      carry CFTC as a leg; 2,337 sit on a moved percentile, with 1,080 crossing the 15th boundary, 777
      the 25th and 115 the 85th. Fixing these needs a combo-detector replay, which also re-keys
      `forward_returns` and moves published hit rates. **Decision required before prod cutover** —
      either replay, or accept and label the pre-2026-08 combo history as computed on the old units.

### 2026-08-27 — combo replay done on dev; prod sequence is now fixed and order-critical
- [ ] New file: `scripts/replay_cftc_combo_fires.py`
- [ ] Modified: `scripts/rebuild_cftc_stored_history.py` (**`--align-from` is not optional on prod**)
- [ ] **Run the prod steps in exactly this order.** Any other order writes wrong data:
      1. merge + pull code
      2. `python scripts/export_cftc_restated_series.py`
      3. `python scripts/rebuild_cftc_stored_history.py --db <prod runic.db> --align-from <a copy of
         the prod DB taken *before* step 3>` — take that copy first, it is the only record of the
         original row-to-print alignment. Without `--align-from` the rebuild advances ~7% of rows to
         a fresher print than the pipeline had at the time, which is look-ahead and moves combo fires.
      4. `python scripts/replay_cftc_combo_fires.py --db <prod runic.db> --baseline <same pre-rebuild
         copy>` — dry run first. Without `--baseline` it cannot tell which dates moved and degrades
         to a dedupe pass.
      5. restart `mindwealth-api.service`
- [ ] Expected on prod, from the dev run: ~167 of ~1,065 dates touched, ~1,367 CFTC-leg rows replaced
      by ~1,073, ~268 duplicates removed, `forward_returns` refilled with 0 orphans and 0 missing.
- [ ] **Published hit rates will move on prod too**: 3m hit B 74.3 → 71.5, D 70.3 → 68.0,
      E 76.6 → 75.0, F unchanged. Counts drop (D 454 → 341, B 276 → 193). Tell anyone quoting the old
      figures before they see it in the UI.
- [ ] Non-CFTC combo history is untouched by design (10,793 rows before and after on dev) — verify the
      same holds on prod after the run.

### Status: `[PENDING]` — dev complete and verified (`chatbot-dev`, API 1.13.0). Sign-off still held by Rohit sir, so no display change ships; the prod data steps above are required and order-critical.

---

## 2026-09-03 — Dev API port 8507 opened in the AWS security group (host change, no git)

### Git (chatbot-dev → chatbot-prod)

- **None.** No source, config or runtime file changed. Diagnosis was read-only.

### Dev-only / revert before prod

- **None.** The change is additive on the dev port only. Prod `:8506` already had
  its inbound rule and was untouched.

### Prod runtime (not in git)

- **Nothing to copy.** Recorded here for the standing fact it surfaced:
  `API_KEY` is one shared secret and **dev and prod currently hold the identical
  48-character value** (dev `.env:15`, prod `.env:13`). `api/dependencies.py:49`
  compares the `X-API-Key` header to it by exact equality — there is no key table.
  Since dev `:8507` is now reachable from the whole internet, a leak on the dev side
  is a prod credential leak.
  - **Follow-up, not yet done:** give dev its own `API_KEY`, restart the dev API
    service, reissue to Rohit sir over WhatsApp. Prod's value stays as-is so no
    prod caller breaks. Offered to the user on 2026-09-03; left as their call.

### systemd / Nuxt

- **None.** No unit file or Nuxt env touched. `API_KEY` is not set in
  `/etc/systemd/system/mindwealth*.service`; each service reads the `.env` in its
  own clone.

### AWS (console change, already applied)

- Instance `i-04ce99e3f32de2153`, region `eu-north-1`, security group `launch-wizard-6`.
- Inbound rule added by the user in the console: **Custom TCP, port 8507, source `0.0.0.0/0`**.
- Applied because nothing on the box can do it: no IAM instance role is attached
  (IMDS `iam/security-credentials/` → 404) and `~/.aws` holds no credentials, so
  `aws sts get-caller-identity` returns `NoCredentials`.
- **Optional tightening:** Rohit sir offered his source IP so the rule can be
  scoped to a `/32`. One console edit; nothing else depends on it.

### Smoke tests

- External no key: `curl -s -o /dev/null -w '%{http_code}' http://51.20.53.218:8507/api/v1/health`
  → `401` in 3ms. Was an 8s timeout before the rule.
- External with key: same URL with `-H "X-API-Key: $API_KEY"` → `200`,
  `{"status":"ok","version":"1.14.0","conviction_store_writable":true}`.
- Public surface confirmed closed: `/docs`, `/redoc`, `/openapi.json` all `404`
  (disabled via `_docs_enabled`, `api/main.py:69-71`); every route including
  `/api/v1/health` carries `Depends(require_api_key)`; slowapi rate limiting active.
- **Caveat:** probes originated on the instance against its own public IP. That path
  hairpins through the internet gateway and is evaluated by the security group — the
  before/after flip proves the rule took effect — but it is not a third-party
  vantage point. Rohit sir to confirm from his own network.

### Fallback if a future port is blocked and nobody can reach the console

`/etc/nginx/sites-enabled/mindwealth-ui-dev` already serves `server_name 51.20.53.218`
on `:80` (→ dev Nuxt `127.0.0.1:8514`), and `:80`/`:443` are externally reachable.
Adding a `location /dev-api/` block proxying to `127.0.0.1:8507` exposes the dev API
with **no AWS access required**. Not used on 2026-09-03; kept as the documented escape hatch.

### Status: `[DONE]` 2026-09-03 — SG rule live and verified. The dev/prod key split remains `[PENDING]`.


## Template for future entries

Copy for each new dev feature:

```markdown
## YYYY-MM-DD — Short title

### Git (chatbot-dev → chatbot-prod)
- [ ] New files: ...
- [ ] Modified files: ...

### Dev-only / revert before prod
- [ ] ...

### Prod runtime (not in git)
- [ ] `.env` keys: ...
- [ ] `config/...` create/copy: ...
- [ ] Bootstrap/migration scripts: ...

### systemd / Nuxt
- [ ] ...

### Smoke tests
- [ ] ...

### Status: [PENDING] | [DONE] YYYY-MM-DD
```

---

## Change log (this document)

| Date | Change |
|------|--------|
| 2026-09-03 | Dev API port 8507 opened in AWS SG `launch-wizard-6`; dev/prod share one `API_KEY` (split pending) |
| 2026-08-25 | CFTC series restated into E-mini equivalents; **pre-2023-05-02 `fm_net`/`rm_net` change scale x5 — stored contract counts must be rebuilt, not merged**; complete `data_cache/cftc/` is now a hard prerequisite |
| 2026-08-18 | SSI resilience + coverage gate + CFTC zip completeness + regime feed currency; **SSI_CONFIG.yaml `staleness:` block is now a hard prerequisite on prod** |
| 2026-08-17 | Sheet-reply truth audit: 3 silent live feed defects (NAAIM scrape, `vix_ratio`, CFTC one release behind), dev/prod CFTC percentile mismatch, prod missing `signal_coverage` + gate label |
| 2026-08-17 | Logged `pytest` → `run_nightly(as_of="2024-09-18")` clobbering the live `runic_output.json`; prod latent, fix pending |
| 2026-07-27 | Sizer `pnl_rows`/`positions` gained `cross_function_exit`/`asset_class`/`status`; fixed `_parse_signal_meta` interval bug that made `implied_natural_exit_date` always `null` |
| 2026-07-22 | Fundamentals `_df_row`/`_df_ttm_sum` sort-order fix (TTM revenue/FCF/EBITDA/debt) + full 193-ticker recalc |
| 2026-07-22 | Moved `resolve_auto_scenario()` (D4 AUTO) thresholds into `portfolio_policy.yaml` |
| 2026-07-22 | Daily personal-book (`book_id=personal`) snapshot job — starts real NAV history going forward |
| 2026-07-22 | macro_intelligence Priority-1 audit fixes: Fed cycle PAUSING resurrection bug (T-01), VIX single-day spike detection (T-03) |
| 2026-07-22 | Portfolio Backend Remaining Build (Phases 0-9): policy config, D1 sizing, eviction engine, Axiom 2 rebalance, four-book NAV replay, AUTO/MANUAL scenarios, alerts, regime history, personal book CRUD |
| 2026-07-18 | AI Analyst backend: analyst alerts, system health, SSE, overwatch cron |
| 2026-07-16 | D6: analytics collapse helpers + Combo C min-n guard (`insufficient episodes`) |
| 2026-07-11 | Release A prod deploy: merge `chatbot-prod` `1f84f86ad`, prod env/bootstrap, Nuxt BFF `7661255`, smoke tests |
| 2026-06-30 | Initial auth + activity logging migration checklist; documented Nuxt → `:8507` dev shortcut |
## 2026-09-26 — Macro audit MW-010 to MW-013

### Git (chatbot-dev → chatbot-prod)
- [ ] Backend commit `0f73f06af`: `api/services/macro_service.py`, `src/macro_intelligence/data/macro_calendar.py`, `tests/test_macro_audit_regressions.py`
- [ ] Frontend commit `a7148df`: Macro overview children, page tab mounting, CFTC mapper/types/formatter, and Macro regression tests

### Dev-only / revert before prod
- [x] None. The release boundary, evidence metadata, signed CFTC label, and hydration fixes are environment-independent.

### Prod runtime
- [x] No environment variables, database migrations, or manual data edits required. Read-time sanitization protects existing poisoned future rows; later ingestion clears their future actual/surprise fields.

### systemd / Nuxt
- [ ] Merge backend commit to `chatbot-prod`, build the corresponding frontend commit in the production checkout, then restart only the production services through the production deployment workflow.

### Smoke tests
- [ ] Confirm future CPI events retain consensus but return null actual/surprise before release.
- [ ] Confirm Combo C displays canonical sample size and minimum, not the removed 83% claim.
- [ ] Confirm negative CFTC contracts render NET SHORT.
- [ ] Load `/macro` twice, require zero hydration messages, then open all six tabs including Analog.

### Status: [PENDING] production promotion. Dev verified 2026-09-26; production untouched.

## 2026-09-26 — Sentiment audit MW-014 and MW-015

### Git (ui-dev → production UI release)
- [ ] Frontend commit `83bfcc0`: live SSI coverage summary/banner/topbar, exact Sentiment and Macro VIX-ratio definitions/dates, and `test/sentiment-audit-regressions.spec.ts`.
- [ ] Push `ui-dev` after rotating/fixing the stored `divsum127` PAT. The required push script currently fails authentication.

### Dev-only / revert before prod
- [x] None. Coverage derives from the existing API contract and the ratio labels document the existing formulas.

### Prod runtime
- [x] No environment variable, backend endpoint, database, cache, or migration change is required.

### systemd / Nuxt
- [ ] Merge/release frontend commit `83bfcc0` through the production UI workflow, run a clean production build in the production checkout, and restart only the production UI service.

### Smoke tests
- [ ] With NAAIM unavailable, confirm `/sentiment` shows the live active/designed count and composite degraded-coverage warning.
- [ ] Confirm Layer 1 names NAAIM's last observation and says weights are renormalised.
- [ ] Confirm Sentiment defines VIX/VIX3M as 30-day ÷ 93-day and Macro defines VXTS as 93-day ÷ 30-day.
- [ ] Confirm both ratio rows show their own dates and do not imply different-date values must be exact reciprocals.
- [ ] Require zero browser warnings/errors on cold `/sentiment` and `/macro` loads.

### Status: [PENDING] production promotion. Dev `:8514` verified 2026-09-26; production untouched; remote push blocked by invalid PAT.

## 2026-09-26 — Conviction sizing safeguard MW-016

### Git (ui-dev → production UI release)
- [ ] Frontend commit `34eb17c`: final CANCEL/YIELD TRAP zero-size gate, exact-source-row dedupe and MW-016 regressions.
- [ ] Push `ui-dev` after fixing the stored `divsum127` PAT.

### Dev-only / revert before prod
- [x] None. This is a final safety boundary and exact duplicate suppression.

### Prod runtime
- [x] No backend, environment, database, cache or migration change required.

### Smoke tests
- [ ] Assert every `/api/conviction` CANCEL/YIELD TRAP row has `sizeModifier=0%`.
- [ ] Confirm only one exact CSCO source row renders and it reads `CANCEL / 0%`.
- [ ] Confirm non-identical same-ticker rows are not removed; MW-009 feed/dedup policy remains separate.
- [ ] Require a clean Conviction console and no Vue duplicate-key warning.

### Status: [PENDING] production promotion. Dev verified 2026-09-26; production untouched; remote push blocked by invalid PAT.

## 2026-09-26 — Admin invite role accessible name MW-034

### Git (`ui-dev` to production UI release)

- [ ] Frontend commit `8d85bc8`: visible/native Role label for the Admin invite selector and mounted accessibility regression.
- [ ] Push `ui-dev` after fixing the stored `divsum127` PAT, then promote through the standard UI release workflow.

### Prod runtime and smoke tests

- [x] No backend, environment, database, cache or migration change is required.
- [ ] Sign in as an admin and open `/admin/users`; require the accessibility tree to expose combobox `Role` and native `label.control` association.
- [ ] Tab from email through name to Role, change User/Admin and restore User without submitting an invite.
- [ ] Verify 390px layout, no horizontal overflow and a clean console.

### Status: [PENDING] production promotion. Dev `:8514` and Sheet retest row 39 passed; production untouched; remote push blocked by invalid PAT.

## 2026-09-26 — Route-scoped terminal data loading MW-036

### Git (`ui-dev` to production UI release)

- [ ] Frontend commits `1f39716`, `532f8c9` and `182b36f`: route-scoped layout data, on-demand Analyst/Overwatch, cold API budget and Portfolio cache reuse.
- [ ] Push `ui-dev` after fixing the stored `divsum127` PAT, then promote through the standard UI release workflow.

### Prod runtime and smoke tests

- [x] No backend, environment, database, cache or migration change is required.
- [ ] From cleared browser state at 390x844, sign in and capture all Dashboard API response bodies. Require total <=250,000 bytes and no full `/api/portfolio`, `/api/conviction` or `/api/overwatch` request.
- [ ] Open AI Analyst and require Overwatch to load on demand; close/reopen it and verify polling still works.
- [ ] Navigate Dashboard, Signals, Macro, Sentiment, Conviction, Portfolio and Overwatch; require correct H1/data, no mobile overflow and a clean console.
- [ ] On first Portfolio visit, require exactly one full model-book request.

### Status: [PENDING] production promotion. Dev measured 64,013 API bytes, 97.3% below baseline, and Sheet retest row 40 passed. Production untouched; remote push blocked by invalid PAT.

## 2026-09-26 — Portfolio cancellation allocation safeguard MW-019

### Git (`chatbot-dev` to `chatbot-prod`)

- [ ] Backend commit `9f62d67d2`: final zero-allocation verdict gate in `api/services/portfolio_service.py` and `tests/test_portfolio_audit_regressions.py`.
- [ ] Push `chatbot-dev` after fixing the invalid stored `divsum127` PAT, then merge through the standard production workflow.

### Dev-only / revert before prod

- [x] None. This is an environment-independent capital-safety boundary.

### Prod runtime

- [x] No environment variable, database, cache or manual data migration is required.
- [ ] Restart only the production API after the approved merge. Do not copy dev runtime portfolio data into production.

### Smoke tests

- [ ] Run `tests/test_portfolio_audit_regressions.py`, `tests/test_api_portfolio.py` and `tests/test_portfolio_backend_engines.py` on the release commit.
- [ ] Scan every Portfolio row whose verdict is `CANCEL`, `CANCEL BUY` or `YIELD TRAP`; require `blocked=true`, `size_tier=BLOCKED`, `allocation_usd=0`, `allocation_pct=0` and the verdict in `blocked_reason`.
- [ ] Confirm MAR renders `BLOCKED / $0` and that no manual override is applied unless its authority and state are explicitly present.
- [ ] Retest the existing production book separately; do not assume dev's 258 gated rows or MAR population is identical.

### Status: [PENDING] production promotion. Dev verified in backend commit `9f62d67d2`; production untouched; remote push blocked by invalid PAT.

## 2026-09-26 — Portfolio conviction population disclosure MW-020

### Git (`chatbot-dev` / `ui-dev` to production)

- [ ] Backend commit `d78960fc8`: explicit Portfolio conviction row/name population contract and regression fixture.
- [ ] Frontend commit `880559b`: Risk and Overview dual-unit rendering, exclusions, mapper/types and component regressions.
- [x] API docs commit `3002b45` pushed to the documentation repository.
- [ ] Push the backend/frontend dev branches after valid non-interactive GitHub credentials are available, then merge through the normal production workflows.

### Dev-only / revert before prod

- [x] None. The contract preserves legitimate signal legs and adds investor-facing disclosure; it does not rewrite runtime portfolio data.

### Prod runtime

- [x] No environment variable, database, cache or manual data migration is required.
- [ ] Restart the production API and UI only after approved merges. Do not copy dev portfolio data into production.

### Smoke tests

- [ ] Run the MW-020 backend regression, Portfolio API tests, portfolio engine tests and frontend Portfolio regression suite on the release commits.
- [ ] Require tier signal-position totals to equal `population_count`, per-tier unique ticker totals to equal `unique_ticker_count` when `tier_conflict_ticker_count=0`, and example-name lists to be unique.
- [ ] Confirm Overview and Risk show both units, as-of date and explicit N/A/other-blocked exclusions from the production payload.
- [ ] Check desktop/mobile overflow and require a clean browser console, separating any pre-existing global rate-limit issue under MW-044.

### Status: [PENDING] production promotion. Dev verified in backend `d78960fc8` and frontend `880559b`; production untouched; app-repo remote sync blocked by credentials.

## 2026-09-26 — Portfolio correlation trigger disclosure MW-021

### Git (`chatbot-dev` / `ui-dev` to production)

- [ ] Backend commit `43de81e32`: structured correlation and exposure trigger contract, Portfolio/Overview alerts and boundary tests.
- [ ] Frontend commit `98f2716`: BFF mapping, types and exact Risk wording.
- [x] API docs commit `7ecdcbe` pushed; parent pointer recorded in `d35789895`.
- [ ] Push app dev branches after credentials are restored, then merge through the standard production workflows.

### Dev-only / revert before prod

- [x] None. Existing threshold values are unchanged; only their independent outcomes are made explicit.

### Prod runtime and smoke tests

- [x] No environment, database, cache or data migration is required.
- [ ] Run MW-021 below/equal/above-cap boundaries and related Portfolio suites on the release commit.
- [ ] Confirm the 0.88/17.6% pair says correlation action, exposure within cap and no trim; confirm any >20% pair supplies the actual cap-breach recommendation.
- [ ] Verify Risk, Overview and alert feed wording agrees and the console is clean.

### Status: [PENDING] production promotion. Dev verified; production untouched; app-repo remote sync blocked by credentials.

## 2026-09-26 — Truthful disconnected Brokerage state MW-022

### Git (`ui-dev` to production UI release)

- [ ] Frontend commit `714c056`: disconnected Brokerage component, supported-ledger-only requests and MW-022 regression.
- [ ] Push `ui-dev` after valid credentials are available, then merge through the normal UI production workflow.

### Dev-only / revert before prod

- [x] None while IBKR Phase 8 is unavailable. When a verified integration is delivered, replace the static pending branch only with an authoritative connection flag and data timestamp.

### Prod runtime and smoke tests

- [x] No backend or data migration is required for the disconnected-state release.
- [ ] Select Brokerage and require the not-connected/no-query state, zero `book_id=brokerage` requests, no account metrics and no console errors.
- [ ] Check desktop and mobile, then switch to Model and Personal to confirm their supported ledgers still render.

### Status: [PENDING] production promotion. Dev verified in frontend `714c056`; actual IBKR integration remains Phase 8; production untouched.

## 2026-09-26 — Distinct Overwatch sidebar views MW-023

### Git (`ui-dev` to production UI release)

- [ ] Frontend commit `fd57e1c`: five explicit Overwatch view branches, named empty states, status-literal correction and regressions.
- [ ] Push `ui-dev` after valid credentials are restored, then merge through the normal UI production workflow.

### Prod runtime and smoke tests

- [x] No backend, environment, database, cache or migration change is required.
- [ ] Click Function Health, Degradation Alerts, Data Pipeline, Auto-Correction Log and Version Monitor; require a unique heading/body for each selection.
- [ ] Require unavailable telemetry to show a named empty state, not stale health content, and check desktop/mobile plus console.

### Status: [PENDING] production promotion. Dev verified in frontend `fd57e1c`; production untouched; remote sync blocked by invalid credentials.

## 2026-09-26 — Lossless AI Analyst alert grouping MW-024

### Git (`ui-dev` to production UI release)

- [ ] Frontend commit `b87f44e`: exact-key grouping utility, lossless trade-row drill-down, explicit count units, group pagination and four regressions.
- [ ] Push `ui-dev` after fixing the stored PAT, then merge through the normal UI production workflow.

### Prod runtime and smoke tests

- [x] No backend/data migration is required. All source alerts remain retained.
- [ ] Reconcile `/api/overwatch` source counts to the ACTIVE and SIGNALS unit labels.
- [ ] Require SFTBY to render once, expand to every retained trade row and show the worst P&L representative without merging a distinct trigger.
- [ ] Check group-based pagination, 390px overflow, details target and console.

### Status: [PENDING] production promotion. Dev verified in frontend `b87f44e`; production untouched; remote push blocked by invalid PAT. Repo-wide typecheck debt is separate and has zero MW-024-file errors.

## 2026-09-26 — Terminal invalid-invite states MW-025

### Git (`ui-dev` to production UI release)

- [ ] Frontend commit `f334922`: missing/invalid terminal-state gate, recovery UX and three-state regression.
- [ ] Push `ui-dev` after fixing the stored PAT, then merge through the normal UI production workflow.

### Prod runtime and smoke tests

- [x] No backend, environment, database, cache or migration change is required.
- [ ] Open `/accept-invite` without a token and require zero form/password/submit controls plus the recovery action.
- [ ] Open a current invite link and require the usable two-password form.
- [ ] Use a non-production fake token once and require the expected 400 to replace the form with the terminal recovery state. Do not consume a real invitation during smoke testing.
- [ ] Check desktop/mobile overflow and keyboard focus.

### Status: [PENDING] production promotion. Dev verified in frontend `f334922`; production untouched; remote push blocked by invalid PAT.

## 2026-09-26 — Public-route protected-call isolation MW-028

### Git (`ui-dev` to production UI release)

- [ ] Frontend commit `c6452ab`: shared public-route helper, session-hydration guard, middleware reuse, authenticated Analyst mount and regressions.
- [ ] Push `ui-dev` after fixing the stored PAT, then merge through the normal UI production workflow.

### Prod runtime and smoke tests

- [x] No backend, environment, database, cache or migration change is required.
- [ ] In a clean signed-out context, open Landing and Invite for more than 60 seconds and require zero `auth/me`, Overwatch, page-alert or chat-history requests and no Analyst controls.
- [ ] Open Login and confirm an existing valid session still redirects through its single intentional middleware check.
- [ ] Sign in and confirm a protected route hydrates the user and restores the Analyst normally.

### Status: [PENDING] production promotion. Dev verified in frontend `c6452ab`; production untouched; remote push blocked by invalid PAT.

## 2026-09-26 — Analyst VIX/CAPE regime grounding MW-029

### Git (`chatbot-dev` to production API release)

- [ ] Backend commit `a4d05c292`: SOURCE D VIX/CAPE variable formatter and deterministic complete/missing-date regressions.
- [ ] Push `chatbot-dev` after fixing the stored PAT, then merge through the standard backend production workflow.

### Prod runtime and smoke tests

- [x] No environment, database, cache or data migration is required.
- [ ] Ask a fresh Analyst session for current internal VIX and CAPE regimes with exact fields/dates.
- [ ] Reconcile VIX level/tier/percentile and CAPE level/tier/percentile with the production Runic payload. Require separate volatility/valuation wording and no invented variable source date.
- [ ] Run the focused macro-context tests and related chatbot API/page-context suite on the release commit.

### Status: [PENDING] production promotion. Dev verified in backend `a4d05c292`; remote push blocked by invalid PAT. Operationally, the unchanged production process was accidentally restarted during dev verification, but no production code/data/config was changed.

## 2026-09-26 — Shareable Conviction depth MW-017

### Git (ui-dev → production UI release)
- [ ] Frontend commit `5f24ec7`: sibling Conviction breadth/depth routes, ticker URL/query restoration, dynamic terminal configuration, accessible FS labels and MW-017 regressions.
- [ ] Push `ui-dev` after providing a valid non-interactive GitHub credential. The branch-aware helper rejected `ui-dev`; direct push then failed because no username/token was available.

### Dev-only / revert before prod
- [x] None. The route follows the newest developer specification found by the refer review. Older `/fs` and `/fs-depth` aliases are not implemented.

### Prod runtime
- [x] No backend, environment, database, cache or migration change required.

### Smoke tests
- [ ] From Conviction, click an equity FS action and require `/conviction/:ticker` with the requested ticker and depth layer.
- [ ] Reload the depth URL directly, switch layers and tickers, and verify terminal chrome remains intact.
- [ ] Use Back to breadth and require `/conviction?ticker=:ticker` with the matching row selected and drawer open.
- [ ] Verify browser history, `/conviction/UNKNOWN`, 390px body width, target sizes and a clean console.
- [ ] Retest alongside MW-044 so auth-check throttling cannot falsely redirect the release smoke test to Login.

### Status: [PENDING] production promotion. Dev `:8514` verified 2026-09-26; production untouched; remote push blocked by missing/invalid GitHub credentials.

## 2026-09-26 — Conviction dimension disclosure MW-043

### Git (ui-dev → production UI release)
- [ ] Frontend commit `584b184`: dynamic per-record BQ dimension count, optional/conditional-factor disclosure and 15/16 fixture regressions.
- [ ] Push `ui-dev` after fixing the stored `divsum127` PAT.

### Dev-only / revert before prod
- [x] None. The change documents the existing record-specific API array and does not alter scoring.

### Prod runtime
- [x] No backend, environment, database, cache or migration change required.

### Smoke tests
- [ ] Open at least one equity Conviction drawer and reconcile the heading count with `detail.dimensions.length` and the visible tile count.
- [ ] Confirm the fixed `15 business-quality dimensions` copy is absent.
- [ ] Confirm the per-record optional/conditional-factor note is visible and the browser console is clean.

### Status: [PENDING] production promotion. Dev verified 2026-09-26; production untouched; remote push blocked by invalid PAT.

## 2026-09-29 — Claude report SBI breadth stance output

### MindWealth core rollout

- [x] Updated `/home/ubuntu/MindWealth/send_email.py` to read the producer's `signal_label` contract and distinguish inactive from unavailable data.
- [x] Renamed the emitted field from `SSI breadth stance` to `SBI breadth stance` so it names the Combined Signal Breadth Indicator source correctly.
- [x] Added `/home/ubuntu/MindWealth/tests/test_regime_context.py`; focused and complete core suites pass.
- [x] No MindWealth UI files, environment variables, runtime data copies, systemd units or Nuxt builds are required.
- [x] No dev-only setting needs reverting. The nightly cron runs from the MindWealth core working tree, so the fix is effective for the next run.

### Smoke test

- [x] Deterministic regime-context reproduction prints `SBI breadth stance: Long` for the current active payload shape.
- [x] Confirmed in `/home/ubuntu/MindWealth/trade_store/US/2026-09-30_claude_signals_report.txt`: the next generated report shows `SBI breadth stance: Long` for the active `signal_label` and no longer falls back to `not available`.

### Status: [DONE] next-nightly artifact confirmed 2026-10-03; code and tests were verified 2026-09-29.

## 2026-09-29 — SBI percentile strength and active-level website fix

### Git (`ui-dev` → production UI release)

- [ ] Promote frontend source: `utils/sbi-breadth.ts`, `server/utils/mindwealth-data.ts`, `server/utils/mock-data.ts`, `server/utils/unavailable-data.ts`, `types/api.ts`, `pages/signals.vue`, `test/sbi-breadth.spec.ts`.
- [ ] Include updated frontend contract/status docs: `docs/FRONTEND_DATA_CONTRACT.md`, `docs/SIGNALS_BACKEND_REQUIREMENTS.md`, `docs/DASHBOARD_BACKEND_REQUIREMENTS.md`, `docs/URGENT_ITEMS_BACKEND_VS_FRONTEND.md`.
- [ ] Include UI-repo semantic correction: `docs/documentation/REPORTS.md`.

### Dev-only / runtime changes

- [x] None. No environment variable, database, cache, runtime file, systemd unit or backend API change is required. The existing generic reports endpoint already serves `breadth_entry.csv`.

### Production smoke tests

- [ ] Open Signals → SBI and reconcile the Combined row with the latest `breadth.csv`: long/short counts, top-decile levels and percentiles must match exactly.
- [ ] On a `<=10` Combined long day, require `EXTREME LONG BREADTH`, exact `count vs level`, and “lower is stronger”; require equivalent short behavior on a short trigger.
- [ ] Reconcile the Active S&P 500 Stance direction/date/price with `breadth_entry.csv` and confirm a persisted stance remains distinct from today's new-trigger status.
- [ ] Check desktop and 390px layouts, API errors and browser console. Confirm the removed fabricated “asset breadth” and bearish inversion do not reappear.

### Status: [PENDING] production promotion. Source, 118-test suite and production build verified 2026-09-29; no service or production checkout changed.

## 2026-10-03 - Macro Runic A to E evidence, state and wording corrections

### Git (`chatbot-dev` to production API release)

- [ ] Isolate and commit the task-specific hunks from the dirty development tree. Required source paths: `macro_intelligence/CONFIG.yaml`, `api/services/macro_service.py`, `src/macro_intelligence/db/migrate.py`, `src/macro_intelligence/db/schema.sql`, `src/macro_intelligence/engine/combo_detector.py`, `src/macro_intelligence/engine/combo_c_cancel.py`, `src/macro_intelligence/engine/combo_metadata.py`, `src/macro_intelligence/jobs/nightly_run.py`, `src/macro_intelligence/output/briefing_renderer.py`, and `src/macro_intelligence/output/json_writer.py`.
- [ ] Include focused regressions: `tests/test_combo_metadata.py`, `tests/test_combo_c_entry_invariant.py`, `tests/test_macro_overview_issue_regressions.py`, plus only the task-related fixture hunks in `tests/test_api_macro.py`.
- [ ] Include the reconciled methodology/status docs: `docs/MACRO_INTELLIGENCE_MASTER.md`, `docs/mindwealth_ui_job_status.md`, `docs/mindwealth_ui_repo_job_status_details.md`, and this migration block.
- [ ] Push `chatbot-dev`, merge through the normal `chatbot-prod` process, then pull into the protected production clone. Do not hand-edit `/home/ubuntu/uiv2/prod/`.

### Database and runtime state

- [ ] Back up the production Runic SQLite database before schema/state work.
- [ ] Run the normal database initializer/migration so `combo_c_cancel.entry_date` exists.
- [ ] Re-run the nightly job through the approved operational path. Require an invalid legacy Combo C row with no recorded valid entry to resolve inactive; do not manually manufacture an `entry_date`.
- [ ] Confirm Combo F is `EXPIRED` after week 26 and does not silently restart while SPX remains in the same above-50WMA cycle.
- [x] No new environment variable, secret or dev-only configuration is required.

### Frontend release

- [ ] Promote the task-specific Nuxt source with the backend: `components/runic/RunicCombosPanel.vue`, `utils/runic-combo-display.ts`, `server/utils/runic-mappers.ts`, `server/utils/runic-mock-data.ts`, the Macro contract hunk in `types/api.ts`, and `test/macro-audit-regressions.spec.ts`.
- [ ] Rebuild and restart the frontend only through the standard deployment workflow after the production API is updated.

### Smoke tests

- [x] Source TestClient checks returned 200 for `/api/v1/macro/combos`, `/api/v1/macro/status`, and `/api/v1/macro/overview/kpis`.
- [x] Focused Macro regression suite: 81 passed; complete API suite: 195 passed, 1 skipped.
- [x] Full MindWealth core suite: 100 passed.
- [x] Full Nuxt suite: 121 passed, 1 todo; production build passed.
- [x] Authenticated dev API check: A says `EASY MONEY OR TIGHT MONEY`; B says `74.8%`, 3M, `n=274`; C is inactive with the hot-CPI entry rule and no invalid 2026-09-04 episode; D says `56.5%` at 1W and `43.5%` at 2W, both `n=46`; E says pending with one unmet CFTC leg and no `18.3%` badge.
- [ ] Repeat the authenticated API check against production after promotion.
- [ ] Authenticated browser check on the Macro page at desktop and 390px: verify the same A to E content, no `CFTC PENDING CFTC`, no stale `BRAVE OR FEARFUL`, no duplicate metric, and a clean console.
- [ ] Confirm the next generated Claude report says `SBI breadth stance` and resolves a valid active `signal_label` rather than `not available`.

### Status: [PENDING] production promotion and authenticated browser verification. API `:8507` and UI `:8514` are deployed and active on dev; production is untouched on 2026-10-03. Local commits are backend `d58f0c7b5`, frontend `a0eabc2`, and API docs `38a957e`; all three remote pushes are blocked by the invalid stored `divsum127` PAT.


## 2026-11-05 — Macro HY chip shows triggering leg

- Git files (chatbot-dev → chatbot-prod): `api/services/macro_service.py`, `tests/test_macro_tier_flags.py`.
- Nuxt files to promote: `types/api.ts`, `server/utils/runic-mappers.ts`, `utils/macro-tier-flags.ts`, `test/runic-29oct-bindings.spec.ts`.
- Dev-only config: none. Runtime artifacts, env keys, systemd changes: none.
- Host steps: restart prod API, rebuild and restart prod Nuxt via the standard workflow.
- Smoke: pytest tests/test_macro_tier_flags.py tests/test_api_macro.py (55 passed, 2026-11-05); vitest runic bindings (18 passed); dev API row shows `trigger_legs: []`, `flag_display: null` for NORMAL HY.
- Status: [PENDING] prod promotion; verify a RARE HY chip once HY next crosses +1.0 SD or 400bps.


## 2026-11-05 — Brief colours, sidebar groups, CFTC release dates

- Git files: `src/macro_intelligence/output/briefing_renderer.py`, `api/services/macro_service.py`, `tests/test_macro_tier_flags.py`.
- Nuxt files: `utils/runic-nav.ts`, `components/SideNav.vue`, `constants/terminal-configs.ts`, `constants/regime-strip.ts`, `server/utils/runic-mappers.ts`, `types/api.ts`, `test/runic-29oct-bindings.spec.ts`.
- Dev-only config, env keys, systemd changes: none. Prod needs API restart, Nuxt rebuild and restart; the next prod nightly brief picks up the colours.
- Smoke: pytest 57 passed, Nuxt vitest 153 passed, dev build OK, `/macro/status` returns `cftc_release`.
- Status: [PENDING] prod promotion; check Watch lists E and the top bar shows release dates on dev :8514.

## 2026-11-19 — Phone UI fixes U1–U9 (phone audit, Nuxt only)

- Git files: none in this repo (docs only).
- Nuxt files (`/home/ubuntu/MindwealthUI_Vue`, `ui-dev`, commit `1255c62`, not pushed): `composables/usePageAlerts.ts`, `components/ClaudePanel.vue`, `components/mobile/MobileTerminalLayout.vue`, `assets/css/mobile.css`, `pages/admin/users.vue`, `pages/conviction/index.vue`, `components/runic/RunicVariablesPanel.vue`. `pages/conviction/index.vue` and `RunicVariablesPanel.vue` still carry other sessions' uncommitted edits (not in `1255c62`).
- Dev-only config, env keys, runtime files, systemd changes: none. No API change.
- Prod: commit on `ui-dev` → merge to `presentation-prod` → `scripts/fetch-and-reload.sh` (prod rebuild + restart of `mindwealth-ui`, confirm first).
- Smoke on prod (phone 390 + 360): /portfolio shows alert pill, no full-screen sheet; desktop still auto-opens; tables show "Swipe →"; top bars collapse on scroll; /admin/users cards fit; conviction business types readable.
- Status: [PENDING] push + prod promotion. Committed `1255c62` on `ui-dev`; dev :8514 built and verified 2026-11-19.

## 2026-11-23 — U10 New Signals Surface chart on phones (Nuxt only) `[PENDING]`

- **Git (Nuxt `MindwealthUI_Vue`, `ui-dev`, commit 59e4255, not pushed):** `components/signals/SignalSurfaceChart.vue`, `utils/signals.ts`, `test/signal-row-xf-nan.spec.ts` (new). Promote together with the U1–U9 block above (`1255c62`).
- **Dev-only:** none. **Runtime/host:** none beyond the usual Nuxt build + `mindwealth-ui` restart on prod (:8512).
- **User instruction 2026-11-21:** no prod push for now; fixes live on dev :8514 only.
- **Smoke on prod after promotion (real iPhone Safari):** Signals → New Signals → Display: Surface: all points visible at the right edge, no crop, list of signals under the chart, tap opens detail; Tables shows no "nan" in Cross-Function Exit.


## 2026-11-24 — mindwealth.co domain / alert link (host change, no git files yet) `[PENDING]`

- Finding: `https://www.mindwealth.co/macro` (alert link, `src/macro_intelligence/output/tier_alerts.py:125`) returns 404; mindwealth.co still resolves to the old Hostinger WordPress/PHP site (A 191.101.79.86), not EC2 51.20.53.218.
- Host changes at cutover (per `mindwealth-hosting` skill): DNS A record to 51.20.53.218, nginx site, certbot SSL, then the alert link works unchanged. Until then the alert link needs to point at a reachable app URL (code/config change, owner chat not yet done).
- Hostinger hosting plan for mindwealth.co expires 2026-11-29 (renewal declined 22 Nov); keep domain registration and DNS active. Decision with Rohit/Ahil.
- Smoke test after cutover: `curl -I https://www.mindwealth.co/macro` returns 200/302 to login, not 404.

## 2026-11-24 — Chatbot false "I fabricated" confession + battery fixes (Rohit WhatsApp 24 Nov, [W53]/[W56]/[W57]) `[PENDING]`

- Git files (chatbot-dev → chatbot-prod):
  - new `chatbot/prior_turn_guard.py`, new `tests/test_prior_turn_guard.py`
  - `chatbot/chatbot_engine.py` (dispute → re-fetch re-route, provenance note, `refresh_stored_system_prompt`, claude_report text on the parallel HYBRID path, precomputed outstanding inventory, `_no_data_message` for untracked tickers)
  - `chatbot/smart_data_fetcher.py` (`_keep_source_tag`: `Signal Data Source` no longer null)
  - `chatbot/macro_context.py` (SSI = Super Sentiment Index field note)
  - `prompts/engine.py` (SYSTEM_PROMPT rules 8 and 9)
  - new `chatbot/data_as_of.py`, `chatbot/agents/synthesis_agent.py` ([W56] as-of = last trading bar); `chatbot/smart_data_fetcher.py` also drops `exit_fired` rows ([W57]) and `chatbot/chatbot_engine.py` has the follow-up date-window / expansion / default-column fixes
- Also: `chatbot/agents/llm_router.py` (macro / recommendation / level questions never stay CONVERSATIONAL).
- Also: `chatbot/prior_turn_guard.py` `build_ssi_focus_block` (SSI questions lead with the Super Sentiment Index) and the regression suite (`tests/regression/`, `scripts/regression_check.sh`, `scripts/regression_nightly.sh`, `.githooks/pre-commit`); tests only, no runtime change on prod. Run `scripts/regression_check.sh full` against dev before the merge.
- Dev-host only (not for prod): crontab line for `scripts/regression_nightly.sh` (04:30 UTC Tue-Sat), `git config core.hooksPath .githooks` in the git clone, dev `.env` `REGRESSION_EMAIL_RECIPIENTS`. Do not add the nightly cron for the prod clone (live tier must never target prod).
- Core repo (not part of this merge, already live on the host): `/home/ubuntu/MindWealth/emailscript.sh` reordered so prod then dev sync first ([W58]); check the next `emailscript_cron.log` timestamps.
- Prod (`59e351294`, 20 Aug) has the same three root flaws: CONVERSATIONAL route answers from data-stripped history, session system prompt frozen at creation, source tag dropped before finalize. Merging only these files onto a 20 Aug base is not safe (engine diverged since); promote with the full `chatbot-dev` merge.
- Dev-only config: none. Runtime files, env keys, systemd changes: none.
- Host steps: merge `chatbot-dev` → `chatbot-prod`, then on prod `bash scripts/prod-pull-and-restart.sh` (pip install + `sudo systemctl restart mindwealth-api.service`).
- Smoke after deploy: `pytest tests/test_prior_turn_guard.py`; in the prod chatbot ask "please check msft and meta outstanding signals" then "what ??? you got confused" — second answer must re-check the rows (route INTERNAL, `rerouted_from: CONVERSATIONAL`) and never say it fabricated; "how many outstanding signals do we have in total, long vs short?" must match the report's No Exit Yet count; "what is the claude report saying today?" must quote the report, no Anthropic web pages; "open signals for ZZQX" must say not in universe.
- Status: [PENDING] — on dev API :8507 since 2026-11-24, uncommitted.

## 2026-11-24 — Runic macro backlog now in git (prerequisite for every macro block) `[PENDING]`

- **Git:** `chatbot-dev` `19b7bdede` (macro code + tests), `4467c11af` (research scripts, reference only), `3891e8e34` (docs); Nuxt `ui-dev` `b43584e` (runic UI). Committed, not pushed. Earlier macro `[PENDING]` blocks now resolve to these commits.
- **Dev-only:** none. **Runtime (not in git):** `runic.db`, `ssi.db`, `runic_output.json`, `macro_intelligence/data/*.csv`; optional `.env` `MACRO_EMAIL_*` keys (see `.env.example`); `macro_intelligence/output/tier_alert_state.json` is written at runtime.
- **Host:** standard `prod-pull-and-restart.sh`; Nuxt rebuild for ui-dev → prod.
- **Smoke:** `pytest tests/test_api_macro*.py tests/test_macro_*.py tests/test_proactive_scan.py`; `GET /api/v1/macro/similar-conditions` 200; Macro page brief shows structured sections and tier flags.

## 2026-11-24 — [W40] Runic proactive scan: nightly step, scan_findings, /macro/findings, RUNIC NOTICED tab `[PENDING]`

- **Git (chatbot-dev → chatbot-prod):** new `src/macro_intelligence/engine/proactive_scan.py`, `scripts/run_proactive_scan.py`, `tests/test_proactive_scan.py`; modified `src/macro_intelligence/db/schema.sql`, `src/macro_intelligence/jobs/nightly_run.py`, `src/macro_intelligence/output/structured_brief.py`, `api/services/macro_service.py`, `api/routers/macro.py`. (`scripts/runic_scan_proto/` is reference only; no need to promote.)
- **Git (Nuxt `ui-dev` → `presentation-prod`):** new `components/runic/RunicFindingsPanel.vue`, `server/api/macro/findings.get.ts`, `test/runic-findings-panel.spec.ts`, `test/fixtures/macro-findings-20261124.json`; modified `types/api.ts`, `server/utils/mindwealth-data.ts`, `constants/runic-macro-data.ts`, `pages/macro.vue`.
- **Dev-only:** none. **Runtime:** `scan_findings` is created on first run (`ensure_table`), no manual migration; first nightly downloads ~12k rows × 39 tickers from yfinance into `macro_intelligence/data/proactive_scan_prices.pkl` (not in git). Needs outbound internet to Yahoo from prod (already used by yahoo_pull).
- **Host:** prod API restart (`prod-pull-and-restart.sh`), Nuxt build + `mindwealth-ui` restart. Cron unchanged (runs inside `run_macro_nightly.py`).
- **Smoke after deploy:** `python scripts/run_proactive_scan.py --dry-run` prints cards; after the next nightly `GET /api/v1/macro/findings` returns `available: true`; Macro → RUNIC NOTICED shows cards with chart, stats table, episodes; brief shows SECTION 6 on days with a NEW card.
- **[W50] addendum (2026-11-24):** same file `proactive_scan.py` (+ `tests/test_proactive_scan.py`): every card carries a `seasonality` block and its text in the headline; Technology vs S&P 500 (`SPY/XLK`) is pinned as its own card when it passes the gate. No schema change, no UI change. Smoke: `python scripts/run_proactive_scan.py --date 2026-11-05 --dry-run` shows a card `#5 SPY/XLK` ("Technology fell 14.5% relative to S&P 500 ...") with a Seasonality sentence.
- Commits (not pushed): `chatbot-dev` `8e5ed92db`, Nuxt `ui-dev` `448ec6d`. The brief SECTION 6 hook is in untracked `structured_brief.py` and ships with that backlog, not with `8e5ed92db`. On HEAD the nightly hook sits before `regime_grid`; the working tree has it after `similar_conditions`. When the macro backlog is committed the working-tree version wins and the hook appears once.
- Status: [PENDING] — on dev API :8507 / UI :8514 since 2026-11-24. Awaiting Rohit's view on the design before promotion.

## 2026-11-24 — [W49] NVDA relative-value speed watch (extends W40) `[PENDING]`

- **Git (chatbot-dev, uncommitted, on top of `8e5ed92db`):** `src/macro_intelligence/engine/proactive_scan.py`, `src/macro_intelligence/db/schema.sql` (scan_watch), `tests/test_proactive_scan.py`.
- **Git (Nuxt ui-dev, uncommitted, on top of `448ec6d`):** `components/runic/RunicFindingsPanel.vue`, `types/api.ts`, `test/runic-findings-panel.spec.ts`, new `test/fixtures/macro-findings-w49-20261124.json`.
- **Runtime:** `scan_watch` table auto-created; price cache re-downloads (adds 9 tickers). No env/systemd change.
- **Smoke:** `python scripts/run_proactive_scan.py --dry-run --json | jq '.watch[].series'` lists NVDA, NVDA/SOXX, NVDA/^NDX, NVDA/SPY; RUNIC NOTICED tab shows the Watch list section.



## 2026-11-25 — Claude report: exits never reinforce entries (core repo, nightly send_email.py) `[PENDING]`

- **Core git files (new/modified, /home/ubuntu/MindWealth):** new `helper_functions/cross_function_reinforcement.py`, `tests/test_cross_function_reinforcement.py`; modified `constant.py` (GOOD_SIGNAL_QUERY 5.4/5.4b), `send_email.py`, `regen_claude_report.py`.
- **UI git files:** new `tests/regression/fast/test_cross_function_reinforcement.py`; modified `tests/regression/golden/test_golden_platform.py`.
- **Dev-only:** none. Runtime: none (no env, systemd). Test runs use core `venv` with `-p no:dash`.
- **Smoke:** after the next nightly report, `scripts/regression_check.sh golden` (test_claude_report_never_says_an_exit_reinforces) and look for `[cross_function] WARNING` in the send_email log. Core already runs this code on its own nightly run; no prod UI deploy needed.

## 2026-11-27 — Chatbot macro variable history + intraday beside close ([W63]) `[PENDING]`

- Git files (chatbot-dev → chatbot-prod): new `chatbot/macro_history.py`, new `tests/regression/fast/test_macro_history.py`; modified `chatbot/macro_context.py`, `chatbot/chatbot_engine.py` (MACRO HISTORY short circuit), `chatbot/agents/llm_router.py` (aliases + `apply_macro_history_web_off`), `tests/regression/live/cases.py`, `tests/regression/live/test_chatbot_battery.py`, `.claude/skills/test-chatbot/SKILL.md`.
- Depends on: the Runic macro backlog block (2026-11-24) and the chatbot fixes block (2026-11-24) above; prod needs `macro_intelligence/data/runic.db` populated by its own nightly.
- Dev-only config: none. Runtime files / env keys / systemd: none (optional `MACRO_INTEL_DB` already read by `src/macro_intelligence/config.py`). Needs outbound Yahoo access (already used by `live_price_check`).
- Host steps: merge, then on prod `bash scripts/prod-pull-and-restart.sh`.
- Smoke after deploy: `pytest tests/regression/fast/test_macro_history.py`; in the prod chatbot ask "what was the lowest VXTS this week?" (session-dated close + intraday low, no "no signal data for VXTS"), "what was CAPE on 24 Nov?" (38.21, source 23 Nov, no web figure), "VXTS now vs the last close?" (intraday labelled when the session is open, else "closed").
- Status: [PENDING] — on dev API :8507 since 2026-11-27, uncommitted.

## 2026-12-01 — Runic Yahoo closes: early-close settle cutoff, holiday VIX bar, source_date, backfill script `[PENDING]`

- Git files (chatbot-dev → chatbot-prod): new `src/macro_intelligence/data/us_market_calendar.py`, new `scripts/backfill_runic_yahoo_closes.py`; modified `src/macro_intelligence/data/yahoo_pull.py`, `src/macro_intelligence/data/pull_all.py`, `tests/test_macro_tier_flags.py`, `tests/regression/golden/test_golden_platform.py`.
- Depends on: the 2026-11-05/24 block above that first added `drop_unfinished_bar` (prod has no bar drop at all yet) and its prod cron move 18:00 → 21:30 UTC.
- Dev-only config: none. Runtime files / env / systemd: none.
- Host steps: merge, `bash scripts/prod-pull-and-restart.sh`, move prod cron lines (see the earlier block). Prod `runic.db` backfill is a separate step needing the owner's OK: the script refuses `/uiv2/prod/` paths, so it must be run deliberately with that guard reviewed, after a backup.
- Yearly: extend NYSE holiday / early-close tables in `us_market_calendar.py` each December (covers 2024 to 2028).
- Smoke after deploy: `pytest tests/test_macro_tier_flags.py -k "yahoo or nyse"`; after the next nightly, `sqlite3 macro_intelligence/data/runic.db "select date,var_id,raw_value,meta_json from daily_readings where var_id in ('VIX','VXTS') order by date desc limit 4"` shows `source_date` equal to the run date on a session day; on 24 Dec 2026 (early close) the row holds that day's close.
- Status: [PENDING] — dev only, uncommitted; dev runic.db backfill applied 2026-12-01 (192 rows, backup `runic.bak-20261201_154749-yahoo-backfill.db`). Prod backfill not done.


## 2026-12-05 — Deep-dive completeness check ignores exit_fired rows `[PENDING]`

- Merge `chatbot-dev` → `chatbot-prod`: `chatbot/smart_data_fetcher.py` (`_drop_exit_fired_rows` staticmethod; `compute_missing_open_entry_keys` applies it), `tests/test_deep_dive_completeness.py`, `tests/test_prior_turn_guard.py`.
- No runtime files, env keys or systemd changes. Restart `mindwealth-api.service` on deploy.
- Smoke test: `scripts/regression_check.sh fast` passes; a TSLA deep dive logs no "open all_signal row(s) missing" ERROR.


## [PENDING] 2026-12-10 — Empty-CSV sync crash fix (atomic_io)
- Git: modify `src/utils/atomic_io.py` (`read_csv_optional_locked` tolerates `EmptyDataError`). Without it prod's `update_trade_data.sh` keeps crashing on the empty Claude shortlist CSV and prod Conviction stays at 30 Nov.
- Optional: `scripts/check_data_freshness.py` + `tests/test_data_freshness_check.py` (new; 11 Dec: also flags "truncated upstream" group outputs).
- Core (not this repo, already live for the 22:00 cron): `/home/ubuntu/MindWealth/claudeai_agent.py` streams Claude calls at `max_tokens=64000` (11 Dec). It is uncommitted in the core repo. No prod UI deploy is needed for it, because prod reads the same core output. Dev-only cron `45 5 * * 2-6` is NOT to be copied blindly; add a prod line only if wanted.
- Smoke: after deploy, next nightly sync log has no `EmptyDataError`; `conviction_store/daily` gets a new dated folder.

## [PENDING] 2026-12-15 — NVDA P/E history split-adjust fix (S18, uncommitted) [PROD-ACTION]

- **Git files `chatbot-dev` to `chatbot-prod`:** `src/conviction_engine/pe_history_core.py`, `pe_history_sec.py`, `pe_history_sec_legacy.py`, `fundamentals_enriched.py`; (`fundamentals_enriched.py` also carries the 15 Dec SEC-gate fix: history fetched even without a Yahoo quarterly EPS row); tests `tests/test_pe_history_split_adjust.py` (new), `tests/test_pe_history_sec_legacy.py`.
- **PROD-ACTION:** after the merge, run a full recalc of the SEC-sourced tickers on prod, only after Rohit has seen the tier changes. On dev the real recalc gave 9 changes: NVDA to MAX, AMZN, BRK-B, NKE, DIS, BNS.TO to REDUCED, BAC and AVGO to TACTICAL, UBER MAX to TACTICAL; GOOG and BRK-B neutral; NFLX stays REDUCED. Dev store already recalculated (backup `conviction_store/_backups/20261215_preSECrecalc/`). Cache schema bump refetches SEC data automatically. No conviction cron exists, so it is manual.
- Dev-only to revert: none. systemd: none. Nuxt: S19 label fix (`mapVerdict`) is a separate change in bug-fix-ssi-complete; track it there.
- Smoke: NVDA `pe_history_meta.split_adjusted` true, `pe_percentile_20y` under 20, earliest value in `pe_20y_array` above 5. Status `[PENDING]` 2026-12-15.

## [PENDING] 2026-12-15 — Conviction page sell verdicts (S19, Vue, uncommitted)

- **Repo `MindwealthUI_Vue` to `presentation-prod`:** `server/utils/mindwealth-data.ts`, `types/conviction.ts`, `utils/conviction-display.ts`, `components/conviction/ConvictionStatusChips.vue`, `ConvictionDepthPanel.vue`, `ConvictionLookupPanel.vue`, `pages/conviction/index.vue`, `assets/css/main.css` (rules added at end), new `test/conviction-sell-verdicts.spec.ts` and `test/fixtures/conviction-score-sheet-20261214.json`. `mindwealth-data.ts` also holds other sessions' uncommitted edits: review the diff before committing.
- No backend change. Host: Node 20 `npm run build` and restart the Nuxt service (:8512 for prod; dev already done on 8514).
- Dev-only to revert: none.
- Smoke on 8512 logged in: Conviction chips show NVDA SHORT, PARTIAL EXIT, keep 50%; CANCEL count drops by the number of sell rows; yield-trap view says "not fired". Status `[PENDING]` 2026-12-15.

## [PENDING] 2026-12-15 — S1 report PDF layout fix + freshness PDF check (uncommitted)

- **Core (runs in place, no prod merge):** `send_email.py`, `tests/test_claude_report_pdf.py`. Tonight's 22:00 UTC cron (15 Dec) is the first live run; confirm the 16 Dec PDF (tiles filled, real headline, Analysed count).
- **UI git files to merge `chatbot-dev` to `chatbot-prod`:** `scripts/check_data_freshness.py`, `tests/test_data_freshness_check.py` (with the existing `176f70ecd` block).
- Dev-only to revert: none. Runtime: none. systemd: none.
- Smoke: open 16 Dec PDF; run `scripts/check_data_freshness.py`, expect OK. Status `[PENDING]` 2026-12-15.
- Prod Conviction store stuck at 30 Nov until `atomic_io.py` fix deploys.

## [PENDING] 2026-12-15 — pending asset adds (core repo only)

- **Core repo, not UI:** `data/stake.csv` (214), `data/observationstake.csv`, `success_rates/{US,INDIA}`, new `scripts/run_success_rate_new_symbols.py`, `fetch_missing_ipo_dates.py`; `mindwealth-app.service` restarted on 8505. Skill `~/.claude/skills/update-asset-list/SKILL.md` edited (machine-level). No UI merge, no prod clone edit.
- Smoke: after the 15 Dec 22:00 UTC run, check BKNG, ES3.SI, MELI, CIFR, WULF, VRT, DRAM and BE, TLN, NEE, GEV, CAT in the signals. Status `[PENDING]`.

## [PENDING] 2026-12-14 — Rohit 11/13 Dec macro engine points (uncommitted)
- Git: macro engine, service, API and chatbot files changed by the pass, including new `hy_release.py`, `evidence_wording.py`, `rebuild_friday_fires_from_closes.py`, and `docs/ssi_validation/rohit_11dec_runic/` (G cards read `g/evidence.json`).
- Host: move prod's Friday cron (also 17:30 UTC) to `15 22 * * 5` in the same deploy, or that job skips every week. Dev line also not yet installed.
- Data: back up prod `runic.db`, then rebuild it separately (rebuild scripts refuse prod paths).
- Restart the API. Confirm with Ahil that blank forward-return fields are handled.

## [PENDING] 2026-12-14 — 15-minute intraday scan (Rohit 11 Dec point 7, uncommitted)
- Git: new `api/services/macro_intraday_store.py`, changed `api/services/macro_intraday_scan.py`, `scripts/macro_intraday_scan.py`, `tests/regression/fast/test_macro_intraday_point7.py` and its `data/`; `test_macro_runic_30nov.py` edited.
- Host (not installed anywhere yet): on prod run `--backfill` once and add the `*/15 13-21 * * 1-5` cron with the prod path; turn the dev cron's email off so alerts are not sent twice. Restart the API.
- Smoke: `--replay 2026-12-10` gives one flash at 13:00 (works only until about early Feb 2027, Yahoo keeps about 60 days).

## [PENDING] 2026-12-14 — SSI with/without COT (`cot_comparison`)
- Git: `src/sentiment_superindex/engine/without_cot.py` (new), `api/services/reports_service.py`, `tests/test_ssi_without_cot.py`, plus the Vue `server/utils/sentiment-mapper.ts` change (rebuild).
- Depends on commit `34ef37a50`. No config or data step.

## [PENDING] 2026-12-10 — Slack S5: interim Combo B without CFTC (`named_combos.B.cftc_mode: flag`)
- Git: modify `macro_intelligence/CONFIG.yaml` (B `cftc_mode: flag`, `no_cftc_card_source`), `src/macro_intelligence/engine/combo_detector.py`, `combo_legs.py`, `combo_cards.py`, `src/macro_intelligence/jobs/nightly_run.py`, `api/services/macro_service.py`; new `tests/test_combo_b_no_cftc.py`; research `docs/ssi_validation/rohit_9dec_b_timing/` (script + results; card reads `docs/ssi_validation/rohit_30nov_runic/bed_cards/results/full_results.json`, which must also be on prod).
- Depends on the Runic backlog block (2026-11-24) being on prod.
- **14 Dec update:** hold removed. Rohit's 13 Dec email (msg 1a26f182565e7915) confirms B = live detector without CFTC, so `cftc_mode: flag` is the live rule; `gate` still reverts. Open (does not block the merge): with HY as known at the close, B has 6 episodes, not 8 (question to Rohit).
- 14 Dec, same files changed again (card grade, "B with CFTC also met" line, pre-2009 caveat; `tests/test_combo_b_no_cftc.py` extended); new research scripts `docs/ssi_validation/rohit_9dec_b_timing/{b_proxy_test,cape_5y_forward}.py`. `full_results.json` must be on prod and the API restarted. New card text appears after the next nightly run.
- Side effect: B ACTIVE turns on the VIX bypass, so the bypass fires on more days.
- Restart `mindwealth-api.service` after deploy (static B text read at import).
- Smoke: `/macro` B card shows "8 episodes, 88% vs 75% base" and gate text with "CFTC <= 15th shown as a side flag"; nightly B WATCH shows "x/2 legs".

## [PENDING] 2026-12-16 — SSI page factor scale lines (Vue only)
- Vue `ui-dev` (uncommitted): `server/utils/sentiment-mapper.ts`, `types/api.ts`, `components/sentiment/SentimentLayerDetail.vue`, `test/sentiment-factor-scales-20261216.spec.ts`.
- No API, config or data change. Prod step: merge to the prod Vue checkout, `npm run build`, restart `mindwealth-ui` (8512).
- Smoke: Sentiment page, every Layer 1-3 factor row shows an italic "Raw scale: ..." line; CNN F&G reads "0 (extreme fear) to 100 (extreme greed)".

## [PENDING] 2026-12-17 — Rohit 17 Dec P1: SSI v2 card, header chip, COT effect line (Vue only)
- Vue `ui-dev` (uncommitted): `server/utils/sentiment-mapper.ts`, `types/api.ts`, `pages/sentiment.vue`, `constants/regime-strip.ts`, `test/sentiment-page-fixes-20261206.spec.ts`.
- Needs the API `cot_comparison` field (block "SSI with/without COT", 2026-12-14) on prod first.
- Smoke: Sentiment page shows 5 KPI cards with "SSI v2 · EX-COT (SHADOW)"; header strip has "SSI v2 (EX-COT)"; Layer 3 starts with "COT effect on SSI".
- P2 study (`scripts/ssi_v2_history_study.py`, docs) has no prod step.

## 2026-12-17 - MW-41 USD 13th Macro variable + MW-43 Macro row dates [PENDING]

- Git (MindWealth_UI): macro_intelligence/CONFIG.yaml, src/macro_intelligence/data/release_dates.py (new), src/macro_intelligence/data/pull_all.py, src/macro_intelligence/engine/percentiles.py, src/macro_intelligence/jobs/nightly_run.py, src/macro_intelligence/output/tier_alerts.py, src/macro_intelligence/output/alert_subjects.py, src/macro_intelligence/claude/nightly_briefing.py, api/services/macro_service.py, .gitignore (macro_intelligence/cache/), tests/test_macro_usd_and_dates.py.
- Vue (MindwealthUI_Vue): components/runic/RunicVariablesPanel.vue, server/utils/runic-mappers.ts, types/api.ts, test/macro-dates-usd.spec.ts.
- Runtime on prod: FRED API key already in .env (no new key). `macro_intelligence/cache/` is created by the nightly. Optional: seed the `variables` row (`_seed_variables`) on prod runic.db.
- Prod impact: the prod nightly email will show a 13th row and USD in flagged variables (EXTREME HIGH today); no USD tier-alert email (tier_alert_email: false).
- Smoke: `/api/v1/macro/variables/heatmap` returns 13 rows, each with `dates`; /macro Variables tab shows the Dates column and "13-Variable Extreme Map".

## [PENDING] 2026-12-17 — Rohit 17 Dec item 3 (CFTC on 3y net/OI, liquidity exit provisional, release-aware COT) + 9b cron
- Git: macro_intelligence/SSI_CONFIG.yaml (`history_years_by_input`), macro_intelligence/CONFIG.yaml (`positioning_patterns_provisional`, liquidity_exit RM leg), src/sentiment_superindex/engine/superindex.py, engine/positioning.py, data/pull_all.py, data/cftc_ssi.py, data/cftc_patterns.py, api/services/reports_service.py, scripts/rebuild_ssi_history.py, 6 test files; Vue sentiment-mapper.ts + specs.
- Prod data step: back up prod ssi.db, then `scripts/rebuild_ssi_history.py --start 2015-01-01` (~20 min) and `scripts/run_ssi_daily.py`; restart mindwealth-api.
- Prod cron (9b): `30 6 * * 2-6 ... /home/ubuntu/uiv2/prod/MindWealth_UI/.venv/bin/python scripts/run_ssi_daily.py` beside the 08:00 run.
- Smoke: Sentiment Layer 3 FM row "96th pctile · rolling 3y", card 96th; RM 27th leans short; divergence -68; liquidity exit row "(provisional)"; no "14 Dec positions" before its release.

## [PENDING] 2026-12-17 — Rohit 17 Dec item 7 (Sentiment row dates)
- Git: src/sentiment_superindex/engine/row_dates.py (new), api/services/reports_service.py, tests/test_ssi_row_dates.py; Vue sentiment-mapper.ts, types/api.ts, components/sentiment/SentimentLayerDetail.vue, test/sentiment-row-dates-20261217.spec.ts.
- No data step. Smoke: each Layer 1-3 input row shows "Data for … · published … · picked up …".

## [PENDING] 2026-12-17 — Rohit 17 Dec item 4 (RBSA raw, bank log, sign check)
- Git: src/sentiment_superindex/data/rbsa_detail.py, src/sentiment_superindex/jobs/daily_run.py, api/services/reports_service.py, scripts/rbsa_tracking_test.py, tests/test_rbsa_detail.py, docs/ssi_validation/rohit_17dec_rbsa/; Vue sentiment-mapper.ts + spec.
- Runtime file to copy to prod (hand-kept data): macro_intelligence/data/ssi/cta_bank_estimates.csv. Run run_ssi_daily.py once after deploy.
- Smoke: RBSA row shows "raw beta … · 3y range … · sign check: …".

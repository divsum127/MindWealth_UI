# Merge readiness — dev → prod (macro_tasks 7c), 25 Oct 2026

Prepared for the user's go-ahead. **Nothing here has been run.** No commit, push, merge, deploy or prod
DB change is made without an explicit yes.

## 1. Where things stand

| Repo | Branch | HEAD | Ahead of prod branch | Working tree |
|---|---|---|---|---|
| Backend `/home/ubuntu/uiv2/git/MindWealth_UI` | `chatbot-dev` | `c00de197f` (= `origin/chatbot-dev`) | 58 commits vs `origin/chatbot-prod` | **191 modified, 170 untracked files, uncommitted** |
| Frontend `/home/ubuntu/MindwealthUI_Vue` | `ui-dev` | `a0eabc2` | 46 commits vs `origin/presentation-prod` | **26 modified, 12 untracked, uncommitted** |
| Prod backend `/home/ubuntu/uiv2/prod/MindWealth_UI` | `chatbot-prod` | `59e351294` (20 Aug merge) | — | read-only |
| Prod frontend `/home/ubuntu/MindwealthUI_Vue_prod` | `presentation-prod` | `ba2bcfd` (20 Jul) | — | read-only |

`docs/memory/PROD_QUEUE.md`: 38 pending blocks, oldest 68 days.

## 2. What needs committing first

The working trees mix several sessions' work (SSI, conviction, CFTC, Macro Runic, harness/docs). They
cannot be split automatically with confidence, so each group needs its owner to confirm before it is
committed:

| Group | Main files | Source |
|---|---|---|
| Macro Runic 24–25 Oct | `src/macro_intelligence/engine/{percentiles,combo_detector,combo_legs,combo_a_split,combo_metadata,combo_c_cancel,combo_cancel_probability,episodes,analogs,recently_resolved}.py`, `data/{fred_pull,pull_all}.py`, `jobs/nightly_run.py`, `claude/nightly_briefing.py`, `output/{briefing_renderer,structured_brief,daily_export,email_delivery}.py`, `api/services/macro_service.py`, `macro_intelligence/CONFIG.yaml`, `scripts/{run_macro_nightly,backfill_runic_cftc_2006,replace_combo_f_history_reclaim,combo_*}.py`, tests listed in `docs/macro_runic_architecture_changes_2026-10-24_25.md` | this session |
| Macro Runic 15 Oct (CPI ingest, leg table, base rates, schedule note) | see `docs/dev_to_prod_migration_todos.md` block "2026-10-15 — Macro Runic 14 Oct mail" | earlier session |
| SSI (Rohit 12 Oct round, staleness, RM sign, etc.) | `src/sentiment_superindex/**`, `macro_intelligence/SSI_CONFIG.yaml` | SSI sessions |
| Nuxt (`ui-dev`) | `components/runic/*`, `server/utils/runic-mappers.ts`, `types/api.ts`, `utils/*`, `assets/css/main.css`, tests | this + earlier sessions |
| Docs/harness | `docs/**`, `scripts/memory_sync.py`, `.claude/skills/**` | harness sessions |

Before committing: run the full backend suite (`pytest tests -q`; 3 known SSI stored-history failures,
unrelated) and `npx vitest run` + `npm run build` in `ui-dev` (141 passed today). **Trap:** pytest
must not run against a directory whose `runic_output.json` you care about (hash it first; it was
unchanged in today's runs).

## 3. DEV-ONLY reverts

- **None real.** `PROD_QUEUE.md` flags the 17 Aug "Chat history endpoint 500" block as carrying a
  DEV-ONLY revert, but the block itself says "no dev-only config". The flag is a parser false positive.
- Not a revert but a prod decision: the macro nightly email (`--email --tier-alerts`) runs only on
  the **dev** cron. The prod cron has no `--email`. After the merge, either move the email to prod
  (and drop it from dev, so Rohit does not get two copies) or keep sending from dev.

## 4. Prod data steps, in order (back up `runic.db` before each)

1. Re-export the restated CFTC series on prod (`scripts/export_cftc_restated_series.py`).
2. `scripts/rebuild_cftc_stored_history.py --apply` (re-units stored CFTC history).
3. `scripts/backfill_runic_cftc_2006.py --apply` (adds 2006-06-16 → 2010-06-11; dry run first).
4. `scripts/replace_combo_f_history_reclaim.py --apply` (F history on the reclaim rule; dry run first).
5. Clean the fabricated CPI rows in prod `pending_releases` (block "2026-10-15 — Macro Runic 14 Oct
   mail", PROD-ACTION), then re-check the 2026-09-11 consensus. Note: on dev the 2026-09-11 consensus
   reads 0.1 again (it had been set to 0.4 on 15 Oct). The calendar sync appears to overwrite it, which
   matters for the 2d data-leg rule.
6. `scripts/combo_a_brave_fearful_split.py` (writes `macro_intelligence/data/combo_a_split.json`; the
   nightly also rewrites it).

## 5. Deploy

1. Merge `chatbot-dev` → `chatbot-prod`. On the prod clone: `bash scripts/prod-pull-and-restart.sh`.
2. Merge `ui-dev` → `presentation-prod`. Then `bash /home/ubuntu/MindwealthUI_Vue/scripts/fetch-and-reload.sh`
   (it asks before restarting; `DEPLOY_YES=1` only with the user's yes).
3. Let one nightly run (18:00 UTC weekdays), then smoke-check :8512:
   - HY/CURVE tiers and display;
   - `/macro/combos` evidence (PROVISIONAL / INSUFFICIENT, B episode list, no 74.8% / n=274);
   - `recently_resolved`;
   - the C monitor hidden;
   - the five-part brief on Overview and Brief;
   - `/macro/analogs/F`;
   - the CFTC row history start of 2006-06-13.

## 6. What changes for Rohit when this lands (so nothing surprises him)

- **Combo F history:**
  - It is rebuilt on his reclaim rule: 9 detector episodes (7 after the 4-week episode rule), 85.7% at 6M, provisional.
  - The published 79.6% goes away.
  - The April 2026 F episode does not exist under his rule: the 3 Apr reclaim week had CFTC at the 95th percentile, after a quarter-end jump in net/OI. F shows INACTIVE, not EXPIRED.
- **Combo B:**
  - Its card shows 3 genuine 3-of-3 episodes (Jun 2012, May–Jul 2020, Sep 2020) instead of 74.8% n=274, which was weekly rows including WATCH.
  - Under his low-n rule (fewer than 5 episodes ranks below validated combos), F now outranks B when both are active. B still ranks above C.
- **Combo D:** shows PROVISIONAL (frozen 46-episode panel, rules b–e not run).
- **HY tier:** on bps or SD. 3.40% is NORMAL, where it was RARE through the percentile leg.
- **CURVE:** NORMAL rather than STEEPENING.

## 7. The decision needed

Should the merge go now, once dev is verified and the working tree is committed by owner group, with
the CFTC threshold questions (1d/1e) carried as open and labelled provisional? Or should it wait for
Rohit's CFTC window answer? His order is: wire live → check → merge → Parth deploys. He has not asked
to hold for CFTC, and he wants a version live on IBKR by end of October (16 Oct call T166).

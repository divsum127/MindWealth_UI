# chat_ques — feature hub

> Everything known about this feature: what we were told, what we decided, what
> is still open, and which chat did the work.
>
> Sections between the generated markers are rebuilt by
> `scripts/memory_sync.py`. **Everything below "Decisions ledger" is yours** —
> the sync never touches it.

<!-- MEMORY:BEGIN generated — rewritten by scripts/memory_sync.py -->
## Spec sources

| File | Type | Modified |
|---|---|---|
| `docs/instruction_docs/chat_ques/All of Us - last month (21 Jun - 21 Jul 2026) - STATUS.md` | md | 2026-09-02 |
| `docs/instruction_docs/chat_ques/11july_mail - STATUS.md` | md | 2026-09-02 |
| `docs/instruction_docs/chat_ques/21July_Rohit_feedback_and_priorities - STATUS.md` | md | 2026-09-02 |
| `docs/instruction_docs/chat_ques/All of Us - last month (21 Jun - 21 Jul 2026).txt` | txt | 2026-07-26 |
| `docs/instruction_docs/chat_ques/11july_mail.md` | md | 2026-07-26 |

## Mail threads

_No mail threads classified into this feature yet._

## Claude chats

_No chats classified into this feature yet._

## Calls, meetings & messages

_No calls or messages recorded for this feature._

## Owed to prod

_Nothing pending for prod._

## Job status entries (6)

| Date | Status | Entry | Anchor |
|---|---|---|---|
| 2026-08-20 | SUCCESSFUL | **Verified Rohit sir's "Feedback/Remarks/Comments" column (v2_TODOs) o | `docs/mindwealth_ui_job_status.md#L2164` |
| 2026-08-17 | SUCCESSFUL | **Root-cause fix for all 8 findings from the sheet-reply truth audit ( | `docs/mindwealth_ui_job_status.md#L2490` |
| 2026-08-17 | SUCCESSFUL | **Truth-audit of all 45 "Divyanshu's Reply" entries in the `mindwealth | `docs/mindwealth_ui_job_status.md#L2481` |
| 2026-08-17 | SUCCESSFUL | **Status audit of Rohit 21 Jul 2026 email ("Some feedback and prioriti | `docs/mindwealth_ui_job_status.md#L2355` |
| 2026-07-23 | SUCCESSFUL | **Create status/answer file for "All of Us" WhatsApp chat questions (2 | `docs/mindwealth_ui_job_status.md#L2975` |
| 2026-07-23 | SUCCESSFUL | **Create status/answer file for 11-July consolidated feedback email**  | `docs/mindwealth_ui_job_status.md#L2987` |
<!-- MEMORY:END generated -->

## Decisions ledger

Every row needs a source. `msg:<id>` points at a mail in `index.jsonl`;
`call`/`doc` are fine too, as long as the origin is named.

| Date | Decision | Source | Code ref |
|---|---|---|---|
| 2026-07-18 | **Cluster weight cannot exceed its own cap by construction.** `get_portfolio_sizer()` Pass 2 splits each cluster's *fixed* `budget_usd` proportionally across eligible rows via `_cluster_rank_weight`, so duplicate-ticker rows (same asset, several functions) each take a slice of one shared pool rather than an additive grant. Numerator = the cluster's summed `allocation_usd`; denominator = `get_portfolio_notional()`. This answers the 351% / 270% / 196.8% complaint | doc: `11july_mail - STATUS.md` item 2; re-investigated 2026-07-23 | `api/services/portfolio_service.py`; test `tests/test_api_portfolio.py` |
| 2026-07-22 | **`NOT_APPLICABLE` assets get a base size, never `$0`.** The conviction overlay returns `verdict=NOT_APPLICABLE` with `bq_raw=NaN` for anything that is not a single stock — ETFs, indexes and FX — and `_bq_tier(nan)` was tiering those as BLOCKED → 0%. NaN is now normalised and D2 gives 100% of the cluster slot share. The fix is asset-class-agnostic, not an FX special case | doc: `11july_mail - STATUS.md` item 1 (Rohit's FX "Could not compute" report) | `api/services/portfolio_service.py` |
| 2026-07-22 | **DRIFT, not DEGRADATION.** The alert fires on a monthly-fall trend (orange: &lt;61% and 2 consecutive months declining; red: &lt;60% and 3), not on a static &gt;10pp BT−FWD gap. The old rule produced false positives while cumulative FWD was healthy (70.59% FWD vs 81.72% BT — Rohit's own example). UI copy moved to "drifted FWD" / DRIFT ALERTS | doc: `11july_mail - STATUS.md` item 4; `All of Us` §1 (24/06) | `api/services/degradation_service.py`, `api/services/analyst_service.py` |
| 2026-07 | Combo D re-thresholded to `VXTS≥1.18 / CFTC≥95 / VIX≤13` on true 2-of-3 logic; Combo E promoted at `CAPE≥32 / NFCI≤−0.15 / CFTC≥85` on 3-of-3 | doc: `All of Us` §1 (23/06) | `tests/test_combo_d_thresholds.py`, `tests/test_combo_e_thresholds.py` |
| 2026-06 | "Forced portfolio" removed everywhere. Ahil's forced/non-dynamic experiment was dropped after the 22/06 discussion and construction moved to the gated Signal-Quality-Score sizing engine | doc: `All of Us` §1 (24/06) | `api/services/sizing_engine.py` |
| 2026-08-17 | **The audit's headline is the deploy gap, not any single task.** `chatbot-dev` was 23 commits ahead of `origin/chatbot-prod` (prod v1.8.1 vs dev v1.10.8, last prod merge 2026-07-26), so several fixes Rohit was chasing *were* done — just not on the site he was looking at. PYPL was the proof case | doc: `21July_Rohit_feedback_and_priorities - STATUS.md` §Headline | `docs/dev_to_prod_migration_todos.md` |
| 2026-09-22 | Rohit's screenshots/report say the Strategy Health/Sentiment UI again shows wrong `degrading`/`drifting` semantics, left-side tabs reveal no content and Layer 2 is not clickable. These are open rendered-UI regressions, not proof that the old backend rule returned. | WhatsApp: Rohit, 22 Sep 2026, attached export reviewed 23 Sep | `MindwealthUI_Vue` 8514 visual pass required |

## Open questions

`status`: `NOT_ASKED` (we owe Rohit the question) · `ASKED` (sent, waiting) ·
`ANSWERED` (fill the answer source). This table is the "what is communicated,
what is not" ledger — keep it honest.

| # | Question | Asked on | Channel | Status | Answer source |
|---|---|---|---|---|---|
| 1 | **P3 — point-in-time signal-ledger replay.** Not started; no replay harness exists and `P3_scoping.md` was never committed. Rohit's actual ask was *"if there's a scoping reason this is taking longer than expected, tell me now"* — and that has never been answered. Three real scoping unknowns are recorded and unsent: backtest compute cost for a 2018–2026 sweep, point-in-time gate-input coverage back to 2018, and sign-off on which rule-set vintage the replay uses. D1 does **not** substitute for it | 2026-07-21 (he asked) | mail thread `19f83b17bff9295b`, chased `19fd9242e7219cf3` ("hi Divyanshu is all this done?") | NOT_ASKED — **the highest-value overdue reply in the whole thread** | — |
| 2 | **Cancel probability — is the options-pricing formula the one being used?** Raised 24/06, flagged again 03/07 ("did you do option pricing for cancellation per the note"), no reply captured in either export | 2026-06-24 | WhatsApp "All of Us" §1 | NOT_ASKED — he has now asked twice | — |
| 3 | **Combo C CANCEL logic — what defines "most recent cancel"?** No written answer anywhere in the chat or the docs | 2026-06-24 | WhatsApp "All of Us" §1 | NOT_ASKED | — |
| 4 | **Correlation-matrix sanity check for Ahil** (source, lookback window, staleness). `_load_correlation_matrix()` already exposes `source`, `window_days`, `as_of` and `age_days` — but no written reply to Ahil confirming it was ever sent | 2026-07-11 | mail `11july_mail.md` item 2 | NOT_ASKED — the answer exists in code, it just was never communicated | — |
| 5 | **Nightly-brief flags "BRAVE/FEARFUL" → "BULLISH/BEARISH"** was never confirmed done. A FEARFUL→TIGHT_MONEY rename landed for a *different* regime label, which is easy to mistake for this | 2026-06-24 | WhatsApp "All of Us" §1 | NOT_ASKED — verify before replying, the lookalike rename makes a false "done" likely | — |
| 6 | **Roughly a dozen frontend items are UNVERIFIED**, not done or not-done: DRIFT/Layer-2 left-tab click handlers, scroll on the 18 Cross-Function Exit Conflicts, the "BACKTEST DECIDES / high-fived" copy removal, active-combo fire date, macro-page horizontal scroll. They live in `MindwealthUI_Vue`, outside the two repos audited. A single visual pass on the live site closes most of them | 2026-08-17 | docs `All of Us … - STATUS.md`, `11july_mail - STATUS.md` §Caveat | NOT_ASKED — needs a live-site pass, not a question to Rohit | — |
| 7 | **The 11 July source file is truncated.** `11july_mail.md` is 32 lines and cuts off mid-sentence at "Individual function click-thr…", so the final Part-2B item was never assessed. The full text needs re-pulling from the thread | 2026-07-11 | doc `11july_mail - STATUS.md` §Note on source file | NOT_ASKED — re-pull the mail rather than ask him to resend | — |
| 8 | **Nothing in this feature has a mail thread or chat classified against it** beyond two threads — the source material is saved `.md` / `.txt` exports, not indexed mail. Statuses here age silently | 2026-09-03 | internal | NOT_ASKED — ours to fix | — |

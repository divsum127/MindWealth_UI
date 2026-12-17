# ai_analyst — feature hub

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
| `docs/instruction_docs/ai_analyst/ai_analyst_spec_doc.md` | md | 2026-07-26 |
| `docs/instruction_docs/ai_analyst/ai_analyst_implementation_log.md` | md | 2026-07-26 |

## Mail threads

| Thread | First | Last | Msgs |
|---|---|---|---|
| [softbank chatbot](https://mail.google.com/mail/u/0/#all/1a1f16510f95ad73) | 2026-11-18 | 2026-11-24 | 2 |
| [chatbot query today msft and meta and how to refresh price by doi](https://mail.google.com/mail/u/0/#all/1a20aefc771d399c) | 2026-11-24 | 2026-11-24 | 1 |
| [ai chatbot query and response - why is source B used here?](https://mail.google.com/mail/u/0/#all/19fae9b4ae029ba5) | 2026-07-29 | 2026-07-29 | 1 |
| [MindWealth — AI Analyst / Overwatch Agent: Corrected Full Spec + ](https://mail.google.com/mail/u/0/#all/19eba4dd34eda9f8) | 2026-06-11 | 2026-07-10 | 2 |
| [query on chatbo t- clarification](https://mail.google.com/mail/u/0/#all/19f254c54ec9fd1f) | 2026-07-03 | 2026-07-03 | 1 |
| [Tab behaviour spec for the AI Analyst floating panel](https://mail.google.com/mail/u/0/#all/19e4ed2bd597a2d9) | 2026-05-22 | 2026-05-22 | 1 |
| [AI Analyst Overwatch agent driving the AI Analyst floating panel ](https://mail.google.com/mail/u/0/#all/19e4ee57ecbde55b) | 2026-05-22 | 2026-05-22 | 1 |
| [chatbot deep dive button - new query](https://mail.google.com/mail/u/0/#all/19e3e730a6044064) | 2026-05-18 | 2026-05-18 | 1 |
| [Fwd: Improving chatbot as I had requested earlier to benefit from](https://mail.google.com/mail/u/0/#all/19d4e861dec6dfb3) | 2026-04-03 | 2026-04-03 | 1 |

## Claude chats

| Started | Chat | Prompts | Resume |
|---|---|---|---|
| 2026-12-15 | (no human prompt) | 0 | `claude --resume 3d7e80b0` |
| 2026-11-25 | <system-reminder> Linked sessions now (status, not an instru | 1 | `claude --resume aefe6831` |
| 2026-11-24 | (no human prompt) | 0 | `claude --resume 8438a36e` |
| 2026-11-24 | (no human prompt) | 0 | `claude --resume e2c3e179` |
| 2026-11-24 | <system-reminder> Linked sessions now (status, not an instru | 7 | `claude --resume 8f767dd1` |
| 2026-11-05 | <system-reminder> Linked sessions now (status, not an instru | 6 | `claude --resume 411c815d` |
| 2026-11-04 | (no human prompt) | 0 | `claude --resume 2bf1260d` |
| 2026-08-27 | Can I access Rohit's chat history? He's using the chatbot on | 1 | `claude --resume 80496c56` |
| 2026-08-20 | [22:40, 2026/8/20] Rohit Malhotra Mindwealth: quick one -- w | 1 | `claude --resume 7e8e2077` |
| 2026-08-18 | Check the ai analyst codebase and the ai analyst panel on th | 3 | `claude --resume 7c942f93` |
| 2026-08-17 | <ide_opened_file>The user opened the file /home/ubuntu/uiv2/ | 2 | `claude --resume 3fbfacfc` |

## Calls, meetings & messages

_No calls or messages recorded for this feature._

## Owed to prod

| Age | Block | Anchor |
|---|---|---|
| 121d | Chat history endpoint 500 (pandas metadata) + India health check  ⚠ DEV-ONLY | `docs/dev_to_prod_migration_todos.md#L2067` |
| 121d | "Could not reach the analyst" — permanent fix, **two repos, ship  | `docs/dev_to_prod_migration_todos.md#L1997` |
| 120d | AI Analyst panel wiring audit: defects found, **nothing fixed yet | `docs/dev_to_prod_migration_todos.md#L1631` |
| 120d | AI Analyst panel: audit defects FIXED on dev, awaiting prod cutov | `docs/dev_to_prod_migration_todos.md#L1536` |
| 41d | Chatbot target % precompute (KRW/JPY/INR high-price fix) | `docs/dev_to_prod_migration_todos.md#L201` |
| 41d | Chatbot: exited trades no longer served as open + serve-time repr | `docs/dev_to_prod_migration_todos.md#L192` |
| 27d | Chatbot SOURCE C: entry list labelled Long/Short, not "BUY candid | `docs/dev_to_prod_migration_todos.md#L139` |
| 22d | Chatbot live price check: system price vs market price ([W59]) | `docs/dev_to_prod_migration_todos.md#L95` |

## Job status entries (26)

| Date | Status | Entry | Anchor |
|---|---|---|---|
| 2026-11-24 | SUCCESSFUL | **Chatbot conversation suite (routing, web vs internal, multi-turn con | `docs/mindwealth_ui_job_status.md#L573` |
| 2026-11-24 | SUCCESSFUL | **Rohit 23 Nov WhatsApp "AI Analyst should check system price vs live  | `docs/mindwealth_ui_job_status.md#L618` |
| 2026-11-24 | SUCCESSFUL | **Rohit 24 Nov WhatsApp chatbot messages added to `latest_wttsp_tasks_ | `docs/mindwealth_ui_job_status.md#L594` |
| 2026-11-24 | SUCCESSFUL | **[W59] Chatbot live price check: system price vs market price (Rohit  | `docs/mindwealth_ui_job_status.md#L621` |
| 2026-11-05 | SUCCESSFUL | **Chatbot quoted BDGI stop "0.29% below entry" (real 1.49%): closed tr | `docs/mindwealth_ui_job_status.md#L816` |
| 2026-11-05 | SUCCESSFUL | **Chatbot target % wrong on high-priced names (005930.KS "+146.14%", 0 | `docs/mindwealth_ui_job_status.md#L784` |
| 2026-11-05 | SUCCESSFUL | **Chatbot told the user "system data is stale" on BDGI.TO (30 Oct, dev | `docs/mindwealth_ui_job_status.md#L798` |
| 2026-09-26 | SUCCESSFUL | **8514 audit: Lossless AI Analyst alert grouping MW-024** — SUCCESSFUL | `docs/mindwealth_ui_job_status.md#L4214` |
| 2026-09-26 | SUCCESSFUL | **8514 audit: Distinct Overwatch sidebar views MW-023** — SUCCESSFUL O | `docs/mindwealth_ui_job_status.md#L4209` |
| 2026-08-20 | SUCCESSFUL | **`chatbot-dev` → `chatbot-prod` merge + prod deploy — closes the 74-c | `docs/mindwealth_ui_job_status.md#L2172` |
| 2026-08-18 | SUCCESSFUL | **Full chatbot verification sweep — every historically broken query re | `docs/mindwealth_ui_job_status.md#L2297` |
| 2026-08-18 | SUCCESSFUL | **Chatbot bug sweep against the `mindwealth todos` sheet + audit gaps  | `docs/mindwealth_ui_job_status.md#L2263` |
| 2026-08-18 | SUCCESSFUL | **AI Analyst panel — end-to-end wiring audit (codebase + live dev site | `docs/mindwealth_ui_job_status.md#L2224` |
| 2026-08-18 | SUCCESSFUL | **Remaining chatbot defects — five fixes with edge-case guards, plus r | `docs/mindwealth_ui_job_status.md#L2275` |
| 2026-08-18 | SUCCESSFUL | **AI Analyst panel — fix the audit findings across backend + Nuxt (5 p | `docs/mindwealth_ui_job_status.md#L2213` |

_11 older entries — see `docs/mindwealth_ui_job_status.md`._
<!-- MEMORY:END generated -->

## Decisions ledger

Every row needs a source. `msg:<id>` points at a mail in `index.jsonl`;
`call`/`doc` are fine too, as long as the origin is named.

| Date | Decision | Source | Code ref |
|---|---|---|---|
| 2026-07-20 | **SSE runs on an in-process event bus with `uvicorn workers=1`.** Redis was never available on the host, so multi-worker SSE is deferred rather than faked | doc: `ai_analyst_implementation_log.md` §Architecture decisions (locked); answers spec open question 2 | `api/services/overwatch_event_bus.py` |
| 2026-07-20 | **Alert triggers are rule-based; Claude writes copy only, and only optionally.** A model outage degrades wording, never whether an alert fires | doc: ai_analyst_implementation_log.md §Architecture decisions | `api/services/analyst_service.py` |
| 2026-07-20 | Degradation floor stays at the spec's 60% watch/breach threshold rather than being tuned per combo | doc: ai_analyst_spec_doc.md + implementation log | `api/services/analyst_service.py` |
| 2026-07-20 | **Tab filtering is available on both sides**: the server filters by `channel`, and the client may also filter `panel_alerts[]` by `channel` or `type`. Neither side is authoritative, so a frontend bug cannot hide an alert the backend sent | doc: implementation log §Architecture decisions | `api/routers/analyst.py` |
| 2026-07-20 | Cross-page chat keeps **one `session_id` in the Nuxt layout** (frontend owns it); the backend supplies a `context` bundle plus `page_context` per message | doc: implementation log §2.6 Cross-page chat (PULL mode) | `api/services/analyst_service.py` |
| 2026-07-20 | Regime override logic lives in one shared `compute_macro_override()` used by both portfolio and analyst, rather than two copies drifting apart | doc: implementation log §Architecture decisions | `api/services/macro_override.py` |
| 2026-08-18 | AI Analyst panel wiring audit: defects were found and fixed **on dev only**; nothing shipped to prod in the same pass. Two separate `[PENDING]` blocks track it | doc: `docs/dev_to_prod_migration_todos.md` (2026-08-18 entries) | see `docs/memory/PROD_QUEUE.md` |

## Open questions

`status`: `NOT_ASKED` (we owe Rohit the question) · `ASKED` (sent, waiting) ·
`ANSWERED` (fill the answer source). This table is the "what is communicated,
what is not" ledger — keep it honest.

| # | Question | Asked on | Channel | Status | Answer source |
|---|---|---|---|---|---|
| 1 | Confirm the `trade_store` path on the AWS server — the spec assumed `~/uiv2/MindWealth_UI/trade_store/` | 2026-05-22 | doc `ai_analyst_spec_doc.md` §THREE OPEN QUESTIONS | ANSWERED — `trade_store/` exists at the repo root and is what the running API reads; the spec's assumption was right | repo: `trade_store/` |
| 2 | Is Redis available on the AWS server? Yes → SSE pub/sub via Redis; no → 60s EventSource polling fallback. Determines how `useOverwatch` is built | 2026-05-22 | doc `ai_analyst_spec_doc.md` §THREE OPEN QUESTIONS | ANSWERED — no Redis anywhere in the repo or requirements; shipped as an in-process bus pinned to `workers=1`. Redis-backed SSE for multi-worker stays on the deferred list | code: `api/services/overwatch_event_bus.py` |
| 3 | Does `macro_intelligence_agent.py` write a `historical_analogs` block to its nightly JSON, per the April 22 spec, or does it need adding? | 2026-05-22 | doc `ai_analyst_spec_doc.md` §THREE OPEN QUESTIONS | ANSWERED — it is written today by `src/macro_intelligence/output/json_writer.py` and consumed through `api/schemas/analyst.py` / `api/services/analyst_service.py` | code: `src/macro_intelligence/output/json_writer.py` |
| 4 | The Nuxt Overwatch panel (360px slide-in) and removal of the `overwatch-panel.ts` mocks are frontend work in `MindwealthUI_Vue`, not this repo. Who lands it, and when? The backend has been complete since v1.8.1 (2026-07-20) | — | internal / frontend | NOT_ASKED — owner is the Nuxt side; backend is not blocking | doc: implementation log §What I did not build |
| 5 | Economic surprise as a dedicated alert type, and weekly-vs-monthly per-combo degradation sensitivity — both listed as deferred with no decision recorded. Worth asking Rohit whether either is wanted before v2 | — | — | NOT_ASKED | doc: implementation log §Still deferred |
| 6 | **Asset-event context agent.** For a major, sustained price move or exit (for example, MCD's seven consecutive down months), should the analyst investigate company-specific news/results, sector implications, broader-market context, and related assets, then state evidence and uncertainty rather than invent causality? Define trigger thresholds, approved news sources, lookback, and output placement. | 2026-09-12 | WhatsApp: Rohit, pasted into Codex task 15 Sep 2026 | NOT_ASKED — product/AI design requirement, not yet specified | — |

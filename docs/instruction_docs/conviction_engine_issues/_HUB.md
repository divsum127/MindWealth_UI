# conviction_engine — feature hub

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
| `docs/instruction_docs/conviction_engine_issues/conviction_sheet_pending_updates.md` | md | 2026-10-26 |
| `docs/instruction_docs/conviction_engine_issues/parth_conviction_ui_handoff_2026-10-25.md` | md | 2026-10-25 |
| `docs/instruction_docs/conviction_engine_issues/sp500_point_in_time_bq_replay_scope.md` | md | 2026-10-25 |
| `docs/instruction_docs/conviction_engine_issues/consolidated_note_2026-07-28_section_5_7_correction.md` | md | 2026-10-25 |
| `docs/instruction_docs/conviction_engine_issues/conviction_todos_master_2026-10-25.md` | md | 2026-10-25 |
| `docs/instruction_docs/conviction_engine_issues/rohit_1sep_corrections.md` | md | 2026-10-15 |
| `docs/instruction_docs/conviction_engine_issues/conviction_fixes_decisions.md` | md | 2026-10-15 |
| `docs/instruction_docs/conviction_engine_issues/engine_layers_spec.html` | html | 2026-08-02 |
| `docs/instruction_docs/conviction_engine_issues/FS_Slice_Followup_Divyanshu.docx.pdf` | pdf | 2026-08-02 |
| `docs/instruction_docs/conviction_engine_issues/conviction_fixes_open_questions.md` | md | 2026-08-02 |
| `docs/instruction_docs/conviction_engine_issues/Divyanshu_Business_Type_Reply 30 July_conviction doubts.pdf` | pdf | 2026-07-31 |
| `docs/instruction_docs/conviction_engine_issues/ce_developer_spec_latest.html` | html | 2026-07-29 |
| `docs/instruction_docs/conviction_engine_issues/ConvictionEngine_v6_Internal.pdf` | pdf | 2026-07-29 |
| `docs/instruction_docs/conviction_engine_issues/Conviction_Engine_Consolidated_Note_Divyanshu_2026-07-28.docx` | docx | 2026-07-29 |

## Mail threads

| Thread | First | Last | Msgs |
|---|---|---|---|
| [question on what affects stock prices](https://mail.google.com/mail/u/0/#all/1a1409d56ab05b26) | 2026-10-16 | 2026-10-16 | 2 |
| [Comments; Answers to the 4 questions - Re: conviction engine fixe](https://mail.google.com/mail/u/0/#all/1a0d2e5829a0cf71) | 2026-09-24 | 2026-09-24 | 1 |
| [Re: conviction engine fixes and some doubts](https://mail.google.com/mail/u/0/#all/1a0baba655f22dd8) | 2026-09-21 | 2026-09-21 | 1 |
| [checking your conviction engine implementation](https://mail.google.com/mail/u/0/#all/1a040e09e8d2b5b7) | 2026-08-26 | 2026-09-10 | 3 |
| [Re: Conviction engine fixes open questions](https://mail.google.com/mail/u/0/#all/19fae295473786ee) | 2026-07-29 | 2026-08-17 | 3 |
| [Re: Follow-up to yesterday's 11 answers — FS score slice, plus tw](https://mail.google.com/mail/u/0/#all/19fb680b30dc0cc2) | 2026-07-31 | 2026-07-31 | 1 |
| [Fwd: confi - conviction engine - understanding](https://mail.google.com/mail/u/0/#all/19e0bf0fe44a4ad4) | 2026-05-09 | 2026-07-23 | 2 |
| [DIVYANSHU FOR YOU - Conviction Engine v5 — Full code changes, arc](https://mail.google.com/mail/u/0/#all/19e5bd9eb85f31c4) | 2026-05-24 | 2026-07-23 | 2 |
| [hi Divyanshu - I need this done as of two days ago - Re: AHIL/DIV](https://mail.google.com/mail/u/0/#all/19f83ebc238c8f11) | 2026-07-21 | 2026-07-22 | 2 |
| [CLAUDE MODIFIED PROMPT FOR API USED IN CLAUDE DAILY REPORT](https://mail.google.com/mail/u/0/#all/19e3f101ae937df5) | 2026-05-19 | 2026-07-20 | 4 |
| [Conviction Engine Fixes, Missing Implementations, & Feature Addit](https://mail.google.com/mail/u/0/#all/19f7d3d06065d186) | 2026-07-20 | 2026-07-20 | 3 |
| [FOR PARTH - Conviction Engine · Website UI/UX — full build brief ](https://mail.google.com/mail/u/0/#all/19e5be06c16c36a5) | 2026-05-24 | 2026-05-24 | 1 |
| [CONVICTION ENGINE PAGE - parts relevant for AHIL in bold in below](https://mail.google.com/mail/u/0/#all/19e3edec46cec177) | 2026-05-18 | 2026-05-18 | 1 |
| [Project Brief: The Fundamental "Conviction Engine" Sub-Agent (V3)](https://mail.google.com/mail/u/0/#all/19d6f284e7940af0) | 2026-04-09 | 2026-04-09 | 1 |
| [AHIL Pl read. - what claude does - Re: Forced Allocation Logic an](https://mail.google.com/mail/u/0/#all/19d69ad8afc176d7) | 2026-04-08 | 2026-04-08 | 1 |
| [Forced Allocation Logic and some rough thoughts on how i pick ass](https://mail.google.com/mail/u/0/#all/19d5093aa0d82413) | 2026-04-03 | 2026-04-03 | 1 |
| [fundamentals/value/sentiment chat with gemini re msft](https://mail.google.com/mail/u/0/#all/19d48f970d091494) | 2026-04-02 | 2026-04-02 | 1 |

## Claude chats

| Started | Chat | Prompts | Resume |
|---|---|---|---|
| 2026-12-14 | (no human prompt) | 0 | `claude --resume df1b7d5c` |
| 2026-12-03 | (no human prompt) | 0 | `claude --resume 78f99ab5` |
| 2026-12-01 | <system-reminder> Linked sessions now (status, not an instru | 5 | `claude --resume e13b7f58` |
| 2026-11-19 | <system-reminder> Linked sessions now (status, not an instru | 1 | `claude --resume aff3f752` |
| 2026-11-05 | <system-reminder> Linked sessions now (status, not an instru | 6 | `claude --resume 13579d9a` |
| 2026-10-22 | <command-message>refer</command-message> <command-name>/refe | 22 | `claude --resume 4072d9d6` |
| 2026-10-07 | [Codex] | Conviction Engine — recalculate stored records | | | 1 | `claude --resume b890add5` |
| 2026-09-22 | [Codex] # Files mentioned by the user: ## ROHIT_REPLY_DRAFT. | 18 | `claude --resume 573ea857` |
| 2026-09-22 | [Codex] get all context from Analyze conviction engine conte | 2 | `claude --resume 7e6c9d14` |
| 2026-09-19 | [Codex] analyze the context from conviction engine | 14 | `claude --resume 86827eae` |
| 2026-09-17 | [Codex] analyze all previous chats and memory , mails [$refe | 4 | `claude --resume 2718faa6` |
| 2026-09-11 | summarize the latest conviction engine mail , doc Rohit sent | 1 | `claude --resume 4d6b4b5c` |
| 2026-09-03 | please share v6 you refer to in yoru conviciton engien email | 6 | `claude --resume b2fcc1d0` |
| 2026-08-27 | checking your conviction engine implementation Look at this  | 15 | `claude --resume 88dac147` |

## Calls, meetings & messages

| Date | Channel | Record | Open actions here | Mentions here |
|---|---|---|---|---|
| 2026-10-30 | whatsapp | `docs/memory/conversations/2026-10-30_whatsapp_rohit.md` | C1030-A05, C1030-A06 | 1 |

_Full list and quotes: `docs/memory/CONVERSATIONS.md`._

## Owed to prod

| Age | Block | Anchor |
|---|---|---|
| 118d | Claude v3 Addendum §1 follow-ups: 9H schema parity + NaN convicti | `docs/dev_to_prod_migration_todos.md#L1304` |
| 112d | Design-review Section I fixes + exit_fired / tier bugs | `docs/dev_to_prod_migration_todos.md#L1319` |
| 111d | Nuxt frontend: shortlist rows no longer relabelled Tier A | `docs/dev_to_prod_migration_todos.md#L1028` |
| 111d | Conviction engine: adjusted-EPS coverage, yield-trap dividend bas | `docs/dev_to_prod_migration_todos.md#L1052` |
| 105d | Conviction: agentic dimension provenance, issuer adjusted EPS, di | `docs/dev_to_prod_migration_todos.md#L217` |
| 90d | Conviction Engine approval gates, confidence hardening and audit  | `docs/dev_to_prod_migration_todos.md#L712` |
| 88d | Conviction Engine live audit API and Nuxt verification view | `docs/dev_to_prod_migration_todos.md#L661` |
| 85d | Conviction audit semantics and provenance, API 1.17.0 | `docs/dev_to_prod_migration_todos.md#L623` |
| 62d | Rohit WhatsApp 15 Oct: web Nightly Brief formatting, RARE/EXTREME | `docs/dev_to_prod_migration_todos.md#L359` |
| 52d | Conviction Engine: Rohit 21/24 Sep decisions, dividend specials,  | `docs/dev_to_prod_migration_todos.md#L226` |
| 41d | Conviction on-demand research (agents + Tavily) | `docs/dev_to_prod_migration_todos.md#L157` |
| 41d | Conviction FD votes: SEC quarterly depth, margin in bp, buyback l | `docs/dev_to_prod_migration_todos.md#L165` |
| 15d | Tier alert percentile label shows each variable's real window (CA | `docs/dev_to_prod_migration_todos.md#L80` |

## Job status entries (45)

| Date | Status | Entry | Anchor |
|---|---|---|---|
| 2026-12-15 | SUCCESSFUL | **S18 NVDA P/E percentile wrong (93rd at P/E 16) and S19 NVDA yield tr | `docs/mindwealth_ui_job_status.md#L190` |
| 2026-12-01 | SUCCESSFUL | **Group reply doc: every "Check before sending" item confirmed, exact  | `docs/mindwealth_ui_job_status.md#L417` |
| 2026-11-27 | SUCCESSFUL | **Chatbot macro variable history: value on a date, low/high/average ov | `docs/mindwealth_ui_job_status.md#L451` |
| 2026-11-25 | SUCCESSFUL | **wttsp task: Rohit's 30 Oct WhatsApp batch (G VXTS threshold, 5d/5e n | `docs/mindwealth_ui_job_status.md#L492` |
| 2026-11-23 | SUCCESSFUL | **Macro display and data fixes from Rohit's WhatsApp: W32 (daily close | `docs/mindwealth_ui_job_status.md#L672` |
| 2026-11-19 | SUCCESSFUL | **Chatbot called SFTBY "#2 in the current BUY candidates list" under " | `docs/mindwealth_ui_job_status.md#L707` |
| 2026-11-05 | SUCCESSFUL | **Conviction on-demand research button: agent dimensions + Tavily per  | `docs/mindwealth_ui_job_status.md#L861` |
| 2026-11-05 | SUCCESSFUL | **Conviction FD votes on AMD: "35.09% ≥ 100bp", FCF/revenue "unknown", | `docs/mindwealth_ui_job_status.md#L853` |
| 2026-11-05 | SUCCESSFUL | **`ssi` and `conviction` tabs: same column O "Added on / Source" (user | `docs/mindwealth_ui_job_status.md#L897` |
| 2026-10-26 | SUCCESSFUL | **Conviction loop: finish open conviction-tab to-dos end to end (user' | `docs/mindwealth_ui_job_status.md#L979` |
| 2026-10-25 | SUCCESSFUL | **Conviction Engine to-dos worked end to end on dev (CE-01/02/03/04/05 | `docs/mindwealth_ui_job_status.md#L1022` |
| 2026-10-25 | SUCCESSFUL | **Conviction Engine + Conviction page to-do audit and new `conviction` | `docs/mindwealth_ui_job_status.md#L1016` |
| 2026-10-25 | SUCCESSFUL | **Conviction to-dos, second batch (CE-06/10/11/12/13/18/20/21/29/31/35 | `docs/mindwealth_ui_job_status.md#L1039` |
| 2026-10-24 | SUCCESSFUL | **macro_tasks 5c.2 — label the tier basis (absolute gate vs percentile | `docs/mindwealth_ui_job_status.md#L1078` |
| 2026-10-07 | SUCCESSFUL | **Audit Conviction Engine stored-record recalculation status and recov | `docs/mindwealth_ui_job_status.md#L1446` |

_30 older entries — see `docs/mindwealth_ui_job_status.md`._
<!-- MEMORY:END generated -->

## Decisions ledger

Every row needs a source. `msg:<id>` points at a mail in `index.jsonl`;
`call`/`doc` are fine too, as long as the origin is named.

| Date | Decision | Source | Code ref |
|---|---|---|---|
| 2026-09-01 | Dividend cadence counted by payment frequency, not trailing 12m | msg:1a05bedfe8ea89a8 | `29fff0c61` |
| 2026-09-01 | There is no v6 spec document — v6 exists only in code. Rohit asked for it on WhatsApp, then self-corrected ("oh ok v6 is not a document but some live engine"). Do not promise him a v6 doc; describe the code instead | whatsapp:2026-09-01 12:03 + msg:1a05bedfe8ea89a8 §A | — |
| 2026-09-01 | The "third document" Rohit says we are missing is the 11-page `Conviction_Engine_Consolidated_Note_Divyanshu_2026-07-28.docx`. It was attached to msg:1a05bedfe8ea89a8 (36,389 bytes, byte-identical to our copy) **and** has been in this folder since 29 July. Nothing to request from him | msg:1a05bedfe8ea89a8 attachment | `docs/instruction_docs/conviction_engine_issues/` |
| 2026-09-19 | Rohit confirmed that “Tavela” meant Tavily. Use Tavily for research/search evidence only, not as the authoritative structured source for dividends or financial statements | user-provided answer in Codex task `Analyze conviction engine context` | `chatbot/agents/web_search_agent.py` |
| 2026-09-21 | P/E history confidence policy is **20+ years full-confidence, 10 to below 20 provisional, under 10 neutral**. Point-in-time EPS depth, not price history, is the limiting input. | mail msg:1a0c341380f3954b; reconciled reply V4 | valuation-history gate — implementation pending |
| 2026-09-21 | Test paid sources for dividends and point-in-time P/E **independently**, not as an AND condition. A provider may be useful for either, both or neither; checking samples/quotes is approved, purchasing is not. | mail msg:1a0c341380f3954b; reconciled reply V4 | provider comparison pending |
| 2026-09-21 | Conviction remains non-binding outside its report until Ahil demonstrates added value. It may describe a modifier after an incoming quant SELL but must not originate or control a portfolio exit from Conviction alone. | mail msg:1a0c341380f3954b plus 14 Sep standing instruction; reconciled reply V4 | dev audit/report only |
| 2026-09-24 | SBUX stays a compounder, labelled **mature/transitioning** ("Confirm SBUX as compounder with a mature/transitioning override for now." → "ok") | msg:1a0d2e5829a0cf71 | `config/conviction_business_type_overrides.json` (2026-10-25, dev) |
| 2026-09-24 | Telcos and regulated utilities stay **not covered** until Rohit writes the framework ("till i do, keep as not covered.") | msg:1a0d2e5829a0cf71 | `BusinessType.TELCO` / `REGULATED_UTILITY` → coverage incomplete (2026-10-25, dev) |
| 2026-09-24 | SFTBY is not a telco ("one of teh biggest tech venture cap/holding companies") | msg:1a0d2e5829a0cf71 | `holding_company` override (2026-10-25, dev) |
| 2026-09-24 | Corrected dividend method approved globally, conditional on excluding extraordinary dividends and period mismatches ("YES assuming the dividend itself is being computed carefuylly … not corrupted by an extraordinary dividend") | msg:1a0d2e5829a0cf71 | specials classifier + data-gap hold (2026-10-25, dev); penalty flag still off until the diff is sent |
| 2026-09-24 | Two-name agent comparison approved (NVDA, Google), agent dimensions stay **request-only** ("yes approve for 2 names and yes (request only(") | msg:1a0d2e5829a0cf71 | `scripts/conviction_agent_pilot.py` (not yet run) |
| 2026-09-21 | Mixed businesses: dominant operating segment is the tie-break, with documented overrides ("yes to the first part of. your q in general") | msg:1a0c341380f3954b | not coded |
| 2026-11-05 | FD votes source quarter depth from SEC companyfacts for US filers (yfinance's 5 quarters cannot compute revenue acceleration or FCF YoY). Margin trend = absolute margin points, TTM vs prior TTM; buyback vote stays on net share count, label shows repurchase $, RSU withholding and SBC. Dev decision under Rohit's 21 Oct complaint, same source tier as his 28 July note §8 | whatsapp:2026-10-21 (AMD screenshots) | `src/conviction_engine/sec_quarterly.py`, `fd_votes.py` (dev, uncommitted) |
| 2026-11-05 | On-demand research = Rohit's "click Tavily and ask for it to be filled up". Agent dimensions run per click (scored, sourced, persisted in manual_overrides); Tavily results are cited context only, never scored, per the 19 Sep Tavily decision | whatsapp:2026-10-21 + user go-ahead 2026-11-05 | `src/conviction_engine/on_demand_research.py`, Nuxt `ConvictionResearchButton.vue` (dev, uncommitted) |

## Open questions

`status`: `NOT_ASKED` (we owe Rohit the question) · `ASKED` (sent, waiting) ·
`ANSWERED` (fill the answer source). This table is the "what is communicated,
what is not" ledger — keep it honest.

| # | Question | Asked on | Channel | Status | Answer source |
|---|---|---|---|---|---|
| 1 | Is the dividend period-attribution + specials-classifier work (C2) worth doing **only** for the NZ dividend names? Rohit's own steer: probably not on its own, but if the same provider also gives trailing P/E history for the USA names (D) it may be worth it, and a paid API is likely the only route. Needs a provider shortlist + price before he decides | 2026-09-01 | WhatsApp 13:17 (he raised it; also "see email") | NOT_ASKED — he asked **us** to assess and come back with a recommendation | — |
| 2 | Which paid data provider, at what cost, for point-in-time trailing EPS (20-year P/E percentile, item D) and dividend declaration text/period labels (C2)? | — | — | NOT_ASKED | — |
| 3 | Capital-intensive telco/utility valuation spec — Rohit said he is writing it. Until then telcos and regulated utilities gate as COVERAGE INCOMPLETE (dev, 2026-10-25) | 2026-09-01 | mail msg:1a05bedfe8ea89a8 | ASKED (he owes us) — interim policy ANSWERED 24 Sep | msg:1a0d2e5829a0cf71 "till i do, keep as not covered." |
| 4 | 10 Sep forward to Ahil: Divyanshu to run **live testing** of the engine with Ahil; Ahil to judge whether the engine in its current form **adds value**. Also a chase — no reply to his 1 Sep mail (A–G) is on record | 2026-09-10 | mail msg:1a08a5d1b0ac373a | NOT_ASKED — action on us; re-chased by Rohit 24 Sep ("yes chase Ahil please"). Blocked on the dev recalc (sheet `conviction` CE-27) | msg:1a0d2e5829a0cf71 |
| 5 | Buyback vote: should gross repurchase count when dilution hides it? NVDA bought back $55B TTM yet net shares −0.8% (stable); AMD $221M TTM vs $1.57B prior year, net +0.7%. Option: positive when repurchase ≥ X% of market cap and net shares not up ≥1% | — | — | NOT_ASKED | — |
| 6 | BQ Gross Margin Trend: now ±200bp absolute (was relative ≈ ±100bp on a 50% margin name). Keep 200bp or align with the FD vote's 100bp? | — | — | NOT_ASKED | — |
| 7 | On-demand research button (Rohit 21 Oct): built on dev 2026-11-05 (agent dims per click, $5/request and $20/day caps; Tavily context per FD vote, not scored). Confirm Tavily-found numbers stay unscored, the caps, and who may click on prod | — | — | NOT_ASKED — built, needs his confirmation | — |
| 8 | yfinance buyback spend includes RSU tax withholding, so `buyback_suspension_flag` can mis-fire. Move the flag to SEC `PaymentsForRepurchaseOfCommonStock`? | — | — | NOT_ASKED | — |
| 9 | CEO quality: 23 of 33 US records know the CEO only "since at least" a date (proxy PvP window), so the objective TSR-vs-SPY score is skipped by design. Score TSR over that partial window (labelled), or keep relying on the on-demand agent? | — | — | NOT_ASKED | — |

## 17 September 2026 close-out

Development-side fixes, evidence and alternative-source research are complete. The consolidated
result and counts are in
`reports/conviction_engine_closeout_2026-09-17/CONVICTION_ENGINE_CLOSEOUT.md`; the contextual reply
that refers back to Rohit's 26 August, 1 September and 10 September mails is in
`reports/conviction_engine_closeout_2026-09-17/ROHIT_EMAIL_DRAFT.md`; the requested Ahil test is
prepared in `reports/conviction_engine_closeout_2026-09-17/AHIL_LIVE_TEST_PACK.md`.

Current boundary: six dev code/report defects are fixed and regression-tested; seven Rohit
decisions and three external/human follow-ups remain. No production change or shared-store bulk
recalculation has been made.

## 19 September 2026 development-site integration

The completed safety fixes are now exposed on the development website at port 8514 through the
**Safeguards & audit** view. API 1.16.0 adds `GET /api/v1/conviction/audit`, and the page shows the
real 197-record store with explicit `not_recorded` legacy state, dividend approval gates,
low-confidence neutralisation, framework coverage, P/E history depth, statement status and agent
usage. Both dev services were rebuilt/restarted and browser-verified. Production and the shared
store recalculation remain untouched pending the open business-policy decisions.

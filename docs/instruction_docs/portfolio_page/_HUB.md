# portfolio_page — feature hub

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
| `docs/instruction_docs/portfolio_page/portfolio_implementation_log.md` | md | 2026-09-02 |
| `docs/instruction_docs/portfolio_page/portfolio_sizer_v2_18June.md` | md | 2026-08-17 |
| `docs/instruction_docs/portfolio_page/spec_15July.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/mindwealth_portfolio_v4.html` | html | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/ikbr_details.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/ahil_analysis/MindWealth_Consolidated_Report.pdf` | pdf | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/ahil_analysis/MindWealth_Ahil_NAV_FILLED_VersionA_GATED_FIXED_DAILYDD.xlsx` | xlsx | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/ahil_analysis/MindWealth_Ahil_NAV_FILLED_GATED_FIXED_DAILYDD.xlsx` | xlsx | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/Parth_Portfolio_Spec_v1.docx.pdf` | pdf | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/PORTFOLIO_PAGE_AIM_AND_STATUS.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/PORTFOLIO_DATA_ISSUES.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/PORTFOLIO_API_HANDOFF_02.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/PORTFOLIO_API_HANDOFF_01.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/OPEN_QUESTIONS_FOR_ROHIT.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/MindWealth_Portfolio_Unified_v5.html` | html | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/Ahil_portfolio_page_docs_2.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/Ahil_portfolio_page_docs.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/23July_reply_to_ahil_7_items.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/21July_review_specs.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/15July_imp_spec_additions.md` | md | 2026-07-26 |
| `docs/instruction_docs/portfolio_page/14July_axioms_and_specs.md` | md | 2026-07-26 |

## Mail threads

| Thread | First | Last | Msgs |
|---|---|---|---|
| [Fwd: amex card aws amazon](https://mail.google.com/mail/u/0/#all/1a1e5c9ad44a6df6) | 2026-11-16 | 2026-11-16 | 1 |
| [Architectural Shift - Moving to Dynamic Autonomous Loops](https://mail.google.com/mail/u/0/#all/1a02a0b26ae4082f) | 2026-08-22 | 2026-09-17 | 2 |
| [Making Claude more consistent with Payload - Claude Signals Promp](https://mail.google.com/mail/u/0/#all/1a03fa4b34f09d14) | 2026-08-26 | 2026-09-14 | 2 |
| [Some feedback and priorities - additional to prior emails](https://mail.google.com/mail/u/0/#all/19f83b17bff9295b) | 2026-07-21 | 2026-08-06 | 2 |
| [Re: regime doubts — answers on all three, plus portfolio/regime h](https://mail.google.com/mail/u/0/#all/19fd667fd4b1b9d8) | 2026-08-06 | 2026-08-06 | 1 |
| [IBKr api thing](https://mail.google.com/mail/u/0/#all/19fcf13d1c485f0d) | 2026-08-04 | 2026-08-04 | 1 |
| [Feedback on 20 July Consolidated Report](https://mail.google.com/mail/u/0/#all/19f83bc51839e192) | 2026-07-21 | 2026-07-21 | 1 |
| [IBKR API integration — plan and parallel paper/live setup](https://mail.google.com/mail/u/0/#all/19f873418327f002) | 2026-07-21 | 2026-07-21 | 1 |
| [Review 1 as we come close to the end of summer holidays - In betw](https://mail.google.com/mail/u/0/#all/19f4dbabc584fb15) | 2026-07-10 | 2026-07-19 | 2 |
| [IMPORTANT - PLEASE READ TODAY - Portfolio finalization — four-boo](https://mail.google.com/mail/u/0/#all/19f659d0e9202556) | 2026-07-15 | 2026-07-15 | 2 |
| [MindWealth · Portfolio Page (Unified) — PAGE BRIEF · Frontend Bui](https://mail.google.com/mail/u/0/#all/19f6762ddd4889f3) | 2026-07-15 | 2026-07-15 | 1 |
| [AHIL/DIVYANSHU FOLLOW-UP - (Parth just fyi)](https://mail.google.com/mail/u/0/#all/19f679cf72751af2) | 2026-07-15 | 2026-07-15 | 1 |
| [MindWealth — Consolidated Test Plan: Optimal N, Stop-Loss, Regime](https://mail.google.com/mail/u/0/#all/19f41f2769a5a6ac) | 2026-07-08 | 2026-07-08 | 1 |
| [fwd testing versus virtual trading](https://mail.google.com/mail/u/0/#all/19f03269b2a096a3) | 2026-06-26 | 2026-06-26 | 1 |
| [Fwd: Portfolio Sizer v2 — Updated Spec (what you have vs what to ](https://mail.google.com/mail/u/0/#all/19ed9d0c9706f14a) | 2026-06-18 | 2026-06-18 | 1 |
| [portfolio specs](https://mail.google.com/mail/u/0/#all/19ed9de28c792e20) | 2026-06-18 | 2026-06-18 | 1 |
| [Signals MasterSpec](https://mail.google.com/mail/u/0/#all/19eca4af7a26aab8) | 2026-06-15 | 2026-06-15 | 1 |
| [Three updates — SSI (to build), Claude prompt v2, ranked signal s](https://mail.google.com/mail/u/0/#all/19eba5eebc341663) | 2026-06-11 | 2026-06-11 | 1 |
| [VERY IMPORTANT - PLEASE READ - replacing claude api report with a](https://mail.google.com/mail/u/0/#all/19dfa267adbff196) | 2026-05-06 | 2026-05-06 | 1 |
| [fundamental sub agent updated](https://mail.google.com/mail/u/0/#all/19d91291f4d1969a) | 2026-04-16 | 2026-04-16 | 1 |
| [Fwd: MindWealth Pro ioS app post integrating](https://mail.google.com/mail/u/0/#all/19d58319ff871060) | 2026-04-05 | 2026-04-05 | 1 |
| [easy test to try - let me know what backtest looks like](https://mail.google.com/mail/u/0/#all/19d57fa0b248a0dd) | 2026-04-04 | 2026-04-04 | 1 |
| [Fwd: Claude Signals Report - Mar 31, 2026 6:00 PM EST](https://mail.google.com/mail/u/0/#all/19d4ddbcf5757b31) | 2026-04-03 | 2026-04-03 | 1 |
| [Fwd: Claude Signals Report - Mar 30, 2026 6:00 PM EST](https://mail.google.com/mail/u/0/#all/19d4ddc399b25692) | 2026-04-03 | 2026-04-03 | 1 |
| [Fwd: Important - Re: Improving chatbot as I had requested earlier](https://mail.google.com/mail/u/0/#all/19d48e3cc3e67bde) | 2026-04-02 | 2026-04-02 | 1 |
| [Fwd: Claude Signals Report - Apr 01, 2026 6:08 PM EST](https://mail.google.com/mail/u/0/#all/19d4dd2c425819a6) | 2026-04-02 | 2026-04-02 | 1 |

## Claude chats

| Started | Chat | Prompts | Resume |
|---|---|---|---|
| 2026-10-07 | [Codex] # Files pasted by the user: ## "Claude report — clea | 3 | `claude --resume 09bd6d06` |
| 2026-09-02 | * Harness Memory : Need a consolidated memory for my harness | 10 | `claude --resume 999bab73` |

## Calls, meetings & messages

| Date | Channel | Record | Open actions here | Mentions here |
|---|---|---|---|---|
| 2026-10-16 | call | `docs/memory/conversations/2026-10-16_call_rohit.md` | C1016-A25, C1016-A26, C1016-A27 | 2 |

_Full list and quotes: `docs/memory/CONVERSATIONS.md`._

## Owed to prod

_Nothing pending for prod._

## Job status entries (22)

| Date | Status | Entry | Anchor |
|---|---|---|---|
| 2026-10-03 | SUCCESSFUL | **Reconcile the WhatsApp reply tracker for SBI and Portfolio Risk/VEEV | `docs/mindwealth_ui_job_status.md#L4323` |
| 2026-09-26 | SUCCESSFUL | **8514 audit: Portfolio correlation trigger disclosure MW-021** — SUCC | `docs/mindwealth_ui_job_status.md#L4197` |
| 2026-09-26 | SUCCESSFUL | **8514 audit: Truthful disconnected Brokerage state MW-022** — SUCCESS | `docs/mindwealth_ui_job_status.md#L4203` |
| 2026-09-26 | SUCCESSFUL | **8514 audit: Portfolio cancellation allocation safeguard MW-019** — S | `docs/mindwealth_ui_job_status.md#L4184` |
| 2026-07-27 | SUCCESSFUL | **Investigate: dev `:8507` "service unavailable" + slow login for team | `docs/mindwealth_ui_job_status.md#L2864` |
| 2026-07-27 | SUCCESSFUL | **Analyze `PORTFOLIO_API_HANDOFF_02.md` + `PORTFOLIO_DATA_ISSUES.md`,  | `docs/mindwealth_ui_job_status.md#L2840` |
| 2026-07-23 | SUCCESSFUL | **Draft reply document to Ahil's "7 items to finalize test suite" emai | `docs/mindwealth_ui_job_status.md#L2983` |
| 2026-07-22 | SUCCESSFUL | **Daily personal-book (`book_id=personal`) snapshot job for future NAV | `docs/mindwealth_ui_job_status.md#L3111` |
| 2026-07-22 | SUCCESSFUL | **Ahil nav_engine.py integrated + live engine verification** — SUCCESS | `docs/mindwealth_ui_job_status.md#L3035` |
| 2026-07-22 | SUCCESSFUL | **Consolidated "questions for Rohit" — portfolio page backend review** | `docs/mindwealth_ui_job_status.md#L3091` |
| 2026-07-22 | SUCCESSFUL | **Portfolio daily NAV API + configurable sizer notional (v1.8.3)** — S | `docs/mindwealth_ui_job_status.md#L3039` |
| 2026-07-22 | SUCCESSFUL | **Portfolio implementation log — product overview section at top** — S | `docs/mindwealth_ui_job_status.md#L3023` |
| 2026-07-22 | SUCCESSFUL | **Portfolio Backend Remaining Build — Phases 0-9 (config layer, D1 siz | `docs/mindwealth_ui_job_status.md#L3099` |
| 2026-07-22 | SUCCESSFUL | **Ahil NAV analysis deliverables — implementation status refresh** — S | `docs/mindwealth_ui_job_status.md#L3027` |
| 2026-07-22 | PARTIAL | **Portfolio HANDOFF v1.8.2 — API + docs commit and push** — PARTIAL (d | `docs/mindwealth_ui_job_status.md#L2999` |

_7 older entries — see `docs/mindwealth_ui_job_status.md`._
<!-- MEMORY:END generated -->

## Decisions ledger

Every row needs a source. `msg:<id>` points at a mail in `index.jsonl`;
`call`/`doc` are fine too, as long as the origin is named.

| Date | Decision | Source | Code ref |
|---|---|---|---|
| 2026-07-22 | Serve one book only: `book_id=model` + `book=enhanced`; every other combination returns 422 with an explicit message rather than a silent empty book | doc: `docs/instruction_docs/portfolio_page/portfolio_implementation_log.md` | `api/services/portfolio_book.py` |
| 2026-07-22 | Sizing stays on the interim **cluster-% budget split**, not D1 slot dollars, until Rohit locks SLEEVES + N + notional (Asks 1 and 4). Shipping a slot engine on a guessed N would have to be redone | doc: portfolio_implementation_log.md §Architecture decisions | `api/services/portfolio_pipeline_service.py` |
| 2026-07-22 | `same_asset_siblings` populates on **every** holding row that has siblings, not only rows with negative R:R — the v5 mock (L601) and Parth's frontend brief win over D4 L21 | doc: `MindWealth_Portfolio_Unified_v5.html` L601 + `spec_15July.md` L33/L35 | `api/services/portfolio_pipeline_service.py` |
| 2026-07-22 | `PORTFOLIO_NOTIONAL` stays at `100_000_000` in code, knowingly conflicting with Ahil's $10M workbooks and the v5 charts, until Ask 1 is answered. The conflict is recorded, not silently resolved | doc: OPEN_QUESTIONS_FOR_ROHIT.md Ask 1 | `api/services/portfolio_service.py` |
| 2026-07-22 | D2 base size `NOT_APPLICABLE` renders as an N/A tier at 100% share, never as `$0` — a zero would read as a real sizing decision | doc: portfolio_implementation_log.md | `api/services/portfolio_pipeline_service.py` |
| 2026-07-22 | Breach dollars on `/portfolio/risk` stay cluster-% × notional; D7 true-weight breaches deferred until the sizer is on real slots | doc: portfolio_implementation_log.md | `api/services/portfolio_service.py` |
| 2026-07-22 | `/portfolio/sizing` added as an alias for the existing `/sizer` route rather than renaming it, so Parth's spec path works without breaking live callers | doc: portfolio_implementation_log.md §Problems faced | `api/routers/portfolio.py` |
| 2026-09-20 | A forwarded Portfolio screenshot contains unexpectedly blank fields. The exported chat omits the image payload, so the exact cells and expected semantics must be recovered before classifying this as data absence or a rendering defect. | WhatsApp: Rohit, 20 Sep 2026, attached export reviewed 23 Sep | Portfolio page visual/API audit pending |
| 2026-09-23 | Rohit wants an all-pages website call before his 29 Sep travel. Prepare page-by-page visible-state and open-decision evidence; Ahil should join where portfolio/signal tests determine the answer. | WhatsApp: Rohit, 23 Sep 2026, attached export reviewed 23 Sep | call preparation |
| 2026-10-16 | **IBKR go-live target: some version of the signal platform on the IBKR API with real money by end of Oct 2026**, running automatically. He had held off to make the first version solid. | call:2026-10-16 T165–T167 (`docs/memory/conversations/2026-10-16_call_rohit.md`) | C1016-A25 |
| 2026-10-16 | **SSI-overlay value is Ahil's re-test.** Ahil's earlier run (VIX as SSI proxy, pre-fix conviction) showed +1–1.5%; re-run on corrected SSI + conviction: worse = earlier gain was a fluke, better = real value. | call:2026-10-16 T157–T162 | C1016-A26 (Ahil) |

## Open questions

`status`: `NOT_ASKED` (we owe Rohit the question) · `ASKED` (sent, waiting) ·
`ANSWERED` (fill the answer source). This table is the "what is communicated,
what is not" ledger — keep it honest.

| # | Question | Asked on | Channel | Status | Answer source |
|---|---|---|---|---|---|
| 1 | **Notional + N.** Is the live MODEL book $100M (UI mock, current API) or $10M (Ahil workbooks + v5 charts)? Is production N fixed at 60, 80, or dynamic (= current open count)? Should Ahil's Test 1A result (N=80) override the July brief's N=60? Is `position_limit` a fixed cap or derived from open holdings? | 2026-07-20 (drafted) | doc `OPEN_QUESTIONS_FOR_ROHIT.md` Ask 1; N=60/120 discussed in msg:19f5a7ea0c434cfd | ASKED — Ahil's research answers $10M + N=60, Rohit's formal sign-off still outstanding | Partial: `ahil_analysis/` consolidated report |
| 2 | **Rebalancing rule.** Confirm the API must implement Axiom 2 (hold original slot to exit, no re-equalisation) even though Ahil's `nav_engine.py` still rebalances to 1/N on each entry? | 2026-07-20 (drafted) | doc `OPEN_QUESTIONS_FOR_ROHIT.md` Ask 2 | ASKED — research direction resolved (Axioms 1–2 say hold-to-exit); Ahil's engine not yet switched | Partial: `14July_axioms_and_specs.md` L23–24 |
| 3 | **IBKR integration spec + owner.** Who owns the IBKR connection, and what is the technical spec? `spec_15July.md` L25 names it; no technical doc exists anywhere | 2026-07-21 | mail msg:19f873418327f002 "IBKR API integration — plan and parallel paper/live setup"; follow-up msg:19fcf13d1c485f0d, msg:19fdd7b43588a0da; call:2026-10-16 T165–T167 | ASKED — plan + paper/live setup discussed on mail, spec still not written. 16 Oct call adds a deadline: real money live by end of Oct 2026 | — |
| 4 | **SLEEVES table.** Is the v5 `SLEEVES` table the production sleeve/slot source, or illustrative only? v5 L918–920 conflicts with D1 L15 and the legacy `portfolio_sizer_v2_18June.md` L268–278 | 2026-07-20 (drafted) | doc `OPEN_QUESTIONS_FOR_ROHIT.md` Ask 4 | NOT_ASKED — blocks `/portfolio/sizing` moving off the interim cluster-% split | — |
| 5 | **`same_asset_siblings` scope.** Confirm v5 L601 supersedes D4 L21 (all rows, not negative-R:R only); which `relationship` values are required; `[]` or omit when there are none; include recent closed signals or live-only; does `multi_sig[]` stay separate? | 2026-07-20 (drafted) | doc `OPEN_QUESTIONS_FOR_ROHIT.md` Ask 5 | NOT_ASKED — we shipped the v5 reading (see decisions ledger row 3); the question is whether to keep it | — |
| 6 | **Portfolio chats are missing from this hub.** Only 1 Claude Code chat classifies here against 19 mail threads — the portfolio backend was built in the Cursor era, before session indexing. The work is in `docs/cursor_chat_archive/`, not in `docs/memory/index.jsonl` | — | internal | NOT_ASKED — this is ours to fix, not Rohit's | — |

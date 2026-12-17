# Portfolio page — asset map

**Last verified:** 2026-09-03

Where every spec, module, config, store and test for the Portfolio page lives,
and which of them is still true.

Feature hub: [`docs/instruction_docs/portfolio_page/_HUB.md`](../../instruction_docs/portfolio_page/_HUB.md)

---

## 0. Read order (do not wander — start here)

1. [`docs/instruction_docs/portfolio_page/PORTFOLIO_PAGE_AIM_AND_STATUS.md`](../../instruction_docs/portfolio_page/PORTFOLIO_PAGE_AIM_AND_STATUS.md)
   — what the page is for and, in §8, exactly what is implemented / unblocked /
   blocked. Start here even if you only want one endpoint.
2. [`docs/instruction_docs/portfolio_page/OPEN_QUESTIONS_FOR_ROHIT.md`](../../instruction_docs/portfolio_page/OPEN_QUESTIONS_FOR_ROHIT.md)
   — the five blocking product decisions. Nothing below the sizer can be
   finished while Asks 1 and 4 are open.
3. [`docs/instruction_docs/portfolio_page/portfolio_implementation_log.md`](../../instruction_docs/portfolio_page/portfolio_implementation_log.md)
   — what was built, and the architecture decisions locked while building it.
4. [`docs/instruction_docs/portfolio_page/14July_axioms_and_specs.md`](../../instruction_docs/portfolio_page/14July_axioms_and_specs.md)
   — Axioms 0–6. Axiom 2 (hold original weight to exit) governs every NAV number.

**Conflict rule:** `docs/instruction_docs/portfolio_page/14July_axioms_and_specs.md`
(axioms) > `docs/instruction_docs/portfolio_page/15July_imp_spec_additions.md`
(D1–D7 tasks) > `docs/instruction_docs/portfolio_page/MindWealth_Portfolio_Unified_v5.html`
(authoritative UI mock) > `docs/instruction_docs/portfolio_page/spec_15July.md` >
`docs/instruction_docs/portfolio_page/portfolio_sizer_v2_18June.md` (legacy).
Where research and the UI mock disagree on a **number**, neither wins — it is an
open Ask, and the code records the conflict rather than picking a side.

---

## 1. Spec sources (what was asked, and by whom)

| File | Author / origin | What it fixes |
|---|---|---|
| `docs/instruction_docs/portfolio_page/14July_axioms_and_specs.md` | Rohit | Axioms 0–6, incl. the no-rebalancing rule |
| `docs/instruction_docs/portfolio_page/15July_imp_spec_additions.md` | Rohit | D1–D7 backend tasks |
| `docs/instruction_docs/portfolio_page/15July_imp_spec_additions.md`, `docs/instruction_docs/portfolio_page/spec_15July.md` | Rohit / Parth | Unified Portfolio UI brief |
| `docs/instruction_docs/portfolio_page/MindWealth_Portfolio_Unified_v5.html` | Parth | **Authoritative** UI mock (v5) |
| `docs/instruction_docs/portfolio_page/mindwealth_portfolio_v4.html` | Parth | Superseded v4 mock — kept for the $100M lineage only |
| `docs/instruction_docs/portfolio_page/Ahil_portfolio_page_docs.md`, `docs/instruction_docs/portfolio_page/Ahil_portfolio_page_docs_2.md` | Ahil | Layer-1 research + NAV engine |
| `docs/instruction_docs/portfolio_page/Parth_Portfolio_Spec_v1.docx.pdf` | Parth | Frontend spec v1 |
| `docs/instruction_docs/portfolio_page/portfolio_sizer_v2_18June.md` | — | June cluster-budget sizer — **legacy**, but still the engine running by default |
| `docs/instruction_docs/portfolio_page/ikbr_details.md` | — | IBKR Gateway plan. The only IBKR technical note that exists |
| `docs/instruction_docs/portfolio_page/21July_review_specs.md`, `docs/instruction_docs/portfolio_page/23July_reply_to_ahil_7_items.md` | Rohit / us | July review round |

---

## 2. Status docs (with a trust column)

| Doc | Covers | Trust |
|---|---|---|
| `docs/instruction_docs/portfolio_page/PORTFOLIO_PAGE_AIM_AND_STATUS.md` | §8.1 implemented · §8.2 unblocked-not-ingested · §8.3 unblocked-unimplemented · §8.4 blocked | **Dated 2026-07-22.** Still the best single status, but it predates six weeks of work — check the job status before quoting a percentage |
| `docs/instruction_docs/portfolio_page/portfolio_implementation_log.md` | Build log + locked architecture decisions | Current |
| `docs/instruction_docs/portfolio_page/OPEN_QUESTIONS_FOR_ROHIT.md` | The five Asks | Current; Asks 1 and 2 partially answered by Ahil's research, **not** by Rohit |
| `docs/instruction_docs/portfolio_page/PORTFOLIO_DATA_ISSUES.md` | Known data defects | Check date before trusting |
| `docs/instruction_docs/portfolio_page/PORTFOLIO_API_HANDOFF_01.md`, `docs/instruction_docs/portfolio_page/PORTFOLIO_API_HANDOFF_02.md` | The API contract handed to Parth | Current |

---

## 3. Endpoint map — what is live today

| Endpoint | State | Note |
|---|---|---|
| `GET /portfolio/holdings` | Live | MODEL + `book=enhanced` only; score, rank, size, siblings, `multi_sig`, `rr_dynamic` |
| `GET /portfolio/nav` | Live (interim) | Monthly series + vol/beta/benchmark; all four MODEL books return 200, but attribution is a **proxy** |
| `GET /portfolio/sizer`, `GET /portfolio/sizing` | Live | Ceiling, sleeves, scenarios, P&L rows — on the **interim cluster-% engine**, not D1 slots |
| `GET /portfolio/risk` | Live | Correlation matrix, breaches, `conviction_summary` |
| `POST /portfolio/risk/analyze` | Live | Compare user holdings to model |
| `GET /portfolio/risk/search` | Live | Ticker autocomplete |
| `GET /signals/entries`, `GET /signals/exits` | Live | Exits serve `signal` / `rr` types; **`eviction` not wired** |
| `GET /signals/reports/portfolio-risk/latest` | Live | Conflict cards + `implied_natural_exit_date` |
| Four-book on holdings / sizing | **422** except `enhanced` | Waits on D1 + nav_engine |

---

## 4. Production code

| Module | Role |
|---|---|
| `api/routers/portfolio.py` | Route surface, incl. the `/portfolio/sizing` alias for `/sizer` |
| `api/services/portfolio_service.py` | `PORTFOLIO_NOTIONAL`, cluster sizing, `_bq_tier`, breach dollars |
| `api/services/portfolio_pipeline_service.py` | Entries, exits, holdings merge, siblings / `multi_sig` |
| `api/services/portfolio_book.py` | `book_id` / `book` validation and the 422s |
| `api/services/sizing_engine.py` | `compute_d1_sizing()` — the real NAV/N slot model, **behind `SIZING_ENGINE_VERSION=d1_slots`, not default** |
| `api/services/policy_service.py` | Policy config surface |
| `src/portfolio_nav/four_book_engine.py` | Four-book construction |
| `src/portfolio_nav/ahil_nav_engine.py`, `src/portfolio_nav/ahil_nav_engine_core.py` | Ahil's NAV engine — **still rebalances to 1/N on entry** (see traps) |
| `src/portfolio_nav/eviction_engine.py` | 1C eviction rules — validated in the consolidated report, not yet served as `exit_type=eviction` |
| `src/portfolio_nav/attribution.py`, `src/portfolio_nav/stats.py` | Attribution and vol/beta/best-worst-month |
| `src/portfolio_nav/book_snapshot_store.py` | Daily book snapshots |
| `src/portfolio_nav/portfolio_sharpe_analysis.py` | Sharpe, short rebate accrual (one of the four allowed IRX uses) |
| `src/portfolio_nav/workbook_provider.py`, `src/portfolio_nav/engine_provider.py` | Ahil workbook ingest and engine selection |
| `src/portfolio_nav/combos.py`, `src/portfolio_nav/service.py`, `src/portfolio_nav/types.py` | Supporting |

---

## 5. Scripts, config, data

| Path | What |
|---|---|
| `scripts/run_portfolio_book_snapshot_daily.py` | Daily MODEL book snapshot |
| `scripts/run_personal_book_snapshot_daily.py` | Daily PERSONAL book snapshot |
| `config/portfolio_nav.yaml` | NAV engine config |
| `config/portfolio_policy.yaml` | Policy / book rules |
| `config/manual_sizing_overrides.json` | Manual sizing overrides |
| `config/personal_holdings.json` | PERSONAL book holdings — no save/load API, this file **is** the interface |
| `config/ticker_aliases.json` | Ticker/alias map |
| `docs/instruction_docs/portfolio_page/ahil_analysis/MindWealth_Ahil_NAV_FILLED_GATED_FIXED_DAILYDD.xlsx` | Ahil's filled NAV workbook — opens at **$10,000,000** |
| `docs/instruction_docs/portfolio_page/ahil_analysis/MindWealth_Ahil_NAV_FILLED_VersionA_GATED_FIXED_DAILYDD.xlsx` | Version A of the same |
| `docs/instruction_docs/portfolio_page/ahil_analysis/MindWealth_Consolidated_Report.pdf` | The axiom/eviction consolidated report |

---

## 6. Tests

| File | Covers |
|---|---|
| `tests/test_api_portfolio.py` | API contract, cluster-budget cap (`deployed_usd <= budget_usd`), NaN-BQ base size |
| `tests/test_portfolio_backend_engines.py` | Sizing / eviction / four-book engines |
| `tests/test_portfolio_nav.py` | NAV ingest and series |

```bash
.venv/bin/python -m pytest tests/test_api_portfolio.py tests/test_portfolio_backend_engines.py tests/test_portfolio_nav.py -q
```

---

## 7. Traps

- **Two sizing engines exist and the wrong one is default.** The real D1 NAV/N
  slot model lives in `api/services/sizing_engine.py` (`compute_d1_sizing`) but
  only runs under `SIZING_ENGINE_VERSION=d1_slots`. Everything you see live comes
  from the legacy cluster-% engine. A claim about slot dollars that was measured
  on the default path is measuring the legacy engine.
- **$10M vs $100M is unresolved, not a bug.** `PORTFOLIO_NOTIONAL = 100_000_000`
  in `api/services/portfolio_service.py`; Ahil's workbooks and the v5 charts both
  open at $10M. Do not "fix" either side — it is Ask 1.
- **Axiom 2 and Ahil's engine disagree.** The axioms say hold original weight to
  exit; `src/portfolio_nav/ahil_nav_engine.py` still rebalances to 1/N on each
  entry and redistributes a closed position across survivors. Any NAV comparison
  between the API and Ahil's numbers has to name which construction it used.
- **"Cluster weight >100%" is answered, and keeps coming back.** The 351% / 270% /
  196.8% figures were fixed on 2026-07-18 — a cluster's fixed `budget_usd` is
  split proportionally, so duplicate-ticker rows share one pool. The structural
  fix (true sleeve weights summing to NAV) is still not the default.
- **`NOT_APPLICABLE` is not `BLOCKED`.** ETFs, indexes and FX get
  `verdict=NOT_APPLICABLE` with `bq_raw=NaN` because the conviction engine is
  single-stock only. They must size at 100% of the cluster slot share, never $0.
- **Only 1 Claude Code chat classifies to this feature.** The portfolio backend
  was built in the Cursor era; the working history is in the Cursor chat archive,
  which is gitignored and **not present in this checkout** — not in
  `docs/memory/index.jsonl`.

---

## 8. Blocked, and by whom

| Blocked | Unblocked by |
|---|---|
| D1 slot sizing, sleeve "slots FULL" line, true-weight D7 breaches | Rohit — Asks 1 and 4 |
| `same_asset_siblings` final rule | Rohit — Ask 5 (we shipped the all-rows reading meanwhile) |
| BROKERAGE book | Rohit — IBKR account provision + Gateway on AWS (`docs/instruction_docs/portfolio_page/ikbr_details.md`) |
| PERSONAL book persistence | Product spec for a save/load API |
| Daily NAV chart (full line) | Ahil delivered **monthly** closes, not daily points — needs ingest extension or the P3 replay harness |
| Four-book production numbers | Real SSI ceiling + conviction tiers wired, plus sign-off on proxy vs live |
| Live composite-score parity | The score API returned **401** in Ahil's run |

---

## 9. Coordinates outside the repo

| What | Where |
|---|---|
| Mail — NAV workbook / N=60 vs 120 | thread `19f5a7ea0c434cfd` |
| Mail — IBKR plan and paper/live setup | threads `19f873418327f002`, `19fcf13d1c485f0d`, `19fdd7b43588a0da` |
| Mail — portfolio finalisation, four-book attribution | thread `19f659d0e9202556` |
| Frontend repo | `MindwealthUI_Vue` (github.com/D-ParthChauhan/MindwealthUI_Vue) — outside this workspace |
| Job status | `docs/mindwealth_ui_job_status.md` — 18 entries |
| Prod queue | `docs/dev_to_prod_migration_todos.md` — nothing pending for this feature today |

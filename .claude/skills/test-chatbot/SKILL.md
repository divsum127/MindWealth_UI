---
name: test-chatbot
description: >-
  Run the MindWealth chatbot regression battery on demand against the dev API
  (:8507): Rohit's real questions, multi-turn disputes ("you got confused", "are
  you sure", "check again"), multi-ticker, unknown ticker, India/NZ symbols, deep
  dive, SSI, macro, conviction, claude report, outstanding count. Checks every
  answer for false confessions, wrong as-of dates, prices not in the data, wrong
  counts and SSI/macro values that differ from the website. Costs LLM tokens
  (~$3 for all 23 cases), so it never runs on a schedule. Use when the user
  invokes /test-chatbot, says "test the chatbot", "run the chatbot battery",
  "check the chatbot before I send/merge", "did the chatbot break", or after any
  chatbot / data-layer fix.
---

# Test chatbot

Drives the real dev chatbot through `tests/regression/live/` (cases in
`tests/regression/live/cases.py`, checks in `test_chatbot_battery.py`,
helpers in `tests/regression/_support.py`). The free tiers (fast, golden) run
in the pre-commit hook and nightly; this skill is the only thing that spends
tokens.

## Arguments

| User says | Run |
|---|---|
| nothing / "core" | core suite: 23 cases (32 messages, ~14 min, ~830K Claude tokens ≈ $3) |
| "conversation" / "routing" / "context" / "multi-turn" | conversation suite: 21 cases, 40 messages (routing to CONVERSATIONAL / INTERNAL / HYBRID / WEB_RAG, web search used or not, context kept across turns, pronoun follow-ups, agreement not treated as a dispute, off-topic, session summary), ≈ $4 |
| "everything" | both suites (`REGRESSION_SUITE=all`), ≈ $7 |
| case ids, e.g. `ssi_today rohit_msft_meta_dispute` | only those cases |
| a topic: "disputes", "ssi", "macro", "conviction", "tickers", "india/nz" | the matching ids from the table below |
| "regrade" / "re-check last run" | grade the saved run again, no LLM calls ($0) |
| "quick" | the 5 highest-value cases: `rohit_msft_meta_dispute,dispute_are_you_sure,ssi_today,inventory_count,unknown_ticker` (~$0.6) |

Suite is chosen with `REGRESSION_SUITE=core|conversation|all` (default core); case ids work across suites with `REGRESSION_SUITE=all REGRESSION_CASES=<ids>`. Conversation case ids are in `tests/regression/live/cases_conversation.py`; each turn there declares its expected route, web use, required mentions and forbidden mentions.

Core case ids: `rohit_msft_meta_dispute`, `dispute_are_you_sure`, `dispute_check_again`, `thanks_after_data`, `long_session` (disputes / multi-turn); `tsla_mtm`, `googl_amzn`, `hold_reduce_meta`, `hold_reduce_msft`, `amd_levels`, `sftby_open`, `deep_dive` (tickers); `india_symbol`, `nz_symbol`; `unknown_ticker`; `conviction_nvda`, `conviction_sftby`; `macro_regime`, `macro_vxts_week_low`, `macro_cape_on_date`, `macro_vxts_now_vs_close` (macro history); `ssi_today`; `new_buys`, `exits_week`, `inventory_count`; `claude_report`.

## Procedure

1. **Say the cost first** (one line: cases, messages, rough $) and go ahead
   unless the user asked to confirm. Never point it at prod
   (`REGRESSION_API_BASE` must stay the dev API; live chats write history files).
2. **Preflight (free):** dev API up (`systemctl is-active mindwealth-api-dev`)
   and the free tiers green:
   `bash scripts/regression_check.sh fast` and `bash scripts/regression_check.sh golden`.
   If the dev API was just changed, restart it first
   (`sudo systemctl restart mindwealth-api-dev`) so the test hits the new code.
3. **Run** in the background (it takes minutes), from the repo root:
   - core suite: `bash scripts/regression_check.sh live`
   - conversation suite:
     `API_PORT=8507 REGRESSION_LIVE=1 REGRESSION_SUITE=conversation .venv/bin/python -m pytest tests/regression/live -q -p no:warnings`
   - some cases:
     `API_PORT=8507 REGRESSION_LIVE=1 REGRESSION_CASES=<id,id> .venv/bin/python -m pytest tests/regression/live -q -p no:warnings`
   - regrade only:
     `API_PORT=8507 REGRESSION_LIVE=1 REGRESSION_REUSE=1 .venv/bin/python -m pytest tests/regression/live -q -p no:warnings`
   Sessions are spread over `REGRESSION_CHAT_USERS` (two dev test users) to stay
   under the 3/min, 30/hour per-user chat limit; 429s are retried. Results are
   saved after every case to `tests/regression/.last_live.json` (gitignored).
4. **Report** in chat, short:
   - a table: case, PASS/FAIL, the failing check in plain words;
   - totals: passed/failed, messages, wall time, Claude tokens and $ from
     `.last_live.json` (`tokens_used.total`; $3/M prompt, $15/M completion);
   - for each FAIL, quote the answer line that failed (read it from
     `.last_live.json`) and say whether it is our bug, a data issue, or the
     check being too strict. Do not fix in this skill unless the user asks.
5. Answers vary run to run: a single PASS on a case that failed before is not
   proof. Re-run that case twice before calling it fixed.
6. If a new bug class is found, add a case to `live/cases.py` (and a fast-tier
   test in `tests/regression/fast/` when the logic can be tested without the LLM).

## What each answer is checked for

- no false confession ("I fabricated…"), "Specified date duration", "Could not
  determine required columns", "Signal Strength Indicator", 2025-01-22
- every "Data as of" date is a trading day
- disputes are answered after a re-fetch (route INTERNAL/HYBRID), never from history only
- every `$` figure is in the symbol's entry/exit/OHLC rows (or today-price differences), ≤10% unmatched
- outstanding count = the report's No Exit Yet count (total, long, short)
- SSI level and dominant combo = the dev API values
- unknown ticker answer quotes no prices; SFTBY never a ranked BUY; claude report answer reads the report
- conversation suite, per turn: final route in the allowed set, `web_search_used` as expected, required symbols/terms present (context kept), wrong symbols absent, no prices where none belong, an agreement ("that's right") not re-routed as a dispute, follow-up counts equal the report

## Don'ts

- No schedule / cron for this skill (user, 24 Nov 2026: do not spend ~$3 every day).
- No runs against prod. No edits to `config/rate_limits.yaml` to speed it up.
- Logging: a run is a check, not a task; log to the job status only when it led to a fix.

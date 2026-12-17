# Regression suite

Built 24 Nov 2026 after Rohit's MSFT/META chat ([W53]): every earlier chatbot fix
was tested with one single-turn question, so a basic follow-up ("you got
confused") broke and nobody saw it. These checks run before every commit,
release and deploy.

| Tier | Command | What | Needs | Time | LLM tokens |
|---|---|---|---|---|---|
| fast | `scripts/regression_check.sh fast` | Multi-turn guards with a mocked router/LLM (disputes re-fetch, provenance, long sessions, forbidden-text and price-grounding detectors) + the chatbot unit suites | nothing (no network) | ~20 s | 0 |
| golden | `scripts/regression_check.sh golden` | Outstanding report on a trading day and matching raw OHLC (10-row spot check), API counts = report file, chatbot inventory = report, chatbot as-of is a trading day, no `exit_fired` rows served as open (US, India, NZ symbols), SSI inputs all live and fresh, one SSI multiplier across endpoints, no "Not provided" text, macro percentiles 0-100 with units, Runic run after the 16:00 ET close, SFTBY not a BUY | dev API on :8507 + trade_store | ~10 s | 0 |
| live | `scripts/regression_check.sh live` | 23 chat sessions / 32 messages through the real chatbot: Rohit's exact 3-turn MSFT/META dispute, "are you sure", "check again", a 5-turn session, multi-ticker, unknown ticker, India, NZ, deep dive, SSI, macro, conviction, claude report, inventory count | dev API + LLM keys | see last run | see `.last_live.json` |
| free | `scripts/regression_check.sh free` | fast + whole unit suite + golden (what the nightly cron runs) | dev API + trade_store | ~8 min | 0 |
| full | `scripts/regression_check.sh full` | free + live | all of the above | ~25 min | as live (~$3) |

The live tier runs only on demand: the `test-chatbot` skill (`/test-chatbot`, any subset of cases, or a free re-grade of the last run) or a release. Never schedule it.

Live checks on every answer: no false confession / "date duration" / "Could not
determine required columns" / "Signal Strength Indicator" / 2025-01-22 text;
every "Data as of" date is a trading day; per case: dispute turns are re-routed
to INTERNAL (`rerouted_from: CONVERSATIONAL`), every `$` figure exists in the
symbol's rows (entry, exit, OHLC; at most 10% derived figures allowed), counts
equal the Outstanding report, SSI level and dominant combo equal the API.

## When it runs

- **Every commit** that stages Python under `chatbot/ api/ prompts/ src/ tests/`:
  `.githooks/pre-commit` runs the fast tier. Enable once per clone:
  `git config core.hooksPath .githooks`.
  Emergency skip: `SKIP_REGRESSION=1 git commit ...` or `git commit --no-verify`
  (say why in the commit message).
- **Every release / deploy / merge to chatbot-prod**: `scripts/regression_check.sh full`
  must pass (or each failure is written up as a known issue in the job status).
- **Nightly**: `scripts/regression_nightly.sh` (free tiers, $0) after the trade-data sync, emails
  `REGRESSION_EMAIL_RECIPIENTS` on failure (never the client list).
- **On demand**: `/test-chatbot` for the live chatbot battery.

## Notes

- The live tier spreads sessions over `REGRESSION_CHAT_USERS` (default the two
  dev test users) because the user chat limit is 3/min and 30/hour.
- Live sessions are written to the dev chat history like any chat; never point
  `REGRESSION_API_BASE` at prod (it would write into the prod tree).
- A golden failure can be real data, not code: read the message before skipping.
- Add a case to `live/cases.py` (and a fast-tier test when the logic allows)
  with every chatbot bug fix.

#!/usr/bin/env bash
# MindWealth regression check. See tests/regression/README.md.
#
#   scripts/regression_check.sh fast     # deterministic, no network/LLM (pre-commit hook, < 1 min)
#   scripts/regression_check.sh golden   # + local data and dev API checks, no LLM (seconds)
#   scripts/regression_check.sh live     # chatbot battery on the dev API (LLM; ~15-25 min, tokens)
#   scripts/regression_check.sh free     # fast + unit suite + golden, no LLM ($0; nightly cron)
#   scripts/regression_check.sh full     # free + live (releases, deploys; ~$3 of LLM calls)
# The live tier is on demand only: /test-chatbot skill or `live`.
#
# Env: REGRESSION_API_BASE (default http://127.0.0.1:8507), REGRESSION_CHAT_USERS.
# Exit code is non-zero when any selected tier fails.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
PY=".venv/bin/python"
[ -x "$PY" ] || PY="python3"
TIER="${1:-fast}"
# Chatbot API clients default to :8506 (prod) without API_PORT; tests must read dev.
export API_PORT="${API_PORT:-8507}"
FAIL=0
declare -a SUMMARY

FAST_TESTS=(
  tests/regression/fast
  tests/test_prior_turn_guard.py
  tests/test_chatbot_signal_inventory.py
  tests/test_exited_entry_rows.py
  tests/test_closed_trade_presentation.py
  tests/test_smart_data_fetcher_dates.py
  tests/test_deep_dive_completeness.py
  tests/test_prompts.py
  tests/test_api_chatbot.py
  tests/test_chatbot_macro_regime_context.py
  tests/test_conviction_context_labels.py
  tests/test_llm_router_guardrails.py
  tests/test_live_price_check.py
)

run_tier() {  # run_tier <name> <pytest args...>
  local name="$1"; shift
  local t0=$(date +%s)
  "$PY" -m pytest -q -p no:warnings -p no:cacheprovider "$@" > "/tmp/mw_regression_${name}.log" 2>&1
  local rc=$?
  local secs=$(( $(date +%s) - t0 ))
  local line
  line=$(grep -E "passed|failed|error" "/tmp/mw_regression_${name}.log" | tail -1)
  SUMMARY+=("$(printf '%-7s %-5s %4ss  %s' "$name" "$([ $rc -eq 0 ] && echo PASS || echo FAIL)" "$secs" "$line")")
  if [ $rc -ne 0 ]; then
    FAIL=1
    grep -E "^(FAILED|ERROR)" "/tmp/mw_regression_${name}.log" | sed 's/^/    /' | head -30
  fi
}

case "$TIER" in
  fast)   run_tier fast "${FAST_TESTS[@]}" ;;
  golden) run_tier golden tests/regression/golden ;;
  live)   REGRESSION_LIVE=1 run_tier live tests/regression/live ;;
  free)
    run_tier fast "${FAST_TESTS[@]}"
    run_tier unit tests --ignore=tests/fixtures --ignore=tests/regression \
      --deselect tests/test_dominant_reason.py::TestDominantReasonDbIntegration::test_live_f_e_reason_contract
    run_tier golden tests/regression/golden
    ;;
  full)
    run_tier fast "${FAST_TESTS[@]}"
    run_tier unit tests --ignore=tests/fixtures --ignore=tests/regression \
      --deselect tests/test_dominant_reason.py::TestDominantReasonDbIntegration::test_live_f_e_reason_contract
    run_tier golden tests/regression/golden
    REGRESSION_LIVE=1 run_tier live tests/regression/live
    ;;
  *) echo "usage: $0 fast|golden|free|live|full"; exit 2 ;;
esac

echo "== MindWealth regression ($TIER) $(date -u '+%F %T UTC')"
printf '%s\n' "${SUMMARY[@]}"
if [ -f tests/regression/.last_live.json ] && [[ "$TIER" == live || "$TIER" == full ]]; then
  "$PY" -c "import json;d=json.load(open('tests/regression/.last_live.json'));print(f\"live: {d['messages']} messages, {d['wall_secs']}s wall, {d['answer_tokens_reported']} answer tokens reported\")"
fi
exit $FAIL

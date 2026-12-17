#!/usr/bin/env bash
# Nightly regression against dev, after the trade-data sync (see emailscript.sh).
# Runs the free tiers only (fast + unit + golden, no LLM calls, $0). The live
# chatbot battery (~$3 a run) is on demand: /test-chatbot skill.
# Proposed cron (UTC, after the 22:00 core run + sync finish):
#   30 4 * * 2-6 cd /home/ubuntu/uiv2/git/MindWealth_UI && bash scripts/regression_nightly.sh >> logs/regression_nightly.log 2>&1
# Emails the summary on failure to REGRESSION_EMAIL_RECIPIENTS (comma list, set in .env).
# Never falls back to the macro report recipients (they include the client).
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
mkdir -p logs
OUT="logs/regression_$(date -u +%F).txt"
bash scripts/regression_check.sh "${1:-free}" > "$OUT" 2>&1
RC=$?
cat "$OUT"
if [ $RC -ne 0 ]; then
  .venv/bin/python - "$OUT" <<'PY'
import os, sys
from email.message import EmailMessage
from pathlib import Path
env = {}
if Path(".env").is_file():
    for line in Path(".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1); env[k.strip()] = v.strip().strip('"').strip("'")
to = [x.strip() for x in (os.environ.get("REGRESSION_EMAIL_RECIPIENTS") or env.get("REGRESSION_EMAIL_RECIPIENTS", "")).split(",") if x.strip()]
if not to:
    print("regression_nightly: FAIL, no REGRESSION_EMAIL_RECIPIENTS set, not emailing"); sys.exit(0)
sys.path.insert(0, ".")
from src.macro_intelligence.output.email_delivery import _connect, load_email_settings
# Same SMTP sender as the macro email (env or sender file); recipients forced to
# REGRESSION_EMAIL_RECIPIENTS so the macro recipient list is never read.
settings = load_email_settings({**env, **os.environ, "MACRO_EMAIL_RECIPIENTS": ",".join(to)})
msg = EmailMessage()
msg["Subject"] = "MindWealth dev regression FAILED"
msg["From"] = settings.sender
msg["To"] = ", ".join(to)
msg.set_content(Path(sys.argv[1]).read_text()[-20000:])
server, _mode = _connect(settings)
try:
    server.send_message(msg, to_addrs=to)
finally:
    server.quit()
print("regression_nightly: failure email sent to", to)
PY
fi
exit $RC

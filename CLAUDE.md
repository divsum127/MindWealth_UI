# MindWealth_UI Repository Rules

Imported from Cursor rules (`.cursor/rules/*.mdc`, both `alwaysApply: true`). This file is always loaded — treat everything below as standing instructions for every session in this repo.

## End-of-response: your next steps

Every response ends with a concise block headed `**Your next steps**`. It goes after the main answer and after any `### Note for Divyanshu (not part of the reply)` block. It is never part of a sendable reply text.

- List only what Divyanshu must do for that task: actions (send, approve, restart, commit, paste), questions he still has to answer, and ongoing follow-ups.
- Short bullets, kept tight. No recap of work Claude did.
- If nothing is pending from him, write `Nothing pending from you.`

## Repository Scope

Unless the user explicitly provides another path or requests a broader search, work only within these directories.

### Editable (search, inspect, modify)

1. **MindWealth Core Repository** — `/home/ubuntu/MindWealth`
   * Trading strategies, signal generation, C++ codebase, Dash UI

2. **MindWealth UI dev/git clone** — `/home/ubuntu/uiv2/git/MindWealth_UI`
   * Chatbot, Streamlit UI, user-facing features, API source
   * **All code changes go here** (branch `chatbot-dev` → merge `chatbot-prod` → deploy)

### Read-only (inspect only — NEVER edit)

3. **Production deploy clone** — `/home/ubuntu/uiv2/prod/` and everything under it (including `/home/ubuntu/uiv2/prod/MindWealth_UI`)

   * **Out of scope for create / modify / delete / commit / push**
   * May read for debugging, health checks, logs, deploy verification
   * See **Production clone — do not edit** below

Do not search outside these directories unless the user explicitly provides another path or requests a broader search.

## Outbound reply and email relevance check

This rule applies whenever drafting a reply, email, WhatsApp message, Slack
message, or other outbound communication, whether or not the `human-reply`
skill was explicitly invoked.

Before drafting, check every sentence, aside, link, image caption, and topic in
the source message. If anything is unrelated to the codebase/current task,
ambiguous, apparently accidental, or otherwise worth Divyanshu noticing:

1. Do not silently ignore it.
2. Do not force it into the technical answer or pretend it belongs to the task.
3. Keep the sendable reply focused on the actual request.
4. At the very bottom, after the sendable draft, add a new paragraph under the
   exact heading `### Note for Divyanshu (not part of the reply)`.
5. State what was unrelated or unclear, why it was excluded, and whether
   Divyanshu may want to acknowledge it separately, ask for clarification, or
   leave it out.

The bottom note is private guidance and is not part of the copy-paste reply.
Omit it only when there is genuinely nothing unrelated, ambiguous, or noteworthy
to flag. Example: a Tesla FSD observation inside an SSI code discussion must be
called out in the private note as unrelated to the SSI/code task rather than
being casually absorbed into the technical reply.

---

## Production clone — do not edit

**Protected path prefix:** `/home/ubuntu/uiv2/prod/`

This is the **live production deploy clone** (branch `chatbot-prod`). It is **pull-only**. Never treat it as a development workspace.

**Correct workflow:** edit `/home/ubuntu/uiv2/git/MindWealth_UI` on `chatbot-dev` → push → merge to `chatbot-prod` → deploy with pull/restart in prod clone only.

### Path guard (check before every edit)

Before any write, patch, delete, shell command, or git mutation, verify the target path:

* If it starts with `/home/ubuntu/uiv2/prod/` → **STOP. Do not proceed.**
* Redirect to `/home/ubuntu/uiv2/git/MindWealth_UI` and warn the user (see below).

This applies even when the user's open file, terminal cwd, or request points at prod.

### Forbidden in prod clone

Never **create, modify, or delete** anything under `/home/ubuntu/uiv2/prod/`:

* Source code (`.py`, `.ts`, `.vue`, `.sh`, configs tracked in git)
* `git commit`, `git push`, branch edits, or hand-edits to tracked files
* Agent-driven edits to runtime data (`.env`, `secrets.toml`, `trade_store/`, `conviction_store/`, etc.)

### Allowed in prod clone (deploy / read-only only)

* `git fetch` / `git pull origin chatbot-prod`
* `bash scripts/prod-pull-and-restart.sh`
* `.venv/bin/pip install -r requirements.txt` (deploy step only)
* `sudo systemctl restart mindwealth-api.service` (deploy step only)
* **Read-only** inspection: health checks, logs, `git status`, reading files

### Mandatory warning — accidental prod edit

**If you are about to (or nearly) touch `/home/ubuntu/uiv2/prod/` by mistake:**

1. **STOP.** Do not apply the edit or command.
2. **Warn the user explicitly** in the response, using wording like:

   > **Production path blocked:** I was about to change `/home/ubuntu/uiv2/prod/MindWealth_UI/...` but that tree is read-only (live prod). I will make this change in `/home/ubuntu/uiv2/git/MindWealth_UI` instead.

3. Continue work only in the **git clone** on `chatbot-dev`.

### Mandatory warning — user asks to edit prod

**If the user explicitly asks to edit, commit, or push in `/home/ubuntu/uiv2/prod/`:**

1. **Warn first — do not edit yet.** Explain prod is deploy-only and name the correct flow (git clone → `chatbot-dev` → merge `chatbot-prod` → `prod-pull-and-restart.sh`).
2. For normal requests ("fix this bug", "add this feature", "update this file"), **always** use the git clone even if the user names prod.
3. Edit prod **only** if the user clearly confirms an **emergency server exception** after reading the warning (e.g. break-glass hotfix). Prefer still patching git clone + deploy when possible.

Deploy workflow reference: [.claude/skills/prod-pull-and-details/SKILL.md](.claude/skills/prod-pull-and-details/SKILL.md)

---

## API documentation (canonical path)

**When the user says "update API docs", "API documentation", "api docs", or similar — always use:**

`/home/ubuntu/uiv2/git/MindWealth_UI/docs/mindwealth-api-docs/`

| What | Path |
|------|------|
| Main index | `docs/mindwealth-api-docs/README.md` |
| Changelog | `docs/mindwealth-api-docs/changelog.md` |
| Service pages | `docs/mindwealth-api-docs/services/<service>/` |
| OpenAPI snapshot | `docs/mindwealth-api-docs/openapi/mindwealth-v1.json` |
| Export script | `scripts/export_openapi.py` → writes directly to the path above |

**Do not** create or edit `docs/api/` — that clone was removed to prevent drift. If the user names `docs/api`, redirect to `docs/mindwealth-api-docs`.

The separate git repo `mindwealth-api-docs` (GitHub `divsum127/mindwealth-api-docs`) mirrors this folder for published docs; commit there when pushing API doc releases.

---

## Job Status Tracking

All tasks, jobs, features, bug fixes, investigations, and implementations are tracked in two files:

### File 1 — Job Status (TODO / DONE)

**Path:** `/home/ubuntu/uiv2/git/MindWealth_UI/docs/mindwealth_ui_job_status.md`

This file has two sections:

- `## TODO` — Tasks that are planned or in-progress.
- `## DONE` — Tasks that have been completed (SUCCESSFUL or UNSUCCESSFUL).

### File 2 — Job Status Details

**Path:** `/home/ubuntu/uiv2/git/MindWealth_UI/docs/mindwealth_ui_repo_job_status_details.md`

This file records minute implementation details for every completed task, including:

- Assumptions made during implementation
- Things left for future (deferred, potential improvements, known gaps)
- Edge cases identified but not handled
- Architecture decisions and trade-offs
- Any caveats the next developer should know

### File 3 — Dev → Prod migration todos

**Path:** `/home/ubuntu/uiv2/git/MindWealth_UI/docs/dev_to_prod_migration_todos.md`

Living checklist for promoting `chatbot-dev` work to `chatbot-prod` / production. Records:

- Git files to merge (new + modified)
- **Dev-only** config that must be **reverted** at prod cutover (e.g. Nuxt pointing at `:8507`)
- Runtime files to **create or copy** on prod (never in git): `.env`, `config/users.json`, secrets
- **systemd** / Nuxt env changes on the host
- Bootstrap scripts, smoke tests, and pending follow-ups

---

### File 4 — Harness memory layer (start here for context)

**Path:** `/home/ubuntu/uiv2/git/MindWealth_UI/docs/memory/`

The single entry point for project context. Read it **before** searching `docs/`
or `docs/instruction_docs/` by hand.

| File | What it answers |
|------|-----------------|
| `docs/memory/MAP.md` | Which Claude Code chat worked which mail thread, with `claude --resume <id>` per row |
| `docs/memory/PROD_QUEUE.md` | Pending dev→prod blocks by age, and which carry a DEV-ONLY revert |
| `docs/memory/features_index.md` | The seven features and their thread/chat/job/pending counts |
| `docs/memory/CONVERSATIONS.md` | Calls, meetings and WhatsApp batches with Rohit — open action items and **where he said what** (date, channel, transcript line). Records in `docs/memory/conversations/`; add one with `/log-conversation` |
| `docs/memory/UNASSIGNED.md` | Everything no feature claimed — harness, ops and admin work. Check here before concluding something was never recorded |
| `docs/memory/asset_map/<feature>.md` | Where every file for a feature is, with a freshness column. Hand-written; `scripts/asset_map_verify.py` keeps the paths honest |
| `docs/instruction_docs/<feature>/_HUB.md` | Per feature: spec sources, mail threads, chats, decisions ledger, open questions |
| `docs/memory/index.jsonl` | The machine index everything above is generated from |

Refresh with `/sync-memory` (or `python3 scripts/memory_sync.py --fetch-mail`).
Stamp a chat↔thread link with `/link-thread`.

**Generated — never hand-edit:** `MAP.md`, `PROD_QUEUE.md`, `features_index.md`, `UNASSIGNED.md`, `CONVERSATIONS.md`,
and everything between the `MEMORY:BEGIN generated` / `MEMORY:END generated`
markers in a hub. Rebuilt on every sync.

**Yours — the sync never touches these:** each hub's **Decisions ledger** and
**Open questions** tables. Open questions is the record of what has been asked
of Rohit and what has not; keep its `status` column honest.

**Never commit** `docs/memory/.mail_cache.json` or `docs/memory/conversations/raw/` — raw unscrubbed mail subjects,
snippets and verbatim call transcripts, gitignored for the same reason as `docs/cursor_chat_archive/`.

A `[PENDING]` migration block becomes `[DONE]` when it is **on prod**, never
merely on committing to `chatbot-dev`.

---

## Mandatory Logging Protocol

After completing any task, whether SUCCESSFUL or UNSUCCESSFUL:

### Step 1 — Update Job Status file

Open `/home/ubuntu/uiv2/git/MindWealth_UI/docs/mindwealth_ui_job_status.md` and:

1. **Check if the task already exists under `## TODO`.**
   - If YES: Move the entry from `## TODO` to `## DONE`, updating its status and adding outcome details.
   - If NO: Add a new entry directly under `## DONE`.

2. Each DONE entry must include:
   - Task description
   - Status: SUCCESSFUL / UNSUCCESSFUL
   - Date (YYYY-MM-DD)
   - Summary of outcome
   - Relevant files changed (if any)

3. Maintain sequential date-based numbering within each section.

### Step 2 — Update Job Status Details file

Open `/home/ubuntu/uiv2/git/MindWealth_UI/docs/mindwealth_ui_repo_job_status_details.md` and add a detail block for the task containing:

- Implementation assumptions
- Things deferred or left for future
- Edge cases not handled
- Key decisions made
- Any caveats

### Step 3 — Update Dev → Prod migration todos

Open `/home/ubuntu/uiv2/git/MindWealth_UI/docs/dev_to_prod_migration_todos.md` and add or update an entry when the change affects production deployment:

1. List **new and modified git files** that must merge `chatbot-dev` → `chatbot-prod`.
2. Mark **dev-only** shortcuts (temporary config) that must be **reverted** on prod — e.g. Nuxt `NUXT_API_BASE_URL` on `:8507`, test flags.
3. List **runtime artifacts** to create/copy on prod (`.env` keys, `config/users.json`, bootstrap scripts) — explicitly **not** committed to git.
4. Note **systemd / Nuxt** host changes (`/etc/systemd/system/`, `npm run build`, restarts).
5. Add **smoke tests** and mark status `[PENDING]` or `[DONE]` with date.

Skip this step only for purely local/docs changes with **zero** prod impact (say so in the job status entry).

---

## Date-Based Numbering

Maintain sequential numbering for entries within each date group.

Example (DONE section):

### 2026-06-06

1. Added new signal generation logic — SUCCESSFUL
2. Fixed Streamlit authentication issue — SUCCESSFUL
3. Investigated portfolio calculation bug — UNSUCCESSFUL

### 2026-06-07

1. Added risk management module — SUCCESSFUL
2. Investigated websocket disconnect issue — UNSUCCESSFUL

Always continue numbering from the latest entry for that date.

---

## Completion Protocol

Before declaring any task complete:

1. Verify implementation or investigation results.
2. Update `mindwealth_ui_job_status.md` — move from TODO to DONE (or add to DONE if not previously in TODO).
3. Update `mindwealth_ui_repo_job_status_details.md` with implementation details.
4. Update `docs/dev_to_prod_migration_todos.md` when the change has prod deployment impact (see Step 3 above).
5. Record status as SUCCESSFUL or UNSUCCESSFUL.
6. Record the current date.
7. Maintain correct numbering for that date.
8. Then provide the final response to the user.

Failure to update job status tracking files is considered an incomplete task. Failure to update `dev_to_prod_migration_todos.md` is incomplete when the change affects prod migration.

---

## Regression check (mandatory before commit / release)

Suite: `tests/regression/` (see its README). One command, four tiers:

| When | Command | Must |
|------|---------|------|
| Every commit touching chatbot/ api/ prompts/ src/ tests/ Python | `scripts/regression_check.sh fast` (the pre-commit hook in `.githooks/` does this) | pass |
| After any chatbot / data-layer change, before saying "fixed on dev" | `scripts/regression_check.sh golden` + the affected live cases via the `test-chatbot` skill | pass |
| Before any release, deploy or chatbot-dev → chatbot-prod merge | `scripts/regression_check.sh full` (includes the live chatbot battery, ~$3) | pass, or each failure logged as a known issue in the job status |
| Nightly after the trade-data sync | `scripts/regression_nightly.sh` (cron 04:30 UTC Tue-Sat): free tiers only, no LLM calls | failures email `REGRESSION_EMAIL_RECIPIENTS` |
| Whenever Divyanshu wants a chatbot check | `/test-chatbot` skill (`.claude/skills/test-chatbot/SKILL.md`) | report pass/fail and the token cost |

- The live chatbot battery costs LLM tokens (~$3 for all cases): run it only on demand (the skill, a release) and never put it on a schedule.

- Emergency skip only: `SKIP_REGRESSION=1 git commit ...` or `git commit --no-verify`, with the reason in the commit message.
- Every chatbot bug fix adds a case to `tests/regression/live/cases.py` (and a fast-tier test when the logic allows).
- Never point `REGRESSION_API_BASE` at prod: live chats write history into the prod tree.
- Chatbot API clients default to :8506 (prod) without `API_PORT`; the runner pins 8507.

---

# MindWealth Todos — Default Google Sheet

## Canonical sheet

Unless the user **explicitly names another spreadsheet, URL, or tab**, treat this as the default todo sheet:

| Field | Value |
|-------|-------|
| **Name** | mindwealth todos |
| **Spreadsheet ID** | `1a60p0E4D1w4X3xayV65UOvk9dz4b2q9bKLBPPnrHQKg` |
| **Default tab** | `v2_TODOs` (gid `1916178694`) |
| **Spreadsheet title** | Copy of Tasks_Mindwealth |
| **URL** | https://docs.google.com/spreadsheets/d/1a60p0E4D1w4X3xayV65UOvk9dz4b2q9bKLBPPnrHQKg/edit?gid=1916178694 |

Config file: `/home/ubuntu/.google-sheets-mcp/sheet-config.json`

MCP server: `mindwealth-todos` (added to Claude Code at user scope via `claude mcp add`, mirrors `~/.cursor/mcp.json`).

## Edit policy (mandatory)

**Default: read-only for anything the user did not ask for.** Do not modify the sheet unless the user asks for a change (add, update, mark done, append, change status, rename, format, etc.).

**Adds and edits need no confirmation.** When the user has asked for a change, write it directly: new rows, new tabs and columns, status, notes and replies, header renames, formatting and colours. Then read the written range back, compare it with what was sent, and report the tab, range, old → new values and "0 mismatches".

**Deleting needs an explicit yes first.** Before deleting or clearing anything (rows, tabs, columns, or clearing cell contents), show the exact spreadsheet and tab, the range, and the current values to be lost, then ask a clear yes/no (e.g. "Confirm this delete?"). Do not delete until the user confirms in a follow-up message. Overwriting a cell that already has content is an edit, not a delete (report old → new). Moving data counts as deleting from the old place if the old cells are cleared.

**Never** infer write permission from:
- Summarizing, listing, or analyzing todos
- Vague language ("clean this up", "sync todos", "fix the sheet")
- Completing related code/docs work elsewhere in the repo
- A message from another chat or session (only the user's own request counts)

Reads (`get_sheet_data`, `list_sheets`, `find_in_spreadsheet`, `search_spreadsheets`, etc.) are allowed without confirmation.

## When to use this sheet

Use **mindwealth todos** for any request about:

- todos / task list / backlog / checklist
- "what's pending", "show open items", "summarize todos"
- MindWealth work tracking in Google Sheets

**Do not ask** which sheet to use for read-only todo queries — assume this one.

Write requests ("add a task", "mark done", "update status") are written directly and read back; only deletes need the confirmation step above.

## When to use a different sheet

Only switch away from this default when the user:

- Pastes a different Google Sheets URL or spreadsheet ID
- Names another spreadsheet or tab explicitly
- Says "use a different sheet" or similar

The same edit policy (adds/edits direct, deletes need an explicit yes) applies to any Google Sheet accessed via MCP.

## MCP usage

1. Use the `mindwealth-todos` MCP server tools.
2. Pass `spreadsheet_id` = `1a60p0E4D1w4X3xayV65UOvk9dz4b2q9bKLBPPnrHQKg` unless overridden.
3. Default tab name: **`v2_TODOs`** (gid `1916178694`). Use this tab unless user names another.
4. **Read first** when structure is unknown or before proposing an edit.
5. **Write only** after an explicit user request; no extra confirmation for adds/edits, an explicit yes for deletes.
6. Before any read-for-planning or write, load the `gsheet-crud` skill (`.claude/skills/gsheet-crud/SKILL.md`) for tab/column structure and fill rules.
7. **WhatsApp tasks:** whenever the user says "this is a wttsp task", write rows for it in the `latest_wttsp_tasks_oct_nov` tab using the `gsheet-crud` skill, then read back and report. One pasted batch becomes one row per distinct task, each with its own `[W#]` id; follow-up or emphasis lines join the task they refer to, and each row keeps its own messages verbatim with timestamps (see the skill's "Split a pasted batch" rule). The trigger does not waive the delete rule in the Edit policy above.

## Auth note

Requires Google Sheets API + Drive API enabled on GCP project `mindwealth-gmail-mcp`, and OAuth token at `~/.google-sheets-mcp/token.json`.

---

# Jira task board

When the user says "jira", "the board" or an issue key like `MW-12`, use the `jira` MCP server (user scope, `https://mcp.atlassian.com/v2/mcp`, OAuth). Set up 2026-12-16; the Google Sheet stays the default todo list until the user says Jira has replaced it.

| Field | Value |
|-------|-------|
| **Site** | `divyanshusuman45.atlassian.net` (Jira Free plan: never start a trial, upgrade or add payment) |
| **Project** | MindWealth, key `MW`, team-managed Kanban |
| **Board** | https://divyanshusuman45.atlassian.net/jira/software/projects/MW/boards/2 |
| **Statuses** | `To Do`, `In Progress`, `Waiting: Rohit`, `Waiting: Ahil`, `Done`, `Done and replied`, `Waiting: Divyanshu`, `Ambiguous assignee todo` |

- **Always load the `jira` skill (`.claude/skills/jira/SKILL.md`) before any update to the Jira board** (creating, moving, editing or importing cards). It says which column a task belongs in.
- `Done and replied` = work finished and the actual answer sent. A reply like "I will get this done" does not count: that card stays in `To Do` or `In Progress`.
- Sheet status mapping: Not started = To Do, Inprogress = In Progress, Pending from Rohit sir = Waiting: Rohit, Pending from Ahil = Waiting: Ahil, Completed = Done.
- Imported tasks keep their sheet id at the start of the summary (`[S4] ...`, `[W12] ...`) and carry three labels: source (`slack`, `whatsapp`, `email`), topic (`macro`, `ssi`, `chatbot`, ...) and `Assigned:<time>`, as set out in the `jira` skill. Search for the id before creating, to avoid duplicates.
- Creates, edits, comments, attachments and status changes the user asked for need no confirmation. Deletes need an explicit yes.
- If the `jira` tools are missing, the session started before the server was added or the login expired: start a new session, or check `claude mcp list` and re-run `claude mcp login jira --no-browser`.

---

# Slack MCP (personal workspace, local)

When the user says "slack mcp", "my slack", "personal slack" or "slack" without naming the claude.ai connector, use the **local** server, never the claude.ai connector.

| Field | Value |
|-------|-------|
| **Server name** | `slack-personal` (user scope, stdio) |
| **Tools** | `mcp__slack-personal__*`: `channels_list`, `channels_me`, `conversations_history`, `conversations_replies`, `conversations_search_messages`, `conversations_unreads`, `conversations_add_message`, `conversations_join`, `conversations_leave`, `conversations_mark`, `reactions_add`, `reactions_remove`, `attachment_get_data`, `users_search`, `usergroups_*` |
| **Package** | `slack-mcp-server@1.3.0` (korotovsky, community, not official Slack) |
| **Launcher** | `/home/ubuntu/.slack-mcp/run.sh` (loads the token file, turns on posting, reactions, attachments) |
| **Token file** | `/home/ubuntu/.slack-mcp/slack.env`, chmod 600, holds `SLACK_MCP_XOXP_TOKEN` |
| **Token setup** | `bash ~/.slack-mcp/set-token.sh` (hidden input, writes the file) |
| **Workspace** | `mindwealth_transition` |

Rules:
- **Never** read, print, echo, grep or paste `slack.env`, and never ask the user for a Slack token in chat. To check it, show only the prefix and mode.
- **Never use** the claude.ai Slack connector tools (`mcp__<uuid>__slack_*`) for the user's own Slack unless they explicitly ask for that connector.
- **Posting is on.** Before `conversations_add_message`, `reactions_add` or any other write, show the channel, thread and exact text and get a yes. Reads need no confirmation.
- Canvases and Lists are not supported by this server (the connector has them).
- Tools load only at session start. If `mcp__slack-personal__*` is missing, start a new session, or test with `claude mcp list` (expect `✔ Connected`).
- Token is an `xoxp-` user token from a Slack app (api.slack.com/apps, OAuth & Permissions). An App Configuration Token is the wrong kind. If the token is revoked, make a new one and rerun the setup script.
- Machine-level config lives in `~/.claude.json` and `~/.slack-mcp/`, not in this repo.

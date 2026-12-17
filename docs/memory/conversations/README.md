# Conversations — calls, meetings and messages with Rohit

The mail index covers what Rohit **wrote**. This folder covers what he **said**:
calls, meetings, voice notes, and WhatsApp batches that carried decisions. Its job
is to answer *"where did Rohit say X?"* with a date, a channel and a line anchor.

`scripts/memory_sync.py` reads every `*.md` here (except this README) and builds
`docs/memory/CONVERSATIONS.md` plus a **Calls, meetings & messages** section in
each feature hub. Use `/log-conversation` to add one.

## One file per conversation

Name: `YYYY-MM-DD_<channel>_<who>.md` (e.g. `2026-10-16_call_rohit.md`).

```
---
id: call-2026-10-16-rohit            # stable; never change once committed
date: 2026-10-16                     # local date of the call (IST)
channel: call                        # call | meeting | whatsapp | voice-note | in-person
title: one line
participants: Rohit, Divyanshu
source: <Notion / recording / export link>
transcript: docs/memory/conversations/raw/<file>.md   # gitignored
threads: <gmail thread ids the conversation refers to, comma-separated>
features: macro_intelligence, portfolio_page        # hubs that should list it
---
```

Then free prose, plus two tables the sync parses (header text must match):

- `## Action items` — `| ID | Action | Owner | Feature | Anchor | Status |`
  Status starts with `OPEN`, `PARTLY DONE`, `DONE` or `ANSWERED`; cite the job-status
  entry when it moves. Rows starting `DONE`/`ANSWERED` count as closed.
- `## Mentions` — `| ID | Topic | Feature | What Rohit said | Anchor |`
  One row per claim, preference or decision we may need to source later.

IDs: `C<MMDD>-A01…` for actions, `C<MMDD>-M01…` for mentions. Feature must be a key
of `FEATURES` in `scripts/memory_sync.py`, or `unassigned`. A `|` inside a cell
must be escaped as `\|`.

## Transcripts stay out of git

Verbatim transcripts go in `raw/` (gitignored — same reason as
`docs/memory/.mail_cache.json`: unscrubbed, personal asides). Number their lines
`T001…` once and never renumber; the curated record cites those anchors. The
curated record keeps the business content only.

## After adding a record

1. `python3 scripts/memory_sync.py --render-only`
2. Put decisions into the right hub's **Decisions ledger**, and update **Open
   questions** status (`ANSWERED` + `call:<id> T###` as the source) where the
   conversation answered one.

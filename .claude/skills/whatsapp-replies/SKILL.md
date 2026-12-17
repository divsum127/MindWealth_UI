---
name: whatsapp-replies
description: >-
  Capture Rohit sir's WhatsApp messages as traceable MindWealth issue rows with
  all context currently available, or enrich an existing WhatsApp-reply row
  after investigation or a fix. Use when the user asks to add, save, track, or
  update WhatsApp messages in the WhatsApp Replies tracker.
---

# WhatsApp Replies

Use this skill to preserve Rohit sir's messages and the context needed to answer
or fix them later. Record only what the user supplied or what was actually
verified. Do not invent a root cause, code location, fix, test result, sent reply,
or completion date.

## Destination

- MCP server: `mindwealth-todos`
- Spreadsheet title: `Copy of Tasks_Mindwealth`
- Spreadsheet ID: `1a60p0E4D1w4X3xayV65UOvk9dz4b2q9bKLBPPnrHQKg`
- Workflow/display name: `WhatsApp Replies`
- Exact current tab name: `wtssp replies`
- Tab gid: `1103301751`
- Data columns: `A:J`

Use the exact tab name in tool calls. Do not silently create, rename, clear, or
replace the tab. If the tab is missing, stop and tell the user.

## MCP tools

Use `mcp__mindwealth-todos__list_sheets` and
`mcp__mindwealth-todos__get_sheet_data` to inspect the tracker. Use
`mcp__mindwealth-todos__find_in_spreadsheet` to detect an existing copy of a
distinctive message. After confirmation, use
`mcp__mindwealth-todos__update_cells` for a contiguous row block or
`mcp__mindwealth-todos__batch_update_cells` for separate existing rows.

## Row unit

Create one row per coherent issue or question thread:

- Keep consecutive messages together when they concern the same visible issue.
- Split unrelated issues into separate rows, even when pasted together.
- Preserve the original message order, timestamps, sender names, and wording.
- Before appending, search for a distinctive message fragment. If it is already
  tracked, propose enriching that row instead of creating a duplicate.
- Give each new row a short, stable issue title and report the final Sheet row
  number so the user can refer to it later.

## Column contract

| Column | Header | What to record |
|---|---|---|
| A | `cursor chat` | A short stable reference such as `Claude report — SBI breadth stance unavailable`. Include a chat/file link only when one is available and useful. |
| B | blank | Leave blank. It is an intentional spacer in the copied `v2_TODOs` layout. |
| C | ` Rohit's message` | Rohit sir's message verbatim. Keep timestamps and multiple related messages on separate lines. Do not rewrite his wording. |
| D | `Task Details` | All available issue context, using only the applicable fields below. This is the main handoff for later investigation or fixing. |
| E | `Who will work on this?` | Use the named owner. Default to `Divyanshu` only when no other owner is stated. |
| F | `Status` | Default new captures to `Not Started Yet`. Use `Inprogress` only when work has actually started, `Blocked (Inprogress)` when a stated blocker exists, and `Completed` only when the work and required reply are complete. Preserve the sheet's existing dropdown spelling. |
| G | `Divyanshu's Reply` | A supplied or explicitly requested draft/sent reply. Leave blank if no reply text is available and the user did not ask for drafting. Mark `Draft:` or `Sent on YYYY-MM-DD:` when that state is known. |
| H | `DATE DONE BY` | Completion date in `YYYY-MM-DD`, only after completion. Otherwise blank. Use the user's Asia/Calcutta date. |
| I | `Feedback/Remarks/Comments from Rohit Sir` | Later Rohit feedback, verbatim, when supplied. Otherwise blank. |
| J | `Divyanshu's reply to feedback` | A supplied or explicitly requested response to the feedback in column I. Otherwise blank. |

### Task Details structure

In column D, include only sections supported by available context, in this order:

1. `Visible issue:` What Rohit can see or what he reported.
2. `Expected behavior:` Include only when known.
3. `Available context:` Relevant dates, report/page/API values, history, or an
   already-sent reply.
4. `Code location:` Repository root, file, function, endpoint, or component only
   when supplied or verified. Prefer precise paths and symbols over vague areas.
5. `Root cause:` Only a supplied or verified cause. Never promote a guess to a
   root cause. A genuine hypothesis must be labelled `Possible cause (unverified):`.
6. `Fix:` Only what was actually changed or a clearly supplied proposed fix;
   distinguish `Fix completed:` from `Proposed fix:`.
7. `Verification:` Tests, reproduction, deployed result, or other evidence only
   when actually available.
8. `Remaining:` The unanswered question, unimplemented work, or next action.

If the user provides only Rohit's message and the visible issue, record only
those facts. Leave root cause, fix, verification, reply, and completion fields
absent or blank rather than filling them with assumptions.

## Capture workflow

1. Parse the pasted messages into coherent issue threads.
2. Use the current conversation as context. Do not claim to have searched code,
   mail, memory, or old chats unless that search was actually performed.
3. Read the current tab and locate the next empty row. Search for duplicates.
4. Build complete `A:J` row values according to the column contract.
5. Before every write, show the user:
   - spreadsheet and exact tab;
   - exact target row/range;
   - current value (`blank` for new rows) and proposed values;
   - a clear yes/no confirmation question.
6. Write only after the user confirms in a follow-up message.
7. Read the written range back and verify the important fields.
8. Report the row number(s), stable issue title(s), status, and whether reply/fix
   fields were intentionally left blank.

The confirmation is required even when the initial request says “add this” or
invokes this skill explicitly. One confirmation can cover a clearly listed batch
of rows.

## Updating or fixing a tracked row

When the user refers to a row number or issue title:

1. Read `A:J` for that row before acting and treat column D as the issue brief.
2. If the user asks for a code fix, perform the appropriate investigation/fix
   workflow; this skill governs the tracker record, not the implementation method.
3. Preserve original messages and prior evidence. Add new verified context to
   column D instead of erasing the history.
4. Fill root cause, fix, verification, reply, feedback, date, or status only when
   the new information supports it.
5. Ask for the same exact-range confirmation before updating the Sheet, then
   read the row back after the write.

Do not mark `Completed` merely because code changed. Use it only when the tracked
work is complete and any required reply has been sent or the user explicitly says
no reply is needed.

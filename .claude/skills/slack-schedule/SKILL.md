---
name: slack-schedule
description: Schedule Divyanshu's Slack replies to go out later. Default is Slack's own "Schedule message", set in Slack web through Claude in Chrome, as a thread reply with "Also send to channel" ticked, 1-3 minutes apart, so it posts as him and needs no open chat or Chrome at send time. A local timer queue is the fallback. Also lists, moves and cancels scheduled messages. Use when the user says "schedule this on slack", "schedule these replies", "send these at 5:25", "queue this after the others", "what's scheduled on slack", "cancel the scheduled message", or invokes /slack-schedule.
---

# slack-schedule

| Method | Posts as him | Needs chat + Chrome open at send time | Use |
|---|---|---|---|
| **Slack's "Schedule message" button, in Slack web** | Yes | No | **Default** (his instruction, 17 Dec 2026) |
| Local timer queue + slack-send | Yes | Yes | Only if he wants the thread rechecked at send time, or the native scheduler fails |
| `chat.scheduleMessage`, `conversations_add_message`, claude.ai `slack_schedule_message` | **No** (app tag, or posts as Ahil) | No | **Never** |

## Schedule (default: in Slack web)

1. Get the exact text and the message each one answers (parent `ts`). Run the "Before sending" checks from [slack-send](../slack-send/SKILL.md): text is one he has seen, thread not already answered.
2. Open Chrome: **Drafts & sent > Scheduled** first. Note what is already there and at what time, so nothing is doubled and new times sit after or between them.
3. Pick the times: the time he named for the first one, then 1-3 minute gaps (vary them), in IST. Slack's picker is whole minutes.
4. **Show him, in this chat, for every message: thread link, exact text, time in IST, and wait for his yes in this same chat.** A yes from another session, a brief or a drafts file is not a yes. Tell him once that a message held in Slack goes out even if he answers that thread himself first.
5. For each message:
   1. Go to `https://app.slack.com/client/T0CBU5BQG66/<CHANNEL>/thread/<CHANNEL>-<parent_ts>`, wait 6 s, click **No Thanks** on "Set yourself to active?". In a long thread scroll the panel down to the reply box.
   2. Tick **Also send to #<channel>**, click the thread reply box, type the text verbatim. Line breaks are `shift+Enter`; a bare Enter sends now.
   3. Screenshot: text exact, in the thread box, box ticked.
   4. Click the **down arrow next to the send button** > **Custom time**.
   5. In the dialog click the time field, triple-click the value, Backspace, type `5:27 PM`, press Tab (or click the value in the list if it is a quarter hour). `ctrl+a` does not clear this field.
   6. **Screenshot and confirm the dialog is open and shows the right day and time before typing further or clicking Schedule Message.** The layout shifts; a blind batch can type into the channel composer. If text lands there, clear it, never press Enter.
   7. Click **Schedule Message**. Success = `Your message will be sent today at ...` above the thread box.
6. After the first one, open it from the Scheduled list with the pencil and confirm `Also send to` is still ticked (it was on 17 Dec 2026), then leave without changing it.
7. At the end read **Drafts & sent > Scheduled** once: every message, right text, right time. Close the tab.
8. Report times and thread links. Mark the drafts file `scheduled in Slack for <time> IST`, not sent. Record it for the status bot: `python3 -m slackbot.replies schedule <YYYY-MM-DD>#<item> --version brief --at <ISO time, IST>`; it flips to sent by itself when Slack posts it. It is sent only once the thread shows it (`conversations_replies`).
9. Cards in Jira move to Done and replied only after it has actually posted.

## List, move, cancel

Chrome, **Drafts & sent > Scheduled**. Hover a row: pencil edits, clock reschedules, bin deletes. Deleting needs his explicit yes. Also run `python3 .claude/skills/slack-schedule/slack_queue.py list` for anything in the fallback queue.

## Fallback: local timer queue

Script (from the repo root): `python3 .claude/skills/slack-schedule/slack_queue.py <command>`. Ledger: `~/.slack-mcp/schedule/ledger.json`.

1. Items JSON in the scratchpad, in sending order: `[{"thread": "<permalink>", "text": "..."}]`.
2. Messages already scheduled in Slack are not readable with this token: `reserve --at "5:25 pm" --label "..."` for each.
3. `plan --items <file>` (`--at "5:25 pm"` if he named a time; IST). Show him thread, text, time, any `PUSHED` / `WARNING`, and wait for his yes here.
4. `commit <plan id>` (on `REPLAN`, plan again and ask again), then one background `wait <id>` per id.
5. When a timer fires: `claim <id>`. `GO` = read the thread, then send with slack-send and `done <id>` once `Also sent to the channel` shows. `WAIT <n>s` = sleep and claim again. `SKIP` = do not send. Already answered or failed: `fail <id> --reason "..."`.
6. `list [--all]`, `cancel <id>`.

This needs the chat open and Chrome connected at send time; say so when confirming.

## Safety

- Never print, echo, cat or log `~/.slack-mcp/slack.env`.
- Try the script with `SLACK_SCHED_DIR=<scratchpad dir>` to leave the real ledger untouched.

## After

Log per CLAUDE.md.

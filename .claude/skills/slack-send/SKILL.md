---
name: slack-send
description: Send Divyanshu's replies to Rohit sir (or anyone) on Slack as proper thread replies that also show in the channel, through Slack web in Chrome with the "Also send to" checkbox ticked. Never post replies with the Slack MCP tool. Use when the user says "send the reply", "send these on slack", "reply in the thread and to the group", "post this to Rohit", or invokes /slack-send.
---

# slack-send

Replies must look exactly like the ones Divyanshu sends by hand: one message, inside the thread of the message it answers, and also visible in the channel with the "replied to a thread" line.

## Which tool for what

| Job | Tool |
|---|---|
| Read history, threads, check if already replied, find message `ts` | `mcp__slack-personal__*` (read tools) |
| **Send a reply** | **Claude in Chrome**, Slack web, checkbox ticked |
| Show an existing thread reply in the channel | Chrome: message menu > **Send reply to this channel** |
| Delete a message | Chrome: message menu > Delete message (only on the user's explicit yes) |

Do **not** send with `mcp__slack-personal__conversations_add_message`: it has no "also send to channel" option (you get two unlinked posts) and the message is tagged as sent by the app `Slack MCP`.
Do **not** send with the claude.ai Slack connector: it is logged in as a different user (Ahil) and would post as them.

## Known ids

- Workspace: `mindwealth_transition`, team `T0CBU5BQG66`
- `#all-mindwealthtransition`: `C0CCNMSGCKA`
- Divyanshu `U0CBN415Y91`, Rohit `U0CRCJE5BQ8`, Ahil `U0CBN49FXLK`
- Thread URL: `https://app.slack.com/client/T0CBU5BQG66/<CHANNEL>/thread/<CHANNEL>-<parent_ts>`
- Use `app.slack.com/client/...`. The `mindwealthtransition.slack.com/archives/...` links bounce to the desktop app.

## Before sending

1. The user must have asked to send, and must have seen the exact text (in chat or in a drafts file they read). New or rephrased text they have not read: show it and wait.
2. Send the text verbatim, including deliberate typos, lowercase and `.....`. If the user names the brief or the full version, send that one.
3. For each reply find the message it answers and its `ts` (`conversations_history`).
4. Read that thread (`conversations_replies`). **If Divyanshu already answered it, do not send**; report it as already sent. A holding line like "would look into this" is not an answer.
5. Load the Chrome tools in one ToolSearch call and read the `anthropic-skills:chrome-browser` skill.

## Sending one reply

1. `tabs_context_mcp` with `createIfEmpty: true`, then navigate to the thread URL and wait about 6 s.
2. Screenshot. If "Set yourself to active?" appears, click **No Thanks** (it comes back on most page loads). Confirm the right parent message is in the thread panel and there is no existing answer.
3. **Tick the checkbox `Also send to #<channel>`** under the thread reply box.
4. Click the **thread** reply box ("Reply to thread...", right panel), not the channel composer. Type the text.
5. Screenshot before sending. Check: text is in the thread box, text is exact, checkbox is ticked (blue). Take coordinates from the screenshot; the box moves as text grows.
6. Click the green send arrow. For multi-line text do not type a bare Enter, Enter sends the message.
7. Screenshot after. Success = `Also sent to the channel` above the reply in the thread **and** a `replied to a thread:` message in the channel.

## Several replies

- Space them **2 to 3 minutes apart**, varying the gap. Wait with a background Bash `sleep` (`run_in_background: true`) and continue on its completion notice.
- One short progress line to the user per message sent.
- If a timer is stopped by the user or they raise a problem, stop sending and resolve that first.

## Fixing a reply that went out wrong

- Thread reply posted without the box ticked: open its `...` menu > **Send reply to this channel**. No delete or repost needed.
- A stray plain copy in the channel or a duplicate in a thread: deleting it needs the user's explicit yes. Check the message text and time in Slack's delete dialog before confirming.

## After

1. Close the tab you opened.
2. If the replies came from a drafts file, mark them sent there with the time (IST), and record it in the reply-status registry so the Slack status bot shows it at once:
   `python3 -m slackbot.replies mark-sent <YYYY-MM-DD>#<item> --version brief|normal --permalink "<link of the sent reply>"`
   (item id = doc date + item number, e.g. `2026-12-17#5`; `python3 -m slackbot.replies list` shows them). The bot also detects the send from Slack on its own; this makes it instant and exact.
3. Log per CLAUDE.md (job status + details). Update the `slack tasks` sheet only if the user asks (skill `gsheet-crud`).
4. Report: which replies went, at what time, what was skipped and why.

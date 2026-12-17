---
name: jira
description: Which column (status) a MindWealth task belongs in on the Jira board (project MW), plus how to create, edit, move, comment on and import cards through the `jira` MCP. Use before ANY update to the Jira board, and whenever the user says "jira", "the board", "move this card", "mark done", "done and replied" or gives an issue key like MW-12. Invoke on /jira.
---

# jira

Site `divyanshusuman45.atlassian.net` (use it as `cloudId`), project `MW`, team-managed Kanban.
Board: https://divyanshusuman45.atlassian.net/jira/software/projects/MW/boards/2
Jira Free plan: never start a trial, upgrade or add payment.

## Whose task (check this first)

A card goes in `To Do` **only if the task is Divyanshu's**: Rohit sir tagged or addressed Divyanshu, or it is about something Divyanshu did. Read the actual message and its tags; a sheet status of "Not started" does not make it To Do.

- Clearly Divyanshu's -> normal column rules below.
- Clearly Ahil's (tagged only to Ahil) -> `Waiting: Ahil`, never `To Do`.
- Assignee ambiguous (both tagged, nobody tagged, unclear who should do it) -> `Ambiguous assignee todo`. Divyanshu reviews these and moves them by hand; do not move them on.
- Both tagged but Divyanshu already replied that they will do it -> it is Divyanshu's (e.g. [S16]).

## Which column

| Column | A card goes here when | Examples |
|---|---|---|
| `To Do` | Work not started. **Still To Do even if Divyanshu replied "yes sir got it, I will do this".** | [S16] replied "I will do these by eye on StockCharts", reviews not done |
| `Ambiguous assignee todo` | Not started and it is unclear whether it is Divyanshu's | [S15] "@Ahil @Divyanshu for your guide, if you have any thoughts let me know" |
| `In Progress` | Work started but not finished, or an answer / follow-up is still owed to Rohit sir | [S4] replied "would reply again with a solution"; [S14] replied "I will reply on mail point by point"; [S1] told him it should be fixed but it was not; [S2] answered on Slack, he asked again by email |
| `Waiting: Rohit` | Our next step is blocked on his answer, including when the reply sent to him asks a question back | [S22] replied and asked "should I show elevated?" |
| `Waiting: Ahil` | Our next step is blocked on Ahil | |
| `Done` | Work finished, no reply from Divyanshu sent (none needed, not sent yet, or someone else answered) | [S17] only Ahil replied |
| `Done and replied` | Work finished **and** Divyanshu sent Rohit sir the actual answer or result (Slack, email, WhatsApp, anything), with nothing left owed | [S18] "you were right, fixed and scores refreshed" |

## Deciding, in order

1. Read what the reply says. That a reply exists proves nothing.
2. Waiting on an answer from Rohit sir or Ahil -> the matching `Waiting` column.
3. Anything still owed (work, a promised reply, a re-asked question, a fix that turned out incomplete) -> `To Do` if not started, `In Progress` if started.
4. Work finished -> `Done and replied` if Divyanshu sent the answer, else `Done`.
5. Unsure whether it is finished -> do not move it to a Done column. Leave it where it is and ask.

Holding replies never close a card: "got it", "noted", "will do", "will check", "working on it", "will reply with a solution", "some points are done, rest in progress".

## Bulk moves

- "Move the ones I've replied to" means the ones that pass the `Done and replied` row above, not every card with a message from Divyanshu.
- Check replies in Slack (`slack-personal`, read the thread too). `gmail-filtered` only returns mail from Rohit sir, so an email-only reply cannot be seen; say so instead of assuming.
- Report which cards moved (from -> to), which did not and why, then read the board back.

## Sheet status mapping (imports)

Not started = To Do (only if it is Divyanshu's, see "Whose task"), Inprogress = In Progress, Pending from Rohit sir = Waiting: Rohit, Pending from Ahil = Waiting: Ahil, Completed = Done. The sheet has no `Done and replied`.

## Labels (every card gets all three)

1. **Source**, exactly one: `slack`, `whatsapp` or `email`. The channel the task was first assigned on (asked by email and later repeated on Slack -> `email`).
2. **Topic**, exactly one: what the task is about, lowercase, one word.

| Topic | For |
|---|---|
| `macro` | Macro Runic, combos A-G, CAPE, VIX / macro variables, macro emails |
| `ssi` | Super Sentiment Index, COT, sentiment, retail positioning |
| `chatbot` | Chatbot, AI Analyst answers |
| `conviction` | Conviction engine, P/E percentile, yield trap, buy/sell verdicts |
| `signals` | Signal logic and strategies (F track, F stack), signals on a ticker |
| `portfolio` | Portfolio construction, backtest stats, bear-market performance |
| `reports` | Nightly / Claude signal reports and their emails or PDFs |
| `assets` | Adding or removing symbols in the universe |
| `research` | Articles, ideas or tools to evaluate that fit none of the above |

   If none fits, add a new one-word topic, add it to this table and tell the user. Reuse an existing topic when one fits.
3. **Assigned time**, see the next section.

Example: `["slack", "conviction", "Assigned:14-Dec-1:04PM"]`. Labels are replaced as a whole on edit, so always send all three.

## Assigned timestamp (every card)

Every card shows when the task was assigned, as its third label: `Assigned:<D>-<Mon>-<h:MM><AM/PM>` in IST, e.g. `Assigned:13-Dec-4:43PM` (no spaces, Jira labels cannot contain them).

- Take the time from the message or email that first assigned the task: Slack message timestamp (converted to IST) or the email's Date header. Not the sheet-entry time, not the Jira created time.
- Asked in several places: use the earliest ask (e.g. [S2] was asked by email on 7 Dec, then again on Slack on 9 Dec -> `Assigned:7-Dec-4:01PM`).
- Set it when creating a card. A later reminder or re-ask does not change it.
- Time not findable: leave the label off and tell the user. Never guess.

## MCP how-to

- Search for the sheet id (`[S4]`, `[W12]`) before creating a card. Summary starts with the id; labels as in "Labels" above.
- Move: `transitionJiraIssue` with `targetStatus: {"name": "<column>"}`.
- Edit / comment: `editJiraIssue`, `addOrEditJiraIssueComment` (markdown). Jira renumbers ordered lists; write `23\.` when the number matters.
- Attach: `discover` -> `uploadAttachmentToJiraIssue`, two steps (run the returned curl, then call again with the `fileId`).
- Due date is not editable through the MCP on MW. New statuses or columns can only be created in the Jira UI.
- Creates, edits, comments, attachments and moves the user asked for need no confirmation. Deletes need an explicit yes.

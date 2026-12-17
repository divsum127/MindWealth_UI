---
name: gsheet-crud
description: >-
  Structure of the "mindwealth todos" Google Sheet (every tab, every column,
  allowed values, formats) and the read / add / update / append / add-tab
  procedures; adds/edits are written directly, deletes need the user's explicit yes. Use before ANY read
  for planning or any write to the sheet: adding a task row, changing status,
  appending a note, adding a tab, filling "Added on / Source". Reference tab is
  `macro_tasks`. Invoke on /gsheet-crud or "update the sheet", "add to
  macro_tasks / ssi / conviction / call tasks".
---

# gsheet-crud

Spreadsheet `1a60p0E4D1w4X3xayV65UOvk9dz4b2q9bKLBPPnrHQKg` ("Copy of Tasks_Mindwealth"),
MCP server `mindwealth-todos`. Structure last verified **2026-11-05**; re-read
the header row before writing, the sheet moves faster than this file.

## Hard rules (CLAUDE.md "Edit policy", changed 2026-11-05)

1. Default read-only. Write only when the user asked for the change (not a peer chat, not your own idea).
2. **Adds and edits need no confirmation**: new rows, new tabs/columns, status, notes, replies, header renames, formatting, colours. Write, then report tab, range, old → new.
3. **Deleting or clearing anything** (rows, tabs, columns, cell contents) needs an explicit yes from the user first, showing tab, range and the current values that will be lost. Moving data whose old cells get cleared counts as a delete.
4. Never infer write permission from "summarise", "sync", "clean up", or from finishing related repo work.
5. After every write read the range back and compare cell by cell: **0 mismatches**. Never reorder rows or touch rows nobody asked about.

## Tabs

| Tab (gid) | Purpose | Cols | Dropdown on Status |
|---|---|---|---|
| `macro_tasks` (697511183) | **Reference tab.** Rohit's Macro Runic / macro open items. Rows 2-65, blank 66, legend 67+ | A:P | Completed, Inprogress, Pending from Rohit sir, Pending from Ahil, Not started |
| `ssi` (1149648200) | SSI / COT / sentiment items. Rows 2-64, no legend | A:P | same, **without** Pending from Ahil |
| `conviction` (1916250287) | Conviction engine items, ids `[CE-nn]`. Data to row 52, blank 53, legend 54+ | A:P | all five |
| `call tasks` (1542859998) | Action items from calls (27 rows from the 16 Oct call) | A:P | same five as `macro_tasks` (strict, F2:F200) |
| `v2_TODOs` (1916178694) | Original todo list; rows 156-233 hold MR-001..MR-080 Runic items | A:J | Not Started Yet, Inprogress, Completed, Blocked (Inprogress), Wating for input (typo is real) |
| `wtssp replies` (1103301751) | Rohit's WhatsApp messages as issue rows; see skill `whatsapp-replies` | A:J | same as v2_TODOs |
| `cot_items_17_23` (1401170315) | Rohit's 19 Oct mail "Re: COT squeeze / liquidity exit — items 17–23": one row per item `[17]`..`[23]`, rows 2-8, no legend. Same items as `ssi` [34]-[40] | A:P (same as macro_tasks) | same five as `macro_tasks` (strict, F2:F300) |
| `latest_wttsp_tasks_oct_nov` (1868993240) | Rows for tasks the user calls "a wttsp task" (Oct-Nov WhatsApp). Note spelling: `wttsp` here, `wtssp` above | A:P (same as macro_tasks) | same five as `macro_tasks` (strict, F2:F300) |
| `slack tasks` (2097631878) | Written by the Slack task bot (`slackbot/`, created 2026-11-19 as a copy of the wttsp tab's layout). Ids `[S1]`.. in B; P carries a `[slack CHANNEL/ts]` dedupe marker, keep it when editing | A:P (same as macro_tasks) | same five (strict, F2:F1000; colour rules A2:P1000) |

## macro_tasks / ssi / conviction: 16 columns (A:P)

| Col | Header | Fill |
|---|---|---|
| A | Claude chat | **The exact Claude Code chat title as shown in the sidebar**, e.g. `bug-fix/korean-target-pct`, `feat/macro-intel-rohit-reply`, `chore/log-call-tasks`. Never an invented name; blank when the chat is unknown. *(2026-11-05: renamed on ssi, conviction, call tasks, latest_wttsp_tasks_oct_nov, v2_TODOs, wtssp replies. **`macro_tasks` NOT done**: another session moved "Added on / Source" to B and left C blank; settle that layout first. If A1 still says "cursor chat", the old layout applies: A = id + title, B blank. Always read the header row. `v2_TODOs` / `wtssp replies`: header renamed only, values are old Cursor-era refs.)* |
| B | Task | Item id + short title: `[1d] Apply net/OI percentile to Runic`. See numbering below. *(Old layout: blank spacer.)* |
| C | Rohit's message | His words **verbatim**, with mail date / subject or WhatsApp timestamp when several messages |
| D | Task Details | `Visible issue:` / `Current state (verified YYYY-MM-DD):` file:line, live values / root cause / fix status / `Remaining:`. Only verified facts; label guesses `Possible cause (unverified):` |
| E | Who will work on this? | `Divyanshu` (backend/engine), `Parth` (frontend), `Ahil` (C++ model), or `Divyanshu + Parth`. Default Divyanshu |
| F | Status | Dropdown value only, exact spelling (see Status) |
| G | Questions to Rohit sir | Clarification needed from him. A filled G means Status = `Pending from Rohit sir` |
| H | Temp status | Short interim status/answer while not finished. **Newest note first** with a dated prefix, see Notes |
| I | Detailed temp status | Full interim findings, same prefix rule |
| J | Divyanshu's Reply | Short final reply to Rohit, only after done. `Done on dev, prod pending merge.` while not on prod |
| K | Detailed reply | **Real depth, never one-liners**: bold-labelled sections with bullets, see "Detailed reply (K) standard" below |
| L | Human reply (to send Rohit) | Paste-ready WhatsApp-style reply, see "Human reply column" below. Blank until a verified fix/answer exists |
| M | DATE DONE BY | `YYYY-MM-DD`, only when Completed. Blank otherwise |
| N | Feedback/Remarks/Comments from Rohit Sir | His response verbatim, when supplied |
| O | Divyanshu's reply to feedback | Our follow-up to N |
| **P** | **Added on / Source** | **Mandatory on every new row.** See below |

### Column P: Added on / Source

Added 2026-11-05 as column O on `macro_tasks`, `ssi`, `conviction`; moved to P the same day when the human-reply column was inserted at L. Two lines in one cell:

```
Added: 2026-10-15 21:21 IST
Source: Rohit mail 15 Oct 2026, "Macro Runic – open items as of 14 Oct (page 8514, stamped 13 Oct…)", item 1a
```

- Line 1: sheet-entry time in IST (date +%F %R with TZ=Asia/Kolkata, not the item's original date).
- Line 2 source, by type: `Rohit mail <date>, "<subject>", item <id>` · `Rohit WhatsApp <date> (pasted in mail <date> "<subject>")` · `Rohit call <date>, T<line>` · `Divyanshu testing, <page/screenshot>, <date>`.
- Trim long subjects with `…`. Never invent a source; if unknown write `Source: unknown (check before relying)`.
- Back-filled rows carry the backfill time, not the original mail time; the source line holds the original date.

### Item numbering (column B)

- `macro_tasks`: id from Rohit's mail item, dotted for sub-items: `[1a]`..`[1h]`, `[1g.1]`..`[1g.4]`, `[2c.3]`, `[3a.1]`, `[4.7]`, `[5c.3]`. Items born later (own testing, WhatsApp, later mail) continue in plain `[8]`..`[15]`. Next new = `[16]`. Check the last row first.
- `conviction`: `[CE-nn]`, zero-padded, continue from the last (`CE-51` on 2026-11-05).
- `ssi`: `[n]` sequential (last `[63]`); mail-item rows read `[2] Item 1 — ...`.
- `call tasks`: `C<MMDD>-A<nn>` (`C1016-A01`..`A27`); new call = new prefix.
- `v2_TODOs`: `MR-nnn` for Runic items.
- Never renumber existing ids; other docs and replies cite them.

### Status (column F)

| Value | Meaning / colour | Use when |
|---|---|---|
| Not started | Red | No work done |
| Inprogress | Yellow | Work started, **fix not yet complete on dev** (partial fix, proposal awaiting go-ahead, tests missing) |
| Pending from Rohit sir | Orange | Blocked on G |
| Pending from Ahil | Blue | Our side done, Ahil (C++) to act |
| Completed | Green | Done, verified, final reply written |

**Dev rule (user, 2026-11-05): a task fixed on dev = Completed.** Prod promotion is tracked separately (`docs/dev_to_prod_migration_todos.md`, PROD_QUEUE) and is not a reason to hold the status; say `Done on dev, prod pending merge.` in the reply/notes instead. "Fixed" means the whole fix is in and verified on dev (tests or live check as stated in D), not a partial fix or a proposal. Completed still needs J/K filled and M set. Code merely changed, untested, or only partly fixing the issue is Inprogress. The legend text on `macro_tasks` / `conviction` still says Inprogress = "done on dev only": it predates this rule, so propose a legend edit (confirmed write) the next time those tabs are touched.

### Human reply column (L, live since 2026-11-05)

Every macro-layout tab (`macro_tasks`, `ssi`, `conviction`, `call tasks`, `latest_wttsp_tasks_oct_nov`) has **`Human reply (to send Rohit)`** in L, directly after `Detailed reply` (K), so the text can be pasted to Rohit as is. `v2_TODOs` and `wtssp replies` do not have it.

- Fill with the "Human reply" part of the `human-reply` skill: one flowing WhatsApp-style paragraph from Divyanshu, plain Indian English, issue then root cause then fix, few full stops, no quote marks around terms, no em dashes. Never paste the private "Note for Divyanshu" into the sheet.
- Fill only once a verified fix or answer exists (same moment as J/K). Blank for Not started / investigating rows and Pending-from-Rohit rows whose reply is drafted elsewhere. Rewrite it whenever J/K change so the three stay consistent. Verified facts only.
- Put `Sent on YYYY-MM-DD:` in front once the user says it was sent.
- The insert moved DATE DONE BY to M, Feedback to N, Reply to feedback to O and Added on / Source to P. Older docs, memory and sessions that say "column O" for Added on / Source now mean P. Always read the header row before writing.
- Existing macro_tasks / ssi / conviction / call tasks rows have L blank (not back-filled); only `[W1]`, `[W2]` of the wttsp tab are filled.

### Cell formatting (text-heavy columns)

Applies to Rohit's message (C), Task Details (D), Questions (G), Temp status / Detailed temp status (H, I), replies (J, K, L), notes. The MCP writes plain values only, so formatting is a second step through the Sheets API (MCP venv python + token, see "Add a tab"); do it on every create/update of these cells.

- **Structure:** one idea per line, blank line between sections. Several tasks in one row: numbered points `1.` `2.`. Sub-points: `• ` bullets (one line each, split long `a; b; c` lists). Dated notes keep the `4 Nov:` prefix, newest first.
- **Bold** the labels inside a cell (`Visible issue:`, `Root cause:`, `Fix completed:`, `Verification:`, `Remaining:`, `Chat:`, `5 Nov:` date prefixes, section headings in K), never body text.
- **Rohit's message (C):** stays verbatim; only split per message onto its own numbered line (with his timestamp when he has one, e.g. `[9/24/26, 12:58 PM] ...`). No rewording, no spelling fixes. The human-reply column L stays one plain paragraph (it is pasted to Rohit).
- **API:** `spreadsheets.batchUpdate` > `updateCells` with `rows=[{values:[{userEnteredValue:{stringValue:text}, textFormatRuns:[{startIndex:0,format:{bold:true}},{startIndex:n,format:{}} ,...]}]}]`, `fields:"userEnteredValue,textFormatRuns"`. Indexes are UTF-16 units into the string; every bold run ends with an explicit `{format:{}}` run. A later plain `update_cells` on the cell drops the runs, so re-apply them.
- **Layout:** wrap text on, vertical align TOP for A:P data rows (`repeatCell` `wrapStrategy:WRAP`, `verticalAlignment:TOP`); widths about 420 px for B and C, 520 for D, 360 for G-L, 140 for E/F/M.
- Never drop content while reformatting: compare the text with the markers (`•`, `1.`, `;`) stripped against the original; they must match.

### Detailed reply (K) standard

K is the record of what was really found and done. A short summary belongs in J, not here. Write K as bold-labelled sections with `• ` bullets, **about 6-12 bullets in total, never one-liners**, using only verified facts (otherwise `Possible cause (unverified):`).

| Section (bold label) | Must contain |
|---|---|
| **Visible issue:** | What Rohit saw, with the concrete example: ticker, value, date, page or chat, session/time |
| **Root cause:** | The mechanism, the file and function, and why it happened; since when; whether prod has it too |
| **Fix:** | What changed and in which files, **before → after** behaviour, the example's value after the fix |
| **Verification:** | The test or re-run, its result and the numbers checked (counts, pass totals, matches x/y) |
| **Scope / impact:** | What else is affected (other symbols, pages, pipelines) and whether prod is affected |
| **Remaining / caveats:** | Prod merge (with the migration-todo ref), open questions for Rohit/Ahil, known gaps, dates |
| **Where:** | Committed or uncommitted, dev link (e.g. :8514), Claude chat name, date verified |

If the task is a check with no code change, say so under Fix ("none needed") and put what was checked and the numbers under Verification. Leave K blank while the work is not fixed and verified.

**Do (worked example, W56):**

> **Visible issue:**
> • Chatbot prompt header said prices were "as of last close 2026-11-22", a Sunday; the prices it held were the Friday 20 Nov closes.
> • Seen on dev :8514 in Rohit's MSFT/META chat; every answer carried the wrong Data as of date.
> **Root cause:**
> • The date came from data_fetch_datetime.json, which stores when the nightly fetch ran (Sun 22 Nov 17:00 ET), not the close it holds.
> • Used by synthesis_agent._data_as_of and ChatbotEngine._current_data_as_of, so any weekend or holiday fetch shows a non-trading date.
> **Fix:**
> • New chatbot/data_as_of.py last_close_date(): latest SPY/^GSPC/QQQ bar on or before the fetch date, weekend roll-back fallback, holidays handled by real bars; both functions above now call it.
> • Before → after: 2026-11-22 (Sunday) → 2026-11-20 (Friday); dev answers say Data as of 2026-11-20.
> **Verification:**
> • Test in tests/test_prior_turn_guard.py; last_close_date() returns 2026-11-20 on dev.
> **Scope / impact:**
> • Every chatbot answer's data-date line. US calendar only, so India/NZ-only questions still show the US close date. Prod (20 Aug code) has the same flaw.
> **Remaining / caveats:**
> • Prod merge, with the full dev merge, not a cherry-pick.
> **Where:** dev only, uncommitted; chat bug-fix-chatbot-fabric; verified 2026-11-24.

**Don't (what a thin reply looks like, seen on W56/W57 on 2026-11-24):**

> Visible issue: as-of date showed a Sunday.
> Root cause: used the fetch-run date, not the last trading close.
> Fix: as-of is now the latest real price bar on or before the fetch date (2026-11-20 today).
> Remaining: prod merge.

Why it fails: no example values, no file or function, no before → after, no verification, no scope, no chat. Copy depth from D (Task Details) and the job-status details file, do not shorten them.

### Colour coding (apply on EVERY row create or update)

Row colours are **not** typed cell formats: each tab has conditional-format rules keyed on the Status cell, formula `=$F2="<status>"`, applied to the whole row A:P. Changing F recolours the row; so a row is coloured only if its row lies inside the rule ranges.

| Status | Background | Hex |
|---|---|---|
| Completed | green | `#d1efd1` |
| Inprogress | yellow | `#fff2b2` |
| Pending from Rohit sir | orange | `#fcd19e` |
| Not started | red | `#f4c6c6` |
| Pending from Ahil | blue | `#c6dbf9` |

Procedure on every create/update (read via Sheets API `spreadsheets.get` with `conditionalFormats`, MCP venv python, see "Add a tab"):
1. After the write, read the tab's `conditionalFormats` and check each rule's `endRowIndex` covers the written row. **macro_tasks rules stop at row 65 (endRowIndex 65): a new row 66 gets no colour** until `updateConditionalFormatRule` extends the range (or the five rules are re-added over the new rows). Check ssi/conviction the same way.
2. Extend or add the rules in the same write batch, then read back `effectiveFormat.backgroundColor` of A, C, F and O on the new row and compare with the table.
3. A new tab gets all five rules (copy the macro_tasks list above, range `A2:P300`) together with the Status dropdown, at creation.
4. The legend colour table at the bottom of macro_tasks / conviction shows the same five colours; keep them in step if a status is added.

### Notes in H / I: dated prefix

Add new text **in front of** the existing text, separated by a blank line, never overwrite:

```
4 Nov: re-tested on 3y net/OI (57 cells): no B/D/E threshold validates. ...

25 Oct: asked in my reply to his 15 Oct mail. Waiting on his answer.

25 Oct refer: Last written rule is full history ...
```

Prefix `<D Mon>:` (no year, no zero pad). Tags such as `refer:` mark where it came from. Keep existing paragraphs untouched.

### Legend block (macro_tasks rows 67-89, conviction 54-76)

LEGEND at the bottom: column meanings, then a status colour table. **New rows go above the legend**, in the blank row just before it (macro_tasks row 66, conviction 53). When no blank row is left, the legend must move down: read the whole legend block (values **and** formats), write it N rows lower, clear the old rows, then put the new rows in. Do this as one batch; clearing the old legend rows is a clear, so get the user's yes for that part. Never overwrite a legend row. Update the legend text if a column's meaning changes.

## call tasks: 15 columns (same as macro_tasks)

Since 2026-11-05 `call tasks` uses the exact `macro_tasks` A:P layout and fill rules above (A Claude chat `chore/log-call-tasks`, B `[C1016-A08] title`, C Rohit's words verbatim tagged `[T065]`, D Visible issue / Current state / Remaining, E owner, F status dropdown, G questions to Rohit sir, H/I interim notes, J/K replies, M date done, L human reply, P Added on / Source). Status dropdown F2:F200, five colour rules, freeze 1 row + 3 columns, widths copied from `macro_tasks`.

- Id format `C<MMDD>-A<nn>` in column A; one call = one prefix. Source in O: `Rohit call 2026-10-16, T035-46`.
- Rows with a matching `macro_tasks` item reuse its D/J/K text and name it ("Same item as macro_tasks 1h"); rows without one say "not re-checked in code" in Current state.
- No personal asides in column C; mark excerpts with `[…]`.

## v2_TODOs / wtssp replies (A:J)

`cursor chat | blank | Rohit's message | Task Details | Who | Status | Divyanshu's Reply | DATE DONE BY | Feedback from Rohit | Reply to feedback`. Status uses the v2 list above. `wtssp replies`: follow `whatsapp-replies`. Dates `YYYY-MM-DD`.

## latest_wttsp_tasks_oct_nov

**Trigger:** the user says "this is a wttsp task" (or "wttsp task"). Write one row, read back and report. No confirmation needed (the delete rule still applies).

### Split a pasted batch into tasks (one row per distinct ask)

One paste is not one row. Read the whole batch, then create **one row per distinct task**, each with its own `[W#]` id (consecutive, never renumber).

1. **One row per distinct ask.** A new topic, a different thing to check, or a different deliverable = a new row.
2. **Group, don't split, follow-ups.** Emphasis and nudge lines ("check it", "@name", "i asked thrice", "pls reply") belong to the task they refer to, not a row of their own. A line is a nudge when it has no new ask of its own.
3. **Each row keeps its own messages**, verbatim, each with its exact timestamp, one per line, in the original order (`[23/11/26, 6:02:23 AM] Rohit: ...`). Same message never appears in two rows; if one message feeds two tasks put it in the first and quote the needed words in the second's Task Details.
4. **Screenshots and attachments** are context: name them in the related row's Task Details (`Screenshot: Sentimentrader Smart/Dumb Money Confidence, 2026-11-20: Dumb Money 0.28, Smart Money 0.79, S&P 500 6910.39`) and never invent what they show.
5. **Exclude personal or off-topic remarks** from the rows (greetings, chit-chat, unrelated asides). Tell the user what was left out and why.
6. **Check for existing rows first** (`find_in_spreadsheet` on a distinctive fragment of each ask). A match = add context to that row (new dated note), not a duplicate row. Report which asks matched.
7. Report after writing: the new ids and titles in order, which messages went where, what was excluded, which asks already existed.

Worked example (Rohit, 23 Nov, five numbered messages + screenshot):

| Row | Task (A/B title) | Messages in C | Why |
|---|---|---|---|
| `[W#]` | AAII data from StockCharts: tested / accessible? | msg 1 `[23/11/26, 6:02:23 AM]` ("you still haventn told me if you have tested the aaii datat form stockcharts ... i asked thrice") | one ask; "i asked thrice" is emphasis |
| `[W#+1]` | SSI at the 4th-5th percentile now (max 8-9): check why not | msgs 2, 3, 4 (`6:03:00`, `6:03:22`, `6:03:23`: "we shd be seeing such readings across ... our sentiment indiactors", "i would expect our sentiment ssi to be at 4th 5th eprcentile now... max 8-9", "check it") + the Sentimentrader screenshot as context in D | 2 and 3 state the expectation, 4 ("check it") is the nudge for them |
| `[W#+2]` | Every SSI sub-component picks up the Fri 20 Nov close; no sentiment error messages; apply the fallback logic | msg 5 (no timestamp: copy as `Rohit:`) | separate, broader ask |

Do not merge these into one row, and do not give "check it" its own row.

**Layout = the `macro_tasks` layout, A:P, identical headers and fill rules** (see the macro_tasks / ssi / conviction section above; Status dropdown = the macro_tasks list; same dated H/I prefix, column P two-line format, and the dev rule: fixed on dev = Completed). Differences only:
- Column A id: `[W1]`, `[W2]`, ... (W = WhatsApp), continue from the last row, never renumber.
- Column C: Rohit's WhatsApp text verbatim with his timestamps (`[9/24/26, 12:58:44 PM] ...`). If the verbatim text was not supplied, say so in C instead of paraphrasing.
- Column P Source line: `Source: Rohit WhatsApp <date>` (add `, pasted in mail <date> "<subject>"` when it came that way).
- No legend on this tab; new rows append directly under the last data row. Check the last row first.

**State since 2026-11-05: created** with the macro_tasks header plus the human-reply column (A1:P1), rows 2-8 `[W1]`..`[W7]`, frozen row 1 + 3 columns, strict Status dropdown F2:F300 and the five colour rules (A2:P300). Next new row = the first blank row (row 9). Always re-read the header before writing.

## Procedures

All reads: `mcp__mindwealth-todos__get_sheet_data` (pass `range`; a whole `macro_tasks` read is ~200k chars and gets saved to a file, so slice with jq/python), `get_multiple_sheet_data`, `find_in_spreadsheet`, `list_sheets`.

1. **Read first**: header row + last 3 data rows + the blank/legend boundary. `find_in_spreadsheet` for the id or a distinctive phrase to avoid duplicates (a duplicate means update, not add).
2. **Add a row**: build all A:P values (B blank, P filled, L only when a reply exists). Target = first blank row above the legend. `update_cells` with range `A66:P66`. Dropdown and fonts: a plain value write does not copy validation, so if the target row has none, copy it from the row above with Sheets API `copyPaste` (`PASTE_DATA_VALIDATION`, plus `PASTE_FORMAT`) in the same confirmed batch. Strict validation rejects a wrong status string.
3. **Update status**: `update_cells` on the single `F<row>`; set M when Completed; fill J/K/L or G to match. Show old → new.
4. **Append a note**: read H/I, build `"<D Mon>: new\n\n" + old`, show the diff, write the whole cell with `update_cells`.
5. **Several separate cells / rows**: `batch_update_cells` with `{range: [[...]]}`.
6. **Add a tab**: the MCP has no add-sheet tool. After the user's yes, call Sheets API `batchUpdate` `addSheet` with the MCP's token (`~/.google-sheets-mcp/token.json`) via the MCP venv:
   `/home/ubuntu/.google-sheets-mcp/.venv/bin/python3 -I script.py` (system python has no google libs). Set `frozenRowCount: 1`, header row, then write rows with the MCP. Add dropdowns with `setDataValidation` only if the user wants them. No new tab without the sheet being asked for.
7. **Verify**: read the exact range back, compare every cell to what was sent (after the apostrophe gotcha below), report the row numbers and "0 mismatches".
8. **Log**: job status + details per CLAUDE.md; the sheet itself has no prod impact.

## Gotchas

- A leading apostrophe is eaten (`'1d` becomes `1d`; `'=x` stays text). Do not start a cell with `'`, `=`, `+`, `-`, `@` unless you mean a formula; with USER_ENTERED, `+0.2pp`/`-0.3` may turn into numbers. Read back to catch it.
- Values are USER_ENTERED: `4/11` or `2026-10-25` may become a date. For text dates in prefix lines use `4 Nov:` (not a date). `DATE DONE BY` as `YYYY-MM-DD` is expected to parse as a date, check the displayed form.
- `\n` inside a cell is a real line break; two lines in O depend on it.
- Max 50,000 chars per cell; the MCP read of a full tab is huge, always range-limit.
- Blank spacer column B and row 66 / 53 (gap above legend) are intentional.
- `Wating for input` (v2_TODOs, wtssp) is spelled wrong in the dropdown; copy it as is.
- Do not edit the live sheet to match a draft in `docs/`; the sheet is the record.

---
name: write-email
description: >-
  Draft an email reply from Divyanshu to Rohit sir (or another sender) that can
  be pasted straight into Gmail with its formatting: fixed items grouped, his
  questions quoted in full with an inline answer under each, and our own
  questions to him with his earlier words quoted as context. Produces a
  markdown draft in docs/ plus a Gmail-ready HTML page and a plain-text
  fallback. Use when the user invokes /write-email, asks to "reply to Rohit's
  mail", "write an inline reply", "draft an email I can paste in Gmail", or
  wants a reply with fixed items, answers and questions.
---

# Write Email

Writes a reply Divyanshu sends himself. **Never send mail, never create a
Gmail draft, never write to a sheet** from this skill. Output is files only.

## Inputs

- The mail to answer: subject, sender, date, message id. Pull the full body
  with the `gmail-filtered` MCP (`search_emails` then `fetch_emails` with
  `include_body`). If the body is too large, save it to the scratchpad and
  read it from there.
- Our work state: the relevant tracker rows (for macro, the `macro_tasks` tab:
  F status, G question, H temp status, J/K final reply), job status docs and
  any study files under `docs/`.
- For context Rohit gave earlier: run `/refer` (mail, WhatsApp sheet `wtssp
  replies`, call records in `docs/memory/conversations/`, hubs, old chats).

## Voice and framing

Follow the `human-reply` skill for voice (first person as Divyanshu, plain
Indian English, no em or en dashes, no stock openers or closers) and the Rohit
framing memory:

- Anchor every point to where Rohit raised it (his mail and date, call, WhatsApp).
- Never frame our own bugs as mistakes. Use "now fixed" or "found and fixed
  along the way".
- Keep each answer short. Long internal detail stays in docs, not in the mail.
- Never invent numbers. Every figure must come from a sheet row, doc or test
  output you read in this session.

If the user asks for a casual version, write a second file (`..._v2_...`) in
his style: "....." between thoughts, some lowercase sentence starts, a few
typos in plain words only. **Never** put a typo in a number, date, ticker,
combo letter, threshold or rule.

## Structure (three parts)

```
Hi sir,

<one or two lines: what this covers, where it is live (dev 8514 / prod 8512)>

**PART 1: FIXED**
<his section number + one line per fix, grouped under his own headings>

**PART 2: YOUR QUESTIONS, INLINE**
> <his full question, word for word>

<my answer>

**PART 3: These are a few questions where I need your help**
**1. <topic> (your items x and y)**
> <date, source: "his exact words">
>
> <date, source: "his exact words">

Where it stands: <what we found, with numbers>

My question: <one clear yes/no or either/or>

Thanks,
Divyanshu
```

### Part 1: Fixed

- Only items he asked us to fix or change that are done. Use his numbering
  (1c, 2a, 4, 5g...) so he can tick them off.
- One line each: what changed and what he will see now.
- Say once at the top where it is live (e.g. dev 8514, prod after the merge).

### Part 2: His questions, inline (full context)

- Quote **the whole question as he wrote it**, not a summary or a sub-point
  label. Copy it word for word from his mail, including his bullets.
- If his item is long, keep every line that asks something and mark cuts with
  "...". Keep his item number at the start (e.g. `> 2b) ...`).
- Put the answer right under the quote: direct answer first, then the reason,
  then what changed. Keep numbers, dates and n.
- If something is blocked, say so and point to the Part 3 question that
  unblocks it.

### Part 3: Our questions to him (full context)

For every question:

1. **Quote his own earlier words** in a quote block, each with date and
   source: the mail item, spec, call line or WhatsApp. He should not have to
   dig through old mails. Use `/refer` to find them, and check each quote
   against the source before using it.
2. **Where it stands:** what we checked or found, with the numbers that make
   the question real (e.g. "NFCI was at or below -0.3 in 152 of the last 157
   weeks").
3. **My question:** one decision, phrased as a recommendation he can accept
   ("OK with rolling 3y, or full history?"). Name what it unblocks.

Drop any question his own mails, call or WhatsApp already answer (verify with
`/refer`); state the answer as our plan instead.

### Private note

After the sendable body add `---` and `### Note for Divyanshu (not part of the
reply)` with: placeholders to fill (e.g. `[DATE]`), attachments to add, items
left out on purpose, side remarks in his mail that are unrelated or unclear,
and anything unfixed he should not be told is fixed.

## Files

1. Draft: `docs/<recipient>_reply_<topic>_draft_<YYYYMMDD>.md`, with a header
   line (subject, message id, attachments to add) above the first `---`.
2. Gmail version: run
   ```bash
   python3 .claude/skills/write-email/scripts/md_to_gmail.py <draft.md> docs/<recipient>_reply_gmail <name>
   ```
   It drops the header and the private note, writes `<name>.html` (bold
   headings, grey quote boxes, lists with inline styles that survive pasting)
   and `<name>.txt` (plain fallback).
3. Send the HTML to the user with `SendUserFile` (`display: render`) and tell
   them: open it, Ctrl+A, Ctrl+C, paste into the Gmail reply, delete the red
   instruction line. Do not use a code block for Gmail; it pastes as plain
   monospace text.

## Before handing over

- [ ] Every question in his mail has a quote and an answer in Part 2, or sits in Part 1.
- [ ] Every quote is his exact wording, checked against the source.
- [ ] Every Part 3 question has his earlier words quoted, the current state, and one clear ask.
- [ ] No number in the mail that isn't in a sheet row, doc or test output.
- [ ] No em or en dashes in the sendable body (`grep -n "—\|–"`).
- [ ] Placeholders and attachments listed in the private note.
- [ ] Log in the job status docs (docs only, no prod impact).

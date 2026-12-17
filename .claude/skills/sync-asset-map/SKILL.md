---
name: sync-asset-map
description: >-
  Refresh a per-feature asset map in docs/memory/asset_map/ — detect drift
  since it was last verified, reconcile it against the job status and
  dev-to-prod docs and the latest chats, and update the freshness column with
  the user rather than guessing. Use when the user invokes /sync-asset-map,
  asks to "sync the asset map", "update the asset map", "is the map still
  right", "refresh the SSI map", or adds a map for a new feature.
---

# Sync asset map

Asset maps (`docs/memory/asset_map/*.md`) say **where every file for a feature
is, and which results are still true**. The first half is mechanical. The second
half is judgement, and judgement is what rots.

**This skill is collaborative on purpose.** The script finds drift; you and the
user decide what it means. Never relabel a freshness cell on your own — a wrong
`CURRENT` is worse than a stale map, because it gets quoted to Rohit sir.

Not to be confused with `/sync-memory`, which regenerates `docs/memory/MAP.md`,
`PROD_QUEUE.md` and the hubs from mail and session transcripts. That one is
fully generated; this one is not.

---

## Step 1 — Get the drift report

```bash
.venv/bin/python scripts/asset_map_sync.py
```

One map only: `--map docs/memory/asset_map/ssi.md`. To see what changed since
some other date: `--since 2026-08-01`. `--json` if you want to process it.

It reports five things and edits nothing:

| # | Section | What it means |
|---|---|---|
| 1 | **Broken paths** | A referenced file is gone. Always fix first — everything else is unreliable while a path is wrong |
| 2 | **Superseded artifacts** | The map cites `foo_20260811.json` and `foo_20260826.json` exists |
| 3 | **Job status / dev→prod entries** | Work logged since the map's `Last verified:` date. Rows marked `***` mention a path this map owns |
| 4 | **Coverage gaps** | Files in a covered directory the map never names |
| 5 | **Age** | Days since `Last verified:` |

---

## Step 2 — Read the new work, do not skim it

Section 3 is the heart of this. The CLAUDE.md protocol means every chat writes
its outcome into `docs/mindwealth_ui_job_status.md` and
`docs/mindwealth_ui_repo_job_status_details.md`, so those two files *are* the
record of what changed since the map was written.

For each `***` entry:

1. Open the full entry in the job status doc — the one-line title is not enough.
2. Read its **details** block in `docs/mindwealth_ui_repo_job_status_details.md`
   for the same date. That is where assumptions, deferred items and caveats
   live, and it is usually where a freshness change is actually justified.
3. Ask: does this **invalidate a result**, **move a path**, or **add a new kind
   of thing** the map should list?

Entries with no `***` are usually unrelated — but scan the titles anyway. A
renamed data file will not mention a map path (the map still has the *old*
name), so it will not be flagged. Section 1 catches that one.

Also worth checking when the user asks for a full sync:
- `docs/dev_to_prod_migration_todos.md` — new `[PENDING]` blocks touching mapped paths.
- The `mindwealth todos` sheet — read-only, per CLAUDE.md. A row Rohit sir
  answered may settle a question the map records as open.
- `docs/memory/MAP.md` — chats since the last sync that worked this feature.
  If it looks stale, offer `/sync-memory` first; this skill reads its output.

---

## Step 3 — Reconcile, with the user

Put the decisions to them in one batch, each with the evidence. Do not ask
one-by-one, and do not present them as questions with no recommendation — say
what you think and why, then let them rule.

**Superseded artifacts.** A newer file is not automatically the better one. A
re-run can be *worse* — run on a bad interpreter, or before a fix landed. Check
the artifact's own contents before promoting it. If the older citation is
deliberate (evidence for a finding, or an earlier report named so nobody quotes
it), mark the block `<!-- pin -->` and it stops being reported.

**Freshness changes.** State the wave or event that moved it, name the artifact
that proves it, and propose the new label. Then wait.

**New files.** Only add what a reader would need. Another dated run of an
existing test belongs in the artifact convention line, not as a new row. A new
*kind* of thing — a new report, a new script, a new data series — earns a row.

**Conflicts.** When two documents disagree, record the conflict in the map with
both sides and what you would need to settle it. Do not silently pick a side.
The map has a §9b for exactly this.

---

## Step 4 — Edit the map

- **Every path repo-root-relative.** Never a bare filename leaning on a heading
  for its directory — unpasteable, and the verifier cannot check it.
- Update the **`**Last verified:** YYYY-MM-DD`** line. Drift cannot be dated
  without it, and the script warns when it is missing.
- Keep the freshness/trust columns honest. "STALE" with a reason beats
  "CURRENT" with a hope.
- When a fact overturns something the map previously asserted, **say that it
  did** rather than quietly rewriting. The §9a/§9b pattern — "settled on this
  date, here is what we thought before and why it was wrong" — is what stops
  the same question being re-litigated in three weeks.

---

## Step 5 — Verify and log

```bash
.venv/bin/python scripts/asset_map_verify.py
.venv/bin/python -m pytest tests/test_asset_map_paths.py -q
```

Both must pass — 0 failing references. Then follow the CLAUDE.md logging
protocol: an entry in `docs/mindwealth_ui_job_status.md` and a detail block in
`docs/mindwealth_ui_repo_job_status_details.md`. Skip
`docs/dev_to_prod_migration_todos.md` only if the sync was docs-only, and say so
in the job status entry.

---

## Adding a map for a new feature

Match the slug to `docs/instruction_docs/<feature>/` where one exists. Copy the
section skeleton from `docs/memory/asset_map/README.md`. The test
parametrises over `docs/memory/asset_map/*.md`, so a new map is covered the
moment it exists — no registration.

---

## What not to do

- **Do not relabel freshness without the user.** Every other rule here is
  secondary to this one.
- Do not let the script edit the map. It has no write path, and it should not
  grow one — the moment a map is generated, its judgement column becomes a
  guess with a timestamp.
- Do not mass-add coverage-gap files. Artifact directories keep every historical
  run deliberately; listing them all destroys the map's usefulness.
- Do not treat `git log` dates as when data changed. In this repo a commit date
  is a **lower bound** — the August breadth backfill sat on disk 11 days before
  it was committed, and dating freshness off the commit produced a wrong
  conclusion. Date off artifact contents.
- Do not write to the `mindwealth todos` sheet. Read-only unless the user
  explicitly asks and then confirms, per CLAUDE.md.

# Asset maps — where everything lives, per feature

One file per feature. Each answers "where is the doc / artifact / script / test
for X" without anyone searching the tree again.

**Hand-maintained.** `scripts/memory_sync.py` does not generate these and will
not overwrite them. They are the counterpart to the generated layer:

| Layer | Answers |
|---|---|
| `docs/memory/MAP.md` (generated) | which chat worked which mail thread |
| `docs/memory/PROD_QUEUE.md` (generated) | what is owed to prod |
| `docs/instruction_docs/<feature>/_HUB.md` (half generated) | specs, threads, decisions, open questions |
| **`docs/memory/asset_map/<feature>.md`** (hand-written) | **where every file for this feature is** |

## Maps

| Feature | File | Covers | Verified |
|---|---|---|---|
| SSI / threshold experiments | [`ssi.md`](ssi.md) | open-questions doc, Tests 1–22, `docs/ssi_validation/`, `macro_intelligence/analysis/ssi_validation/`, `src/sentiment_superindex/`, CFTC reports, config, data, tests, API/UI | 2026-09-03 |
| Macro intelligence (Runic) | [`macro_intelligence.md`](macro_intelligence.md) | combos A–G, regime engine + v2 shadow, macro data pulls, nightly briefing, `macro_intelligence/CONFIG.yaml`, the CFTC scripts, `testing/macro_th_exp/` | 2026-09-03 |
| Conviction engine | [`conviction_engine.md`](conviction_engine.md) | the four spec documents and which parts of them are superseded, `src/conviction_engine/`, P/E-history paths, `conviction_store/`, tests, the five most-misremembered claims | 2026-09-03 |
| Portfolio page | [`portfolio_page.md`](portfolio_page.md) | axioms and the five Asks, endpoint map, `src/portfolio_nav/`, both sizing engines, Ahil's workbooks, what is blocked and by whom | 2026-09-03 |

**Not yet mapped:** `ai_analyst`, `signals_master_spec`, `chat_ques`,
`ssi_and_conviction`. Their feature hubs carry the decisions ledger and open
questions; what is missing is the per-file "where does this live and is it still
true" layer. Add one when a feature starts costing re-searches.

## Adding a map

Name it `<feature>.md`, matching the `docs/instruction_docs/<feature>/` slug
where one exists. Keep these sections:

1. **Read order** — the 3–4 files to open first, and the conflict rule saying which wins.
2. **Spec sources** — what was asked, and by whom.
3. **Status docs** — with a trust column. Say plainly which are stale.
4. **Per-unit map** — test / task → doc → module → latest artifact → freshness.
5. **Artifacts** — location plus the naming convention.
6. **Code, scripts, config, data, tests, serving surface.**
7. **Traps** — the mis-diagnoses and lookalike-but-different series that cost a day.
8. **Coordinates outside the repo** — chat resume ids, sheet rows, mail thread ids.

Freshness and trust columns are the point of these files. A map that only lists
paths saves one `find`; a map that says *which* artifact is still true saves a
re-run.

## Keeping them honest

Every path must be **repo-root-relative**. Never write a bare filename that
leans on a heading for its directory — nobody can paste it and the verifier
cannot check it.

```bash
.venv/bin/python scripts/asset_map_verify.py
```

`scripts/asset_map_verify.py` extracts every path-shaped reference from each map
and asserts it resolves. It understands globs, `{a,b}` brace lists, the `NN_` /
`YYYYMMDD` naming conventions, `file.py:123` line anchors (checked against the
file's length), and markdown links relative to the map itself. It ignores prose
that merely contains a slash, API routes such as `/ssi/summary`, and shell
commands whose arguments all resolve. Paths outside this repo are reported but
do not fail — they are machine-specific.

`tests/test_asset_map_paths.py` runs the same check in CI, so a moved file
breaks the build rather than the next reader.

## Syncing a map

```bash
.venv/bin/python scripts/asset_map_sync.py
```

Reports drift and edits nothing: broken paths, artifacts superseded by a newer
dated sibling, job-status and dev-to-prod entries logged since the map's
`**Last verified:**` date (ranked by whether they touch a path this map owns),
coverage gaps, and the map's age.

Run it through the **`/sync-asset-map`** skill rather than alone — the script
finds drift, but deciding what the drift *means* for a freshness label is a
judgement call that belongs with the user.

Mark a deliberately-old citation — an artifact kept as evidence, a superseded
report named so nobody quotes it — with `<!-- pin -->` anywhere in its block,
and it stops being reported as drift.

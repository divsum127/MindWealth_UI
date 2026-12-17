# ssi_and_conviction — feature hub

> Everything known about this feature: what we were told, what we decided, what
> is still open, and which chat did the work.
>
> Sections between the generated markers are rebuilt by
> `scripts/memory_sync.py`. **Everything below "Decisions ledger" is yours** —
> the sync never touches it.

<!-- MEMORY:BEGIN generated — rewritten by scripts/memory_sync.py -->
## Spec sources

| File | Type | Modified |
|---|---|---|
| `docs/instruction_docs/ssi_and_conviction_updates/Fundamental Agent Update July 2026.pdf` | pdf | 2026-07-26 |
| `docs/instruction_docs/ssi_and_conviction_updates/FUNDAMENTAL_AGENT_UPDATE_JULY_2026_STATUS.md` | md | 2026-07-26 |

## Mail threads

_No mail threads classified into this feature yet._

## Claude chats

_No chats classified into this feature yet._

## Calls, meetings & messages

| Date | Channel | Record | Open actions here | Mentions here |
|---|---|---|---|---|
| 2026-11-07 | whatsapp | `docs/memory/conversations/2026-11-07_whatsapp_rohit.md` | — | 0 |

_Full list and quotes: `docs/memory/CONVERSATIONS.md`._

## Owed to prod

_Nothing pending for prod._

## Job status entries (1)

| Date | Status | Entry | Anchor |
|---|---|---|---|
| 2026-07-22 | SUCCESSFUL | **Fundamental Agent Update July 2026 — conviction engine P1/P2/P3** —  | `docs/mindwealth_ui_job_status.md#L3003` |
<!-- MEMORY:END generated -->

## Decisions ledger

Every row needs a source. `msg:<id>` points at a mail in `index.jsonl`;
`call`/`doc` are fine too, as long as the origin is named.

| Date | Decision | Source | Code ref |
|---|---|---|---|
| 2026-12-06 | **SSI rows are stamped with the close they use** (nightly 04:00 ET → previous NYSE session; Layer 4 live block on that session), **COT inputs follow the real CFTC release calendar** (holiday weeks; misses counted from releases actually due), CNN intraday "current" score no longer cached. Full rebuild 2015 → 4 Dec on dev. Divyanshu approved the score-changing fixes that need no Rohit call | Divyanshu in chat, 6 Dec; Rohit 30 Nov decision 6 (COT public at the close) | `positioning.py` `latest_completed_session`; `staleness.py` `COT_SERIES_KEYS`; `cnn_fear_greed.py` |
| 2026-12-02 | **SSI uses VXTS = VIX3M ÷ VIX everywhere; below 1 = backwardation.** Reciprocal VIX/VIX3M retired; vote cuts inverted exactly, score is plain z. Dev only | WhatsApp 2 Dec 14:36 (via user paste) | `yahoo_inputs.py` `vix_ratio_series`; `SSI_CONFIG.yaml` |
| 2026-11-24 | **HYG/LQD scores its 4-week change; CNN F&G and VIX/VIX3M are plain z (bands removed).** Layer 2 hyg_lqd = 20-session % change of the ratio (fall = long); CNN and VIX/VIX3M z on rolling 5y, ±3 cap, VIX/VIX3M sign-flipped (backwardation = long). 20 Nov SSI 14.4 -> 8.0th pct; 23 Nov 19.5th. History rebuilt; long-day stats not degraded. Dev only; Rohit to be told | user OK 24 Nov ("yes for 1, 2, 4") after /refer found no Rohit ruling; consistent with his 19 Oct item 19 ("Define band ... or remove it") and 12 Oct Q15 / 21 Oct item 3 | `data/pull_all.py`; `engine/superindex.py` `BAND_MAPPED_KEYS`, `SIGN_FLIPPED_KEYS`, `normalize_component` |
| 2026-11-24 | **SKEW stays information only; high reading labelled complacency / risk-off prone.** Rohit: "cboe skew (per my email) has to be reinterpreted" = item 22. Reverts the row below the same day | WhatsApp 24 Nov 09:37 (via user paste); `msg:1a15219575d24279` item 22 | `SSI_CONFIG.yaml` `info_only_inputs`; `superindex.py` `_info_only_component` |
| 2026-11-24 | **/ssi/summary posture = engine long/short (level OR 5y pct), not level only.** Runic SSI panel read NEUTRAL while long was active | WhatsApp 24 Nov ("ssi once corrected will not be neutral") | `api/services/macro_service.py` `_ssi_signal_flags`, `_ssi_posture` |
| 2026-11-24 | ~~**High CBOE SKEW votes bearish (supersedes 5 Nov info-only).**~~ REVERTED same day. Back in the Layer 2 score at 10% (others 20/20/20/15/15), unflipped, no tally vote (`score_only_inputs`). 20 Nov 8.0 -> 9.6th; 23 Nov 20.8th, long leg off. Back-test: no measured edge (long 12w +5.17 -> +5.05%); applied on the user's instruction | WhatsApp 6 Nov 01:29 ("160.5 shd be cmplacency reading"); user 24 Nov "Apply bearish vote" | `SSI_CONFIG.yaml` `score_only_inputs`; `superindex.py` `SIGN_FLIPPED_KEYS`; `layer2.py` `evaluate_layer2_gates` |
| 2026-11-23 | **NAAIM and AAII read from StockCharts.** `!NAAIM` restored NAAIM after 96 days (18 Nov 51.22; 26 Aug-4 Nov backfilled from the StockCharts chart, tagged approximate). `!AAIIBULL`/`!AAIIBEAR` are the AAII fallback (19 Nov -8.90 = aaii.com). Item 12 interim rule now dormant; re-applies if NAAIM misses two releases | WhatsApp 23 Nov 2026 ("you still havent told me if you have tested the aaii data form stockcharts"); 12 Oct item 12/14 | `src/sentiment_superindex/data/{stockcharts,naaim_pull,aaii_pull}.py` |
| 2026-11-23 | **SSI reaches the Claude nightly report.** The REGIME CONTEXT block now carries SSI score, 5y percentile, long/short, multiplier and as-of date; "Not provided" only when positioning.json is missing | WhatsApp 12 and 17 Nov ("SSI: Not provided — proceeding without regime modifier" / "this issue has been there for two months") | core `send_email.py` `_format_ssi_block`; `constant.py` §9A |
| 2026-11-23 | **One SSI multiplier on every page:** macro reads the gate `ssi_multiplier`, not the long leg's size | phone audit (Regime Grid 1.00x vs card 0.80x) | `src/macro_intelligence/output/json_writer.py` `read_ssi_multiplier` |
| 2026-11-07 | **Rules a–e: fewer than 8 episodes never fails.** "i dont ant to fail if its <8. even 3 ill take it and would like to see analog output and flag it ... ive given this feedbacka few times." Rule (a) is now ≥ 3 graded episodes; 3–7 pass with a LOW-N flag and the episode list shown. Supersedes the 9 Oct "≥ ~8" and the 15 Oct 3a "at least 8 before validated". The 6 Aug 5-episode floor for showing a hit-rate % stays. **Never apply the 8 bar again.** | WhatsApp 7 Nov 2026 00:42 (`docs/memory/conversations/2026-11-07_whatsapp_rohit.md`) | `cftc_netoi_rerun.py` `MIN_EPISODES=3` / `LOW_N_EPISODES=8` / `rule_a`; `engine/episodes.py` `VALIDATED_MIN_EPISODES=3`, `LOW_N_EPISODES`; `combo_metadata.py` `low_n_flag`; `scripts/cot_item8_rerun.py` |
| 2026-07-22 | **Missing P/E now means a neutral tax, not the worst case.** `daily_update` nulls `pe_ttm` / `pe_percentile_20y` when EPS ≤ 0 instead of applying the −2 penalty — a missing number was being read as a bad number | doc: `FUNDAMENTAL_AGENT_UPDATE_JULY_2026_STATUS.md` P1 | `src/conviction_engine/engine.py` |
| 2026-07-22 | P/E and FCF fall back through **explicit cascades** rather than failing to zero: EPS via `trailingEps` → net income TTM / shares; FCF via annual `freeCashflow` → TTM cashflow sum → OCF − \|capex\| | doc: same, P1 | `src/conviction_engine/fundamentals_enriched.py` |
| 2026-07-22 | **Agent-backed BQ dimensions are off by default** (`CONVICTION_RUN_AGENT_DIMS=1` + `ANTHROPIC_API_KEY` to enable), and an agent answer below 0.7 confidence scores 0. A model outage cannot silently move a conviction score | doc: same, P2 | `src/conviction_engine/agent_dims.py` |
| 2026-07-22 | FD sizing applies **once**, in `verdict_for_buy` — the double `fd_sizing_adj` multiplier was removed | doc: same, P2 | `src/conviction_engine/fd_votes.py`, `scoring.py` |
| 2026-07-22 | **Spec asked for PostgreSQL; we shipped SQLite** (`conviction_aux.db`) to match the existing macro/SSI pattern. Prod can mirror the DDL to Postgres if it ever needs to | doc: same, P3 note | `src/conviction_engine/db/schema.sql` |
| 2026-07-22 | Divergence `days_below_high` bootstraps from price history on the first full recalc rather than starting at zero, so the signal is live from day one (PYPL bootstrapped to 259) | doc: same, P1 | `src/conviction_engine/divergence.py` |
| 2026-11-05 | **CBOE SKEW is information only.** Out of the Layer 2 score and the tally; the other five renormalised /0.90 (2/9, 2/9, 2/9, 1/6, 1/6); row kept, reads "tail-hedging demand high/low/normal". Dev only | `msg:1a15219575d24279` item 22 | `macro_intelligence/SSI_CONFIG.yaml` `info_only_inputs`; `src/sentiment_superindex/engine/{superindex,layer2}.py` |
| 2026-11-05 | **Daily, weekly and total SSI are separate variables.** daily = Layer 2; weekly = Layers 1+3 at 40:25; total = `ssi_level`. Stored in `ssi.db`, served by `/macro/ssi/summary` and `/history`, exported by `export_ssi_history_csv.py`. Signals still read the total only | Rohit message forwarded 5 Nov 2026; framing from `msg:1a15219575d24279` item 23 | `superindex.py` `split_scores`; `positioning.py`; `db/connection.py` |
| 2026-11-05 | **Item 18 is a display issue, not a double shrink.** Layer 1's score is the renormalised mean over 75%; the composite applies 0.40 x 0.75 once. Not changed | audit 5 Nov; `msg:1a15219575d24279` item 18 | `superindex.py` `_weighted_layer_score`, `build_superindex` |
| 2026-11-05 | **Item 21 needs no code change.** The live short signal has no Real Money gate (level ≥ 0.85 or 5y pct ≥ 85); the RM > 75th rule is only in Rohit's April file | audit 5 Nov | `positioning.py:337-338` |

## Open questions

`status`: `NOT_ASKED` (we owe Rohit the question) · `ASKED` (sent, waiting) ·
`ANSWERED` (fill the answer source). This table is the "what is communicated,
what is not" ledger — keep it honest.

| # | Question | Asked on | Channel | Status | Answer source |
|---|---|---|---|---|---|
| 1 | **Section 6 UI navigation is Parth's, in the Nuxt repo**: drawer "Full FS view →" `/fs-depth`, signal-row "BQ drill" → drawer BQ tab, signal-row "FS page →" `/fs`. Backend and `bq_components` persistence are done | 2026-07-22 | doc `FUNDAMENTAL_AGENT_UPDATE_JULY_2026_STATUS.md` P4 | NOT_ASKED — frontend owner, not blocked on us | — |
| 2 | **`ceo_start_date` is not populated** in `conviction_store`, so CEO-quality TSR scoring cannot run properly on established CEOs. Source would be SEC DEF14A. Is it worth the ingest? | 2026-07-22 | doc, §Remaining / follow-up item 2 | NOT_ASKED | — |
| 3 | **Should the agent dimensions run on a schedule?** An optional quarterly cron with `CONVICTION_RUN_AGENT_DIMS=1` would blend moat / macro / reinvestment / CEO. Today they never run in production | 2026-07-22 | doc, §Remaining / follow-up item 3 | NOT_ASKED | — |
| 4 | **This feature is nearly invisible to the memory layer** — 1 mail thread, 1 job entry, 0 chats classify here, because the July 2026 work was logged under `conviction_engine` and `macro_intelligence`. Either widen the keywords again, or fold this hub into `conviction_engine_issues` | 2026-09-03 | internal | NOT_ASKED — ours to decide; kept separate per the user's call on 2026-09-03 | — |
| 5 | **Item 18:** composite is 0.40 x 0.75 x 0.059 (one shrink, per item 14). Your 0.40 x 0.059 would remove the shrink (history: 3 signal days flip). Keep one shrink and fix the display? | — | `msg:1a15219575d24279` | NOT_ASKED | — |
| 6 | **Item 19 bands:** "define band or remove it". Removing CNN/VIX bands for plain z moves 44/48 long and 60/59 short days, short episodes 71 → 78. Define or remove? | — | `msg:1a15219575d24279` | ANSWERED — removed on dev 24 Nov on the user's OK; tell Rohit (W30 reply) | user 24 Nov |
| 7 | **Item 17 tally:** you describe the tally as gating long/short signals; live code uses it only for sizing. Gating would cut long days 626 → 467. Add the gate, or keep it sizing-only? | — | `msg:1a15219575d24279` | NOT_ASKED | — |
| 8 | **Layer 3 COT on net/OI, 3y:** applied to Runic on 4 Nov; the SSI z still uses raw net over 5y. Switching moves short days 340 → 412 (85 on, 13 off). Apply to SSI too, and on z or on percentile? | — | `msg:1a18b71f3740dbaa` | NOT_ASKED — tied to the macro hub's Q28 (drop RM?) | — |
| 9 | **Credit label 300 vs 350bp** (21 Oct #2): code cuts at 300, your April file at 350. Layer 4 display only | — | `msg:1a15d43d2b1cf941`; `regime_block.py:69-77` | NOT_ASKED — same as macro hub Q20 | — |
| 10 | **HYG/LQD in Layer 2 is the price-ratio level** (92nd pct on 20 Nov, votes risk-on in a selloff because the ratio trends with rates). Your Q15 list names the 4-week change. Switch? On 20 Nov SSI goes 14.3 -> 12.1 pct; with plain-z CNN/VIX (Q6) 8.0 | 2026-11-23 | draft reply 23 Nov | ANSWERED — switched on dev 24 Nov on the user's OK; tell Rohit (W30 reply) | user 24 Nov |
| 11 | **Layer 3 COT reads +0.66 on 20 Nov** (FM net 86th pct, RM-FM divergence 5.7th pct read as liquidity exit per item 10; positions of Tue 17 Nov). Correct per spec, but it alone lifts SSI from 9.4 to 14.3 pct. Keep as is? 24 Nov update: after Q1/Q2, Layer 3 at its 93rd pct; without it 20 Nov = 5.7th. Asked as keep-summed vs design 4 veto | 2026-11-23 | W30 reply 24 Nov (not sent) | NOT_ASKED | — |
| 12 | **SKEW direction** (6 Nov WhatsApp: high SKEW = complacency, risk-off prone) vs 19 Oct item 22 (information only). Undecided: keep info-only with a complacency label, or let high SKEW vote bearish? 24 Nov: bearish vote applied (score-only, 10%) | 2026-11-06 | WhatsApp | ANSWERED — Rohit 24 Nov "per my email": information only with a complacency reading (bearish score tried and reverted) | WhatsApp 24 Nov 09:37 |
| 13 | **Item 23 result: adopt design 4 for longs?** (Layer 1 strategic, Layer 2 timing gate, Layer 3 only a veto): 12 episodes since 2015, 4w up 75% vs 66.6% base, 12w 83% vs 73%, +8.3% vs +2.9%. No design has a short edge; shorts stay flags | 2026-11-23 | draft reply 23 Nov | NOT_ASKED | — |

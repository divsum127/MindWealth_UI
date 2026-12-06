# Backtests invalidated by the CNN F&G and HY OAS fixes — agree this list before re-running

**Date:** 2026-08-17
**Requested by:** Rohit, 6 Aug 2026 — *"every SSI backtest predating these fixes is stale, and nothing gets signed off a grid run on the old data. Before re-running: send me the LIST of which backtests are affected and who owns each. I'd rather agree the list than discover halfway through that two of you re-ran the same grid."*

## Read this first — the order was not followed

Six grids were re-run on **7 and 12 Aug, before this list existed**. That is the duplication risk Rohit named, so they are marked ⚠️ below rather than quietly listed as done. Nothing further gets re-run until this list is agreed.

## What changed, and what it touches

| Fix | Date | What moved | Which SSI inputs are affected |
|---|---|---|---|
| **CNN Fear & Greed** — crypto-index contamination removed; window extended to Jul 2020 via API and May 2012–Jul 2020 via Wayback reconstruction | 2026-08 | **Layer 1 history changed for 2012–2020**, and **2012–2018 is populated for the first time** | `cnn_fg` (Layer 1) |
| **HY OAS** — 6,620 proxy rows replaced with real ICE BofA OAS; continuous real data from Dec 1996 | 2026-08 | ~~Layer 2 history changed~~ **CORRECTED — no SSI impact**; macro HY percentiles pre-2023 changed | ~~`hyg_lqd` (Layer 2)~~, macro `HY` variable, Combos A/B/F/G legs |
| Residual gaps disclosed, not fixed | — | CNN Jan 2011–May 2012 (~16 months) has no verifiable snapshot; 7 HY bond-holiday dates still on proxy | — |

**Rule of thumb:** any test whose signal path includes `cnn_fg`, or that scores against a pre-2023 HY percentile, is stale from *these two* fixes. See the 2026-09-03 amendment below for three further invalidation events that this list predates.

> ### ⚠️ Correction — 2026-09-03: the `hyg_lqd` bucket was wrong
>
> This document treated SSI's `hyg_lqd` as the same series as the ICE BofA HY OAS that was
> re-based in August. **They are two different things and share no code path.**
>
> * SSI's `hyg_lqd` is a **Yahoo ETF price ratio** — HYG close ÷ LQD close
>   (`src/sentiment_superindex/data/yahoo_inputs.py:15`). No OAS anywhere in it.
> * ICE BofA HY OAS is consumed only under `src/macro_intelligence/` — the macro `HY` variable
>   and the Combo A/B/F/G legs.
>
> So Tests 08, 10, 20 and 22 were **not** made stale by the HY OAS fix. They were listed under a
> heading that does not apply. The macro-side rows in the third table are unaffected by this
> correction and stand as written.
>
> This does not put those four tests in the clear — the 2026-09-03 amendment below invalidates
> Tests 10, 20 and 22 for a *different* and real reason (the breadth backfill). Test 08 is
> genuinely clean of both.

## The list

Owner column reflects who ran it last. **Status is as of 2026-08-17.**

### Affected — must re-run (Layer 1 via `cnn_fg`)

| # | Test | Owner | Status |
|---|---|---|---|
| 01 | Long threshold sweep | Divyanshu | **STALE — not re-run.** Scores the composite, which includes `cnn_fg` |
| 02 | Short threshold sweep | Divyanshu | **STALE — not re-run** |
| 05 | TP/SL optimization | Divyanshu | **STALE — not re-run.** Entries come from composite thresholds |
| 06 | CNN Fear & Greed | Divyanshu | **STALE — must re-run.** This is the test *of* the fixed input |
| 09 | Z-score vs percentile | Divyanshu | **STALE — not re-run.** Normalisation compared across Layer 1 inputs |
| 12 | Bollinger SSI | Divyanshu | **STALE — not re-run.** Bands computed on the composite series |
| 14 | Gross/net divergence | Divyanshu | **STALE — not re-run** |
| 21 | Staleness decay | Divyanshu | ⚠️ **RE-RUN 7 Aug, before this list.** Includes `cnn_fg` age buckets — result stands but the ordering was wrong |

### Affected — must re-run (Layer 2 via `hyg_lqd`)

| # | Test | Owner | Status |
|---|---|---|---|
| 08 | HYG/LQD widening | Divyanshu | **STALE — must re-run.** This is the test *of* the changed input |
| 10 | Layer 2 confirmation | Divyanshu | **STALE — superseded by 22, which was itself re-run early (see below)** |
| 20 | Layer 2 z-score sweep | Divyanshu | **STALE — superseded by 22** |
| 22 | Layer 2 gate 2-D grid | Divyanshu | ⚠️ **RE-RUN 11–12 Aug, before this list.** 6-gate joint sweep includes `hyg_lqd`; **pending Rohit's decision** on keep/tighten/demote |

### Affected — macro side (pre-2023 HY percentiles)

| Item | Owner | Status |
|---|---|---|
| Combo B HY dual-leg tests (`tests/test_combo_b_hy_dual.py`, Oct 2022 fixture) | Divyanshu | **REVIEW** — fixtures encode HY values that were proxy-derived |
| Combos A / F / G HY legs in the 291-combo discovery outputs | Divyanshu | **STALE** — discovery ran on the proxy panel |
| D1 regime bucket series | Divyanshu | **REGENERATED 17 Aug as v1.2** (also picks up the B-above-C priority change) |
| Macro regime v2 experiment report | Divyanshu | **REVIEW** — HY percentile inputs changed pre-2023 |

### Not affected by these two fixes

| # | Test | Why not |
|---|---|---|
| 03 | Squeeze grid | CFTC-only inputs. ⚠️ Re-run 7 and 11 Aug anyway (fresh CFTC data), so the result is current |
| 04 | Liquidity exit grid | CFTC-only. ⚠️ Same — re-run 7 and 11 Aug |
| 07 | DBMF beta | DBMF/SPY only, 2019+ |
| 11 | VIX regime multiplier | VIX only — but see the VXTS convention note in `docs/rohit_6aug_answers_2026-08-17.md` §8 |
| 13 | Stochastic McClellan | Breadth only |
| 15 | SBI short signal | Breadth only. ⚠️ Re-run 12 Aug; returned n=0 for an unrelated C++ environment reason |
| 17 | TrendPulse deterioration | Signal-side, not SSI composite |
| 18 | COT FM long gate | CFTC only. ⚠️ Re-run 7 Aug |
| 19 | VIX/FM washout | VIX + CFTC only |

## Tally

| Bucket | Count |
|---|---|
| Stale, **not** yet re-run | 11 |
| ⚠️ Re-run before this list existed (7/12 Aug) | 6 |
| Regenerated 17 Aug | 1 |
| Needs review rather than a full re-run | 3 |
| Confirmed unaffected | 9 |

## Proposed re-run order (awaiting agreement)

1. **06 CNN F&G** and **08 HYG/LQD** first — they are the tests of the two changed inputs, so everything downstream depends on their verdicts.
2. Then the composite-threshold family: **01, 02, 05, 09, 12, 14**.
3. Then **10 / 20 / 22** as one Layer 2 pass, rather than three overlapping sweeps.
4. Macro side last: Combo A/B/F/G HY legs and the 291-combo discovery panel.

Nothing in steps 2–4 starts until Rohit agrees the list, so two people cannot re-run the same grid.

---

## Amendment — 2026-09-03: three further invalidation events

This list was written on 2026-08-17 and covers two fixes. Three more have landed since, and each
moves inputs that tests below are scored on. **The re-run order above is superseded by the one at
the end of this amendment.**

| # | Event | Date | What moved |
|---|---|---|---|
| 3 | **CFTC unit-basis restatement** | 2026-08-24/25 | The published FM/RM series is no longer read off the CFTC `S&P 500 Consolidated` line, which changed definition on 2023-05-02 (before: `E-mini/5 + big`; after: `E-mini + micro/10`). It is now summed from the component contract lines at notional weights (`cftc.unit_basis: emini_equivalent`). The series is continuous, starts 2006-06-13 rather than 2010-06-15, and every pre-2023 value is 5× its old published level. **Every rolling FM/RM percentile that spans the seam changed.** |
| 4 | **S&P 500 breadth backfill** | 2026-09-03 | `pct_above_200dma` went from 1,643 rows starting **2020-01-02** to 3,186 starting **2014-01-02**; `nh_nl_ratio` gained 251 rows back to 2014-01-02; `mcclellan_oscillator` kept its row count but lost 16 exact-zero artefacts (missing `net_advances` had been `fillna(0)`-ed straight into the EMA) and its overlapping values moved by a mean of 0.39. **Layer 2 ran on 5 of 6 signals for every date before 2020 and now runs on 6.** |
| 5 | **`margin_debt` quarantined** | 2026-09-03 | The pull was returning FRED `MDSP` — *mortgage* debt service as a share of disposable income, quarterly — under the name `margin_debt`, because the primary id `BOGZFL224066003Q` 404s on every run and the failure was swallowed. It is not scored in the SSI, but Test 21's `margin_debt` row was computed on it. |

### Revised status, superseding the tables above

| # | Test | Now stale via | Verdict |
|---|---|---|---|
| 01, 02 | Threshold sweeps | `cnn_fg` + breadth (composite spans Layer 2) | **STALE** — unchanged verdict, one more reason |
| 03, 04 | SQUEEZE / LIQUIDITY EXIT grids | **CFTC restatement** | **STALE.** Previously listed "not affected". Every cell is a rolling FM/RM percentile across the 2023 seam. Sign-off is held anyway, so nothing was wired on them |
| 05, 09, 12, 14 | Composite-threshold family | `cnn_fg` + breadth | **STALE** — unchanged |
| 06 | CNN Fear & Greed | `cnn_fg` | **STALE — and never actually re-run.** The 12 Aug artifact is byte-identical to the 7 Aug one across all four rules; it did not ingest the backfill |
| 08 | HYG/LQD widening | — | **CLEAN.** Yahoo ETF ratio only; unaffected by the HY OAS fix (see correction above), the CFTC restatement, and the breadth backfill |
| 10, 20, 22 | Layer 2 family | **breadth backfill** | **STALE.** Not for the `hyg_lqd` reason originally given — because `pct_above_200dma` did not exist before 2020 in the data these swept, and `nh_nl_ratio`/`mcclellan` values moved |
| 13 | Stochastic McClellan | **breadth backfill** | **STALE.** Previously "not affected" — it is breadth-only, which is exactly what moved |
| 18, 19 | COT FM gate / VIX-FM washout | **CFTC restatement** | **STALE.** Previously "not affected" |
| 21 | Staleness decay | breadth + `margin_debt` | **STALE**, and its `margin_debt` row is **VOID** — computed on mortgage debt service, not margin debt |
| 07, 11, 17 | DBMF / VIX multiplier / TrendPulse | — | **CLEAN** |
| 15 | SBI short signal | — | **VOID, not clean.** The n=0 result came from running the 3.12 `.venv` against a `cpython-310` `.so` (import resolved to an empty namespace package, 0 symbols, no error raised) and a missing `data.initialize_data()`. Both fixed 2026-09-03; the test has to be re-run before it means anything |

### Revised tally

| Bucket | Count |
|---|---|
| Stale, must re-run | 16 |
| Clean | 4 |
| Void pending a re-run | 1 (Test 15) |
| Void result inside an otherwise stale test | 1 (Test 21 `margin_debt` row) |

### Revised re-run order

0. **`scripts/rebuild_ssi_history.py`** first, always. Every test below scores against `ssi.db`,
   and until it is rebuilt the stored series is a 2026-07-21 vintage that predates all five
   events. Re-running a grid before the rebuild just produces a fifth vintage.
1. **06 CNN F&G** — the test of the input that never consumed its own backfill.
2. **13** and the Layer 2 family **10 / 20 / 22** as one breadth pass.
3. The composite-threshold family: **01, 02, 05, 09, 12, 14**.
4. The CFTC family on the restated series: **03, 04, 18, 19**. Sign-off on 03/04 is held by
   Rohit sir and stays held — this re-run is to make the numbers current, not to re-open it.
5. **21** staleness decay, once the inputs beneath it stop moving.
6. **15 SBI**, which is independent of the SSI inputs and can run in parallel with any of the above.
7. Macro side last: Combo A/B/F/G HY legs and the 291-combo discovery panel.

The agreement Rohit sir asked for on 6 Aug still has not been given, and this amendment widens
the list rather than narrowing it. Steps 1-7 are proposed, not started.

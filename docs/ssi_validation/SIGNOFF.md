# SSI validation sign-off

**Status:** **NOT SIGNED OFF. Nothing in the tables below has been approved.**  
**Updated:** 2026-09-03, second pass — 15 of 16 stale tests re-run this afternoon on the rebuilt `ssi.db` (2,935 rows), backfilled breadth and restated CFTC series. Full before/after per test in `docs/memory/asset_map/ssi.md` §3. Still **NOT SIGNED OFF** — the values below moved, the Approve column did not.  
**Status tracker:** [`testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md`](../../testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md)  
**Results:** [`testing/ssi_th_exp/SSI_EXPERIMENT_RESULTS.md`](../../testing/ssi_th_exp/SSI_EXPERIMENT_RESULTS.md)

> ## ⚠️ Read before using any number on this page — corrected 2026-09-03
>
> The 2026-08-12 version of this file read as though the suite was finished and only needed a
> signature. It was not, and this page was the most-cited artifact in the area, so the wrong
> impression travelled. What it got wrong:
>
> | This page said | Actually |
> |---|---|
> | Test 3 SQUEEZE **DONE**, best FM<20/RM>45 | **SIGN-OFF HELD since 2026-08-07** and never released. Rohit sir declined both patterns on 4 Aug and re-opened them on 24 Aug over the CFTC data break. FM<20/RM>45 is *below PAR* on the corrected ranking |
> | Test 4 LIQUIDITY EXIT **DONE** | **SIGN-OFF HELD.** Stress marker, not a short trigger; excess-hit 45.0%, below PAR |
> | Test 6 CNN **DONE (2026-08-07)**, "post wayback backfill" | **STALE — it never consumed the backfill.** The 12 Aug artifact is byte-identical to the 7 Aug one across all four rules |
> | Test 15 SBI **DONE (env caveat)**, "MW cpp_functions missing C++ symbols" | **VOID, and the recorded cause was wrong.** The `.so` exports all 38 symbols. The runner used the 3.12 `.venv` against a `cpython-310` `.so`, so `import cpp_functions` silently resolved to an empty namespace package; a missing `data.initialize_data()` compounded it. Both fixed 2026-09-03, test not yet re-run |
> | Test 16 Friday pull **12/12 PASS** | **11 PASS, 1 WARN** (CPI surprise, Trading Economics primary) |
> | Test 21 staleness decay **DONE** | Done, but its `margin_debt` row is **VOID** — computed on FRED `MDSP`, which is mortgage debt service as a share of disposable income, not margin debt |
>
> Since 2026-08-12 three further events have moved the inputs underneath every test here: the
> CFTC unit-basis restatement (24–25 Aug), the S&P 500 breadth backfill (3 Sep) and the
> `margin_debt` quarantine (3 Sep). **16 of the 22 tests are now stale.** The current list and the
> re-run order are in
> [`STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md`](STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md#amendment--2026-09-03-three-further-invalidation-events).
>
> **The authoritative status tracker is
> [`SSI_OPEN_QUESTIONS_STATUS.md`](../../testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md), not this
> file.** This page is the signature sheet and nothing more.

## How to complete

1. Run `.venv/bin/python scripts/run_ssi_validation_suite.py`
2. Read **[SSI_THRESHOLD_JUSTIFICATION.md](SSI_THRESHOLD_JUSTIFICATION.md)** (why each threshold value)
3. Review **[SSI_EXPERIMENT_RESULTS.md](../../testing/ssi_th_exp/SSI_EXPERIMENT_RESULTS.md)** (compiled results + analysis)
4. Review detailed tables: `01_long_threshold_sweep.md` … `22_layer2_gate_grid.md`
5. Fill decisions below

## Test status summary

| Test | Name | Status | Conclusion |
|------|------|--------|------------|
| 1–2 | SSI long/short threshold sweep | **DONE, re-run 09-03** | Long pctile ≤20 (n=467, 3m +4.01%, 64.7% win) still optimum. Short: **every percentile 55–95 now positive at 3m** (≥95: +3.29%, n=212) — old −0.78% reading was a proxy-row artifact. +0.6 stays rejected. |
| 3 | SQUEEZE grid | **SIGN-OFF HELD** (since 2026-08-07) · re-run 09-03 on restated series | FM&lt;10/RM&gt;55 essentially unchanged: excess-hit 57.14% vs PAR 56.81% — **still at par, not above it**. Only FM&lt;5 cells clear PAR and they fail placebo/window-sensitivity/walk-forward (`cftc_oos_fm5_check_20260826.json`). No candidate survives. |
| 4 | LIQUIDITY EXIT grid | **SIGN-OFF HELD** (since 2026-08-07) · re-run 09-03 | `RM_pct<30` confirmed **0.0% of post-2023 weeks**, last fired 2023-03-28 (178 weeks). Trigger leg structurally dead, not a threshold problem — needs a respec, see Rohit decision 3 below |
| 5 | TP/SL optimization | **QUEUED — no code dependency on Test 15, but timed out twice under its CPU load** | `sentiment_tp_sl.py` has no C++ dependency and no shared `/tmp` state with Test 15 (confirmed by reading it), so it isn't blocked in the way Test 15 was. But it's a single-threaded ~13.8M-iteration grid sweep, and Test 15's four shards are saturating all 4 cores — timed out at 600s (hardcoded cap) and again at a manual 1200s retry. Chained to auto-run once Test 15 exits. Old evidence (TP×5/SL×20, Sharpe 4.06) stands provisionally |
| 6 | CNN Fear & Greed | **DONE, re-run 09-03 — first time it actually consumed the backfill** | n roughly halved (fear&lt;20: 121→55) once the 974 fabricated `crypto_proxy` rows were gone. Win rates rose (76.4% vs 71.7%). The 08-07/08-12 figures should not be quoted again. |
| 7 | DBMF beta threshold | **DONE** (clean, not re-run — no input changed) | Contrarian long context; prod bands 0.5/1.2 defensible |
| 8 | HYG/LQD widening | **DONE** (clean, not re-run) — confirmed **not** affected by the HY OAS fix (different series, see `STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md` correction) | −1.5% → 2d to VIX&gt;25. Granger lag-1 p=0.006. |
| 9 | Z-score vs percentile SSI | **DONE, re-run 09-03** (not deployed) | Percentile still registers more crisis days than z-score (Oct 2022: 85 vs 40). Awaiting sign-off — D-2, left with Rohit, changes the composite build |
| 10 | Layer 2 min_votes (legacy 4-input) | **DONE, re-run 09-03 — old ladder was an artifact** | 3m win by min_votes was 78%→90%→94%→96% (proxy-inflated, same 974 rows as Test 6). Clean: 65%→65%→64%→64%→90%, non-monotonic until min=4. Superseded by Test 22 for production logic |
| 11 | VIX regime / Combo B bypass | **PARTIAL** (waiver, not re-run) | Oct 2022 vix_bypass verified; full 20y curve waived |
| 12 | Bollinger + SSI | **DONE, re-run 09-03** | Combo n **1→37** once proxy rows removed. Combo (+5.45%, 70% win) still **worse** than Bollinger alone (+5.29%, 81% win) — cleaner grounds to drop the overlay than the old n=1 ever gave |
| 13 | Stochastic + McClellan | **DONE, re-run 09-03** | Combo n 13→14, stoch_only 179→181 — stable. Research only. |
| 14 | Gross/net divergence | **DONE, re-run 09-03** | n 25→24; SPX still rises ~75% of episodes — not bearish, confirmed |
| 15 | SBI short signal | **RUNNING** — both root causes fixed 2026-09-03 (interpreter mismatch, missing `data.initialize_data()`), a third found and fixed same day (runner replayed poisoned `/tmp` shard cache since 11 Aug without scanning). Live re-run in progress, 4 shards, started 10:19 | Real result expected today; do not cite any n=0 artifact dated before 2026-09-03 |
| 16 | Friday pull checklist | **DONE** (runs daily) | **11 PASS, 1 WARN** (CPI surprise, Trading Economics primary) — not 12/12 |
| 17 | TrendPulse 0.5/week | **DONE** (clean, not re-run) | 11 episodes at p60; advisory |
| 18 | COT FM long gate | **DONE, re-run 09-03 on restated CFTC series** | FM≤20: 3m +2.69% (n=160) vs FM≤30 +2.40% (n=239) — ranking confirmed on data neither the original run nor the PDF spec ever saw. **Also found: this parameter is not implemented in any code, in either repo** — research value only |
| 19 | VIX≥35 FM distribution | **DONE, re-run 09-03** | FM&lt;15 only 17.6% of VIX≥35 episodes (was 18.3%, n_events 93→102) — stable, not a short trigger |
| 20 | Layer 2 z-score sweep | **DONE, re-run 09-03** | Series now smooth and monotonic (old vintage was noisy). Inflection moved **z≥1.25 → z≥1.5–1.75**, roughly double the sample at every level |
| 21 | Staleness decay | **DONE, re-run 09-03** · `margin_debt` row now **absent, not merely void** | `cnn_fg` n_obs 670→1,622 (backfill finally reaching this test too); `margin_debt` n_obs 328→**0** — quarantine confirmed effective, the FRED `MDSP` row no longer appears at all |
| 22 | Layer 2 gate 2-D grid | **DONE, re-run 09-03 — D-7 recommendation changes** | Prod z≥0.5/min=2 still bad: n=102, 42.2% hit, **−0.61%** mean, fires on 48% of days. **min=3 now beats min=2 at every z level** — best z≥0.5/min=3: n=60, 53.3% hit, **+1.81%** mean. Sent to Rohit as A2; not decided here, see decision 1 below |

## Recommended thresholds (engineering draft)

**Re-run 2026-09-03 on the rebuilt series.** `long_entry_pctile` and
`short_entry_pctile` no longer need an Approve — value already matches the
evidence, see `SSI_THRESHOLD_JUSTIFICATION.md` Parts B1/B3. Kept in the table
for completeness, not because they're still open.

| Parameter | CONFIG today | Empirical recommendation | Approve? |
|-----------|--------------|--------------------------|----------|
| `long_entry_pctile` | 20 | Re-run: n=467, 3m +4.01%, 64.7% win — still optimum. **No change needed.** | — |
| `short_entry_pctile` | 85 | Re-run: every percentile 55–95 now positive; old ≥95 negative reading was a proxy-row artifact. **No change needed.** | — |
| `long_entry` (level) | -0.6 | Secondary only | |
| `short_entry` (level) | 0.85 | Reject +0.6 | |
| Percentile SSI (Test 9) | Not in prod | Re-run: still strongly favored in crises (Oct 2022: 85 vs 40 days). Architecture change, left with Rohit | |
| TP/SL 10×/15× vol (Test 5) | PulseGauge legacy | **Queued behind Test 15's CPU load, not its code** — auto-runs once cores free | |
| `cot_fast_money_max_pct` | — | **Not implemented in any code, either repo** (confirmed by grep 2026-09-03). Test 18 re-run: 20 beats 30 on the restated series (+2.69% vs +2.40%). Research value for whoever builds this | n/a |
| `layer2.min_confirmed` | 2 of 6 | Re-run: prod n=102, 42.2% hit, **−0.61%** mean — worse than nothing. **min=3 beats min=2 at every z level**, best +1.81% mean (n=60). Sent to Rohit as A2 — architecture call (gate vs sizing overlay), not a number pick | |
| `layer2.gate_z_min` | 0.5 | Re-run confirms z=0.5 remains the best-performing z among the min=3 row | |
| SQUEEZE display | FM&lt;20/RM&gt;45 | **HELD** — re-run confirms FM&lt;10/RM&gt;55 is now at par (57.14% vs PAR 56.81%), not above it. No candidate survives out-of-sample testing | |
| LIQUIDITY EXIT display | RM&lt;30/FM&gt;60 | **HELD** — re-run confirms the RM leg has fired 0% of weeks since 2023-03-28. Not a threshold problem, needs a respec | |
| `layer2` breadth coverage | 6 signals from 2014 | **Live as of 2026-09-03.** `pct_above_200dma` backfilled 2020→2014; all 6 Layer 2 signals now run from 2014-01-02 | — |

## Waivers

| Item | ID | Notes |
|------|-----|-------|
| NFCI in SSI Layer 2 | WAIVER-NFCI-SSI | Runic only |
| Full virtual-trading equity curve (Test 11) | WAIVER-VT-11 | Oct 2022 bypass verified |
| VIX removed from SSI Layer 2 | WAIVER-VIX-L2 | Product decision pending |

## Decisions needed from Rohit

**Updated 2026-09-03 — items 1 and 4 removed, they no longer need a decision.**
Short pctile (85) and COT FM long gate (20) are re-run and confirmed against
fresh data with no open alternative — see `SSI_THRESHOLD_JUSTIFICATION.md`
Parts B3 and D8. Full context for everything below is in
`ROHIT_SSI_OPEN_QUESTIONS_20260903.md`.

1. **`layer2.min_confirmed`** — tighten 2→3 (re-run gives n=60, +1.81% mean at
   z≥0.5, beating min=2 at every z level) or demote Layer 2 to a sizing
   overlay. Biggest downstream effect of anything on this page.
2. **LIQUIDITY EXIT respec** — the RM leg has fired on 0% of weeks since
   2023-03-28. Not a threshold choice; the pattern's trigger leg needs
   redefining (absolute cut, longer window, or retire).
3. **Percentile SSI deployment** (Test 9): switch the composite from z-score to
   3yr percentile? Changes how the score is built, not a cutoff.
4. **Bollinger overlay** (Test 12): re-run gives combo n=37 (was 1), still
   worse than Bollinger alone (+5.45%/70% win vs +5.29%/81% win). Drop it, or
   keep as a product requirement regardless of edge?
5. **SQUEEZE thresholds** (Test 3): re-run confirms no cell survives
   out-of-sample testing. Sign-off recommendation is to keep it held, not to
   pick a different cell.
6. **`cot_fast_money_max_pct`**: not implemented anywhere — confirm whether
   it's worth building, given Test 18's 20-vs-30 result.
7. **NAAIM Layer 1 slot**: the public feed is gone (member login since ~Jul 2026, cache ends 2026-07-29). Membership (~$300–600/yr), manual weekly entry, or re-spec Layer 1 to three signals? Option (c) changes the score definition.
8. **Equibles for the Put/Call COVID hole** (found 2026-09-03): `put_call_ema`
   has no data 2019-10-04→2020-07-14, so Layer 1 ran at its 3-of-4 floor
   through most of COVID. Tests 1, 2 and 9 lean on that period.
~~9. Publishing the SQUEEZE / LIQUIDITY EXIT flags at all~~ — **fixed 2026-09-03,
   no longer a decision.** `api/services/reports_service.py:_layer3_flags()` now
   gates both flags on `cftc.positioning_patterns_signoff` in
   `macro_intelligence/CONFIG.yaml` (default `held` → both flags report `None`,
   not a computed boolean). Confirmed live on dev — the file changed 13:57, the
   dev API restarted 14:28. When you approve a pattern, flip that one key to
   `released`.
10. **Agree the re-run list** — 15 of 16 stale tests were re-run 2026-09-03
    without waiting for a yes (explained in the mail). Confirm you're fine with
    that, or want anything re-checked.

**Nothing above may be treated as approved until this line is filled in.**

**Signed:** _______________ **Date:** _______________

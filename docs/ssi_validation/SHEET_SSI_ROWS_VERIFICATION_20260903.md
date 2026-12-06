# Google Sheet SSI rows — independent verification, 2026-09-03

**Sheet:** `mindwealth todos` → tab `v2_TODOs` (rows 22–80, 90, 142)
**Method:** every row checked against live dev code, config and the running dev API (`:8507`),
not against the reply text already in the sheet. Where the sheet says *Completed* and the code
disagrees, the code wins and the row is marked below.

**Headline:** of the rows the sheet marks **Completed**, **17 verify, 2 do not** (rows 40 and 70),
and **1 verifies but now conflicts with a later instruction** (row 50 against row 74). Row 70 has
since been fixed here. Rows 51–66 are the 22-test programme and are tracked in
[`SSI_OPEN_QUESTIONS_STATUS.md`](../../testing/ssi_th_exp/SSI_OPEN_QUESTIONS_STATUS.md); their blank
sheet status is a sheet-hygiene gap, not a work gap, except where noted.

---

## A. Rows marked Completed — verified true

| Row | Claim | Evidence on dev |
|---|---|---|
| 22 | AAII tagged weekly (Thu), current print | `inputs_meta.layer1.aaii_spread` = `cadence: weekly`, `schedule_et: Thu`, `as_of: 2026-08-27` (a Thursday), `stale_days: 7`, `max_stale_days: 8` |
| 23 | % Above 200DMA moved from Layer 1 to Layer 2 | It is a Layer 2 component in `positioning.json`; absent from `inputs_meta.layer1` (pinned by `test_ssi_display_rounding.py`) |
| 24 | Put/Call (10w EMA) restored to Layer 1 | Present with `raw 0.736`, `stale_days 1`; `SSI_CONFIG.yaml: put_call_ema: 0.20` |
| 25, 27 | McClellan and SKEW carry confirm/vote badges | Both in `layer2_gate_votes`, each with `raw`, `norm`, `vote`, `signal` |
| 26 | NH/NL relabelled NH Share (NH/(NH+NL)) | Backend key stays `nh_nl_ratio`; the label change is documented for the Nuxt side in `services/analytics/guides/layer2-confirm-driver-ui.md` and `get-sentiment-layers.md:272` |
| 35 | Layer 1 = 4 signals at 30/35/20/15 | `SSI_CONFIG.yaml → ssi_score.layer1_input_weights`: aaii 0.30, naaim 0.35, put_call 0.20, cnn 0.15 |
| 36 | Layer header states "running on N of M, weights renormalised" | `coverage_ok` and `coverage_unreliable_layers` are served; per-component `effective_weight` vs nominal is in every layer |
| 37 | % Above 200DMA no longer inside the Layer 1 composite | Confirmed — it scores in Layer 2 only |
| 38 | Gate reads the z-score norm, not the raw share | Each vote carries both: e.g. `nh_nl_ratio raw 0.692 / norm −0.123 / vote false` |
| 39 | Layer 2 shows long and short counts separately | `layer2_gate_label`: `"L2: 2 long / 1 short of 6 - long confirmed"`; each vote carries `side` |
| 41 | True percentile rank, not min-max range scaling | No `rolling_percentile` exists anywhere. `engine/layer2.py:102 _pctile_in_history` = `(h <= value).sum() / len(h) * 100` |
| 43, 44 | Staleness constants actually wired into scoring | `staleness_policy` is served with `max_stale_days`, `weight_penalty`, and per-signal penalties; components carry `excluded_from_score` + `excluded_reason` |
| 46 | Staleness recalibrated rather than left at the old values | Live config is **weekly 8 / daily 3 / monthly 30** — the values row 46 proposed — plus per-signal penalties from Test 21 (`cftc_fm_net 0.18`, `cftc_rm_net 0.29`, `gross_net 0.18`, surveys 1.0) |
| 47 | Three-state as-of annotation, COT carrying both dates | `inputs_meta.layer3_cftc` serves `position_date 2026-08-25`, `release_date 2026-08-28`, `next_release 2026-09-04`, `stale_days`, `data_freshness` |
| 48 | Per-signal z-score, weight and contribution exposed | Every component: `raw`, `norm`, `weight_multiplier`, `effective_weight`, `contribution` |
| 49 | Layer 4 panel and sparklines have data behind them | `regime` block and `spark_data` (layer1/2/3) both served |
| 67 | DBMF Beta and CNN removed from the Layer 2 confirm set | The 6 votes are exactly mcclellan, nh_nl_ratio, hyg_lqd, skew, vix_ratio, pct_above_200dma |
| 71 | CFTC status split into separate fields | `data_freshness`, `stale`, `stale_days`, `scored_in_ssi`, `excluded_from_score`, `excluded_reason` are all distinct fields |

## B. Rows marked Completed that do NOT verify

| Row | Claim | What is actually true |
|---|---|---|
| **40** | "Backend side we're good" on the raw-vs-z-score mixing | **Half true.** The gate does test the norm, so no vote was dropped — that part is right. But the *basis is still not uniform across rows*, which is what makes the panel unreadable: `mcclellan`, `nh_nl_ratio`, `skew`, `pct_above_200dma` carry `norm`; `hyg_lqd` carries `pctile` (99.95) and no norm; `vix_ratio` carries **neither** — just `raw` and a verdict. A reader still cannot tell which rule fired on which row. The spec was written for Parth, but the API is where the inconsistency lives. **Open.** |
| **70** | Negative-zero fix "applied everywhere, not just this tile" | **Was not.** `api/services/macro_service._round2` returned `round(float(v), 2)`, so −0.001 → **−0.0**, which serialises as `-0.0` and renders as `-0`. The engine-side `_round_display` (`positioning.py:61`) already collapsed it; the API did not, so every non-UI consumer still saw the sign. **Fixed 2026-09-03** — `_round2` now collapses to `0.0`, with a regression test in `tests/test_ssi_display_rounding.py::TestApiRoundingNegativeZero` |

## C. Verified, but now in conflict with a later instruction

| Rows | Conflict |
|---|---|
| **50 vs 74** | Row 50 asked for a LIQUIDITY EXIT flag on Layer 3, and it was built — the API serves `layer3_flags.squeeze_setup` and `.liquidity_exit` (both `false` today), and `inputs_meta.layer3_cftc.pattern_rules` publishes the live cut-offs (`squeeze fm_pctile_max 10.0`, `liquidity_exit fm_pctile_min 80.0`). Row 74 then said **"SIGN-OFF HELD on both patterns. Do not wire display flags for SQUEEZE or LIQUIDITY EXIT yet."** The flags are computed and published at thresholds that have never been signed off, and the published cut-offs are not even the ones row 50 described (RM<30/FM>60). **Needs Rohit sir's call:** is serving them as always-computed booleans "wiring"? Ask before the next Sentiment deploy |

## D. Waiting for Input — still genuinely blocked on Rohit sir

| Row | Question | Note |
|---|---|---|
| 28 | Does "CFTC Layer Status: CONFIRMED" mean data loaded or a pattern fired? | Fields are now split (row 71), so the wording choice is all that is left |
| 42 | Has the `invert=True` contrarian treatment of FM ever been validated? | The regression asked for was run: FM-percentile vs SPX forward returns gives **p = 0.295 / 0.216 / 0.533 / 0.777, R² ≤ 0.0015**. That is the answer, and it is "no relationship detected". Needs his ruling on whether the inversion stays |
| 45 | Is COT indexed to the Tuesday position date or the Friday release? | **Tuesday position date.** `position_date 2026-08-25`, `release_date 2026-08-28`, `stale_days 9` measured from the Tuesday. Because the weekly cap is 8, Layer 3 drops COT every Wed–Thu — which is exactly the failure mode row 45 predicted, and it is live today. Either the cap measures from the release date instead, or it goes to 10. **His call** |
| 53, 54, 57 | FM<30 cutoff and the Layer 2 gate parameters | Tests 18 and 22 ran; both defaults are unproven. Test 22: prod (z≥0.5, min=2) gives n=160, 3m hit **41.25%**, mean **−1.20%** |
| 69 | AAII "Weekly (Thu) - as of ..." confirmed | Backend correct; awaiting his visual confirm |
| 142 | NAAIM feed withdrawn — membership, manual entry, or re-spec Layer 1? | Verified again 2026-09-03: cache still ends **2026-07-29**, now **36 days stale**, dropped from Layer 1 by the cap. Layer 1 runs on 3 of 4 every day. Unchanged and still his call |

## E. The 22-test rows (51–66, 73–89)

These map one-to-one onto the SSI Open Questions programme and are tracked there, not here. Two
things the sheet does not currently reflect:

1. **16 of the 22 tests are now stale**, after the CFTC unit restatement (24–25 Aug), the breadth
   backfill (3 Sep) and the `margin_debt` quarantine (3 Sep). The list and re-run order are in
   [`STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md`](STALE_BACKTESTS_AFTER_CNN_HY_FIXES.md#amendment--2026-09-03-three-further-invalidation-events).
2. **Row 66 (SBI correction) was not a real result.** Test 15's n=0 came from running the 3.12
   `.venv` against a `cpython-310` `.so` — `import cpp_functions` resolved to an empty namespace
   package (0 symbols, no `ImportError`) — plus a missing `data.initialize_data()`, which raises
   `NameError: name 'df_stake' is not defined` on the first `load_stake()` and was swallowed by the
   scan loop's bare `except`. Both proven and fixed 2026-09-03. Re-run pending.

## F. Row 90 (RUNIC CRITICAL — `vix_bypass`) — closed, and verified on prod

The only sheet row in this set that is fully done everywhere. Prod `runic_output.json` reads
`vix_bypass: false` today, so the C++ sizing model is no longer discarding the SSI multiplier on
ordinary days. Sheet status still says "Wating for input" and can be moved to Completed.

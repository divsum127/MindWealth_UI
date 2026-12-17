# Experiment plan for Ahil: closing the Signal Quality Score design

I need this work to settle the design questions from Rohit's 26 August Signal Quality Score mail and the follow-up discussion on 21 September. The aim is not to produce another set of attractive backtest numbers. I need a test trail that tells us, point by point, what belongs in the score, what should remain a gate or warning, which R:R measure is useful, and what the final Tier A logic should be.

The central rule is simple: no prompt, gate or score change should be made from intuition alone. Where a definition is still unclear, Ahil should define it from the function logic first. Where a design choice affects qualification or portfolio composition, it should be decided from point-in-time tests on the same portfolio base.

## The decisions the experiments must settle

| Decision | Why it is still open | Evidence needed before deciding | Main experiment |
|---|---|---|---|
| Does any form of R:R predict realised outcomes? | The published ratio can be dominated by the distance to the nearest chart level. Rohit's 26 August sample found a correlation of about -0.88 between log stop distance and log R:R, while the ratio could change 17x to 18x after a small price move. | Out-of-sample predictive power for entry-date R:R and live dynamic R:R, compared with stop distance alone. | E1 |
| Should scoring use `rr_original`, `rr_dynamic`, both, or neither? | Original R:R describes the entry thesis. Dynamic R:R describes the remaining trade from today's state. They answer different questions and cannot be treated as substitutes. | Entry-date prediction test for `rr_original`, plus decision-date hold/exit test for `rr_dynamic`. | E1 and E4 |
| What is a valid stop for each function? | The nearest of seven displayed levels may be close to price but may not invalidate the function's thesis. A close level can make R:R look excellent while stopping out eventual winners. | A function-by-function invalidation map, followed by a historical breach and stop-out test. | E3 and E5 |
| Should R:R be a hard gate, a warning, or a score component? | A hard gate can remove trades with honest distant stops. A score component can double-count risk or entry timing if its denominator is not clean. | Gate ablation and portfolio comparison, including false rejection of eventual winners. | E4 and E9 |
| Should Tier A keep a composite cutoff? | Ahil has said some cutoff should remain, while the alternative view is that gates should qualify and the score should only rank survivors. The current numeric cuts were set on an older score range. | Gates-only versus absolute-cut versus percentile-cut tests on the same point-in-time ledger. | E9 |
| Which gates stay hard and which become warning-only? | Current rules mix data-integrity checks, trade-frameability checks, predictive filters and ranking variables. These jobs are not equivalent. | One-at-a-time gate ablation, then a small number of pre-declared combinations. | E9 |
| What day-count convention should be used? | Ahil has already stated 252 for daily volatility and Sharpe, and 365 for calendar-day trade duration and CAGR. The remaining issue is consistent implementation and recalibration. | Field-level audit plus score and threshold sensitivity under the corrected basis. | E7 |
| How should `R_REF`, `ALPHA_CLIP`, `CAGR_CLIP` and E[R] floors be recalibrated? | Existing constants were calibrated before the all-trades holding-period fix and on a mixed 252/calendar-day basis. Non-equity classes remain provisional. | Point-in-time distributions, clip rates, minimum-sample disclosure and out-of-sample portfolio results. | E7 and E9 |
| Should heat, proximity or another risk component enter the score? | The current four-component score does not directly measure adverse excursion. LYFT was cited as composite 83.0 but last on the temporary heat-ratio comparison. | Nested score ablation with `heat_ratio`, `prox_ratio` and invalidation-based fields, followed by portfolio tests. | E2, E4 and E7 |
| Should the same measure be used for seeding and eviction? | An entry-quality score is static, while eviction needs information about value remaining and the live condition of the trade. | A seeding-by-eviction matrix, not a single score comparison. | E4 |

## What is already known, and should not be rediscovered

| Point | Current evidence | How Ahil should treat it |
|---|---|---|
| Current score structure | The live v4 score has four components: annualised E[R], annualised signal alpha, Sharpe and CAGR difference, with nominal weights 40, 25, 20 and 10. | Use this exact four-component implementation as the baseline. Record the code version and component values for every replayed signal. |
| Day-count principle | On 20 September Ahil answered that 252 is used for volatility and Sharpe, while 365 is used for trade duration and CAGR. | Do not debate 252 versus 365 from scratch. Verify every affected field and recalibrate after the audit. |
| Formula ownership | Ahil's 20 September response was that score logic should be in code and the narrative layer should receive a smaller, precomputed set of inputs. | Keep all tested formulas deterministic and code-based. The report layer may explain results but must not recompute them. |
| Standalone short-SBI test | The corrected 3 September test found 15 short entries. SPX was down only 40.0%, 33.3% and 26.7% after 1, 4 and 8 weeks, while average 4-week and 8-week SPX returns were about +1.61% and +1.59%. | This is not a reason to rerun the same standalone test. Any new short-SBI work must be conditional on SSI and should be kept outside this Signal Quality Score pack. |
| TP/SL sweep | The corrected 3 September test produced n=440, Sharpe 4.12 and 97.7% win rate for TP x5 / SL x20. | Do not repeat this generic sweep as a substitute for the function-native stop realism test below. |
| Average-loss and all-trades hold fields | The todo sheet records both display/data gaps as fixed, with all-trades hold populated 71/71 and lose-trades populated 48/71 on the 17 August report. | Use the corrected fields. Report remaining missingness rather than falling back silently. |

One warning: the later message asks us to confirm that scoring now uses dynamic rather than initial R:R. The historical evidence does not support a clean confirmation that every scoring and Tier path already does this. The test pack should therefore compare the two roles directly, and the implementation audit should name the field used by each current gate and score path.

## Rules shared by every experiment

| Control | Required treatment | Why it matters |
|---|---|---|
| Data vintage | Freeze the input files, code commit, configuration and corporate-action adjustments before the first run. | Otherwise two variants can differ because the data moved, not because the design changed. |
| Point-in-time inputs | Every historical decision may use only fields available on that date. Recomputed current levels must not be inserted into an old signal. | This is essential for R:R, invalidation levels, tiers, forward win rate and portfolio eviction. |
| Common signal ledger | Compare variants on the same eligible signals and the same date window. Any row dropped for missing data must be counted by reason. | Portfolio results are not comparable if one variant quietly sees a different universe. |
| Closed-trade outcome | For E1, the primary outcome is return from the signal-date price to the function's own exit. Still-open signals are excluded and counted. | Marking open trades to today biases the answer toward the recent market path. |
| Secondary fixed-horizon outcome | If historical exit signals are unavailable, use the row's `bt_avg_hold_all_trades` horizon and label the result as secondary. | This preserves a fallback without pretending it is the function-exit result. |
| Function and asset slices | Report function, interval, direction and asset class separately before pooling. | A pooled result can hide that a rule works for one function and fails for another. |
| Portfolio mechanics | Keep N, M, capital, concurrency, transaction costs, stacking rules, gate order and rebalance timing fixed between variants. | Only the tested score or gate should change. |
| Common windows | Use the full point-in-time common window for portfolio tests, plus regime slices. For the original E1 request, also show the latest 6 and 12 months. | The recent sample answers Rohit's mail exactly; the longer common window tests stability. |
| Out-of-sample check | Calibrate thresholds on a training window, freeze them, then evaluate on the next window. Roll forward if the engine supports it. | Choosing constants and judging them on the same observations will overstate performance. |
| Uncertainty | Report sample count, confidence interval or bootstrap interval, and the number of independent episodes where overlap is material. | A good mean from a handful of overlapping trades is not a stable decision basis. |
| Costs | Report gross and net results using the same declared fee, spread and slippage assumptions. | Turnover can make a higher gross Sharpe unusable. |

Every run should export the trade-level rows, not just a PDF or screenshot. At minimum I need signal date, decision date, exit date, prices, function, interval, direction, asset class, score components, gate states, stop source, MAE fields, portfolio action and realised outcome.

## E1: test whether R:R contains predictive information

This experiment needs two seperate panels because entry R:R and dynamic R:R answer different questions.

### E1A, entry-date prediction

| Item | Required design |
|---|---|
| Population | Signals from the latest 6 months, latest 12 months and the full reliable point-in-time window. Primary sample contains only signals with a function exit. |
| Candidate predictors | `rr_original`; the legacy signal-date ratio reconstructed without future data; signal-date nearest-stop distance; signal-date invalidation-stop distance when E5 is available; `bt_avg_win_return`; current v4 composite and its four components. |
| Outcomes | Exit return and win/loss. Secondary: return after `bt_avg_hold_all_trades` calendar days. |
| Tests | Univariate rank correlation; linear/robust regression for return; logistic model or AUC for win/loss; decile or quintile monotonicity; incremental model comparing R:R against stop distance alone. |
| Required slices | Function, interval, direction and asset class. Show pooled results only after the slices. |
| Distribution table | Min, p10, p25, median, p75, p90 and max for R:R, stop distance and `prox_ratio`. Include null and excluded counts. |

### E1B, live hold and eviction value

For every open-trade decision date, freeze the information that existed that day and ask whether `rr_dynamic` predicts the return from that decision date to the natural function exit. Also test whether a low or falling `rr_dynamic` identifies positions that subsequently underperform the positions the portfolio kept.

| Comparison | Question answered |
|---|---|
| `rr_dynamic` level | Does today's remaining reward relative to today's risk predict what happens next? |
| Change in `rr_dynamic` since entry | Does deterioration add information beyond the current level? |
| Dynamic stop distance alone | Is any apparent power just proximity to a chart level? |
| Current v4 score alone | Does dynamic R:R add information beyond the static combination history? |
| v4 plus dynamic R:R | Is there incremental out-of-sample lift? |

The experiment should not declare R:R useful from a positive in-sample correlation. I would treat it as decision-useful only if the direction is stable across time slices, it adds out-of-sample information beyond stop distance, and E4 shows a portfolio benefit after turnover and costs. If it fails those checks, retain it as an explanatory field or warning rather than a hard gate.

## E2: build the MAE fields on real trades

The current worst-MTM field is a maximum over trades and grows with sample size. It can be used as an interim diagnostic, but it is not the stable denominator needed for a score.

| Field | Exact calculation | Use |
|---|---|---|
| `bt_avg_mae_intraday` | Mean of per-trade maximum adverse excursion from entry to natural function exit, using intraday low for longs and intraday high for shorts. Store as a positive percentage. | Main risk diagnostic if intraday history is reliable. |
| `bt_avg_mae_close` | Same calculation using closes only. | Sensitivity check and fallback where intraday history is incomplete. |
| `bt_p75_mae_win_trades_intraday` | 75th percentile of per-trade intraday MAE, using only trades that eventually closed as winners. | Candidate stop floor. |
| `bt_p75_mae_win_trades_close` | Closing-price version of the same winner statistic. | Sensitivity check. |
| `bt_worst_single_mtm` | Existing maximum adverse excursion proxy. | Tail display only after the new fields are available. |

Ahil should show both natural-exit and fixed-average-hold windows if both are cheap to compute. Natural exit is the primary version. The report must also confirm whether any current backtest actually executes hard stops. Rohit's 26 August mail says the existing backtests did not, and that fact is load-bearing for the R:R critique.

Required quality checks:

1. Reproduce MAE by hand for a small long and short sample.
2. State treatment of gaps through a stop, missing intraday bars, splits, dividends and non-trading days.
3. Show coverage and trade counts by function, interval, direction and asset class.
4. Compare intraday versus close MAE distributions so we can see how much downstream thresholds move.

## E3: test whether the proposed stops describe trades that could have survived

Use the same representative combinations across all stop variants. The original request suggested the top 20 combinations by trade count spanning all functions. Add smaller functions explicitly if the top-20 rule leaves any function absent.

| Regime | Stop rule | Purpose |
|---|---|---|
| A | No hard stop | Current baseline. |
| B | Nearest chart level at entry | Tests the trade implied by the legacy published R:R. |
| C | Function-native invalidation level from E5 | Tests a stop tied to the signal thesis. |
| D | `0.5 x bt_avg_mae` | Reproduces the 26 August robustness request. |
| E | `bt_p75_mae_win_trades` floor | Tests the empirical winner-survival floor proposed for honest R:R. |
| F | `max(invalidation_stop_distance, winner_MAE_floor)` | Tests the full honest-stop design. |

For each regime report win rate, average win, average loss, E[R], CAGR, Sharpe, Calmar, maximum drawdown, turnover, average hold and the percentage of baseline winners stopped out. Report stop gaps and the assumed fill rule separately.

The most important diagnostic is not merely whether drawdown falls. Show the eventual winners removed by each stop, their function and interval, and how much of the gross loss reduction came from eliminating winners versus limiting genuine losers. That is the evidence needed to decide whether a rule is risk control or just early trade termination.

## E4: compare scores where they are actually used

There are two related requests, and both should be run.

### E4A, the seeding-by-eviction matrix requested on 21 September

| Seed ranking | Eviction ranking | What it isolates |
|---|---|---|
| Current v4 score | Current v4 score | Baseline. Confirm this is the actual four-component score wired in code. |
| Current v4 score | `heat_ratio` | Static entry quality for admission, heat efficiency for removal. |
| `heat_ratio` | Current v4 score | Heat efficiency for admission, current score for removal. |
| `heat_ratio` | `heat_ratio` | Pure heat-ratio comparator. |

For the first pass use Rohit's temporary definition exactly: `heat_ratio = bt_avg_win_return / bt_worst_single_mtm`. Label it as a proxy. Once E2 is available, repeat the winning candidates with `bt_avg_mae` as the denominator.

### E4B, the four variants from the 26 August decision test

| Variant | Qualification and ranking logic |
|---|---|
| 1 | Current v4 four-component score under the agreed baseline gates. |
| 2 | v4 plus calibrated heat and support-proximity components. |
| 3 | Variant 2 plus the tested dynamic honest-R:R treatment. Run both hard-gate and warning-only forms if E1 is inconclusive. |
| 4 | Variant 3 plus the cross-function contra rule. |

Run the N60/M5 gated-seed book over one common point-in-time ledger. If the existing engine supports N120 without changing assumptions, use it as a robustness check rather than mixing it into the main result.

| Portfolio result | Required output |
|---|---|
| Return and risk | CAGR, volatility, Sharpe, Calmar and maximum drawdown, gross and net. |
| Trading behaviour | Turnover, average hold, number of admissions, evictions and forced exits. |
| Eviction quality | Subsequent return of evicted versus retained positions over the same horizon, plus hit rate and distribution. |
| Lemon check | Age, unrealised P&L and hold-time-used of positions each method kept. |
| Score behaviour | Per-component clip rates, missingness and rank correlations. |
| Stability | Results by year, bear/calm regime, function, direction and asset class. |

The score used for seeding does not have to be the score used for eviction. If the best cell in E4A uses different measures for the two jobs and remains stable out of sample, that is a valid final design.

## E5: define and validate the invalidation stop for every function

Ahil should start from the function code and trading thesis, not from the nearest displayed chart level. For each live function, produce this table:

| Required field | What must be recorded |
|---|---|
| Function and direction | Long and short definitions may mirror, but both must be written. |
| Thesis | What market behaviour the function says should happen. |
| Invalidation condition | The exact event that proves the thesis wrong, including close versus intraday breach. |
| Source field | Existing field or reproducible calculation that supplies the level on the decision date. |
| Fallback | What happens when the level is missing or lies on the wrong side of price. |
| Point-in-time availability | Whether historical snapshots exist for a valid replay. |
| Breach outcome | Return after breach and proportion of breached trades that later recover to win. |

The 26 August hypotheses were: next deeper Fib for FractalTrack, breakout level for TrendPulse, anchoring extremum for BaselineDivergence and OscillatorDelta, band boundary for Sigmashell, and no confident definition yet for DeltaDrift. Ahil should correct these rather than simply approve them. The mail says seven functions but lists hypotheses for six, so the seventh live function must be named explicitly before the table is treated as complete.

Two existing Ahil-owned items feed this experiment:

1. OscillatorDelta timing: compare entry on the observed date, one day earlier and two to three days earlier on the asset with the most OD trades. Report win rate, average win, average loss and median return, and confirm whether the thick black-line endpoint is the theoretical divergence endpoint.
2. Historical level availability: confirm whether the divergence extremum, breakout level, Fib level and band boundary were stored on each historical decision date. If not, E5 must disclose which functions cannot be replayed honestly.

Also test the proposal to exclude EMA 200 from support proximity. Compare proximity distributions and E1 predictive power with and without EMA 200, rather than deciding from the label alone.

## E6: determine what the Sharpe component is measuring

For each asset/function/interval/direction combination, reproduce `bt_strategy_sharpe` from source returns and identify its basis.

| Version | Construction | Interpretation |
|---|---|---|
| Trade-return Sharpe | One observation per closed trade. State whether overlapping trades are independent or aggregated. | Quality of the trade distribution. |
| Periodic NAV Sharpe | Daily or periodic equity-curve returns, including flat periods and concurrent positions. | Strategy experience, including signal frequency and capital usage. |

Ahil should calculate both on the same combinations, compare their rank correlation, and show which signals cross score or Tier thresholds when the basis changes. The score's C3 component should use the basis that measures signal quality without unintentionally rewarding frequency. Portfolio Sharpe remains a seperate portfolio metric and should not be substituted into the per-combination score.

## E7: recalibrate constants only after the measurement fields are fixed

The calibration run should happen after E1 to E3 and the day-count audit, otherwise the constants will be fitted to fields we already know may change.

### First, audit the units

| Quantity | Required basis |
|---|---|
| Average hold | Calendar days if that is what the stored field represents. |
| Annualised E[R] and annualised signal alpha | Use 365 divided by calendar-day hold. If trading-day hold is separately computed, 252 divided by trading-day hold should give a comparable result. |
| Daily volatility and Sharpe | 252 trading periods. |
| CAGR and CAGR difference | Already annualised; do not annualise again. |
| Per-trade E[R] gate | Keep separate from annualised E[R] unless E9 proves the annualised floor is better. |

The audit should show row-level before/after values and the resulting changes in C1, C2, total score and Tier. A formula review alone is not enough.

### Then, fit and freeze the constants

Re-estimate `R_REF`, `ALPHA_CLIP`, `CAGR_CLIP`, `HEAT_REF`, `PROX_FLOOR` and `PROX_REF` from the training population using the v4 80th-percentile principle. Report:

| Output | Required detail |
|---|---|
| Distribution | n, min, p10, p25, median, p75, p80, p90, max by asset class. |
| Clip behaviour | Percentage pinned at each component floor and ceiling before and after recalibration. |
| Thin classes | Exact sample count and the proposed treatment: more history, wider universe, transparent pooling or no calibrated value. |
| Stability | Constants by training sub-period and their out-of-sample portfolio effect. |
| Tier effect | Number and percentage of signals in each Tier before and after. |

Do not copy equity constants into non-equity classes. If a class is too thin, the result should say so and keep it provisional. A pooled constant is acceptable only if the pooling rule is declared before the out-of-sample test.

The TrendPulse Daily IBKR check is a prerequisite here: confirm that the reported 27.95% buy-and-hold CAGR uses the same four-year window as the strategy backtest. If the windows differ, correct `CAGR_diff` before recalibrating C4.

## E8: build the cross-function holding-period reference table

Produce one row for every function x interval x asset class x direction group.

| Field | Required statistic |
|---|---|
| Trade count | Total, winners, losers and still open. |
| Holding period | Mean, median, p25, p75, min and max in calendar days. |
| Exit basis | Function exit versus fallback horizon, with counts. |
| Dispersion | Within-group spread and the assets driving the tails. |
| Data quality | Missing hold values and fallback usage. |

Use this table to validate every per-row `bt_avg_hold_all_trades` value and the timing windows in the cross-function contra rule. Large variation should not automatically be labelled an error. Ahil should identify whether it comes from asset behaviour, interval, sparse samples or inconsistent calculation.

## E9: convert the six qualification questions into one gate and Tier test

The original eight tests do not, by themselves, quantify every hard-versus-warning choice. This ablation closes that gap.

### Gate families to test

| Family | Variants |
|---|---|
| Trade frameability and data integrity | Always hard. Missing price, wrong-side stop and internally inconsistent payload should not compete as investment signals. |
| Exit already fired | Hard exclusion from new entry. Test separately for hold/exit treatment of an existing position. |
| R:R | Off, warning-only, hard at 1.0, and score/rank use if E1 supports it. Use the winning honest/dynamic definition, not nearest-stop R:R. |
| Lateness and at-target | Hard versus warning/downgrade. Keep their interaction with dynamic R:R visible. |
| E[R] floor | Per-trade floor, annualised floor and warning-only. Sweep a pre-declared grid by asset class. |
| Forward win rate | Hard versus warning-only, with the current platform-selection bias disclosed. |
| CAGR difference | Hard versus score-only, because C4 already contains the same variable. |
| Composite cut | No cut, recalibrated absolute cut and training-period percentile cut. |

Run one-at-a-time ablations first. Then run only a small set of combinations declared before viewing portfolio results. For every variant report qualification rate, false rejection of eventual winners, admitted losers, portfolio CAGR, Sharpe, Calmar, maximum drawdown, turnover and Tier distribution.

The final recommendation should classify each item into one of four jobs:

1. Data-integrity hard stop.
2. Trade-frameability hard stop.
3. Predictive qualification gate.
4. Ranking or explanatory field.

A field should not occupy two jobs unless the ablation demonstrates a clear incremental benefit and the duplication is intentional.

## The order I want the work run in

| Stage | Work | Dependency | Output needed before moving on |
|---|---|---|---|
| 0 | Freeze code/data/config; audit live fields; confirm current four-component baseline and every current gate input. | None | Reproducibility manifest and baseline row counts. |
| 1 | Run E1A, E2, E6 and E8. Draft the E5 function definitions in parallel. | Stage 0 | Predictive baseline, MAE fields, Sharpe basis, hold table and complete function map. |
| 2 | Finish E1B and E3 using point-in-time invalidation and MAE data. | E2 and E5 | Honest-stop comparison and dynamic-R:R evidence. |
| 3 | Run E7 calibration on the training windows, then freeze constants. | E1 to E3 and day-count audit | Frozen constants, missingness policy and clip-rate table. |
| 4 | Run E9 gate/Tier ablation. | E7 | Shortlist of defensible qualification designs. |
| 5 | Run E4 portfolio decision tests on the shortlisted designs. | E7 and E9 | Final seeding, eviction, gate and score recommendation. |
| 6 | Repeat the winning design out of sample and on declared regime slices. | Stage 5 | Final recommendation with failure cases and confidence limits. |

The first useful output is not a final portfolio result. It is the Stage 0 manifest, because that tells us whether Ahil's existing tests used the exact current v4 score and whether the inputs can be replayed point in time. Ahil has said he already ran many of these tests. In that case, he should map each existing artifact to E1 through E9 and rerun only the parts whose definitions, data vintage or baseline do not match this plan.

## What Ahil should hand back for each experiment

| Artifact | Minimum content |
|---|---|
| `README` | Question, hypothesis, data window, train/test split, code commit, config, assumptions and exact command. |
| Trade-level CSV or Parquet | Every included and excluded row with an exclusion reason. |
| Summary table | Overall results plus function, interval, direction and asset-class slices. |
| Portfolio equity curves | Baseline and variants on identical dates, gross and net. |
| Decision table | Design question, result, recommended choice, evidence, caveat and confidence. |
| Failure-case list | Largest false rejections, largest retained losers, stop gaps, missing levels and unstable subgroups. |

Each experiment should end with one of these labels:

- `SUPPORTED`: stable out of sample and useful in the portfolio decision test.
- `DISPLAY_OR_WARNING_ONLY`: informative but not strong enough to qualify or rank.
- `REJECTED`: no stable incremental value, or harmful after costs.
- `INSUFFICIENT DATA`: sample, history or point-in-time fields do not support a conclusion.

`INSUFFICIENT DATA` is a valid result. It is better than turning a thin non-equity sample or reconstructed stop level into a confident threshold.

## What this pack should answer in plain English

When the work is complete, I need Ahil to answer these questions directly:

1. Does entry R:R predict the eventual trade outcome after controlling for stop distance?
2. Does dynamic R:R help decide whether to keep or evict an open position?
3. Which stop definition can actually survive the historical path of winning trades for each function?
4. Is `heat_ratio` useful as a score, an eviction measure, both, or neither?
5. Which score should seed the portfolio and which measure should evict positions?
6. Should Tier A require a composite cutoff? If yes, what is the evidence-backed rule?
7. Which gates are genuinely hard, and which should only warn or rank?
8. Which day-count basis is applied to every field, and what changes after correcting it?
9. What are the recalibrated constants and E[R] floors for each supported asset class?
10. Do heat, proximity or honest-R:R add enough out-of-sample value to enter the score?
11. Is C4 still useful once CAGR difference is no longer both gating and scoring?
12. What remains unanswerable because of missing history or too little data?

## My doubts and questions

- Which is the seventh function referred to in the 26 August mail? The starting invalidation table names only six. I do not want one function silently omitted.
- Do we have historical point-in-time snapshots of chart levels for every function? If not, which R:R and invalidation tests can be run without reconstruction bias?
- What is the exact common portfolio window after requiring all score components and gate inputs? The result should not inherit the old stitched-period problem where slow intervals existed earlier than daily signals.
- How are concurrent repeat signals on the same asset/function handled? Unlimited stacking can change trade counts, open percentages and eviction results.
- What minimum independent sample should be required before an asset-class-specific constant is published? This needs to be declared before seeing which classes produce convenient thresholds.
- Are transaction costs and slippage already defined in Ahil's portfolio engine, especially for forced exits and high-turnover eviction variants?
- If an existing test result is being reused, does it include the exact four-component v4 score and the corrected calendar-day annualisation? A similar label is not enough.

## Evidence behind this plan

| Source | What it establishes |
|---|---|
| Rohit, "MindWealth - Signal Quality Score: Design Review & Test Request", 26 August 2026, Gmail message `1a03d598b7f60b3f` | The eight Section H tests, their original definitions, the stop and MAE hypotheses, and the instruction not to change scoring before results. |
| Rohit and Ahil WhatsApp discussion, 19 to 22 September 2026 | Ahil's 252/365 answer, his view that formula logic belongs in code, Rohit's request for point-by-point recommendations, the four-component baseline check, the heat-ratio seeding/eviction test and the invalidation-distance replacement. |
| `v2_TODOs` rows 118 and 119 | The still-open OscillatorDelta timing test and IBKR TrendPulse Daily buy-and-hold window check. |
| Signals feature memory hub, decisions dated 14 and 21 September 2026 | Hold prompt/scoring execution until joint close-out; treat the formulaic score as code-owned and the report layer as synthesis. |
| Corrected SSI artifacts from 3 September 2026 | Standalone short-SBI and TP/SL tests already completed, so they should not be duplicated inside this pack. |

SBI exit testing, SBI conditioned on SSI, and the Conviction live-use test remain valid Ahil workstreams, but they answer different product questions. They should be tracked separately rather than mixed into this score-design experiment, otherwise the close-out will become impossible to read.

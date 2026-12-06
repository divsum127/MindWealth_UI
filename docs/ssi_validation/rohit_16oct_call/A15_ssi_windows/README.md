# C1016-A15 — Were the SSI thresholds and windows tested, and does the window over-fit the calm?

Rohit, 16 Oct 2026 call (T254–T266): "have you tested all these things?" (−0.6, raw z +0.33 sign
flipped so negative = long, rolling 5-year mean), "check percentiles and time periods ... you don't
want to adapt too closely to the current time ... watch out for the periods of real stress", and
for credit, keep ~400 rather than drop to 330 because recent years were calm.

Script: `scripts/call1016_a15_ssi_window_sensitivity.py` (live engine, config patched in memory
only; CSVs in this folder). Every Friday 2016-01-01 → 2026-10-30 (562 weeks with all three layers).
Only `ssi_score.history_years` (the window every input is z-scored against, and the mean the
"rolling 5-year mean" on the page refers to) is changed: 3, 5 (live) and 10 years.

Entry rule as live: long when level ≤ −0.6 **or** 5y percentile ≤ 20; short when level ≥ 0.85
**or** percentile ≥ 85. Entries = first week of a run (4-week gap joins runs). SPX forward ≈ 12
weeks (60 trading days). Hit = SPX up after a long, down after a short.

## 1. Window sensitivity

| z window | Level SD | Min / max | Long entries (/yr) | Long level weeks ≤ −0.6 | Long fwd 12w mean, hit | Short entries (/yr) | Short fwd 12w mean, hit |
|---|---|---|---|---|---|---|---|
| 3y | 0.430 | −1.45 / 0.94 | 21 (1.94) | 46 | +3.79%, 66.7% | 18 (1.66) | +3.17%, 22.2% |
| **5y (live)** | 0.408 | −1.39 / 1.01 | 20 (1.85) | 42 | +3.66%, **80.0%** | 19 (1.75) | +3.82%, 15.8% |
| 10y | 0.425 | −1.26 / 1.02 | 22 (2.03) | 33 | +2.97%, 77.3% | 19 (1.75) | +1.99%, 21.1% |

## 2. Stress dates (level, 5y percentile of that variant's level)

| Date | 3y | 5y (live) | 10y |
|---|---|---|---|
| 2018-12-21 | −1.10, 0.6 | −1.01, 0.6 | −0.82, 0.6 |
| 2020-03-20 | −1.10, 2.3 | −1.10, 0.9 | −1.02, 0.9 |
| 2022-06-17 | −0.91, 4.3 | −1.03, 1.9 | −1.02, 0.8 |
| 2022-10-14 | −0.91, 5.8 | −0.98, 4.3 | −1.03, 1.9 |
| 2023-10-27 | −0.64, 13.2 | −0.66, 11.3 | −0.75, 6.2 |
| 2025-04-04 | −0.59, 8.2 | −0.79, 4.3 | −0.87, 3.1 |

## 3. What this says

- **Keep the 5-year window.** It has the best long hit rate (80%, n=20) at the same entry
  frequency. A 3-year window is the "adapt to the current time" risk Rohit named: by 2022 and
  2025 it already reads stress as less extreme (2022-10 at the 5.8th percentile against 4.3, and
  −0.59 against −0.79 in April 2025) and its long hit rate drops to 67%.
- **A 10-year window does not help.** It keeps old stress in the mean, so the level reaches −0.6
  less often (33 weeks against 42) and the forward mean at entries is lower (+2.97%).
  Caveat: several inputs start late (McClellan 2014, put/call 2003, CFTC TFF 2006), so the 10-year
  window is a truncated window for much of 2016–2024.
- **Short side:** no window gives a usable short (SPX fell 12 weeks later only 16–22% of the time).
  Same as the 3 Sep re-run: SSI high is caution context, not a short trigger.
- **The −0.6 level** is reached on 42 weeks in 10.8 years with the 5y window; it is the
  secondary gate, the percentile ≤ 20 gate does most of the work.
- **Sign convention:** inputs are z-scored on the rolling window and signed so negative = long
  (the "raw z +0.33, sign flipped" line on the page). No change.
- **Credit level:** the Runic HY gate stays at 400bp (RARE) / 500bp (EXTREME) with the 3-year SD
  leg beside it; it was not lowered to fit the calm. The SSI credit 300 vs 350bp choice was
  shadow-tested on 5 Nov and is waiting for Rohit (`ssi` tab).

## 4. Earlier tests this builds on

`SSI_THRESHOLD_JUSTIFICATION.md` (every production threshold, 3 Sep re-run), `01`/`02` threshold
sweeps, `09_zscore_vs_percentile.md`, `20_layer2_zscore_sweep.md`, `22_layer2_gate_grid.md`
(Layer 2 |z| ≥ 0.5, min 2 confirmations).

## 5. Remaining

- Nothing changed in CONFIG. Open decisions for Rohit stay as listed: credit 300 vs 350bp and
  Layer 3 COT net/OI 3y (5 Nov shadow tests), Layer 2 min confirmations 2 vs 3 (3 Sep, A2).

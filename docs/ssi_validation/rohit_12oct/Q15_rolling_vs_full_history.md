# Q15 — Rolling vs full-history percentiles (Rohit 9 Oct, item 9)

**As of:** 2026-10-13 · **Script:** `scripts/ssi_rohit12oct_rolling_vs_full.py` · **Read-only** (no engine/config change)

## What was asked
For each SSI and COT input, should its percentile / z-score be rolling or full-history? Rohit's
suggestions: full history for COT FM/RM net/OI, VIX, VIX/VIX3M, HY / HYG-LQD change, McClellan,
% > 200DMA, NH share, AAII, NAAIM, CNN F&G; rolling for Put/Call, SKEW, RBSA. Validate with data.

## Method (short)
1. **Drift** (weekly, whole sample): shift of last-5y mean vs first-5y mean in full-sample SD;
   SD ratio last/first 5y; ADF and KPSS p-values; **pinning** = largest share of any 3-year block
   spent in one extreme decile of the full-sample percentile (10% expected if stable).
   STABLE = |shift| < 0.5 SD, SD ratio 0.67–1.5, pin < 35%. DRIFT = |shift| ≥ 1 SD, or SD ratio
   outside 0.5–2, or pin ≥ 50%. Otherwise UNCLEAR. Under 8 years = TOO SHORT.
2. **Prediction, no look-ahead:** every Friday, percentile against rolling 5y, rolling 3y, and
   expanding "full history" (data up to that Friday only, min 3 years). All three scored on the same
   dates (series start + 5y on). COT shifted +3 days to its Friday release. Forward SPX 4w / 12w.
   **Skill = −Spearman IC** of the percentile in the engine's sign convention (flipped for RM,
   RM–FM div, SKEW, put/call, VIX, VIX ratio), so positive skill = works the way the SSI reads it.
   90% CI on skill(rolling 5y) − skill(expanding) from a 13-week block bootstrap (500 reps).
3. **Call:** if the IC difference is significant, it decides. If not, drift decides. If drift is
   UNCLEAR too, we keep Rohit's suggestion (no evidence to move it).

## Result

Skill shown as rolling 5y / expanding, 4w then 12w. n = 400–1,780 weekly obs (effective n ≈ n/h).

| Series | Rohit | Drift (shift SD, SD ratio, pin) | Skill 4w r5/exp · 12w r5/exp | Ours | One-line reason |
|---|---|---|---|---|---|
| COT FM net/OI | Full | DRIFT (−1.03, 1.25, 48%) — borderline | −.02/−.02 · .00/.00 | **CHANGE → rolling 3y** | Mean fell 1 SD since 2022 and sits in the bottom decile 48% of 2024-26; no IC edge either way, so drift decides (on the line, low conviction). |
| COT RM net/OI | Full | DRIFT (−0.07, 2.02, 69%) | −.01/−.02 · +.01/−.01 | **CHANGE → rolling 3y** | Level is stable but range doubled; full-history pins RM in the top decile 69% of 2024-26. |
| COT RM–FM divergence (engine) | Full | DRIFT (+1.06, 1.65, 24%) | −.03/−.02 · .00/+.02 | **CHANGE → rolling** | Mean rose from −28 to +17 after 2020. |
| COT RM net, contracts (engine input) | Full | DRIFT (−1.99, 0.79, 69%) | +.01/−.01 · +.06/+.03 (rolling sig. at 4w) | **CHANGE → use net/OI, rolling** | Open interest fell 60% since 2008, so raw contracts drift; expanding never reaches the long bucket (0 weeks). |
| COT FM net, contracts (engine input) | Full | UNCLEAR (+0.63, 0.55, 33%) | −.01/−.03 · +.02/.00 | Agree, but switch to net/OI | Same OI-shrink problem as RM; normalise by OI first. |
| VIX | Full | UNCLEAR (+0.31, 1.12, 36%) | .12/.11 · .15/.13 | **AGREE full** | Mean-reverting (ADF p<0.001); no window beats full history. |
| VIX / VIX3M | Full | UNCLEAR (−0.77, 0.73, 30%) | .20/.20 · .25/.26 | **AGREE full** | Identical skill (corr .98); fixed bands already are full-history in effect. |
| HY OAS (FRED) | Full | TOO SHORT | not testable | **Forced: rolling 3y** | FRED now serves only 2023-10 onward (ICE licence); full history is not available. |
| HYG/LQD price ratio (engine input) | Full | DRIFT (+1.71, 1.61, 90%) | .07/.06 · .10/.09 | **CHANGE → rolling 5y, or use 4w change** | Price ratio trends up; full history pins it top-decile 90% of 2025-26. |
| HYG/LQD 4-week change | Full | STABLE (+0.18, 0.74, 16%) | .04/.03 · .08/.07 | **AGREE full** | Stationary; this is the form to put on full history. |
| McClellan | Full | STABLE (+0.01, 1.14, 14%) | .08/.08 · .03/.03 | **AGREE full** | Oscillator by construction; flat mean. |
| % above 200DMA | Full | UNCLEAR (−0.62, 1.05, 26%) | .19/.18 · .11/.12 | **AGREE full** | Bounded 0–100; no window edge. |
| NH share | Full | STABLE (−0.34, 1.10, 17%) | .03/.02 · −.05/−.04 | **AGREE full** | Bounded, stable; weak signal either way. |
| AAII spread | Full | UNCLEAR (−0.32, 1.02, 36%) | .05/.07 · .05/.09 | **AGREE full** | Full history *significantly* better at 12w (Δ CI −.07 to −.01). |
| NAAIM | Full | UNCLEAR (+0.87, 0.88, 32%) | .12/.14 · .16/.18 | **AGREE full** (watch) | Mean rose 52→73, but expanding still scores better (CI touches 0). |
| CNN F&G | Full | STABLE (−0.12, 0.85, 16%) | .11/.11 · .14/.13 | **AGREE full** | Built on a 0–100 scale; flat. |
| Put/Call (EMA) | Rolling | DRIFT (−1.13, 0.99, 52%) | .06/.04 · .08/.03 | **AGREE rolling 5y** | Level fell ~0.92→0.78 after 2020 (retail call buying); rolling 5y best, rolling 3y worst. |
| CBOE SKEW | Rolling | DRIFT (+2.08, 2.25, 59%) | −.07/−.05 · −.06/−.03 | **AGREE rolling 5y** | Mean 116→141 and range doubled. Note: wrong-sign skill under every window. |
| RBSA CTA | Rolling | TOO SHORT (7y) | not testable | **AGREE rolling** | Only 2019 on, and already divided by a trailing 3-year max upstream. |

**Bottom line:** we agree on 12 of Rohit's 15 calls. We
would change three items. (1) COT FM and RM net/OI should be rolling (3y = 156w, matching the
pattern percentiles), not full history. RM's range doubled and pins, and FM is borderline. (2) The
SSI's raw-contract COT inputs should be divided by open interest before any window is chosen.
(3) HY OAS cannot be full history from FRED any more. Use the HYG/LQD **4-week change** on full
history; the HYG/LQD price level drifts and would need a rolling window.

**Caveats.** Rolling 5y and expanding percentiles correlate 0.86–1.00. For breadth and CNN, the
two windows are nearly the same over the test period, because those series only start in
2012–2014. Most IC differences are inside their 90% CI. The calls rest mainly on drift, and on
the IC only where noted (AAII, COT RM contracts). Rolling 3y never beat rolling 5y outside COT.

## Proposed page labels (as of 2026-10)
| Input | Label |
|---|---|
| COT FM / RM net/OI, RM–FM div | `3-year rolling percentile (2023-10 → 2026-10)` |
| Put/Call, SKEW, RBSA, HYG/LQD level | `5-year rolling percentile (2021-10 → 2026-10)` |
| HY OAS | `3-year rolling percentile, FRED limit (2023-10 → 2026-10)` |
| VIX | `full-history percentile (1990-01 → 2026-10)` |
| VIX/VIX3M | `full-history percentile (2007-01 → 2026-10)` |
| HYG/LQD 4w change | `full-history percentile (2010-02 → 2026-10)` |
| McClellan, % > 200DMA, NH share | `full-history percentile (2014-01 → 2026-10)` |
| AAII | `full-history percentile (1987-07 → 2026-10)` |
| NAAIM | `full-history percentile (2006-07 → 2026-07)` (last print 2026-07-29) |
| CNN F&G | `full-history percentile (2012-05 → 2026-10)` |

Format rule: `<window> <type> (<first date used> → <last date used>)`, where the dates come
from the actual window behind that value, not from the calendar.

## Files
- `docs/ssi_validation/rohit_12oct/Q15_summary.csv` — one row per series, verdict and label
- `docs/ssi_validation/rohit_12oct/Q15_drift_diagnostics.csv` — shift, SD ratio, ADF/KPSS, pin block
- `docs/ssi_validation/rohit_12oct/Q15_predictive_ic.csv` — skill, bucket spreads (pct ≤20 minus ≥80), bucket n, bootstrap CI, per horizon
- `docs/ssi_validation/rohit_12oct/Q15_rolling5y_mean_sd_paths.csv`, `docs/ssi_validation/rohit_12oct/Q15_rolling_mean_sd.png` — drift picture
- `docs/ssi_validation/rohit_12oct/Q15_notes.json` — HY data note, bootstrap settings

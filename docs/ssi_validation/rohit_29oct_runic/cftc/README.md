# CFTC questions for Runic combos B, D, E and F (Rohit, 29 Oct 2026)

**As of:** 2026-11-04. **Script:** `docs/ssi_validation/rohit_29oct_runic/cftc/cftc_29oct_analysis.py`
(run with `.venv/bin/python docs/ssi_validation/rohit_29oct_runic/cftc/cftc_29oct_analysis.py`).
**Outputs:** `results_29oct_cftc.json` (every number below), `grid_cells.csv` (one row per tested cell).
This is read-only work. No CONFIG, engine, DB or test file was changed. `runic.db` was opened with `mode=ro`.

## The decision applied

> "3Y RATIO PERCENTILE DECIDES THINGS, FULL HISTORY RATIO PERCENTILE SHOWN FOR CONTEXT"

- **Ratio:** S&P 500 TFF net position divided by open interest, restated to E-mini equivalents the same way `cftc_pull._emini_equivalent_series` builds it. All five trader groups (Dealer, Asset Manager, Leveraged Money, Other Reportable, Non-reportable) were rebuilt from the local zip cache. FM, RM and OI match `cftc_tff_sp500_fm_rm_2006_2026.csv` exactly over all 1,061 shared weeks (max difference 2e-10). The zips go three weeks past the CSV, to the **27 Oct 2026** report.
- **Deciding rank:** the rolling 156-week percentile, published only once the window is full. **Context rank:** full history (52-week warm-up).
- **Sample:** 2009-06-02 to 2026-10-27, 909 weekly reports (`SAMPLE_START.md`). Entry is on the Tuesday position date, the same as the 15 Oct retest.
- **Episodes:** a re-fire within 4 weeks of the last qualifying week joins the same episode (`engine/episodes.py`, `GAP_WEEKS = 4`). The 15 Oct retest only merged consecutive weeks, so episode counts here are lower (for example, D at the 95th falls from 23 episodes to 17).
- **Pass bar, fixed before running:**
  - Rules a–e from Rohit's 9 Oct mail, with the Q16 tolerances reused from `cftc_runic_bde_retest.grade`. In short: a = at least 3 graded episodes, 3–7 pass with a LOW-N flag and their episode list shown (Rohit WhatsApp 7 Nov 2026; the earlier "at least 8" reading is retired); b = at least 70% of episodes beat the all-week average return, mean and median no worse than that average, and the result survives without the best episode; c = right sign in both halves split at 2023-05-02 and in both 2009–17 and 2018–26; d = neighbouring cut-offs agree within 20pp; e = right sign at 4w and at the graded horizon.
  - Rohit's 16 Oct bar: the raw hit rate on the signal's side must be at least 60% **and** above the unconditional rate.
  - A cell counts as **validated** only if it clears both.
- **Unconditional rates (every week since 2009-06-02):** SPX up 61.2% of weeks at 1w, 68.8% at 4w, 75.7% at 13w, 80.0% at 26w and 87.1% at 52w. Mean returns: 0.28%, 1.09%, 3.30%, 6.50% and 12.99%. So at 13w a bullish signal has to beat 75.7%, not 60%. A bearish signal has to beat a down-rate of 38.8% at 1w and 13.0% at 52w.

---

## 1. Hedge / mirror test

> "PLEASE CHECK IF LOOKING AT FM AGAINST RM (asset manager) NET/OI DO THEY MIRROR EACH OTHER IN WHICH CASE IT MAY BE STRUCTURALLY A HEDGE AND NOT A POSITION TO JUDGE SENTIMENT / POSITIONING BY?"

**Answer: partly. Week-to-week flows are about half mirrored. The 3-year levels are not mirrored. Neither FM nor RM carries forward SPX information at the levels the combos use.**

Verdict rule, written down before running: **MIRROR / HEDGE** if the level correlation is ≤ −0.80, the weekly-change correlation is ≤ −0.60, and the rolling-3y change correlation is ≤ −0.50 in at least 75% of windows. **INDEPENDENT** if both correlations are under 0.30 in absolute size. Anything else is **PARTIAL MIRROR**. Result: **PARTIAL MIRROR.**

| Measure (2009-06 → 2026-10, FM net/OI vs RM net/OI) | Value |
|---|---|
| Level correlation | **−0.44** (R² 0.19, slope −0.22: 1pp more RM goes with 0.22pp less FM) |
| Weekly-change correlation | **−0.53** (R² 0.28, slope −0.34) |
| 13-week-change correlation | −0.09 |
| Rolling-3y level correlation, min / median / max | −0.74 / **−0.04** / +0.43 |
| Rolling-3y weekly-change correlation, min / median / max | −0.64 / **−0.52** / −0.39 (≤ −0.50 in 67% of windows) |
| Correlation of the two **rolling-3y percentiles** (what Runic uses) | **−0.06** |
| Correlation of the two full-history percentiles | −0.43 |
| Rolling-3y regression beta of FM on RM, min / median / max | −0.64 / −0.02 / +0.39 |

The weekly-change correlation has sat between −0.39 and −0.64 in every 3-year window since 2009. The year-end values are in the JSON.

**Who is on the other side.** Across the five groups, net positions sum to zero every week (checked: 0.0000% of OI). That identity lets FM's weekly change be split by which group took the other side:

| Group | Share of FM's weekly-change variance it absorbs |
|---|---|
| Asset Manager (RM) | **82%** |
| Dealer | 18% |
| Other reportable / Non-reportable | about 0% |

| Average share of OI (2009–2026) | FM | RM | Dealer | Other | Non-rept |
|---|---|---|---|---|---|
| Net / OI | −10.3% | +27.5% | −16.8% | −2.4% | +2.0% |
| Gross long / OI | 11.2% | 46.5% | 10.4% | 4.4% | 13.8% |
| Gross short / OI | 21.5% | 19.0% | 27.2% | 6.8% | 11.8% |
| Latest (27 Oct 2026) net / OI | **−20.2%** | **+46.8%** | −32.5% | 0.0% | +5.9% |

- FM + RM + Dealer together are not a closed, offsetting trio. Their summed net/OI has a standard deviation of 5.1%, about the same as FM alone (5.4%).
- The Dealer book mirrors **RM** (weekly-change correlation −0.70), not FM (−0.12).
- So the picture is: RM is the large, structurally long holder. When FM moves in a given week, RM is usually the counterparty. Over a 3-year horizon, though, FM's level drifts on its own.
- FM is structurally net short in every week of the sample. That fits a basis-trade or hedge book more than a directional bet, but the data cannot prove it either way.

**Does FM add forward information beyond RM?** Rolling-3y percentiles, every week since 2009-06-02. The FM residual is FM net/OI after regressing on RM net/OI inside the same 156-week window, then ranked within that window. This has no look-ahead.

| Bucket (rolling-3y pct) | FM: 13w mean / up% | RM: 13w mean / up% | FM residual: 13w mean / up% |
|---|---|---|---|
| Q1 0–20 | **1.90% / 69.6%** | 3.98 / 71.5 | 2.66 / 71.3 |
| Q2 20–40 | 3.64 / 77.4 | 3.45 / 69.4 | 4.47 / 80.1 |
| Q3 40–60 | 3.20 / 72.8 | 3.37 / 80.6 | 3.00 / 72.9 |
| Q4 60–80 | 4.26 / 81.5 | 3.59 / 80.7 | 3.94 / 81.5 |
| Q5 80–100 | 3.88 / 78.9 | 2.34 / 75.0 | 2.84 / 75.3 |
| All weeks | 3.30 / 75.7 | | |

| Spearman IC with forward SPX (90% block-bootstrap CI) | 4w | 13w | 26w |
|---|---|---|---|
| FM rolling pct | +0.02 (−0.05, +0.10) | +0.06 (−0.07, +0.18) | −0.04 (−0.19, +0.10) |
| RM rolling pct | −0.07 (−0.17, +0.02) | −0.05 (−0.18, +0.10) | −0.03 (−0.17, +0.13) |
| FM residual pct | −0.01 (−0.09, +0.08) | 0.00 (−0.13, +0.12) | −0.12 (−0.26, +0.03) |

- In a joint regression with Newey-West errors, FM given RM has t = 0.62 at 4w, 1.34 at 13w and −0.40 at 26w. The FM residual given RM has t = −0.18, 0.10 and −1.21. Adding FM to RM lifts R² from 0.006 to 0.016 at 13w.
- **Nothing is significant.** Every confidence interval spans zero.
- The one visible pattern runs against Combo B's contrarian logic. The lowest FM quintile has the **worst** 13w return (1.9% against 3.3%, up 69.6% against 75.7%).
- **Plain verdict:** FM is not a pure mirror of RM, so it is not "just the other side of the hedge". But on rolling-3y net/OI it is also not an independent sentiment signal for SPX: neither FM, RM nor the FM residual predicts 4–26w returns. Treat the FM percentile as **positioning context**, not as evidence on its own.

---

## 2. Better thresholds for B, D, E?

> "DO YOU HAVE BETTER THRESHOLDS OR OTHER MODIFICATIONS FOR B,D,E TO VALIDATE?" and earlier "Is there any cftc threshold that you recommend using that makes sense?"

**Answer: no tested cut validates for any combo. Every cell tested is listed below.** Within its combo, the E leg is the most useful CFTC leg. The B leg mostly removes winning episodes. The D leg is close to neutral.

### 2a. The CFTC leg on its own (57 cells)

Grid tested:
- Levels 5/10/15/20/25 for B (below the cut), and 75/80/85/90/95 for D and E (at or above the cut).
- Each level on three series: rolling-3y FM (`fm_r`, the deciding rank), rolling-3y FM residual after RM (`fmres_r`), and full-history FM (`fm_f`, context only).
- A change variant: the 13-week change in the rolling-3y percentile, at ≤ −50/−40/−30/−20 for B and ≥ +20/+30/+40/+50 for D and E.

In the tables, "raw hit" is the up-rate for B and the down-rate for D and E. **Live** marks the cut in CONFIG today.

**B (bullish capitulation, long, graded 13w; par up-rate 75.7%, par mean 3.30%)**

| Cell | Episodes | Raw hit | Excess-hit | Mean 13w | a b c d e | Rohit bar | Validated |
|---|---|---|---|---|---|---|---|
| fm_r < 5 | 12 | 83.3% | 50.0% | 2.60 | ✓ ✗ ✗ ✓ ✗ | ✓ | no |
| fm_r < 10 | 20 | 70.0% | 50.0% | 1.38 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| **fm_r < 15 (live)** | 24 | 73.9% | 65.2% | 2.28 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| fm_r < 20 | 24 | 82.6% | 60.9% | 3.16 | ✓ ✗ ✗ ✓ ✗ | ✓ | no |
| fm_r < 25 | 26 | 76.0% | 56.0% | 2.50 | ✓ ✗ ✗ ✓ ✗ | ✓ | no |
| fmres_r < 5 | 14 | 78.6% | 42.9% | 1.57 | ✓ ✗ ✗ ✓ ✗ | ✓ | no |
| fmres_r < 10 | 16 | 75.0% | 62.5% | 2.95 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| fmres_r < 15 | 22 | 77.3% | 63.6% | 2.78 | ✓ ✗ ✗ ✗ ✗ | ✓ | no |
| fmres_r < 20 | 27 | 80.8% | 65.4% | **3.71** | ✓ ✗ ✗ ✗ ✓ | ✓ | no |
| fmres_r < 25 | 25 | 70.8% | 54.2% | 2.09 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_f < 5 | 7 | 83.3% | 66.7% | 4.09 | ✗ ✗ ✗ ✗ ✗ | ✓ | no |
| fm_f < 10 | 7 | 33.3% | 33.3% | −2.39 | ✗ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_f < 15 | 10 | 70.0% | 40.0% | 1.85 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| fm_f < 20 | 14 | 71.4% | 42.9% | 2.11 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_f < 25 | 17 | 76.5% | 64.7% | 2.99 | ✓ ✗ ✗ ✗ ✗ | ✓ | no |
| Δ13w ≤ −50 | 18 | 61.1% | 27.8% | −0.61 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| Δ13w ≤ −40 | 21 | 61.9% | 33.3% | 0.38 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| Δ13w ≤ −30 | 28 | 74.1% | 48.1% | 1.81 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| Δ13w ≤ −20 | 37 | 80.6% | 55.6% | 2.84 | ✓ ✗ ✗ ✓ ✗ | ✓ | no |

**D (bearish FOMO top, short, graded 1w; par down-rate 38.8%, par mean +0.28%)**

| Cell | Episodes | Raw hit (down) | Excess-hit | Mean 1w | a b c d e | Rohit bar | Validated |
|---|---|---|---|---|---|---|---|
| fm_r ≥ 75 | 25 | 40.0% | 44.0% | +0.20 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| fm_r ≥ 80 | 23 | 34.8% | 39.1% | +0.67 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_r ≥ 85 | 15 | 46.7% | 53.3% | +0.10 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_r ≥ 90 | 15 | 46.7% | 60.0% | +0.12 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| **fm_r ≥ 95 (live)** | 17 | **52.9%** | 52.9% | **−0.54** | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fmres_r ≥ 75 | 26 | 26.9% | 30.8% | +0.83 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| fmres_r ≥ 80 | 23 | 34.8% | 43.5% | +0.56 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| fmres_r ≥ 85 | 22 | 31.8% | 40.9% | +0.30 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fmres_r ≥ 90 | 16 | 43.8% | 50.0% | +0.09 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| fmres_r ≥ 95 | 16 | 50.0% | 50.0% | −0.45 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fm_f ≥ 75 | 19 | 31.6% | 36.8% | +0.76 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_f ≥ 80 | 19 | 36.8% | 47.4% | −0.04 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| fm_f ≥ 85 | 19 | 47.4% | 52.6% | +0.20 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fm_f ≥ 90 | 10 | 50.0% | 60.0% | −0.30 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fm_f ≥ 95 | 7 | 57.1% | 71.4% | −1.27 | ✗ ✓ ✗ ✓ ✓ | ✗ | no |
| Δ13w ≥ +20 | 39 | 41.0% | 43.6% | +0.49 | ✓ ✗ ✗ ✓ ✗ | ✗ | no |
| Δ13w ≥ +30 | 33 | 39.4% | 42.4% | +0.69 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| Δ13w ≥ +40 | 25 | 44.0% | 52.0% | +0.10 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| Δ13w ≥ +50 | 16 | 31.3% | 31.3% | +1.19 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |

**E (bearish valuation, short, graded 52w; par down-rate 13.0%, par mean +12.99%)**

| Cell | Episodes | Raw hit (down) | Excess-hit | Mean 52w | a b c d e | Rohit bar | Validated |
|---|---|---|---|---|---|---|---|
| fm_r ≥ 75 | 25 | 21.7% | 47.8% | 11.12 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fm_r ≥ 80 | 23 | 14.3% | 42.9% | 12.89 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| **fm_r ≥ 85 (live)** | 15 | 14.3% | 35.7% | **15.71** | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_r ≥ 90 | 15 | 20.0% | 53.3% | 12.70 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| fm_r ≥ 95 | 17 | 23.5% | 52.9% | 11.45 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fmres_r ≥ 75 | 26 | 16.7% | 50.0% | 12.08 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fmres_r ≥ 80 | 23 | 14.3% | 52.4% | 11.08 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fmres_r ≥ 85 | 22 | 19.0% | 47.6% | 10.91 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fmres_r ≥ 90 | 16 | 26.7% | 53.3% | 9.96 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fmres_r ≥ 95 | 16 | 25.0% | 50.0% | 10.51 | ✓ ✗ ✗ ✓ ✓ | ✗ | no |
| fm_f ≥ 75 | 19 | 10.5% | 42.1% | 13.73 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| fm_f ≥ 80 | 19 | 15.8% | 42.1% | 11.91 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| fm_f ≥ 85 | 19 | 31.6% | 68.4% | 7.60 | ✓ ✗ ✗ ✗ ✓ | ✗ | no |
| fm_f ≥ 90 | 10 | 40.0% | 80.0% | 4.73 | ✓ ✓ ✗ ✓ ✓ | ✗ | no |
| fm_f ≥ 95 | 7 | 57.1% | 85.7% | 4.93 | ✗ ✗ ✗ ✓ ✓ | ✗ | no |
| Δ13w ≥ +20 | 39 | 8.3% | 52.8% | 13.46 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| Δ13w ≥ +30 | 33 | 13.3% | 56.7% | 11.92 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |
| Δ13w ≥ +40 | 25 | 13.0% | 60.9% | 11.14 | ✓ ✗ ✓ ✗ ✓ | ✗ | no |
| Δ13w ≥ +50 | 16 | 14.3% | 28.6% | 15.34 | ✓ ✗ ✗ ✗ ✗ | ✗ | no |

**Neighbour stability** (read down each block of five cuts):
- **B on fm_r:** the mean 13w return is below par at every cut from 5 to 25 (1.4–3.2% against 3.3%). Changing the level gives no edge.
- **D on fm_r:** the mean only turns right-signed at the 95th. The 90th neighbour is flat (+0.12), so the 95th result is an edge cell, not a plateau.
- **E on fm_r:** no cut has a 52w mean below par by more than 2pp.
- **Full-history E ≥ 90 / ≥ 95:** looks good (52w mean 4.7–4.9% against 13.0%), but every episode is before 2023-05. FM has not reached the full-history 90th since then, so rule c cannot pass. Under Rohit's decision this rank is context only anyway.
- **Rule c** (sign holds before and after 2023-05 and in both decades) fails in **56 of 57 cells**. The exception is E Δ13w ≥ +40, which fails rules b and d.
- **Rule b** (70% excess-hit) fails in **55 of 57 cells**. The two exceptions are full-history E ≥ 90 and D ≥ 95, with 10 and 7 episodes, all before 2023-05.

### 2b. Does the CFTC leg help *inside* the combo? (context test)

This test keeps each combo's other legs as they are in CONFIG and adds or drops the CFTC leg:
- **B:** VIX ≥ 25 and VIX pct ≥ 80, plus HY ≥ 400bp and HY pct ≥ 80.
- **D:** 2-of-3 on VXTS ≥ 1.18, VIX ≤ 13 and CFTC.
- **E:** CAPE ≥ 32 and NFCI ≤ −0.15.

Readings come from `runic.db daily_readings` (last reading on or before each Friday). CFTC is the rolling-3y net/OI rank of the latest report. Entry is the Friday.

| Combo | CFTC leg | Episodes (graded) | Raw hit | Mean | Par mean | Episodes |
|---|---|---|---|---|---|---|
| B 13w | none (VIX + HY only) | 7 (7) | 100% up | +6.04% | 3.28 | 2015-08-21, 2016-01-08, 2016-06-24, 2020-02-28, 2020-09-04, 2022-06-17, 2022-09-30 |
| B 13w | < 5 | 1 | 100% | +14.46 | | 2020-05-29 |
| B 13w | < 10 | 2 | 100% | +11.20 | | 2020-05-29, 2020-09-04 |
| B 13w | **< 15 (live)** / < 20 | 3 | 100% | +9.99 | | 2020-05-22, 2020-09-04, 2022-09-30 |
| B 13w | < 25 | 3 | 100% | +10.93 | | 2020-05-15, 2020-09-04, 2022-09-30 |
| B 13w | < 30 / < 40 / < 50 | 4 / 5 / 6 | 100% | +9.2 / +7.9 / +7.5 | | |
| D 1w | none (VXTS + VIX, 2-of-2) | 20 | 50.0% down | −0.08 | +0.27 | |
| D 1w | ≥ 75 / 80 / 85 / 90 | 26 / 22 / 21 / 21 | 42.3 / 50.0 / 47.6 / 52.4% | +0.26 / +0.04 / +0.14 / +0.03 | | |
| D 1w | **≥ 95 (live)** | 22 | **54.5%** | **−0.11** | | |
| E 52w | none (CAPE + NFCI only) | 4 (4) | 0% down | +15.82 | 13.01 | 2017-12-01, 2018-08-03, 2020-11-06, 2024-02-02 |
| E 52w | ≥ 75 | 10 (8) | 37.5% | +3.32 | | adds 2021-03, 2021-06, 2021-09, 2022-04, 2024-11, 2025-03, **2026-04-03**, 2026-08 |
| E 52w | ≥ 80 | 10 (8) | 37.5% | +4.60 | | |
| E 52w | **≥ 85 (live)** | 6 (5) | 40.0% | +2.77 | | 2017-12-01, 2018-08-03, 2021-09-17, 2022-04-29, 2025-03-14, 2026-04-03 |
| E 52w | ≥ 90 | 5 (5) | 60.0% | +0.15 | | |
| E 52w | ≥ 95 | 5 (5) | 80.0% | −3.45 | | 2017-12-08, 2018-02-02, 2021-10-15, 2021-11-26, 2025-03-21 |

None of these rows passes rule c, so none is validated (7 Nov 2026 update: episode count no longer fails a row; 3–7 graded episodes are shown with their dates and flagged low n). What they show:

- **B:** VIX + HY on their own were up 13 weeks later in all 7 episodes. The CFTC < 15 leg throws away 4 of those 7 winners. Its one real contribution is timing in 2020: entry moves from 28 Feb (+3.0%) to 22 May (+14.9%). On 3 episodes, that is anecdote, not evidence.
- **D:** adding CFTC ≥ 95 as the third leg of a 2-of-3 moves the 1w down-rate from 50.0% to 54.5% and the mean from −0.08% to −0.11%. That is close to neutral. Lower cuts make D worse.
- **E:** this is the one place the CFTC leg does work. CAPE + NFCI alone has no bearish edge (52w mean +15.8%, 0 of 4 down). With FM ≥ 75–85, the 52w mean drops to +2.8% to +4.6% against 13.0%. The 75/80/85 neighbours agree. The graded sample is 5–8 episodes (low n, flagged), and 2024-11 and 2025-03 were strongly up (+14% and +19%), so rule c fails.

### Recommendation per combo

| Combo | Recommendation | Why |
|---|---|---|
| **B** (FM < 15th) | **Drop the CFTC leg as a gate. Show FM rolling-3y pct < 15 as a context flag ("flag only, not validated").** | No level from 5 to 25 beats par on its own. The lowest FM quintile has the worst 13w returns. Inside B, the leg removes 4 of 7 winning VIX + HY episodes. If Rohit prefers to keep B as 3-of-3, keep < 15: nothing tested is better, and < 15 and < 20 pick exactly the same B episodes. |
| **D** (FM ≥ 95th) | **Keep ≥ 95 as "flag only, not validated".** | It is the only level with a right-signed 1w mean, on its own (−0.54% against +0.28%, down 52.9% against 38.8%) and inside D. But excess-hit is 53% against the 70% bar, it fails rule c (one post-2023 episode, wrong sign), and the 90th neighbour is flat. Any lower cut is worse. |
| **E** (FM ≥ 85th) | **Keep ≥ 85 as "flag only, not validated". This is the leg most worth keeping.** | On its own it has no edge. Inside E, it is what gives E any bearish content (52w mean +2.8% against 13.0%, and the 75/80/85 neighbours agree). It falls short of validation on rules c and e (5 graded episodes is low n, flagged, not a fail since 7 Nov). This is Rohit's "2 extreme incidents — gives us a flag to be aware of" case. |

The residual-FM variant (task 1) and the 13-week-change variant did not improve any combo. Neither is recommended.

### Live reading (latest report in the zips and DB: 27 Oct 2026, published Fri 30 Oct)

| Measure | Value |
|---|---|
| FM net / OI | −20.2% (FM net −399,879 E-mini eq., OI 1,978,590) |
| **FM rolling-3y net/OI pct (decides)** | **19.9** |
| FM full-history net/OI pct (context) | 4.5 |
| FM residual-after-RM rolling-3y pct | 22.4 |
| 13-week change in FM rolling pct | −35.9 |
| RM rolling-3y / full-history net/OI pct | 67.9 / 94.9 |
| FM raw-net rolling-3y pct (old live basis) | 26.9 |

So FM is low but not below 15. The B leg is not met, and the D and E legs are far off. While this work was running, `runic.db` was rewritten by another session to store net/OI as the live CFTC leg. `daily_readings.CFTC` for 2026-11-04 now reads 19.87 (rolling-3y net/OI, report 2026-10-27), with full history 4.51 and raw 26.92 in `meta_json`. That matches the figures above.

---

## 3. Combo F, April 2026

> "why would April 2026 F not have fired at 95th percentile cftc? was our threshold even higher? remind me why"

**Answer:** the F threshold is a **ceiling, not a floor**. F needs FM **at or below** the 50th percentile, meaning Fast Money is not yet crowded long, so there is short-covering fuel left. In the reclaim week FM was at the 95th (raw) or 89th (net/OI 3y), so the leg failed and F did not fire. The threshold was not higher. It points the other way.

**How the code uses it** (`src/macro_intelligence/engine/combo_detector.py`, lines 273–279):

```python
cftc_pct = combo_pctile_from_reading(cftc_r) or 50
entry_gate_passes = (
    above
    and was_below_prior_week
    and weekly_gain_pct >= f_cfg.get("spx_50wma_reclaim_weekly_pct", 3.0)
    and cftc_pct <= f_cfg.get("cftc_max_pctile", 50)
)
```

- F's entry needs a weekly close back above the 50WMA after a close below it, a weekly gain of at least +3%, **and** CFTC ≤ `named_combos.F.cftc_max_pctile` (50).
- The CFTC leg is tested only on the entry week. Later weeks ride the 26-week window (`evaluate_combo_f_window`).
- `evaluate_combo_f_at_date` (line 728) hard-codes the same `cftc_pctile <= 50`.
- Side note: `or 50` turns a reading of exactly 0.0 into 50. It does no harm here, but it is a latent bug.

**The reclaim week** (SPX weekly, W-FRI; 3 Apr 2026 was Good Friday, so the close is Thu 2 Apr):

| Week | Close | 50WMA | Weekly | Above? |
|---|---|---|---|---|
| 2026-03-27 | 6,368.85 | 6,478.27 | −2.12% | no |
| **2026-04-03** | 6,582.69 | 6,504.27 | **+3.36%** | **yes (reclaim)** |
| 2026-04-10 | 6,816.89 | 6,530.11 | +3.56% | yes (not a reclaim: prior week already above) |

The SPX legs passed. The FM percentile on that week:

| CFTC report used | Raw net, rolling 3y (live basis then) | Net/OI rolling 3y (decides now) | Net/OI full history (context) |
|---|---|---|---|
| **31 Mar 2026** (engine's reading for as-of 3 Apr) | **94.9** | **89.1** (DB now 89.2) | **36.7** (DB as-of rank 34.8) |
| 24 Mar 2026 (prior report) | 50.0 (50.3 on the Friday row) | 30.1 (DB 30.6) | 8.3 (DB 6.6) |

- Under the engine's convention (the latest report dated on or before the as-of Friday), F was blocked on both the old raw basis (94.9) and the new deciding basis (89.1).
- Only the full-history rank (36.7) would have let it through, and that rank is context only.
- `combo_fires` holds no F row in 2025 or 2026. The last F rows are April 2024.
- Two small gaps in my figures:
  - My full-history figure ranks against every week through 2026-10. The DB's 34.8 ranks only against weeks up to that date.
  - The 0.1–0.5 differences on the rolling rank are tie and window-edge handling.

**A timing nuance worth flagging.** The 31 Mar report was published Friday 3 Apr, after the week's last close (Thu 2 Apr, because of Good Friday). At the moment of the reclaim close, the latest *published* report was 24 Mar. On that report the net/OI 3y rank is 30.1, which passes ≤ 50. So on a strict "only what was public at the close" rule, F **would** have fired on the new basis. On the raw basis it would have missed by a hair (50.0–50.3 against ≤ 50). The engine keys CFTC by report date, not release date, so it read 31 Mar. This is a release-lag question for Rohit, not a threshold one.

**Where the ≤ 50 rule came from.** It is in Rohit's own spec documents. It was never fitted by us.

- *Runic Agent Combo Cheat Sheet v2* (`docs/instruction_docs/macro_intelligence_docs/Runic_Agent_Combo_Cheatsheet_v2.pdf`), row F:
  > "SPX reclaims 50-Week MA with ≥+3% weekly gain WHILE CFTC ≤50th pctile (not yet extreme long — fuel for forced covering)" … "Prior drawdown below 50WMA required (no minimum duration specified). CFTC condition critical: hit rate drops ~20pp if CFTC already extreme long at reclaim."
- *Divyanshu Instructions to Build Macro Intelligence agent.pdf*, Example 2 Combo F:
  > "SPX reclaimed 50-Week MA week of Jun 26, 2020 with +5.1% weekly gain (>3% ✓). CFTC Fast Money: 31st pctile (<50th ✓ — still net short post-COVID)."
- *MindWealth_Macro_Runic_Latest.html* (line 739), F card:
  > "SPX reclaims 50-Week MA with ≥+3% weekly gain WHILE CFTC ≤50th pctile · requires prior sustained break below 50WMA (min 1 weekly close below) · 3–6m window (26 weeks)"
  - The same page (lines 876 and 938) shows "Fire date: Mar 30, 2026 … CFTC ≤50th pctile ✓ (moderate)". That is consistent with the 24 Mar report (raw 50.0) being the one in view on Monday 30 Mar, before the 31 Mar report came out.
- *28_May_2026_Divyanshu_Runic_Integration_Note_v3.docx*, Test 2:
  > "Combo F — June 8, 2020 … CFTC net spec: ≤50th pctile at reclaim date ✓"
- The only test of the level is the July sweep (`testing/combo_all_thresholds/output_files/combo_F_sweep_summary.csv`). On the old level rule it ran CFTC ≤ 40/45/50/55/60, giving 6M hit rates of 87.5 / 81.0 / 85.7 / 86.7 / 84.1%. That is flat, so 50 was kept as the spec value, not chosen as an optimum.

---

## Caveats

- The leg-alone grids test the CFTC condition by itself, as in the 15 Oct retest. The combo-context table is the closer test of the live combos but has 1–10 episodes per row.
- Rohit's 60% bar is written for an up-rate. For the bearish combos I applied it as "down-rate ≥ 60% and above par". At 52w that is nearly impossible (par down-rate 13%), so the E bar is effectively "beat par". No cell passed either reading.
- The Friday-release sensitivity was coded to run on any validated cell. None validated, so it never ran.
- `src/sentiment_superindex/analysis/cftc_episode_metrics.py` and `cftc_pull.py` carry uncommitted edits from another session. This script imports them unchanged. The FM/RM/OI rebuild matched the CSV exactly, so the data path is unaffected.

# Rohit 9 & 12 Oct 2026 — answers per question (draft, not sent)

Internal working draft. Evidence paths are relative to the repo root. Each answer is written to be
pasted into the reply; detail stays in the linked files.

Status legend: **DONE dev** = changed and verified on dev (8507 API / 8514 UI); prod needs a deploy.

---

## Q1 — Item 10, Real Money sign ("One line back on what you changed")

**Status:** DONE dev.

**Answer:** Real Money now enters the composite directionally: an above-average RM long contributes
negative (long). Today RM reads −0.59 signed against a raw z of +0.59. Every Layer 2 and Layer 3 row now
leads with the signed value that votes, with the raw z and the 5-year window it is measured against
shown beside it or on hover, and the row colour follows that signed value. This also lines Layer 3 up with
Liquidity Exit, which reads RM's raw percentile: low RM is the bearish side in both.

Evidence: `src/sentiment_superindex/engine/superindex.py` (`SIGN_FLIPPED_KEYS`, `z_raw`),
`tests/test_ssi_superindex.py::TestRohit12OctWeightingAndSign`, Vue `server/utils/sentiment-mapper.ts`.

## Q2 — Item 13, Runic fixes A–E on dev and prod

**Status:** dev done; prod pending deploy.

**Answer (assumes A–E = the Combo A–E card corrections from your 28 Sep check):** All five are live on dev:
A relabelled "Easy money or tight money", B single 74.8% 3M figure (n=274), C needs a recorded entry
date and "CPI not hot" can only cancel C, D 56.5% 1W / 43.5% 2W (n=46), E shows PENDING / WATCH 2 of 3
with CFTC as the one unmet leg. They go to prod with the next promotion, together with this batch.

Evidence: job status 2026-10-03 entries 1–6; commit `d58f0c7b5`; Vue `a0eabc2`.

## Q3 — Item 16, Put/Call ("Confirm which way it was")

**Status:** DONE dev.

**Answer:** It was already the right way: a high put/call reads bullish (long). Today's 0.744 is below its
5-year mean of 0.780 (SD 0.099), so it reads +0.36, slightly short. The page now shows the 5-year mean,
SD and the window dates on the Put/Call row.

## Q4 — Item 16, Layer 4 sizing 1.20x

**Status:** DONE dev.

**Answer:** The 1.20x is not VIX × trend. It comes from Layer 2 alone: 1.20x when Layer 2 confirms the
same side as the active SSI leg, 1.00x when contested, 0.80x otherwise. It scales that SSI leg's
position size; the VIX, trend and credit lines in Layer 4 are context only. In the portfolio ceiling it
is capped at 1.00x, so there it can only reduce exposure. With "short confirmed" it scales the short leg
only; the long leg is not boosted. The page row now says this and shows each leg's multiplier.

Found and fixed along the way: the multiplier now checks which side Layer 2 confirmed before applying,
and an inactive leg always stays at 1.00x.

## Q5 — Item 16, RM−FM divergence "raw 0, z +0.41"

**Status:** DONE dev.

**Answer:** That 0 was real, not a missing-data default. On 29 Sep RM and FM sat on the same 3-year
percentile, so the gap was 0; against a 5-year mean of +17.3 (SD 41.8) that gives z −0.41, flipped
to +0.41. Separately, any row that is not scored (missing, expired or too little history) now shows
"no data" with the reason, instead of a figure with a z beside it.

## Q6 — Item 11, RBSA vs COT Fast Money

**Status:** DONE (study). Full report: `docs/ssi_validation/rohit_12oct/Q6_rbsa_vs_cot_fm.md`;
chart `Q6_rbsa_vs_cot_fm_z.png`.

**Answer:** The correlation is weak: 0.08 in weekly levels and 0.09 in weekly changes, R² 0.007
over 380 weeks (Jun 2019 → Oct 2026; RBSA cannot start earlier because DBMF launched May 2019). The
sign is unstable year to year (−0.60 in 2021, +0.68 in 2020). Neither series predicts forward SPX at
1, 4 or 12 weeks (no |t| ≥ 2). At the extremes RBSA behaves like momentum, not contrarian:
RBSA z ≥ +1.5 was followed by +6.8% over 12 weeks (91% up, ~7 separate episodes), RBSA z ≤ −1.5 by
−0.8%. That is the opposite of how it votes in SSI, though on very few episodes.
Recommendation: keep the 15% cap now, and take RBSA out of the Layer 3 score (show it for context
only) at the next weight review rather than flip its sign on ~7 episodes. Your call on whether its 15%
then goes pro rata to FM / RM / RM−FM or Layer 3 runs at 85%.

## Q7 — Item 12, NAAIM

**Status:** DONE (recommendation). Report `Q7_naaim_recommendation.md`; backtest CSVs `Q7_naaim_*.csv`.
Interim rule live on dev: Layer 1 on three inputs, AAII and CNN take none of NAAIM's 35%, Put/Call
rises to its 1.5x ceiling (20% → 30%) and the remaining 25% shrinks Layer 1 (partial-layer header shown).

**Answer:** Recommend pay. One correction on the tier: per naaim.org, $600/yr is the Professional
Partner tier (password access, no commercial use); commercial use and redistribution need Program
Partner at $1,500/yr (introductory rate, attribution line on the page). Worth confirming with NAAIM
before paying.

| Option | Cost | Effect on Layer 1 / thresholds (weekly, 2016 → Jul 2026, 512 weeks) |
|---|---|---|
| Pay | $1,500/yr | Current calibration holds: long −0.60 / short 0.85 fire 1.2 / 0.4 times a year; 12w SPX after long entries +4.6% (n=27, 78% up) |
| Replace | Investors Intelligence ~$335–395/yr (history licence unpriced); free fund-beta proxies correlate −0.38…+0.24 with NAAIM; a free SPY-trend proxy correlates 0.69 but is price momentum we already count (0.71 with CNN) | Best free proxy keeps thresholds roughly in place (−0.61 / 0.83) but double-counts momentum |
| Drop (interim rule) | $0 | Composite spread narrows 19%: the 0.85 short level never fires in 10.6 years, long-level fires halve (0.57/yr); keeping today's trigger frequency needs levels of −0.46 / +0.72 — a recalibration |

Forward-return groups are 27–38 entries each, so those differences are directional only.

## Q8 — Item 14, the 1.5x redistribution multiplier

**Status:** DONE dev (rule live) + sweep. Report `Q8_redistribution_cap_sweep.md`; graph (e)
`Q8_graph_e_nominal_vs_effective_weights.png`.

**Answer:** Recommend keeping 1.5. Over 615 weeks (2015–2026) the cap only binds in Layer 1 when
Put/Call or NAAIM is missing (49 weeks); Layer 2 never needed it, and Layer 3 only lacked RBSA before
mid-2019, which FM/RM/RM−FM absorb at any cap ≥1.25. At 1.5 no input exceeds 52.5% of its layer and the
composite is within 0.03 of a 2.0 cap; 1.25 moves it by up to 0.105 and 1.0 shrinks Layer 3 on 39% of
weeks.

## Q9 / Q10 — 9 Oct items 1 and the 24 Aug data break

**Status:** DONE dev; prod still on the old series until promotion.

**Answer:** Yes. The COT series is restated in one unit (E-mini equivalents) from 2006-06-13 to
2026-10-06. Across 25 Apr → 2 May 2023 the published line jumps 4.81x (FM) / 5.09x (RM, OI); the
restated series moves 0.98x / 1.01x, inside a normal week. FM/OI and RM/OI were continuous even in the
old line, which confirms it was a unit change. Chart and CSV:
`Q10_cftc_unit_break.png`, `Q10_cftc_unit_break_weekly.csv`.

## Q11 — 9 Oct item 2, excess-hit horizon

**Answer:** 12 weeks for SQUEEZE, 4 weeks for Liquidity Exit (`cftc_grid_v2.py:232`). The 9 Oct re-run
(net / OI, full history, your levels and pass/fail rules a–e) states the horizon in each table: see Q16
(graded at 8w for SQUEEZE, since rule e asks it to pay within 4–8w, and 4w for Liquidity Exit; 4w, 8w
and 12w are all shown).

## Q12 — 9 Oct item 5, RBSA 15% and COT down-weighting

**Status:** DONE dev.

**Answer:** Dev now shows RBSA at 15%, and the latest COT print is no longer down-weighted. Freshness is
measured from the Friday release, not the Tuesday position date, and staleness now means missed
releases: one miss carries the last print at full weight with a flag; two or more drop it and its weight
goes only to eligible inputs under the 1.5x cap — never RBSA or CNN F&G — with the rest shrinking the
layer. The Tuesday dating was the original cause; the remaining down-weighting came from carry
penalties (0.18 on FM) applied the day after each release, which are now retired.

## Q13 — 9 Oct item 6, tests #8 and #14

**Status:** DONE (re-run 13 Oct on a true 4-week change).

**Answer:** Both were run. #8: a 4-week HYG/LQD fall below −1.5% fired 106 times since 2010; VIX
crossed 25 a median 2 days later, and the change leads SPX (Granger p 0.03–0.04 at 1–3 lags). #14:
17 events, average +2.7% over 12 weeks, so not a bearish signal on its own. The card now reads
"HYG/LQD 4-week change < −1% (unvalidated)".
Found and fixed along the way: the change is now measured over 20 trading sessions (4 weeks); it
had been 28 sessions.

## Q14 — 9 Oct item 7, one sample start date

**Answer:** 2009-06-02 for every COT analysis (first full 156-week window on the restated series); raw
TFF data starts 2006-06-13. The SSI composite history starting 2015-01-01 is a separate series. Older
reports on other dates are marked superseded. `docs/ssi_validation/SAMPLE_START.md`.

## Q15 — 9 Oct item 9, rolling vs full history

**Status:** DONE (study). Report `Q15_rolling_vs_full_history.md`; drift and skill CSVs `Q15_*.csv`.
Not yet applied to the engine or page labels; that is the follow-up once you agree the mapping.

**Answer:** Agree on 12 of 15, change 3. Method: drift check per series (mean shift, range change, how
long the full-history percentile sits pinned in one decile), then point-in-time skill against forward
SPX at 4 and 12 weeks for rolling 5y vs expanding full history.

| Series | Your call | Ours | One-line reason |
|---|---|---|---|
| COT FM net / OI | Full | Rolling 3y | Mean fell 1 SD since 2022; on full history it sits in the bottom decile 48% of 2024–26; no skill either way |
| COT RM net / OI | Full | Rolling 3y | Range doubled; full history keeps it in the top decile 69% of 2024–26 |
| HY OAS | Full | Rolling 3y (forced) | FRED now only serves this series from Oct 2023 |
| VIX, VIX/VIX3M | Full | Agree | Mean-reverting, same skill both ways |
| HYG/LQD 4-week change | Full | Agree | Stationary |
| McClellan, % > 200DMA, NH share | Full | Agree | Bounded, stable |
| AAII, CNN F&G | Full | Agree | AAII scores better on full history at 12 weeks |
| NAAIM | Full | Agree (watch) | Mean rose 52 → 73 but full history still scores better |
| Put/Call | Rolling | Agree, 5y | Level fell 0.92 → 0.78 after 2020 |
| SKEW | Rolling | Agree, 5y | Mean 116 → 141, range doubled |
| RBSA | Rolling | Agree | Already scaled to a trailing 3-year max |

In most rows the two windows score within noise of each other, so the calls rest mainly on the drift
check. Two engine points follow from it: the SSI's COT inputs are raw contract counts (open interest
is down about 60% since 2008), so they should move to net / OI first; and Layer 2 uses the HYG/LQD level,
which trends, so either switch it to the 4-week change or keep it on a rolling window. Proposed label
format: "3-year rolling percentile (2023-10 → 2026-10)" / "full-history percentile (1990-01 → 2026-10)".

## Q16 — 9 Oct items 8 and 4, COT re-run on net / OI against your pass rules

**Status:** DONE (study, 15 Oct). Report `docs/ssi_validation/rohit_12oct/Q16_cot_netoi_rerun.md`; CSVs
`Q16_cot_netoi_{summary,horizons,episodes}.csv`.

**Answer:** None of the levels passes, so per your rule neither flag is published, and FM < 10 / FM ≥ 80
stay labelled unvalidated and unused. On the restated series, net / OI ranked against full history,
2009-06-02 to 2026-10-06: SQUEEZE FM bottom 5% / 10% gets 11–18 episodes but only 45–50% beat a normal
8-week period (par 54%), and the RM-above-median check does no better. Liquidity Exit at RM bottom
10/20% with FM top 10/20% gets 6–14 episodes and 33–57% excess-hit at 4 weeks. Its down episodes are much
worse than a typical down month (mean −4.8% to −7.3% vs −3.3%), but there are only 2–5 of them, and the
up episodes are as frequent. Nothing passes under a no-look-ahead rank or with entry on the Friday release
either. One rule looks wrong to me: on full-history ranking the bottom-5% FM weeks fall almost entirely in
2022–26, and every RM-bottom week is before May 2023, so the before/after test cannot be passed by
construction. That supports the rolling 3-year rank from Q15. The Median DD column was the minimum of the
horizon returns, not a drawdown, which is why it went positive. It is now the worst fall over the 4 weeks
after entry, and every value is ≤ 0. The dated episode lists, with down vs up means and medians, are in
the report.

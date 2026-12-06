#!/usr/bin/env python3
"""Rows for the 'ssi' tab of the mindwealth todos sheet (Rohit's COT/SSI mail thread, 4 Aug -> 12 Oct 2026).

Column layout copies the 'wtssp replies' tab:
A title | B (blank) | C Rohit's message | D Task Details | E Who | F Status | G Divyanshu's Reply |
H Detailed reply | I DATE DONE BY | J Feedback from Rohit | K Divyanshu's reply to feedback

Writes docs/ssi_validation/rohit_12oct/ssi_sheet_rows.json. Nothing is sent to Google from here.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "ssi_validation" / "rohit_12oct" / "ssi_sheet_rows.json"

HEADER = ["cursor chat", "", " Rohit's message", "Task Details", "Who will work on this?", "Status",
          "Divyanshu's Reply", "Detailed reply", "DATE DONE BY", "Feedback/Remarks/Comments from Rohit Sir",
          "Divyanshu's reply to feedback"]

M_DATA = "Mail 9 Oct 2026, 19:36 NZT — \"Re: cftc data file you had shared / june data gap report\""
M_17 = "Mail 9 Oct 2026, 19:48 NZT — \"Fwd: CTFC grid results, SQUEEZE, LIQUIDITY EXIT thresholds for signoff\" (items 1–7, written 8 Oct 23:48)"
M_89 = "Mail 9 Oct 2026, 20:07 NZT — same thread, \"ALSO\" (items 8–9)"
M_12 = "Mail 12 Oct 2026, 19:38 NZT — \"Re: COT squeeze / liquidity exit — correction to item 3, plus items 10–16\""
M_24A = "Mail 24 Aug 2026, 23:17 NZT — \"Re: CTFC grid results, SQUEEZE, LIQUIDITY EXIT thresholds for signoff\" (quoted in the 9 Oct forward)"
M_04A = "Mail 4 Aug 2026, 12:58 NZT — same thread (quoted in the 9 Oct forward)"
EV = "Evidence pack: docs/ssi_validation/rohit_12oct/ (ANSWERS_DRAFT.md has the per-question answers)."

DONE_DEV = "Completed on dev — prod pending"
DONE = "Completed"
PROG = "Inprogress"
TODO = "Not started"
ASK = "Waiting on Rohit's answer"


def row(title, msg, details, status, reply="", detailed="", date_done=""):
    return [title, "", msg, details, "Divyanshu", status, reply, detailed, date_done, "", ""]


ROWS = [
    # ---------------- 9 Oct, CFTC data-file thread ----------------
    row(
        "CFTC data — confirm the 24 Aug data problems were fixed",
        f"{M_DATA}\n\"please confirm all this was fixed?\" (refers to his 24 Aug findings: file named 2006_2026 but starting 2010, 5x unit break on 2 May 2023, rebuild-from-2003 ask, June data-gap report)",
        "What he asked: confirm the CFTC history problems from 24 Aug are fixed.\n"
        "Status evidence: COT series restated into E-mini-equivalent units from 2006-06-13 (commit f2e8fc78b, 24–25 Aug); export now runs to 2026-10-06 with 'unit breaks: none' (macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv). The legacy published line still shows the 4.95x break on 2023-05-02 (kept for comparison). Pre-2006 TFF does not exist, so 'rebuild from 2003' cannot be done; the June data-gap report's CFTC claim is withdrawn in data_gap_report_2026-06-06.md (addendum). Analysis start set to 2009-06-02.\n"
        "Remaining: prod still runs the pre-restatement CSV — needs the dev→prod promotion (migration blocks 2026-10-03 and 2026-10-13). Reply not sent.\n"
        f"{EV}",
        DONE_DEV,
        "Draft (not sent): Yes on dev. The COT series is restated in one unit (E-mini equivalents) from 13 Jun 2006 to 6 Oct 2026 with no break left, the analysis starts 2 Jun 2009, and the June report's CFTC line is withdrawn since TFF data does not exist before 2006. Prod moves over with the next promotion.",
        "", "2026-10-13",
    ),
    # ---------------- 9 Oct items 1–7 ----------------
    row(
        "Item 1 — Show COT restated across the 2 May 2023 break (chart/CSV)",
        f"{M_17}\n\"1) Data break: has the COT series been restated in one unit across the ~5x jump on 2 May 2023? Show me a chart or CSV of Fast Money and Real Money net either side of that date.\"",
        "Done: chart docs/ssi_validation/rohit_12oct/Q10_cftc_unit_break.png and CSV Q10_cftc_unit_break_weekly.csv (Nov 2022 → Oct 2023, restated vs legacy).\n"
        "Numbers: 25 Apr → 2 May 2023 the published line jumps FM 4.81x, RM 5.09x, OI 5.09x; the restated series moves FM 0.98x, RM 1.01x, OI 1.01x — inside a normal week (5–95% weekly range FM 0.75–1.25x, RM 0.91–1.14x). FM/OI and RM/OI stay continuous even on the old line, which proves it was a unit change.\n"
        "Remaining: send chart + CSV (attach directly — Drive links did not open for him on 24 Aug).",
        DONE,
        "Draft (not sent): Yes, restated. Across 25 Apr → 2 May 2023 the old line jumps 4.8x (FM) and 5.1x (RM, OI); the restated series moves 0.98x / 1.01x, a normal week. Chart and CSV attached.",
        "", "2026-10-13",
    ),
    row(
        "Item 2 — Re-run grids from 2 Jun 2009 + state the excess-hit horizon",
        f"{M_17}\n\"2) Re-run: with the analysis starting 2 Jun 2009 on the restated data, please send the new grids with the par row, collapsed episodes, excess-hit, and the before/after May 2023 split for any surviving cell. Please also state which horizon the excess-hit table uses.\"",
        "Partly done: v2 grids on restated data, 2009-06-02 → 2026-08-25 (900 weeks), with par row, collapsed episodes and seam split (macro_intelligence/analysis/ssi_validation/csv/03_*, 04_* v2 files; 26 Aug report). Horizon: excess-hit is 12 weeks for SQUEEZE and 4 weeks for Liquidity Exit (src/sentiment_superindex/analysis/cftc_grid_v2.py:232).\n"
        "Remaining: those grids rank on a 156-week rolling percentile; his item 8 now fixes the levels (net/OI, full history) and pass rules a–e, so the grids to send are the item-8 re-run (separate row). v2 files are uncommitted.",
        PROG,
        "Draft (not sent): The excess-hit table uses 12 weeks for Squeeze and 4 weeks for Liquidity Exit. The restated grids from 2 Jun 2009 exist; I'm sending them in the item 8 format (your levels, pass/fail a–e) so you get one report, not two.",
    ),
    row(
        "Item 3 — Squeeze 'FM <10th' / Liquidity Exit 'FM ≥80th' placeholders (corrected 12 Oct)",
        f"{M_17}\n\"3) Placeholders: ... Please remove them (page, banner and Overwatch) until sign-off, and tell me where 10 and 80 came from.\"\n{M_12}\n\"Correction to item 3 ... They came from me — my Q5 answer on 24 Aug told you to ship those placeholders ... KEEP AS TEMOORARY on page, banner and Overwatch until sign-off.\"",
        "Final instruction (12 Oct): keep both on page, banner and Overwatch as TEMPORARY / unvalidated until sign-off; FM≥80 was never a tested cell and FM<10 may be a unit-break artifact. His 'where did 10 and 80 come from' is answered by himself.\n"
        "Current state: the API publishes pattern rules with sign-off status; flags are shown as unvalidated (cftc.positioning_patterns_signoff = held). No change needed now.\n"
        "Remaining: replace/remove after the item-8 re-run picks a level or 'no flag'.",
        PROG,
        "Draft (not sent): Noted — both stay on the page, banner and Overwatch marked unvalidated until the item 8 re-run decides the level or no flag.",
    ),
    row(
        "Item 4 — Liquidity Exit: dated episodes, down/up mean & median, fix Median DD",
        f"{M_17}\n\"4) Liquidity exit: once restated, send the dated episode list, the average and median return of the down vs up episodes separately, and a fixed Median DD column (it showed positive values).\"",
        "Partly done: dated episode list exists (04_liquidity_exit_grid_v2__rows__episodes.csv, 378 rows); per-horizon avg/median of positive and negative episodes exist in the v2 rows CSV but no presented table.\n"
        "Not done: Median DD is still the v1 calculation (median of the lowest forward return, src/sentiment_superindex/analysis/cftc_grid.py:45-55) which can be positive; v2 has no DD column.\n"
        "Context: the RM-low leg has not fired since 2022 (RM persistently net long) — likely a spec issue, not a threshold issue.\n"
        "Remaining: build the true max-drawdown-within-window column and the down/up table inside the item-8 re-run report.",
        TODO,
    ),
    row(
        "Item 5 — RBSA at 15% on the page; stop down-weighting the latest COT; Tuesday vs Friday root cause",
        f"{M_17}\n\"5) RBSA cap and staleness: thanks for agreeing the 15% cap on 4 Oct. When will the page show it, i.e. RBSA at 15% and the latest COT release (29 Sep) no longer down-weighted? Is the root cause the one I raised on 2 Aug (COT dated to Tuesday positions instead of Friday release)?\"",
        "Done on dev (13 Oct): RBSA effective weight now 15% (was 39.2% on dev, 55.2% on prod); latest COT print scored at full weight.\n"
        "Root cause: two parts. (1) The Tuesday dating — fixed on dev in Sept (freshness now measured from the Friday release, staleness.py publication_lag_days). (2) The remaining down-weighting came from Test 21 carry penalties (FM 0.18, RM 0.29) applied the day after every release, with the lost weight renormalised onto RBSA. Penalties retired; new rule = missed releases (row 'Item 14').\n"
        "Files: macro_intelligence/SSI_CONFIG.yaml, src/sentiment_superindex/data/staleness.py, engine/superindex.py. Tests pass (197).\n"
        "Remaining: prod promotion (prod still ages COT from Tuesday, stale_days 7, RBSA 55%).",
        DONE_DEV,
        "Draft (not sent): Dev now shows RBSA at 15% and the latest COT print at full weight. The Tuesday dating was the first cause and is fixed; the rest came from carry penalties applied the day after each release, which are now retired. It reaches the live page with the next prod promotion.",
        "", "2026-10-13",
    ),
    row(
        "Item 6 — Tests #8 (HYG/LQD 4-week change) and #14 (gross/net divergence); label the card's period",
        f"{M_17}\n\"6) Tests #8 (HYG/LQD 4-week change) and #14 (gross/net divergence) from the 25 May Open Questions list: run or not? ... Please label the card with the period the change is measured over, e.g. 'HYG/LQD 4-week change < -1%'.\"",
        "Both run; re-run 13 Oct on a true 4-week change.\n"
        "#8: HYG/LQD 4-week fall below −1.5% fired 106 times since 2010; VIX crossed 25 a median 2 days later; Granger p 0.03–0.04 at lags 1–3 (docs/ssi_validation/08_hyg_lqd_widening.md).\n"
        "#14: 17 events, average +2.7% over 12 weeks — not bearish on its own (14_gross_net_divergence.md).\n"
        "Found and fixed: the 'four-week' change was 28 trading sessions (~5.6 weeks); now 20 sessions (yahoo_inputs.HYG_LQD_4W_SESSIONS) in the flag and both tests.\n"
        "Card now reads 'HYG/LQD 4-week change < −1% (unvalidated)' (Vue sentiment-mapper.ts).\n"
        "Remaining: prod promotion; note the Layer 2 HYG/LQD input is the ratio level, not the change (see Item 9 row).",
        DONE_DEV,
        "Draft (not sent): Both were run. #8: a 4-week HYG/LQD fall below −1.5% fired 106 times since 2010 and VIX crossed 25 a median 2 days later. #14: 17 events averaging +2.7% over 12 weeks, so not bearish alone. The card now says 'HYG/LQD 4-week change < −1%'.",
        "", "2026-10-13",
    ),
    row(
        "Item 7 — One sample start date everywhere",
        f"{M_17}\n\"7) Please state one sample start date and use it in every document.\"",
        "Done: docs/ssi_validation/SAMPLE_START.md — raw TFF data 2006-06-13; every COT analysis starts 2009-06-02 (first full 156-week window); SSI composite history 2015-01-01 is a separate series. Week counts 899 vs 900 are the same start with different end dates. Six older CFTC reports carry a 'Superseded (2026-10-13)' banner.",
        DONE,
        "Draft (not sent): 2 Jun 2009 for every COT analysis (first full 156-week window); raw data starts 13 Jun 2006. Older reports on other dates are marked superseded.",
        "", "2026-10-13",
    ),
    # ---------------- 9 Oct items 8–9 ----------------
    row(
        "Item 8 — COT re-run: net/OI, full history, fixed levels, pass/fail a–e",
        f"{M_89}\n\"8) Levels and pass/fail rules for the re-run ... Measure positioning as net / open interest, ranked against the full history. Test only: Squeeze = FM bottom 5% / 10% (+ 'RM above median' once); Liquidity exit = RM bottom 10% / 20% AND FM top 10% / 20%. Pass only if ALL: a) ≥~8 episodes (show ≥4) b) ≥70% beat normal; mean beats, median not clearly worse c) works pre/post May 2023 and 2009-17 / 2018-26 d) neighbours similar e) squeeze pays in 4-8w; liquidity exit down episodes clearly worse.\"\n{M_12}: \"The pass/fail rules in item 8 stand unchanged ... If none pass, we show no flag ... If you think a rule is wrong, say so in the report rather than changing it.\"",
        "Not started as specified. Prior evidence (rolling percentile, 26 Aug): FM bottom 5% excess-hit ~46%, bottom 10% ~67% — both under the 70% rule; Liquidity Exit RM-low leg silent since 2022. Likely outcome 'no flag', but must be reported against a–e as written.\n"
        "Inputs ready: restated CSV to 2026-10-06 with OI (cftc_tff_sp500_fm_rm_2006_2026.csv).\n"
        "Remaining: build net/OI full-history ranks, run the 2 + 4 + check cells, grade each a–e, include item 2 horizon + item 4 tables, attach CSVs.",
        TODO,
    ),
    row(
        "Item 9 — Rolling vs full-history normalisation per series + label every percentile",
        f"{M_89}\n\"9) Rolling vs full history: for each SSI and COT variable ... validate them with the data ... check each series for drift ... compare how well the rolling and full-history versions predict forward SPX ... Then label every percentile on the page with its period and type.\"",
        "Study done 13 Oct: docs/ssi_validation/rohit_12oct/Q15_rolling_vs_full_history.md (+ Q15_*.csv). Agree on 12 of 15; change COT FM net/OI and RM net/OI to rolling 3y (mean fell 1 SD / range doubled; full-history percentile pinned in one decile 48–69% of 2024–26) and HY OAS to rolling 3y (FRED now serves only from Oct 2023).\n"
        "Also found: SSI's COT inputs are raw contract counts (OI down ~60% since 2008) → should move to net/OI; Layer 2 uses HYG/LQD level, which trends.\n"
        "Page: each component now shows its z window ('rolling 5-year mean … SD … (dates)') on hover; full per-percentile labels wait for his OK on the mapping.\n"
        "Question for Rohit: OK to apply the mapping (COT net/OI + HY OAS rolling 3y, rest as you suggested) to the engine and page labels?",
        ASK,
        "Draft (not sent): I agree with 12 of your 15. I'd change COT FM and RM net/OI and HY OAS to rolling 3-year: the COT ratios have drifted (full history leaves them stuck in one decile 48–69% of the last two years) and FRED now only serves HY OAS from Oct 2023. OK to apply this to the engine and label every percentile?",
    ),
    # ---------------- 12 Oct items ----------------
    row(
        "Item 10 — Real Money directional; show signed contribution; align with Liquidity Exit",
        f"{M_12}\n\"10) Make RM directional, not contrarian: an above-average RM long must contribute negative to the composite ... show the signed contribution — the z actually entering the composite — as the primary number, with the raw z next to it or on hover ... Apply the same rule to every Layer 2 and Layer 3 row ... Make Layer 3 consistent with [Liquidity Exit's raw RM percentile] before the re-run. One line back on what you changed.\"",
        "Done on dev (13 Oct): cftc_rm_net added to SIGN_FLIPPED_KEYS (engine/superindex.py). Live: raw z +0.59 → signed −0.59 (contribution −0.178). Every component publishes z_raw, sign_flipped, band_mapped and its z window. Vue: Layer 2/3 rows lead with the signed value, raw z beside/hover, colour by side. Consistent with Liquidity Exit (low RM = bearish in both).\n"
        "Tests: TestRohit12OctWeightingAndSign; Vue spec 18/18. SSI history rebuilt (level corr vs old 0.87).\n"
        "Remaining: prod promotion; send the one-line reply.",
        DONE_DEV,
        "Draft (not sent): RM now counts directionally, so an above-average RM long contributes negative (today −0.59 signed vs +0.59 raw z), every Layer 2 and 3 row leads with the signed value with raw z beside it, and Layer 3 now reads RM the same way as Liquidity Exit.",
        "", "2026-10-13",
    ),
    row(
        "Item 11 — RBSA vs COT Fast Money tracking test + graph (d) + Layer 3 recommendation",
        f"{M_12}\n\"11) Regress RBSA on COT Fast Money week to week and report the correlation. Then test whether either predicts forward SPX at 1, 4 and 12 weeks, split at roughly ±1 SD and beyond ±1.5 SD ... Send the chart of both series on one axis. Keep the 15% cap in place regardless of the result. If the correlation is weak, come back with a recommendation on whether RBSA belongs in Layer 3 at all.\"",
        "Study done 13 Oct: docs/ssi_validation/rohit_12oct/Q6_rbsa_vs_cot_fm.md, chart Q6_rbsa_vs_cot_fm_z.png (graph d).\n"
        "Numbers: 380 weeks (Jun 2019 → Oct 2026; DBMF launched May 2019). Correlation 0.08 levels / 0.09 weekly changes, R² 0.007; yearly sign swings −0.60 (2021) to +0.68 (2020); no lead/lag. Neither predicts SPX at 1/4/12w (no |t| ≥ 2). At extremes RBSA acts like momentum: z ≥ +1.5 → +6.8% 12w (91% up, ~7 episodes).\n"
        "15% cap kept (RBSA never receives redistributed weight).\n"
        "Question for Rohit: remove RBSA from the Layer 3 score (context only) at the next weight review? If yes, does its 15% go pro rata to FM/RM/RM−FM or does Layer 3 run at 85%?",
        ASK,
        "Draft (not sent): Correlation is weak, 0.08 over 380 weeks, and neither series predicts SPX at 1, 4 or 12 weeks; at the extremes RBSA behaves like momentum, the opposite of how it votes. I'd keep the 15% cap now and take RBSA out of the score at the next weight review — should its 15% go to FM/RM/RM−FM or should Layer 3 run at 85%? Chart attached.",
    ),
    row(
        "Item 12 — NAAIM: one recommendation with costs + interim weighting",
        f"{M_12}\n\"12) NAAIM — recommend one option, with numbers. $600/yr Program Partner including 20+ years of history, commercial use needs their permission. Give me: pay, replace (and with what), or drop and redistribute ... Until I decide: hold the layer at three inputs with weights renormalised and the partial-layer header showing. Do not let AAII or CNN F&G absorb NAAIM's 35%.\"",
        "Recommendation done 13 Oct: docs/ssi_validation/rohit_12oct/Q7_naaim_recommendation.md.\n"
        "Pay: per naaim.org $600/yr is Professional Partner (no commercial use); Program Partner (commercial + redistribution) is $1,500/yr intro rate. Replace: Investors Intelligence ~$335–395/yr (history licence unpriced); free fund-beta proxies correlate −0.38…+0.24 with NAAIM; SPY-trend proxy 0.69 but double-counts momentum. Drop: composite spread narrows 19%, 0.85 short level never fires 2016–2026, long fires halve → thresholds would need ≈ −0.46 / +0.72.\n"
        "Interim live on dev: AAII and CNN blocked; Put/Call rises to its 1.5x cap (20% → 30%); remaining 25% shrinks Layer 1 (layer at 75% of its 40%); partial-layer header shows.\n"
        "Questions for Rohit: (1) pay $1,500/yr Program Partner, replace, or drop & recalibrate? (2) interim: OK that the 25% NAAIM cannot place shrinks Layer 1 rather than being renormalised (your 'renormalised' vs 'AAII/CNN must not absorb')?",
        ASK,
        "Draft (not sent): Recommend pay. One correction: on naaim.org the $600 tier has no commercial use; Program Partner with commercial rights is $1,500/yr. Dropping NAAIM narrows the composite 19% and the 0.85 short level never fires in 10 years, so thresholds would need resetting to about −0.46 / +0.72. Until you decide, Layer 1 runs on three inputs with only Put/Call taking extra weight (20% → 30%) and the rest shrinking the layer.",
    ),
    row(
        "Item 13 — Runic fixes A–E on dev and prod",
        f"{M_12}\n\"13) Runic fixes A–E — please confirm whether this has been corrected and incorporated on both dev and prod?\"",
        "Assumed A–E = the Combo A–E card corrections from his 28 Sep check (job status 2026-10-03 entries 1–6): A 'Easy money or tight money' label; B single 74.8% 3M (n=274); C needs recorded entry_date, 'CPI not hot' only cancels; D 56.5% 1W / 43.5% 2W (n=46); E PENDING / WATCH 2 of 3 with CFTC unmet.\n"
        "Dev: done (commit d58f0c7b5, Vue a0eabc2; API-verified 3 Oct). Prod: not done — prod clone last merged 20 Aug; commit not on GitHub (push token invalid).\n"
        "Question for Rohit: confirm A–E means the Combo A–E card fixes.\n"
        "Remaining: push (fix token) → merge chatbot-prod → prod migration (entry_date) → deploy.",
        PROG,
        "Draft (not sent): Taking A–E as the Combo A–E card fixes from your 28 Sep check: all five are live on dev and go to prod with the next promotion. Please tell me if you meant a different list.",
    ),
    row(
        "Item 14a — Staleness = missed scheduled releases; capped redistribution; never RBSA / CNN",
        f"{M_12}\n\"14) Stale means a scheduled release was missed (COT Friday, AAII Thursday), not data age. One miss: carry the last value forward, show the flag, change no weights. Two or more consecutive: shrink the layer's share of the composite pro rata ... never RBSA, never CNN F&G ... no input's effective weight may exceed 1.5x its nominal — RBSA stops at 22.5% ... Weight that can't be placed ... the layer's contribution to the composite shrinks by that amount.\"",
        "Done on dev (13 Oct): weekly carry cap 8 → 13 days from the release date (one miss carried at full weight, two dropped); missed_releases flag per input; Test 21 penalties retired; dropped weight goes pro rata only to eligible inputs under 1.5x cap; never_receive = RBSA, CNN (+ AAII in Layer 1 while NAAIM is open); unplaced weight shrinks the layer's composite share (build_superindex). Live: RBSA 15%, Layer 1 share 0.75.\n"
        "Files: SSI_CONFIG.yaml (staleness, redistribution), config.py, data/staleness.py, engine/superindex.py, positioning.py. Tests 197 pass.\n"
        "Note: '15% regardless' (item 11) vs 'RBSA stops at 22.5%' (item 14) resolved by your own 'never reallocate to RBSA' — RBSA stays at 15%.\n"
        "Remaining: prod promotion.",
        DONE_DEV,
        "Draft (not sent): Done on dev: one missed release carries with a flag and no weight change, two or more drop the input, its weight goes only to eligible inputs under the 1.5x cap (never RBSA or CNN), and whatever can't be placed shrinks the layer. RBSA stays at 15% since it never receives weight.",
        "", "2026-10-13",
    ),
    row(
        "Item 14b — Sweep the 1.5x cap (1.0–2.0) + graph (e) nominal vs effective weights",
        f"{M_12}\n\"Then test the 1.5 multiplier. Sweep it from 1.0 to 2.0 in 0.25 steps over the historical record. For each value report how often a layer shrank, by how much on average, and the maximum effective weight any single input reached. Recommend a value with a one-line reason. Separately, add graph (e) — nominal versus effective weights over time.\"",
        "Done 13 Oct: docs/ssi_validation/rohit_12oct/Q8_redistribution_cap_sweep.md (+ csv), graph (e) Q8_graph_e_nominal_vs_effective_weights.png; script scripts/ssi_redistribution_cap_sweep.py.\n"
        "615 weekly dates 2015–2026. Layer 1 partial 49 weeks (Put/Call 36, NAAIM 9); Layer 2 never; Layer 3 238 weeks (RBSA pre-2019 only). Cap 1.0: L3 shrinks 38.7% of weeks; ≥1.25: never. Max single input at 1.5 = NAAIM 52.5%. Composite vs 1.5: 1.25 differs up to 0.105, 1.75/2.0 up to 0.030.\n"
        "Recommendation: keep 1.5.\n"
        "Remaining: graph (e) is a PNG — not yet on the page.",
        DONE,
        "Draft (not sent): Keep 1.5. Over 615 weeks it only binds in Layer 1 when Put/Call or NAAIM is missing; at 1.5 no input exceeds 52.5% of its layer and the composite stays within 0.03 of a 2.0 cap, while 1.25 moves it by up to 0.105. Graph (e) attached.",
        "", "2026-10-13",
    ),
    row(
        "Item 15 — Open Questions #1/#2: test the ±0.6 composite triggers (and threshold sweeps)",
        f"{M_12}\n\"15) ... Also run #1 and #2 (trigger sweeps) ... On #1 and #2: the ±0.6 composite triggers have never been tested either, and they're live.\"",
        "Done on the rebuilt history (13 Oct): docs/ssi_validation/rohit_12oct/Q4_ssi_performance.md (+ Q4_ssi_level_sweep.csv). Baseline: any day → S&P +3.05% over 3m.\n"
        "Long −0.6: 15 episodes, 3m +4.20% (CI +1.2…+7.6), but −1.33% in the first month; random-entry p 0.26 (not distinguishable from random). Long −0.8: 10 episodes, +7.37%, 80% up, p 0.018 — the only level that beats random dates. Short +0.6: 12 episodes, 3m +2.89%, S&P down only 25%; every short level 0.4–0.9 fails (higher SSI → stronger rally).\n"
        "Question for Rohit: move the long trigger to about −0.8 and turn the short side into a display-only caution flag (no sizing)?",
        ASK,
        "Draft (not sent): Tested on the rebuilt history. −0.6 long: +4.2% over 3m but it fires early (−1.3% in the first month) and is not distinguishable from random dates; −0.8 is the only level that is (+7.4%, 8 of 10 up). No short level works: after +0.6 the S&P fell only 25% of the time. Suggest −0.8 for the long trigger and a display-only short caution flag — OK?",
    ),
    row(
        "Item 15 — Open Question #10: sweep the 0.5 Layer 2 vote threshold (0.3–0.8)",
        f"{M_12}\n\"On #10: sweep the vote threshold from 0.3 to 0.8 in 0.1 steps and report which produces the best composite against forward SPX. 0.5 has never been tested and it's gating every input on the page.\"",
        "Not started. Related evidence (13 Oct): with the current 0.5 gate, long signals with Layer 2 confirmed vs not show no 3m difference (+3.51% vs +3.58%); a 1m hint (confirmed +2.50%, p 0.044). Old Test 22 (pre-fix history): production cell 41% 3m hit, −1.20% mean.\n"
        "Remaining: sweep gate_z_min 0.3→0.8 (and min_confirmed) on the rebuilt history; report best composite vs forward SPX.",
        TODO,
    ),
    row(
        "Item 15 — Open Question #11: test the regime multiplier",
        f"{M_12}\n\"Also run ... #11 (the regime multiplier).\"",
        "Not started. Context: Layer 4 regime (VIX/trend/credit) is display-only in SSI; the size multiplier comes from the Layer 2 vote only. Old Test 11 (VIX regime A/B) predates every data fix.\n"
        "Remaining: define what 'regime multiplier' is to be tested as (VIX x trend scaling of position size) and A/B it on the rebuilt history.",
        TODO,
    ),
    row(
        "Item 16a — Put/Call: publish 5-year mean & SD; sign high = bullish; confirm which way it was",
        f"{M_12}\n\"Put/Call: publish its 5-year mean and SD on the page, and set the sign so a high put/call ratio reads bullish. Confirm which way it was.\"",
        "It was already the right way (high put/call → negative/long; superindex.py SIGN_FLIPPED_KEYS). Today 0.744 vs 5-year mean 0.780, SD 0.099 → +0.36 (slightly short). Mean/SD/window dates now published per component (hist_mean, hist_std, hist_start, hist_end) and shown on the Put/Call row with 'high put/call reads bullish (long)'.",
        DONE_DEV,
        "Draft (not sent): It was already the right way: a high put/call reads bullish. Today's 0.744 is below its 5-year mean of 0.780 (SD 0.099), so it reads slightly short. The page now shows the mean, SD and window.",
        "", "2026-10-13",
    ),
    row(
        "Item 16b — Layer 2 badges: z on all six rows; grey out |z| < 0.5",
        f"{M_12}\n\"Layer 2 badges: show z on all six rows, not a mix of z and raw ratio — HYG/LQD currently shows +0.76 against a z of +1.80, VIX/VIX3M shows +0.85 against z +0.50. Grey out any row with |z| below 0.5 so abstaining rows stop reading as votes.\"",
        "Done on dev (Vue sentiment-mapper.ts): every Layer 2 row leads with the signed value; raw ratio moved to the sub-line; rows that do not cast a vote are greyed (muted).\n"
        "Caveat: HYG/LQD votes on its percentile and VIX/VIX3M votes through fixed bands (+0.50 is a band value, not a z). The page shows the band value plus the real raw z beside it, and greys by actual vote.\n"
        "Question for Rohit: should VIX/VIX3M and HYG/LQD vote on their z like the other four rows (changes the gate), or keep their own rules?",
        ASK,
        "Draft (not sent): All six rows now lead with the number that enters the composite, the raw ratio is underneath, and non-voting rows are greyed. One point: VIX/VIX3M and HYG/LQD still vote on their own rules (bands and percentile), so for them the page shows the band value with the real z beside it — do you want them switched to z-voting like the other four?",
    ),
    row(
        "Item 16c — Layer 4 credit label (312bp shows 'Mild Stress'; 'code says under 350 is tight')",
        f"{M_12}\n\"Layer 4 credit: 312bps shows 'Mild Stress' while the code says under 350 is tight. Align the label to the code.\"",
        "Checked: the SSI Layer 4 code cuts at 300bp (benign ≤300, mild 300–500, high >500 — engine/regime_block.py:69-77), so 312bp → Mild Stress matches the code. No '<350 = tight' rule exists in SSI, Runic config (HY rare 400 / extreme 500) or the UI; 350 only appears as a research sweep value. Nothing changed.\n"
        "Question for Rohit: keep 300bp, or move the benign/mild cut to 350bp?",
        ASK,
        "Draft (not sent): The label matches the code: the Layer 4 cut is 300bp (benign up to 300, mild 300–500, high above 500), so 312bp reads Mild Stress. I couldn't find a 350 rule anywhere — do you want the cut moved to 350?",
    ),
    row(
        "Item 16d — Layer 4 sizing 1.20x: say what it multiplies, what computes it, and 'short confirmed' behaviour",
        f"{M_12}\n\"Layer 4 sizing: the 1.20x scales quant-model asset position sizes, so label it with what it multiplies and what computes it. 'Layer 2 gate sizing' is wrong if the multiplier is VIX × trend. Also state what it does when the header says 'short confirmed' — if it scales the short leg, say so on the page.\"",
        "Done on dev: the multiplier is NOT VIX × trend — it comes only from the Layer 2 vote (1.20 confirmed / 1.00 contested / 0.80 otherwise; SSI_CONFIG layer2.multipliers). It scales the SSI leg's size; portfolio ceiling caps it at 1.00.\n"
        "Found and fixed: it was applied to whichever leg was active regardless of which side Layer 2 confirmed (a 'short confirmed' could boost a long), and the short leg read 0.80 with no short signal. Now per leg (positioning._leg_size_mult); inactive leg 1.00.\n"
        "Page: Layer 4 row shows long/short leg multipliers + the published definition (signals.size_mult_basis). Test test_ssi_leg_size_mult.py.\n"
        "Remaining: prod promotion.",
        DONE_DEV,
        "Draft (not sent): The 1.20x is not VIX × trend; it comes from Layer 2 alone (1.20 when Layer 2 confirms the same side as the active SSI leg, 1.00 contested, 0.80 otherwise) and scales that leg's size, capped at 1.00 in the portfolio ceiling. With 'short confirmed' it scales the short leg only. The page now says this and shows each leg.",
        "", "2026-10-13",
    ),
    row(
        "Item 16e — RM−FM divergence shows raw 0 with z +0.41: 'no data' if missing",
        f"{M_12}\n\"Layer 3 RM-FM divergence: shows raw 0 with z +0.41. If that's a default for missing data, display it as 'no data' rather than a z-score.\"",
        "Checked: that 0 was real — on 29 Sep RM and FM were on the same 3-year percentile; vs 5-year mean +17.3 (SD 41.8) → z −0.41, flipped to +0.41.\n"
        "Fixed anyway (root cause of real fake-zeros): _zscore returned 0.0 when an input had < 30 history points; now returns None and the input is excluded. Any unscored row (missing, expired, short history) shows 'no data' with the reason (Vue).",
        DONE_DEV,
        "Draft (not sent): That 0 was real, not a default: on 29 Sep RM and FM were on the same percentile, which against a 5-year mean of +17 gives z −0.41, flipped to +0.41. Separately, any row that isn't scored now shows 'no data' with the reason.",
        "", "2026-10-13",
    ),
    row(
        "Item 16f — Recompute SSI history and the 60-day charts after the sign / weight / staleness fixes",
        f"{M_12}\n\"SSI history and the 60-day charts: recompute after the DBMF sign, weight and staleness fixes.\"",
        "Done on dev 13 Oct: scripts/rebuild_ssi_history.py + run_ssi_daily.py after all fixes (backup ssi.db.bak_20261013_pre_rohit12oct). 2,962 rows 2015 → 2026. Old vs new level corr 0.87; SD 0.469 → 0.379; days ≤ −0.6: 346 → 193; ≥ 0.85: 5 → 17. Stored-history contract tests now pass.\n"
        "Remaining: same rebuild on prod after promotion (backup prod ssi.db first).",
        DONE_DEV,
        "Draft (not sent): Recomputed on dev after all the fixes; the history shifted (fewer deep-long days, more high days), so the charts now reflect the new rules. Prod follows with the promotion.",
        "", "2026-10-13",
    ),
    row(
        "Item 16g — Nightly report as an emailed PDF (promised 30 Sep)",
        f"{M_12}\n\"Nightly report as emailed PDF: promised 30 Sep. Please start sending it.\"",
        "Built on dev 8 Oct: run_macro_nightly.py --email (src/macro_intelligence/output/email_delivery.py), PDF validated, one test sent to Divyanshu only. Cron (dev and prod) runs without --email, so nothing goes to Rohit yet. Separate Claude Signals PDF is already live.\n"
        "Remaining: Divyanshu's approval of the PDF → add --email to the cron + recipient list → prod.",
        PROG,
    ),
    # ---------------- 24 Aug asks (quoted in the thread) ----------------
    row(
        "24 Aug — Restate the series, analysis_start 2009-06-02, re-run both grids, standing pre/post split",
        f"{M_24A}\n\"What I'd like done, in order: 1. Identify the pre-2023 contract code and restate the whole series in one unit ... 2. Set analysis_start to 2009-06-02 ... 3. Re-run both grids. 4. Then apply the pre/post split as a standing test on any surviving cell.\"",
        "Done 24–26 Aug: restated (component contracts at E-mini weights), analysis_start 2009-06-02, both grids re-run, seam split applied (CFTC_PATTERN_THRESHOLD_REPORT_FOR_ROHIT_20260826.md). Verdict then: no cell survives (FM<10/RM>55 at par; FM<5 fails placebo / walk-forward); sign-off held.\n"
        "Gap: per the issue register, several of these results were never mailed to him. Superseded now by item 8 rules.",
        DONE,
        "", "", "2026-08-26",
    ),
    row(
        "24 Aug — Report fixes (robustness on recommended cell, SQUEEZE_ABS, best/worst columns, formatting, PAR n, FM<5 duplicates)",
        f"{M_24A}\n\"Fixes while you're in there: robustness doesn't cover the cell you recommended ... SQUEEZE_ABS is measuring the calendar ... best/worst columns are inverted ... Formatting has regressed ... PAR n disagrees between documents ... FM<5 / RM>55, >60 and >65 are the same six episodes.\"",
        "Addressed in the 26 Aug report: out-of-sample/placebo/walk-forward on the candidate cells; best_for_signal / worst_for_signal labelled per side; PAR from the par_row numbers; tables regenerated. FM net/OI construction (his SQUEEZE_ABS suggestion) is now the item-8 spec.\n"
        "Remaining: carry the same standards into the item-8 report (episode de-duplication across cells, consistent PAR n).",
        DONE,
        "", "", "2026-08-26",
    ),
    row(
        "24 Aug — Put the fm_regression result in the executive summary",
        f"{M_24A}\n\"One thing to surface rather than bury: the fm_regression tab. R² 0.0001–0.0015, p-values 0.22 to 0.78 ... Put it in the executive summary.\"",
        "Done in the 26 Aug report exec summary point 4: FM percentile has no linear relationship with forward SPX (R² ≤ 0.003, p ≥ 0.10); invert=True on cot_fast_money immaterial. Issue register L3-10 says this number was never mailed to him.",
        DONE,
        "", "", "2026-08-26",
    ),
    row(
        "24 Aug — Withdraw the 'rebuild from 2003' answer and note the June data-gap report was wrong",
        f"{M_24A}\n\"please withdraw my Q4 answer: 'rebuild pre 2006 COT from 2003' ... Pre-2006 TFF doesn't exist in any case ... which also means the June data-gap report was wrong. Please note that explicitly somewhere so it doesn't resurface.\"",
        "Done: data_gap_report_2026-06-06.md addendum withdraws the CFTC claim; SSI_ROADMAP_2026-09-03.md:69 and SAMPLE_START.md (13 Oct) state TFF starts 2006-06-13 and nothing earlier exists.",
        DONE,
        "", "", "2026-10-13",
    ),
    row(
        "24 Aug — Attach raw CSVs instead of Drive links (Drive API disabled)",
        f"{M_24A}\n\"your cover tab flags the Drive API disabled on mindwealth-gmail-mcp, which is why the links didn't open for me. Until that's sorted, please attach the raw CSVs directly rather than sending Drive links.\"",
        "Standing instruction for every report reply in this thread: attach CSVs/PNGs (Q10, Q6, Q8, Q7, Q15 files under docs/ssi_validation/rohit_12oct/). No action beyond following it.",
        PROG,
    ),
    row(
        "24 Aug — Liquidity Exit may survive: reconsider which pattern to invest in",
        f"{M_24A}\n\"LIQUIDITY EXIT is the one that may survive. Its dated instances are genuinely separate events ... Worth reconsidering which of the two we invest in.\"",
        "Since then: restated data shows the Liquidity Exit RM-low leg has not fired since 2022 (RM persistently net long), so as written it cannot fire. Open question 10 in the macro hub: needs a respec (e.g. RM falling, or absolute level).\n"
        "Question for Rohit: respec Liquidity Exit's RM leg (it is unreachable since 2023), or keep testing it only at the item-8 levels?",
        ASK,
    ),
    row(
        "4 Aug — Original re-run spec (extend FM axis, mean−median gap ranking, absolute cut, episode collapse, full distribution, excess per episode, date lists, down/up magnitude, regime split later, clickable flag page)",
        f"{M_04A}\n\"So this is a re-run, not a threshold pick ...\" (items 1–10: rebuild COT from 2003; extend FM axis, drop n≥50; rank on mean−median gap; absolute-level cut; collapse episodes; full distribution + par row; excess over market + block bootstrap; date list for FM>75; down/up magnitude; regime split later; flags clickable with historical table and current position)",
        "Delivered in the 11 Aug / 25–26 Aug reports: extended FM axis, no n screen, mean−median gap, par row, episode collapse, excess-hit, dated instances, 12-offset / placebo checks. Superseded by 24 Aug and the 9 Oct item-8 rules.\n"
        "Still open from this mail: (9) regime two-way split — 'don't run yet'; (10) clickable flag → historical episode table + current position — not built (flags held, display only).",
        PROG,
    ),
]


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"header": HEADER, "rows": ROWS}, indent=1, ensure_ascii=False))
    from collections import Counter
    print(len(ROWS), "rows;", Counter(r[5] for r in ROWS))
    for i, r in enumerate(ROWS, start=2):
        print(f"{i:>2} | {r[5]:<34} | {r[0]}")


if __name__ == "__main__":
    main()

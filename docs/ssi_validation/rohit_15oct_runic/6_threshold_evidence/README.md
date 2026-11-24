# Threshold evidence for Combos A, C, F, G and the 12-variable RARE / EXTREME gates

Rohit 15 Oct item 6: "I have nothing for A, C, F or G, or for the RARE and EXTREME gates on
the 12 variables. If you've tested these, please attach the outputs directly."

These tests were run in July but never sent. They are copied here unchanged. Read the caveats
before using any number: none of these meets the 15 Oct definition of "validated" (dated fire
list, de-duplicated episodes, at least 8 matured episodes, edge over base rate, 9 Oct rules
b to e). Treat every figure below as **provisional**.

| Folder | What it tests | Run date | Method | Caveats |
|---|---|---|---|---|
| `A_to_G_combo_sweeps_2026-07-03/` | Gate grids for all seven combos, incl. A, C, F, G (`ANALYSIS.md` is the readable summary; `combo_*_sweep_summary.csv` per combo; C and G have extended sweeps because the base grid had n<3) | 3 Jul 2026 | First-crossing episodes, 5-day cooldown, aligned `daily_readings` panel (Friday-only for F) | CFTC legs (B, D, E, F) ran on the **pre-restatement** COT series, so any cell touching 2023 to 2026 is contaminated (2 May 2023 unit break). No base-rate comparison. C has 1 to 4 episodes; G had 0 at config gates (HY leg capped to FRED's 3-year window at the time). |
| `variable_RARE_EXTREME_gates/` | Single-variable isolation backtest of the RARE and EXTREME cutoff for each of the 12 variables (`threshold_validation_report.md`, raw returns in `section_4a_*` / `section_4b_*`) | Jun to Jul 2026 (testing v2) | First crossing into the band, 5-day cooldown, SPX forward returns at 1M to 12M, compared with a fixed drift benchmark | Benchmark is a fixed drift, not the matched base rate. CFTC row uses the pre-restatement series. |
| `F_G_gate_sweeps/` | Combo F SPX-vs-50WMA sweep and Combo G gate sweep after the B4 window fix | Jul 2026 | Leg replay on `daily_readings` | F sweep tests the detector's level rule (close at least 3% above the 50WMA), not the reclaim-with-+3%-weekly-gain rule in the 15 Oct mail (item 5e, open). G: see the 15 Oct VXTS check below. |
| `history_window_audit/` | B2 / B4 audit: does each variable's percentile window match the plan (structural variables full history, the rest rolling 3 years) | 16 Jul 2026 (FAIL on HY, VIX, VXTS, WALCL) and **re-run 15 Oct 2026** | Config check | The 16 Jul run failed. The config has since been aligned; the 15 Oct re-run (`B4_window_audit_rerun_2026-10-15.json`) **passes 12 of 12**. |

## Added 15 Oct 2026

- **Combo G VXTS leg, 1.0 vs 0.95** (item 5f): Fridays 2007 to 2026 with VIX at or below 20 and
  HY 4-week widening at least 30bps, using the backfilled HY history: VXTS below 1.0 gives
  3 fires (2007-03-16, 2014-08-01, 2020-01-31); below 0.95 gives 0 fires. Forward returns not
  yet computed.
- **Base rates** for every combo are now computed in the nightly engine (MR-033,
  `spx_base_rate` in `src/macro_intelligence/engine/hit_rates.py`). Today's figures: A 72.0% (6M up), B 76.7% (3M
  up), C 23.1% (6M down), D 41.8% (1W down), E 14.7% (12M down), F 80.2% (6M up), each over
  that combo's own fire-date range.

## Not tested anywhere

- Combo C on the full three-leg rule from Dec 2002 (item 2f, outstanding).
- B, D and E CFTC thresholds on the restated net / open-interest series (item 1e, outstanding).

# A+ Early Warning — GSR x HY test (Rohit, 29 Oct 2026)

Generated 2026-11-04. Scripts and data in this folder; `runic.db` opened read-only. Nothing in `src/`, `api/`, `CONFIG.yaml` changed.

**Method (pre-registered before looking at results).** Weekly, every Friday 2000-10-06 to 2026-10-30 (1,361 Fridays; GSR history starts Sep 2000). GSR = Yahoo `GC=F / SI=F`, 4-week change = 28-calendar-day % change (same rule as `pull_all.calendar_pct_change`; my recompute matches the stored `daily_readings.GSR` with corr 0.998, same side of +8% on 99.6% of Fridays). HY = `daily_readings.HY` (ICE BofA `BAMLH0A0HYM2`), 4-week change = level now minus level 28 calendar days ago, in bps. SPX = Yahoo `^GSPC` close on/before Friday, forward 10/21/63/126 trading days; max drawdown = worst close in the next 63 trading days vs entry. Episodes = 4-week gap rule copied from `src/macro_intelligence/engine/episodes.py::collapse`; stats are on episode first-fire dates. "Down-rate" = share of episodes with SPX lower at the horizon; base = the same on all Fridays. Grid: GSR 4w >= 5/6/8/10% (and z >= 1.5/2.0 vs trailing 3y), HY 4w >= +20/30/40/50 bps, AND (same Friday) vs 2-of-2 within 2 weeks (each leg true on one of the last 3 Fridays). 48 cells + 8 single legs. Stress window "caught" = any fire from 4 weeks before the window to its end.

---

## 1. "YOU TEST AND RECOMMEND ... A+ AND GSR BASED. EG GSR 4-WEEK CHANGE >= +8% AND HY 4-WEEK WIDENING >= +30BPS"

**Your rule, history 2000-2026:** 46 fire weeks, **20 episodes (0.77/yr)**, 19 matured.

| Horizon | SPX down after A+ | Base (all Fridays) | Mean / median SPX return after A+ |
|---|---|---|---|
| 2W | 30% (n=20, incl. live episode) | 40% | +2.1% / +1.8% |
| 1M | 37% | 36% | +2.2% / +3.1% |
| 3M | 21% | 31% | +5.6% / +5.2% |
| 6M | 21% | 29% | +9.3% / +12.9% |

Mean worst drawdown inside the next 3M: -6.1% (base -5.3%); worst case -34.6% (Aug 2008). Caught 7 of 11 stress windows (2002, 2008, Aug 2011, Mar 2020, 2022, Aug 2024, Apr 2025); missed 9/11 2001, Aug 2015, Jan 2016, Q4 2018.

**What the grid says (all 48 cells, tables below):**
- **No cell shows a bearish edge.** 3M down-rate is above base in only 3 of 48 cells (max +6pp); 2W in 3 of 48 (max +4pp); no cell has binomial p < 0.05 at any horizon. Every cell has a *positive* mean 3M SPX return (+1.5% to +7.3%).
- The only near-miss is "2-of-2 within 2 weeks, GSR >= 8%, HY >= +20bps": 1M down 55% vs 36% (n=22, p=0.054) — but 3M is 23% vs 31% and its neighbours fall back to 41/37/31%. Treat as noise.
- What *is* consistent: drawdown risk. 46 of 48 cells have a worse mean 3M max-drawdown than base (-5.5% to -9.5% vs -5.3%). The signal marks a rougher ride, not a lower price 1-6 months on.
- Why: by the time gold has outrun silver by 8%+ in four weeks *and* HY has widened 30bps+, equities have usually already taken the hit. Fire dates sit at or just after the shock (2011-08-12, 2020-02-28, 2024-08-02, 2025-04-04), and SPX then rebounded in most cases. 2008-08-15 (-30% at 3M) and 2002-08-16 are the only fires that led a big further fall.
- Sub-periods: 2000-09 3M down 38% vs 43% base (8 eps); 2010-19 0% vs 25% (3 eps); 2020-26 13% vs 24% (8 matured). Same direction in all three — no period where it works as a short signal.
- GSR z-score instead of % change: fewer episodes (8-17), even more bullish forward returns. No improvement.
- DBMF secondary (Overwatch spec, 2019+): DBMF holdings are not published as a series, so "DBMF short equity" was proxied by a negative 63-day beta of DBMF daily returns to SPX. HY >= +30bps & DBMF beta < 0: 6-7 episodes since 2019, 1M down 29-33%, 3M down 33-40%, caught only 2022. Too few and no edge. It also fired on 2026-09-25 (DBMF beta -0.19, z -1.8) — part of the current episode.
- POST-HOC (defined after the grid failed, so not validated): requiring SPX within 3-5% of its 52-week high at the fire — a literal "early" warning, and the state SPX is in now. Your rule + that filter: 3 episodes ever (2011-05-27, 2026-02-13, 2026-10-16), 2 matured; 1M down both times, 3M one of two. n=2 says nothing.

**Recommendation.** Keep your rule as A+ — **GSR 4w change >= +8% AND HY 4w widening >= +30bps, Friday close, 4-week episode rule** — because it sits in the middle of a flat plateau (neighbours behave the same; no cliff at 8%/30bps), uses the existing GSR EXTREME gate (8%) and the Combo G HY leg (+30bps), and is economically coherent (defensive metal bid over industrial metal + credit repricing = cross-asset stress confirmed by two independent markets). **Label it FLAG-ONLY: "cross-asset stress confirmed — expect higher volatility/drawdown risk", not a short/bearish-direction signal.** It does not clear the bar (bearish edge vs base down-rate) at any horizon or any setting tested. Not validated as a short trigger; 20 episodes is enough to say the direction edge is absent, not just unproven.

---

## 2. "I THINK WE SHOULD BE SHORT NOW BASED ON THIS RATIONALE/COMBO TRIGGERED PROBABLY SINCE A WEEK OR SO?"

Fridays, using the stored series (GSR from `daily_readings`; HY re-aligned to ICE observation dates from live FRED — see note in section 3):

| Friday | GSR level | GSR 4w % | HY OAS % | HY 4w bps | Your rule | SPX close | SPX vs 52w high |
|---|---|---|---|---|---|---|---|
| 2026-09-25 | 67.3 | -0.5 | 2.93 | +33 | no (GSR) | 7,743 | -0.7% |
| 2026-10-02 | 69.4 | +2.4 | 3.10 | +42 | no (GSR) | 7,723 | -1.0% |
| 2026-10-09 | 69.5 | +1.8 | 3.11 | +46 | no (GSR) | 7,812 | -0.1% |
| 2026-10-16 | 73.4 | +10.3 | 3.31 | +63 | **YES — episode start** | 7,659 | -2.0% |
| 2026-10-23 | 74.6 | +10.9 | 3.38 | +45 | **YES** | 7,624 | -2.5% |
| 2026-10-30 | 79.4 | +14.4 | 3.44 | +34 | **YES** | 7,580 | -3.1% |
| 2026-11-04 (Wed, latest) | — | +12.5 | 3.40 (3 Nov obs) | +31 | **YES (daily)** | 7,706 | -1.4% |

- **Active since 2026-10-16** (first Friday; daily-first was Wed 14 Oct, when GSR 4w crossed 8%). The HY leg had been >= +30bps since 25 Sep; GSR was the late leg. So "since a week or so" is about right — two and a half weeks at the time of your mail, one continuous episode. Note that mid-week 27-29 Oct the HY leg dipped below +30bps (HY 4w +2 to +10bps) before re-widening on 30 Oct, so on the day you wrote it was momentarily off on daily data; on Fridays it never switched off.
- The GSR leg is still strengthening (+10.3% to +14.4% over three Fridays) while the HY leg has faded from +63 to +34bps.
- **What history says SPX did after the previous 19 matured episodes:** down at 1M 7 times (37%, base 36%), down at 3M 4 times (21%, base 31%), median 3M return +5.2%. The big misses for a short: 2011-08-12 (+5% at 3M), 2020-02-28 (+3% at 3M despite -11% at 1M), 2025-04-04 (+23% at 3M). The one big win: 2008-08-15 (-30% at 3M). So far this episode: SPX -1.0% at 2W from 16 Oct (7,659 to 7,580), now 7,706 (+0.6%).
- **Factual answer:** history does not support a short on this signal alone. After comparable fires SPX was *less* likely than usual to be lower 3 and 6 months later, though drawdowns inside the window were somewhat deeper. Caveat: n=19 matured episodes; two eras (2000-09 and 2020-26) dominate; one episode (2008) carries most of the downside. The "equities still near highs" sub-case that resembles today has only 2 matured precedents — no evidence either way.

---

## 3. "ARE YOU COMFORTABLE WITH HY HISTORY DATA ROBUSTNESS? WHAT SOURCE U USING? I RECALL WE HAD ISSUES HERE - ECO3MIN, BAA10Y PROXY ETC"

**Yes, for this test.** Source now: real ICE BofA US High Yield OAS (FRED `BAMLH0A0HYM2`) for the full history, 1996-12-31 to today, 7,794 daily rows in `runic.db`, no gaps over 5 days.

What happened, in order:
1. **FRED truncation (Apr 2026).** ICE relicensed the series; FRED's free API/CSV now serves a rolling 3 years only. Confirmed again today: the live CSV starts 2023-11-06. Evidence: `docs/ssi_validation/data_gap_report_2026-06-06.md` line 53; `docs/MACRO_INTELLIGENCE_MASTER.md` line 366.
2. **BAA10Y proxy (June 2026).** Pre-2023 was filled with `HY = 2.0528 x BAA10Y - 0.1833`, R² = 0.40, which understated 2008/2020/2022 blowouts (`docs/mindwealth_ui_repo_job_status_details.md` lines 4786-4791). July 2026 "Model v2" added a VIX amplifier (`docs/mindwealth_ui_job_status.md` line 2073). Both were stopgaps.
3. **Conclusion (2 Aug 2026): proxy replaced with real data.** An Internet Archive snapshot of FRED's own CSV from 2025-11-04 (before the cutoff) holds the full real series from 1996-12-31. 6,620 proxy rows were overwritten with real values and 327 rows added (`docs/ssi_validation/hy_oas_wayback_backfill_2026-08-02.md`; `scripts/backfill_hy_oas_from_wayback.py`). Spot checks in the DB today: 2008-12-15 = 21.82%, 2020-03-23 = 10.87%, 2022-06-13 = 4.87% — the public peaks.
4. **Only 7 proxy rows remain** (bond-market holidays such as Good Friday 2007/2010/2012/2015; `signal_tier='PROXY'`). They cannot affect a 4-week Friday change in any material way.
5. **Combo G's HY leg reads the stored history**, not live FRED, since 25 Oct (`src/macro_intelligence/engine/combo_detector.py` line 473 `_hy_4wk_change_bps`). Before that, G could not fire historically.

**ECO3MIN:** there is no record of it anywhere in the repo, the job-status files or past chats — we never used a source by that name. If it refers to a Bloomberg ticker you considered, we never pulled it; the two things we did use are BAA10Y (retired) and the ICE series (current).

Two residual issues I found while checking (neither changes the A+ result):
- **Date stamping, last ~4 weeks.** The nightly job writes the latest FRED print (observation T-1) under the run date (`src/macro_intelligence/data/pull_all.py` lines 171-172: `hist = s.loc[:as_of_ts]; raw = float(hist.iloc[-1])`). 21 of 774 overlapping days differ from live FRED: the 15 since 9 Oct are one-business-day shifts; the 6 in Jul-Sep are small later revisions by ICE (max 7bps). That is why section 2 uses FRED observation dates: on stored dates the 30 Oct Friday shows HY 4w +16bps (off), on true dates +34bps (on). Fix: stamp HY by observation date (code change in `src/`, not made here).
- **HY percentile window.** HY is configured with a full-history percentile (`variables.pctile_window='full'`, start 1996), but the nightly percentile is computed on the live FRED series (`pull_all.py` line 46 + line 173), which is now only 3 years. Today HY 3.40% reads as the 86th percentile; on the full 1996+ history it is the 24th. Anything that uses HY percentile tiers (not the bps-change legs) is reading a 3-year percentile. Worth a separate fix.

---

## Files

- `a_plus_grid.py` — main grid, writes `a_plus_results.json` (every cell: fires, episodes, episode dates, per-horizon down-rate/mean/median/binomial p, drawdown, stress catches, sub-periods, neighbours, DBMF check) and `a_plus_weekly_frame.csv`.
- `a_plus_extension.py` — post-hoc "near-high" variant, daily state Sep-Nov 2026, DB vs live-FRED HY check; writes `a_plus_extension.json`, `a_plus_daily_state_2026.csv`.
- `make_tables.py` — renders the tables below (`a_plus_tables.md`).
- `_cache/` — Yahoo price cache (SPX, GC=F, SI=F, DBMF).

Rerun: `.venv/bin/python docs/ssi_validation/rohit_29oct_runic/a_plus/a_plus_grid.py && cd docs/ssi_validation/rohit_29oct_runic/a_plus && ../../../../.venv/bin/python a_plus_extension.py && python3 make_tables.py`

---

## Full grid tables

Stress codes: 01 = 9/11 2001, 02 = 2002 bear, 08 = GFC, 11 = Aug 2011, 15 = Aug 2015, 16 = Jan 2016, 18 = Q4 2018, 20 = Mar 2020, 22 = 2022, 24 = Aug 2024, 25 = Mar-Apr 2025. "nbr 3M edge" = mean 3M down-rate minus base, in pp, over the grid neighbours (one step on either axis). Episode counts include the live 2026-10-16 episode (not matured, so n per horizon is one lower).

**Base (all 1361 Fridays 2000-10-06 to 2026-10-30):** SPX down 2W 40%, 1M 36%, 3M 31%, 6M 29%; mean 3M max-drawdown -5.3%.


#### AND, GSR 4w % change

| Cell | fire wks | episodes | ep/yr | 2W down (n) | 1M down (n) | 3M down (n) | 6M down (n) | 1M mean/med % | 3M mean/med % | 3M max-DD mean/worst % | nbr 3M edge pp | stress caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AND GSR4w>=5% & HY4w>=+20bps | 87 | 36 | 1.38 | 36% (36) | 26% (35) | 29% (35) | 29% (35) | +2.5/+3.1 | +3.2/+4.1 | -5.5 / -34.5 | -6.1 | 02,08,11,20,22,24,25 |
| AND GSR4w>=5% & HY4w>=+30bps | 75 | 32 | 1.23 | 34% (32) | 23% (31) | 29% (31) | 29% (31) | +2.8/+3.4 | +3.5/+3.8 | -5.6 / -34.6 | -5.2 | 02,08,11,20,22,24,25 |
| AND GSR4w>=5% & HY4w>=+40bps | 63 | 27 | 1.04 | 30% (27) | 23% (26) | 31% (26) | 31% (26) | +2.9/+3.4 | +3.2/+3.9 | -6.1 / -34.6 | -3.8 | 02,08,11,20,22,24,25 |
| AND GSR4w>=5% & HY4w>=+50bps | 52 | 21 | 0.81 | 33% (21) | 20% (20) | 30% (20) | 25% (20) | +2.6/+3.3 | +2.3/+3.9 | -6.8 / -41.8 | -1.3 | 02,08,11,20,22,25 |
| AND GSR4w>=6% & HY4w>=+20bps | 75 | 29 | 1.11 | 34% (29) | 36% (28) | 21% (28) | 25% (28) | +1.8/+2.1 | +3.8/+3.9 | -5.8 / -34.5 | -5.9 | 02,08,11,20,22,24,25 |
| AND GSR4w>=6% & HY4w>=+30bps | 66 | 27 | 1.04 | 33% (27) | 31% (26) | 19% (26) | 23% (26) | +2.3/+2.8 | +4.5/+3.9 | -5.7 / -34.6 | -7.5 | 02,08,11,20,22,24,25 |
| AND GSR4w>=6% & HY4w>=+40bps | 56 | 22 | 0.84 | 27% (22) | 33% (21) | 24% (21) | 29% (21) | +2.2/+3.1 | +3.8/+3.8 | -6.4 / -34.6 | -5.3 | 02,08,11,20,22,24,25 |
| AND GSR4w>=6% & HY4w>=+50bps | 47 | 18 | 0.69 | 33% (18) | 29% (17) | 29% (17) | 29% (17) | +2.0/+3.1 | +1.5/+3.0 | -7.7 / -41.8 | -3.2 | 02,08,11,20,22,25 |
| AND GSR4w>=8% & HY4w>=+20bps | 51 | 22 | 0.84 | 32% (22) | 38% (21) | 29% (21) | 29% (21) | +1.8/+1.6 | +4.0/+4.2 | -6.5 / -34.5 | -10.1 | 02,08,11,20,22,24,25 |
| AND GSR4w>=8% & HY4w>=+30bps | 46 | 20 | 0.77 | 30% (20) | 37% (19) | 21% (19) | 21% (19) | +2.2/+3.1 | +5.6/+5.2 | -6.1 / -34.6 | -9.3 | 02,08,11,20,22,24,25 |
| AND GSR4w>=8% & HY4w>=+40bps | 41 | 17 | 0.65 | 29% (17) | 38% (16) | 25% (16) | 25% (16) | +1.9/+3.3 | +4.8/+4.7 | -6.6 / -34.6 | -7.9 | 02,08,11,20,22,24,25 |
| AND GSR4w>=8% & HY4w>=+50bps | 33 | 14 | 0.54 | 36% (14) | 38% (13) | 31% (13) | 31% (13) | +1.1/+3.1 | +1.9/+4.1 | -8.4 / -41.8 | -5.8 | 02,08,11,20,22,25 |
| AND GSR4w>=10% & HY4w>=+20bps | 35 | 15 | 0.58 | 27% (15) | 29% (14) | 21% (14) | 21% (14) | +3.6/+3.4 | +6.0/+7.6 | -6.4 / -34.6 | -9.4 | 08,11,20,22,24,25 |
| AND GSR4w>=10% & HY4w>=+30bps | 33 | 14 | 0.54 | 21% (14) | 23% (13) | 15% (13) | 15% (13) | +4.2/+3.5 | +7.3/+8.4 | -6.0 / -34.6 | -11.2 | 08,11,20,22,24,25 |
| AND GSR4w>=10% & HY4w>=+40bps | 30 | 12 | 0.46 | 25% (12) | 18% (11) | 18% (11) | 18% (11) | +4.1/+3.5 | +6.3/+6.8 | -6.5 / -34.6 | -10.5 | 08,11,20,22,24,25 |
| AND GSR4w>=10% & HY4w>=+50bps | 23 | 10 | 0.38 | 30% (10) | 22% (9) | 22% (9) | 22% (9) | +2.8/+3.5 | +3.3/+6.8 | -8.6 / -41.8 | -6.9 | 08,11,20,22,25 |

#### 2-of-2 within 2 weeks, GSR 4w % change

| Cell | fire wks | episodes | ep/yr | 2W down (n) | 1M down (n) | 3M down (n) | 6M down (n) | 1M mean/med % | 3M mean/med % | 3M max-DD mean/worst % | nbr 3M edge pp | stress caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WIN2W GSR4w>=5% & HY4w>=+20bps | 165 | 44 | 1.69 | 30% (44) | 30% (43) | 26% (43) | 30% (43) | +2.0/+3.0 | +3.6/+4.2 | -5.1 / -34.5 | -5.8 | 02,08,11,15,20,22,24,25 |
| WIN2W GSR4w>=5% & HY4w>=+30bps | 141 | 41 | 1.57 | 29% (41) | 25% (40) | 30% (40) | 32% (40) | +2.6/+3.0 | +3.5/+4.0 | -5.2 / -34.5 | -6.0 | 02,08,11,15,20,22,24,25 |
| WIN2W GSR4w>=5% & HY4w>=+40bps | 118 | 36 | 1.38 | 31% (36) | 23% (35) | 29% (35) | 31% (35) | +2.6/+3.1 | +3.6/+4.1 | -5.3 / -34.5 | -2.3 | 02,08,11,20,22,24,25 |
| WIN2W GSR4w>=5% & HY4w>=+50bps | 105 | 32 | 1.23 | 41% (32) | 19% (31) | 32% (31) | 35% (31) | +2.3/+3.4 | +2.6/+3.8 | -6.0 / -34.5 | -2.5 | 02,08,11,20,22,25 |
| WIN2W GSR4w>=6% & HY4w>=+20bps | 130 | 34 | 1.30 | 32% (34) | 39% (33) | 21% (33) | 27% (33) | +1.5/+1.1 | +3.8/+4.1 | -5.7 / -34.5 | -8.0 | 02,08,11,20,22,24,25 |
| WIN2W GSR4w>=6% & HY4w>=+30bps | 116 | 33 | 1.27 | 30% (33) | 31% (32) | 22% (32) | 22% (32) | +2.0/+2.4 | +4.0/+4.1 | -5.6 / -34.5 | -5.5 | 02,08,11,20,22,24,25 |
| WIN2W GSR4w>=6% & HY4w>=+40bps | 98 | 29 | 1.11 | 31% (29) | 29% (28) | 25% (28) | 25% (28) | +2.0/+2.4 | +3.6/+4.0 | -6.0 / -34.5 | -3.6 | 02,08,11,20,22,24,25 |
| WIN2W GSR4w>=6% & HY4w>=+50bps | 86 | 25 | 0.96 | 44% (25) | 25% (24) | 29% (24) | 29% (24) | +1.6/+2.4 | +2.4/+3.4 | -7.0 / -34.5 | +0.2 | 02,08,11,20,22,25 |
| WIN2W GSR4w>=8% & HY4w>=+20bps | 87 | 23 | 0.88 | 30% (23) | 55% (22) | 23% (22) | 32% (22) | +0.6/-0.4 | +3.9/+4.6 | -6.4 / -34.5 | -8.1 | 02,08,11,20,22,24,25 |
| WIN2W GSR4w>=8% & HY4w>=+30bps | 75 | 23 | 0.88 | 30% (23) | 41% (22) | 27% (22) | 27% (22) | +1.5/+1.4 | +3.6/+4.1 | -6.6 / -34.5 | -7.0 | 02,08,11,20,22,24,25 |
| WIN2W GSR4w>=8% & HY4w>=+40bps | 66 | 20 | 0.77 | 30% (20) | 37% (19) | 32% (19) | 32% (19) | +1.8/+2.9 | +3.3/+4.1 | -7.1 / -34.5 | -2.7 | 02,08,11,20,22,24,25 |
| WIN2W GSR4w>=8% & HY4w>=+50bps | 59 | 17 | 0.65 | 41% (17) | 31% (16) | 38% (16) | 38% (16) | +1.5/+3.2 | +1.8/+3.6 | -8.1 / -34.5 | -1.1 | 02,08,11,20,22,25 |
| WIN2W GSR4w>=10% & HY4w>=+20bps | 58 | 15 | 0.58 | 27% (15) | 29% (14) | 21% (14) | 21% (14) | +2.9/+3.3 | +5.2/+6.8 | -6.4 / -34.6 | -9.3 | 08,11,20,22,24,25 |
| WIN2W GSR4w>=10% & HY4w>=+30bps | 49 | 15 | 0.58 | 27% (15) | 21% (14) | 21% (14) | 21% (14) | +3.4/+3.3 | +5.4/+6.8 | -6.6 / -34.6 | -6.8 | 08,11,20,22,24,25 |
| WIN2W GSR4w>=10% & HY4w>=+40bps | 43 | 13 | 0.50 | 31% (13) | 17% (12) | 25% (12) | 25% (12) | +4.0/+3.4 | +5.1/+6.8 | -7.1 / -34.6 | -3.7 | 08,11,20,22,24,25 |
| WIN2W GSR4w>=10% & HY4w>=+50bps | 38 | 11 | 0.42 | 36% (11) | 20% (10) | 30% (10) | 30% (10) | +3.0/+3.4 | +3.2/+5.5 | -8.2 / -34.6 | -0.1 | 08,11,20,22,25 |

#### AND, GSR z-score (4w change vs trailing 3y)

| Cell | fire wks | episodes | ep/yr | 2W down (n) | 1M down (n) | 3M down (n) | 6M down (n) | 1M mean/med % | 3M mean/med % | 3M max-DD mean/worst % | nbr 3M edge pp | stress caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AND GSRz>=1.5 & HY4w>=+20bps | 40 | 17 | 0.65 | 19% (16) | 38% (16) | 19% (16) | 25% (16) | +2.3/+3.3 | +5.4/+6.8 | -6.3 / -34.5 | -14.0 | 08,11,20,22,24,25 |
| AND GSRz>=1.5 & HY4w>=+30bps | 37 | 16 | 0.61 | 13% (15) | 33% (15) | 13% (15) | 20% (15) | +2.7/+3.4 | +6.5/+6.8 | -6.0 / -34.6 | -14.9 | 08,11,20,22,24,25 |
| AND GSRz>=1.5 & HY4w>=+40bps | 33 | 14 | 0.54 | 15% (13) | 31% (13) | 15% (13) | 23% (13) | +2.3/+3.4 | +5.6/+6.7 | -6.3 / -34.6 | -14.2 | 08,11,20,22,24,25 |
| AND GSRz>=1.5 & HY4w>=+50bps | 25 | 10 | 0.38 | 20% (10) | 30% (10) | 20% (10) | 30% (10) | +1.4/+3.3 | +2.1/+4.1 | -8.5 / -41.8 | -11.2 | 08,11,20,22,25 |
| AND GSRz>=2 & HY4w>=+20bps | 35 | 14 | 0.54 | 21% (14) | 36% (14) | 21% (14) | 14% (14) | +2.8/+3.3 | +5.7/+7.5 | -6.5 / -34.6 | -14.3 | 08,11,20,24,25 |
| AND GSRz>=2 & HY4w>=+30bps | 33 | 13 | 0.50 | 15% (13) | 31% (13) | 15% (13) | 8% (13) | +3.3/+3.4 | +7.0/+8.4 | -6.2 / -34.6 | -13.7 | 08,11,20,24,25 |
| AND GSRz>=2 & HY4w>=+40bps | 30 | 11 | 0.42 | 18% (11) | 27% (11) | 18% (11) | 9% (11) | +2.9/+3.4 | +6.0/+6.7 | -6.6 / -34.6 | -12.8 | 08,11,20,24,25 |
| AND GSRz>=2 & HY4w>=+50bps | 23 | 8 | 0.31 | 25% (8) | 25% (8) | 25% (8) | 12% (8) | +2.0/+3.3 | +1.7/+4.1 | -9.5 / -41.8 | -12.3 | 08,11,20,25 |

#### 2-of-2 within 2 weeks, GSR z-score

| Cell | fire wks | episodes | ep/yr | 2W down (n) | 1M down (n) | 3M down (n) | 6M down (n) | 1M mean/med % | 3M mean/med % | 3M max-DD mean/worst % | nbr 3M edge pp | stress caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WIN2W GSRz>=1.5 & HY4w>=+20bps | 70 | 20 | 0.77 | 21% (19) | 42% (19) | 21% (19) | 26% (19) | +1.8/+3.1 | +4.2/+5.0 | -5.8 / -34.5 | -9.3 | 08,11,20,22,24,25 |
| WIN2W GSRz>=1.5 & HY4w>=+30bps | 59 | 20 | 0.77 | 16% (19) | 32% (19) | 21% (19) | 26% (19) | +2.3/+3.1 | +4.6/+5.6 | -5.8 / -34.5 | -10.0 | 08,11,20,22,24,25 |
| WIN2W GSRz>=1.5 & HY4w>=+40bps | 51 | 16 | 0.61 | 20% (15) | 27% (15) | 20% (15) | 27% (15) | +2.7/+3.4 | +5.0/+6.7 | -6.3 / -34.5 | -7.7 | 08,11,20,22,24,25 |
| WIN2W GSRz>=1.5 & HY4w>=+50bps | 44 | 13 | 0.50 | 33% (12) | 25% (12) | 25% (12) | 33% (12) | +2.0/+3.4 | +3.0/+4.1 | -7.8 / -34.5 | -6.4 | 08,11,20,22,25 |
| WIN2W GSRz>=2 & HY4w>=+20bps | 56 | 13 | 0.50 | 23% (13) | 38% (13) | 23% (13) | 15% (13) | +2.0/+3.1 | +4.9/+6.7 | -6.9 / -34.6 | -9.3 | 08,11,20,24,25 |
| WIN2W GSRz>=2 & HY4w>=+30bps | 47 | 13 | 0.50 | 23% (13) | 31% (13) | 23% (13) | 15% (13) | +2.6/+3.1 | +5.1/+6.7 | -7.2 / -34.6 | -8.3 | 08,11,20,24,25 |
| WIN2W GSRz>=2 & HY4w>=+40bps | 42 | 12 | 0.46 | 25% (12) | 25% (12) | 25% (12) | 17% (12) | +2.9/+3.3 | +4.9/+5.5 | -7.2 / -34.6 | -7.0 | 08,11,20,24,25 |
| WIN2W GSRz>=2 & HY4w>=+50bps | 36 | 10 | 0.38 | 40% (10) | 20% (10) | 30% (10) | 20% (10) | +2.5/+3.4 | +2.9/+4.1 | -8.4 / -34.6 | -6.4 | 08,11,20,25 |

#### Single legs (context)

| Cell | fire wks | episodes | ep/yr | 2W down (n) | 1M down (n) | 3M down (n) | 6M down (n) | 1M mean/med % | 3M mean/med % | 3M max-DD mean/worst % | nbr 3M edge pp | stress caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GSR4w>=5% alone | 213 | 70 | 2.69 | 43% (70) | 30% (69) | 28% (69) | 31% (68) | +1.1/+1.6 | +2.5/+3.8 | -4.9 / -34.5 | - | 01,02,08,11,18,20,22,24,25 |
| GSR4w>=6% alone | 164 | 58 | 2.23 | 40% (58) | 33% (57) | 25% (57) | 32% (56) | +1.0/+1.3 | +2.5/+3.8 | -5.0 / -34.5 | - | 01,02,08,11,18,20,22,24,25 |
| GSR4w>=8% alone | 88 | 36 | 1.38 | 39% (36) | 40% (35) | 23% (35) | 29% (34) | +1.2/+0.9 | +3.1/+5.0 | -5.0 / -34.5 | - | 02,08,11,20,22,24,25 |
| GSR4w>=10% alone | 58 | 19 | 0.73 | 37% (19) | 33% (18) | 22% (18) | 29% (17) | +2.3/+2.6 | +3.8/+6.0 | -5.7 / -34.6 | - | 08,11,20,22,24,25 |
| HY4w>=+20bps alone | 362 | 72 | 2.76 | 35% (72) | 36% (72) | 28% (71) | 25% (71) | +1.3/+1.5 | +3.2/+4.1 | -4.9 / -30.6 | - | 01,02,08,11,15,16,18,20,22,24,25 |
| HY4w>=+30bps alone | 291 | 60 | 2.30 | 35% (60) | 33% (60) | 31% (59) | 29% (59) | +1.3/+1.4 | +3.0/+3.9 | -5.2 / -30.6 | - | 01,02,08,11,15,16,18,20,22,24,25 |
| HY4w>=+40bps alone | 228 | 50 | 1.92 | 44% (50) | 42% (50) | 37% (49) | 33% (49) | +1.0/+0.7 | +2.3/+2.5 | -6.2 / -30.6 | - | 01,02,08,11,15,16,18,20,22,24,25 |
| HY4w>=+50bps alone | 190 | 44 | 1.69 | 55% (44) | 37% (43) | 30% (43) | 33% (43) | +0.8/+1.1 | +2.5/+3.6 | -6.5 / -24.3 | - | 01,02,08,11,15,16,18,20,22,25 |

#### POST-HOC early variant: + SPX within X% of 52-week high at the fire

| Cell | fire wks | episodes | ep/yr | 2W down (n) | 1M down (n) | 3M down (n) | 6M down (n) | 1M mean/med % | 3M mean/med % | 3M max-DD mean/worst % | nbr 3M edge pp | stress caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AND GSR4w>=6% & HY4w>=+20bps & SPX within 3% of 52w high | 11 | 9 | 0.35 | 44% (9) | 50% (8) | 25% (8) | 38% (8) | -0.3/-0.3 | +0.5/+2.1 | -6.2 / -11.5 | - | 22,24 |
| AND GSR4w>=6% & HY4w>=+20bps & SPX within 5% of 52w high | 13 | 11 | 0.42 | 36% (11) | 40% (10) | 30% (10) | 40% (10) | +0.8/+0.7 | +0.9/+2.1 | -5.4 / -11.5 | - | 22,24 |
| AND GSR4w>=6% & HY4w>=+30bps & SPX within 3% of 52w high | 6 | 5 | 0.19 | 60% (5) | 75% (4) | 25% (4) | 50% (4) | -1.3/-2.2 | +0.3/+2.1 | -8.7 / -15.9 | - |  |
| AND GSR4w>=6% & HY4w>=+30bps & SPX within 5% of 52w high | 7 | 6 | 0.23 | 50% (6) | 60% (5) | 20% (5) | 40% (5) | +0.2/-1.8 | +2.0/+2.7 | -7.0 / -15.9 | - |  |
| AND GSR4w>=6% & HY4w>=+40bps & SPX within 3% of 52w high | 3 | 2 | 0.08 | 50% (2) | 100% (1) | 0% (1) | 100% (1) | -3.2/-3.2 | +1.6/+1.6 | -6.4 / -6.4 | - |  |
| AND GSR4w>=6% & HY4w>=+40bps & SPX within 5% of 52w high | 3 | 2 | 0.08 | 50% (2) | 100% (1) | 0% (1) | 100% (1) | -3.2/-3.2 | +1.6/+1.6 | -6.4 / -6.4 | - |  |
| AND GSR4w>=8% & HY4w>=+20bps & SPX within 3% of 52w high | 6 | 4 | 0.15 | 50% (4) | 67% (3) | 67% (3) | 67% (3) | -2.0/-1.8 | -4.5/-10.5 | -9.7 / -11.5 | - | 22 |
| AND GSR4w>=8% & HY4w>=+20bps & SPX within 5% of 52w high | 6 | 4 | 0.15 | 50% (4) | 67% (3) | 67% (3) | 67% (3) | -2.0/-1.8 | -4.5/-10.5 | -9.7 / -11.5 | - | 22 |
| AND GSR4w>=8% & HY4w>=+30bps & SPX within 3% of 52w high | 4 | 3 | 0.12 | 67% (3) | 100% (2) | 50% (2) | 50% (2) | -2.2/-2.2 | -1.6/-1.6 | -11.6 / -15.9 | - |  |
| AND GSR4w>=8% & HY4w>=+30bps & SPX within 5% of 52w high | 4 | 3 | 0.12 | 67% (3) | 100% (2) | 50% (2) | 50% (2) | -2.2/-2.2 | -1.6/-1.6 | -11.6 / -15.9 | - |  |
| AND GSR4w>=8% & HY4w>=+40bps & SPX within 3% of 52w high | 2 | 1 | 0.04 | 100% (1) | - (0) | - (0) | - (0) | -/- | -/- | - / - | - |  |
| AND GSR4w>=8% & HY4w>=+40bps & SPX within 5% of 52w high | 2 | 1 | 0.04 | 100% (1) | - (0) | - (0) | - (0) | -/- | -/- | - / - | - |  |
| AND GSR4w>=10% & HY4w>=+20bps & SPX within 3% of 52w high | 5 | 3 | 0.12 | 67% (3) | 100% (2) | 50% (2) | 50% (2) | -2.9/-2.9 | -1.1/-1.1 | -8.9 / -10.5 | - |  |
| AND GSR4w>=10% & HY4w>=+20bps & SPX within 5% of 52w high | 5 | 3 | 0.12 | 67% (3) | 100% (2) | 50% (2) | 50% (2) | -2.9/-2.9 | -1.1/-1.1 | -8.9 / -10.5 | - |  |
| AND GSR4w>=10% & HY4w>=+30bps & SPX within 3% of 52w high | 4 | 3 | 0.12 | 67% (3) | 100% (2) | 50% (2) | 50% (2) | -2.2/-2.2 | -1.6/-1.6 | -11.6 / -15.9 | - |  |
| AND GSR4w>=10% & HY4w>=+30bps & SPX within 5% of 52w high | 4 | 3 | 0.12 | 67% (3) | 100% (2) | 50% (2) | 50% (2) | -2.2/-2.2 | -1.6/-1.6 | -11.6 / -15.9 | - |  |
| AND GSR4w>=10% & HY4w>=+40bps & SPX within 3% of 52w high | 2 | 1 | 0.04 | 100% (1) | - (0) | - (0) | - (0) | -/- | -/- | - / - | - |  |
| AND GSR4w>=10% & HY4w>=+40bps & SPX within 5% of 52w high | 2 | 1 | 0.04 | 100% (1) | - (0) | - (0) | - (0) | -/- | -/- | - / - | - |  |

#### Sub-period stability (episodes; 1M and 3M down-rate vs that period's base)

| Cell | 2000-09 eps | 1M | 3M | 2010-19 eps | 1M | 3M | 2020-26 eps | 1M | 3M |
|---|---|---|---|---|---|---|---|---|---|
| AND GSR4w>=5% & HY4w>=+20bps | 12 | 33% vs 42% | 25% vs 43% | 10 | 20% vs 33% | 30% vs 25% | 14 | 23% vs 31% | 31% vs 24% |
| AND GSR4w>=5% & HY4w>=+30bps | 11 | 27% vs 42% | 27% vs 43% | 8 | 12% vs 33% | 25% vs 25% | 13 | 25% vs 31% | 33% vs 24% |
| AND GSR4w>=5% & HY4w>=+40bps | 9 | 33% vs 42% | 22% vs 43% | 8 | 12% vs 33% | 25% vs 25% | 10 | 22% vs 31% | 44% vs 24% |
| AND GSR4w>=5% & HY4w>=+50bps | 6 | 17% vs 42% | 33% vs 43% | 8 | 12% vs 33% | 25% vs 25% | 7 | 33% vs 31% | 33% vs 24% |
| AND GSR4w>=6% & HY4w>=+20bps | 10 | 40% vs 42% | 20% vs 43% | 7 | 43% vs 33% | 14% vs 25% | 12 | 27% vs 31% | 27% vs 24% |
| AND GSR4w>=6% & HY4w>=+30bps | 9 | 33% vs 42% | 22% vs 43% | 7 | 29% vs 33% | 14% vs 25% | 11 | 30% vs 31% | 20% vs 24% |
| AND GSR4w>=6% & HY4w>=+40bps | 8 | 38% vs 42% | 25% vs 43% | 6 | 33% vs 33% | 17% vs 25% | 8 | 29% vs 31% | 29% vs 24% |
| AND GSR4w>=6% & HY4w>=+50bps | 5 | 20% vs 42% | 40% vs 43% | 6 | 33% vs 33% | 17% vs 25% | 7 | 33% vs 31% | 33% vs 24% |
| AND GSR4w>=8% & HY4w>=+20bps | 8 | 38% vs 42% | 38% vs 43% | 4 | 50% vs 33% | 25% vs 25% | 10 | 33% vs 31% | 22% vs 24% |
| AND GSR4w>=8% & HY4w>=+30bps | 8 | 38% vs 42% | 38% vs 43% | 3 | 33% vs 33% | 0% vs 25% | 9 | 38% vs 31% | 12% vs 24% |
| AND GSR4w>=8% & HY4w>=+40bps | 7 | 43% vs 42% | 43% vs 43% | 3 | 33% vs 33% | 0% vs 25% | 7 | 33% vs 31% | 17% vs 24% |
| AND GSR4w>=8% & HY4w>=+50bps | 5 | 40% vs 42% | 60% vs 43% | 3 | 33% vs 33% | 0% vs 25% | 6 | 40% vs 31% | 20% vs 24% |
| AND GSR4w>=10% & HY4w>=+20bps | 4 | 25% vs 42% | 50% vs 43% | 3 | 33% vs 33% | 33% vs 25% | 8 | 29% vs 31% | 0% vs 24% |
| AND GSR4w>=10% & HY4w>=+30bps | 4 | 25% vs 42% | 50% vs 43% | 2 | 0% vs 33% | 0% vs 25% | 8 | 29% vs 31% | 0% vs 24% |
| AND GSR4w>=10% & HY4w>=+40bps | 4 | 25% vs 42% | 50% vs 43% | 2 | 0% vs 33% | 0% vs 25% | 6 | 20% vs 31% | 0% vs 24% |
| AND GSR4w>=10% & HY4w>=+50bps | 3 | 33% vs 42% | 67% vs 43% | 2 | 0% vs 33% | 0% vs 25% | 5 | 25% vs 31% | 0% vs 24% |

# NFCI: which window, new RARE/EXTREME cut-offs, Combo E and Combo A legs

Rohit's 29 Oct answer, macro Runic, NFCI. Written 2026-11-04. This is research only: nothing in `src/`, `api/` or `CONFIG.yaml` was changed.

Files in this folder:

| File | What it is |
|---|---|
| `nfci_study.py` | Builds the weekly panel and runs the pre-registered grid (980 cells) |
| `nfci_combos.py` | Detail for the recommended rule, plus Combo E and Combo A with the old and new NFCI leg |
| `make_tables.py` | Writes `grid_all_cells.md` and prints the level equivalents |
| `grid_all_cells.md` | **Every cell, one row each** (RARE/EXTREME × EASY/TIGHT) |
| `results/grid_all_cells.csv` | The same cells with every field, including episode first dates |
| `results/nfci_study.json` | Current reading, baselines, the cells that pass |
| `results/nfci_combos.json` | Recommended rule by sub-period, Combo E variants, Combo A variants |
| `results/nfci_weekly_panel.csv`, `nfci_proposed_tiers_weekly.csv`, `combo_a_weekly_old_vs_new.csv` | Weekly working data |
| `data/NFCI_fred.csv`, `data/spx_gspc_close.csv` | Inputs: FRED NFCI 1971–2026 (fetched 4 Nov) and ^GSPC daily close |

To reproduce, run from the repo root: `.venv/bin/python docs/ssi_validation/rohit_29oct_runic/nfci/nfci_study.py && .venv/bin/python docs/ssi_validation/rohit_29oct_runic/nfci/nfci_combos.py && .venv/bin/python docs/ssi_validation/rohit_29oct_runic/nfci/make_tables.py`. The scripts open `runic.db` with `mode=ro`.

---

## 1. "WHICH WINDOW IS USED TO CALCULATE 41ST?"

**It is the full history since 1973.** No rolling window is involved.

* CONFIG `variables.NFCI` has `pctile_window: full` and `pctile_start: "1973-01-01"`. In `percentiles.compute_unconditional_pctile` only `rolling_3y` trims the history, so for NFCI the rank is taken over every weekly FRED value from 1973-01-05 up to the as-of date. The value is the share of those weeks at or below today's reading.
* The 41st was the stored `unconditional_pctile` on the rows dated 6–12 Oct (41.25, NFCI −0.494) and 14 Oct (41.25). The rows from 13 Oct to 27 Oct read 40.6–41.0, at NFCI −0.499 / −0.496. The column called `pctile_rank_3yr` holds the same number. Its name is a leftover: for NFCI it is **not** a 3-year rank.
* The tier is computed from this full-history rank (`pull_all._reading_for_var` → `evaluate_variable_tier`). The row also stores a separate `regime_pctile` (32.7, ranked within the current Fed-cycle regime). That column is not used for the tier.
* NFCI rows have `meta_json = {}`. Unlike CFTC, the row does not say which window it used. That gap is how this question came up.

**Latest reading** (FRED week of 30 Oct, published 4 Nov, stored row dated 2026-11-04):

| NFCI | Full history since 1973 | Rolling 10y | Rolling 3y | 4-week change | 13-week change |
|---|---|---|---|---|---|
| **−0.459** | **45th** (45.2) | 64th (63.6) | 59th (58.6) | +0.039 | +0.079 |

Suggested webpage line, which shows both the level and the percentile as Rohit asked:
`NFCI −0.46 · 45th pctile (full history since 1973) · 4-wk +0.04 · 13-wk +0.08 · NORMAL`

**"Why are we never getting easy on this reading?"** NFCI is scaled so its long-run average is 0 and one unit is one standard deviation. A reading of −0.3 is only 0.3 SD easier than average. It sits at about the **58th percentile** of all weeks since 1973, and 76% of weeks since 1990 were at or below it. In today's FRED vintage, 155 of the last 157 weeks were ≤ −0.3. We said 152 earlier, but FRED revises the whole history every week. So a −0.3 level gate would be "RARE" almost all the time. Under the full-history percentile, RARE EASY needs about **−0.68 (15th pctile)**. The easiest NFCI has been since 2023 is −0.566 (Jan 2026). The last week easier than the 15th percentile was June 2021. Conditions today are easy compared with history (easier than 55% of weeks since 1973), but not unusually easy.

---

## 2. Pre-registration (fixed before the grid was run)

* **Data.** Weekly NFCI from the FRED csv (1971–2026). Point-in-time percentiles: `full` is an expanding rank from 1973 (the same formula as `percentile_rank`). `10y` and `3y` are rolling ranks. `d4` and `d13` are the 4-week and 13-week changes in NFCI points.
* **Entry.** NFCI is dated Friday but published the following Wednesday. Entry is therefore the first SPX close on or after obs date + 5 days, so the signal never uses data before it was published.
* **Sample graded.** 1,896 weeks from 1990-01-05 to 2026-05-01, the last week with a matured 6M return. Sub-periods: 1990–2007, 2008–2016, 2017–2026. A 1980–1989 pre-sample check is reported for the chosen rule only.
* **Episodes.** The shared 4-week rule (`episodes.collapse`). Each episode is dated at its first week and graded once.
* **Grading.** The EASY side is scored bullish (hit = SPX up). The TIGHT side is scored bearish (hit = SPX down), the same way as Combo A BRAVE/FEARFUL. Horizons are 1M, 3M and 6M (21/63/126 trading days). The base rate is all 1,896 weeks: SPX was up 64.0% of the time at 1M, 69.8% at 3M and 74.8% at 6M (so the bearish base rates are 36.0 / 30.2 / 25.2%). Mean 6M return across all weeks: +4.93%. Edge = hit rate minus base rate, in percentage points.
* **Grid** (every cell is listed in `grid_all_cells.md`):
  * Level: window ∈ {full, 10y, 3y}. RARE p ∈ {10, 15, 20, 25, 30}; EXTREME p ∈ {2.5, 5, 7.5, 10}. EASY means ≤ p and TIGHT means ≥ 100−p.
  * Change: RARE `d4` ∈ {0.03, 0.05, 0.075, 0.10, 0.15} and `d13` ∈ {0.05, 0.10, 0.15, 0.20, 0.30}. EXTREME `d4` ∈ {0.10, 0.15, 0.20} and `d13` ∈ {0.20, 0.30, 0.45}. EASY means a fall of at least x; TIGHT means a rise of at least x.
  * Level AND change, and level OR change: every level cell × every change cell.
  * Reference cells for the old absolute levels: EASY ≤ −0.3 / −0.45 / −0.6; TIGHT ≥ 0 / +0.3 / +0.8.
  * Total: 328 RARE + 162 EXTREME cells per side, 980 in all.
* **A cell passes when all of these hold.**
  * **RARE:** on 8–22% of weeks (the target is 10–20%); at least 10 matured episodes; 6M edge of +5pp or more; edge above 0 in at least 2 of the sub-periods that have 3 or more episodes; and every neighbouring cell one grid step away has a 6M edge above 0.
  * **EXTREME:** on 1.5–6% of weeks; at least 5 episodes; the same edge, stability and neighbour tests.

Result: **68 of 980 cells pass**. 4 are RARE-EASY, 36 RARE-TIGHT, 0 EXTREME-EASY and 28 EXTREME-TIGHT.

---

## 3. What the grid says

### RARE, level alone and change alone (1990–2026). Each cell shows the hit rate with the edge in brackets.

| Cell | % wks on | Episodes | 1M | 3M | 6M | 6M mean | Episodes 90-07/08-16/17-26 | Verdict |
|---|---|---|---|---|---|---|---|---|
| **EASY** | | | | | | | | |
| `full<=p20` (**live rule**) | 25.5 | 7 | 85.7 (+21.7) | 100 (+30.2) | 100 (+25.2) | +10.2 | 3/2/2 | fail: on too often, too few eps |
| `full<=p15` | 18.2 | 13 | 76.9 (+12.9) | 84.6 (+14.8) | **100 (+25.2)** | +9.6 | 10/2/1 | fail: stability count only |
| `full<=p10` | 11.6 | 7 | 85.7 (+21.7) | 71.4 (+1.6) | 85.7 (+10.9) | +6.4 | 6/1/0 | fail: n, stability |
| `10y<=p20` | 17.5 | 14 | 64.3 (+0.3) | 85.7 (+15.9) | 85.7 (+10.9) | +5.8 | 8/3/3 | PASS, but 2017-26 edge −12.8 |
| `3y<=p20` | 34.1 | 19 | 52.6 (−11.4) | 47.4 (−22.5) | 52.6 (−22.2) | +0.7 | 8/3/8 | fail: negative edge |
| `d4<=-0.075` (4-wk easing) | 10.7 | 29 | 58.6 (−5.4) | 58.6 (−11.2) | 62.1 (−12.8) | +0.5 | 15/11/3 | fail: negative edge |
| `d13<=-0.15` (13-wk easing) | 15.0 | 20 | 55.0 (−9.0) | 70.0 (+0.2) | 75.0 (+0.2) | +3.7 | 12/5/3 | fail: no edge |
| `NFCI<=-0.3` (4 Jun addendum) | 75.4 | 11 | 81.8 (+17.8) | 72.7 (+2.9) | 81.8 (+7.0) | +7.9 | 3/4/4 | fail: on 75% of weeks |
| `NFCI<=-0.6` (4 Jun EXTREME) | 34.2 | 13 | 92.3 (+28.3) | 76.9 (+7.1) | 76.9 (+2.1) | +6.2 | 8/1/4 | fail |
| **TIGHT** | | | | | | | | |
| `full>=p80` (**live rule**) | 3.4 | 2 | 100 (+64) | 50 (+19.8) | 100 (+74.8) | −19.3 | 0/2/0 | fail: 2008 only |
| `full>=p85` | 1.7 | 1 | — | — | — | −32.2 | 0/1/0 | fail: 2008 only |
| `3y>=p90` | 15.3 | 16 | 56.2 (+20.3) | 43.8 (+13.6) | 31.2 (+6.1) | +3.6 | 9/3/4 | PASS (weak) |
| `d4>=+0.05` | 16.1 | 44 | 63.6 (+27.7) | 47.7 (+17.6) | 36.4 (+11.2) | +1.3 | 23/11/10 | PASS |
| **`d4>=+0.075`** | **10.1** | **28** | **78.6 (+42.6)** | **57.1 (+27.0)** | **39.3 (+14.1)** | **−0.4** | 13/9/6 | **PASS** |
| `d4>=+0.10` | 6.3 | 19 | 57.9 (+21.9) | 52.6 (+22.5) | 31.6 (+6.4) | +0.3 | 10/6/3 | fail: on <8% |
| `d13>=+0.15` | 12.7 | 19 | 68.4 (+32.5) | 42.1 (+11.9) | 36.8 (+11.7) | +2.8 | 11/5/3 | PASS |
| `d13>=+0.20` | 9.4 | 15 | 66.7 (+30.7) | 40.0 (+9.8) | 40.0 (+14.8) | +0.3 | 9/3/3 | PASS |
| `NFCI>=+0.3` | 5.9 | 3 | 0 (−36) | 33.3 (+3.2) | 33.3 (+8.2) | +14.2 | 2/0/1 | fail |

### What this means in plain words

1. **Keep the full-history window.** The rolling 3-year window has spanned only −0.55 to −0.33. Small moves of 0.02–0.03 would flip the tier, and its EASY cells have a negative edge (they call "rare easy" on a third of all weeks). The 10-year window would call today the 64th percentile, purely because the last decade was calm. That is the "fitting thresholds to recent calm" Rohit warned against. The one 10y cell that passes (`10y<=p20`) loses money in 2017–2026.
2. **EASY works on the level, not on the change.** When NFCI is in the easiest 15% of its history, SPX was higher 6 months later in all 13 episodes (base rate 75%). A fast *easing* is not bullish: 4-week easing of 0.075 or more gave a 62% 6M hit rate against a 75% base. Big drops in NFCI happen right after a stress spike, in bear-market rallies (2001–02, 2008–09). Adding an easing gate with AND or OR made every full-window EASY cell worse or no better (`grid_all_cells.md`, RARE EASY section).
3. **TIGHT works on the change, not on the level.** Since 1990 the full-history tight tail has been reached only in 2008. In March 2020 NFCI peaked at the **77th** percentile, so the live 80th-percentile rule never flagged Covid at all. The 1970s and 80s hold most of the very tight weeks. What precedes falls is the **speed** of tightening. A rise of 0.075 or more over 4 weeks was followed by a lower SPX one month later in 79% of 28 episodes (base 36%). Average returns were −4.4% at 1M and −2.6% at 3M, and the result holds in all three sub-periods. The 13-week gate also works, but it is slower and weaker at 1M/3M. The 4-week gate is the better tool, and the 13-week change should be shown as context.
4. **EXTREME EASY cannot be validated.** No cell passes. The easiest 5% of history were 1991–93, three episodes, and nothing since. Keep the tier for display but make no hit-rate claim.

---

## 4. Recommendation (new cut-offs, as Rohit asked: "PROPOSE NEW")

All percentiles are ranked over the **full history since 1973** (point in time, unchanged from today).

| Tier | EASY (graded bullish) | TIGHT (graded bearish) |
|---|---|---|
| **RARE** | full pctile **≤ 15th** (≈ NFCI ≤ −0.68 today) | full pctile **≥ 85th** (≈ ≥ +0.63) **OR** 4-week change **≥ +0.075** |
| **EXTREME** | full pctile **≤ 5th** (≈ ≤ −0.78), display only, not validated | full pctile **≥ 95th** (≈ ≥ +2.36) **OR** 4-week change **≥ +0.15** |
| Change gate | none: easing gates hurt (section 3, point 2) | 4-week, **OR** with the level |
| Always shown | NFCI level, full pctile, 4-wk and 13-wk change | same |

The −0.3 and −0.6 levels are retired as tier gates. The level equivalents above (−0.68 and so on) are where today's percentile cut-offs fall. They drift slowly as history grows.

**How the recommended rule performed, 1990–2026.** Episodes are de-duplicated. Each horizon shows the hit rate, the edge over base, and the mean return.

| Side, tier | % wks on | Episodes | 1M | 3M | 6M |
|---|---|---|---|---|---|
| EASY RARE+ | 17.0 | 15 | 80.0% (+16.0), +1.7% | 86.7% (+16.8), +4.1% | **100% (+25.2), +8.8%** |
| EASY EXTREME | 5.0 | 3 | 100% | 66.7% | 100% (n=3, 1991–92 only) |
| TIGHT RARE+ | 11.0 | 28 | **78.6% (+42.6), −4.4%** | 57.1% (+27.0), −2.6% | 39.3% (+14.1), −0.4% vs +4.9% base |
| TIGHT EXTREME | 4.2 | 10 | **90% (+54.0), −5.4%** | 60% (+29.8), −4.1% | 50% (+24.8), −4.5% |

The rule fires on 17% + 11% of weeks at RARE+ and 5% + 4% at EXTREME, which fits "sensitive but not too sensitive". For comparison, the live 20/80 rule was on 25% (EASY) and 3% (TIGHT) of weeks.

**Stability by sub-period** (6M edge; episodes in brackets):

| | 1990–2007 | 2008–2016 | 2017–2026 | 1980–1989 pre-sample |
|---|---|---|---|---|
| EASY RARE+ | +27.1 (12) | +26.2 (2) | +20.5 (1) | −4.8 (3) |
| TIGHT RARE+ | +11.4 (13); 1M +31.3 | +18.3 (9); 1M +64.0 | +12.8 (6); 1M +34.4 | 6M 0.0, 3M +17.2 (14) |

**Economic reasoning.**
* **EASY is a level condition.** Cheap, plentiful credit is what feeds a risk-on market. It matters when it is unusually easy against the whole history, not against the last few calm years.
* **TIGHT is a speed condition.** Markets price in a given level of stress quickly. What hurts is conditions tightening *faster than expected*: funding spreads, volatility and leverage all moving together, as in 1998, 2007–08, 2011, 2015, Feb 2020, 2022 and the March 2023 SVB failure. The OR with the ≥ 85th level keeps a 2008-sized stress flagged even after it stops getting worse.
* **The signal is short-horizon.** TIGHT RARE is a 1M–3M bearish signal. By 6M the market has often recovered (Feb 2020 is the clearest case). It should not be read as a 6-month call.

**Caveats.**
* **EASY RARE is provisional.** Its direction is right in every sub-period, but it fails the "3 or more episodes in 2 sub-periods" test: after 2008 there are only 3 episodes, because NFCI has rarely been that easy. The 1980s check is flat.
* **Nothing has fired in the last 3 years.** EASY and TIGHT were both on 0% of weeks. The nearest miss was March 2025, a 4-week change of +0.071 before the April sell-off. The 0.05 gate, the passing neighbour, would have caught it. We chose 0.075 because it has the stronger 1M/3M numbers and fires on 10% of weeks rather than 16%. That is not a fit to one event.

**Today: NORMAL.** The reading is the 45th percentile and the 4-week change is +0.039, against a +0.075 gate (about half-way there).

---

## 5. Combo E NFCI leg ("ALSO HAS TO BE LOOKED AT IN THE SAME CONTEXT")

**Method.** Weekly Fridays from 2006-07 to 2026-10, using today's stored readings: CAPE raw ≥ 32, CFTC `unconditional_pctile` ≥ 85 (rolling-3y Leveraged Money), and the NFCI leg as listed. E is graded **bearish** (hit = SPX lower), with 12M as the primary horizon and 6M secondary. Base: SPX lower in 20.2% of 12M windows and 26.4% of 6M windows; mean 12M return +10.3%.

| NFCI leg | Fire weeks | Weeks NFCI blocks | Episodes | 6M down-hit (base 26.4) | 12M down-hit (base 20.2) | 12M mean (base +10.3) |
|---|---|---|---|---|---|---|
| **Live: NFCI ≤ −0.15** (= 67th full pctile) | 40 | **0** | 6 | 33.3% | 40.0% (n=5) | +2.8% |
| No NFCI leg (CAPE + CFTC only) | 40 | 0 | 6 | 33.3% | 40.0% | +2.8% |
| **Proposed: NFCI not RARE/EXTREME-TIGHT** (pctile < 85 and 4-wk change < +0.075) | 36 | 4 (Feb–Mar 2022) | 6 (same dates) | 33.3% | 40.0% | +2.8% |
| NFCI ≤ 50th pctile | 37 | 3 | 5 | 20.0% | 25.0% | +3.5% |
| NFCI RARE-EASY (≤ 15th) | 0 | 40 | 0 | — | — | — |
| 13-wk change ≤ 0 | 9 | 31 | 2 | 50% | 0% | +3.5% |
| 4-wk change ≤ 0 | 15 | 25 | 4 | 50% | 50% | −5.2% (n=4) |

Episode dates (live and proposed): 2017-12-01, 2018-08-03, 2021-09-17, 2022-04-29, 2025-03-14, 2026-04-03.

**What it means.** Since 2006 the −0.15 leg has never blocked a single week. Every week with CAPE ≥ 32 and CFTC ≥ 85 also had NFCI ≤ −0.15, so today the leg adds nothing to E. Using the new RARE-EASY tier as E's leg would switch E off entirely, because NFCI has not been in its easiest 15% while CAPE was ≥ 32. The two change-gate versions look better (4-wk ≤ 0: 12M mean −5.2%), but they rest on 2–4 episodes. That is too few to choose a rule on.

**Recommendation for E.** Replace `nfci_easy_max: -0.15` with **"NFCI is not RARE/EXTREME-TIGHT under the new rule"**, which today means pctile < 85th and 4-week change < +0.075.
* **Meaning is kept.** E is "valuation extreme plus crowded longs while liquidity is still loose".
* **Same ladder as the NFCI tier.** The leg now speaks the same percentile-plus-speed language as the tier.
* **It only bites when it should.** It switches E off only when conditions are tightening fast. Then the market is no longer in the slow-burn E state, and the NFCI TIGHT tier or A-FEARFUL carries the warning instead.
* **Impact.** 40 → 36 fire weeks; 6 → 6 episodes on the same dates; forward 6M and 12M unchanged.
* **E's edge is not the NFCI leg's to fix.** E's own edge is weak and thin: 12M down-hit 40% vs 20% base, but 5 matured episodes and a positive mean. It depends on CAPE and CFTC, and MR-004 is still open.

**Today.** E is not firing. CAPE is 41.0 and passes; NFCI passes under both rules; CFTC is at the 19.7th pctile and fails.

**Stored E fires are stale.** The `combo_fires` E rows (498 firing rows, including 2012–2016 with CAPE ≈ 21) do not match the current gates. The replay above uses the readings stored today.

---

## 6. Combo A NFCI leg

**Method.** Weekly Fridays from 2007-01 to 2026-10 on today's stored HY / WALCL / CNH tiers. A fires when 2 of the 4 legs are RARE+. Each fire's side comes from the leg vote: BRAVE is graded bullish and FEARFUL bearish, at 6M (primary) and 3M. Episodes are counted per side with the 4-week rule. The live functions `_is_rare_or_extreme` and `_combo_a_direction_vote` were imported read-only.

Today, NFCI's **vote** uses its own level, −0.3 / +0.3, and is cast even when NFCI is NORMAL. So two things can change: the leg (tier) and the vote. Each is shown separately.

| Variant | Fire weeks | Contested | BRAVE eps | BRAVE 3M / 6M hit (base 71.9 / 73.6) | FEARFUL eps | FEARFUL 1M / 3M / 6M down-hit (base 33.9 / 28.1 / 26.4) |
|---|---|---|---|---|---|---|
| **Live** (stored pctile tier, vote ±0.3) | 250 | 25 | 12 | 91.7 / 83.3 (+9.7) | 14 | 28.6 / 28.6 / 35.7 (6M mean +6.6%) |
| **New leg, vote ±0.3 kept** | 231 | 30 | 13 | 92.3 / **84.6 (+11.0)** | 15 | 26.7 / 20.0 / 26.7 (+0.3) |
| New leg, NFCI votes only when RARE+ | 231 | 38 | 6 | 83.3 / 66.7 (−7.0) | 17 | 35.3 / 29.4 / 29.4 (+3.0) |
| New leg, vote = RARE+ side, else side of its full-history median | 231 | 3 | 7 | 85.7 / 71.4 (−2.2) | 15 | 26.7 / 26.7 / 26.7 (+0.3) |

**NFCI-as-a-leg weeks.** 143 on the live rule, 138 on the new one. The new leg drops 2013 and 2021 easy weeks; it adds 2007, 2010–12, 2015, 2020 and 2022 tightening weeks.

**What it means.** Swapping in the new NFCI tier changes A only a little: 250 → 231 fire weeks, BRAVE 12 → 13 episodes with 6M edge +9.7 → +11.0pp. Most of A's BRAVE edge comes from NFCI's **vote** breaking ties. Typical case after a crisis: HY is wide (tight) and WALCL is rising (QE, easy), and NFCI below −0.3 tips the week to BRAVE. Taking that vote away halves BRAVE and wipes out its edge.

**FEARFUL has no reliable edge in any variant** (14–17 episodes, at or near the base rate at 1M and 3M). The fast-tightening signal on NFCI alone is much stronger than A-FEARFUL: 1M down-hit 79% vs 36%. A's two-way split is provisional anyway (`combo_a_split.py`).

**Recommendation for A.**
* **Leg.** Use the new NFCI tier (full pctile 15/85 plus the 4-week ≥ +0.075 tightening OR).
* **Vote.** Keep NFCI's vote on the sign of its level (−0.3 easy / +0.3 tight). That is a "which side of neutral" call, not a rarity gate. Because NFCI is scaled in standard deviations, ±0.3 is a reasonable neutral band.
* **Impact.** 250 → 231 fire weeks; BRAVE 12 → 13 episodes, 6M 83% → 85%; FEARFUL 14 → 15 episodes, its small 6M edge goes to zero.
* **For Rohit.** Should the vote also move to percentile? The data mildly argues against it.

**Today.** A is not firing under any variant.

**Stored A fires are stale too.** `combo_fires` A has 174 rows ending 2024-11. The replay on today's stored tiers gives 250 live-rule weeks, so the stored A fires also predate the current HY/WALCL/CNH tiers.

---

## 7. Other caveats and things noticed (not fixed here)

* **Data vintage.** The FRED csv is today's vintage, and NFCI history is revised every week. The stored `daily_readings` NFCI matches it closely: mean absolute level difference 0.003, and the `d4 ≥ 0.075` flags agree in 1,915 of 1,918 weeks. So the stored data cannot serve as a real-time check. A true real-time test would need ALFRED vintages. Revisions mostly shift the level and barely move the 4-week change, which favours the change gate.
* **Small samples.** 6–28 episodes per side. Hit rates on fewer than 10 episodes are directional evidence only.
* **Code note 1.** `evaluate_variable_tier` uses `if pctile and pctile <= 5`. A percentile of exactly 0, meaning a new all-time low, is falsy and would be tiered NORMAL.
* **Code note 2.** `tier_basis()` hard-codes "≥80th or ≤20th" for NFCI instead of reading CONFIG. Both need touching when the rule changes.
* **Where the change would land** (proposal only, not done):
  * **CONFIG NFCI:** `rare: {low_pctile: 15, high_pctile: 85, tight_4wk_change: 0.075}` and `extreme: {low_pctile: 5, high_pctile: 95, tight_4wk_change: 0.15}`.
  * **Code:** the NFCI branch of `evaluate_variable_tier` needs the 4-week change passed in `meta`.
  * **Combo E:** the `nfci_easy_max` leg in `evaluate_combo_e_legs` and `combo_legs.py`.
  * **Row display:** `meta_json` gets `pctile_window_label: "full history since 1973"`, `d4` and `d13`, so the row states its window the way CFTC rows do.

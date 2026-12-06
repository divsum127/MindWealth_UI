# Open Question #11 — Does the VIX regime multiplier help? (25 May list; Rohit 12 Oct 2026, item 15)

Script `scripts/ssi_vix_regime_multiplier_test.py` → `Q11_vix_regime_multiplier.json`, equity curves
`Q11_vix_regime_multiplier.png`.

**25 May spec:** "Test with and without the VIX regime multiplier applied to position sizing. Run full backtest
2006–2026 with multiplier active vs without. Key test: does it improve Sharpe in non-crisis periods without
degrading it in crisis periods? Equity curve comparison. Especially compare Oct 2022."

## Set-up

| Item | Choice |
|---|---|
| Book | S&P 500 exposure, 16 Jun 2006 → 15 Oct 2026, 5,115 trading days. No 2006–2026 trade ledger exists, so this tests the overlay on the index. |
| Multipliers | **LIVE** (the one the portfolio ceiling uses, `four_book_engine._VIX_MULT_THRESHOLDS`): VIX > 30 → 0.90, > 25 → 0.95. **SPEC** (25 May design): VIX > 35 → 0.50. |
| Bypass | Combo B active (Addendum A6, `vix_bypass.py`), rebuilt from its CONFIG legs: VIX ≥ 25 AND HY OAS ≥ 400bp AND COT FM 3-year percentile ≤ 15. Tested same-day and with the 25 May note's 4-week window. |
| Timing | Exposure on day t from VIX / Combo B through day t−1 |
| Crisis windows | GFC 2007-10 → 2009-06, Aug–Dec 2011, Aug 2015 → Mar 2016, Q4 2018, Feb–Aug 2020, 2022, Mar–May 2025; everything else is "non-crisis" |

How often the rules bind: VIX was above 25 on 17.2% of days, above 30 on 8.8%, above 35 on 4.9%. Combo B was
active on 145 days (Jul 2010, Aug–Oct 2011, Jun 2012, May–Sep 2020, Jul 2022).

## Results

| Variant | CAGR | Vol | Sharpe | Max DD | Non-crisis Sharpe | Days cut |
|---|---|---|---|---|---|---|
| No multiplier | 9.36% | 19.4% | 0.558 | −56.8% | **1.390** | 0 |
| LIVE 0.95 / 0.90 | 9.16% | 18.4% | 0.569 | −54.4% | 1.385 | 880 |
| LIVE + Combo B bypass (4w) | 9.29% | 18.5% | 0.573 | −54.4% | 1.384 | 689 |
| SPEC 0.50 at VIX > 35 | 8.09% | 16.4% | 0.557 | −45.4% | 1.366 | 253 |
| SPEC + Combo B bypass (4w) | 8.52% | 16.5% | **0.578** | −45.4% | 1.366 | 229 |

### Crisis by crisis (total return over the window / worst drawdown inside it)

| Crisis | No multiplier | LIVE | SPEC | SPEC + bypass (4w) |
|---|---|---|---|---|
| GFC 2007-10 → 2009-06 | −40.8% / −56.8% | −39.4% / −54.4% | **−36.6% / −45.4%** | −36.6% / −45.4% |
| 2011 debt ceiling | −6.4% / −18.3% | −7.1% / −17.5% | **−16.1%** / −23.3% | −11.5% / −22.4% |
| 2015–16 China / oil | −1.5% / −13.3% | −2.2% / −13.5% | −2.7% / −14.1% | −2.7% / −14.1% |
| Q4 2018 | −7.2% / −19.6% | −7.5% / −19.3% | −9.4% / −19.6% | −9.4% / −19.6% |
| COVID 2020 | +3.9% / −33.9% | +3.9% / −31.5% | +0.8% / **−25.6%** | +3.5% / −25.6% |
| 2022 bear | −19.4% / −25.4% | −19.7% / −25.2% | −20.2% / −26.1% | −20.2% / −26.1% |
| Apr 2025 tariffs | +4.2% / −13.7% | +4.0% / −13.0% | **−0.7%** / −14.9% | −0.7% / −14.9% |

### Oct 2022 (the Dalio case), 12 Sep → 30 Dec 2022

All four variants return −5.6%. VIX peaked at 33.63 (11 Oct), so the 0.50x SPEC rule never triggered. The LIVE rule
cut to 0.90 / 0.95 on 40 of the window's days, with no visible effect on return. Combo B did not fire in Oct 2022 (COT FM was not in
its bottom 15%), so the bypass was never needed. **The concern that the multiplier would have cut size at the Oct
2022 bottom does not bind under either rule.**

## Answer to the key test

**Does it improve Sharpe in non-crisis periods? No.** Non-crisis Sharpe is 1.390 without a multiplier and 1.385
(LIVE) / 1.366 (SPEC) with one. The rule cuts on volatility spikes that turn out not to be crises.

**Does it avoid degrading crisis periods? Only partly, and only for SPEC.**
- SPEC 0.50 cuts the deepest drawdowns: GFC −56.8% → −45.4%, COVID −33.9% → −25.6%.
- It pays for that in shallow crises it de-risks into the low and misses the rebound: 2011 −6.4% → −16.1%,
  Apr 2025 +4.2% → −0.7%. CAGR drops from 9.36% to 8.09%, and full-period Sharpe is unchanged (0.557 vs 0.558).
- With the Combo B bypass, SPEC has the best Sharpe tested (0.578 vs 0.558). That +0.02 is small against a 20-year
  sample and rests on Combo B firing in only 5 short spells.

**LIVE 0.95 / 0.90 is close to neutral:** Sharpe +0.011, max DD 2.4 pts better, CAGR −0.20 pts. It is a mild
volatility haircut, not a regime call.

## Recommendation

1. **Keep the LIVE haircut as is (0.95 / 0.90).** It costs almost nothing and trims volatility; there is no
   evidence to make it stronger.
2. **Do not adopt the 0.50x-at-VIX-35 rule.** It does not improve Sharpe, costs 1.3 pts of CAGR, and turned two
   recoverable sell-offs (2011, 2025) into losses.
3. **The Combo B bypass is immaterial with the LIVE tiers** (Sharpe 0.569 → 0.573). Keep it for the rare
   capitulation case; it does no harm.
4. This is an index test. On our own trade ledger the multiplier also interacts with trend and HY haircuts and with
   the SSI ceiling term, so the BASE vs BASE+SSI portfolio test is still the deciding one.

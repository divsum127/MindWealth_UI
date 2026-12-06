# Q7 — NAAIM: pay, replace or drop (Rohit 12 Oct, item 12)

**Recommendation: pay — but the tier that covers us is the $1,500/yr Program Partner, not $600.**
The $600 tier gives a password and no commercial rights. That is not enough for a product that
shows the number to users. If $1,500 is not acceptable, the fallback is to drop NAAIM under the
current capped rule *and* move the level thresholds to −0.46 / +0.72. Drop it without the
threshold change and the short level trigger never fires.

Script: `scripts/ssi_rohit12oct_naaim_options.py` (it runs the live engine and writes nothing to
the engine, config or `ssi.db`). Data: `Q7_naaim_scenario_summary.csv`,
`Q7_naaim_triggers_per_year.csv`, `Q7_naaim_weekly_composite.csv` and
`Q7_naaim_post_jul29_tail.csv`, all in this folder.

## 1. What NAAIM actually charges (checked on naaim.org on 13 Oct 2026)

| Tier | Price | Access | Commercial use and redistribution | Source |
|---|---|---|---|---|
| Professional Partner | **$600/yr** | Password, index page only | **Not granted.** The application page says firms that build the data into a platform or redistribute it "must subscribe as a Program Partner" | members.naaim.org application page (verified) |
| **Program Partner** | **$1,500/yr** ("introductory rate") | API key or password, 20+ years of history | **Granted**: "provides the appropriate rights for commercial use and redistribution", subject to the attribution "Source: NAAIM Exposure Index® (National Association of Active Investment Managers)" | same page (verified) |
| Regular Member (individual) | $300/yr (the page renders it as "$30000") | Free index access | Not stated | naaim.org/join-naaim (verified). **Eligibility:** must be an SEC- or state-registered investment adviser for at least 1 year, managing retail accounts. We do not qualify. |
| Associate Member Firm | $600/yr (the page renders it as "$60000") | Free index access | Not stated | Same page. Meant for vendors to members. |
| "$750 for up to 5 users" | — | — | — | **From our notes only. Not found on naaim.org.** |
| Free public page | $0 | **3-month delay** since 1 Aug 2026 | "Express permission must be sought from NAAIM for use of this data for commercial purposes" | naaim.org exposure-index page (verified) |

Billing terms: 2026 is prorated to 31 Dec, renewal is per calendar year, there are no refunds, and
cancellation needs 14 days' notice. The item says "$600/yr Program Partner". That mixes up two
tiers. $600 is the Professional Partner tier, and it does not carry commercial rights.

## 2. Replacement candidates

| Candidate | Cost | History | Cadence | Overlap with our inputs | Verdict |
|---|---|---|---|---|---|
| **Free price proxy** (SPY / 50-day SMA − 1, read on Wednesdays) | $0 | 1993+ | Weekly | r = 0.69 with NAAIM, but **r = 0.71 with CNN F&G and 0.66 with NH/NL**. It is price momentum, not a survey | Holds calibration best (§3). But it brings back the overlap the CNN no-receive rule exists to stop |
| Fund-beta proxy (63-day beta of active or tactical funds on SPY: QAI, FPACX, PRWCX, MALOX, FTLS, BRUFX, GATEX, HSGFX, MDLOX, plus a 5-fund basket) | $0 | 2008+ | Daily | — | **Fails.** r with NAAIM is −0.38 to +0.24. Mutual-fund betas barely move |
| Investors Intelligence Advisors Sentiment (bull–bear) | $335–395/yr (II's own pages disagree). The pre-subscription history file is "contact us" | 1963+ | Weekly | Newsletter-writer survey. Overlaps AAII more than NAAIM | Cheaper. But it surveys opinion, not exposure, and commercial redistribution needs a separate licence (unpriced) |
| BofA Global Fund Manager Survey | Institutional client access only. Unpriced | 2001+ | Monthly | Measures positioning, like NAAIM | Not obtainable for redistribution, and monthly |
| Schwab STAX (formerly TD Ameritrade IMX) | Free to view; no bulk download found ($STAX chart in thinkorswim) | IMX 2010+ | Monthly | Retail positioning. Overlaps AAII | Wrong cadence; no feed |
| ICI weekly fund flows | Free | 2007+ | Weekly | Flows, not exposure | Weak contrarian signal. Not a like-for-like swap |
| CFTC leveraged-fund positioning | Free | 2006+ | Weekly | **Already in Layer 3** | Would double-count |
| Rydex/ProFunds bull–bear asset ratio | No free source still maintained (unverified) | — | Daily | — | Not viable |
| Deutsche Bank positioning, Goldman sentiment indicator | Institutional only | — | Weekly | Close in concept | Not obtainable |

## 3. Effect on Layer 1 calibration

The SSI composite is rebuilt every Friday from 2016-01-01 to 2026-07-24 (512 weeks, 10.6 years) with
the live engine. Only weeks where all three layers scored are kept, the same filter
`build_ssi_history` uses. Each scenario gets its own 5-year percentile, which is what a
permanent switch plus an `ssi.db` rebuild would produce. Thresholds: long when level ≤ −0.6 **or**
5-year percentile ≤ 20; short when level ≥ 0.85 **or** percentile ≥ 85.

The four scenarios:

- **a. Pay.** NAAIM stays in (AAII 0.30, NAAIM 0.35, Put/Call 0.20, CNN 0.15).
- **b. Drop, current rule.** This is what runs live today. Put/Call goes to 0.30, 25% is unplaced, and Layer 1's share of the composite falls from 0.40 to 0.30.
- **c. Drop, old full renormalisation.**
- **d. Free price proxy** in NAAIM's slot.

| | a. Pay | b. Drop, capped | c. Drop, renorm | d. Price proxy |
|---|---|---|---|---|
| Correlation of composite with a | 1.000 | 0.945 | 0.954 | 0.956 |
| Correlation of Layer 1 score with a | 1.000 | 0.913 | 0.929 | 0.933 |
| Mean / SD of composite | 0.079 / 0.363 | 0.072 / **0.295** | 0.064 / 0.353 | 0.064 / 0.358 |
| 20th / 85th percentile of the level | −0.195 / 0.448 | −0.160 / 0.381 | −0.203 / 0.423 | −0.200 / 0.420 |
| Min / max | −1.13 / 1.01 | −0.87 / **0.82** | −1.06 / 1.00 | −1.09 / 0.92 |
| Long level (≤ −0.6) entries per year | 1.23 | **0.57** | 1.04 | 1.52 |
| Long percentile (≤ 20) entries per year | 2.56 | 3.60 | 3.41 | 3.03 |
| Short level (≥ 0.85) entries per year | 0.38 | **0.00** | 0.28 | 0.28 |
| Short percentile (≥ 85) entries per year | 2.75 | 2.08 | 2.08 | 2.27 |
| Weeks with the same long state as a | — | 92.4% | 93.4% | 94.5% |
| Level giving a's −0.6 frequency | −0.60 | **−0.46** | −0.57 | −0.61 |
| Level giving a's +0.85 frequency | 0.81 | **0.72** | 0.84 | 0.83 |
| SPX forward 12 weeks at long entries: n, mean | 27, +4.57% | 38, +2.73% | 36, +3.02% | 32, +3.34% |
| … median, win rate | +5.43%, 77.8% | +4.96%, 68.4% | +5.40%, 69.4% | +5.40%, 71.9% |
| SPX forward 12 weeks, all long weeks: mean, win rate | +4.57%, 72.8% | +4.15%, 71.4% | +4.05%, 71.6% | +4.82%, 74.7% |

What the numbers mean for the thresholds:

- **b (live today) compresses the composite.** The SD falls 19%, from 0.363 to 0.295, because a
  quarter of Layer 1's weight goes nowhere. The level thresholds were calibrated with NAAIM in,
  and they stop matching:
  - In 10.6 years the short level of 0.85 is never reached (the maximum is 0.82).
  - Long level triggers halve, from 1.23 to 0.57 a year.
  - The percentile legs adjust themselves, but in the wrong direction for quality: long entries
    rise 41% (2.56 → 3.60 a year) while the forward 12-week mean at entry falls from 4.57% to
    2.73% and the win rate from 78% to 68%.
  - Keeping the old trigger frequency needs a long level of −0.46 and a short level of +0.72.
- **c (old renormalisation)** keeps the spread (SD 0.353), but only because AAII and CNN carry
  NAAIM's 35% between them. That is exactly what item 12 forbids.
- **d (price proxy)** is closest to a on every calibration statistic (SD 0.358; equivalent levels
  −0.61 and +0.83). But the composite then counts price momentum three times: through CNN F&G,
  through NH/NL and through the proxy.
- **Caveat:** each forward-return sample is only 27–38 entries, so treat the differences as
  directional, not significant.

Since 2026-07-29, a and b are identical, because NAAIM has no observations after that date. On
2026-10-09 the composite was 0.036 in b against 0.049 in c and 0.037 in d
(`Q7_naaim_post_jul29_tail.csv`).

## 4. Cost of each option

| Option | Cash per year | One-off engineering | What happens to the thresholds |
|---|---|---|---|
| **Pay: Program Partner** | **$1,500** (2026 prorated) | About half a day: wire the API key into `naaim_pull.py` and backfill 2026-07-29 → now | None. The thresholds stay as calibrated |
| Pay: Professional Partner | $600 | The same, but with a password scrape | None. **But it does not grant commercial or redistribution rights** |
| Replace with Investors Intelligence | $335–395, plus a history file and licence of unknown price | About 1 day, plus re-validation and re-sign-off | All of Layer 1 is re-validated (it is a different construct) |
| Replace with the free price proxy | $0 | About half a day | Little change (SD 0.358), but more price-momentum overlap |
| Drop, current rule (live now) | $0 | None | **Thresholds have to move to about −0.46 / +0.72**, or the short level never fires |

## 5. Recommendation

**Pay for the Program Partner tier at $1,500/yr.**

1. It is the only option that keeps the thresholds as signed off.
2. It is weekly with 20+ years of history.
3. It has explicit commercial and redistribution rights.
4. The proxy and the drop options each give up something Rohit has already ruled on: CNN/price
   overlap for the proxy, and broken calibration for the drop.

If he pays:

- Confirm the tier with naaim@naaim.org before paying. The page labels $1,500 an introductory
  rate.
- Add the required attribution line to the Sentiment page.

Until he decides, the live engine already does what item 12 asks:

- Layer 1 runs at 3 inputs.
- AAII and CNN cannot receive NAAIM's weight; Put/Call is capped at 30%; 25% is unplaced.
- The partial-layer header shows.

That interim state is scenario b. Read its threshold triggers with the compression in §3 in mind.

### Sources

- naaim.org/programs/naaim-exposure-index/
- members.naaim.org/ap/Membership/Application/GrZAe6L1
- naaim.org/programs/naaim-exposure-index/faqs/
- naaim.org/join-naaim/
- investorsintelligence.com/x/newprices.html
- schwab.com/investment-research/stax

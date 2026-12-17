# G1 and G2: tests 1, 2 and 3 (Rohit, 30 Nov 2026)

**What was tested.** The two G signals were checked every trading day at the close, from 3 Jan 2007 (the first day the VIX curve ratio exists) to 2 Dec 2026:

- **G1, fast credit jump:** VXTS below 1.00, HY spread up at least 30bps over 4 weeks, VIX at or below 20.
- **G2, slow credit deterioration:** VXTS below 1.05, HY spread up at least 40bps over 13 weeks, VIX at or below 20.

Fire days less than 4 weeks apart count as one episode, dated at the first fire. This is the same rule the engine uses. The data are the same as in the 29 Oct G study (VIX, VXTS and HY spread from runic.db, S&P 500 closes), refreshed to the 2 Dec close. Scripts: `g_study.py` (all three tests), `sensitivity.py` (robustness checks), `build_tables.py` (tables below). Results are in `results/`. The engine reads `results/decisions.json`.

**Base.** We took every trading day with a complete 12-month window after it: 4,758 days, 3 Jan 2007 to 28 Nov 2025. For each one we asked whether SPX fell 5% before it rose 5% within 12 months. It did on **36.6%** of days. Falling 10% before rising 5% happened on 22.5% of days. Episodes follow the same rule: only episodes with a complete 12-month window are scored. Episodes still inside their window are counted separately and shown in the table, but are not scored. Only G2's live Oct 2026 episode falls in that group.

**Significance.** Each figure marked "chance" is a one-sided binomial p-value. It is the chance of getting at least this many hits if the signal were no better than an ordinary day.

---

## Results at a glance

| | G1 fast credit jump | G2 slow credit deterioration |
|---|---|---|
| Fire days / episodes | 22 / 10 | 55 / 14 |
| SPX fell 5% before rising 5% (within 12M, complete windows) | **4 of 10 (40%)** | **7 of 13 (54%)**, plus the live 2026 episode (not scored; it has already fallen 5%) |
| Base | 36.6% | 36.6% |
| Edge over base | +3.4 pts | **+17.2 pts** |
| Chance (one-sided binomial p) | 0.53 | 0.16 |
| **Test 1 rule: 10 pts or more** | **No. Card stays, labelled "context only, no edge shown"** | **Yes. Kept as a warning, labelled "provisional"** |
| SPX fell 10% before rising 5% | 4 of 10 (40%) vs 22.5% (p 0.17) | 6 of 13 (46%) vs 22.5% (p 0.051) |
| Re-fired within 8 weeks vs one-off (fell 5% first) | 3 of 4 (75%) vs 1 of 6 (17%): +58 pts | 5 of 9 (56%) vs 2 of 4 (50%): +5.6 pts |
| **"Escalated" badge rule: 10 pts or more** | **Yes** | **No** |
| Lifecycle (test 2, default 5% / 3 months) | 8 cards: 3 confirmed, 5 failed, 0 expired | 10 finished cards: 5 confirmed, 4 failed, 1 expired, plus 1 still lit |
| How long a card stays lit (median / longest) | 63 / 147 calendar days | 101 / 187 calendar days |
| **State today (2 Dec close)** | **Not lit** | **CONFIRMED** since 19 Nov. Lit since 16 Oct, stays lit until 9 Feb 2027 |

---

## Test 1: episode tables

The leg values are at the first fire. SPX columns show the % change from the first-fire close after 1 to 12 months (21 trading days per month). "Largest fall in 12M" is the lowest close in the next 12 months compared with the first-fire close. "Re-fired" means the signal switched off and then fired again within 8 weeks of the first fire. "Card outcome" is how the card that held this episode ended in test 2.

### G1 episode table

| # | first fire | last fire | fire days | VXTS | HY 4w bps | VIX | SPX 1M | 2M | 3M | 4M | 5M | 6M | 7M | 8M | 9M | 10M | 11M | 12M | largest fall in 12M | fell 5% before up 5% | fell 10% before up 5% | re-fired within 8 wks | card outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2007-03-05 | 2007-03-16 | 4 | 0.884 | +32 | 19.63 | +4.6 | +9.3 | +12.0 | +11.0 | +7.1 | +7.3 | +12.6 | +12.8 | +7.8 | +5.3 | +1.6 | -3.5 | -4.6 | no | no | yes | FAILED |
| 2 | 2007-06-25 | 2007-07-25 | 5 | 0.990 | +35 | 16.65 | +1.4 | -2.4 | +1.3 | +1.5 | -5.4 | -0.9 | -9.7 | -8.4 | -10.5 | -7.3 | -8.1 | -12.2 | -15.0 | yes | yes | yes | CONFIRMED |
| 3 | 2014-02-04 | 2014-02-05 | 2 | 0.998 | +39 | 19.11 | +6.9 | +6.3 | +6.4 | +10.6 | +12.7 | +9.4 | +13.8 | +12.1 | +15.0 | +18.2 | +15.1 | +16.3 | -0.2 | no | no | no | FAILED |
| 4 | 2014-07-31 | 2014-08-01 | 2 | 0.966 | +60 | 16.95 | +3.8 | +2.2 | +2.7 | +7.1 | +7.8 | +3.3 | +9.2 | +6.7 | +9.2 | +9.3 | +7.6 | +9.0 | -3.5 | no | no | no | FAILED |
| 5 | 2014-10-09 | 2014-10-09 | 1 | 0.964 | +47 | 18.76 | +5.4 | +6.8 | +6.0 | +7.3 | +7.1 | +8.5 | +8.9 | +9.4 | +8.9 | +8.1 | +1.2 | +4.5 | -3.4 | no | no | no | FAILED |
| 6 | 2015-06-29 | 2015-07-09 | 3 | 0.993 | +39 | 18.85 | +2.5 | -3.4 | -8.6 | +0.4 | +1.5 | -0.1 | -8.0 | -6.1 | +0.3 | +0.9 | +2.0 | -1.1 | -11.1 | yes | yes | yes | CONFIRMED |
| 7 | 2015-08-20 | 2015-08-20 | 1 | 0.984 | +54 | 19.14 | -3.4 | -0.2 | +2.4 | -1.5 | -8.2 | -4.4 | +0.7 | +2.7 | +0.8 | +2.6 | +6.4 | +7.3 | -10.2 | yes | yes | no | CONFIRMED |
| 8 | 2016-11-02 | 2016-11-02 | 1 | 0.993 | +37 | 19.32 | +4.5 | +8.2 | +9.5 | +12.9 | +12.2 | +14.4 | +15.8 | +14.9 | +18.1 | +17.2 | +21.0 | +23.0 | -0.6 | no | no | no | FAILED |
| 9 | 2019-06-03 | 2019-06-03 | 1 | 0.995 | +88 | 18.86 | +8.3 | +7.6 | +6.6 | +7.1 | +11.0 | +14.4 | +17.7 | +17.5 | +9.4 | -10.0 | +3.1 | +12.3 | -18.5 | no | no | no | FAILED |
| 10 | 2020-01-27 | 2020-01-31 | 2 | 0.996 | +43 | 18.23 | -3.9 | -18.9 | -11.3 | -6.4 | -4.9 | -0.1 | +6.2 | +0.1 | +6.8 | +10.3 | +13.8 | +18.7 | -31.0 | yes | yes | yes | CONFIRMED |

### G2 episode table

| # | first fire | last fire | fire days | VXTS | HY 13w bps | VIX | SPX 1M | 2M | 3M | 4M | 5M | 6M | 7M | 8M | 9M | 10M | 11M | 12M | largest fall in 12M | fell 5% before up 5% | fell 10% before up 5% | re-fired within 8 wks | card outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2007-07-11 | 2007-07-25 | 5 | 1.024 | +41 | 16.64 | -4.3 | -4.4 | +3.0 | -2.8 | -0.9 | -7.2 | -12.3 | -13.0 | -10.4 | -8.6 | -10.6 | -17.5 | -18.1 | yes | yes | yes | CONFIRMED |
| 2 | 2007-09-24 | 2007-10-11 | 7 | 1.011 | +130 | 19.37 | +0.1 | -6.7 | -2.2 | -10.9 | -9.6 | -11.6 | -8.5 | -9.3 | -13.4 | -17.5 | -14.9 | -21.7 | -23.8 | yes | yes | yes | CONFIRMED |
| 3 | 2011-06-13 | 2011-07-25 | 3 | 1.042 | +54 | 19.61 | +3.6 | -7.8 | -8.6 | -6.0 | -3.4 | -1.3 | +1.6 | +5.6 | +9.8 | +9.1 | +6.4 | +4.1 | -13.6 | no | no | yes | FAILED |
| 4 | 2014-08-01 | 2014-08-07 | 5 | 0.985 | +52 | 17.03 | +4.0 | +1.1 | +3.6 | +6.7 | +7.0 | +5.0 | +9.0 | +7.4 | +9.8 | +9.8 | +7.9 | +9.0 | -3.2 | no | no | no | FAILED |
| 5 | 2014-09-30 | 2014-10-09 | 3 | 1.047 | +90 | 16.31 | +0.5 | +4.8 | +5.5 | +1.1 | +6.9 | +4.4 | +6.9 | +7.0 | +5.3 | +6.7 | -0.0 | -2.6 | -5.6 | yes | no | yes | FAILED |
| 6 | 2014-12-10 | 2015-01-20 | 6 | 1.033 | +120 | 18.53 | +0.1 | +2.1 | +1.4 | +3.4 | +3.6 | +3.4 | +4.1 | +3.0 | -3.2 | -0.4 | +2.7 | +1.3 | -7.8 | no | no | yes | EXPIRED |
| 7 | 2015-07-08 | 2015-07-09 | 2 | 0.979 | +54 | 19.66 | +1.8 | -6.1 | -3.3 | +2.7 | +2.2 | -2.8 | -8.1 | -3.3 | -0.2 | +0.5 | +3.2 | +2.5 | -10.6 | yes | yes | yes | CONFIRMED |
| 8 | 2015-08-20 | 2015-08-20 | 1 | 0.984 | +124 | 19.14 | -3.4 | -0.2 | +2.4 | -1.5 | -8.2 | -4.4 | +0.7 | +2.7 | +0.8 | +2.6 | +6.4 | +7.3 | -10.2 | yes | yes | no | CONFIRMED |
| 9 | 2018-11-15 | 2018-11-30 | 5 | 1.017 | +62 | 19.98 | -6.7 | -2.2 | +2.0 | +4.6 | +6.5 | +4.9 | +8.2 | +9.3 | +6.2 | +10.1 | +9.4 | +14.3 | -13.9 | yes | yes | yes | CONFIRMED |
| 10 | 2019-01-09 | 2019-01-29 | 8 | 1.036 | +101 | 19.98 | +4.8 | +8.0 | +11.7 | +11.5 | +11.6 | +16.1 | +12.9 | +15.3 | +12.9 | +19.4 | +21.3 | +26.7 | -0.1 | no | no | yes | CONFIRMED |
| 11 | 2019-05-29 | 2019-06-04 | 5 | 1.019 | +42 | 17.90 | +5.1 | +8.6 | +3.1 | +7.0 | +8.6 | +12.6 | +16.4 | +17.7 | +7.0 | -8.7 | +2.9 | +8.9 | -19.6 | no | no | no | FAILED |
| 12 | 2019-08-02 | 2019-08-07 | 2 | 1.016 | +47 | 17.61 | -0.9 | -1.5 | +3.6 | +6.2 | +11.1 | +10.8 | +6.8 | -13.8 | -3.0 | +6.5 | +6.8 | +12.4 | -23.7 | no | no | yes | FAILED |
| 13 | 2025-03-19 | 2025-03-19 | 1 | 1.047 | +46 | 19.90 | -6.9 | +5.1 | +5.4 | +11.1 | +13.0 | +16.9 | +17.4 | +17.6 | +18.4 | +19.8 | +20.9 | +14.7 | -12.2 | yes | yes | no | CONFIRMED |
| 14 | 2026-10-16 | 2026-11-09 | 2 | 1.026 | +50 | 19.99 | -3.2 |  |  |  |  |  |  |  |  |  |  |  | -9.8 (so far) | yes | pending | yes | still lit |

**Reading the G1 table.** G1's four hits are big ones: Jul 2007, Jul 2015, Aug 2015 and Feb 2020 each fell more than 10%. Its six misses were followed by rallies. On the 5% measure that comes out at the base rate, so the rule gives "context only". G1 does beat the base on the 10% measure (40% vs 22.5%, chance 0.17), but your rule is set on the 5% measure, so the label stays.

**Reading the G2 table.** G2 led the 2007 top (Jul and Sep 2007), Aug 2015, Q4 2018, Mar-Apr 2025 and now Nov 2026. The live 2026 episode (16 Oct) has already fallen 5% before rising 5%. It is not scored, because its 12-month window is not complete. If it were counted, G2 would be 8 of 14 (57%), +20.5 pts, chance 0.096. The label is the same either way.

**Escalated badge.** G1 clears the 10-point bar: +58 pts, though it rests on only 4 re-fired episodes. G2 does not: +5.6 pts on complete windows. (With the live episode counted, G2 would be exactly +10.0 pts.) So the badge is on for G1 re-fires and off for G2 re-fires. `decisions.json` has `escalated_badge_by_signal` = {G1: true, G2: false}. The single `escalated_badge` key is true because one signal earns it, so the engine should read the per-signal key.

## Test 2: card states

The lifecycle was simulated day by day exactly as written:

- A fire turns the card ACTIVE at that day's close (the trigger close).
- CONFIRMED when SPX closes 5% below the trigger close before 5% above.
- FAILED when it closes 5% above first. A failed card moves to Recently Resolved straight away.
- ACTIVE and CONFIRMED end 3 months after the last fire. Every fire day while the card is lit resets that clock, and each fresh fire adds 1 to the re-fire count.
- Recently Resolved lasts 4 weeks, or until G fires again, which opens a new card.

Because a fire while a card is still lit joins that card, there are fewer cards than episodes (G1: 8 cards from 10 episodes).

| | G1 | G2 |
|---|---|---|
| Cards (finished) | 8 (8) | 11 (10) |
| CONFIRMED | 3 (38%) | 5 (50%) |
| FAILED | 5 (62%) | 4 (40%) |
| Expired after 3 months with no 5% move either way | 0 | 1 (10%) |
| Calendar days lit: median / average / longest | 63 / 68 / 147 | 101 / 105 / 187 |
| Days from trigger to CONFIRMED (median) | 51 | 23 |
| Share of all trading days since 2007: ACTIVE / CONFIRMED / Recently Resolved / off | 4.4% / 3.2% / 3.2% / 89.2% | 7.5% / 7.7% / 3.8% / 81.0% |
| Re-fires while lit (total) | 8 | 21 |

Every card, with its dates, is in `results/g_lifecycle_cards.csv`.

**Grid: 3/5/7% × 2/3/6 months.** Your rule: switch only if another setting raises the CONFIRMED share by 10 pts or more with at least 8 episodes. Your 7 Nov WhatsApp rule says fewer than 8 is not a fail, and 3 is enough with a low-n flag. Both readings are shown below:

| | Settings that clear +10 pts with at least 8 cards (30 Nov wording) | Settings that clear +10 pts with at least 3 cards (7 Nov low-n rule) |
|---|---|---|
| G1 | none | none |
| G2 | 3%/2m and 3%/3m (64%, +13.6 pts, 11 cards); 5%/6m (63%, +12.5 pts, 8 cards) | the same three, plus 3%/6m (71%, +21.4 pts, 7 cards) and 7%/6m (83%, +33.3 pts, 6 cards) |
| Largest rise for G2 | 3% / 3 months | 7% / 6 months |

Full grid:

**Lifecycle grid** (CONFIRMED share of finished cards; default = 5% / 3 months)

| signal | move | months | finished cards | confirmed | failed | expired | CONFIRMED share | change vs default | passes with >= 8 | passes with >= 3 (low-n) | median days lit | same card from every day (context) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | 3% | 2 | 11 | 3 | 8 | 0 | 27% | -10.2 pts | no | no | 17 | 38% |
| G1 | 3% | 3 | 11 | 3 | 8 | 0 | 27% | -10.2 pts | no | no | 17 | 40% |
| G1 | 3% | 6 | 11 | 3 | 8 | 0 | 27% | -10.2 pts | no | no | 17 | 42% |
| G1 | 5% | 2 | 9 | 3 | 5 | 1 | 33% | -4.2 pts | no | no | 31 | 27% |
| G1 | 5% | 3 | 8 | 3 | 5 | 0 | 38% | +0.0 pts | no | no | 63 | 32% |
| G1 | 5% | 6 | 8 | 3 | 5 | 0 | 38% | +0.0 pts | no | no | 64 | 36% |
| G1 | 7% | 2 | 9 | 2 | 5 | 2 | 22% | -15.3 pts | no | no | 56 | 19% |
| G1 | 7% | 3 | 8 | 2 | 5 | 1 | 25% | -12.5 pts | no | no | 76 | 24% |
| G1 | 7% | 6 | 8 | 3 | 5 | 0 | 38% | +0.0 pts | no | no | 86 | 30% |
| G2 | 3% | 2 | 11 | 7 | 4 | 0 | 64% | +13.6 pts | yes | yes | 62 | 38% |
| G2 | 3% | 3 | 11 | 7 | 4 | 0 | 64% | +13.6 pts | yes | yes | 95 | 40% |
| G2 | 3% | 6 | 7 | 5 | 2 | 0 | 71% | +21.4 pts | no | yes | 197 | 42% |
| G2 | 5% | 2 | 10 | 5 | 3 | 2 | 50% | +0.0 pts | no | no | 86 | 27% |
| G2 | 5% | 3 | 10 | 5 | 4 | 1 | 50% | +0.0 pts | no | no | 101 | 32% |
| G2 | 5% | 6 | 8 | 5 | 3 | 0 | 62% | +12.5 pts | yes | yes | 192 | 36% |
| G2 | 7% | 2 | 9 | 5 | 2 | 2 | 56% | +5.6 pts | no | no | 105 | 19% |
| G2 | 7% | 3 | 9 | 5 | 2 | 2 | 56% | +5.6 pts | no | no | 132 | 24% |
| G2 | 7% | 6 | 6 | 5 | 1 | 0 | 83% | +33.3 pts | no | yes | 252 | 30% |

**Outcome: keep the default 5% / 3 months / 4 weeks.** There are two reasons:

1. The lifecycle is one rule for both cards. G1 gets worse under every other setting: its CONFIRMED share drops by 10 to 15 pts at 3% and at 7%.
2. For G2 the two readings pick different settings: 3%/3m under the 30 Nov wording, 7%/6m under the 7 Nov rule.

Under our rule, we adopt a change only when both readings agree, so the default stays. Both points are listed as questions in `decisions.json` → `conflicts`.

**Context.** A wider window lifts the CONFIRMED share for every day, not only for G days, because SPX has more time to fall 5%. A card started on every trading day confirms 32% of the time at 5%/3m and 36% at 5%/6m. The last column of the grid table shows this for each setting.

## Test 3: the 2 Nov G2 fire

| Check | Finding |
|---|---|
| Live rule on 2 Nov | Old G only: `CONFIG.yaml` has one `G` block (VXTS < 1.0, HY 4w +30bps, VIX ≤ 20). The 2 Nov nightly JSON has one G row, gate "< 1.0", INACTIVE. **Confirmed.** |
| VXTS that day | **1.046** in the 2 Nov nightly JSON, as you said, so the old G's VXTS leg was not met. HY 4w was +32 and VIX 19.96, so the other two legs were met. |
| Would G2 have fired? | **Yes, on the numbers the nightly saw.** VXTS 1.046 < 1.05, HY 13w +59 ≥ +40, VIX 19.96 ≤ 20. |
| 26 Nov nightly JSON | Only the old G row (gate "< 1.0", INACTIVE: VXTS 0.929, HY 4w +58, VIX 28.29 fails). There are no G1/G2 fields. The 2 Dec JSON is the same. `combo_fires` holds only 3 old-G rows (16 Mar 2007, 1 Aug 2014, 31 Jan 2020) and no G1/G2 rows. **Confirmed.** |

**One correction.** Until 27 Nov the nightly ran at 18:01 UTC, which is 1:01 PM in New York, so its "2 Nov" values were mid-session. The official 2 Nov close stored now is **VIX 21.15** and VXTS 1.021. **On the close, G2 did not fire on 2 Nov**, because VIX was above 20. Since 30 Nov the run is at 4:31 PM ET and uses closes.

On closes, G2 fired on **16 Oct 2026** (VXTS 1.026, HY 13w +50, VIX 19.99) and on **9 Nov 2026** (VXTS 1.047, HY 13w +64, VIX 19.92). Those two days are one episode, 16 Oct to 9 Nov, and it covers 2 Nov. The 9 Nov nightly missed it too, because mid-session VIX was 20.30. 16 Oct comes before the first saved nightly JSON (26 Oct).

**Proposed for G2's history:** show the episode as first fire 16 Oct 2026, last fire 9 Nov 2026, with a note: "2 Nov also met G2 on the 1 PM reading (VIX 19.96); the close was 21.15."

**G1 and G2 today (2 Dec close)**

- **G1: not lit.**
  - Legs: VXTS 1.102 (needs below 1.00), HY 4w +11bps (needs +30), VIX 18.38 (met).
  - The last G1 card was Jan-May 2020.
- **G2: CONFIRMED.**
  - Card lit since 16 Oct 2026, trigger close 7,659.44. Re-fired on 9 Nov, which reset the clock.
  - CONFIRMED on 19 Nov, when SPX closed below 7,276.47 (−5%).
  - Largest fall so far: −9.8% (6,910.39 on 20 Nov). SPX now 7,401.26, −3.4% vs the trigger.
  - Stays lit until **9 Feb 2027** unless it fires again.
  - Legs today: VXTS 1.102 (not met), HY 13w +85bps (met), VIX 18.38 (met).
  - If the trigger were taken as 2 Nov (close 7,541.40), the card would still be CONFIRMED, since the 20 Nov close was below 7,164.

---

## Caveats

1. **Small numbers.** Neither signal's main result is beyond chance at the usual 5% level (G2 p = 0.16). The labels follow your 10-point rule, not a significance test. That is why G2 is "provisional".
2. **G1's label is borderline on data timing.** FRED publishes the HY spread for day *t* on the morning of *t+1*. We used same-day values, as the engine and the 29 Oct study do. With the HY spread lagged one day, G1 has 12 episodes, 6 hits (50%), +13.4 pts, and would be "provisional". G2 does not change (`results/sensitivity.json`).
3. **Trigger close.** The trigger close is the first fire of the card. A re-fire resets the 3-month clock but not the ±5% levels. If E1's engine resets the levels on a re-fire instead, the state counts change slightly.
4. **Re-fire definition.** A re-fire means the condition switched off for at least one trading day and then came back within 8 weeks of the first fire. Consecutive fire days count as one fire.
5. **All checks use closes.** CONFIRMED and FAILED are decided on closes, never on intraday prices.

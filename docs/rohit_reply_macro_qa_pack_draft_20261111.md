Reply to: thread "Macro Runic – open items as of 14 Oct (page 8514, stamped 13 Oct 4 PM)" (thread 1a13e560e2803c7e, last Rohit mail msg 1a18b71f3740dbaa, 29 Oct), covering his 27 to 29 Oct WhatsApp comments pasted in msg 1a18ab7203912c18 and his 7 Nov WhatsApp lines. Replaces the "walk me through the attachments" problem of our 5 Nov mail. Attach: nothing needed (every number is in the body); optional backup 02_EXTREME_episodes_all_12_variables.csv.

---

Hi sir,

You said the attached sweep files are not easy to review, so this mail answers your questions one by one, with the numbers right under each. Nothing here needs an attachment opened. Everything is from dev (8514); nothing on the site changed for this mail.

**1. VIX EXTREME: all 9 episodes and what SPX did**

> VIX EXTREME (9 episodes): 6M median +18.8%. —> which table do i see all episides and all outcomes
>
> i e i wanted to see for each spisode teh 6m spx %change

There is no table for this on the website today. It was only in the file 02 csv I sent, which is why you could not find it. Here it is. A Friday counts as EXTREME when VIX is at or above 35, or at or above its 95th percentile, or jumps 40% or more in a day. Episodes are collapsed with the 4 week rule and dated at the first Friday. SPX change is from that Friday's close.

| # | Friday | VIX | SPX 1M | SPX 3M | SPX 6M |
|---|---|---|---|---|---|
| 1 | 4 Feb 1994 | 15.3 | -1.1% | -4.7% | -2.7% |
| 2 | 1 Apr 1994 | 20.5 | +1.1% | +0.1% | +3.8% |
| 3 | 31 Oct 1997 | 35.1 | +4.5% | +7.2% | +22.6% |
| 4 | 28 Aug 1998 | 39.6 | +1.7% | +16.1% | +20.6% |
| 5 | 21 Sep 2001 | 42.7 | +11.2% | +18.5% | +18.9% |
| 6 | 19 Jul 2002 | 38.2 | +9.6% | +4.3% | +6.4% |
| 7 | 3 Oct 2008 | 45.1 | -11.9% | -15.2% | -23.4% |
| 8 | 28 Feb 2020 | 40.1 | -14.0% | +3.0% | +18.8% |
| 9 | 4 Apr 2025 | 45.3 | +12.1% | +23.8% | +32.4% |
| | **Median, all 9** | | +1.7% | +4.3% | +18.8% |
| | **SPX up, all 9** | | 6 of 9 | 7 of 9 | 7 of 9 |
| | All Fridays since 1990, SPX up | | 62.4% | 70.4% | 74.1% |

So the +18.8% 6M median is real, but the hit rate is only 7 of 9 (77.8%) against 74.1% for any Friday, so the edge is in the size of the rebounds, not in how often it is up. The two misses are 2008 (-23.4%) and Feb 1994 (-2.7%).

Rows 1 and 2 are weak. VIX was only 15.3 and 20.5 on those Fridays, and the 1994 data we hold is weekly, so a big week on week rise was read as a one day jump. Without them (7 episodes, all with VIX 35 or more): 1M median +4.5% (up 5 of 7), 3M median +7.2% (up 6 of 7), 6M median +18.9% (up 6 of 7).

**2. The 8 episode rule**

> Your 9 Oct pass/fail rules a) to e), with at least 8 distinct episodes -- dude ive moved beyonf 8 distinct but u are stuck on it- i dont ant to fail if its <8. even 3 ill take it and would like to see analog output and flag it.
>
> ive given this feedbacka few times

Understood, the 8 is gone. Rule a) is now 3 or more episodes. With 3 to 7 episodes the level or combo passes a) with a LOW N flag, and every episode is listed with its date and SPX returns (like the VIX table above). It is in the re-run code and the Runic combo data on dev. The one thing I kept is your 6 Aug floor, no hit rate % under 5 episodes, only the list. In the table in question 3, B (4 episodes) and F (7 episodes) are the low n ones; I show B as a count (4 of 4) there, and the page itself still shows no % for B.

**3. Which attachment, and A to G in one table**

> do i look in the A-G combo analysis attachm,ent?
>
> for this point
>
> its not user friendly to review like this. ull have to walk me thro the sheet wrt my questions. else we will be communicaitng via email forever

No, please do not use that file for this point. It is a July grid of thresholds and does not carry the pass/fail. Here is each combo as it runs today, on its stored fire list, collapsed to episodes with the 4 week rule. Baseline is the share of all Fridays between the combo's first and last fire on which SPX moved the same way over the same horizon. Rule b) here: at least 70% of episodes beat a normal period's average return at that horizon, and the average and the median are not worse than normal, and it still holds without the best episode. Rule c): the average beats a normal period in both halves of the pre/post 2 May 2023 split and the 2009 to 2017 / 2018 to 2026 split.

| Combo | Gate on the page now | Episodes | Test | Hit rate vs baseline | a | b | c | Why |
|---|---|---|---|---|---|---|---|---|
| A BRAVE | 2 of 4: NFCI, HY, WALCL, CNH, easy side | 11 | 6M up | 81.8% vs 79.4% | pass | fail | pass | only 6 of 11 episodes beat a normal 6M (54.5%) |
| A FEARFUL | same, tight side | 14 | 6M down | 35.7% vs 24.9% | pass | fail | fail | 5 of 14 beat normal; post 2018 half is -7.2 pts |
| B | VIX 25+, HY 400bps+, CFTC 15th or lower, all 3 | 4 (12 Jun 2012, 22 May 2020, 4 Sep 2020, 30 Sep 2022) | 3M up | 4 of 4 vs 74.6% | pass, low n | pass | not testable | all 4 are before May 2023; avg +9.9% vs +2.7% normal |
| C | WTI 4wk +10%, CPI surprise 0.2+, WALCL flat | 0 | 6M down | none | fail | n/a | n/a | no stored fire left since the 20 Mar 2026 row was removed; CPI leg waits for your Bloomberg data |
| D | 2 of 3: VXTS 1.18+, CFTC 95th+, VIX 13 or lower | 10 | 1W down | 5 of 10 vs 39.8% | pass | fail | not testable | avg +0.16% vs +0.26% normal; no episode after May 2023 |
| E | CAPE 32+, NFCI -0.15 or lower, CFTC 85th+, all 3 | 12 | 12M down | 0 of 12 vs 18.8% | pass | fail | fail | SPX rose 12 of 12, avg +18.1% vs +11.7% normal; page shows it as pending |
| F | SPX reclaims 50 week avg with +3% week, CFTC 50th or lower | 7 | 6M up | 6 of 7 (85.7%) vs 78.5% | pass, low n | pass | pass | avg +11.2% vs +5.9% normal; both halves of both splits positive |
| G | VXTS below 1.0, HY +30bps in 4 weeks, VIX below 20 | 10 (daily check, since 2007) | 1M down | 2 of 10 vs 36.3% | pass | fail | not run | SPX was up a month later after 8 of 10; no hit rate shown on the page |

Rules d) (neighbouring gates agree) and e) (timing) need a re-run of neighbouring gates for each combo, which I have only done for the CFTC levels (question 7). So no combo can be called validated yet, and F is the closest: it passes a), b) and c). On the page F stays provisional until d) and e) are run.

**4. The new validated bar**

> None meets your new validated bar, so please read them as provisional.—> what is the new validated bar just to clarify?

Your 9 Oct rules a) to e), plus your 16 Oct call line that a signal must beat the market's own up rate (about 60% for an up call), not a coin toss.

| Rule | What has to be true |
|---|---|
| a) | 3 or more episodes (3 to 7 pass with the low n flag and every episode listed) |
| b) | 70% or more of episodes beat a normal period at the same horizon; average and median not worse; still true without the best episode |
| c) | right sign in both halves of the pre/post 2 May 2023 split and the 2009 to 2017 / 2018 to 2026 split |
| d) | neighbouring thresholds agree in sign and are within 20 points of the hit rate |
| e) | timing: a squeeze pays within 4 to 8 weeks, a liquidity exit's down periods are at least 1 point worse than a normal down period |

The tolerances in b), c) and e) (0.5 pt on the median, 13 weeks between top episodes, 20 pts, 1 pt) are mine, since your mail gives the words, not the numbers.

**5. Fact patterns with only 3 or 4 episodes**

> did you even if less than 8 figure out suitable threhsolds… wheer we have a fact pattern even if say 3 episodes which sjhow extreme theshold based expected fwd s and p performance
>
> you wirte attached - where is it attached?
>
> rfesults attached where?

Yes. These are the EXTREME readings with 3 to 7 episodes (all flagged low n), SPX after each. UP means the variable is at the high end, DOWN the low end. The median is the middle episode, the "up" figures are how many of the episodes SPX was up, with the share of all Fridays in brackets.

| Reading | Episodes | 1M median, up | 3M median, up | 6M median, up |
|---|---|---|---|---|
| VXTS at or below 0.85 | 4 | -6.3%, 1 of 4 (64%) | +4.5%, 3 of 4 (72%) | +8.0%, 2 of 4 (74%) |
| CNH up 3.5% or more in 4 weeks | 3 | +1.6%, 3 of 3 (66%) | +4.1%, 2 of 3 (75%) | -5.6%, 1 of 3 (79%) |
| NFCI easy extreme | 3 | +2.2%, 3 of 3 (62%) | +3.1%, 2 of 3 (70%) | +4.7%, 3 of 3 (74%) |
| CURVE extreme (inverted) | 3 | +0.0%, 2 of 3 (62%) | +5.9%, 2 of 3 (70%) | +5.4%, 2 of 3 (74%) |
| CAPE 32 and above | 5 | +3.3%, 5 of 5 (62%) | +3.4%, 4 of 5 (70%) | +6.3%, 4 of 5 (74%) |

Worth knowing: VXTS at or below 0.85 is the only one with a clearly different first month (down 3 of 4, median -6.3%), then it recovers. CNH is the only one with a clearly weak 6M (down 2 of 3). The rest are not distinguishable from a normal period. The same list for the readings with 8 or more episodes (VIX, WALCL, HY, GSR, WTI and so on) is in file 02 of the 5 Nov mail; the files did not go through on the 25 Oct mail, and the 5 Nov mail has them numbered 01 to 10.

**6. The closest setups (analogs)**

> do the analogs identify situations such as single or multi variable time series relationships as originally intended? Or is it as of now still the One and Done analysis of what constututes Analog combos?
>
> How is the closest analog chosen? Every analog should show its date, the variable values, forward returns and the source. ... —> Not sure this point is completely answered. Or if it is, it is not clear to me perhaps

- **Where:** MACRO · RUNIC page, tab ANALOG TABLES, top card "Closest past setups (all variables)". The combo analog table is below it.
- **Always or only on a pattern:** always, every day, whether or not a combo is active. The combo table below it only shows when a combo is active.
- **The 10 variables:** NFCI, HY, WALCL, WTI, VIX, VXTS, CFTC, CURVE, GSR, CAPE. CPI and CNH are not in it.
- **How closest is measured:** for every past Friday I take each variable's stored percentile (0 to 100, in that variable's own window) and compare it with today's. Distance is the root mean square gap in percentile points over the variables both dates have (at least 6, and within 2 of today's count). The 5 smallest, from separate episodes 26 weeks apart and with the 3 month return matured, are shown.
- **Multi or single variable:** it is multi variable at one date (all 10 together). It is not a time series match. It does not look at how a variable got there (the last 4 or 13 weeks), and it does not search one variable's own history on its own. That would be a second table and I have not built it.

On the 23 Nov run:

| Friday | Gap (pct pts) | Closest on | Most different on | SPX 1M | SPX 3M | SPX 6M |
|---|---|---|---|---|---|---|
| 15 Jan 2016 | 13.8 | VIX, HY, WALCL | CURVE, CFTC | -0.8% | +10.7% | +15.0% |
| 4 Apr 2025 | 15.1 | CAPE, VXTS, CURVE | WALCL, HY | +12.1% | +23.8% | +32.4% |
| 28 Feb 2020 | 15.4 | CAPE, VXTS, HY | WALCL, CFTC | -14.0% | +3.0% | +18.8% |
| 31 May 2019 | 16.0 | GSR, CAPE, WTI | CFTC, WALCL | +6.9% | +6.3% | +14.1% |
| 23 Nov 2018 | 17.0 | CAPE, NFCI, CFTC | HY, GSR | -8.2% | +6.1% | +7.4% |

SPX was up 3 months later after all 5 (median +6.3%, worst +3.0%). Two of the five dates, 4 Apr 2025 and 28 Feb 2020, are also VIX EXTREME episodes in question 1. The five dates change as the percentiles move; on 5 Nov they were 28 Jun 2019, 3 Jul 2020 and 19 Oct 2007. A gap of 14 to 17 points is not very close, so I would read it as context, not a forecast. Each row on the page also shows then and now percentile for every variable, and the source.

**7. A CFTC threshold you can use**

> None passes noted. Is there any cftc threshold that you recommend using that makes sense to use? Again, please feel free to share results
>
> please answer this

My recommendation, on the 3 year net/OI rank (the one that decides), SPX after each episode:

| Gate | Episodes | Result | a | b | c | e |
|---|---|---|---|---|---|---|
| B: CFTC 15th or lower, inside B (13w up) | 3 (22 May 2020 +14.9%, 4 Sep 2020 +7.9%, 30 Sep 2022 +7.1%) | all 3 up vs 76% normal | pass, low n | pass | fail | pass |
| B without the CFTC leg (VIX and HY only) | 7 | 7 of 7 up at 13w, avg +6.0% vs +3.3% | pass, low n | pass | fail | fail |
| E: FM 85th or higher (52w, SPX down is the hit) | 6 (5 matured) | avg +2.8% vs +13.0% normal; 40% down vs 13% | pass, low n | pass | fail | fail |
| E: FM 90th or higher | 5 | avg +0.1% vs +13.0% | pass, low n | pass | fail | pass |
| E: FM 95th or higher | 5 | avg -3.4% vs +13.0%; down 4 of 5 | pass, low n | fail | fail | pass |
| D: FM 95th or higher (1w) | 22 | down 54.5% vs 41.4% normal; avg -0.11% vs +0.27% | pass | fail | pass | pass |

What I would use:
- **B:** keep the 15th as a visible flag, not a gate. The 3 episodes with it are all up, but the 7 without it are also all up, so the CFTC leg adds nothing. Rule c) fails only because all 3 are in 2020 to 2022.
- **E:** keep the 85th. It cuts the average 52 week return from +13.0% to +2.8%. Only 5 matured episodes, so it carries the low n flag.
- **D:** flag only. SPX is down a week later more often than normal (54.5% vs 41.4%), but it fails b).

Nothing passes a) to e) in full. This is the recommendation from my 5 Nov mail, now with the low n rule applied: no level changed from fail to pass because of the 3 episode minimum.

**8. Combo G thresholds**

> shdnt it be 1.12 vs below 1.1? i thought triggers were 1.1 and 0.9 here on either side? as ive been askling have you tested everything nad were yuou happy with those thtreshold choices?

1.10 and 0.95 (RARE) and 1.20 and 0.85 (EXTREME) only set the colour of the VXTS tile. G's own gate is VXTS below 1.0, because G is meant to fire while VIX is still below 20. 1.12 is normal contango, so it does not meet G. I tested the gate at 0.95, 1.00 and 1.05, with HY widening of 30bps or more in 4 weeks and VIX at or below 20, daily readings since 2007:

| VXTS below | Episodes | SPX down 1M later | Down 5% or more within 3M |
|---|---|---|---|
| 0.95 | 1 (Mar 2007) | 0 of 1 | 0 of 1 |
| 1.00 (today's G) | 10 | 2 of 10 (20%) | 4 of 10 |
| 1.05 | 22 | 4 of 21 | 8 of 21 |

A normal Friday sees SPX down a month later 36.3% of the time (2007 to 2020), so at 1.00 G has no bearish edge. It caught Jul 2007, Aug 2015 and the 27 Jan 2020 start of COVID (3M -11.3%, worst drawdown -31.0%) but also fired in 2014, 2016 and 2019 when SPX kept going up. So no, I am not happy with it as it stands. The version I proposed in Part 4 Q2 of my 5 Nov mail (VXTS below 1.05, HY +40bps over 13 weeks, VIX at or below 20) had 14 episodes and a 5% or deeper dip within 3 months 62% of the time against 34% normally. It is still waiting for your view.

**My question**

> 7 Nov: "i dont ant to fail if its <8. even 3 ill take it"

With 3 to 5 episodes, rule c) (right sign in both halves of the pre/post May 2023 split) can almost never pass, because one half is empty (B and D above). OK to show c) as "not testable, low n" with the flag in those cases, instead of a fail? It unblocks how B, D and the CFTC levels are labelled on the page.

Thanks,
Divyanshu

---

### Note for Divyanshu (not part of the reply)

- **Check before sending:** Rohit's quoted lines are from the 29 Oct mail paste (27 to 29 Oct WhatsApp) and your 7 Nov WhatsApp lines. His "its not user friendly to review like this ..." line came to me without a date or channel. I placed it under question 3 as 7 Nov; confirm the date and channel, or move it into the opening line.
- **The VIX table is recomputed, not new.** Entries, values and SPX returns match `02_EXTREME_episodes_all_12_variables.csv` and I re-derived the 1M/3M/6M from `spx_yahoo.csv` (0 differences). Baselines 62.4 / 70.4 / 74.1% are all Fridays from 5 Jan 1990.
- **Two VIX rows are probably artefacts (not fixed).** 4 Feb 1994 and 1 Apr 1994: stored VIX history before the daily feed is Friday only, so a week on week jump of +53% (9.94 to 15.25) and +50% was read as the 40% "single day" EXTREME trigger. The mail says so in plain words and gives the 7 row version. The EXTREME classifier is unchanged; consider requiring the jump on consecutive daily rows. Not logged as done.
- **A to G b) and c) are my application of his rules to the stored episode lists**, same tolerances as the CFTC re-run (0.5 pt median, drop best episode, an empty half is a fail). I show an empty half as "not testable" for B and D, which is the question at the end. d) and e) were not run for combos and the mail says so. G's row is from the daily check file (`06_combo_G_fire_details_5f.md`), not stored fires.
- **Baselines differ slightly from older mails.** B 74.6% (all Fridays 1 Jun 2012 to 30 Sep 2022); the 15 Oct engine figure 76.7% was over an older fire window. D 39.8% and E 18.8% likewise. FEARFUL base 24.9% is the engine value (4 Nov mail said 24.9% too). Stored episode returns match the page (B +9.87%, F +11.15%, BRAVE 81.8%, FEARFUL 35.7%).
- **E, as run today, is the wrong way round** (SPX up after all 12 episodes). The page already shows E as pending (MR-004), so I only state the numbers. Raise on the call if you want to say more.
- **Question 7 mixes two files.** B and E rows come from `rohit_29oct_runic/cftc/results_29oct_cftc.json` (`task2_combo_context`, re-run 7 Nov, 3y rank); the D 95th row is from the same file. The 5 Nov mail said "drop B as a gate": consistent with the 7 episodes without the CFTC leg also being 7 of 7 up.
- **Closest setups table refreshed on 23 Nov** from `macro_intelligence/output/runic_output.json` (dev nightly dated 23 Nov). The dates move daily; reread the file if you send later. I could not check the live page in a browser; the tab and card names come from `components/runic/RunicAnalogPanel.vue` and `constants/runic-macro-data.ts` in `/home/ubuntu/MindwealthUI_Vue`.
- **Stale label in file 02.** The csv summary still says "fact pattern, not validated (n<8)". The mail uses low n. Regenerate before attaching it again (I did not attach it).
- **Left out on purpose:** the C 2 leg replay, A+ and NFCI proposals (already in the 5 Nov mail and still waiting for his view), and the conviction and AAII side remarks from the 29 Oct WhatsApp batch (other features).
- **Unrelated in his messages:** his 29 Oct lines about MCD earnings and entering any asset on the conviction page are a different feature; not mentioned here.
- **No `[DATE]` placeholders;** the mail does not mention the merge.

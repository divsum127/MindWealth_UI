Subject: Re: Macro Runic results for my 30 Nov email: answers to your 4 questions, follow-ups, and combo improvements · Reply to msg 1a263019bcec6349 (11 Dec) and 1a26f182565e7915 (13 Dec) · Attachments: none · DRAFT, NOT SENT (Jira MW-15)

---

Hi sir,

This covers your 11 Dec email and the 13 Dec corrections, point by point. Everything below is on the dev site (8514) and moves to the live site with the next release.

**PART 1: DONE**

- **1. G2 card:** now 7% / 6 months. It is 4 of 6 (67%) vs 30.4% on a normal day, labelled "Few episodes (6), not yet judged".
- **2. B:** live without CFTC, graded "Better than normal, small sample", 7 of 8 up at 3M vs 75%, with the "B with CFTC also met" line (4 of 4, few episodes) and the pre-2009 caveat.
- **4. PPI:** Trading Economics carries the consensus, so it now uses the surprise.
- **5, 6, 9, 14. Wording:** changed as you wrote. "Fast Money least short in 3 years" replaces "crowded fast money" everywhere, including the site's fallback text. G1's escalated badge is removed.
- **10. F:** 17 Jul 2009 is added, so it is 8 of 9.
- **11. Nightly timing:** the nightly now runs at 4:30 PM New York on both sides of the 14 Mar 2027 clock change, so nothing needs to move in March. Each stage of the Claude report chain (data pull, detection, the two Claude calls, the report files, the email) now logs its start time, how long it took and whether it worked. The 16 Dec run was the first one logged: every stage worked and the email went out at 4:31 PM New York.
- **12. Hit rates:** the old A ~78%, B 87-91% and C ~83% are gone from the site. Every combo now shows its tested record and grade, for example A 11 of 13 up at 6M vs 74%, B 7 of 8, C "No better than normal" at 14 of 55. The combos table used an older figure for B and D next to the card; it now shows the card's record. The cheat sheet itself is your v2.2 PDF from May; I will refresh it from Table J once I have the audit doc (Part 3, question 5).
- **18. Posture:** E, C and A FEARFUL no longer move it. It now reads neutral.
- **21. G1:** now a warning, 6 of 12 (50%) vs 36.6%, p 0.25.
- **22. D and D-confirmed:** both "Statistically solid" with your text. D-confirmed was down at 3M in 3 of 11 (27%) vs 24.6% normally, so it says "Not a sell signal", with 8 of 11 higher. D is a dip warning, not a top, on the page, the cards, the alert emails and the nightly report's flip conditions.
- **Email subjects:** they now say what fired and what it means. D and D-confirmed get their own alert.

**PART 2: RESULTS YOU ASKED FOR**

> 1. (b) List the 6 cards at 7%/6m: dates, outcome, and days from trigger to the move.

- 11 Jul 2007: fell 7% in 35 days
- 13 Jun 2011: fell 7% in 56 days
- 1 Aug 2014: rose 7% first
- 10 Dec 2014: neither within 6 months
- 15 Nov 2018: fell 7% in 34 days
- 19 Mar 2025: fell 7% in 16 days

May 2019 is not a separate card, because the Nov 2018 card was still lit. The live card (16 Oct) played out on 20 Nov.

> 1. (a) Compute the normal for each setting

| Move | 2 months | 3 months | 6 months |
|---|---|---|---|
| 3% | 37.8% | 40.1% | 41.8% |
| 5% | 26.5% | 31.4% | 36.1% |
| 7% | 18.4% | 23.7% | 30.4% |

> 7. ... so we can later answer questions like "did VXTS go below 1.00 on 2 Nov?"

It did not, the low was 1.007 at 15:45 ET. All G2 legs were met at 12:45 ET that day, but it faded by the close.

> 15. Stored nightly history before 30 Nov. Those rows were captured at 1 PM New York, not at the close. If any card, analog table, history chart or test reads stored nightly rows (not rebuilt from official closes), rebuild them from closes. If a row can't be rebuilt, mark it "mid-session" and exclude it from tests. Tell me which tables were affected.

Every affected row could be rebuilt from closes, so nothing needed the "mid-session" mark. The tables:

- **Daily variable readings:** the market priced variables (VIX, VIX3M, gold/silver and the other Yahoo series) were replaced with official closes. 372 rows dated before 30 Nov changed, over 209 dates.
- **Weekly combo fires and their forward returns:** the Friday rows for the price based combos (B, D, D-confirmed, F, G1, G2) were re-detected from closes for every Friday from 12 Jun to 11 Dec. 20 of those 26 Fridays changed, mostly D and D-confirmed WATCH rows; 11 Dec lost a B WATCH that came from Thursday's VIX 26.23 when Friday closed at 23.25. A, C and E read FRED, COT and CAPE data, which a mid-session run does not change, so they stayed as stored.
- **Percentile table behind the cards and the history charts:** re-synced from the corrected readings.
- **G1 / G2 daily history and cards:** rebuilt from closes.
- **Not affected:** the regime log (only its Fed cycle field is read, which is not a market price), the SSI tables (computed at 8 AM UTC, after the close) and the new intraday store (kept apart from closes by design).

The Friday job now runs at 5:45 PM New York (6:45 PM in summer), after every close including half days and the 5:20 PM futures settle, and it writes nothing if it ever runs before the close. From 18 Dec every Friday is stored this way.

> 16. Items you said go live "from now": macro emails back on, the macro-watch block in the four signal emails, the 15-minute intraday email scan. If live, reply with the first date each one sent. If not, give the date they will.

- Nightly macro email: back on since 8 Dec, 03:00 IST.
- Macro-watch block in the four signal emails (Claude report, New Signal, Outstanding Signal, Portfolio Risk Management): built, first send [DATE].
- 15 minute intraday scan: running every 15 minutes in test mode since 16 Dec, sending nothing. Live from [DATE], once you answer question 4 below.

**Still open**

- **3:** built, and on for G1 only until you answer question 1.
- **17:** waiting for Ahil's check on blank fields.
- **18:** I could not test 5-year forward CAPE, it needs a history of earnings estimates which we don't have.
- **18, 19, 20 and 23:** I'm going through the charts by eye in your order, B first.

**PART 3: These are a few questions where I need your help**

**1. B and the HY value**

> 11 Dec, point 3: "Switch everything to the value actually available at decision time"
>
> 13 Dec, point 2: "If B with CFTC then reaches 8+ episodes and beats normal by 10+ pts over the full sample, switch the live rule to the CFTC gate."

Where it stands:

| | Same day HY | HY known at the close |
|---|---|---|
| B without CFTC, since 2009 | 7 of 8, +12.1 pts | 5 of 6, +7.9 pts |
| B with CFTC, proxy from 1997 | 10 episodes, +11.8 pts | 8 episodes, +6.8 pts |

So same day HY says switch to the CFTC gate, and HY known at the close says don't. But with HY known at the close, B without CFTC also misses the bar.

My question: OK to use HY known at the close, and keep B without CFTC on screen as "Few episodes (6), not yet judged" until you confirm the timing rule?

**2. How long G2 stays on screen**

> 11 Dec, point 5: "on screen until [date] = 3 months after the last fire"

Where it stands: the 7% / 6 month card needs 6 months to play out, so I used 6. The live card then shows till 9 May 2027 instead of 9 Feb.

My question: OK with 6 months?

**3. F and the posture**

> 11 Dec, point 6: ""Statistically solid" (10+ pts over normal, p < 0.05)"

Where it stands: F is 8 of 9 (89%) vs 79%. That is just under 10 points, so by your rule it reads "No better than normal".

My question: should F stop moving the posture, same as C and E?

**4. Repeat intraday alerts**

> 11 Dec, point 7: "or when a flashed reading crosses back. Don't repeat the same event within 60 minutes unless it escalates."

Where it stands: over the last 59 sessions this gives 83 emails on 25 days, up to 9 in a day, and 39 of them only say a reading crossed back.

My question: OK if a cross-back must hold for two scans (about 30 minutes) before it emails?

**5. Audit doc**

> 11 Dec, point 13: "Audit doc (link below): read sections A to J and reply item by item."

Where it stands: the link didn't come through. Point 12 needs Table J from the same doc for the cheat sheet.

My question: could you please resend it?

Thanks,
Divyanshu

---

### Note for Divyanshu (not part of the reply)

- **Thread status (17 Dec):** you sent only the holding line on 16 Dec 08:18 ("would reply here for all the points"). Rohit answered 17 Dec 01:36 IST: "will await this asap". This full reply is still unsent.
- **Placeholders left:** the macro-watch [DATE] (the night you switch `MW_MACRO_WATCH_BLOCK=1` on, MW-33) and the intraday [DATE] (after his answer to question 4 and your yes, MW-29). Fill both or cut those two lines to "not switched on yet" before sending.
- **Check 8514 before sending.** Dev API and 8514 were rebuilt on 16 Dec (again on 17 Dec, now with the USD row and the Dates column from his 17 Dec mail). Pages: /macro Overview (G2 card, posture neutral), Combos tab (records, D / D-confirmed dip warning, E "Few episodes (7)"), Combo C detail (14 of 55), Runic/brief panels (no FOMO wording, D flip line), side nav "Combo D · Complacency (dip warning)", /sentiment, /conviction. Do not send Part 1 items you have not seen on the page.
- **Point 11 checked:** `nightly_stages.jsonl` has the full 16 Dec 21:30 UTC run, all stages ok, email and tier alert sent.
- **Point 12 checked:** the 16 Dec nightly email itself also shows C as "14 of 55", so email and site agree.
- **Point 15:** reworded to "From 18 Dec every Friday is stored this way", since the first run is Fri 18 Dec 22:45 UTC. Check `macro_intelligence/logs/friday_pull.log` on Saturday.
- **His 17 Dec priority mail, item 2,** quotes "B: 7 of 7 vs 75%". Our record for B without CFTC is 7 of 8 (and B with CFTC 4 of 4). Worth a look before he reads "7 of 8" here; the reply keeps our tested numbers.
- **Prod still runs the old Friday time (17:30 UTC) and the 18:00 UTC nightly** until the merge; the mail says dev.
- **Left out on purpose:** the hours question (answered on Slack), anything about the call, and the 17 Dec priority mail items (SSI v2, USD, row dates); those get their own reply.

Reply to: "Re: Macro Runic – open items as of 14 Oct (page 8514, stamped 13 Oct 4 PM)" (msg 1a18ab7203912c18, Part 1+2 WhatsApp paste) and "PART 3 response Re: Macro Runic – open items as of 14 Oct" (msg 1a18b71f3740dbaa), both 29 Oct 2026. Attach: see private note.

---

Hi sir,

Going through your two 29 Oct mails (the WhatsApp paste for Parts 1 and 2, and your inline answers on Part 3). Everything below is live on dev (8514). 8512 moves after the merge on [DATE]. This time the files are attached properly, the list is at the end.

**PART 1: DONE FROM YOUR 29 OCT ANSWERS**

- **CFTC window (Part 3 Q1):** the Runic CFTC leg now ranks Lev Money net divided by open interest over 3 years, and that rank decides the tier and the combo legs. The full history rank of the same ratio sits next to it for context. On the 27 Oct report it reads 20th on 3 years and 5th on full history. Stored history was re-ranked the same way and past combo fires re-derived.
- **NFCI (Part 3 Q2):** the row shows the level, the percentile with its window, and the 4 week and 13 week change. Proposed new cut offs are in Part 3 below.
- **WTI (Part 3 Q3):** moved to FRED spot DCOILWTICO, so no futures roll. CL=F stays only as a fallback if FRED is down.
- **CPI source (Part 3 Q4):** the CPI row now names the consensus source for each period (3 manual 2024 rows, Trading Economics from 10 Apr 2026). Two bad rows found and removed along the way.
- **A+ (Part 3 Q5):** built on your rule, GSR 4 week change at or above +8% and HY 4 week widening at or above +30bps. It shows as a separate early warning card, flag only. Test result and the short question are in Part 2.
- **B and other low n combos:** B still shows a fire when it is active, and its card now lists every past episode with SPX 1M/3M/6M, no hit rate. Same for C and G. B has 4 episodes now (Jun 2012, May 2020, Sep 2020, Sep 2022), the 2022 one came in after the net/OI re-rank.
- **Analogs:** besides past fires of the same combo, there is now a "closest past setups" table across all the variables, shown every day. Details under 5d below.
- **Phone:** checked every page at phone width. Macro tabs fixed (Combo Tracker and the Overview chips were spilling off screen). A few issues on other pages are noted and being fixed.

**PART 2: YOUR QUESTIONS, INLINE**

> Threshold evidence: attached ... None meets your new validated bar, so please read them as provisional.—> what is the new validated bar just to clarify?

Your 9 Oct pass/fail rules a) to e), with at least 8 distinct episodes (episodes de-duplicated with the 4 week gap), plus your call line that a signal has to clearly beat the baseline (about 60% for an up call). Anything short of that shows as provisional on the page.

> 3a: your validated rule is in code. Anything short of 8 episodes or your 9 Oct rules shows as provisional, D's 56.5% included. Episodes are de-duplicated (Part 2).—> did you even if less than 8 figure out suitable threhsolds… wheer we have a fact pattern even if say 3 episodes which sjhow extreme theshold based expected fwd s and p performance

Yes, I listed every EXTREME episode for all 12 variables with SPX 1M/3M/6M (attached). None is validated, but a few have a consistent low n pattern worth knowing:
- VXTS at or below 0.85 (4 episodes): 3 of 4 down at 1M (median -6.3%), then 3 of 4 up at 3M.
- VIX EXTREME (9 episodes): 6M median +18.8%.
- CNH up 3.5% or more in 4 weeks (3 episodes): 2 of 3 down at 6M.
- WALCL shrinking 2% or more (9 episodes): up at 6M only 56% against a 76% base.

> 8512 is still on the old line until the merge.-- whats the plan on merging

Merge on [DATE], after the dev changes are committed and checked. 8512 then gets the same CFTC series, the null forward fields and everything in Part 1.

> 1e) ... None of the three passes under either window. ... None passes noted. Is there any cftc threshold that you recommend using that makes sense to use? Again, please feel free to share results

I re-ran it on the 3 year net/OI rank you chose, 57 cells across levels, a change based version and FM with the RM effect removed (all attached). Nothing passes a) to e). My recommendation:
- **B (below 15th):** drop it as a gate, show it only as a flag. No cut from 5th to 25th beats the all weeks return, and inside B it removes 4 of the 7 winning VIX plus HY episodes.
- **D (at or above 95th):** keep as a flag. It is the only level with a bearish 1 week mean (-0.54% against +0.28%), but it fails rules b and c.
- **E (at or above 85th):** keep, this is the most useful one. CAPE plus NFCI alone have no bearish edge (52 week mean +15.8%); adding FM at 75th to 85th cuts it to +2.8% to +4.6% against 13.0%, and the neighbouring cuts agree. Only 5 graded episodes, so flag.

> lets look at the table of spisodes

Attached. 11 CPI prints have both actual and consensus. After removing the 2 bad rows, 9 remain, and of the clean ones with WTI below +5% only 5 are real Trading Economics prints, 3 of them not hot. Too few to put a number on, so it stays withheld until your Bloomberg history comes.

> F: one number now, on your reclaim rule: 7 episodes, 85.7% at 6M, avg +11.2%, provisional. Worth knowing: the April 2026 F would not have fired under your rule, because CFTC was at the 95th percentile in the 3 Apr reclaim week.—> i dont understand. why would april 2026 F not have fired at 95th percentile cftc? was our threshold even higher? and if so, remind me why it was higher ? thanks

The 50 is a ceiling, not a floor. F needs CFTC at or below the 50th, from your Cheat Sheet v2: "CFTC ≤50th pctile (not yet extreme long — fuel for forced covering) … hit rate drops ~20pp if CFTC already extreme long at reclaim." The 31 Mar report read high (89th on the new 3 year net/OI rank), so the leg failed. But there is a catch, see Part 3 Q3.

> FEARFUL 24 episodes, SPX down at 6M only 45.8% vs 25.0% base, so a weak bearish signal. Both provisional.-- so altho likleihood of down increases the new likelihood is till low

Agreed. And a correction: 45.8% was on the old episode rule. On the 4 week rule FEARFUL is 14 episodes, down at 6M 5 of 14 = 35.7% against 24.9%, still weak and not significant. BRAVE is 11 episodes, up at 6M 81.8% against 78.6%.

> explain precisely how 25% base was calculated? eg chance of a short trade in general succeeding on the spx? in any given year? starting any given month? any nuance here? what do YOU suggest should be the base? Do you think we have it right at the moment?

It is the chance a 6 month short started on a random Friday made money: all Fridays from FEARFUL's first to last fire (Feb 2008 to Nov 2024), share where SPX was lower 26 Fridays later. Every other way I tried lands close: daily, month start, since 1990, since 2003 and non-overlapping 6 month blocks all give 24% to 26.4%; calendar years give 27.8%. Rolling 5 year windows swing from 5% to 53%, so a short window is not a good base. I'd keep about 26%: all Fridays when the combo could have fired, same horizon as the hit side, and I'll add a significance figure next to it. So yes, the base is right.

> 3b) ... Every Friday from 5 Jan 1990 to about 10 Apr 2026, i.e. all Fridays whose 3-month window had closed when the script ran on 16 Jul. ... ——>> eg this one defined it on a Friday close... what does "whose 3-month window had closed" mean? How do we know if a 3m window has closed on any given friday? ... so what does 3m window close mean?

A Friday counts only if its 3 month later price (63 trading days after it) already existed when the script ran. On 16 Jul, Friday 10 Apr was in (its 63rd day was 13 Jul) and 17 Apr was out (20 Jul). So it is every Friday, minus the last 3 months. Re-run gives the same 1,893 Fridays, 29.42% down, average +2.41%.

> Copying Ahil to confirm how the C++ model reads these.—> talk to ahil he maynot see his name in middle of the longn email

Will do directly today.

> is the sentiment score updated on 8512? doesnt feel like it is

No, 8512 is still on the old line. It updates with the merge.

> 5d: analogs now come from our DB only ... —> do the analogs identify situations such as single or multi variable time series relationships as originally intended? Or is it as of now still the One and Done analysis of what constututes Analog combos?

Until now it was only past fires of the same combo. Now there is a second table: for each past Friday it compares the stored percentiles of 10 variables with today's, and shows the 5 closest dates from separate episodes, with the variables they matched on, the ones that differ, and SPX 1M/3M/6M. Today's closest are 28 Jun 2019, 3 Jul 2020 and 19 Oct 2007. It shows every day, combo or not.

> 5d) ... How is the closest analog chosen? Every analog should show its date, the variable values, forward returns and the source. ... Not sure this point is completely answered.

Point by point:
- Oct 1999, Jul 2007, Jan 2020 and the 12M -10.1% were written by the model, not from our DB. They are gone; the model no longer writes analogs.
- Combo analogs: past fires of the active combo, newest first, up to 5, each with date, leg values on that date, SPX 1M/3M/6M and the source. CFTC before Jun 2006 shows n/a.
- Closest analog (new table above): smallest average gap in percentile across the variables both dates have.

> 5e) ... From the model, E has no 3-week rule. All five came from the model writing freely, now replaced by the code-built list. —> same comment

All five came from the model, none from our rules. Now each flip line is built in code from the leg table: the combo, which side it pushes (A both ways, B bullish), how many legs are missing, and each missing leg's value against its gate. E has no 3 week rule, F uses your reclaim rule, NEUTRAL has no "strengthen" line.

> C is 1 of 3 as you said. G is 2 of 3 ... only VXTS fails (1.12 vs below 1.0).—>> shdnt it be 1.12 vs below 1.1? i thought triggers were 1.1 and 0.9 here on either side? as ive been askling have you tested everything nad were yuou happy with those thtreshold choices?

Two different things. 1.10 and 0.95 (RARE) and 1.20 and 0.85 (EXTREME) only set the VXTS tile's colour; there is no 0.90 gate. G's own leg is below 1.0, because G has to fire while VIX is still under 20, and since 2007 VXTS was below 0.90 with VIX at or below 20 on only 2 days (below 0.85 never). A deep inversion is itself a VIX spike, so it can't be "hidden" stress. 1.12 is normal contango. Testing says the current G has no bearish edge; my proposal is in Part 3 Q2.

> 5f) ... Keeping 1.0, details attached.-- AWAITING DETAILS

Attached now. On daily checks (not only Fridays) the current G fired on 22 days in 10 episodes since 2007. SPX was down a month later after 2 of the 10. The one real hit is 27 Jan 2020 (3M -11.3%, max drawdown -31.0%).

> I THINK WE SHOULD BE SHORT NOW BASED ON THIS RATIONALE/COMBO TRIGGERED PROBBALY SINCE A WEEK OR SO?

A+ is on since 15 Oct and still on (4 Nov: GSR +12.6%, HY +31bps). But history doesn't back a short on it. Over 2000 to 2026 your rule had 20 episodes. After the 19 matured ones SPX was lower 3 months later 21% of the time, against 31% on all Fridays, median +5.2%. What it does show is a rougher ride: the worst drop inside 3 months averaged -6.1% against -5.3%. No version of it (48 tested) shows a bearish edge. So on the page it is "stress confirmed, expect a rougher ride", flag only.

> ARE YOU COMFORTABLE WIHT HY HISTORY DATA ROBUSTNESS? WHAT SOURCE U USING? I RECALL WE HAD ISSUES HERE - ECO3MIN, BAA10Y PROXY ETC... CANT RECALL WHAT THE CONCLUSION WAS

Yes. It is the real ICE BofA HY OAS (BAMLH0A0HYM2) from 31 Dec 1996 to today. In April FRED cut free access to the last 3 years, so on 2 Aug we replaced the BAA10Y stand-in with a full copy of FRED's series saved in Nov 2025. Peaks match (15 Dec 2008 21.82%, 23 Mar 2020 10.87%), only 7 holiday rows are estimated.

> PLEASE CHECK IF LOOKING AT FM AGAINST RM (asset manager) NET/OI DO THEY MIRROR EACH OTHER IN WHICH CASE IT MAY BE STRUCTURALLY A HEDGE AND NOT A POSITION TO JUDGE SENTIMENT / POSITIONING BY?

Partly. Week to week they are about half mirrored: weekly change correlation -0.53, and RM is the other side of 82% of FM's weekly moves. Over 3 years their levels move independently (median rolling correlation -0.04). Neither FM, RM, nor FM with RM taken out predicts SPX 4 to 26 weeks ahead. So it is partly a hedge, and on its own not a usable positioning signal, which fits the B, D, E result above.

> ILL TRY AND GET THE BBG DATA IF BBG HAS IT. IVE JUST ASKED A FRIEND. IVE NO OBJECTION TO KEEP TE AS LIVE FEED NOTING THE ONLY CONCERN IS THE APRIL 2026 START DATE FOR DATA. I WONDER IF THE DATA IS CONSISTNET BETWEEN TE AND BBG... I THINK MENTION THE SOURCE AS ALWAYS AND NOTE WHERE/WHEN IT IS CHANGING.
>
> THE WTI AND WALCL LEGS DONT NEED CONSENSUS. SUGGEST RUN THE THE 2 LEG REPLAY FROM DEC 2002 NOW, LUST THE CANDIDATES DATES AND APPLY THE CPI LEG ONCE TEH BBG DATA ARRIVES

Thanks sir. TE stays live and the source is now named on the page per period. When the Bloomberg file comes I'll line it up against the 7 TE prints we have from Apr 2026 and tell you how far apart they are before using it.

2 leg replay done (WTI spot 4 week change at or above +10% and WALCL flat or shrinking), Fridays from 31 Jan 2003, the first Friday with a 4 week WALCL change. 133 candidate Fridays, 56 episodes, full list with WTI, WALCL, the CPI prints either side and SPX 1M/3M/6M attached. On its own it has no edge: SPX was down 3M later after 26.8% of episodes against 27.9% on all Fridays. The reason is that WALCL passes on most Fridays, so 2 leg C is close to "oil up 10% in a month" alone. A rough look at the actual CPI prints next to each episode suggests the edge, if any, comes from the CPI leg, which is what your Bloomberg data will test. The latest episode ran 24 Jul to 23 Oct 2026 (WTI up about 30% at its peak).

**PART 3: These are a few questions where I need your help**

**1. NFCI cut offs (your items 4 and 5a)**

> 29 Oct: "THE RARE EASY VERSUS EXTREME EASY VERSUIS NORMAL EASY CAN CONTINUE TO BE BASED ON PERCENTILE ... LETS LOOK AT A 4 WEEK OR 13 WEEK CHANGE GATE... AS AN AND or OR WITH OTHER CONDITIONS. COMBO E NFCI LEG LASO HAS TO BE LOOKED. AT IN THE SAME CONTEXT..." and "PROPOSE NEW"
>
> 16 Oct call: "But we never seem to be getting easy here."

Where it stands: the 41st was the full history rank since 1973 (today 45th; 3 years would say 59th). -0.3 is only about the 58th percentile of all weeks since 1973, that is why it looked RARE every week. Proposal, keeping full history:
- EASY: RARE at or below 15th (about -0.68 today), EXTREME at or below 5th. Level only; adding an easing gate made it worse.
- TIGHT: RARE at or above 85th OR a 4 week rise of at least 0.075; EXTREME at or above 95th OR a 4 week rise of at least 0.15. Tight side: SPX lower a month later in 79% of 28 episodes against 36%, in all three sub periods. The current 80th rule never flagged Covid.
- RARE would be on about 17% (easy) and 11% (tight) of weeks.
- E's leg becomes "NFCI not tight" (E: 40 to 36 fire weeks, same 6 episodes). A's NFCI leg uses the new tiers.

My question: OK to switch NFCI to this?

**2. D and G (your PS)**

> 29 Oct: "IS THERE A SUPERIOD VERSION OF THIS RULE PERHAPS BY CHANGING THREHSOLDS OR OTHERWISE THAT IS LOG8ICAL ECONOMICALLY/MARKETS WISE AND ALSO GETS US THE SENSITIVE SIGNALS OF THE PAST 10-20 YEARS AND IS SENSITIVE BUIT NOT TOO SENSNTIVE"

Where it stands (all cells attached):
- **D:** the rule you quoted (VXTS 1.10, CFTC 85th, VIX 18, all three) was down a month later after only 30% of fires. Proposal: 2 of 3 of VXTS at or above 1.18, CFTC at or above 95th, VIX at or below 15, plus SPX within 2% of its 52 week high. 27 episodes since 2009, SPX down a month later 56% against 32%, caught 12 of 15 named events. Warns of a soft month, not a crash.
- **G:** proposal VXTS below 1.05, HY widening at least 40bps over 13 weeks, VIX at or below 20, all three. 14 episodes, a dip of 5% or more within 3 months 62% of the time against 34%. Catches Jul 2007, Oct 2007 and Aug 2015, misses COVID. Flag only. It fired on 2 Nov.

My question: shall I put both in as flags now, or wait for Tom's view?

**3. Which CFTC report F reads (your F question)**

> 29 Oct: "why would april 2026 F not have fired at 95th percentile cftc?"

Where it stands: the reclaim week's last close was Thu 2 Apr (Good Friday). The code read the 31 Mar report, which was only published after that close. The report public at the close (24 Mar) reads 30th on the 3 year net/OI rank, so F would have fired.

My question: OK to make every combo read only the COT report that was public at that week's close? It moves F's April 2026 fire back in.

**4. B ranking (your B comment)**

> 29 Oct: "i dont want to invalidate the combo. i want it to still show a fire if it is active."
>
> 6 Aug sign off: any combo with fewer than 5 matured episodes ranks below every validated combo.

Where it stands: B shows the fire and its incident list, but when it fires together with a validated combo, the 6 Aug rule still puts the other one on top.

My question: keep that ranking, or let B lead when it fires?

**Attached**

1. Threshold evidence from my 25 Oct mail: July runs, A to G gate sweeps, RARE/EXTREME tests for all 12 variables, F and G sweeps, window audit.
2. 1e re-test of B, D, E on the restated series, both windows.
3. Combo G fire details (5f), at VXTS below 0.95, 1.0, 1.05 and 1.10.
4. This round: CFTC hedge check and the 57 threshold cells, NFCI proposal, D and G study with all cells, A+ test, CPI print table, 2 leg C replay, base rates and the EXTREME episodes for all 12 variables.

Thanks,
Divyanshu

---

### Note for Divyanshu (not part of the reply)

- **Fill:** `[DATE]` for the merge (twice). Nothing is committed yet; agree the date before sending.
- **Attach:**
  - `docs/ssi_validation/rohit_15oct_runic/6_threshold_evidence/` (threshold evidence he never got)
  - `docs/ssi_validation/rohit_15oct_runic/bde_cftc_retest.md` (1e results he never got)
  - `docs/ssi_validation/rohit_29oct_runic/cftc/README.md` + `grid_cells.csv`
  - `docs/ssi_validation/rohit_29oct_runic/combos_dg/g_fire_tables.md` (5f details) + `README.md`
  - `docs/ssi_validation/rohit_29oct_runic/nfci/README.md`
  - `docs/ssi_validation/rohit_29oct_runic/a_plus/README.md`
  - `docs/ssi_validation/rohit_29oct_runic/c_replay_and_bases/README.md` (CPI print table, 2-leg C replay, base rates, low-n EXTREME episodes)
- **Ahil:** message him about 3c today, since the mail promises it.
- **Not fixed, don't claim:** C's stored 2026-03-20 fire still shows in C's incident table (we told him on 25 Oct it was not valid). Fix before sending or before he looks at C's card. Non-macro phone issues (topbar, dashboard chart/SSI card, signals tickers, conviction labels, portfolio sheet) are only reported, not fixed; the mail says "being fixed".
- **Left out (other features):** in the same WhatsApp batch he asked about entering any asset on the conviction page for BQ / valuation tax / FS / FD / deep dive, and the AAII proxy / stockcharts.com check. Unrelated to this macro thread; answer separately. He also said "too many things are still suffering from lack of data, let's discuss on our next call": worth acknowledging when you set up the call.
- His 29 Oct mail says "ILL THINK MORE ABOUT COMBOS D AND G AND EMAIL TOM"; Q2 asks whether to wait for Tom.

# DRAFT v2 (casual voice), not sent. Inline reply to Rohit, "Macro Runic – open items as of 14 Oct" (15 Oct, msg 1a13e560e2803c7e)

Same facts as v1 (`docs/rohit_reply_15oct_open_items_draft_20261025.md`), with Rohit's questions quoted in full from his mail, rewritten in Divyanshu's own typing style. Typos are only in plain words; every number, date, ticker and rule is exact. Attachments are the same as in v1.

---

Hi sir,

going through your 15 Oct mail item by item ..... everything below is live on dev (8514) and will go to 8512 with the merge. I have split it in 3 parts, first what is fixed, then your questions answered inline, and last few points where i need your call.

**PART 1 : FIXED**

1. CFTC
- 1c : it was just the label, code was always using Leveraged Money only ..... COMPUTE now says Leveraged Money (Fast Money) net only.
- 1g : corrected the Sep 2009 line in our master doc also (TFF is from 13 Jun 2006), added the look-ahead note in methodology, and Runic stored history now starts 16 Jun 2006 with Sep 2009 to Jun 2010 included, no gaps.
- 1h : note now reads positions as of Tue 6 Oct, released Fri 9 Oct, next Fri 16 Oct. stale means a missed friday release now, no day count lag. Data status and signal status are seperate labels (CFTC DATA: CURRENT, CFTC FM: 19th pctile).
- 1f : deciles, cut values, last 85th/95th dates and the FM/RM chart since 2006 are attached.

2. Combo C
- 2a : card has your exact cancel wording now. while doing this i also made the WALCL leg pass when its shrinking, as per your 17 Sep rule.
- 2b : cancel monitor is hidden when C is inactive. Recently Resolved follows MR-053/069 ..... stays for 4 weeks or till the combo fires again, with the date and days since.
- 2c : the "If C cancels..." line and both static F/D lines are removed. F monitor shows EXPIRED, window ended 2 Oct, final SPX move +17.3%. Cancel probability is conditional now, P(CPI not hot given WTI below +5%) ..... why the number is withheld is in part 2.

3. Hit rates
- 3a : your validated rule is in code, anything below 8 episodes or not passing your 9 Oct rules shows as provisional, D's 56.5% also. Episodes are de-duplicated (part 2).
- 3b : base rate and edge are next to every combo hit rate, and the no-combo line in the brief is your wording.

4. 12 Variables
- units, as-of date and the actual history window on every row (NFCI, WALCL, CURVE, CAPE rank on full history and page says that now). Header shows Runic's own stamp.
- HY : 3.16% (316bps) with 3y percentile and SD. tier is now on bps OR SD as per the build spec, earlier it was'nt checking that.
- VIX 3y percentile added. VXTS shows prior value and date. GSR and WTI show the 4-week change in plain words. CFTC reads "-415,910 contracts (Lev Money net, E-mini equivalent), 19th pctile".
- CURVE : 4-week change in bps next to the level, and STEEPENING follows F2a (+15bps over 4 weeks) ..... on 23 Oct the change is 0bps so it reads NORMAL now.
- CAPE : its not PENDING, its EXTREME at 41.8x. the pulse was fading the tile, now only the border pulses.

5. Nightly brief
- 5a : flip wording fixed, any negative NFCI is easy, stress is +0.30 or more.
- 5b : leg counts, gates and distances are computed in code and passed in.
- 5c : VIX is called suppressed only at 13 or below. tier basis is printed under each tier (VXTS and WTI are absolute gates, percentile is only for context).
- 5d : analogs come only from our DB now ..... past fires of the same combo, upto five, with variable values, SPX 1M/3M/6M and a summary row. No table on a no-combo day. CFTC before Jun 2006 shows n/a.
- 5e : flip conditions are built in code. A is two-way, B is bullish, no "strengthen" for NEUTRAL, and F uses your reclaim rule.
- 5g : brief is in your five parts, all numbers from code, model only writes the posture line and a short comment, active items first. same layout on Overview and Brief tabs. PDF is coming to you daily since 16 Oct and will have the five part format from next nightly.

6. Threshold evidence : attached. these are july runs ..... A to G gate sweeps, RARE/EXTREME tests for all 12 variables, F and G sweeps and the window audit (re-ran it, 12 of 12 now). None of these meet your new validated bar so please read them as provisional.

7b. Daily export : from next weekday run the nightly email will also have that days runic_output JSON and the 12 Variables CSV, both dated. you already get that mail so no drive links needed (24 Aug).

**PART 2 : YOUR QUESTIONS, INLINE**

> 1a) Data break. On 24 Aug I showed the COT series jumps about 5x in one week (2 May 2023: open interest 453,159 to 2,304,633; FM net -95,014 to -457,123). That explains MR-063: in August the percentile went 93rd, then 67th, then NORMAL on an identical raw value. It probably also explains the moves since: 37.8th on 16 Sep, 19th today. Please confirm:
> - the Runic CFTC leg uses the same pull as the Sentiment page;
> - whether the series has now been restated in one unit (8 Oct item 1).

yes on both. same function, same raw value on both pages, and the series is restated in E-mini equivalents with no break at 2 May 2023. The August 93rd, 67th, NORMAL swing was mixed units in the stored rows ..... the 37.8th to 19th move after that is real positioning. 8512 is still on the old line untill the merge.

> 1b) The value has changed format. Today it reads -415,909.90; in August it was -302,372.00. Contract counts don't have decimals. What changed in the feed? On 24 Aug I matched the post-break prints to the S&P 500 Consolidated series. Is a converted or consolidated figure being used now?

converting to E-mini terms counts micro contracts as 0.1 each so fractions come. Its the S&P 500 Consolidated figure you matched on 24 Aug, now shown rounded.

> 1e) Re-test the CFTC thresholds on the restated series:
> - B: below 15th
> - D: at or above 95th
> - E: at or above 85th
> The Analysis Thread 1 grid search ran on the broken series, so 85, 95, 56.5% and 66.7% all need re-running. Use the pass/fail rules a) to e) from my 9 Oct email, set before you run.

done with your 9 Oct rules a to e, under both full history and rolling 3y ..... none of the three pass under either window. results attached. which window to use is my first question in part 3.

> 1g) Missing weeks. The file named 2006_2026 actually starts 15 Jun 2010 (834 rows), so it is also missing Sep 2009 to Jun 2010. But the v2 workbook's sample_diag shows raw_start 2006-06-13. Which file feeds the Sentiment page and which feeds Runic? Do both now start 13 Jun 2006?
> ...
> Then use one sample start date everywhere (8 Oct item 7):
> - With full-history ranking on net/open interest (9 Oct), the start can be close to Jun 2006 after a short warm-up. State the warm-up you use.
> - With any 156-week rolling window, the first valid date is 2 Jun 2009, not the 20-observation date (24 Aug, 23:17).

neither page reads that CSV, both rebuild FM and RM from the same CFTC files and both start 13 Jun 2006. the 834 row file starting 2010 was the prod copy. Warm-up is 52 weeks so first ranked week is 12 Jun 2007, and any 156-week window starts 2 Jun 2009 like you said on 24 Aug.

> 2b) The page contradicts itself today:
> - The card shows C INACTIVE, but the Combo Tracker still runs the cancel monitor.
> - The monitor shows "0 of 4 Fridays", but its one row has both legs PASS and status ACTIVE.
> - That row is dated 2026-10-14, which is a Wednesday. Cancel is checked on Fridays only.
> - Recently Resolved is empty.
> Please tell me:
> - Did C ever validly fire under the three-leg rule?
> - If not, hide the monitor.
> - If it fired and cancelled, give the cancel date and show it under Recently Resolved.
> - How "recently resolved" is defined (17 Sep 5i).

No. no fire on our stored data meets all three legs ..... the 20 Mar fire used a CPI print carried forward from an older release, and 4 Sep was already ruled out. so nothing to cancel, monitor is hidden.

> 2c) The cancel probability is 22.8% = 33% x 69%, still a simple product. I asked for a conditional probability (3f).

changed it to the conditional one. but there are only 7 clean CPI prints with WTI below +5% in our data so I am not showing a number off 7 points ..... it shows withheld with the reason, and its hidden anyway while C is inactive. It will fill once the CPI history from 2e is in.

> 2d) CPI basis. Today's September CPI (BLS, 14 Oct), with surprise in brackets: headline 0.6% m/m vs 0.6% consensus (0); headline 3.7% y/y vs 3.6% (+0.1); core 0.3% m/m vs 0.2% (+0.1); core 2.6% y/y vs 2.5% (+0.1).
> The page's "0.6 vs 0.6" is headline m/m. Please confirm that is what both fire and cancel use, and answer 17 Sep 3a-3d (headline or core, how "not hot" is coded, consensus source, Friday-release pairing).
> Also, on 16 Sep the monitor showed "actual 0.5 vs consensus 0.5" dated 14 Oct, before that release existed. Is the actual field being pre-filled with consensus?

yes, both use headline CPI m/m from BLS. Not hot means actual at or below consensus. A friday 8:30 ET release counts for that same friday since the check runs at NYMEX close, thats the rule you asked me to propose. and yes the actual was getting pre-filled from consensus by the calendar sync ..... fixed it at ingestion and removed the extra rows. one gap, we dont take PPI yet so the PPI step in your friday sequence cant block a friday right now.

> 2f) Still outstanding from 17 Sep item 4: the full three-leg replay from Dec 2002, with WTI, CPI and WALCL values on every fire date, and removal of the old 83% wherever it still appears.

83% is off the page. replay is blocked on CPI consensus history before Apr 2026, see part 3 point 4.

> 3a) ... On that basis:
> - D 56.5% and E 66.7% are provisional, and E's CFTC leg needs the re-run in 1e anyway.
> - B 74.8% (n=274): is 274 weeks or episodes? Please state the episode count.
> - F has four different figures on the page: "80% hit, +5.6% avg 6M" (tracker), "79.6% (6M)" (badge), "78% hit rate, +9.5% avg SPX 6m" (card text), "Avg return +5.6%" (card footer). Give one number, with n and the sample period.
> - A 83.3% / +6.7%: what is the source?

- B : 274 was weekly rows incl WATCH weeks. on real 3-of-3 fires B has 3 episodes (Jun 2012, May to Jul 2020, Sep 2020) which is below your 5 episode floor, so card lists the dates and shows no hit rate. with your low-n rule B now sits below the validated combos.
- Episodes : like you said on the call I tested gaps of 0, 4 and 13 weeks and went with 4 weeks ..... removes the week to week flicker but keeps seperate events apart. F re-fire inside its 26-week window is the same episode.
- F : one number now on your reclaim rule, 7 episodes, 85.7% at 6M, avg +11.2%, provisional. one thing to know ..... the April 2026 F would not have fired under your rule, CFTC was at the 95th percentile in the 3 Apr reclaim week.
- A : the 83.3% was a live count over weekly rows which scored everything as bullish, no study behind it. A is split now since "A works both ways" ..... BRAVE 18 episodes, 88.9% up at 6M vs 79.4% base rate, FEARFUL 24 episodes, SPX down at 6M only 45.8% vs 25.0% base, so a weak bearish signal. Both provisional.

> 3b) MR-033 quotes a 29.4% baseline for SPX being down 3 months later, over 1,893 Fridays. What period is that?

every friday from 5 Jan 1990 to around 10 Apr 2026, basically all fridays whose 3 month window had closed when the script ran on 16 Jul. SPX was lower 3 months later on 29.4%, avg move +2.41%. output carries both dates now.

> 3c) The JSON sent to the C++ model. What is written to the forward-return and hit-rate fields (e.g. spx_3m_forward_avg, spx_3m_hit_rate in the spec example) on a day with no active combo: null, base rate, or the last value?
> - If the last value carries over, the model keeps getting a forecast no combo supports. For example, the spec's sample JSON has C at -3.2% / 83%.
> - We've seen fields go stale before: cancel probability unchanged 3-5 Aug, F MTM +0% for 28 weeks.
> - Please check, and copy Ahil on how the C++ model uses these fields.

it was carrying C's stats. now the forward return and hit rate fields are null on a no-combo day, and a new spx_forward_source field says which combo and horizon they belong to. 8512 still sends the expired F's 78.8% till the merge. copying Ahil to confirm how the C++ model reads these.

> 4) - NFCI: -0.494 shows NORMAL, but it is beyond the page's own -0.3 easy gate, so it should be RARE. This is MR-016 from August, still live. Check the comparator on all negative-side gates.
> - WALCL: show "+0.10% MoM". There are three definitions of flat in use: the page uses MoM within +/-0.8%; my 17 Sep email used 4-week change within +/-0.8%; the v2 liquidity label uses +/-0.3%. Tell me which the code uses for C, for A, and for the liquidity label.
> - WTI: how is the CL=F futures roll handled in the 28-day change? Across a roll the change compares two different contracts. Options are FRED spot (DCOILWTICO) or a back-adjusted series.

- NFCI : confirmed, the tier only looks at percentile and never at the -0.3 level. all other negative side gates compare correctly. before switching see part 3 point 2.
- WALCL : all three use the 4-week change, not MoM. C : flat is within ±0.8%, shrinking also passes. A : leg counts at ±0.8% or beyond. v2 liquidity label : ±0.3%, your 17 Sep rule. row says 4-week change now.
- WTI : roll is not handled today ..... we use CL=F front month vs 28 days earlier, so across the late Sep roll it compared two contracts (on 6 Oct, -3.9% on CL=F vs +2.2% on spot). part 3 point 3.

> 5a) Combo A thresholds. The brief uses NFCI below -0.70, HY above 3.50% and WALCL above +0.50%. None of these match the page's own gates (NFCI -0.3 rare / -0.6 extreme, HY 400/500bps, WALCL +/-0.8%) or the build spec. Which does the detector actually use?

2 of 4 legs at RARE or above. the -0.70, 3.50% and +0.50% in the brief came from the model, the prompt never had the gates ..... fixed with 5b. I will move A's HY leg to the 4-week bps change from your 4 Jun cheat row (below -20bps or above +30bps). NFCI leg waits on part 3 point 2.

> 5b) Leg counts are wrong:
> - C is at 1 of 3, because WALCL +0.10% is flat.
> - G is at 1 of 3, because VIX 16.93 is below 20.
> The brief says zero for both. Please pass leg counts in pre-computed; the LLM should never count legs or infer direction.

C is 1 of 3 like you said. G is 2 of 3 though ..... HY widened about 46 to 55bps over 4 weeks which meets the 30bps leg, only VXTS fails (1.12 vs below 1.0).

> 5d) Analogs (Oct 1999, Jan 2020, Jul 2007). Are these from the DB or written by the model?
> - Oct 1999 gives no NFCI value, but NFCI goes back to 1973, so a value exists.
> - Oct 1999 CFTC "18th": TFF only starts in 2006. Where is this from?
> - Jul 2007 CFTC "24th" rests on about one year of data.
> - Jan 2020 puts the COVID crash in the 6-month return, but it happened inside the first 3 months.
> - Please check Oct 1999's 12-month -10.1%.
> - How is the closest analog chosen?
> - Every analog should show its date, the variable values, forward returns and the source.

model wrote them. our query only pulls past fires of the active combo, there was none on 14 Oct so it came back empty and model filled it in. numbers were off also (Oct 1999 12M was about +12%, not -10.1%). replaced as in part 1.

> 5e) Flip conditions:
> - "CFTC above 85th for 3 consecutive weeks": E has no 3-week rule. Where is this from?
> - Combo B is listed under bearish flips, but B is bullish.
> - "F re-fires if SPX is 3% above its 50WMA" is not F's rule. F needs a reclaim with a +3% weekly gain after a prior break.
> - "Posture would strengthen": NEUTRAL can't strengthen. Remove it.
> - "Bearish stress combos (A, B, G)": B is bullish, A works both ways.

from the model, E has no 3 week rule. all five came from the model writing freely ..... now its the code built list.

> 5f) Combo G. Keep VIX below 20; that's the "hidden" part by design. G's VXTS leg is below 1.0, while the variable's rare gate is below 0.95. The August audit noted the Experiments Report found zero historical G fires, so neither setting is tested. Please run 1.0 vs 0.95 and report the fire counts.

below 1.0 it fired on 3 fridays since 2007 (16 Mar 2007, 1 Aug 2014, 31 Jan 2020), below 0.95 never. 2007 and 2014 were followed by gains, 31 Jan 2020 was just before COVID (SPX -26% by 6 weeks). keeping 1.0, details attached.

> 7a) On 19 Sep you said you'd send a complete status by Monday 21 Sep. I haven't received it. I still need the item-by-item status for MR-001 to MR-080 (done on dev / done on prod / open) and the copy into v2_TODOs from row 156 (17 Sep, 6a and 6b).

the 78 items (MR-003 to MR-080) are copied into v2_TODOs from row 156, same layout as rows 90-91 with the MR number in column A ..... the item by item status I am sending as a seperate mail with the full list.

> 7c) Still open from 17 Sep item 8: are 8514 and 8512 the same build, and when does dev merge to prod?

not the same. 8512 is on the 20 Jul frontend and 20 Aug backend, 8514 has everything above. plan is your order ..... wire live, check, merge, then Parth deploys in one go. merge target : [DATE]. the merge itself takes the restated CFTC series to 8512.

**PART 3 : few questions where i need your help**

**1. CFTC percentile window (your items 1d and 1e)**

> 9 Oct (item 9) and 15 Oct (1d): net/OI "ranked against full history, subject to the drift check" (drift = rolling, stable = full history).
>
> 16 Oct call: "Are we taking 3 years for this...?" | 20 Oct WhatsApp: "raw fm score or of the ratio ?"
>
> 20 Oct mail: "Its ok if we have, say just 2 extreme incidents ... it at least gives us a flag"

where it stands ..... on raw vs ratio, today the live Runic leg ranks raw Lev Money net over a rolling 156 weeks, and i am moving it to net/OI as per your 9 Oct mail. I ran the drift check you asked for, FM net/OI came out borderline ..... its mean has dropped about 1 SD since 2022, so on full history it sat in the bottom decile 48% of the time in 2024 to 2026. neither window predicts forward SPX better, and the B, D and E re-test fails under both windows.

my question : rolling 3y on net/OI with the full history rank shown next to it, or full history like your 9 Oct suggestion? either way I will keep B, D and E as flags labelled not validated as per your 20 Oct mail.

**2. NFCI -0.3 gate (your items 4 and 5a)**

> 15 Oct (section 4): "-0.494 shows NORMAL ... so it should be RARE" | 4 Jun addendum: RARE "NFCI < -0.3", EXTREME "NFCI < -0.6"
>
> 16 Oct call: "why are we never getting easy here" | 20 Oct mail: feedback "on choice of thresholds for extreme and rate for all our macro variables"

where it stands ..... the code ranks NFCI on percentile only (41st, so NORMAL) and never checks the -0.3 level. I checked the data, NFCI was at or below -0.3 in 152 of the last 157 weeks. so with a -0.3 level gate NFCI will be RARE almost all the time, and since A needs 2 of 4 legs, A would need just one more leg to fire.

my question : keep -0.3 RARE and -0.6 EXTREME as level gates, or should i propose new NFCI cut offs as part of the threshold review you asked on 20 Oct?

**3. WTI source (your item 4)**

> 15 Oct (section 4): "how is the CL=F futures roll handled ... Options are FRED spot (DCOILWTICO) or a back-adjusted series."

where it stands ..... roll is not handled today, across the late Sep roll it compared two contracts (on 6 Oct CL=F gave -3.9% vs +2.2% on FRED spot).

my question : ok to switch to FRED spot DCOILWTICO (1 day lag, no roll), or you prefer a back-adjusted CL series?

**4. CPI consensus history (your items 2c, 2e and 2f)**

> 15 Oct (2e): CPI surprise history "plus the earlier source you choose"
>
> 11 Jun spec: "use Investing.com economic calendar as the free approximation" | 25 Jun: "(already used for ... CPI consensus data)"

where it stands ..... our live feed is actually Trading Economics, and Investing.com blocks our server. for history we have usable consensus only from Apr 2026 (plus 3 manual 2024 rows). this gap blocks three things ..... the Dec 2002 replay (2f), the +0.2pp test (2e) and the conditional cancel probability (only 7 clean prints today, 2c).

my questions : (a) ok to keep Trading Economics as the live feed? (b) do you have a Bloomberg or Investing.com export of headline CPI m/m consensus (release date, forecast, actual) back to Dec 2002?

**5. A+ (your item 5c)**

> 15 Oct (5c): "A+ still has no card; surface it or retire it." | 11 Jun spec: "A+ Early Warning HY widening + DBMF short equity (both neg z)"

where it stands ..... the two specs dont match. the 26 May build spec maps GSR (4 week change beyond ±8%) to A+, while the 11 Jun spec defines A+ on HY + DBMF and moves GSR to Combo C. there is no detector for either right now. GSR itself is EXTREME now (+9.04% on 19 Oct) and is flagged on the page with its distance to the next gate.

my question : build A+ or retire it? if build, which definition, 11 Jun (HY + DBMF) or the GSR based one?

Thanks,
Divyanshu

---

### Note for Divyanshu (not part of the reply)

- Same notes as v1 apply: fill **[DATE]** in 7c, refresh the held MR mail counts before sending 7a, the 11 Sep CPI consensus revert is not fixed, and the 21 Oct HY / 19 Oct threads and the Parth answer are still separate.
- Typos added on purpose: "seperate", "untill", "was'nt", "upto", "incl", lowercase sentence starts, missing apostrophes ("its", "dont", "cant", "thats", "days"). Numbers, dates, combo letters and rule thresholds are untouched, so nothing factual reads wrong.

Subject: Re: EMAIL FOR DIVYANSHU - AHIL FOR INFO ONLY ... Macro Runic – decisions, open questions, checks | Reply to msg 1a22b11a1de7abb3 (Rohit, Mon 30 Nov 2026 11:37 IST) | Attach: docs/ssi_validation/rohit_30nov_runic/pdf/MindWealth_Macro_Runic_30Nov_results.pdf, docs/ssi_validation/rohit_30nov_runic/checks/cape_multpl_vs_shiller.xlsx

---

Hi sir,

All the results are in one PDF as you asked (attached), plus the CAPE Excel. Everything adopted is live on 8514, and section 10 of the PDF lists each item. I've no disagreement with any decided item, so all 10 are implemented as written. There are 4 places where the test rules hit something they don't cover, and those are in Part 3.

**PART 1: DONE AND LIVE ON 8514**

**Decided items**
1. NFCI: file 09 tiers are live, including A's NFCI vote and E's "NFCI not tight" leg.
2. CFTC: Fast Money net/OI, and the 3 year rank decides. The card shows net, open interest, net/OI % and the 3 year rank with the full history rank beside it.
3. WTI: FRED spot, live from the 4 Nov nightly.
4. D: two provisional cards, Recommended D and D-confirmed, with your 16 Nov wording. Numbers now: D 27 episodes, 56% down at 1M vs 32% base; D-confirmed 11 episodes, 64% vs 32%.
5. G: G1 and G2 are checked daily and both show if both fire. The lifecycle, Combo Tracker card, chip, history table and Recently Resolved are built as in your G section.
6. F: now uses only the COT report public at that week's close. 159 stored readings were rebuilt and past fires re-derived. F gains the 3 Apr 2026 episode and loses none: 8 of 9 (89%) vs 79% base.
7. B leads when it fires.
8. A+ stays an early-warning card only.
9. and 10. Every card shows episodes, hit rate and the base for its own horizon and sample, with the p-value (PDF section 7).

**Checks**
- Labels now read HIGH/LOW (INVERTED/STEEP for VXTS) on the page, alerts and nightly report.
- CAPE was already ranked on full history. Only the alert label said 3yr, and that is now corrected.

**From your WhatsApp (30 Nov)**
- VIX and VXTS show the last close and intraday side by side, each with its time, and the more extreme one is highlighted.
- The intraday flash banner on the macro page is built with your levels (VIX > 25 or VXTS < 0.95). I didn't find better levels.

**Outstanding**
- 1: the D lists are in PDF section 6, with "was Recommended D active that day" for each D-confirmed episode.
- 3: the CAPE Excel is attached.
- 5: the chatbot history lookup (weekly low, intraday next to close) is live on 8514.
- 8: PPI is now ingested (final demand, actual only), so the PPI step in the Friday C sequence runs.

**PART 2: YOUR QUESTIONS, INLINE**

> TESTS 1. ... Rule: if G1's or G2's "fell 5% before rising 5%" rate beats the base by 10 points or more, keep it as a warning. If not, keep the card but label it "context only, no edge shown". ... Rule: if re-fired episodes beat one-off episodes on that measure by 10 points or more, show an "escalated" badge on a re-fire. If not, no badge.

G1: 4 of 10 episodes (40%) vs 36.6% base, p 0.53, so it is labelled "context only, no edge shown", in grey and with no site banner. G2: 7 of 13 (54%) vs 36.6% base, p 0.16, so it stays a warning, provisional. Escalated badge: G1 yes (re-fired beat one-off by 58 pts), G2 no (5.6 pts). Full episode tables are in PDF section 2.

> 2. G card states. ... Rule: build the states as written. Only if another combination (3/5/7%, 2/3/6 months) raises the CONFIRMED share by 10 points or more, with at least 8 episodes, use that instead and tell me which.

Built as written: 5%, 3 months, 4 weeks. G1 had 8 cards with 3 confirmed (38%), and G2 had 11 cards with 5 confirmed (50%). Your two episode bars give different answers for G2, so that is question 1 in Part 3.

> 3. G2's 2 Nov fire. My understanding: it didn't show because G2 was only a proposal then ... and the live rule was the old G (VXTS < 1.00; VXTS was 1.046 that day). ... Please confirm, and put G1 and G2 live by [DATE], with the 2 Nov fire shown in G2's history.

Confirmed, with one correction. On official closes VIX was 21.15 on 2 Nov, above the 20 gate, so G2 didn't fire on the close that day. The G2 episode in the history is 16 Oct to 9 Nov (re-fired 9 Nov). G1 and G2 are live. G2 is CONFIRMED since 19 Nov, when SPX closed 5% below the trigger close. It stays lit until 9 Feb 2027.

> 4. CFTC in B. Current B is VIX ≥ 28 and ≥ 80th percentile, HY ≥ 400bps or ≥ 80th percentile, and CFTC ≤ 15th. Test B without the CFTC leg ...

On your definition, B without CFTC has 11 episodes and beats the base by only 6.4 pts at 3M, so B is kept as is. The live B is defined differently from what you wrote, though, and on the live version the result flips. That is question 2 in Part 3.

> 5. CFTC in E. ... Rule: if adding the CFTC leg lowers E's average 12M SPX return by 5 points or more in both 2007–16 and 2017–26, keep it as a gate. If not, keep it as a flag only.

Flag only. In 2017 to 26 the CFTC leg lowers the 12M average by 13.1 pts, but in 2007 to 16 E never fires with or without CFTC because CAPE was never 32 or more. So the rule can't be met in both periods. E is lit now with the "crowded fast money" flag beside it.

> 6. VXTS card gates. ... Rule: adopt a new level only if it has at least 8 episodes and beats the base by 10 points or more on one of those measures. ... If nothing passes: keep 0.95 / 0.85 on the inverted side. On the steep side, keep 1.10 / 1.20 for colour only, labelled "context, no edge".

Nothing new passes. Only 0.85 clears the bar, on "SPX down at 1M" (8 episodes, 50% vs 35%), and 0.85 is already a gate. Kept 0.95 / 0.85, and the 0.85 card says "short-term pain, no 3M rebound edge". Steep side is kept at 1.10 / 1.20 for colour only, labelled "context, no edge".

> 3. Alert email: on a fire, re-fire, state change and expiry only. Added to relevant reports eg NIGHTLY MACRO. I think also both claude and new signals reports and outstanding signals reports and portfolio management report should carry the states of various on watch, live signals and till when they are going to be active. Let me knwo if you disagree else implement appropriately ...

Agree, and it's built. The G alert email and the nightly report line are live. The four signal reports get one "macro watch" block: what is on watch, what is live and till when. It's built and tested, and it goes into those four emails next.

> 5. Chatbot: must be able to PRACTIVELY ADVISE via pop up AND REACTIVELY answer: ...

Both are live. The chatbot answers whether G1/G2 is live, since when, in what state, what SPX has done since the trigger, and how past episodes went. The AI Analyst shows a pop-up advisory on a G event. There hasn't been a G event since it went live, so the pop-up hasn't fired yet.

> 6. runic_output JSON: add fields: state; variant (G1/G2); first and last trigger dates; SPX at trigger; SPX versus trigger (%); re-fire count; expiry date. Please confirm with Ahil how the C++ model uses these.

All these fields are in the JSON. I haven't agreed the C++ side with Ahil yet. I'll do it this week and copy you.

> Intraday scan: when VIX > 25 or VXTS < 0.95, scan intraday and flash it. Flash means a banner on the macro page and an alert email. If you think other levels are better, propose them with your reasoning; otherwise build with these.

Built with your levels. The banner is live, and the 15-minute scan that sends the email is being switched on next.

> MY UNDERSTANDING OF THE GATES – please confirm or correct, and state what is live now or will be within 24 hours

All confirmed and live except one: B's VIX and HY legs, which is question 2 in Part 3. The full table is in PDF section 10.

> - Two checks on that reading: At the 95th percentile it should read EXTREME, not RARE. Is it 94.x rounded? On 27 Oct the reading was −399,879 at the 20th percentile. Please confirm the jump to the 95th is real positioning, not a data or unit issue.

Yes, it was 94.87 rounded, so RARE was right. The next report ranked 95.51, which is EXTREME. The card now shows one decimal. The jump is real positioning: net short shrank 44% in three weeks while open interest rose 7.6%, and a unit change would move both together. The 27 Oct row used a report that wasn't public until 30 Oct, and that's what decision 6 fixes (PDF section 9A).

> - As I asked on WhatsApp (26 Nov), please send for the distribution CAPE is ranked on: the period it covers, its mean and standard deviation, and the CAPE value at the 50th and 2nd percentiles.

Jan 1881 to 23 Nov 2026, 1,752 monthly points. Mean 17.83, standard deviation 7.67, 50th percentile 16.63, 2nd percentile 6.36. Current CAPE is 38.21, which is the 97.7th percentile on full history.

> 4. Report timing: after moving the run to 4:30 PM ET, what time (IST) should I expect the nightly macro report, and why does the Claude report arrive about 9 hours later? Is the new timing reliable?

Expect the macro report at about 03:00 IST. The Claude report is the last step of a separate chain that starts at 03:30 IST: it sends the signal emails first, then calls Claude. That usually lands around 07:30 to 08:30 IST, so the gap is now about 5 hours. The macro timing is reliable. The Claude chain varies by a few hours (PDF section 9E).

> 6. Ahil: please confirm you've agreed with him how the C++ model reads the forward-return and hit-rate fields (6 Nov, 3c).

Not yet. I'll do it together with the new G fields this week.

> 7. Mobile view: confirm you've checked every page at phone width (my 26 Nov request), and send the issues found so I can brief Parth.

Not every page yet. The new macro cards were checked at phone width. I'll send the full page by page list of issues for Parth by [MOBILE DATE].

**PART 3: These are a few questions where I need your help**

**1. The episode bar for test 2 (and tests 4 and 6)**
> 7 Nov, WhatsApp: "i dont ant to fail if its <8. even 3 ill take it and would like to see analog output and flag it."
>
> 30 Nov, your email, test 2: "Only if another combination (3/5/7%, 2/3/6 months) raises the CONFIRMED share by 10 points or more, with at least 8 episodes, use that instead and tell me which."

Where it stands: for G2, 3% / 3 months passes your 30 Nov bar (64% confirmed, vs 50% on the default). With 3 episodes as the bar, 7% / 6 months passes (83%). They point to different settings, so I kept the default 5% / 3 months / 4 weeks for both.

My question: should the bar be 8 episodes, as in the 30 Nov email, or 3 with a low-n flag, as on 7 Nov? That decides the G2 setting, and the same bar applies to tests 4 and 6.

**2. Which B is the real B**
> 30 Nov, your email, test 4: "Current B is VIX ≥ 28 and ≥ 80th percentile, HY ≥ 400bps or ≥ 80th percentile, and CFTC ≤ 15th."

Where it stands: the live B is VIX ≥ 25 and HY ≥ 400 bps (both needed), and CFTC ≤ 15th. On your definition, dropping CFTC fails (11 episodes, +6.4 pts), so B is kept as is. On the live definition it passes (8 episodes, +12.1 pts).

My question: should B be your definition, or the live one? If the live one, I'll drop CFTC from B and show it as a side flag.

**3. One day lag on the HY spread**
> 30 Nov, your email, test 1: "if G1's or G2's "fell 5% before rising 5%" rate beats the base by 10 points or more, keep it as a warning. If not, keep the card but label it "context only, no edge shown"."

Where it stands: FRED publishes the HY spread for a day on the next morning. The tests use same-day values, like the engine. Using the value we'd actually have that evening, G1 has 12 episodes and 6 hits (50%, +13.4 pts), and it would be a warning, not "context only". G2 doesn't change.

My question: OK to keep same-day HY, so G1 stays "context only"? Or should I switch everything to the lagged value?

**4. PPI consensus**
> 30 Nov, your email, outstanding 8: "PPI: it isn't ingested yet, so the PPI step in the Friday C sequence can't run. Please add it, or tell me if there's a reason not to."

Where it stands: PPI actuals are in now, but we have no consensus source, so the step can only use the sign of the month-on-month change, not the surprise.

My question: OK to run on actual only for now? Or do you have a consensus source you'd like me to use?

Thanks,
Divyanshu

---

### Note for Divyanshu (not part of the reply)

- **Placeholder to fill:** `[MOBILE DATE]` (when the full phone-width list for Parth will be ready).
- **Attachments:** the PDF (21 pages) and `cape_multpl_vs_shiller.xlsx`, both under `docs/ssi_validation/rohit_30nov_runic/`. The Excel gap columns now hold values (they showed blank before because they were formulas).
- **Left out on your instruction:** his outstanding item 2 ("When will 8514 changes go to 8512?") is not answered, and nothing mentions 8512 or production. His "go through all my messages from the last 2 months" ask is also not answered here, because that list was PDF section 9H, now removed. He may chase either one.
- **Promises in this mail:** Ahil this week (C++ fields), the mobile list by `[MOBILE DATE]`, the watch block going into the four signal emails "next", and the intraday scan "being switched on next". Both of those still need your go. The nightly macro email and G alerts are on again (cron restored 7 Dec), so the mail calls them live.
- **Left out on purpose:** internal test edits, the TSLA fast test fix, the restore of the live `send_email.py` and its dry-run copy.
- **Side remarks in his mail:** "Markets are on the move" and "since we are mostly using Ai now, I think for the tests?" are context, not questions, so they aren't answered.
- The PDF's "Today" line is the 4 Dec close. If the next nightly changes G2's state or the E/CFTC tier before you send, rebuild it: `.venv/bin/python docs/ssi_validation/rohit_30nov_runic/pdf/build_pdf.py`.

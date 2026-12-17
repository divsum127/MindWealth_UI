# DRAFT — not sent. Reply to Rohit on MR-001 to MR-080 status (macro_tasks 7a.1)

**To:** Rohit Malhotra  **Cc:** (none)  **Attach:** `docs/macro_runic_mr001_mr080_status_20261024.md` (or paste the table)
**Subject:** Re: Macro Runic page (8514, 16 Sep) – open items: MR-001 to MR-080 status

Hi sir,

Sorry the status I promised for 21 Sep never reached you. It is attached now: all 80 items from your Macro_Runic_Audit_Log_v2, each marked done on dev and prod, done on dev only, open, needs your decision, or withdrawn, with the commit, file or live value behind it.

Counts: 5 done on dev and prod, 33 done on dev only, 35 open, 4 waiting on you, 3 withdrawn or superseded. Prod is still on the 20 Aug backend and the 20 Jul frontend, so almost everything fixed since then is dev only until the merge (7c), and a done on prod label only means the fix commit is on the prod branch.

What I need from you, four items:
- MR-006, CFTC percentile window: we recommend rolling 3y, with the full-history rank shown beside it. OK, or full history?
- MR-016, NFCI: at -0.3, NFCI was RARE in 152 of the last 157 weeks. Keep -0.3 RARE and -0.6 EXTREME, or take new cut-offs from the threshold study you asked for on 20 Oct?
- MR-027, fed_cycle: we propose two fields, rate direction and balance sheet, with PAUSING split dovish/hawkish/neutral by the 2y yield at +/-15bp as in your 4 Jun mail. OK?
- MR-044, VIX ladder: we will build the U-shaped ladder as you said on 6 Aug. Two points for you: may sizing scale back above 1.00x under Axiom 2, and which VXTS convention should it use?

The rest of what was on my list is already answered in your mails, so I am going ahead on those: B above C and the low-n rule (6 Aug, done on dev), F invalidated only on a failed 50WMA reclaim (28 May), and the 5-regime demo run unsigned (6 Aug). The sizing items (MR-024, MR-043, MR-046) I will answer in my reply to your 21 Oct mail, with Ahil on points 4 and 6.

Not checkable from our code: whether the C++ model reads the VIX bypass flag (MR-001; our side is fixed on dev and prod, so I have counted it open until Ahil confirms), and the Ahil-side items MR-077 and the D1 wiring in MR-032. The text of MR-016 in your file is just "Hi.", so I worked from its blocker note.

On your 78: that is 80 minus MR-001 and MR-002, which are already in v2_TODOs rows 90 and 91. I will copy the other 78 there from row 156, laid out like rows 90 and 91, so the sheet matches this list.

Thanks,
Divyanshu

### Note for Divyanshu (not part of the reply)
- Rohit said on the 16 Oct call that he does not read the todo sheet, so the layout question for v2_TODOs (7a.2) is unlikely to be answered from there; this mail is the only place it reaches him.
- The sheet row 7a.1 stays Inprogress until you send this. Counts are as of 25 Oct after the build round (MR-052, 053, 062, 069 moved to done on dev).
- MR-006 and MR-016 are the same questions as macro_tasks 1d and 4.3; if you reply on the 15 Oct items separately, ask them in one place only.
- His 15 Oct mail also carried other asks (CPI, CFTC window, A+ and so on); none are answered here on purpose, they sit in the other pending macro_tasks rows (7 left after the 25 Oct refer pass).

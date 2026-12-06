# Draft reply to Rohit sir — 3 Sep WhatsApp (SSI accuracy + Ahil's SSI API)

**His message (08:54, 2026-09-03):**
> i think the answer is yes but have you given ahil the correct ssi api and are
> you 100 percent sure our ssi is now accurate. can you demonstrate to me it is
> accurate post the changes we discussed a month or so ago?
> i need ahil to run some short sbi tests potentially as a function of ssi so checking

---

## Short version (WhatsApp)

Yes on both, with three things flagged.

Ahil has not actually been sent the API yet, sending it right after this with the key. He must use dev on 8507, not prod. Prod ssi.db only has 49 rows from 30 June and is still on the older inputs so it would give him a short and wrong series. I am also attaching the full daily CSV, 2935 rows from Jan 2015 to today, so he can start immediately.

On accuracy, I rebuilt the entire history today so every row is now scored by the same engine. Before this it was a mix, most rows were written on 21 July and predated five later fixes. The rebuild deleted 465 rows that should never have been in there, 444 were not even market sessions and 420 of those were Saturdays carrying real SSI values. Also fixed since we spoke: CNN crypto contamination removed, breadth backfilled to 2014, CFTC 2023 unit break restated, and margin debt turned out to be mortgage debt service from FRED so it is quarantined. Today's number barely moved, 0.0793 to 0.0816, but the history underneath moved a lot. 237 tests pass.

Three things I would rather flag than have Ahil find:

1. There is a 23 business day gap, 8 June to 9 July 2020. Put/Call has no data Oct 2019 to Jul 2020 because CBOE stopped publishing that file and CNN's replacement only starts July 2020. Put/Call is 20 percent of Layer 1 so the engine refuses to score those dates instead of inventing them. Through the rest of COVID Layer 1 ran at exactly its 3 of 4 minimum. If Ahil's test leans on COVID that is the soft spot. Closing it needs a paid Equibles feed, tell me if you want it.

2. Today's live number is effectively two layers. NAAIM is 36 days stale since the free feed went behind a login, and CFTC is 9 days stale so the COT components drop out. History is unaffected, this is only the live reading.

3. The series is validated but the thresholds are not signed off, nothing in the signoff doc has ever been approved. So Ahil should use ssi_level and the 5 year percentile freely and treat the Layer 2 confirmed status as provisional. If he needs a long or short gate he should say which cutoff he used rather than assume ours is final.

On "100 percent sure" I would not put it that way. The series is single vintage and verified end to end, and I have named the one gap and the one live staleness issue rather than leave them for him to hit.

Separately, our own SBI short test has been returning zero since 11 August and I found why today, it was replaying a cached failed result and never actually scanning. Fixed, it is running properly now and I should have real numbers this afternoon.

---

## Long version (mail, if he wants the detail)

Attach `README.md` and `ssi_daily_2015_2026.csv` from this folder. The README
carries the column dictionary, the API details, the full fix list with before
and after numbers, and the same three caveats written out properly.

---

## Before sending

- [ ] Send Ahil the endpoint and the `X-API-Key` **separately from this folder** —
      the key is deliberately not written down here.
- [ ] Confirm Ahil is pointed at dev `:8507`, not prod `:8506`.
- [ ] If Test 15 has finished by then, add the real SBI number.

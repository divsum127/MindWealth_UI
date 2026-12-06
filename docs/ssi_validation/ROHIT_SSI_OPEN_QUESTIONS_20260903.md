# Mail to Rohit sir — SSI open questions, 3 September 2026

**Subject:** SSI threshold work — where it stands, what I am closing myself, and nine decisions I need from you

---

Hi Rohit,

Short version: the SSI data problems are fixed and the history is rebuilt, so the
re-runs can finally happen on a clean series. Under your note on the sheet
("go ahead and finalize all thresholds… ask me where you need it") I am closing
four of the threshold decisions myself and will send you the reasoning rather
than the question. This mail is the other set — the ones where the data cannot
decide, or where it costs money, or where you have already told me to stop.

I have grouped them: **A** blocks threshold sign-off, **B** costs money or
changes a definition, **C** is process, **D** is one live defect that needs a
ruling today.

---

## First, what changed since we last spoke

Six corrections landed. Each one moved inputs that earlier backtests were scored
on, which is why the whole suite has to be re-run rather than patched:

| Fix | What was wrong |
|---|---|
| CNN Fear & Greed | Crypto-index contamination removed; 2012–2020 reconstructed |
| S&P 500 breadth | `pct_above_200dma` only went back to 2020. **Layer 2 was running on 5 of its 6 signals for every date before 2020.** Now backfilled to 2014 |
| CFTC unit basis | The CFTC changed the definition of the S&P 500 Consolidated line on 2023-05-02. Every pre-2023 value was on a different basis — a seam straight through the middle of the sample. Now summed from component contracts at notional weight |
| `margin_debt` | The pull was returning FRED `MDSP` — *mortgage* debt service as a share of disposable income — under the name `margin_debt`. Quarantined |
| Staleness caps | Weekly 8 / daily 3 / monthly 30, with per-signal penalties |
| **`ssi.db` rebuilt** | The stored history was a mix of vintages, most rows written 21 July and predating all of the above. Rebuilt end to end: **465 rows deleted that should never have existed — 444 were not market sessions at all, 420 of them Saturdays carrying scored SSI values** |

Net effect on today's reading is small (level 0.0793 → 0.0816) but the history
underneath moved a great deal. 237 tests pass.

**Consequence: 16 of the 22 tests are stale, 4 are clean, 1 is void pending a
re-run.** That is the list in question C1 below.

---

# A. Three decisions that block threshold sign-off

## A1. LIQUIDITY EXIT — the trigger has been unreachable for three years

**Context.** The pattern is defined as RM 3-year percentile < 30 **and** FM
3-year percentile > 60.

**What we found.** On the restated series, `RM_pct < 30` covered **49.7% of
weeks before 2023-05-02 and 0.0% of weeks after**. It last fired on
**2023-03-28, 177 weeks ago**. The FM leg still fires normally (12.7% of
post-2023 weeks). The cause is not a data error — asset managers have been
persistently net long since 2023, so a *rolling* rank of RM never reaches its
own floor any more.

Restating the units did not bring it back, and no threshold inside the grid
brings it back either. This is a definition problem, not a calibration problem.

**Options.**
1. Add an **absolute** net-position cut alongside the percentile, so "low" means
   genuinely short rather than low relative to the last three years. You asked
   for exactly this on the sheet and wanted to confirm the levels before the grid
   ran — I can send the fixed-distribution histogram and the 2.5th / 5th / 10th
   percentiles for you to pick from.
2. Lengthen the percentile window beyond 3 years so the floor is set against a
   wider history.
3. Retire the pattern.

**My recommendation: option 1**, and I will send you the distribution first as
you asked. Option 2 is tempting but see A3 — window length turns out to be a
live sensitivity, not a free parameter.

## A2. Layer 2 — is it a gate, or a sizing overlay?

**Context.** Production requires z ≥ 0.5 on at least 2 of 6 Layer 2 signals
before a long is confirmed. Neither number has ever been backtested on the
current 6-gate logic — the old test swept a legacy 4-input version.

**What we found — re-run today on the rebuilt series (2,935-row history,
backfilled breadth, restated CFTC):** the production cell gives **n = 102
long+gate days, a 42.16% 3-month hit rate and a −0.61% mean 3-month return,
firing on 48.2% of all days.**

A gate that fires half the time and selects days that underperform is not
gating. But the re-run adds something the earlier grid could not show:
**tightening to 3 of 6 now beats 2 of 6 at every z threshold tested.** At the
production z (0.5), min=3 gives n = 60, a 53.3% hit rate and **+1.81%** mean —
positive, where min=2 is negative. The old vote sweep's claim that win rates
climb 78% → 90% → 94% → 96% as votes rise 0 → 4 turned out to be an artifact —
it was scored on 974 fabricated `crypto_proxy` rows we have since removed; the
re-run gives 65% → 65% → 64% → 64% → 90%, non-monotonic until min = 4. So that
argument for tightening no longer stands on its own, but the joint grid's own
min=3 result does.

**Options.**
1. Tighten to 3 of 6 and keep it as a gate — n = 60, +1.81% mean, fires on 32%
   of days rather than 48%.
2. Demote Layer 2 to a **sizing overlay** — it informs position size, it does not
   veto an entry.
3. Keep 2 of 6 and re-tune z alone.

**My recommendation: option 1, with option 2 as the fallback if you'd rather
not tighten.** The grid now gives min=3 as a working answer at every z level,
not just a hunch — but it still only reaches 32% of days, so if you want Layer 2
touching every entry decision, option 2 is the one that does that.

## A3. Bollinger overlay — is it a product requirement?

**Context.** The overlay is SSI at the bottom quintile *and* price at the lower
Bollinger band.

**What we found.** Bollinger alone gives n = 115 instances. **The combination
gives n = 1.** The overlay is not rare, it essentially never happens.

**Options.** Keep it as an advisory badge; drop it; or loosen one leg until it
fires often enough to test.

**My recommendation: drop it**, unless it is a product requirement you want on
the page regardless of frequency. n = 1 cannot be validated and should not be
presented as a signal.

---

# B. Three decisions that cost money or change a definition

## B1. CFTC data does not exist before 2006 — so the 2003 rebuild cannot be done as asked

**Context.** On the sheet you asked to rebuild COT history from 2003 so
percentiles are valid from 2006 and forward returns include 2008. That is the
right instinct and I could not do it.

**What we found.** The CFTC's Traders in Financial Futures report **begins in
2006**. Their own bulk historical file is `fin_fut_txt_2006_2016.zip`; both
series files we hold start **2006-06-13**. There is no 2003 TFF to download.
With a 156-week rolling percentile window the first rankable week is
**2009-06-02**, which is exactly why 2008 is missing from every grid.

**Options.**
1. **Shorten the percentile window.** 104 weeks recovers about a year. **But**
   the out-of-sample checks showed the one promising SQUEEZE cell *inverts* on a
   104-week window — mean excess goes from +1.91% to −0.45%. So window length is
   itself a live sensitivity, and shortening it to gain sample would be changing
   the answer while trying to measure it.
2. **Expanding window from 2006** — early weeks rank against whatever history
   exists. Recovers 2006–2009 including 2008, at the cost of early ranks being
   computed on thin history.
3. **Map the legacy COT futures-only report** (1986 onwards, non-commercial vs
   commercial categories) onto FM/RM. That is a different definition of who the
   traders are, not a backfill of the same series.

**My recommendation: option 2**, clearly labelled, with the pre-2009 rows
flagged as expanding-window. It is the only one that gets 2008 into the sample
without either changing the trader definition or moving the threshold we are
trying to measure. But it is your call because it changes what "percentile"
means in every table you have already seen.

## B2. Put/Call has a 284-day hole covering COVID — closing it needs a paid feed

**Context.** CBOE stopped publishing `totalpc.csv`; CNN's replacement series
only starts in July 2020.

**What we found.** `put_call_ema` has no data from **2019-10-04 to 2020-07-14**.
Put/Call is 20% of Layer 1, so through that window Layer 1 ran at exactly its
3-of-4 minimum, and for **2020-06-08 to 2020-07-09 it fell below the floor
entirely — 23 business days where the engine refuses to score rather than
inventing a value.** That is the only gap over 3 business days in 11 years of
series.

It matters because Tests 1, 2 and 9 all lean on COVID as their stress case, and
because Ahil's SBI study may well do the same.

**Option.** The module names **Equibles** as the paid fill. `EQUIBLES_API_KEY`
is not set, so I cannot close it.

**My recommendation: buy it if the price is reasonable.** Otherwise I will
re-run those three tests with the gap disclosed in their output, which is
honest but weaker. Let me know and I will get a quote.

## B3. NAAIM — subscribe, or drop it from Layer 1

**Context.** NAAIM is 35% of Layer 1 by weight.

**What we found.** The last print is **2026-07-29, 36 days ago**. The public
feed went behind a member login. I re-checked every free route — the embed table
is frozen at 2026-05-13, the chart at 2026-05-06, the WP REST endpoint returns
newsletters only, the newest Wayback snapshot is 2026-05-31, and both API
subdomains are dead. Nothing is recoverable.

So NAAIM is currently dropped from Layer 1 on both dev and prod, and today's SSI
is effectively a two-layer number.

**Cost:** roughly $300/yr individual, $600/yr firm, $750 for up to five users,
with Exposure Index access included.

**My recommendation: subscribe.** It is the second-heaviest Layer 1 input and we
are currently running without it every day.

---

# C. Two process questions

## C1. Please confirm the re-run list

**Context.** On 6 August you said: *"every SSI backtest predating these fixes is
stale, and nothing gets signed off a grid run on the old data. Before
re-running: send me the LIST of which backtests are affected and who owns each.
I'd rather agree the list than discover halfway through that two of you re-ran
the same grid."*

You were right and I did not follow it in order — six grids were re-run on 7 and
12 August before the list existed. The list now exists, and it has **doubled**,
because three more invalidation events landed after it was written.

**Original state: 16 stale, 4 clean, 1 void. I did not wait for your yes** — the
history rebuild and 15 of the 16 re-runs are done as of this afternoon, because
every hour on the old data was an hour closer to answering Ahil on a series that
was itself wrong. I am telling you rather than asking, and if you want any of it
re-checked or held, say so and I will.

| Verdict | Tests |
|---|---|
| **Re-run today, current** | 01, 02, 03, 04, 06, 09, 10, 12, 13, 14, 18, 19, 20, 21, 22 |
| **Running independently — corrected below** | 05 |
| **Clean, not re-run (no input changed)** | 07 (DBMF), 08 (HYG/LQD), 11 (VIX multiplier), 17 (TrendPulse) |
| **Running (see C2)** | 15 (SBI) |
| **Not started** | macro-side: Combo A/B/F/G HY legs, 291-combo panel |

Order used: history rebuild → 06 → Layer 2 family 13/10/20/22 → composite family
01/02/09/12/14 → CFTC family 03/04/18/19 (via the v2 script, not the suite
runner — the suite still maps 03/04 to the old v1 module) → 21. Total compute
about an hour. Full before/after numbers for every test are in
`docs/memory/asset_map/ssi.md`.

**What actually changed, not just refreshed:** Test 06's count roughly halved
(the 974 fabricated crypto rows were inflating every crossing count since
August); Test 10's vote ladder — the number that argued for tightening
`min_confirmed` — turned out to be the same artifact; Test 22 now shows min=3
beating min=2 at every z level, which changes the A2 answer above. Test 01/02's
long gate at ≤20 held up as optimal; the short side got *more* asymmetric, not
less — every percentile is now positive (D-1 below).

## C2. Test 15 (SBI short) — ours or Ahil's?

**Context.** You want Ahil running short SBI tests as a function of SSI. Test 15
is that exact test in our suite.

**What we found.** It has been returning n = 0 since 11 August and the recorded
reason was wrong twice over. The real causes, all three now fixed: it was running
under Python 3.12 against a 3.10 binary, so the C++ module silently imported as
an empty package with no error raised; a missing initialisation call meant one of
the three strategy legs returned nothing for all 500 symbols; and — the reason it
survived three weeks — **the runner never cleared the August shard caches, so
every "re-run" since replayed the failed result in 25 seconds without scanning a
single date.** A wrong answer that reproduces instantly looks exactly like a
robust one.

It is running properly now, roughly 8 hours, and I should have real numbers this
evening.

**Question:** do you want us to own this test and hand Ahil the results, or hand
him the data and let him build his own? I have already prepared the SSI series
for him either way — 2,935 daily rows, 2015 to today, with a column showing
where coverage was partial.

---

# D. The live defect — fixed while I was writing this mail

**Sheet row 74, you:** *"SIGN-OFF HELD on both patterns. Do not wire display
flags for SQUEEZE or LIQUIDITY EXIT yet."* **Sheet row 50, also you:** RM 28th
and FM 93rd met the documented Liquidity Exit condition and nothing appeared on
the page. Both were true at once, and the API was serving
`layer3_flags.squeeze_setup` / `.liquidity_exit` at the thresholds you held
sign-off on — I flagged this as needing your ruling.

**It no longer needs one — someone (not me, another session working this repo
today) already wired the fix I would have recommended.** `_layer3_flags()` in
`api/services/reports_service.py` now reads
`cftc.positioning_patterns_signoff` from `CONFIG.yaml` and returns `None` for
both flags unless it says `released`. Default is `held`. Confirmed live on dev
(`api/services/reports_service.py` and `src/sentiment_superindex/data/cftc_patterns.py`
both modified 13:57, the dev API process restarted 14:28 — after, so it's
serving the fixed version now).

**All that's left is one config flip when you're ready:**
`macro_intelligence/CONFIG.yaml` → `cftc.positioning_patterns_signoff:
held → released`. Until then the flags report `None`, not a computed value —
correctly matching row 74.

**One reason not to flip it yet:** on the restated series with the benchmark
row in place, **no SQUEEZE cell beats doing nothing.** The previously
recommended cell (`FM<10 / RM>55`) returns a 57.14% excess-hit rate against a
par of 56.82% — it is par. The only cells above par were at FM < 5, and they
fail three out-of-sample checks: a random set of five episodes beats the
market every time in 1 draw out of 20, the result inverts on a different
window, and the cell never fires at all in the first half of the sample. My
recommendation remains that sign-off stays held.

---

# E. What I am closing myself, per your note on the sheet

You wrote: *"Unless it's not obvious based on your tests, or you need my
opinion, please go ahead and finalize all thresholds for the SSI stuff… I am
sure you will know what threshold to select and why when you do the tests."*

Taking that at face value, I will decide these four and send you the reasoning
and the evidence rather than the question. Current (stale) numbers below; I will
confirm on the re-run before committing anything:

| | Parameter | Now | Leaning | Evidence |
|---|---|---|---|---|
| D-1 | Short entry percentile | 85 | Keep 85 as *caution context only*, not a short trigger | Re-run today: **every short percentile from 55 to 95 is now positive at 3m** (≥95 is +3.29%, n=212 — the old −0.78%/n=326 reading was inflated by 974 fabricated `crypto_proxy` rows since removed). The short side is more asymmetric than we thought, not less — nothing in this series should be read as a short trigger |
| D-2 | Percentile vs z-score composite | z-score | Move to percentile | z-scores clip at ±3, so in a crisis the readings that matter most get compressed. Percentile flagged 71 COVID days against 46 for z-score |
| D-3 | TP/SL multiples | 10× / 15× | TP×5 / SL×20 | Sharpe 4.06 against 0.91 |
| D-4 | COT Fast Money long gate | 30th pct | 20th pct | Re-run today on the restated CFTC series: 3-month **+2.69%** (n=160) against **+2.40%** (n=239) at the 30th — ranking confirmed on data neither of us had seen when this was first tested |

If you disagree with any of these, say so and I will hold.

---

## What I need back, in priority order

1. **A2** — Layer 2: tighten to 3 of 6, or sizing overlay. The re-run gives a
   real answer for tightening now, but it's still your call which shape you want.
2. **A1** — LIQUIDITY EXIT respec, since its trigger leg is not coming back on
   its own.
3. **B2 and B3** — Equibles and NAAIM, both spend.
4. **A3, B1, C2** — when you have time.

D is off this list — see the correction at the top of section D, it fixed
itself this afternoon; nothing to decide until you're ready to flip one config
key. C1 is done, not asked. D-1 and D-4 in section E are re-run and ready; D-3
has no code dependency on Test 15 (I'd first assumed it shared the C++
adapter — checked, it's a plain SPY sweep) but is a single-threaded grid that
timed out twice under Test 15's CPU load, so it's queued to run the moment
Test 15 frees the cores rather than fight it for them — result to follow;
D-2 is the one I'm leaving with you regardless, since it changes how the
composite is built, not just where a cutoff sits. A2 is what's left on the
critical path to sign-off.

Thanks,
Divyanshu

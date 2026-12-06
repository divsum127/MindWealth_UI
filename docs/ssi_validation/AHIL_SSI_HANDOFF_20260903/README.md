# SSI handoff for Ahil — daily series for the SBI short study

**Prepared:** 2026-09-03 · **Contact:** Divyanshu

Everything needed to run SBI short signals as a function of the Sentiment Super
Index, plus the three things you should know before you trust a number.

---

## 1. The data

**`ssi_daily_2015_2026.csv`** — 2,935 rows, **2015-01-01 → 2026-09-03**.

| Column | Meaning |
|---|---|
| `date` | NYSE session date |
| `ssi_level` | Composite SSI score. Positive = bullish/supports long |
| `ssi_percentile_5y` | Rank of that level in the trailing 5 years, 0–100. **Use this for gates, not the raw level** |
| `ssi_multiplier` | Layer 4 regime position-size multiplier |
| `layer2_status` | `CONFIRMED` / other — Layer 2 daily-timing gate |
| `layer2_confirmed_count` | How many of the 6 Layer 2 signals agreed |
| `hyg_lqd`, `dbmf_beta`, `cnn_fg`, `vix_ratio` | Raw input values |
| `coverage_ok` | **false = the score was computed on a partial layer set.** Filter on this |
| `layers_scored` | How many of Layers 1–3 actually produced a score (3 = full) |

**Column coverage** (not every column starts in 2015, by nature of the source):

| Column | Populated | First value |
|---|---|---|
| `ssi_level`, `cnn_fg`, `hyg_lqd`, `vix_ratio`, `ssi_multiplier` | 2,935 / 2,935 | 2015-01-01 |
| `ssi_percentile_5y` | 2,926 / 2,935 | 2015-01-14 (needs a lookback to rank against) |
| `dbmf_beta` | 1,814 / 2,935 | 2019-06-07 (**the DBMF ETF launched in 2019** — absent before, not missing) |

**Quality of the series: 2,934 of 2,935 rows have `coverage_ok = true` and all
three layers scored.** The single exception is today, 2026-09-03 — see §4.

Regenerate at any time:

```bash
.venv/bin/python scripts/export_ssi_history_csv.py
```

---

## 2. The API, if you want it live instead

**Base:** `http://<dev-host>:8507/api/v1` · **Auth:** header `X-API-Key: <key>`
(Divyanshu will send the key separately — it is not written in this file.)

```
GET /macro/ssi/history?start=2015-01-01&end=2026-09-03
```

Passing `start` and/or `end` returns the **full window with no cap**. This was
capped at 90 rows until 2026-09-03 and would have silently truncated a backtest
rather than erroring, so make sure you are using the date-range form.

The `days=N` form still clamps to 90 — it is for the charting UI, not for you.

Other endpoints: `GET /macro/ssi/summary` (today), `GET /macro/ssi/multiplier`,
`GET /macro/sentiment/positioning` (the full layer breakdown).

> **Use dev `:8507`, not prod `:8506`.** Prod's `ssi.db` holds **49 rows**
> (2026-06-30 → today) and runs on different inputs — no CNN wayback backfill
> and the pre-restatement CFTC series. It would give you a different, shorter
> and wrong series. The dev/prod merge is queued separately.

---

## 3. What was fixed, and what it moved

The series was rebuilt end to end on 2026-09-03, so it is a **single vintage** —
every row scored by the same engine. Before that it was mixed, with most rows
written on 2026-07-21 and predating five later corrections.

| Fix | Effect |
|---|---|
| Rebuild + reconcile | **465 wrong rows deleted** — 444 were not NYSE sessions at all (**420 Saturdays** carrying scored SSI values), 21 are real sessions the engine declines to score |
| CNN Fear & Greed | Crypto-index contamination removed; history reconstructed 2012–2020 |
| S&P 500 breadth | `pct_above_200dma` backfilled 2020 → 2014. **Layer 2 had been running on 5 of its 6 signals for every date before 2020**; it now runs on 6 |
| CFTC unit basis | The 2023-05-02 definition change in the CFTC consolidated line was a seam in the series; FM/RM is now summed from component contracts at notional weight |
| `margin_debt` | Was returning FRED `MDSP` — *mortgage* debt service — under the name `margin_debt`. Quarantined, not scored |
| Staleness caps | Weekly 8 / daily 3 / monthly 30 days, with per-signal penalties |

Net effect on today's reading: `ssi_level` **0.0793 → 0.0816**, 5y percentile
**44.70 → 44.87**.

Verification: 237 tests pass across the SSI, sentiment, CFTC, staleness and
Layer 2 suites.

---

## 4. Three caveats — please read before drawing conclusions

**1. One gap: 2020-06-08 → 2020-07-09, 23 business days missing.**
The only gap over 3 business days in the whole series. `put_call_ema` has no
data 2019-10-04 → 2020-07-14 (CBOE stopped publishing `totalpc.csv`; CNN's
replacement starts July 2020). Put/Call is 20% of Layer 1, so Layer 1 dropped
below its minimum coverage and the engine **refuses to score** those dates
rather than inventing them. Through the rest of that window Layer 1 ran at
exactly its 3-of-4 floor. **If your study leans on COVID, this is the weak
spot.** Closing it needs a paid Equibles feed.

**2. Today's live number is effectively two layers.** NAAIM is 36 days stale
(the free feed went behind a member login) and CFTC is 9 days stale against an
8-day weekly cap, so all three COT components are excluded and `coverage_ok` is
false for 2026-09-03. Historical rows are unaffected — this is a live-feed
issue, not a history issue.

**3. The thresholds are not signed off.** The *series* is validated; the
**cutoffs** that turn it into signals are not. Nothing in `SIGNOFF.md` has ever
been approved, and the Layer 2 gate parameters in particular are still under
review — the production cell fires on 50% of days with a 41% 3-month hit rate.

**So: use `ssi_level` and `ssi_percentile_5y` freely. Treat
`layer2_status`/`layer2_confirmed_count` as provisional**, and if you need a
long/short gate, say which cutoff you used rather than assuming ours is final.
The empirical picture so far is that a long gate at the bottom quintile
(percentile ≤ 20) holds up, and the short side is asymmetric — a high percentile
is caution context, not a short trigger.

---

## 5. Questions

Anything on the data, the gap or the layer definitions — ask Divyanshu. Anything
on which thresholds to actually use — that is still open with Rohit sir.

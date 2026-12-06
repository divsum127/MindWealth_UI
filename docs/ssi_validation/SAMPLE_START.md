# One sample start date (Rohit 9 Oct 2026, item 7)

| What | Date | Why |
|---|---|---|
| Raw CFTC TFF history (S&P 500, E-mini-equivalent units) | **2006-06-13** | First TFF report. The TFF Fast Money / Real Money split does not exist before 2006, so there is nothing earlier to rebuild (the June data-gap report's "2003" / "Sep 2009" lines and the 24 Aug "rebuild from 2003" answer are withdrawn — see `data_gap_report_2026-06-06.md` addendum). |
| **Analysis start for every COT study** | **2009-06-02** | First date with a full 156-week rolling window on the restated series. Percentiles before this date sit on a partial window. |
| **Full-history ranking warm-up** | **52 weeks → first ranked week 2007-06-12** | Rohit left the length to us (15 Oct 2026 item 1g: "state the warm-up you use"). With a full-history rank on net/open interest the sample can start close to the first report; 52 weeks is the shortest warm-up that gives every rank at least a year of history behind it. `full_history_pctile()` in `cftc_netoi_rerun.py` returns no rank for the first 52 weeks (CONFIG `cftc.full_history_warmup_weeks`). Every study still *starts* 2009-06-02, so no published result moved. **Not live yet:** the live Runic CFTC leg is the rolling 156-week rank, so the warm-up applies to the full-history studies only until the window question (1d) is decided. |
| **156-week rolling window** | **2009-06-02** (stored row 2009-06-05) | First week with 156 weeks behind it. The stored Runic history carries no percentile before it. |
| Stored Runic history (`runic.db` `daily_readings.CFTC`, `cftc_positioning`) | **2006-06-16** (the Friday after the first report, 2006-06-13) | Back-filled 2026-10-25 from the restated series (`scripts/backfill_runic_cftc_2006.py`): 209 weekly rows 2006-06-16 → 2010-06-11, no gap over 8 days. Before this the stored rows started 2010-06-18. Rows before 2009-06-05 have raw values and no percentile (no partial-window ranks). |
| SSI composite history (`ssi.db`, Sentiment page charts) | 2015-01-01 | Separate series: the earliest date every SSI layer has enough inputs to score. Not a COT sample start. |

Week counts that look different are the same start with different end dates: the 26 Aug report runs
2009-06-02 → 2026-08-18 (899 weeks); the v2 grids run 2009-06-02 → 2026-08-25 (900 weeks).

Documents built before the restatement or on another start date carry a "Superseded (2026-10-13)"
banner and are kept unchanged as the historical record.

## Classification look-ahead (CFTC TFF, 2006–2009)

CFTC does not keep a history of trader classifications. The 2006–2009 TFF rows (and every older row)
classify historical positions using today's Leveraged Money / Asset Manager categories. This is mild
look-ahead. We use the data, but any result that leans on 2006–2009 COT history must say so.
Source: Rohit 24 Aug 2026 (13:22) and 15 Oct 2026 item 1g; first disclosed in
`data_gap_report_2026-06-06.md` addendum 2026-08-25.

# Q10 — CFTC 2023-05-02 unit break, legacy vs restated (Rohit 9 Oct, item 1)

Generated 2026-10-13 by `scripts/ssi_rohit12oct_cftc_unit_break.py` (offline: reads the two canonical CSVs and the local TFF zip cache, writes nothing outside this folder).

| File | What |
|---|---|
| `Q10_cftc_unit_break_weekly.csv` | Weekly 2022-11-01 → 2023-10-31. FM net, RM net, open interest, FM/OI, RM/OI, for **restated** (`restated_*`) and **legacy** (`legacy_*`) |
| `Q10_cftc_unit_break.png` | Two panels (legacy on top, restated below), FM and RM net, dashed line at 2023-05-02 |
| `Q10_cftc_unit_break_stats.json` | Week-over-week ratios at the break, plus the normal weekly range for comparison |

Sources: restated = `macro_intelligence/output/cftc_tff_sp500_fm_rm_2006_2026.csv` (unit `emini_equivalent`); legacy = `macro_intelligence/output/cftc_tff_sp500_fm_rm_legacy_consolidated.csv` (unit `published_consolidated_line`). The legacy CSV has no open-interest column, so legacy OI is the published "S&P 500 Consolidated" `Open_Interest_All`, read from the cached CFTC zips.

## Summary

In the published Consolidated line, the week from 2023-04-25 to 2023-05-02 shows Fast Money net going from −95,014 to −457,123, a **4.81×** jump. Real Money net goes from 116,895 to 594,746 (**5.09×**) and open interest from 453,159 to 2,304,633 (**5.09×**). In every other week of the 12-month window the weekly ratio stays inside 0.75–1.26× for FM, 0.91–1.14× for RM and 0.83–1.10× for OI (5th–95th percentile). So the jump at the break is about four times larger than anything else in the year. It is a change of units and has nothing to do with positioning. CFTC switched the line from big-contract ($250) equivalents to E-mini ($50) equivalents and started counting micros. The restated series adds up the component contracts at fixed E-mini weights, and across the same week it moves normally: FM **0.976×** (−468,471 → −457,123), RM **1.014×** (586,281 → 594,746), OI **1.006×**. From 2023-05-02 onward the restated and legacy series agree to the contract. The ratios FM/OI and RM/OI do not depend on units, so they stay continuous even in the legacy series (FM/OI −0.210 → −0.198, RM/OI 0.258 → 0.258). This confirms that the 5× step is only a change in units.

| At the break (04-25 → 05-02) | Legacy ratio | Restated ratio | Normal weekly range (5–95%) |
|---|---|---|---|
| FM net | **4.81×** | 0.98× | 0.75–1.25× |
| RM net | **5.09×** | 1.01× | 0.91–1.14× |
| Open interest | **5.09×** | 1.01× | 0.83–1.10× |
| FM / OI | 0.95× | 0.97× | — |
| RM / OI | 1.00× | 1.01× | — |

## Does the restated CSV end at 2026-08-18?

**Yes.** Both canonical CSVs end at 2026-08-18 (1,054 weekly rows from 2006-06-13). The local zip cache (`macro_intelligence/data_cache/cftc/fut_fin_txt_2026.zip`) is newer, with the last report dated **2026-10-06**. The CSV is just an export that has not been re-run. The live SSI does not read the CSV: `load_all_series()` rebuilds FM/RM from the zips and calls `refresh_cftc_zip_if_stale()` first.

How to refresh (I did **not** run either command, so the canonical CSVs are unchanged):

```bash
# 1) only if the zip is behind CFTC (it is current to 2026-10-06 today): re-pull the current-year zip
.venv/bin/python scripts/download_cftc_tff_zip.py --year 2026 --force
# 2) rewrite both CSVs from the zip cache (no network)
.venv/bin/python scripts/export_cftc_restated_series.py
```

For today, step 2 alone would extend the CSV to 2026-10-06. Step 1 downloads from cftc.gov and overwrites the cached 2026 zip.

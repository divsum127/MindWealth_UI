# SSI validation methodology

## Threshold origins (Part 1)

Most SSI and Layer 2 cutoffs in `macro_intelligence/SSI_CONFIG.yaml` were set by design intent (e.g. long gate ≈ 20th percentile of 5-year SSI distribution), not by formal optimization on full history. This suite empirically tests those choices.

**Primary long/short gates for production** (after validation):

- `long_entry_pctile` / `short_entry_pctile` on 5-year SSI history (Tests 1–2)
- Raw `long_entry` / `short_entry` level retained for comparison

## Z-score vs percentile (Part 1.2)

Production composite in `ssi_score.py` uses z-scores on inputs. Test 9 builds a **parallel** 3-year rolling percentile composite. Do not switch production until `SIGNOFF.md` records Rohit approval.

## Classification look-ahead (CFTC TFF, 2006–2009)

CFTC does not keep a history of trader classifications. The 2006–2009 TFF rows (and every older row)
classify historical positions using today's Leveraged Money / Asset Manager categories. This is mild
look-ahead. We use the data, but any result that leans on 2006–2009 COT history must say so.
Source: Rohit 24 Aug 2026 (13:22) and 15 Oct 2026 item 1g; first disclosed in
`data_gap_report_2026-06-06.md` addendum 2026-08-25.

## Overlap with Runic (Part 8)

- HY OAS → Runic only; HYG/LQD ratio → SSI only
- VIX term structure → Runic combos; SSI uses VIX ratio in composite only
- CNN F&G → SSI Layer 1/2 → `ssi_multiplier` in Runic JSON

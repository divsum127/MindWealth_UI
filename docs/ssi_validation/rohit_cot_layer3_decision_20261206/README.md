# SSI with and without COT, RBSA kept (re-cut of the 1 Dec pack, 6 Dec 2026)

Corrects the 1 Dec pack (`../rohit_cot_layer3_decision_20261201/`): its "without COT" column removed the whole of Layer 3, so RBSA (15% of Layer 3) went too. Rohit's forwarded Claude answer (6 Dec) caught this.

Built from the dev `ssi.db` after the 6 Dec rebuild:
- each row now uses its own date's close (the nightly used to stamp the previous close with the run date);
- COT on the real release calendar (the 24 Nov report public Mon 30 Nov, not Fri 27 Nov);
- VXTS = VIX3M ÷ VIX.

"No COT, RBSA kept" = 0.40·L1 + 0.35·L2 + (0.25 × 0.15)·RBSA z, re-scaled to sum to 1 (the 8 Oct rule: RBSA keeps its 15%, Layer 3 shrinks pro rata). The Layer 2 gate is not applied.

| Close | With COT | No Layer 3 (as sent 1 Dec) | No COT, RBSA kept |
|---|---|---|---|
| 19 Nov | 10.1 | 8.8 | 10.0 |
| 20 Nov | 8.2 | 5.7 | 6.8 |
| 23 Nov | 19.4 | 12.6 | 13.7 |
| 24 Nov | 25.7 | 15.3 | 17.9 |
| 25 Nov | 29.9 | 17.8 | 20.4 |
| 27 Nov | 48.0 | 27.0 | 30.0 |
| 1 Dec | 56.4 | 30.9 | 34.6 |
| 4 Dec | 61.5 | 36.0 | 40.6 |

(5-year percentile of each version against its own history.)

Long signal (≤20th percentile):
- **With COT:** on 17 to 23 Nov.
- **No Layer 3:** on 17 to 26 Nov.
- **No COT, RBSA kept:** on 17 to 24 Nov (25 to 26 Nov sit at 20.4 to 20.6, just above).

Since 2015 that is 33, 27 and 26 episodes.

Files: `analyse.py` (reads `ssi.db`, writes the CSV, prints the tables), `2026-12-06_ssi_with_and_without_cot_daily.csv` (3,000 days). The forward-return tests of the 1 Dec pack were not re-run here.

# SSI: COT in Layer 3, keep in the sum or use only as a block (data for Rohit, 1 Dec 2026)

Backs the line in the A1b reply of `docs/rohit_replies_group_1oct_1dec_20261201.md`: "cot in layer 3 is what holds ssi up the most and in my test it had no predictive power, keep it in the sum or let it only block a signal".

## Files to send Rohit

| File | What |
|---|---|
| `2026-12-01 MindWealth SSI - COT in Layer 3 decision data.pdf` | 2 pages: current effect, predictive test, long-signal test, conclusion. Dated in the title and file name, as he asked |
| `2026-12-01_ssi_with_and_without_cot_daily.csv` | 2,997 days 2015 to 1 Dec 2026: SSI level and 5y pct with and without COT, each layer's contribution, each Layer 3 input, Layer 3 pct, S&P forward 4w/12w/26w |

Rebuild: `replay.py` (today's engine, day by day, read-only), `analyse.py`, `make_pdf.py` (run with `.venv/bin/python -I`).

## Findings (verified 1 Dec 2026)

1. **Right now COT holds SSI up.** 1 Dec: 48.7th pct with COT, 27.9th without. 24 to 26 Nov: 25th to 29th with, 15th to 17th without, so the long signal (20th pct) would have been on without COT. Layer 3 adds +0.17 to +0.19 since 20 Nov (fast money +0.31, real minus fast +0.36, real money -0.18, CTA +0.23); Layers 1 and 2 are on the fear side. Over the full history Layer 1 is the largest contributor on 51% of days, Layer 3 on 27%.
2. **No link to the S&P at 1 to 12 weeks.** Friday rank correlations (597 Fridays): Layer 3 -0.04 to -0.01; Layers 1 and 2 +0.10 to +0.16 at 4 to 12 weeks. At 26 weeks Layer 3 shows +0.11 (fast money +0.17) but it is negative in 8 of 12 single years, so not stable.
3. **Long signals barely change.** At or below the 20th pct, episodes 28 days apart: today 32 episodes, 12w 67% up / +2.80%, 26w 77% / +6.14%; COT out of the sum 27 episodes, 62% / +2.77%, 77% / +6.84%; COT out plus a block at the 80th pct 29 episodes, 64% / +2.70%, 75% / +6.38%. Base 74.0% / +2.85% (12w), 76.8% / +6.11% (26w).

Correction to the earlier wording: "holds SSI up the most" is true for the current readings (Layer 3 is the only layer pushing up), not over the full history (Layer 1 moves SSI most). "No predictive power" holds at 1 to 12 weeks; at 26 weeks there is a weak, unstable effect.

## WhatsApp reply (send with the PDF and CSV)

Tag this message:
> [01/12/26, 6:25:57 AM] Rohit Malhotra Mindwealth: is the ssi now accurate?

> sir on the one ssi decision, sending you the data so you can take the call, pdf and the daily file attached. right now cot is what keeps ssi up, today ssi is at the 49th percentile with cot and 28th without it, and on 24 to 26 nov it was 25 to 29 with cot and 15 to 17 without, so the long signal would have been on without cot. on 2015 to now, cot has no link to the s&p at 1 to 12 weeks, sentiment and breadth layers do (0.10 to 0.16). at 26 weeks cot shows a small link but it flips sign in 8 of the 12 years so i wouldnt rely on it. on past long signals keeping or removing cot changes the results by only a few episodes either way. so its mostly about what ssi says today. option a keep cot in the sum as now, option b take it out of the sum and only let it block a long when positioning is crowded (layer 3 at its 80th percentile or above). which one do you want

## Caveats

- Thresholds as live (20th pct long). 26 to 34 matured episodes per design.
- The 1 Dec row was computed during the US session.
- The earlier 23 to 25 Nov "design 4" result (Layer 2 timing gate + Layer 3 veto: 14 episodes, 79% up at 12w, +6.26% vs base 73.0%, +2.94%) also used the Layer 2 gate, which this pack does not re-test.
- Dev engine. Prod still runs the 20 Aug code.

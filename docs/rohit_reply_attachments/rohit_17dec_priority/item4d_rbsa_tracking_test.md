# RBSA vs Fast Money tracking test (Rohit 17 Dec, item 4d)

Weekly COT dates 2019-06-18 to 2026-12-14 (392 weekly changes). Built by `scripts/rbsa_tracking_test.py`.

Fast Money in $ = Leveraged Funds net (E-mini equivalents) x $50 x SPX. RBSA has no $ figure: its change is on the raw beta (DBMF S&P exposure as a fraction of NAV).

## Does RBSA move with Fast Money? (correlation of weekly changes; rule > +0.2 = tracking)

| Window | Correlation | Verdict |
|---|---|---|
| Full sample, raw beta | +0.019 | RBSA not tracking CTAs |
| Full sample, -1..+1 value | +0.060 | RBSA not tracking CTAs |
| Last 52 weeks, raw beta | -0.019 | RBSA not tracking CTAs |
| Since 1 Oct 2026, raw beta (11 weeks) | -0.595 | RBSA not tracking CTAs (few weeks) |
| Rolling 52-week, range | -0.265 to +0.288 | median -0.004 |

## Does either predict SPX? (correlation of the weekly change with the SPX return that follows)

| Series | Horizon | Weeks | Correlation |
|---|---|---|---|
| RBSA weekly change (raw beta) | 1w | 391 | -0.098 |
| RBSA weekly change (raw beta) | 4w | 388 | -0.105 |
| RBSA weekly change (raw beta) | 12w | 380 | -0.097 |
| Fast Money weekly change ($bn) | 1w | 391 | +0.030 |
| Fast Money weekly change ($bn) | 4w | 388 | -0.027 |
| Fast Money weekly change ($bn) | 12w | 380 | +0.086 |

**Result: RBSA not tracking CTAs** (full sample +0.019). Per Rohit's rule RBSA stays in SSI v2 for now; his call.

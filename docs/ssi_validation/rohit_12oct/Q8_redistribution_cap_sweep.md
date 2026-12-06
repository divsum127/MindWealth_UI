# Q8 — Redistribution cap sweep (Rohit 12 Oct 2026, item 14)

**Rule tested.** When an input drops out (two or more missed scheduled releases, or no data), its
nominal weight goes pro rata to the layer's surviving inputs that are allowed to receive it (never
RBSA, never CNN F&G; in Layer 1 never AAII while the NAAIM decision is open), and no input may
exceed `cap x` its nominal weight. Weight that cannot be placed shrinks the layer's share of the
composite.

**Sample.** Weekly (Friday) dates 2015-01-02 → 2026-10-09, 615 dates, every cap run on the same
inputs. Script: `scripts/ssi_redistribution_cap_sweep.py`. Data: `Q8_redistribution_cap_sweep.csv`;
per-date nominal vs effective weights at cap 1.5 (graph (e) data):
`Q8_effective_weights_history_cap1.5.csv`.

## How often each layer ran on partial inputs

| Layer | Weeks partial | What was missing |
|---|---|---|
| Layer 1 | 49 of 611 | Put/Call 36 weeks (data gaps), NAAIM 9 (public feed ended 2026-07-29), Put/Call + CNN 4 |
| Layer 2 | 0 of 615 | — |
| Layer 3 | 238 of 615 | RBSA only: DBMF did not trade before May 2019, so RBSA has no history before mid-2019 |

COT never missed two consecutive releases on a weekly Friday sample, so the COT legs never dropped.

## Results by cap

| Cap | L1 weeks shrunk | L1 avg shrink | L3 weeks shrunk | L3 avg shrink | Max single input (x nominal) | Composite vs 1.5: mean / max abs diff |
|---|---|---|---|---|---|---|
| 1.00 | 45 (7.4%) | 23% | 238 (38.7%) | 15% | NAAIM 35% (1.00x) | 0.016 / 0.210 |
| 1.25 | 45 (7.4%) | 15% | 0 | — | NAAIM 43.8% (1.25x) | 0.002 / 0.105 |
| **1.50** | 45 (7.4%) | 7% | 0 | — | NAAIM 52.5% (1.50x) | — |
| 1.75 | 9 (1.5%) | 20% | 0 | — | NAAIM 55.0% (1.57x) | 0.001 / 0.030 |
| 2.00 | 9 (1.5%) | 15% | 0 | — | NAAIM 55.0% (1.57x) | 0.001 / 0.030 |

Layer 2 never needed redistribution. In Layer 3 the RBSA gap is absorbed by FM / RM / RM−FM at any
cap of 1.25 or more (the largest, FM, reaches 41.2% = 1.18x).

## Recommendation: keep 1.5

1.5 is the lowest cap at which the composite stays within 0.03 of the looser caps (mean difference
0.001), while still stopping any one input from taking more than half of its layer (NAAIM tops out at
52.5% when Put/Call is missing). 1.25 moves the composite by up to 0.105 against 1.5, and 1.0 shrinks
Layer 3 on 39% of weeks before 2019.

The cap matters little in practice: across 11 years it only binds when Put/Call or NAAIM is missing
in Layer 1. Today it binds every day: NAAIM is missing, AAII and CNN may not receive its weight,
and Put/Call stops at 30%, so Layer 1 runs at 75% of its 40% composite weight.

Graph (e): `Q8_graph_e_nominal_vs_effective_weights.png` — nominal (dashed) vs effective (solid) weight of every input, plus each layer's share of its composite weight, weekly 2015 → 2026.

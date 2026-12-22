# Sample Size and Power Analysis (from Stage 25.33 dev pilot variance)

Status: **PARTIAL (pilot-variance-based planning; NOT confirmatory)**

## Inputs (observed pilot)
- n=10 paired trials, confirm delta sd=0.054199, mean=-0.058942 (negative).
- Source: `experiments/stage25_33/dev_pilot_results.json` (dev pilot, not sealed confirmatory holdout).

## Required N (paired, normal approx, power=0.8, Bonferroni for 3 comparisons)
| SESOI (mean paired delta) | N two-sided | N one-sided |
|---:|---:|---:|
| 0.01 | 308 | 260 |
| 0.02 | 77 | 65 |
| 0.03 | 35 | 29 |
| 0.05 | 13 | 11 |

## Interpretation
- Proposed +0.02 SESOI requires ~65-77 paired trials (sensitive to variance estimate; pilot n=10 is small).
- Observed effect is negative; no support for +0.02 improvement.
- SESOI remains **NOT JUSTIFIED** on practical-significance grounds (needs domain/practical justification, not just detectability).

## Blockers before confirmatory freeze
- Justify SESOI practically.
- Confirm variance with larger calibration (>= planned N pilot or sensitivity bounds).
- Seal confirmatory holdouts; preregister seeds/stop rules.

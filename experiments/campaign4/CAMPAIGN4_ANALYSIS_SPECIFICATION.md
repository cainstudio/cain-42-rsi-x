# Campaign 4 Analysis Specification (Draft)

## Development pilot (current)
- N_TRIALS=10 independent trials (different salts). Paired by trial index (both methods run per trial).
- Primary dev metric: holdout delta (guided confirm/hold mean minus random) across trials.
- Report: mean, sd, paired bootstrap 95% CI, one-sided p (H0: delta<=0), win rate.
- Decision: NO_CREDIBLE_ADVANTAGE_REDESIGN if mean holdout delta <= 0. WEAK_INCONCLUSIVE if positive but CI/noise ambiguous. CREDIBLE_DEV_ADVANTAGE only if positive with supportive CI/p (dev-only signal).

## Confirmatory (only if dev passes and prereg frozen)
- Power/size to be computed from dev-pilot SD using Campaign 3 variance as prior context.
- Minimum meaningful effect (MDE): to be preregistered before confirmatory (must be > noise floor and scientifically meaningful).
- Alpha=0.05 one-sided (improvement), power>=0.8 target; multiplicity correction if multiple primary endpoints.
- Untouched confirmatory salts/task partitions; no tuning after freeze.
- Promotion requires: positive delta vs random baseline, CI lower bound > 0 per prereg, matched-compute audit, no unacceptable transfer regression, reproducibility rerun.

# Campaign 4B Statistical Design (Dev)

- Paired trials: each method evaluated per trial with same holdout salts.
- Metrics: holdout mean, delta vs baseline, winner's curse gap (screen-holdout), win rate.
- CI: paired bootstrap 95% (4000 resamples), one-sided p for improvement.
- Dev N=6 (local run) — UNDERPOWERED for confirmatory claims.
- Confirmatory reference: ~70-76 paired trials for MDE=0.02, sd~0.067, alpha=0.05 one-sided, power=0.8. Recalculate from dev SD before any confirmatory freeze.
- No confirmatory data used. No threshold tuning on confirmatory outcomes.

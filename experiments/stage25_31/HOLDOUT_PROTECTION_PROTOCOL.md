# Holdout Protection Protocol

- Split tasks into dev/calibration/confirmatory before confirmatory run.
- Confirmatory holdouts sealed (hash manifest) before execution.
- No tuning/selection on confirmatory results.
- Access logged; accidental exposure => affected evaluation INVALID, preserved.
- Stage 25.18 diagnostic holdout is exposed; do not reuse as fresh confirmatory holdout.

# Next Research Roadmap (evidence-ranked)

## Top 3 bottlenecks
1. **No confirmatory evidence of discovery superiority** (C3/C4/C4B/C4C all inconclusive or negative vs random/baseline). Evidence: C3/C4/C4B/C4C results.
2. **Promotion gate unvalidated on real labeled outcomes** (synthetic leak 23.3% noisy/lucky). Evidence: PROMOTION_GATE_VALIDATION_RESULTS.json.
3. **No untouched transfer/confirmatory partition + underpowered design** (need ~73-80 paired trials MDE 0.02). Evidence: CONFIRMATORY_POWER_REPORT.json.

## Single highest-value next experiment
**Power-sized, preregistered development-confirmatory boundary experiment (dev-only if no auth):** build labeled holdout-survival dataset from existing runs, calibrate a conservative selector, then run pre-registered 80-trial matched-budget comparison on fresh dev partition only (no confirmatory claim) to estimate true effect and gate false-promotion rate. If positive with CI>0 and transfer holds, freeze confirmatory package for authorization.

## Minimum meaningful effect
Primary: delta vs frozen baseline >= 0.02 on fresh holdout mean (paired), with 95% CI lower bound > 0.

## Go/No-go
- GO to confirmatory freeze only if dev gate passes, power met, transfer passes, gate validated, no regressions.
- Otherwise REDESIGN/BLOCKED.

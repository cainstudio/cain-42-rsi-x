# External Replication Protocol (A1)

**Status:** NOT_STARTED (no unaffiliated team).  
**Objective:** An unaffiliated team reproduces a measurable CAIN-42 improvement without importing CAIN's experimental machinery.

## Hypothesis (falsifiable)
On the frozen RSI-X v2 synthetic task family (REPAIR/MATH/CAUSAL, seeded), an independently implemented policy-search+selection procedure matching the published protocol yields G5 > G0 sealed mean quality by >= preregistered MDE under matched compute.

## Frozen package (to provide)
- Preregistration + task generator spec + seeds + splits (dev/hold/transfer/sealed).
- Baseline mechanism/policy definitions.
- Evaluation metric: sealed mean quality, bootstrap 95% CI, paired delta.
- Controls: frozen baseline, random search (same budget), no-inheritance ablation.
- Minimal reference implementation (stdlib) NOT required to be used; used only for oracle comparison.
- Independent verifier + `results_schema.json` + SHA-256 manifest.
- Environment: Python 3.x, no GPU, deterministic seeds.

## What external team must do
1. Independently implement method from spec (may not import CAIN evaluator/orchestrator).
2. Run frozen protocol on untouched sealed tasks.
3. Publish code, raw results, analysis, environment, commit/hash.
4. Report deltas/CIs/failures.

## Acceptance
- Replication meets preregistered primary endpoint (delta>0, CI lower bound > 0) under matched budget.
- Independent reviewer confirms protocol adherence.

## Failure conditions
- CI crosses 0 for primary endpoint; or budget/protocol mismatch; or results not reproducible.

## Current blockers
- No unaffiliated team engaged; package needs packaging as standalone spec bundle.

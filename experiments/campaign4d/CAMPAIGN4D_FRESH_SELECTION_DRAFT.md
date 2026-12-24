# Campaign 4D-FRESH Selection Draft (NOT FROZEN)

## Problem (from evidence)
- C4C: PDE fresh +0.01829 vs G0, RPS +0.03638, PDE-RPS -0.01809; PDE shrinkage 0.02419, RPS 0.06111 (N=4, REDESIGN_REQUIRED).
- C4B frozen N=20: rel-base +0.01527 CI crosses 0; not confirmed.
- Local C4C N=5: failure-conditioned did not beat random.

## Objective
Maximize fresh-holdout improvement over frozen baseline while controlling selection optimism (screen-holdout shrinkage) and false promotions.

## Candidate mechanism (C4D-FRESH, provisional)
- Equal evidence floor for all candidates (no starvation).
- Rank by conservative LCB (mean - z*se), z predeclared.
- Full confirm budget on top-1 (no split-starvation).
- Promotion gate: final_lcb > 0 AND degradation <= max_degradation AND n_evidence >= min_n; else INSUFFICIENT_EVIDENCE.
- Objective: maximize P(fresh_holdout > baseline | matched compute) not screen mean.

## Controls
Frozen baseline G0, original RPS/random, C4B reliability-first, C4D-FRESH, random-selection control; matched budgets.

## Status
DRAFT ONLY. No confirmatory run. No promotion. Requires dev ablation + power-sized prereg.

# Campaign 4C Report (Development Only)

**Status:** DEVELOPMENT_ONLY_PARTIAL_UNDERPOWERED_NO_PROMOTION

## Objective
Test whether failure-conditioned discovery (lessons from C3/C4/C4B failure history) improves fresh-holdout validated-improvement reliability vs matched-budget comparators.

## Comparators (matched budget)
- random, conservative_lcb, reliability_first, failure_conditioned_c4c
- same N_CANDIDATES=8, EPS_PER_CANDIDATE=2, CONFIRM_EPISODES=2, seeds=[7,8], use_all_seeds=True

## Results (N=5 paired trials, UNDERPOWERED)

| Method | hold mean | delta vs baseline (mean) | 95% CI | win rate vs baseline | winner's curse gap |
|---|---:|---:|---:|---:|---:|
| random | 0.1959 | +0.0569 | [+0.0332,+0.0820] | 1.00 | +0.0465 |
| conservative_lcb | 0.1754 | +0.0364 | [-0.0010,+0.0775] | 0.80 | +0.0399 |
| reliability_first | 0.1609 | +0.0219 | [-0.0032,+0.0501] | 0.80 | +0.0508 |
| failure_conditioned | 0.1672 | +0.0282 | [+0.0150,+0.0418] | 1.00 | +0.0939 |

## Pairwise vs random

- conservative_lcb_minus_random: mean=-0.02044 CI=[-0.05659,+0.01571] p=0.8705 win_rate=0.60
- reliability_first_minus_random: mean=-0.03497 CI=[-0.06889,-0.01100] p=0.9998 win_rate=0.20
- failure_conditioned_minus_random: mean=-0.02863 CI=[-0.05293,-0.00494] p=0.9900 win_rate=0.40

## Honest interpretation
- Development only, N=5 underpowered. No promotion.
- Failure-conditioned method did NOT outperform random on holdout in this run (negative delta vs random).
- Conservative/reliability-first showed mixed dev signals but none constitute confirmatory evidence.
- Primary outcome (validated improvement probability > baseline/random under confirmatory conditions): NOT DEMONSTRATED.

## Decision
**REDESIGN_REQUIRED / INSUFFICIENT_EVIDENCE** (dev gate not passed).

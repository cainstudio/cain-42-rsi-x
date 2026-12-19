# C4 Confirmatory Second-Order Test — Results (2026-12-19)

**Status:** Ran from committed revision `13923fd50e56ae054a5eb8db639a12066e0193e0` (preregistration + runner committed before data generation).  
**Decision:** **INCONCLUSIVE / NOT SUPPORTED.** No scientific claim upgrade.

## Design (as preregistered)
- 30 paired confirmation episodes per group (minimum 25).
- Disjoint screen/confirmation task salts.
- Groups: frozen G0, selected improver, random policy, no-change, extra-compute (2x discovery budget control, reported separately).
- Equal discovery/eval budget for primary comparison: discovery 24, eval 16.
- Policy selected before confirmation from 8 candidates over 3 screen episodes (fixed RNG seed 20261219).

## Primary outcome (in-sample discovery yield, as in prior RSI-X second-order metric)

| Group | Mean yield | SD | Bootstrap 95% CI |
|---|---:|---:|---:|
| frozen_g0 | 0.21585 | 0.09826 | [0.18119, 0.24963] |
| selected_improver | 0.21723 | 0.10457 | [0.17921, 0.25323] |
| random_policy | 0.16474 | 0.08466 | [0.13578, 0.19534] |
| no_change | 0.19695 | 0.08893 | [0.16547, 0.22905] |
| extra_compute (2x) | 0.18872 | 0.09893 | [0.15384, 0.22240] |

**Selected - frozen G0:** +0.00138, bootstrap 95% CI [-0.05011, +0.05295], paired t=0.0517, normal-approx two-sided p=0.9588, one-sided sign-flip permutation p=0.4734.  
**Selected - random:** +0.05249, bootstrap 95% CI [+0.00633, +0.10104].  
**Selected - no_change:** +0.02028, bootstrap 95% CI [-0.02367, +0.06264].

## Secondary outcome (independent confirmation-suite validation gain)

| Group | Mean val gain |
|---|---:|
| frozen_g0 | 0.08793 |
| selected_improver | 0.06553 |
| random_policy | -0.00836 |
| no_change | 0.04460 |
| extra_compute (2x) | 0.06738 |

The in-sample primary metric and independent validation metric disagree on selected-vs-G0 sign: selected is +0.00138 in-sample but -0.02240 on validation gain. This is consistent with the earlier diagnosis that the in-sample discovery yield can overstate true improvement.

## Interpretation

The preregistered claim gate requires selected-frozen delta > 0 with 95% CI excluding 0 AND selected > random AND selected > no_change. The primary CI includes 0 and the selected-no-change CI includes 0, so **second-order improver benefit is not supported**. The selected policy did beat the random policy on the in-sample primary metric, but this alone is insufficient.

Preserved raw artifact: `experiments/c4_second_order_confirmatory/results.json`; machine summary: `summary.json`.

## Deviations

None during execution (see `DEVIATIONS.md`). The implementation records `git_commit` from the committed revision at run time.

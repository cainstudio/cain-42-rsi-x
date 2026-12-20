# Campaign 4B Reliability Specification

## Failure mode targeted
Winner's curse: selecting the candidate with best noisy screen score inflates apparent improvement; fresh holdout regresses.

## Mechanism (executable: `improver/policy_search/search.py::ReliabilityFirstDiscovery`)
1. **Equal evidence floor**: every candidate receives same screening episodes (no starvation).
2. **Conservative ranking**: LCB = mean - z*stderr/sqrt(n), z=1.0.
3. **Adaptive confirm allocation (budget-matched)**: confirm budget split across top-K finalists (not one winner only) within same total budget.
4. **Degradation penalty**: adjusted_score = LCB - 0.5*max(0, screen_mean - confirm_mean).
5. **Promotion gate**: returns `INSUFFICIENT_EVIDENCE` if adjusted_score <= min_improvement OR confirm degradation exceeds tolerance OR evidence count < 3. Otherwise `CANDIDATE_PASSES_DEV_GATE` (dev gate only, not promotion).

## Assumptions / failure modes
- Assumes episode yields are noisy but comparable across candidates under same salt.
- LCB normal approximation is rough at small n.
- Degradation penalty is heuristic (0.5 weight, tolerance 0.05) — dev-calibrated, not confirmatory-validated.
- Can be overly conservative (miss true improvements) or still underpowered.

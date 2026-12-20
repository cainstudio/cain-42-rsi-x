# Campaign 4 Baseline Specification (Draft)

## Baselines
- **B0 Frozen G0 policy**: reference anchor (no discovery).
- **B1 Random search over same policy space (primary control)**: uniform random policies sampled from `c4.policy_space.v1`, same n_candidates, same screening+confirm budget, same selection protocol. This is the decision-relevant baseline.
- **B2 Legacy measurement (ablation factor)**: `use_all_seeds=False` retained as separately identifiable factor; not used for primary C4 comparison (C4 uses use_all_seeds=True for both arms).

## Fairness
Both B1 and guided candidate are full discovery procedures compared end-to-end. No comparison of one selected winner vs a convenience sample of random mutations.

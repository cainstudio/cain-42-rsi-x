# Campaign 4 Architecture (Development Draft)

**Status:** DEVELOPMENT DRAFT. Not frozen for confirmatory execution.

## Goal
Test whether a guided policy-discovery mechanism can outperform unguided random search over the same frozen policy space under matched compute/budget.

## Components
- `improver/policy_search/space.py` — frozen policy space (c4.policy_space.v1), random sampler, guided mutation with knob-credit bias, diversity fingerprint.
- `improver/policy_search/search.py` — two full discovery procedures:
  - `RandomSearchPolicyDiscovery` (baseline): uniform random candidates, same budget, selects by screen mean then confirms.
  - `GuidedPolicyDiscovery` (candidate): adaptive knob credit, diversity filter, successive-halving budget allocation, uncertainty-aware conservative ranking (mean - 0.5*stderr), same total episode-eval budget.

## Budget fairness (enforced in code)
- Same `n_candidates`, same `episodes_per_candidate` screening budget, same `confirm_episodes`.
- `total_episode_evals = n_candidates*episodes_per_candidate + confirm_episodes` identical for both.
- Same `discovery_budget=24`, `eval_budget=16`, same `seeds=[7,8]`, same `use_all_seeds=True`.
- Same frozen policy space/bounds.

## What is NOT claimed
- No AGI/full-RSI/second-order RSI claim from dev pilot.
- No claim of beating random search until preregistered confirmatory result on untouched data.

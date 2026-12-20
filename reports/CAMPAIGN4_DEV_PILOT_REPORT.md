# Campaign 4 Development Pilot (NOT CONFIRMATORY)

**Status: DEVELOPMENT PILOT ONLY. No promotion. No confirmatory claim.**

Compared guided policy-discovery vs random search over same frozen policy space (c4.policy_space.v1) under matched budget.
Trials=10, candidates=8, screen episodes/candidate=2, confirm episodes=2, total episode-evals/method/trial=18.
Both methods: same seeds [7, 8], use_all_seeds=True, same policy bounds, same discovery/eval budgets (24/16).

## Aggregate (guided minus random)

- Confirm delta: mean=-0.05894, sd=0.05420, 95% CI [-0.08871,-0.02302], p_one_sided=0.9992, win_rate=0.10
- Holdout delta: mean=-0.01406, sd=0.04552, 95% CI [-0.04360,0.01181], p_one_sided=0.8490, win_rate=0.30
- Verdict: **NO_CREDIBLE_ADVANTAGE_REDESIGN**

## Interpretation (honest)

- Development pilot only. Not preregistered as confirmatory. Not a claim of second-order RSI.
- If no credible advantage: mechanism must be redesigned before spending confirmatory resources.
- Any apparent advantage must survive confirmatory preregistration, matched-compute verification, transfer, and random-baseline comparison on untouched data.

## Artifacts
- `experiments/campaign4_dev/dev_pilot_results.json`
- `run_campaign4_dev_pilot.py`
- `improver/policy_search/space.py`
- `improver/policy_search/search.py`
- `experiments/campaign4_preregistration_draft.json`

# RSIX Architecture Audit

## Components (actual)
- `improver/evaluation_engine/evaluator.py`: synthetic task families (REPAIR/MATH/CAUSAL; transfer SCHED/ROUTE), budgeted oracle (`BudgetExceeded` guard), mechanism scoring, policy discovery-yield evaluator (`evaluate_policy`).
- `improver/candidate_generation/generator.py`: operators `mutate_param`, `crossover`, `strategy_switch`, `novelty`, `local_refine`, `compose_hybrid`; adaptive weighting from selector stats.
- `improver/invention_engine/invent.py`: 6 human-authored grammar templates; AST validation blocks imports/dunders/forbidden names; sandbox probe executes `choose_arm`; provenance records human vs machine authorship.
- `improver/adaptive_selection/selector.py`: UCB reward tracker over candidate origins.
- `improver/self_modification/self_modify.py`: mutates policy knobs (weights, quota, accept margin, selection_ucb_c, budgets) with bounds and equal-budget guard in runner.
- `run_rsix.py`: G0-G5 baseline campaign; holdout gate for mechanism adoption; meta-dev/meta-hold for policy adoption.
- `run_campaign2.py`: G6-G10 continuation, stronger 2nd-order confirmatory (30 episodes), cross-domain transfer.

## Strengths
- Deterministic seeded tasks and oracle-budget accounting.
- Immutable generation snapshots and lineage fields.
- Holdout gate prevented some dev-overfit adoptions (G2/G3).
- Verifier + tamper tests + checksums + CI.
- Human-vs-machine authorship disclosed.

## Architectural weaknesses (evidence-linked)
- Invention bounded by 6 human-authored templates (`invent.py`); no autonomous grammar/program-synthesis expansion.
- Candidate generation mostly param perturbations over small strategy space; composition operator is shallow.
- Dev-holdout gap indicates selection noise/overfit (plateau diagnosis): G2 dev_best 0.6584 vs hold_best 0.5825 (parent hold 0.6092, rejected).
- Policy self-mod search is small (8 candidates, 3 dev episodes / 3 hold episodes) and optimizes noisy yield proxy.
- Second-order metric is underpowered/noisy: CI crosses zero (n=30 confirmatory episodes gave delta +0.00525, CI [-0.02055,0.03087]).
- Acceptance uses point estimate > parent (no uncertainty-aware margin/power rule).
- No real task-family transfer; synthetic only.
- `evaluate_policy` uses dev-only selection internally, mirroring overfit risk.

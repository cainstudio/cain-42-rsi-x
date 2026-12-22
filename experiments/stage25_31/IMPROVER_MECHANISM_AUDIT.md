# Improver Mechanism Audit (code-level)

## Observed components
- Baseline improver policy: `improver/self_modification/self_modify.py` (`DEFAULT_POLICY`, `propose_policy_mutation` mutates budget/quota/accept_margin/ucb/op weights).
- Candidate generation: `improver/candidate_generation/generator.py`.
- Invention: `improver/invention_engine/invent.py` (v1 templates; v2 mutation/crossover added in 3ae16a1).
- Selection: `improver/adaptive_selection/selector.py` (UCB, inheritance merge).
- Evaluation: `improver/evaluation_engine/evaluator.py`.
- Policy search: `improver/policy_search/`.
- Generation artifacts: `generations/G0..G10`.

## Confound risks (must control)
- Unequal compute / extra attempts / hidden retries.
- Holdout exposure / tuning on confirmatory tasks.
- Shared random seeds causing correlated pseudo-replication.
- Inheritance arm receiving more historical info than ablation.
- Selection bias / winner's curse (best-of-many).
- Evaluator/metric changes after observation.

## Required controls
Equal budget, equal task exposure, equal eval opportunities, sealed confirmatory holdouts, independent seeds per experimental unit, matched random control, no-inheritance ablation, raw trial logging.

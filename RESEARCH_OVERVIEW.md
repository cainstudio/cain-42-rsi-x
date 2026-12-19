# Research Overview

## What is CAIN-42 RSI-X?
CAIN-42 RSI-X is an experimental research package exploring a narrow question: can a software improver measurably improve the mechanisms used to improve a solver, and can those gains be inherited across generations under controlled evaluation?

This is **not** AGI and **not** established full RSI. It is a small, stdlib-only, synthetic-harness proof-of-work with public evidence.

## Architecture (actual code)
- `improver/evaluation_engine/evaluator.py` — deterministic synthetic tasks (REPAIR/MATH/CAUSAL; transfer SCHED/ROUTE), budgeted oracle evaluation, mechanism scoring, policy discovery-yield (second-order metric).
- `improver/candidate_generation/generator.py` — candidate operators: mutate/crossover/strategy_switch/novelty/local_refine/compose_hybrid; adaptive weighting from observed operator rewards.
- `improver/invention_engine/invent.py` — grammar-synthesized mechanism programs (human-authored templates/validator disclosed), AST safety checks, sandbox probe, provenance.
- `improver/adaptive_selection/selector.py` — UCB-style operator reward tracking.
- `improver/self_modification/self_modify.py` — policy mutation (second-order target) with equal-budget meta-evaluation/holdout acceptance.
- `run_rsix.py` — baseline G0–G5 campaign.
- `run_campaign2.py` — post-G5 campaign (G6–G10, stronger second-order test, cross-domain transfer). **Mutates campaign artifacts if rerun.**

## What "improvement" means here
- **Solver improvement:** higher sealed-task quality under fixed evaluation seeds/budget.
- **Improver/policy improvement:** higher mechanism-discovery yield under equal discovery budget (second-order metric).
- **Autonomous invention (scoped):** machine composes/parameterizes/validates/selects mechanism programs within a human-authored grammar; not open-ended invention.
- **Inheritance:** next generation starts from prior adopted mechanism/policy (or rejects and keeps parent).
- **Compounding:** repeated gains across successive generations beyond controls.
- **Transfer:** gains on unseen/different task families.

## Experiment map
| Experiment | Purpose | Evidence |
|---|---|---|
| Baseline G0–G5 | initial lineage + first improvement/plateau | `generations/G0-G5/`, `reports/RSI_PROGRESS.md` |
| Plateau diagnosis | why G2–G5 plateaued | `reports/PLATEAU_DIAGNOSIS.md`, `results/statistics/plateau_diagnosis.json` |
| Campaign 2 (G6–G10) | post-plateau attempt | `generations/G6-G10/`, `reports/CAMPAIGN2_REPORT.md` |
| Second-order confirmatory (30 episodes) | test improver-yield improvement | `experiments/campaign2/second_order_campaign2.json` |
| Original transfer | unseen split/budget shift | `experiments/transfer/transfer_results.json` |
| Cross-domain transfer | SCHED/ROUTE synthetic families | `experiments/campaign2/cross_domain_transfer.json` |
| Equal-compute/random/no-inheritance ablations | controls | `experiments/equal_compute/`, `results/ablations/` |
| PS1 objective-repair (exploratory) | judge/gate tradeoff (separate from RSI-X campaign) | `experiments/ps1_objective_repair/ps1_results.json`, `reports/PS1_OBJECTIVE_REPAIR_REPORT.md` |

## Central unresolved question
Can RSI-X independently improve its own improvement process, demonstrate that improvement under equal-compute controls, and repeatedly inherit further validated improvements? **Current answer: NOT ESTABLISHED.**

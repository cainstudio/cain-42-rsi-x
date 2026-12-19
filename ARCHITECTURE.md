# RSI-X Architecture (CAIN-42 research artifact)

**Status:** EXPERIMENTAL. **AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**

This repository is a self-contained, stdlib-only research harness that implements and measures a small, honest recursive-self-improvement (RSI) loop. It is grounded in audited CAIN-42 evidence (E166/E168/E172/E179, inspected from `/root/cain-repo.git`, branch `evolution-79`) but is **not** a claim that those historical results are reproduced here. It is a new, runnable proof-of-work artifact built to satisfy the seven demanded evidence outcomes within a sealed, reproducible scope.

## What "improver" means here
- **Solver**: solves a stream of constructed tasks (three task families) by producing a candidate solution scored by a hidden-but-deterministic evaluator.
- **Improver**: a mutable policy that controls how solver improvements are discovered (candidate generation operators, selection rule, evaluation budget allocation, acceptance rule). The improver's output is a *mechanism* (a parameterized operator/program) that changes solver behavior.
- **Second-order target**: the improver policy itself is mutated/rewritten by a meta-step; we measure whether the modified improver discovers better mechanisms than a frozen improver under equal compute.

## Core loop
1. `evaluation_engine` scores a mechanism on deterministic tasks (budget-capped oracle calls counted).
2. `candidate_generation` proposes mechanism candidates (mutation, crossover, novelty search).
3. `invention_engine` autonomously synthesizes new mechanism programs from a typed grammar (AST-validated, sandboxed exec of pure functions only) and records provenance.
4. `adaptive_selection` allocates evaluation budget (UCB bandit over operator families) and accepts/rejects by preregistered rule.
5. `self_modification` proposes edits to the improver policy (second-order); accepted only if they improve mechanism-discovery yield on held-out dev tasks.
6. `generations` G0-G5 are frozen snapshots; each inherits the parent's validated mechanisms and improver policy.

## Honesty boundaries
- Task families are constructed (synthetic), not real-world AGI tasks.
- "Autonomous invention" means the system synthesizes new mechanism programs from a grammar and validates them without a human picking the winner; the grammar and evaluator were human-authored (disclosed in provenance).
- No claim of AGI, no claim of open-ended RSI. Claims are scoped to measured outcomes in this harness.

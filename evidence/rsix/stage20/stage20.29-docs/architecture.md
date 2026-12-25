---
title: "RSI-X Architecture | CAIN-42"
description: "Actual RSI-X implementation architecture: candidate generation, sandboxed execution, evaluation, authorization gate, receipts, and verification."
---

# RSI-X Architecture (actual implementation)

## Implemented loop (bounded research harness)
1. **Task suites** — deterministic synthetic tasks (`improver/evaluation_engine/evaluator.py`).
2. **Candidate generation** — param/program candidates (`improver/candidate_generation/`, `improver/invention_engine/`).
3. **Static/sandbox checks** — AST allowlist, restricted builtins, probe (`improver/invention_engine/sandbox.py`).
4. **Authorization gate (program execution)** — local hash-bound authorization + SQLite single-use ledger consumed before worker execution (`improver/governance/authorization.py`, `evaluate_mechanism`).
5. **Isolated execution** — subprocess worker, clean env, rlimits, bwrap namespaces, seccomp deny-list (defense-in-depth), fail-closed isolation gate (`improver/invention_engine/worker.py`, evaluator).
6. **Evaluation/adoption decision** — holdout/meta-hold rules in `run_rsix.py`; adoption integrity assertions.
7. **Receipt/evidence** — hash-bound execution receipt (v1) + standalone verifier (`improver/evaluation_engine/security_profile.py`, `verification/receipt_verifier.py`).
8. **Offline verification** — checksums, tamper tests, claim registry validation (`verification/`).

## Intended governed architecture (target, not fully integrated)
Agent proposes → CAIN decides → MCPGate enforces → worker executes → independent verifier checks → ClawX preserves evidence.

**Status:** only local in-repo enforcement primitives exist (sandbox/auth ledger/receipts/verifiers). CAIN/MCPGate/ClawX external integration is **NOT INTEGRATED**.

## Key invariant
`NO AUTHORIZATION -> NO EXECUTION` (enforced in code for program-candidate execution path; local-dev boundary documented).

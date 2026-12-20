# Campaign 4F.7C — Canonical Security Baseline (Phase 1 reconciliation)

## Phase 1 result
- Compared commits: a1d50bd, 7eed17b, c1ee713, 08b0659, b8e9569 (GitHub API content inspection).
- Guard markers in 8 named runners: **present on c1ee713/08b0659/b8e9569**, **absent on 7eed17b**, **files missing at a1d50bd ref** (different base/paths).
- Conflicting reports explained by branch divergence/different base commits, not by a single repo state.

## Canonical baseline
**CANONICAL_BASELINE_NOT_ESTABLISHED** for universal enforcement. For guard-marker presence, the c1ee713/08b0659 line is the best candidate baseline; 7eed17b is audit-only without guards.

## Phase 2-4 status (honest)
- Operation-level authorization inside protected functions: **NOT IMPLEMENTED**.
- Imported-function/subprocess/state-mutation runtime tests: **NOT IMPLEMENTED**.
- Standalone offline verifier for this phase: **NOT IMPLEMENTED**.
- RUNTIME_TESTED coverage: only prior limited proofs (gate 9/9, run_rsix confirmatory blocked, run_campaign4_dev_pilot confirmatory blocked) — not operation-level.

## Verdict labels
- Guard markers: IMPLEMENTED (entrypoint-level, on c1ee713+ line).
- Operation-level auth: UNPROTECTED.
- Runtime bypass tests: PARTIAL/BLOCKED.
- Universal enforcement: NOT ESTABLISHED.

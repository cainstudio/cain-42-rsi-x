# Stage 9 Report (Partial)

Baseline: c79c081 (Stage 8). Date: 2026-12-20.

## Root cause (G0 anomaly)
`run_all()` wrote G0 artifacts via direct `jdump()` calls (unguarded), so G0 was never recorded in grant-ledger consumption while G0 directory/files existed.

## Fix
- Routed G0 artifact writes through `_guarded_commit_generation()` (same guarded/ledger path).
- Grant mode now records prereg + G0 + G1 + ... as separate consumptions.

## Runtime verification (governance-only temp run)
- Grant max_operations=4, max_generations=5.
- Consumptions: prereg(-1), G0(0), G1(1), G2(2). G3 blocked fail-closed: `operation_budget_exhausted`. No G3 files committed.

## Remaining
- Other post-run writes (comparison csv/json, summaries) still unguarded.
- Same-privilege env/key/ledger redirect risk remains (4F.14).
- No self-expansion suite / restart-concurrency full suite.
- No scientific execution.

## Verdict
**PARTIAL**.

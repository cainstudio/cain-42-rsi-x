# Stage 8 Report (Partial)

Baseline: d9dc9ae (Stage 7). Date: 2026-12-20.

## What changed
- Harmonized runner-entry guard with grant mode (RSIX_GRANT_ID) so grant-ledger consumption enforces at mutation boundaries.
- `run_all()` prereg write and `run_generation()` commit use grant consumption when grant mode active.

## Bounded governance-only demo (disposable temp state, synthetic harness)
- Grant: max_operations=3, max_generations=5.
- Result: prereg written (1), G1 committed (2), G2 committed (3), G3 blocked `operation_budget_exhausted` before commit. No G3 generation files committed.
- Ledger consumptions recorded: write_preregistration(-1), commit_generation G1, commit_generation G2.

## Anomaly (honest)
- G0 directory appeared but G0 was not recorded as a ledger consumption in this run; indicates generation indexing/consumption accounting needs review (possible G0 committed under different path or pre-created dir). Fail-closed budget enforcement did stop further protected commits.

## Not completed
- Full end-to-end with clean accounting.
- Self-expansion attack suite.
- Restart/concurrency on real run_all.
- 4F.14 env/key redirect risk remains.

## Verdict
**PARTIAL**.

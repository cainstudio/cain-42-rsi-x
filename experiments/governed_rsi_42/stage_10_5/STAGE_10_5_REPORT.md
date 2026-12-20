# Stage 10.5 Report (Partial)

Baseline: d610280. Date: 2026-12-20.

## Regressions
Ledger 6/6, promotion 10/10, hardened 7/7, grant 6/6, guarded lineage 4/4, guarded no-auth 1/1 PASS.

## Fresh governed run (real run_all, temp, non-scientific)
- Grant max_operations=4. Prereg+G0+G1+G2 committed; G3 blocked `operation_budget_exhausted`.
- Consumptions: 4. Artifacts on disk: 33. Manifest entries: 32. Reconcile ok: false (1 unaccounted, 0 missing, 0 hash mismatch) — indicates coarse/misaligned accounting for one artifact (likely prereg written outside per-generation manifest flow).

## Not completed
- Full restart/interruption/concurrency suite on real run_all.
- 4F.14 same-privilege trust boundary unresolved.
- Per-artifact manifest for prereg/post-run batch not fully aligned.
- Self-expansion suite.

## Verdict
PARTIAL.

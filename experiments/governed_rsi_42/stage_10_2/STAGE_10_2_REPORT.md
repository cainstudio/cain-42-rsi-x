# Stage 10.2 Report (Partial)

Baseline: c35e9d4. Date: 2026-12-20.

## Fresh governed run (temp, non-scientific)
- Grant max_operations=4, max_generations=5.
- Prereg written; G0,G1,G2 committed; G3 blocked `operation_budget_exhausted`; no G3 files committed.
- Ledger consumptions: prereg(-1), G0(0), G1(1), G2(2).

## Reconciliation finding
- 33 artifacts on disk, 4 ledger consumptions (dir/file-level targets). 32 artifact files unaccounted by per-file reconciliation because consumption is coarse (generation dir), not per-artifact.
- Budget enforcement held; accounting granularity is insufficient for per-artifact proof.

## 4F.14
Unresolved (same-privilege env/key/ledger redirection).

## Verdict
PARTIAL.

# Stage 10.10 Report (Partial)

Baseline: 6f23d4f. Date: 2026-12-20.

## Experiment
- Started real guarded `run_all()` in subprocess with finite grant (max_operations=4).
- Killed process (SIGKILL) after G0 lineage file detected.
- Observed state: prereg + G0 + G1 artifacts committed; manifest entries COMMITTED; no duplicate ledger consumption observed.

## Limits
- Kill timing coarse (G1 completed before kill). Not a precise G0-only boundary test.
- No restart/resume proof.
- No concurrency suite.
- 4F.14 unresolved.

## Verdict
PARTIAL.

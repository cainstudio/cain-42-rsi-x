# Stage 19 — Full RSI Closure Audit & Publication Package

This directory contains the Stage 19 closure-audit package for CAIN-42 RSI-X.

**Verdict: NOT CLOSED** (see `closure_matrix.md` / `STAGE19_FINAL_CLOSURE_REPORT.md`).

## Contents
- `preregistration_stage19_closure.json` — frozen closure criteria/scope.
- `task_ledger.md` — what was done, blockers, next actions.
- `independent_recompute.py` — stdlib-only arithmetic recomputation from raw artifacts (no campaign imports).
- `independent_recompute_results.json` — output.
- `verification_offline_verifier.json` — existing offline verifier output (FAILED due to stale manifest).
- `verification_campaign3.json` — campaign3 verifier output (PASSED).
- `verification_tamper_tests.txt` — tamper test output (FAILED at baseline due to stale manifest).
- `closure_matrix.json/.md` — requirement-by-requirement verdicts.
- `STAGE19_FINAL_CLOSURE_REPORT.md` — final report.
- `BLOCKERS.md` — explicit blockers.
- `environment.txt` — environment capture.
- `PUBLICATION_MANIFEST.sha256` — hashes for stage19 files.

## Key Result
Second-order RSI is NOT SUPPORTED by existing confirmatory evidence (C2/C3 inconclusive; selected within random range). Full RSI loop is NOT CLOSED.

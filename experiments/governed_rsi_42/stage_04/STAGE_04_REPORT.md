# Stage 4 Report (Partial)

Baseline: e928178 (Stage 3). Date: 2026-12-20.

## What changed
- `run_generation()` now stages all generation artifact writes (config, policy_before/after, mechanism, candidates, policy_search, evaluation, selector_stats, invented files, lineage) and commits them as one guarded operation when `RSIX_REQUIRE_GUARDED_MUTATION=1`.
- Missing auth / bad auth fails closed before any generation files are written.

## Runtime tests
- `stage_03/tests/test_guarded_lineage_write.py`: 4/4 PASS (authorized, replay blocked, wrong binding blocked, bad signature blocked).
- `stage_03/tests/test_guarded_mode_blocks_no_auth.py`: PASS (blocked=true, files_written=[]).

## Coverage
- Protected in guarded mode: all `run_generation()` staged generation artifacts (single commit auth).
- Not protected: `run_all()` preregistration write, other runners/scripts, indirect subprocess paths, unguarded mode (default) remains for compatibility.
- Trust boundary: same-privilege env/key/ledger redirect risk remains (4F.14).

## Verdict
**PARTIAL**. No universal enforcement. No scientific execution.

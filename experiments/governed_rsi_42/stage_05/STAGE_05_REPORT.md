# Stage 5 Report (Partial)

Baseline: 13435bc (Stage 4). Date: 2026-12-20.

## What changed
- `run_all()` preregistration write is now guarded in `RSIX_REQUIRE_GUARDED_MUTATION=1` mode (fail-closed, no write before auth success).
- Runner-level guard (4F.6 line) also blocks run_rsix.py entry without auth.

## Runtime evidence
- `run_all()` in guarded mode with missing auth: blocked before prereg write; `preregistration.json` not created.
- Stage 3/4 tests still pass.

## Orchestration/entrypoint inventory (known)
- `run_rsix.py` (run_all/run_generation) — PARTIALLY_GUARDED (entry guard + guarded prereg/gen commit in guarded mode).
- `run_campaign2.py`, `run_campaign3.py`, `run_campaign4_dev_pilot.py`, campaign4b/c runners — entry-guarded on 4F.6 line; internal writes not fully guarded.
- Other scripts: UNKNOWN/UNPROTECTED.

## Compatibility mode
- Default (no RSIX_REQUIRE_GUARDED_MUTATION): unguarded writes remain for compatibility — UNGOVERNED (must not be reported as governed execution).
- Guarded mode: fails closed on missing/invalid auth.

## Limitations
- Single-auth-per-consume means multi-step run (prereg + N generations) needs auth design (budget/multi-use) — NOT IMPLEMENTED.
- Same-privilege env/key/ledger redirect risk remains (4F.14).
- No exhaustive entrypoint inventory; no subprocess/recovery/concurrency full suite.
- No scientific execution.

## Verdict
**PARTIAL**.

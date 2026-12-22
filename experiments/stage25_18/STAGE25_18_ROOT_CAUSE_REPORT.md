# STAGE25_18 Root Cause Report

## Original failure (run 51154710308, commit ef3fca6)
- Workflow: `.github/workflows/verify.yml` (verify-evidence)
- Failing step: "Generate status.json from evidence" (exit code 1)
- Root cause: `scripts/generate_status.py` was modified (Stage 4F.17) to require in-process auth context (`require_auth_context(operation='WRITE_EVIDENCE')`). In CI (no auth context), script raised `AuthorizationError: AUTHORIZATION_REQUIRED_NO_CONTEXT` and exited 1.
- Secondary issue: committed `status.json` was out of sync with generator output; workflow also enforces `git diff --exit-code -- status.json`.

## Fix (commit e5d5367 + c6d8fae)
- Removed over-broad op-context guard from `scripts/generate_status.py` (derived-artifact generator used by CI). Campaign/runner guards remain intact.
- Regenerated `status.json` from canonical generator.
- Updated SHA256SUMS for changed files.
- Workflow hardening: concurrency group (cancel-in-progress), push branch filter, permissions contents:read, actions/checkout@v6, actions/setup-python@v6.

## Verification
- Local: `python3 scripts/generate_status.py` PASS; offline verifier PASS.
- GitHub Actions: run 51156977348 (commit c6d8fae) **SUCCESS**.
- Prior failed run on fix attempt 51156771102 failed due to missing SHA256SUMS update (fixed).

## Notification flood (measured/inferred)
- Measured: repeated failing verify-evidence runs on stage19 branch pushes (51154710308, 51155446919, 51156771102 failed; 51156977348 passed).
- Inferred: repeated push-triggered failures on same workflow produced repeated notifications. Concurrency/filter reduces duplicate runs; root-cause fix stops failure-generated notifications.
- Not measured: actual email notification counts (no notification-record access).

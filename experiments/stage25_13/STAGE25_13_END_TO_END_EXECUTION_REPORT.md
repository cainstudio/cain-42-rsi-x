# STAGE25_13 End-to-End Governed Execution Report

Representative operation: `scripts/generate_status.py::main` (WRITE_EVIDENCE)
Environment: disposable copy `/tmp/opencode/s25_13/repo`; auth artifacts in `/tmp/opencode/s25_13/auth/`.

## Authorized end-to-end path (PASS)
1. Signed receipt issued and recorded (ISSUED) for exact op/target/payload/actor/policy.
2. `governance/launcher.py` launched child process with OS limits (wall=30s, cpu=10s). Child PID/limits recorded by launcher; `limit_violation=false`, `timed_out=false`.
3. Child (`experiments/stage25_13/run_generate_status_governed.py`) validated receipt via gateway and atomically consumed it (CONSUMED).
4. Child set in-process auth context and executed `generate_status.main()`.
5. Protected state mutated (`status.json` hash changed). Gateway result recorded (receipt_id `rcpt-a7bd979f57c66870f6bfd6c1`, ledger_status_after CONSUMED).

## Negative cases
- Replay through same launcher+child path: blocked `receipt_not_issuable` (ledger CONSUMED), no mutation.
- No-auth/invalid cases: covered by prior Stage 25.12 representative tests (0 mutations).

## Limits
- Authorized test did not measure descendant resource inheritance (no child spawned by operation).
- Parent/child crash-handoff cases not fully tested.
- Only representative path; not universal coverage.

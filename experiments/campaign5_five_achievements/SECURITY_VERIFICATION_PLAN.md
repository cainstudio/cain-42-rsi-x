# Security Verification Plan (A5)

## Phases
1. **Baseline audit** — reconcile 4F inventories/branches (done: 4F.5R).
2. **Enforcement closure** — integrate or disable-fail-closed every discovered path; protect state transitions.
3. **Runtime adversarial suite** — per protected path: missing/invalid/expired/revoked/wrong-binding/budget/replay/concurrent/subprocess/import-callable; prove no compute/state change.
4. **Atomic consume** — durable single-use ledger, restart/concurrency tests.
5. **Trust boundary** — external key custody + independent approver (BLOCKED until infra exists).
6. **Independent review** — unaffiliated security researcher receives threat model, tests, artifacts; publishes findings.

## Evidence required for INDEPENDENTLY_VERIFIED
- External reviewer report + reproducible test run.
- Complete inventory with dispositions.
- Runtime pass/fail matrix with raw outputs.
- Offline verifier PASS.

## Current status
IN_PROGRESS/PARTIAL (component tests only). Independent review: NOT_STARTED.

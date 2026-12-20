# Campaign 4F.1 Authorization Security Report

## What is implemented (tested)
- `authorization_gate.py` + `run_experiment_gate.py`: confirmatory execution gate checks auth record fields, experiment/prereg/config hash binding, budget, expiry, revocation list, and HMAC-SHA256 signature verified against a trusted key at `CAIN42_TRUSTED_AUTH_KEY_PATH` (default `/etc/cain42_auth.key`, outside repo).
- Rejects: missing auth, missing key, self/agent approver, tampered record/signature, expired, revoked, prereg/config mismatch, budget escalation.
- Tests: `tests/test_authorization_gate.py` → 9/9 PASS.

## Threat model / limits (honest)
- If an attacker controls the trusted key path or environment, they can authorize. Key management is external.
- This is a local execution-boundary gate, not a distributed HSM/quorum approval system.
- Replay prevented by revocation list + expiry (operator-managed); stronger nonce/ledger needed for production.
- The agent cannot self-authorize when trusted key is unavailable (tested).
- NOT equivalent to independent human governance platform; it is a fail-closed technical control.

## Status
Execution-boundary auth enforcement: IMPLEMENTED_AND_TESTED (local gate). External key governance: BLOCKED/OPERATIONAL.

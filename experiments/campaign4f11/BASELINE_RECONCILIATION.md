# Campaign 4F.11 — Baseline Reconciliation

## Starting commits (verified)
- 4F.9: `e8215428f2a72369a036baf9e353dd0f1cd1ed36` (remote-verified earlier)
- 4F.10 ledger prototype: `9565c2394af3144ea4645c588bdbbf8cabc7e827` ("C4F.10: verify 4F.9 baseline + durable auth ledger prototype + tests (partial)") — contains `experiments/campaign4f10/auth_ledger.py`, `test_auth_ledger.py`
- 4F.10 bounded closure: `140cb8be17edaa271df325cc763024de66de3def` (branch `campaign4f10-bounded-closure-2026-12-20`) — fail-closed guards added to `run_promotion_gate_validation.py` and `scripts/generate_status.py` + runtime rejection proofs

## Reproduced tests (this session)
- Ledger tests (`9565c23`): executed `python3 test_auth_ledger.py` — all cases PASS (ok, replay, wrong_op, experiment_mismatch, expired, revoked, concurrent_single_consume = true).
- 4F.10 bounded-closure runtime proofs: PASS (missing auth => AUTHORIZATION_REQUIRED_FAIL_CLOSED).

## Integration status
- Ledger prototype exists but is **NOT integrated** into real protected operations/runners.
- Bounded-closure guards exist but are **entrypoint-level** only.
- The two 4F.10 increments are on different commits/branches and not merged.

## Verdict
A (4F.9/4F.10 results reproduced): PARTIAL. B (lineage reconciled): PARTIAL. C–H: NOT IMPLEMENTED. Overall: **PARTIAL/BLOCKED**.

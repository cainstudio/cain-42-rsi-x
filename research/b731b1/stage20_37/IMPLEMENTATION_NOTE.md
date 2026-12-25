# Stage 20.37 Implementation Note (partial, authorized verbally by user)

Date: 2026-12-25
Commit context: applied on top of db1ed59.../3e39cf1...
Authorization: verbal user approval in session ("i fully approve everything") — NOT a signed CAIN-42 campaign receipt.

## Implemented (minimal high-impact)
- `governance/guard.py`: fail-closed by default; requires verified campaign receipt via `RSIX_AUTH_RECEIPT`; legacy override only for non-confirmatory dev actions with explicit `RSIX_ALLOW_UNGUARDED_LEGACY=1` and warning; confirmatory override forbidden.
- `run_campaign2.py`: fixed B-01 — `_rsix_guard()` now called and enforces (no swallowed exception).
- `run_rsix.py`: fixed B-02 — guard call upgraded to hardened action_type/entrypoint binding (default fail-closed).
- `governance/gateway.py`: durable nonce store (`used_nonces.json`) + durable replay check across process restart.
- `tests_governance/test_stage20_37_binding.py`: 5/5 PASS.

## Not yet implemented (from spec)
- Full `campaign_receipt.py` schema wired into all entrypoints (receipt verification helper exists in guard but not mandatory trust-root pinning in all paths).
- Protected entrypoint registry.
- Full T1-T14 suite as specified.
- OS-level sandbox/isolation.

## Test results
- Existing adversarial governance tests: 31/31 PASS.
- Stage 20.37 binding tests: 5/5 PASS.
- No campaigns run. No policy weakening.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

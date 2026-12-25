# RSIX Mechanical Enforcement Architecture (Design)

Status: DRAFT FORENSIC/DESIGN ARTIFACT (read-only inspection; no campaigns run; no code/policy/frozen evidence changed)
Date: 2026-12-25
Author: session (automated inspection)
Repository: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
Exact source commit inspected: db1ed59be0bcd354fc8a334caa2c382a80d37433
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Objective
Make protected campaign execution technically incapable of running without valid authorization, and make each claim auditable. This is a design; no implementation performed.

## 1. Execution boundary (single mandatory path)

All protected campaign actions MUST execute only via a single gateway entrypoint (`governance/campaign_gateway.py` future; conceptually extending `governance/gateway.py`):

```
operator -> proposal -> governor decision -> signed receipt -> gateway preflight -> isolated runner -> signed execution receipt -> verifier
```

Legacy scripts (`run_campaign2.py`, `run_rsix.py`, future campaign runners, research runners) must:
- refuse direct execution by default (exit unless invoked by gateway with a verified execution token), OR
- be reduced to pure library functions with no `__main__` execution path.
- not accept `RSIX_REQUIRE_GOVERNANCE` env toggle as authorization.

## 2. Mandatory preflight checks (fail-closed)
Gateway denies unless ALL pass:

1. **Authorized repository** — repo identity (remote URL/name or pinned repo ID) matches receipt.
2. **Exact commit SHA** — `git rev-parse HEAD` equals receipt.commit; worktree clean (or exact manifest match) for confirmatory runs.
3. **Frozen protocol hash** — SHA-256 of protocol file and code manifest equals receipt.
4. **Campaign identity** — receipt.campaign_id matches requested campaign.
5. **Authorized operation** — receipt.action_type matches requested operation (proposal/approval/execution/evaluation/adoption/inheritance are distinct action types).
6. **Approver identity + cryptographic signature** — Ed25519 signature verifies against trusted approver key; key identity matches receipt.
7. **Expiration** — now <= expires_at (with bounded clock-skew rule).
8. **Single-use execution authorization** — nonce not present in durable append-only ledger; nonce marked consumed atomically before execution.
9. **Execution receipt** — gateway emits signed execution receipt on start/end/deny/abort.
10. **Independent verification** — verifier can recompute checks offline from evidence pack.

Any unreadable state (revocation list, ledger, trust roots, manifest) => DENY.

## 3. Receipt schema (minimum, signed/canonical)
Fields: schema, receipt_id, campaign_id, action_type, repo, commit, protocol_path, protocol_sha256, code_manifest_sha256, parameters, resource_limits, approver_id, approver_pubkey_id, signature, issued_at, expires_at, single_use_nonce, ledger_anchor, scope (allowed entrypoint + allowed artifact outputs). 
Separate receipts required for: `propose`, `approve`, `execute_campaign`, `evaluate`, `adopt`, `inherit` (no single receipt authorizes all).

## 4. Anti-bypass controls
- **Direct invocation:** entrypoints have no direct side-effecting `__main__`; or top-level guard requires gateway-issued short-lived execution token bound to PID/session/nonce (token verified against ledger). Env var is not sufficient.
- **Subprocess/alternate launcher:** runner launches only known command vectors; execution token required; child processes inherit token but gateway records process tree/start; optional container/namespace isolation (requires OS-level implementation).
- **Environment manipulation:** no auth decision from env vars except bounded non-secret config; secrets/keys not in env.
- **Forged receipts:** signature verification against pinned trust roots.
- **Replay:** durable nonce ledger (fsync + atomic append), not in-memory only.
- **Stale approvals:** expiry + revocation list + ledger anchor.
- **Path manipulation:** absolute/normalized paths; repo root resolved; code manifest hashes cover executed files.
- **Unauthorized workers:** only gateway-spawned worker allowed; worker identity bound to receipt; OS isolation recommended.

## 5. Separation of duties / trust boundaries
- Proposer cannot sign approval.
- Approver key distinct from execution gateway key and verifier key.
- Governor/approver private key never held by gateway/runner.
- No component authorizes itself. Self-approval denied.
- "Cryptographic independence" may NOT be claimed if approver and witness keys share trust boundary/device/custodian; HSM/multi-party required for stronger claim.

## 6. Evidence/audit
Append-only hash-chained ledger records: AUTH_REQUESTED, AUTH_DENIED, AUTH_GRANTED, RUN_STARTED, BATCH, RUN_COMPLETED/ABORTED/FAILED, EXECUTION_RECEIPT_SIGNED. Merkle root checkpointed. Execution receipt includes commit, protocol hash, manifest hash, nonce, parameters, artifact hashes, exit status.

## 7. Verification
Independent verifier checks signatures, trust roots, nonce uniqueness, commit/protocol/manifest hashes, ledger continuity, Merkle root, artifact hashes. Runs offline.

## 8. Limits (honest)
- Library-level controls alone are insufficient against same-user malicious process. Strong claim requires OS-level sandbox, immutable code image, and key custody separation.
- This design reduces accidental/unauthorized execution; adversarial same-host bypass requires OS enforcement.

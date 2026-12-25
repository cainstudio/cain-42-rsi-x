# RSIX Campaign Authorization Design

Status: DRAFT RESEARCH ARTIFACT (read-only reanalysis of existing evidence; no new campaigns run)
Date: 2026-12-25
Author: session (automated analysis)
Scope commit (evidence source): db1ed59be0bcd354fc8a334caa2c382a80d37433 (research/b731b1)
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## 1. Gap (observed)
- Governance layer exists (`governance/`: default-deny policy, Ed25519-signed receipts, hash-chained audit ledger + Merkle roots, execution gateway fail-closed, revocation, independent verifier). Adversarial tests 31/31 PASS (local). Governed demo G0-G2 produced signed decisions/receipts (46 ledger entries).
- **Gap:** real campaign entrypoints (`run_campaign2.py`, `run_campaign3.py`, `run_campaign4*.py`, `run_rsix.py`) are not mechanically bound to the gateway. A campaign can be invoked directly without presenting a verified authorization receipt. Governance is demonstrated but not unavoidable for campaign execution.

## 2. Threat model
- Unauthorized run (no receipt / wrong approver / expired / revoked / replayed).
- Protocol substitution (different protocol than approved).
- Code substitution (different commit than approved).
- Result fabrication / ledger omission.
- Resource overrun.
- Silent policy weakening / self-authorization.

## 3. Design: fail-closed campaign authorization binding

### 3.1 Required receipt fields (signed, canonicalized)
- schema `cain42.campaign_auth_receipt.v1`
- receipt_id (uuid), campaign_id, action_type (`confirmatory_so2_run|dev_run|replay_verify|...`)
- repo, commit (40-hex), protocol_path, protocol_sha256, code_manifest_sha256
- parameters (n_episodes, beacon_round, arms, budget...), resource_limits (max_episodes, max_wall_seconds, max_parallel)
- approver_identity, approver_signature (Ed25519 over canonical receipt)
- issued_at, expires_at, single_use_nonce, ledger_anchor (prev Merkle root)

### 3.2 Enforcement points (fail-closed)
1. **Entrypoint guard:** every campaign runner calls `gateway.authorize_and_begin(receipt, action_context)` before any episode. Missing/invalid signature, hash mismatch, expired, revoked, or reused nonce => hard exit, no episodes executed.
2. **Commit binding:** `git rev-parse HEAD == receipt.commit`; dirty worktree denied by default for confirmatory.
3. **Protocol binding:** SHA-256 of protocol file and code manifest must match; mismatch => deny.
4. **Single-use nonce:** recorded in append-only ledger; reuse => deny.
5. **Expiry/revocation:** checked against ledger and wall clock (max-skew rule).
6. **Resource limits:** runner reports progress; gateway/monitor aborts on limit exceed and records abort event.
7. **Execution receipt:** on completion/abort/failure, gateway writes signed execution receipt (commit, protocol hash, start/end, episode counts, artifact hashes, outcome, nonce consumed) to hash-chained ledger.

### 3.3 Ledger events (minimum)
`AUTH_REQUESTED`, `AUTH_DENIED(reason)`, `AUTH_GRANTED`, `RUN_STARTED`, `EPISODE_BATCH_RECORDED`, `RUN_COMPLETED|RUN_ABORTED|RUN_FAILED`, `EXECUTION_RECEIPT_SIGNED`. Each entry includes prev_hash; Merkle root checkpointed.

### 3.4 Independent verification
- Verifier checks signature chain, nonce uniqueness, commit/protocol hashes, ledger continuity, Merkle root, and recomputes artifact hashes.
- Verification possible offline from evidence pack.

### 3.5 What this design does NOT provide
- No protection against compromised approver key (needs HSM/multi-party).
- No OS-level sandbox/network isolation for hostile code.
- No guarantee of scientific validity — only governance/integrity of execution.

## 4. Minimal implementation plan (requires separate authorization)
- I1: `governance/campaign_receipt.py` (schema + canonicalization + verification).
- I2: `governance/gateway.require_campaign_receipt()` wired into campaign entrypoints behind `--receipt <path>` (no receipt = refuse).
- I3: nonce/expiry/revocation checks in ledger.
- I4: execution-receipt emission + verifier extension.
- I5: adversarial tests: missing receipt, wrong commit, tampered protocol, expired, replayed nonce, revoked, resource overrun, self-issued approval.
- I6: dry-run demo on a non-confirmatory dev action with test key.

No implementation performed in this stage (design only).

## 5. Acceptance criteria
- Campaign entrypoints refuse to run without valid receipt (fail-closed).
- Tampered commit/protocol/nonce/expiry/signature denied with ledger record.
- Valid receipt produces verifiable execution receipt and Merkle-anchored ledger.
- Adversarial tests pass; independent verifier passes.

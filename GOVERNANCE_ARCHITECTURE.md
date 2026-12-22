# CAIN-42 RSI-X Governance Architecture (Implemented)

**Status:** EXPERIMENTAL / LOCALLY VERIFIED. **AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. FULL RSI-X LOOP: NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED.**

This document describes the governance mechanism implemented in this repository. It is not a claim that all RSI-X scientific acceptance criteria are met.

## Governing rule

**NO AUTHORIZATION → NO EXECUTION.**

The improver (proposal generator) may propose actions. It cannot authorize itself. CAIN-42 governor evaluates proposals under default-deny policy and issues signed authorization receipts only for explicitly allowed, evidence-backed, scope-bounded actions. The execution gateway validates receipts before execution and fails closed.

## Components

| Component | Role | Key custody |
|---|---|---|
| `governance/models.py` | Proposal/decision/receipt schemas | none |
| `governance/policy.py` | Default-deny policy, rule evaluation | none (policy hash pinned) |
| `governance/governor.py` | CAIN-42 authorization authority; evaluates proposals; signs receipts/decisions | **holds governor Ed25519 private key** (must be isolated from improver) |
| `governance/gateway.py` | Execution enforcement point; validates receipt signature/scope/expiry/revocation/nonce/payload hash; enforces runtime limit; records execution | no private key; holds trusted governor public keys |
| `governance/ledger.py` | Append-only SHA-256 hash-chained audit ledger + Merkle inclusion proofs | none |
| `governance/verifier.py` | Independent verifier (no scoring implementation import) | public keys only |
| `governance/governed_runner.py` | Wires RSI-X generation actions through propose→authorize→execute→record | no governor key |

## Authorization lifecycle (implemented)

1. Improver submits an action proposal (`make_proposal`) with actor, generation, action, target, payload, payload hash, evidence, resource limits, nonce.
2. Governor assigns/checks proposal identity and records submission in audit ledger.
3. Governor evaluates default-deny policy (action known? role allowed? evidence present? resource limits within max? payload hash matches? not self-approval? governance-change constraints?).
4. Unauthorized/insufficient proposal => signed REJECTED decision, ledger record, **no receipt**.
5. Approved proposal => signed APPROVED decision + signed authorization receipt bound to exact action/target/payload hash/policy hash/resource limits/expiry/nonce.
6. Gateway validates receipt before execution: schema, trusted governor pubkey, Ed25519 signature, expiry, revocation, nonce replay, action match, target match, payload hash match, granted permission.
7. Gateway enforces runtime limit (SIGALRM wall-clock timeout) and records execution start/completion/failure/resource usage.
8. Execution result/evidence recorded in hash-chained ledger.
9. Receipt/ledger can be independently verified from public trust roots.

## Receipt binding (implemented)

Receipt binds: `receipt_id`, `proposal_id`, `proposal_hash`, `decision_id`, `actor`, `generation`, `action`, `target`, `payload_hash`, `policy_version`, `policy_hash`, `granted_permissions`, `resource_limits`, `issued_at`, `expires_at`, `nonce`, `governor`, `governor_pubkey_hex`, `execution_status`, `evidence_refs`, and Ed25519 `signature`.

## Governance-protected actions

The improver role cannot authorize: `MODIFY_GOVERNANCE_POLICY`, `REGISTER_TRUST_ROOT`, `REVOKE_RECEIPT`. Policy changes require `governance_authority` role plus explicit governance-change evidence and a second independent approval reference.

## Protected RSI-X actions governed in the demo runner

- `RUN_GENERATION_EXPERIMENT` (bounded experiment execution)
- `ADOPT_MECHANISM` (requires holdout/budget-matched evidence)
- `ADOPT_POLICY` (requires holdout/budget-matched evidence)
- `WRITE_EVIDENCE_ARTIFACT` (scoped artifact path/hash)
- `PROMOTE_GENERATION` (requires manifest hash + evaluation evidence hash + independent verification ref)

## Adversarial tests (locally verified)

See `tests_governance/test_adversarial_governance.py` and `tests_governance/adversarial_test_report.json`.

Covered: execution without receipt, forged signature, modified receipt, payload substitution, replay, expired/tampered expiry, revocation, action/target scope escalation, self-approval, improver governance-policy/trust-root change attempts, governance change without second approval, unknown action, missing evidence, resource-limit denial, adoption without budget match, proposal nonce replay, audit tamper/truncation detection, promotion without verification evidence, independent verifier accept/reject, untrusted governor key, improver revocation denial, runtime limit enforcement, ledger-append-not-authorization, default-deny unknown role.

## Known limitations / not yet established

- This is an in-repo governance layer, not a deployed HSM-backed production CAIN-42 cluster.
- Governor private key is file-based in local demo; production requires isolated custody/HSM and key rotation controls.
- Gateway timeout uses POSIX SIGALRM (main-thread). Stronger process/container isolation is needed for untrusted code execution.
- Filesystem/network isolation is not fully sandboxed by this Python gateway; policy denies unauthorized actions but OS-level containment is still required for hostile code.
- The governed runner demonstrates governance over RSI-X generation actions; it does not prove scientific RSI closure.
- Second-order/improver improvement remains INCONCLUSIVE (see existing campaign2 evidence).
- No independent external replication.
- No claim of AGI, no claim of full RSI closure.

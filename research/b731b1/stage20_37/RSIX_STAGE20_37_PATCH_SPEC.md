# RSIX Stage 20.37 Patch Spec (REVIEWABLE — NOT APPLIED)

Status: DRAFT DESIGN / PATCH SPEC (no code changes applied; no campaigns run; no policy changes)
Date: 2026-12-25
Author: session (automated design)
Source commit inspected: db1ed59be0bcd354fc8a334caa2c382a80d37433 (research/b731b1)
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## 0. Authorization boundary
This document is a **reviewable spec only**. Applying it requires separate explicit authorization (signed CAIN-42 receipt/approval) because it changes protected repo code and governance enforcement surface. No code changes, no campaign runs, no merges/publication performed.

## 1. Goal
Make protected campaign execution fail-closed by default for all known campaign entrypoints. No campaign run without a verified authorization receipt bound to exact repo/commit/protocol/manifest/action/approver/expiry/single-use nonce.

## 2. Findings driving this spec (from Stage 20.36)
- B-01: `run_campaign2.py` defines `_rsix_guard()` but never calls it.
- B-02: `run_rsix.py` calls `require_governance_context()` but guard only blocks when `RSIX_REQUIRE_GOVERNANCE=1` (default off).
- B-03: env-var gate manipulable; not authorization.
- B-07/B-08: receipt schema lacks commit/protocol/code-manifest/campaign binding; nonce replay protection is in-memory only.

## 3. Proposed changes (NOT APPLIED)

### 3.1 `governance/guard.py` (harden default)
**Current:** blocks only if `RSIX_REQUIRE_GOVERNANCE=1`.
**Proposed:** fail-closed by default for protected actions.
- `require_governance_context(action, *, receipt_path_env="RSIX_AUTH_RECEIPT", allow_legacy_env="RSIX_ALLOW_UNGUARDED_LEGACY")`
- Default: DENY unless a valid receipt path is provided and verifies.
- `RSIX_ALLOW_UNGUARDED_LEGACY=1` may only be honored for explicitly whitelisted non-confirmatory dev actions AND must emit a loud audit warning + ledger entry "UNGUARDED_LEGACY_OVERRIDE" (never for confirmatory action types). Default false.
- Remove/disable `RSIX_REQUIRE_GOVERNANCE` as the sole control (keep backward compat only as deny-if-missing, not allow-if-missing).
- Check: receipt file exists, parses, signature verifies, commit matches HEAD, protocol/manifest hashes match, action type matches, not expired, nonce unused.

### 3.2 New `governance/campaign_receipt.py` (schema + verification)
Canonical JSON schema `cain42.campaign_auth_receipt.v1` fields:
- receipt_id (uuid), campaign_id, action_type (enum: dev_run, confirmatory_so2_run, compounding_run, replay_verify, publication_package — explicit)
- repo, commit (40-hex), branch (optional), worktree_clean_required (bool)
- protocol_path, protocol_sha256
- code_manifest_sha256 (sha256 of canonical sorted "path sha256" lines for protected files)
- parameters (bounded), resource_limits
- approver_id, approver_pubkey_hex, signature (Ed25519 over canonical body)
- issued_at, expires_at, single_use_nonce, ledger_anchor
Functions: `canonicalize()`, `receipt_hash()`, `verify_signature()`, `verify_binding(repo_root, action, entrypoint)`, `load_trusted_approver_roots()`.

### 3.3 `governance/gateway.py` (extend)
- Add `authorize_campaign(receipt, *, action_type, entrypoint, repo_root, protocol_path, manifest_paths)` returning verified context or raising AuthorizationError.
- Bind commit (`git rev-parse HEAD`), protocol hash, code manifest hash, action type, entrypoint allowlist.
- Durable nonce store (append-only JSONL/ledger) instead of in-memory only.
- Deny on unreadable trust roots/revocation/ledger.
- Emit signed execution receipt on start/end/abort/deny.

### 3.4 `run_campaign2.py` (wire guard) — minimal diff
At top-level before `main()` side effects / at start of `main()`:
```python
def main(outdir: Path):
    from governance.guard import require_governance_context
    require_governance_context(
        action="campaign2_run",
        action_type="dev_run",  # confirmatory requires explicit confirmatory_so2_run receipt
        entrypoint="run_campaign2.py",
    )
    ...
```
Remove ineffective unused `_rsix_guard()` or make it call the hardened guard. No execution without verified receipt.

### 3.5 `run_rsix.py` (wire guard)
At start of `run_all()` (already has guard call) — upgrade to hardened call:
```python
def run_all(outdir: Path):
    from governance.guard import require_governance_context
    require_governance_context(
        action="rsix_g0_g5_run",
        action_type="dev_run",
        entrypoint="run_rsix.py",
    )
    ...
```

### 3.6 Future-proof entrypoint policy
Add `governance/protected_entrypoints.json` listing protected scripts/functions and allowed action types. Any new `run_campaign*.py` must be registered and gateway-bound before use.

### 3.7 Tests (required before merge)
Add/extend `tests_governance/`:
- T1 direct run_campaign2 without receipt => DENY (exit nonzero, no artifacts).
- T2 direct run_rsix without receipt => DENY.
- T3 valid receipt but wrong commit => DENY.
- T4 wrong protocol hash / tampered protocol => DENY.
- T5 wrong code manifest hash => DENY.
- T6 expired receipt => DENY.
- T7 replayed nonce => DENY (durable across process).
- T8 wrong action type (dev receipt used for confirmatory) => DENY.
- T9 wrong entrypoint/campaign_id => DENY.
- T10 untrusted approver / bad signature => DENY.
- T11 missing/unreadable revocation/ledger/trust roots => DENY (fail closed).
- T12 valid receipt => ALLOW only the bound action; execution receipt emitted.
- T13 RSIX_ALLOW_UNGUARDED_LEGACY ignored for confirmatory action types.
- T14 direct import/call path still blocked by guarded function (where feasible).

### 3.8 Non-goals / limits
- Does not provide OS-level sandbox or HSM key custody.
- Does not prevent a same-user attacker from editing code before manifest check unless manifest is anchored to signed trusted commit in immutable environment.
- Does not authorize any campaign run.

## 4. Acceptance criteria
- Default invocation of `run_campaign2.py` and `run_rsix.py` fails closed with clear DENY reason.
- Only gateway-verified receipt with matching commit/protocol/manifest/action/entrypoint/nonce/expiry allows execution.
- All T1-T14 pass.
- Existing governed_runner tests still pass.
- Independent verifier can verify execution receipt offline.

## 5. Rollback
Revert commit (code-only). No frozen evidence touched. Any issued test receipts marked revoked.

## 6. Required authorization to apply
Signed CAIN-42 receipt/approval specifying: repo, base commit, patch scope (files above), action_type=`code_change_governance_binding`, approver identity/signature, expiry, single-use nonce. Separate authorization required for any subsequent dev/confirmatory run.

## 7. Recommended apply order
1. Add receipt schema + verifier + durable nonce store (I1/I3).
2. Harden guard default (I2).
3. Wire entrypoints (I2).
4. Add tests (I5).
5. Dry-run with test key on non-confirmatory dev action only (I6, separately authorized).

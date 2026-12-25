# RSIX Authorization V2 Security Report (Partial)

Status: PARTIAL. Date: 2026-12-25.

## Implemented controls
- Default-deny guard for run_campaign2.py / run_rsix.py (no receipt => BLOCKED).
- Receipt verification helper in guard supports: schema, required fields, Ed25519 signature, trusted approver pubkey (when provided), action type, entrypoint allowlist, expiry, issued-at sanity, commit SHA binding, clean-worktree requirement, protocol SHA-256 binding, code-manifest SHA-256 binding.
- Gateway durable nonce persistence (`used_nonces.json`) with fail-closed unreadable-state handling.
- Existing gateway checks retained: signature, trust root, expiry, revocation, payload hash, action/target binding, permission, in-memory+durable nonce.

## Gaps (v2 spec not fully met)
- No standalone `rsix.campaign_authorization.v2` / `rsix.campaign_receipt.v2` schema files published as canonical JSON schema artifacts (design exists; code partial).
- No standalone `verification/campaign_receipt_verifier.py`.
- Commit/protocol/manifest binding not enforced by existing gateway receipt schema (`cain42.rsix.receipt.v1`) used by governed_runner; only by new guard helper for campaign receipts.
- No atomic single-use consumption across distributed workers (local file atomic replace only).
- No separate-host witness / co-signing.
- No OS-level isolation.

## Risk assessment
- Accidental direct execution of guarded scripts: materially reduced (fail-closed).
- Same-user adversarial bypass: still possible (code mutable, no OS sandbox).
- Replay across restarts: reduced by durable nonce file (local).

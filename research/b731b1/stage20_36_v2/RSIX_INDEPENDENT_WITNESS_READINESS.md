# RSIX Independent Witness Readiness

Status: DESIGN ONLY — NOT PROVISIONED. Date: 2026-12-25.

## Current state
- Approver/governor keys in governed demo are local test keys generated on-host.
- No off-host Ed25519 approver key provisioned.
- No separate-host witness provisioned.
- No witness co-signing implemented.
- No production key rotation/revocation ceremony executed.

## Required for independent trust separation (not done)
1. Generate Ed25519 approver key off-host (HSM or offline machine); publish public key only.
2. Provision separate-host witness with independent key and log mirror.
3. Require approver signature + witness co-signature for confirmatory campaign receipts.
4. Implement key rotation and revocation ledger (signed revocation events).
5. Recovery procedure: revoke compromised key, freeze campaigns, re-verify ledger, reissue trust roots.
6. Audit-log preservation: append-only off-host mirror + hash checkpoints.

## Claim boundary
Independent trust separation MUST NOT be claimed until separate-host arrangement is actually provisioned and verified with evidence.

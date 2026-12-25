# GitHub-wide RSI-X Publication Report

## Canonical (authoritative)
- Repo: https://github.com/cainstudio/cain-42-rsi-x
- Branch: `audit/stage20.14-local-hardening`
- Pinned commit: `f2698b8097ef81dc9fcaf2b81dc0e85ee633414a`
- URL: https://github.com/cainstudio/cain-42-rsi-x/tree/audit/stage20.14-local-hardening
- CI (all SUCCESS on pinned commit): verify-evidence 51668166295, evidence-registry-validation 51668166482, pinned-release-evidence 51668166300

## What was published (canonical)
- Hardened closed-loop execution boundary (sandbox + worker + bwrap + seccomp deny-list + NO_NEW_PRIVS + uid/gid 65534 + mandatory fail-closed isolation gate)
- Execution receipt schema/hash + offline receipt verifier
- 56-case adversarial matrix (local, executable)
- Claim registry + investor evidence manifest (commit/hash bound)
- Research/scientist bundle + access policy
- Verification reports / SHA256SUMS

## Related repos (cross-reference recommended; not modified)
- https://github.com/cainstudio/cain43-rsi-improver-001 (B_direct_rsi_dependency) — PATCH_PREPARED_NOT_PUSHED
- https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW (D_public_research_disclosure) — PATCH_PREPARED_NOT_PUSHED
- https://github.com/cainstudio/cainstudio (D_public_research_disclosure) — PATCH_PREPARED_NOT_PUSHED
- https://github.com/cainstudio/cain-42-agi-rsi-portal (D_public_research_disclosure) — PATCH_PREPARED_NOT_PUSHED
- https://github.com/cainstudio/cain-42-independent-review (C_verification_dependency) — PATCH_PREPARED_NOT_PUSHED
- https://github.com/cainstudio/cain42-mcpgate-core (B_governance_enforcement_dependency) — PATCH_PREPARED_NOT_PUSHED
- https://github.com/cainstudio/cain-42-mcpgate (B_governance_enforcement_dependency) — PATCH_PREPARED_NOT_PUSHED

## Not modified
- 41 other org repos not materially related to this RSI-X evidence increment (no spam/overwrite).

## Limitations
- External cryptographic trust anchor: NOT ESTABLISHED.
- Grokbot Scan 10 (2026-12-24, external AI auditor): C1 reproducibility CERTIFIED, C2 evidence/release integrity CERTIFIED (scope-limited; audited commits only; this branch not covered). C3/Overall NOT CERTIFIED. Signatures NOT VERIFIED BY CAIN.
- Independent external security audit of this branch: NOT PERFORMED.
- Scientific RSI / AGI / Level E: NOT ESTABLISHED. Independent external scientific replications: 0.

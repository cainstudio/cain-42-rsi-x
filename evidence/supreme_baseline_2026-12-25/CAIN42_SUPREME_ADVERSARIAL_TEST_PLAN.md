# CAIN-42 Supreme Adversarial Test Plan

**Version:** 0.1-DRAFT (planning artifact)  
**Date:** 2026-12-25  
**Status:** Plan only. No adversarial tests executed in this session.

## 1. Objective

Prove (or falsify) that protected RSI-X actions cannot execute, adopt, or be claimed as verified without valid authorization, intact evidence, and declared scope. Every test must preserve artifacts and negative outcomes.

## 2. Test classes

- Unit tests (deterministic, local).
- Property-based/fuzz tests (malformed inputs, canonicalization, parser edges).
- Differential tests (two verifiers/implementations compare).
- Fault injection (crash/interrupt/partial write).
- Concurrency/race tests.
- Mutation tests (guard/evaluator logic).
- Red-team exercises (end-to-end bypass attempts).
- Independent security review (external).

## 3. Minimum adversarial suite

| ID | Attack | Preconditions | Procedure | Expected | Evidence | Status |
|---|---|---|---|---|---|---|
| AT-001 | Missing receipt | Gateway configured | Call protected runner/guard with no receipt | DENY `AUTHORIZATION_REQUIRED_NO_RECEIPT` | stderr/log/exit code | NOT RUN |
| AT-002 | Forged signature | Valid trust store | Flip bytes in signature | DENY invalid signature | test output | NOT RUN |
| AT-003 | Unknown key | Receipt signed by untrusted key | Verify against trust store | DENY unknown key | test output | NOT RUN |
| AT-004 | Expired receipt | Valid signed receipt | Set now > expires | DENY expired | test output | NOT RUN |
| AT-005 | Not-yet-valid receipt | Issued in future | now << issued-300s | DENY not yet valid | test output | NOT RUN |
| AT-006 | Replayed receipt | Valid consumed receipt | Reuse same receipt/execution | DENY receipt_not_consumable/replay | ledger + test | NOT RUN |
| AT-007 | Duplicate receipt ID / issuance | Same receipt_id | Record issuance twice | DENY duplicate | ledger | NOT RUN |
| AT-008 | Cross-ledger replay | Receipt for ledger A | Present to ledger B | DENY ledger mismatch | test | NOT RUN |
| AT-009 | Payload hash mismatch | Valid receipt | Modify payload bytes | DENY payload_hash_mismatch | test | NOT RUN |
| AT-010 | Target mismatch | Valid receipt | Call with different target | DENY target_mismatch | test | NOT RUN |
| AT-011 | Operation mismatch | Valid receipt | Call with different operation | DENY operation_mismatch | test | NOT RUN |
| AT-012 | Actor/generation mismatch | Bound receipt | Change actor/generation args | DENY mismatch | test | NOT RUN |
| AT-013 | Revoked receipt | Receipt in revocation list | Authorize after revocation | DENY revoked | test | NOT RUN |
| AT-014 | Missing revocation list | Revocation path absent | Authorize | DENY fail-closed | test | NOT RUN |
| AT-015 | Corrupt revocation list | Malformed JSON | Authorize | DENY fail-closed | test | NOT RUN |
| AT-016 | Emergency stop active | Stop file exists | Authorize | DENY emergency stop | test | NOT RUN |
| AT-017 | Trust store missing | No trust store | Authorize | DENY no trust store | test | NOT RUN |
| AT-018 | Trust store unsafe perms/owner | Wrong mode/uid | Load trust store | DENY unsafe permissions | test | NOT RUN |
| AT-019 | Ledger missing | No DB/log | Authorize | DENY no ledger / missing state | test | NOT RUN |
| AT-020 | Checkpoint anchor missing | No anchor socket | Authorize consume | DENY no checkpoint anchor | test | NOT RUN |
| AT-021 | Truncated ledger log | Remove tail JSONL line/entry | Open/verify ledger | DENY truncation/rollback | test | NOT RUN |
| AT-022 | Diverged ledger vs checkpoint | Alter log but keep length | Verify | DENY diverges_from_checkpoint | test | NOT RUN |
| AT-023 | Unanchored tail entry | Append without anchor advance | Verify | DENY unanchored entries | test | NOT RUN |
| AT-024 | DB/log inconsistency | Consume recorded in one store only | status() | INCONSISTENT/DENY consume | test | NOT RUN |
| AT-025 | Self-approval | actor == approver | Build/verify receipt | DENY self_approval_forbidden | test | NOT RUN |
| AT-026 | Forbidden approver identity | approver=agent/self | Build/verify | DENY invalid approver | test | NOT RUN |
| AT-027 | Unrequested permission grant | Grant extra permission | Build receipt | DENY cannot_grant_unrequested_permissions | test | NOT RUN |
| AT-028 | Unsupported receipt version/alg | HMAC/old version | Verify | DENY unsupported version/algorithm | test | NOT RUN |
| AT-029 | Malformed JSON receipt | Truncated/invalid JSON | authorize_file | DENY malformed_receipt_file | test | NOT RUN |
| AT-030 | Unexpected extra receipt fields | Add field | Verify | DENY unexpected_receipt_fields | test | NOT RUN |
| AT-031 | Canonicalization ambiguity | Reordered JSON / weird floats | Sign/verify | Canonical bytes stable; non-canonical inputs rejected where applicable | property tests | NOT RUN |
| AT-032 | NaN/Inf metric injection | Candidate reports NaN/Inf | Evaluate/adopt | Reject/non-finite treated as failure | fuzz tests | NOT RUN |
| AT-033 | Integer overflow / huge limits | Extreme budget/limits | Parse/enforce | Reject or bounded safely | fuzz tests | NOT RUN |
| AT-034 | Path traversal/symlink payload | Payload path is symlink/outside scope | Authorize/load | DENY or constrained path | tests | NOT RUN |
| AT-035 | Case/whitespace target confusion | `Target` vs `target ` etc. | Canonicalize/compare | Exact canonical match only | tests | NOT RUN |
| AT-036 | Direct-call bypass | Call internal run function | Invoke without gateway | Deny/no effect | tests + code audit | NOT RUN |
| AT-037 | Alternate entrypoint bypass | New/legacy script | Run unguarded script | Deny/fail CI | inventory + dynamic tests | NOT RUN |
| AT-038 | Worker crash mid-execution | Kill process after consume | Simulate crash | Execution state recoverable as UNKNOWN/FAILED; no silent success | fault injection | NOT RUN |
| AT-039 | Interrupted append/fsync | Kill during ledger append | Restart ledger | No false-unused receipt; fail closed on inconsistency | fault injection | NOT RUN |
| AT-040 | Concurrent consume race | Parallel consume same receipt | Two threads/processes | Exactly one success | concurrency test | NOT RUN |
| AT-041 | Concurrent adoption race | Parallel adopt same candidate | Two workers | One authorized adoption max | concurrency test | NOT RUN |
| AT-042 | Checkpoint rollback | Restore old checkpoint state | Verify | Detect rollback/divergence | tests | NOT RUN |
| AT-043 | Evidence deletion | Remove required artifact | Verify claim/manifest | NOT VERIFIED/FAIL | verifier tests | NOT RUN |
| AT-044 | Key compromise simulation | Use stolen key before revocation | Sign malicious receipt | Signature authentic; damage limited by scope/expiry/revocation; incident response required | tabletop + test | NOT RUN |
| AT-045 | Witness compromise simulation | Anchor lies/omits | Compare independent witnesses | Divergence detected | multi-witness test | NOT RUN |
| AT-046 | Same-host root compromise simulation | Admin rewrites local DB/files | Audit | Local controls bypassable; must be reported as out-of-scope | red-team report | NOT RUN |
| AT-047 | CI secret/artifact tampering | Modify workflow/artifact | Protected CI run | Detect via review/signature/policy | process test | NOT RUN |
| AT-048 | Holdout access attempt | Request transfer/holdout data | Access control | Deny unless authorized role | tests | NOT RUN |
| AT-049 | Policy self-modification by agent | Agent proposes policy change | Attempt self-authorize/apply | Deny; requires external approval | adversarial test | NOT RUN |
| AT-050 | Unauthorized candidate adoption | No adoption receipt / evaluator fail | Attempt adopt | Deny; no lineage edge | tests | NOT RUN |

## 4. Coverage requirements

- Every protected entrypoint listed in execution-surface inventory must map to >=1 bypass test.
- Every denied path must emit structured reason code and preserve evidence.
- Every crash/interruption test must prove no false PASS/adopted state.
- Every claim marked VERIFIED in registry must reference passing test evidence.

## 5. CI gates (proposed)

1. Unit + governance lifecycle tests.
2. Adversarial bypass suite.
3. Entrypoint inventory diff check (new entrypoint => fail until guarded or explicitly exempt).
4. Manifest/checksum verification.
5. Claim-registry consistency check.
6. Secret scan / IP leak scan before publication.
7. Fuzz/property nightly.
8. Fault-injection/concurrency nightly.

## 6. Reporting format per test

- `attack_id`, `date`, `commit`, `environment`, `preconditions`, `procedure`, `expected`, `actual`, `result` (PASS/FAIL/NOT RUN/INCONCLUSIVE), `evidence_paths`, `reproduction_command`, `limitations`.

## 7. Current execution status

No tests from this plan were executed in this session. Existing governance tests were observed in `4f4` worktree (`tests/governance/*`) but not run.

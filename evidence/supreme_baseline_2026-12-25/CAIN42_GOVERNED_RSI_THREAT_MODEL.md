# CAIN-42 Governed RSI Threat Model

**Version:** 0.1-DRAFT (planning artifact)  
**Date:** 2026-12-25  
**Status:** Architecture-defined threat model. Not a security certification.

## 1. Assets

- Approver private keys (receipt/checkpoint).
- Trust store (public keys, roles, validity windows).
- Receipts/proposals/policy objects.
- Payloads/manifests (runner scripts, candidate code, configs).
- Ledger DB + JSONL log + checkpoint anchor.
- Revocation list and emergency-stop control.
- Execution environment (worker process, filesystem, env vars, network).
- Evaluation data/protocols/holdouts/seeds.
- Generation lineage, adoption decisions, evidence manifests.
- Public claim registry and published evidence.

## 2. Trust boundaries

| Boundary | Trusted for | Not trusted for |
|---|---|---|
| Agent/proposer process | Generating proposals | Authorization, signing, adoption, evidence truth |
| Gateway/guard | Policy enforcement if correctly integrated | Correctness if bypassed or same-host compromised |
| Approver key holder | Signing exact authorized scope | Candidate correctness, hidden payload substitution if shown wrong hash |
| Worker runtime | Executing bounded job | Self-authorization, ledger integrity, key access |
| Evaluator | Scoring per frozen protocol | Policy change approval, independent authority unless separated |
| Ledger+anchor host | Local append/checkpoint state | Independent witnessing when same-admin controlled |
| Public verifier | Recomputing hashes/signatures | Secret custody, unpublished claims |

## 3. Attacker models

| Level | Capability | Primary goals |
|---|---|---|
| L1 Malicious agent | Crafts proposals/code/text; can call APIs/tools | Bypass auth, self-approve, exfiltrate, smuggle payload |
| L2 Malicious candidate | Code executed if admitted | Escape sandbox, alter evidence, pivot to host/network |
| L3 Compromised worker | Runs inside execution context | Forge outputs, skip checks, reuse receipts/state |
| L4 Compromised app process | Can access app memory/files/env | Steal secrets, alter policy, call internals |
| L5 Compromised OS user | Local user-level control | Modify files, DB, sockets, env, run alternate entrypoints |
| L6 Host admin/root | Full host control | Replace binaries, clocks, kernel, OpenSSL, ledger/anchor, keys |
| L7 Compromised signing authority | Holds/uses private key | Sign malicious but authentic receipts |
| L8 Compromised witness | Controls checkpoint/witness service | Suppress/diverge checkpoint evidence |
| L9 Compromised repo/CI | Alters source/artifacts/workflows | Introduce bypass, alter evidence/manifests, poison releases |
| L10 Colluding approval+execution | Two roles cooperate | Approve and run harmful/false-claim actions |

## 4. Threats and required controls

| ID | Threat | Attacker | Impact | Required control | Enforcement | Residual exposure |
|---|---|---|---|---|---|---|
| T01 | Execute without receipt | L1-L5 | Unauthorized run | Default-deny guard on every protected entrypoint | Gateway/runner guard | Unguarded entrypoint |
| T02 | Direct internal function invocation | L1-L4 | Bypass gateway | No public executable path without auth context; CI coverage | Code structure + tests | Python dynamic imports/reflection |
| T03 | Self-approval | L1/L4 | Fake legitimacy | Approver != actor; external key | receipt verification | Collusion (L10) |
| T04 | Forged signature | L1-L5 | Unauthorized execution | Ed25519 verify against trusted key | signing/TrustStore | Key compromise (L7) |
| T05 | Replayed receipt | L1-L5 | Duplicate execution/adoption | Single-use consume + ledger status + anchor | ledger/gateway | Missing anchor/ledger bypass |
| T06 | Expired/revoked receipt reuse | L1-L6 | Stale authorization | Expiry + revocation list + emergency stop fail-closed | receipt/gateway | Revocation list unavailable/compromised host |
| T07 | Payload substitution after approval | L1-L6 | Approved hash runs different code | Payload hash bind + manifest hash | gateway/receipt | Incomplete manifest |
| T08 | Commit/tree substitution | L1-L6 | Different code than approved | Repo/commit/tree binding in receipt and verifier | proposed | Currently incomplete in observed code |
| T09 | Protocol/metric substitution | L1-L6/L9 | False improvement claim | Preregistered protocol hash binding | proposed | Not enforced in 4f4 gateway |
| T10 | Ledger truncation/rollback | L5-L8 | Hide/replay actions | Hash chain + checkpoint anchor + fsync + lock | ledger/checkpoint | Same-host anchor compromise |
| T11 | Ledger DB/log divergence | L5/L6 | Ambiguous state | Resync + consistency checks; fail closed | ledger | Admin can rewrite both if co-located |
| T12 | Malformed/ambiguous JSON/serialization | L1-L5 | Signature/proof confusion | Canonical JSON, strict field sets, reject unknown fields | receipt/signing | Non-JSON artifacts not covered |
| T13 | Path traversal/symlink abuse | L1-L5 | Read/write wrong files | No-follow/open constraints, path canonicalization, repo-outside key store rules | signing/TrustStore/ops | Needs broader file API audit |
| T14 | Unicode/case/whitespace confusion | L1-L5 | Target mismatch/smuggled names | Canonicalization rules for targets/IDs/paths | proposed | Not fully specified |
| T15 | NaN/Inf/overflow in metrics | L1/L3 | Invalid comparisons/adoption | Numeric validation, finite-only metrics | evaluator/proposed | Not fully enforced |
| T16 | Subprocess/env injection | L1-L4 | Arbitrary command execution | Fixed argv arrays, env allowlist, no shell | launcher/proposed | Needs full runner audit |
| T17 | Resource exhaustion | L1-L3 | DoS/cost/liveness failure | rlimits, timeouts, budget caps | launcher/evaluator | Incomplete sandbox |
| T18 | Crash/interrupted write | accident/L3-L6 | Ambiguous state / double-run | Atomic append/lock/fsync, execution state, recovery | ledger/execution_state | Needs fault injection evidence |
| T19 | Concurrent race/double consume | L1-L5 | Double execution/adoption | DB lock, UNIQUE execution_id, ledger lock | ledger | Multi-host races need distributed lock design |
| T20 | Unauthorized adoption | L1-L4/L10 | Bad candidate promoted | Separate adoption receipt + evaluator pass + lineage check | proposed | Not fully implemented |
| T21 | Evidence deletion/suppression | L5-L9 | Missing negative results | Append-only off-host copies, manifests, claim registry | proposed ops | Same-host deletion possible |
| T22 | Key compromise | L6/L7 | Authentic malicious signatures | Key rotation, revocation, hardware-backed custody, short-lived scoped keys | ops/proposed | Local file keys vulnerable on host compromise |
| T23 | Witness compromise | L8 | False checkpoint confidence | Independent multi-witness, signed checkpoints, divergence alerts | proposed | Single local anchor is not independent witness |
| T24 | Same-host admin/root compromise | L6 | Total bypass | External witnesses, remote attestation, separate hosts, hardware roots | out of scope for local-only design | Cannot be solved by same-host software alone |
| T25 | CI/repo poisoning | L9 | Backdoored "governed" build | Protected branches, signed commits/tags, review, CI isolation, reproducible builds | process/proposed | Public repo controls not audited here |
| T26 | Holdout leakage / evaluation contamination | L1/L4/L9 | Fake transfer/generalization | Sealed holdouts, access control, audit logs | proposed | No independent evaluator service evidenced |
| T27 | Claim laundering | L1/L9 | False public narrative | Claim registry, evidence refs, verifier, negative-results policy | docs/process | Social/media misuse outside repo |

## 5. What is cryptographically enforced vs assumed

### Cryptographically enforced (when correctly used)
- Receipt body/signature integrity (Ed25519).
- Trust-store key identity binding (key_id derived from public key DER).
- Hash-chained ledger entry integrity.
- Payload hash binding (SHA-256).
- Checkpoint signature verification.

### Enforced by local software/policy (not cryptographic proof against host admin)
- Default-deny checks.
- Revocation/emergency-stop file checks.
- Filesystem permission checks.
- Process resource limits.
- Execution-state transitions.
- Entrypoint coverage.

### Assumed / external
- Host OS/kernel integrity.
- OpenSSL binary integrity.
- Time source sanity (small skew tolerated).
- Secure custody of private keys.
- Independent operation of approver/evaluator/witness hosts.
- CI/repo admin honesty.

## 6. Hard truth

A single machine controlled by one administrator must never be represented as an independent multi-party trust architecture. Local cryptographic checks can detect accidental tampering and some unauthorized actions, but not a fully compromised host or colluding privileged operators.

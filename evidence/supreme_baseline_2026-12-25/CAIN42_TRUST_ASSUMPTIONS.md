# CAIN-42 Trust Assumptions

**Version:** 0.1-DRAFT  
**Date:** 2026-12-25

## 1. Security-significant assumptions

| ID | Assumption | If false | Mitigation |
|---|---|---|---|
| TA-01 | OpenSSL binary and OS crypto primitives are trustworthy | Signature verification/signing can be subverted | Pin/verify packages, reproduce on independent hosts, consider library-based impl with tests |
| TA-02 | Private signing keys are generated/stored outside repo and inaccessible to agent/worker | Forged "authorized" receipts | Hardware-backed keys, separate host, least privilege, rotation/revocation |
| TA-03 | Trust store file is authentic, permission-safe, and admin-controlled | Untrusted keys accepted or trusted keys removed | Signed trust-store distribution, witness checks, immutable storage |
| TA-04 | Revocation list and emergency-stop controls are available and monitored | Revoked/stopped actions may be mishandled (or operations blocked) | Fail-closed already for missing/corrupt revocation list; ops monitoring |
| TA-05 | Ledger DB/log/checkpoint anchor are on trusted storage and operated correctly | Truncation/rollback/confusion possible | Off-host witness, remote immutable copies, multi-party checkpointing |
| TA-06 | Host clock is approximately correct | Expired/future receipts mishandled | NTP attestation, small skew window, logged time sources |
| TA-07 | Runner/worker environment enforces isolation (fs/net/process/resource) | Data exfiltration, bypass, corruption | Container/VM/seccomp/namespaces, egress deny, readonly mounts |
| TA-08 | All protected entrypoints are routed through gateway/guards | Unguarded execution | Entrypoint inventory, CI gate, dynamic tests |
| TA-09 | Evaluator and adoption authority are independent of proposer/worker | Self-certification | Separate identities/keys/hosts/services |
| TA-10 | Public manifests include all claim-relevant artifacts | Hidden evidence gaps | Completeness schema, verifier fail-closed |
| TA-11 | Human operators do not publish claims without registry evidence | Claim laundering | Release checklist, CI claim linting |
| TA-12 | Same-host admin is not the adversary for "independent" claims | Total local compromise | Do not make independence claims for same-host setups; use external witnesses |

## 2. Explicit non-assumptions (must not be assumed)

- A scanner reporting zero open entrypoints means no entrypoints exist.
- A local PASS means independent replication.
- A signature means the payload is safe or correct.
- A consumed receipt means the real-world effect was intended/safe.
- Same-host separation means independent multi-party trust.
- A synthetic benchmark gain means AGI/compounding.

## 3. Minimum for "operationally separated" claim

Would require evidence of: distinct key custodians, distinct hosts/services for approval/execution/evaluation/witness, audited access controls, independent logs, and a red-team test proving no single operator can unilaterally authorize+execute+adopt+attest.

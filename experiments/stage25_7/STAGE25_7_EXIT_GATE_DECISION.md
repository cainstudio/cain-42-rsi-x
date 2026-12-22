# STAGE25_7 Governance Exit Gate Decision

Decision: **GOVERNANCE_EXIT_GATE: NOT PASS**

## Criteria
- A. Crash-recovery lifecycle tests pass: **PARTIAL/NOT RUN** (limited race smokes only; no full SIGKILL lifecycle injection matrix with durable recovery proof).
- B. Synchronized revocation/expiration semantics pass: **PARTIAL** (scoped races passed; no full deterministic barrier linearization matrix).
- C. Required OS resource restrictions integrated into canonical governed launcher and demonstrated under adversarial workloads: **PARTIAL/NOT_ENFORCED** (wall-clock/CPU/fsize demonstrated in isolation; nproc not enforced; memory/disk/network/API not proven; not integrated into canonical launcher).
- D. Bounded protected execution paths reconciled with no unresolved critical bypass: **PARTIAL** (targeted inventory; legacy duplicated but fail-closed; unresolved dynamic paths remain).
- E. Independent verifier semantic/supported cryptographic tests pass: **PARTIAL** (18/18 fixtures; anchor crypto/merkle/mutation gaps remain).
- F. Final-commit fresh-clone reproduction passes: **NOT RUN** for 93ea681 (last local clean-clone was 7314d31).
- G. Preregistration provenance discrepancy documented without changing frozen evidence: **PASS**.

## Consequence
Scientific diagnostic/G0-G3 campaign remains **BLOCKED** by governance exit gate. No criteria waived.

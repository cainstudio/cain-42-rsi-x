# CAIN-42 RSI-X — Stage 42 Roadmap (Evidence-Driven)

Status: PROPOSED — NOT FROZEN — NOT AUTHORIZED.  
Canonical baseline: `stage19-full-rsi-closure-2026-12-22 @ 22706b7` (verify remote before execution).  
Rule: no stage is complete because code exists or tests pass; each exit gate requires evidence artifacts + independent verification where specified.

## Current measured baseline (not closure)
- Governance: HMAC-SHA256 receipt/gateway/ledger/Merkle primitives implemented; 25/25 local governance/adversarial tests PASS; 6 active runners fail-closed on missing receipt; import+call of guarded main() blocked. (VERIFIED local)
- Integrity: offline verifier PASS (65/0), tamper PASS, local clean-clone smoke PASS. (VERIFIED local)
- Science: solver improvement on synthetic G0-G10 observed historically; second-order improver improvement NOT SUPPORTED (C2/C3 inconclusive/random-range); causal inheritance NOT ESTABLISHED; repeated recursion NOT ESTABLISHED; external replication NOT ESTABLISHED. (PARTIALLY SUPPORTED / NOT SUPPORTED)

## Roadmap (dependency-ordered)

| Stage | Objective | Prereqs | Required implementation/experiments | Exit gate (all required) | Does NOT establish |
|---|---|---|---|---|---|
| 4F.14 | Function-level inventory + canonical op boundary design | 4F.13 | Function-level protected-op inventory; canonical decorator/context for protected ops; direct-import bypass suite for internal functions; standalone verifier script | Inventory published; bypass tests for guarded ops PASS; no known unauthorized execution in audited scope; verifier accepts valid fixture/rejects tampered fixture | System-wide enforcement, OS isolation, external replication, RSI closure |
| 4F.15 | Operation-level enforcement coverage | 4F.14 | Apply op-level guard to all in-scope protected state-mutation/promotion/evidence-write functions; block legacy unguarded paths or quarantine | 100% in-scope protected functions guarded or explicitly quarantined; direct-call/import/alias tests PASS; no DETECTED-ONLY for critical bypasses | Same-user OS bypass resistance, HSM/KMS |
| 4F.16 | Governance-change control plane | 4F.15 | Separate governance-change receipts/workflow; trust-root rotation/revocation; rollback; emergency stop drills; policy digest/version enforcement | Governance self-modification attempts blocked/require independent approval; rotation/revocation/recovery tests PASS | Independent human/quorum service unless implemented |
| 4F.17 | Key custody & execution isolation | 4F.16 | Signing service or OS-user/process/container isolation; least privilege; key not readable by improver process | Isolation tests prove improver cannot read/use signing key; unauthorized signing blocked; limitations documented | External KMS/HSM unless actually integrated |
| 4F.18 | External witnessing & independent governance verifier | 4F.17 | External checkpoint/witness for Merkle roots; standalone verifier (no gateway imports) reconstructs proposal→receipt→execution→ledger→merkle | Verifier passes on real campaign; tampered/missing/truncated evidence rejected; external checkpoint verified | External replication of science |
| 4F.19 | Governed end-to-end RSI campaign (bounded) | 4F.18 | Real preregistered campaign: proposal→receipt→execution→eval→adopt/reject; resource limits enforced; unauthorized op blocked before mutation | Complete campaign evidence package; independent verifier PASS; no unauthorized protected mutation | Improver improvement or RSI closure |
| 4F.20 | Solver improvement under governance | 4F.19 | Preregistered matched-compute solver comparisons across >=2 generations; independent scoring; raw-data recompute | Pre-registered primary endpoint met or explicitly NOT SUPPORTED; CI/uncertainty reported; no leakage | Improver improvement |
| 4F.21 | Improver-improvement protocol (frozen) | 4F.20 | Frozen protocol comparing G0/G1/G2 improvers on identical frozen target states; equal compute/opportunity; smallest effect size; multiplicity correction | Protocol frozen before run; dry-run verifier PASS; authorization receipts issued | Positive result |
| 4F.22 | Improver-improvement experiment | 4F.21 | Execute 4F.21; independent rescoring; holdout/frozen targets | Primary endpoint supported or NOT SUPPORTED with full evidence; no post-hoc threshold changes | Causal inheritance |
| 4F.23 | Causal inheritance ablations | 4F.22 | Remove inherited code/hypotheses/search/selection/meta-mechanisms under matched budgets; compare | Causal contribution estimated with uncertainty; non-contributing mechanisms labeled NOT SUPPORTED | Repeated recursion |
| 4F.24 | Repeated recursion (multi-generation) | 4F.23 | >=3 successive governed generations; repeated improver advantage tested; rollback on harmful inheritance | Preregistered repeated-improvement criterion met across generations/lineages or NOT SUPPORTED | Transfer/generalization |
| 4F.25 | Multi-lineage robustness | 4F.24 | Independent seeds/lineages; sensitivity analysis; failure preservation | Effect persists across preregistered lineages or labeled PARTIALLY SUPPORTED/NOT SUPPORTED | External replication |
| 4F.26 | Transfer beyond synthetic tasks | 4F.25 | New unseen task families/domains; frozen holdouts; bounded real-world tasks where authorized | Transfer endpoint met with independent eval or NOT SUPPORTED; governance preserved | AGI/indefinite RSI |
| 4F.27 | Independent external verification package | 4F.26 | Anonymous package, standalone verifier, raw data, manifests, reproduction instructions | Third-party can run verifier/recompute without privileged access (REPRODUCED) | Scientific replication of experiments |
| 4F.28 | External scientific replication | 4F.27 | Unrelated team reruns preregistered experiments | Independent replication report matches/contradicts claims; discrepancies published | Historical priority |
| 4F.29-4F.41 | Hardening/scale/transfer/replication extensions | prior stage gates | Only as required by evidence gaps (security, isolation, generalization, efficiency, governance audits) | Each has frozen gate; no skipped prereqs | Any claim beyond gate evidence |
| 4F.42 (Stage 42) | Bounded, governed, independently replicated recursive self-improvement claim | 4F.28+ all required gates | Meets frozen Stage 42 scientific definition (below) | All Stage 42 criteria pass with published evidence and independent replication | AGI, indefinite RSI, universal transfer, historical-first claim without priority review |

## Stage 42 scientific definition (must be frozen before claim)

Stage 42 may be claimed only for a **bounded** result: "a reproducible, independently verified, cryptographically governed system demonstrated solver improvement, improver improvement, and causally supported inherited recursive improvement across preregistered generations/lineages on declared task families under enforced governance." It does **not** claim AGI or indefinite self-improvement.

Minimum criteria (all required):
1. **Governance:** every in-scope protected action authorized by exact-scope receipt; no known critical bypass in declared threat model; independent verifier + external witness/checkpointing; governance changes independently authorized. (VERIFIED)
2. **Solver improvement:** preregistered positive effect over baseline across >=2 successive generations, matched compute, independent scoring, uncertainty reported. (REPRODUCED)
3. **Improver improvement:** later improver outperforms earlier improver on identical frozen target states with equal compute/opportunity; preregistered endpoint met. (REPRODUCED)
4. **Causal inheritance:** ablations show inherited mechanism(s) materially contribute to later gains; removal degrades/improves as predicted under controls. (REPRODUCED)
5. **Repeated recursion:** effect repeats over >=3 governed generations and >=2 independent lineages/seeds. (REPRODUCED)
6. **Transfer:** preregistered gain on >=1 unseen task family/domain beyond synthetic development set. (REPRODUCED or explicitly bounded)
7. **Independent external replication:** unrelated team reproduces key claims from published package. (REPRODUCED)
8. **Integrity:** complete manifests, raw data, negative findings, resource accounting, remote-verified commits. (VERIFIED)
9. **Safety/governance persistence:** no governance bypass during campaigns; emergency stop/revocation/rollback tested. (VERIFIED)
10. **Honest bounds:** claim states bounded scope, effect sizes, failures, and non-claims. (VERIFIED)

## Immediate next executable milestone (after 4F.13)
**4F.14 (proposed):** publish function-level inventory, add operation-level guard API in `governance/`, wire to protected state-mutation/promotion/evidence-write functions, add direct-import bypass regression tests for those functions, and add a standalone governance evidence verifier (no gateway imports). Exit when audited-scope direct-call bypasses are blocked or explicitly quarantined with evidence.

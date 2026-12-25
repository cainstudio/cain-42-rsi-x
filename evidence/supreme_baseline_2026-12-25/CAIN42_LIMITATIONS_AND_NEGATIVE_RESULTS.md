# CAIN-42 Limitations and Negative Results (Preserved)

**Date:** 2026-12-25  
**Rule:** Negative results are preserved and published alongside positives. No failed/inconclusive result may be relabeled as success.

## 1. Preserved negative / inconclusive results (must remain visible)

| ID | Result | Evidence | Status |
|---|---|---|---|
| N-001 | Second-order improvement INCONCLUSIVE/NOT SUPPORTED in campaign2 confirmatory run: delta +0.00525, 95% CI [-0.02055, +0.03087], one-sided p=0.332 | `experiments/campaign2/second_order_campaign2.json`, `CURRENT_STATUS.md` | INCONCLUSIVE |
| N-002 | No sustained compounding: G1 jump then plateau; small late G10 gain; no repeated multi-generation compounding | `experiments/campaign2/compounding_g0_g10.json`, `CURRENT_STATUS.md` | NOT ESTABLISHED |
| N-003 | Transfer is narrow/synthetic only (SCHED/ROUTE synthetic families), not real-world/cross-domain proof | `experiments/campaign2/cross_domain_transfer.json`, `LIMITATIONS.md` | PARTIAL (synthetic only) |
| N-004 | Independent external replications = 0 | `EXTERNAL_REPLICATION_STATUS.json`, Scan 10 CERTIFICATION.json | NOT ESTABLISHED |
| N-005 | AGI not established; full RSI not established; Level E not established | `CURRENT_STATUS.md`, `REMAINING_BLOCKERS.md`, CERTIFICATION.json | NOT ESTABLISHED |
| N-006 | C3 library security NOT CERTIFIED (125 open firewall cases); Overall NOT CERTIFIED (Scan 10) | `/root/cain42_evidence/CERTIFICATION.json` | OPEN / NOT CERTIFIED |
| N-007 | Earlier negative governed pilot must remain visible (per directive; specific artifact not re-opened in this session) | Referenced by directive; locate in experiment history before any publication claim | MUST PRESERVE |
| N-008 | Policy-rename sensitivity observed (scores change when policy only renamed) per CURRENT_STATUS note | `experiments/second_order_correction_2026-12-23/README.md` (referenced) | INTEGRITY WARNING |

## 2. Baseline limitations (e49e58dd)

- Constructed synthetic tasks (REPAIR/MATH/CAUSAL/SCHED/ROUTE) - not real-world AGI tasks.
- Human-authored grammar, evaluator, task generator, acceptance rule.
- Small statistical power (5 evaluation seeds; 15 sealed tasks).
- No external replication.
- Discovery budget fixed per generation (24 candidates); policy self-mod fixed 6 candidates.
- Transfer is budget/split variation within synthetic family (campaign 1) and synthetic task-family shifts (campaign 2), not real-world transfer.
- No cryptographic governance enforcement in e49e58dd code.
- No MCPGate/ClawX enforcement code in public baseline.

## 3. Governance-code limitations (4f4 worktree, observed static only)

- Not the named 20.36 commit; not a clean audited release artifact.
- Tests not executed in this session.
- Same-host trust assumptions remain unless externally separated: trust store, revocation list, emergency-stop file, ledger DB, checkpoint socket/authority, OpenSSL binary, host OS/admin.
- `TrustStore`/signing uses OpenSSL CLI subprocess (`openssl`) - availability and integrity of binary/path are trust assumptions.
- Private-key hygiene depends on operator discipline (`generate_key` refuses repo path, sets 0600) but does not enforce hardware-backed custody.
- No evidence of independently held keys, separate-host witness, off-host immutable evidence checkpoints, multi-party approval, or external CI isolation.
- `launcher.py` resource limits are POSIX preexec controls; not a complete sandbox (no namespace/seccomp/mount/network policy shown in inspected snippet).
- Receipt "historical" verification accepts RETIRED keys (by design) and rejects REVOKED keys; revocation semantics depend on revocation list availability/correctness.
- A valid gateway decision is not the same as safe/authorized real-world effect if the guarded operation is invoked elsewhere without the guard.
- No confirmation that all execution entrypoints route through `require_gateway_authorization` / `ExecutionGateway` (entrypoint coverage not proven).

## 4. Claim language prohibitions (active)

Never write: "fully certified", "fully verified", "security certified", "independently replicated" (unless actually true), "AGI established", "full RSI established", "Level E established" (without evidence), "compounding proven" without causal/replicated evidence.

## 5. Stop conditions

If authorization, identity, integrity, protocol binding, evidence completeness, or execution state cannot be established: default to denial / mark UNKNOWN / do not claim PASS.

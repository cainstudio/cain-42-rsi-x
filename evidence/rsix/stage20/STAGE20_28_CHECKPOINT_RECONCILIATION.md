# Stage 20.28 Checkpoint Reconciliation Report

## Baseline / refs
- Published base: `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97` (rsix-max-evolution-2026-12-25)
- Checkpoint: `d021ae5093d4d2aaa34885798abf5e8d5661ae46` (stage20.24-governance-checkpoint, bundle `e6f7f69eee318a74f8f86cb71fdd443f56c248836aa7eb1f3a9a718d00c43d83`)
- Merge base: `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1`
- Integration branch: `stage20.28-checkpoint-reconciliation`

## 6 overlapping core files (3-way reconciliation decision)

| File | 304c6e0 (published) | d021ae5 (checkpoint) | Decision | Rationale |
|---|---|---|---|---|
| `improver/evaluation_engine/evaluator.py` | Contains 20.25 receipt provenance plumbing + 20.26 fail-closed auth gate for program execution and auth context in receipts | Older 280-line variant; no 20.26 auth enforcement/ledger integration | **KEEP 304c6e0** | Checkpoint version would regress published auth enforcement and receipt provenance. |
| `improver/evaluation_engine/security_profile.py` | v1 receipt with receipt_id/env/task_spec hash/controls hash/result hash/git commit best-effort | Simpler v1 variant (adds constants but lacks our provenance fields) | **KEEP 304c6e0** | Our version is superset for provenance binding; no incompatible security gain in checkpoint version. |
| `verification/receipt_verifier.py` | v1 verifier matching actual v1 receipts (hash/profile/controls/signature/field checks) | Different v2/attested-schema verifier (251 lines) expecting incompatible receipt shape | **KEEP 304c6e0** | Checkpoint verifier is schema-incompatible with produced v1 receipts and would break verification. Needs separate v2 migration design if desired. |
| `evidence/claim_registry.json` | Updated for 20.25/20.26 actual changes | Tied to d021ae5 state | **KEEP 304c6e0 + update** | Registry must match actual published code/hashes. |
| `evidence/investor_evidence_manifest.json` | Updated for 20.25/20.26 | Tied to d021ae5 state | **KEEP 304c6e0 + update** | Manifest must match actual published artifacts. |
| `verification/SHA256SUMS.txt` | Updated for published state | Tied to d021ae5 state | **KEEP 304c6e0 + update** | Checksums must match actual files. |

## Checkpoint-only changes (not merged in this increment)
Checkpoint also changes `run_rsix.py`, sandbox/worker/isolation/launch, workflows, and stage20_24 verification evidence. These were **not merged** in this increment because they overlap/conflict with published 20.25/20.26 behavior and require file-by-file reconciliation + regression tests. Preserved in bundle/patch.

## What was added in 20.28
- Process-level concurrent authorization consumption test (`tests/authorization/test_process_concurrency.py`) — real OS processes, shared SQLite ledger, exactly 1 consume / 1 reject.
- Adoption-authorization default now follows execution enforcement (fail-closed by default) unless explicitly configured.

## Still open
- Full 3-way reconciliation of checkpoint run_rsix/sandbox/worker/isolation/launch/workflow changes.
- Receipt-consumption-to-adoption atomic binding.
- Process-level adoption concurrency/crash-recovery tests.
- Mandatory adoption auth across all external entry points.
- CAIN/MCPGate/ClawX integration, external trust anchor, independent audit.

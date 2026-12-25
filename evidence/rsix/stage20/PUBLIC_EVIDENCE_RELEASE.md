# Stage 20 Public Evidence Release (20.24 checkpoint / 20.25 / 20.26)

## A. Verified repository state
- Repository: `https://github.com/cainstudio/cain-42-rsi-x`
- Published branch: `rsix-max-evolution-2026-12-25`
- Verified published HEAD (local = remote at inspection): `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97`
- Baseline: `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1` (`audit/stage20.14-local-hardening` HEAD). Supplied `f2698b8097ef81dc9fcaf2b81dc0e85ee633414a` is an ancestor.
- Working tree at publication time: clean before publication branch work.

## B. Evidence inventory
See `evidence_manifest.json` / `evidence_inventory.json` (SHA256 + provenance + claim + limitation per artifact).

Published in this package: Stage 20.25/20.26 source/test/doc/schema evidence references, Stage 20.24 checkpoint bundle+patch+raw results (preserved), and this publication report set.

## C. Historical checkpoint (preserved, NOT integrated)
- Checkpoint commit: `d021ae5093d4d2aaa34885798abf5e8d5661ae46` (`stage20.24-governance-checkpoint`)
- Bundle: `stage20.24-checkpoint/rsix-stage20-24-governance.bundle`
- Bundle SHA256: `e6f7f69eee318a74f8f86cb71fdd443f56c248836aa7eb1f3a9a718d00c43d83`
- Bundle verify: `git bundle verify ...` reported OK (contains d021ae5; requires 4bdea26/6ad76a7/9393ea4).
- Raw preserved results: `stage20.24-checkpoint/raw_results/` (copied from preserved session artifact; provenance recorded; not independently rerun in this increment).
- Status: **PRESERVED, NOT INTEGRATED**. Diverges from published 304c6e0 (same 4bdea26 base).
- Overlapping files requiring 3-way reconciliation before any integration:
  - `improver/evaluation_engine/evaluator.py`
  - `improver/evaluation_engine/security_profile.py`
  - `verification/receipt_verifier.py`
  - `evidence/claim_registry.json`
  - `evidence/investor_evidence_manifest.json`
  - `verification/SHA256SUMS.txt`
- Checkpoint also touches (non-exhaustive): `run_rsix.py`, sandbox/worker/isolation/launch files, workflows, and Stage 20.24 verification evidence. Review `checkpoint_vs_4bdea26.patch` / `checkpoint_diff_stat.txt`.

## D. Stage 20.25 (published)
Commits: `a7b7138c70857d086fcf5979dae78f4119251309`, metadata/fix `10ec920`, `7cc90e422f457809d90f412ef5923f671a800ec0`.
- Hardened execution receipts with real provenance (candidate/task/policy/result/control hashes, environment, worker security metadata).
- Strengthened standalone receipt verifier (hash/profile/controls/result/signature/field consistency).
- Added adversarial/governance/isolation/receipt tests and CI workflow.
- Added security/governance docs and receipt schema.

## E. Stage 20.26 (published)
Commit: `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97`.
- Local durable hash-bound authorization object + SQLite single-use ledger (nonce/ID uniqueness, expiry/revocation, atomic consume, restart persistence).
- Fail-closed `NO AUTHORIZATION -> NO EXECUTION` in real `evaluate_mechanism` program path; consumed auth recorded in receipt metadata.
- Adoption-authorization enforcement hook in `run_generation` (local ledger; explicit enable).
- Receipt replay/dup ledger (duplicate receipt-hash detection).
- Tests for missing/valid/reused/expired/substituted/nonce-unique/revoked/action-scope-mismatch/persist-across-restart; receipt duplicate/restart.

## F. Verification (local, in-repo)
- `python3 -m pytest -q tests/receipts tests/adversarial tests/isolation tests/governance tests/authorization` → 33 passed
- `python3 verification/offline_verifier.py --root .` → ok=true (116 checks)
- `python3 verification/tamper_tests/tamper_test.py --root .` → ok=true
- `python3 evidence/validate_registry.py` → ok=true

## G. CI (exact final published commits)
Stage 20.25 final (`7cc90e4`):
- verify-evidence — success — 51714078986 — https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51714078986
- evidence-registry-validation — success — 51714079162 — https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51714079162
- rsix-hardening-tests — success — 51714079077 — https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51714079077

Stage 20.26 final (`304c6e0`):
- verify-evidence — success — 51716166016 — https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51716166016
- evidence-registry-validation — success — 51716166118 — https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51716166118
- rsix-hardening-tests — success — 51716166171 — https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51716166171

## H. Claim matrix
| Area | Status | Evidence / limitation |
|---|---|---|
| Receipt provenance binding | IMPLEMENTED / TESTED / CI-CONFIRMED / PUBLISHED | `security_profile.py`, `evaluator.py`, receipt tests, CI runs above. Local in-repo verification only. |
| Standalone receipt verifier | IMPLEMENTED / TESTED / CI-CONFIRMED / PUBLISHED | `verification/receipt_verifier.py`, tests. Not independent external verifier service. |
| Durable authorization ledger (local) | IMPLEMENTED / TESTED / CI-CONFIRMED / PUBLISHED | `improver/governance/authorization.py`, auth tests. Local-dev only. |
| Execution authorization gate (program path) | IMPLEMENTED / TESTED / CI-CONFIRMED | `evaluate_mechanism` fail-closed. Scope is program-candidate execution path; not all conceivable entry points externally attested. |
| Adoption authorization | PARTIAL (hook implemented, enforceable) | `run_generation` hook; not proven mandatory across every production entry point/external service. |
| Receipt-to-adoption atomic binding | NOT ESTABLISHED | No atomic receipt-consumption-to-adoption transaction demonstrated. |
| Process-level concurrent consumption | NOT ESTABLISHED | SQLite uniqueness/restart tested; no real multi-process race harness published. |
| Crash-recovery guarantees | PARTIAL / LOCAL | Restart persistence tested for ledger; no in-flight worker crash-recovery proof. |
| CAIN governance service / MCPGate / ClawX | NOT INTEGRATED | No external integration implemented. |
| External trust anchor / independent approver | NOT ESTABLISHED | Local HMAC/local-dev issuer only; not independent approval. |
| Strict seccomp allow-list / host-kernel attestation | NOT ESTABLISHED | Deny-list defense-in-depth; bwrap namespace isolation, not host-proof. |
| Independent security audit | NOT PERFORMED | — |
| Scientific replication | NOT PERFORMED (0) | — |

## I. Outstanding work
- Reconcile/integrate Stage 20.24 checkpoint (d021ae5) via 3-way file-by-file merge with regression tests.
- Make adoption authorization mandatory by default across all real adoption/entry paths.
- Bind receipt verification+consumption to adoption atomically (recoverable state machine).
- Add process-level concurrency and interruption/crash recovery tests.
- Integrate CAIN/MCPGate/ClawX with real interfaces (not README links).
- External trust anchor / independent approver identity / key management.
- Stronger sandbox policy (move toward allow-list where feasible) and host assurance.
- Independent audit and scientific replication.

## J. Scientific boundaries
AGI: NOT ESTABLISHED. Scientific RSI: NOT ESTABLISHED. LEVEL E: NOT ESTABLISHED. Independent external scientific replications: 0.

# RSIX Claim–Evidence Matrix

Status: DRAFT FORENSIC/DESIGN ARTIFACT (read-only inspection; no campaigns run; no code/policy/frozen evidence changed)
Date: 2026-12-25
Author: session (automated inspection)
Repository: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
Exact source commit inspected: db1ed59be0bcd354fc8a334caa2c382a80d37433
Worktree: dirty only by pre-existing untracked research/b731b1/RSIX_*AUDIT/*MAP/*PLAN files; no tracked modifications.
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Scope
Reconciles public/internal claims against inspected artifacts. No claims merged across separate campaigns into one implied experiment.

## Claim matrix

| Claim | Classification | Evidence (path @ commit) | Verification method | Limitation |
|---|---|---|---|---|
| Governance demo G0–G2 executed with gateway | **Demonstrated within documented local scope** | `experiments/governed_campaign/governed_run_summary.json`, `experiments/governed_campaign/audit_ledger.jsonl`, `experiments/governed_campaign/generations/G0-G2`, `governance/governed_runner.py`, `governance/gateway.py` @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Inspect summary (schema cain42.rsix.governed_run.v1, generations=2, ledger_entries=46, ledger_verify=true) and ledger/generation artifacts; rerun independent governance verifier (not rerun this session). | Local demo only; not independent external replication; not full RSI-X closure; gateway not bound to all campaign entrypoints. |
| Signed governance decisions/receipts | **Demonstrated within documented local scope** (governed demo) | `experiments/governed_campaign/audit_ledger.jsonl`, `governance/models.py`, `governance/crypto.py`, `governance/governor.py` @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Ledger contains signed decisions/receipts; adversarial tests report 31/31 PASS (`tests_governance/adversarial_test_report.json`). | Demo-scope only; key custody not HSM-backed; approver/witness trust boundary not independently separated. |
| Evaluation and adoption | **Demonstrated within documented scope** | Governed demo: `governed_run_summary.json` (G1 mechanism_adopted=true; G2 policy_adopted=true). Historical: `experiments/campaign2/compounding_g0_g10.json`, generation manifests under `generations/` @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Read recorded outcomes/manifests. | Evaluation is synthetic-task evaluation; adoption is policy/mechanism selection per recorded rule, not proof of real-world improvement. |
| Lineage / generation snapshots present | **Artifacts present** | `generations/G0..G10/`, `experiments/governed_campaign/generations/G0..G2/` @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Directory/file inspection. | Snapshots present ≠ causal inheritance or compounding proof. |
| Historical G0–G10 synthetic campaign | **Historical synthetic evidence** | `experiments/campaign2/compounding_g0_g10.json`, `experiments/campaign2/second_order_campaign2.json`, `generations/G0..G10/` @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Read JSON/manifests; recomputed campaign2 means/delta (Stage 20.35). | Synthetic tasks only; small n; in-sample metric for second-order; no independent external replication. |
| Causal inheritance / sustained generational compounding | **NOT ESTABLISHED** | `experiments/campaign2/compounding_g0_g10.json` shows G0 0.4584→G1 0.5648→G2–G9 0.5648→G10 0.5723 (plateau) @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Inspect per-generation means. | Jump then plateau; no sustained multi-generation compounding; no causal inheritance proof. |
| Second-order improvement | **INCONCLUSIVE / NOT SUPPORTED** | `experiments/campaign2/second_order_campaign2.json` @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Recomputed: delta +0.0052468, 95% CI [-0.020551,0.030868], p=0.332, n=30. | Underpowered (MDE80~0.0336) and in-sample metric validity concern; no confirmatory support. |
| Full mechanically enforced RSI-X loop | **NOT ESTABLISHED** | `run_campaign2.py` (no effective gateway guard; _rsix_guard defined but not called), `run_rsix.py` (guard only when RSIX_REQUIRE_GOVERNANCE=1), `governance/gateway.py` exists but not wired into campaign entrypoints @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Static inspection of entrypoints + guard. | Governance demo exists, but enforcement not unavoidable for all campaign execution paths. |
| Independent external replication | **0 / NOT ESTABLISHED** | `CURRENT_STATUS.md` @ db1ed59be0bcd354fc8a334caa2c382a80d37433 | Status record. | No independent external reproduction documented. |

## Claim corrections (publication-facing language)
| Overclaim / ambiguous claim | Correction |
|---|---|
| "Closed, governed improvement loop" | "Local governed demo (G0–G2) with signed receipts/ledger; full mechanically enforced RSI-X loop NOT ESTABLISHED." |
| "Five generations..." (governed) | "Governed demo: G0–G2. Historical synthetic campaign snapshots: G0–G10 (separate evidence, not the same as governed gateway demo)." |
| "World’s first fully governed RSI loop" | Unsubstantiated/unproven. Use demonstrated-scope wording only. |
| "Inheritance" as proven compounding | "Lineage/snapshots present; causal inheritance and sustained compounding NOT ESTABLISHED." |
| "Published evidence" (implying independent replication) | "Evidence artifacts present in repo; independent external replications: 0." |

## Evidence hashes
See `evidence_hashes.json` (SHA-256 of inspected files at working tree state for this commit).

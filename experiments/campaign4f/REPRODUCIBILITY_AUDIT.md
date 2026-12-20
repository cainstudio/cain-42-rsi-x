# Campaign 4F — Reproducibility / Governance Audit (zero new compute)

**Date:** 2026-12-20 (UTC)  
**Auditor context:** same research operator/agent session (NOT independent external replication)  
**Target:** clean clone of `cainstudio/cain-42-rsi-x` branch `campaign4c-instrumented-discovery-2026-12-20` @ `8b1a7c6f63adc9ddb6603291be18a5bc549e90c5`

## 1. Provenance / remote verification
- Remote branch exists and cloned cleanly: **PASS** (`8b1a7c6f63adc9ddb6603291be18a5bc549e90c5`).
- Prior local publish `60183b1` is on `campaign4b-dev-evidence-2026-12-20`, not this C4D branch: **PROVENANCE NOTE** (do not misattribute).
- C4D package present in clean clone: `experiments/campaign4d/*` including EVIDENCE_GRAPH_VERIFIER.py, RESEARCH_CONTROLLER.py, registries/reports.

## 2. Clean-checkout verifier reruns
| Check | Result | Notes |
|---|---|---|
| `python3 experiments/campaign4d/EVIDENCE_GRAPH_VERIFIER.py` | **PASS** | `ok:true, errors:[], n_nodes:9, n_edges:4` |
| `RESEARCH_CONTROLLER.py validate --registry ... --evidence ...` (baseline) | **PASS** | `ok:true, errors:[]` |

## 3. Raw-data recomputation (clean clone, where raw present)
| Campaign | Result | Notes |
|---|---|---|
| Campaign 3 second-order (local raw present) | **REPRODUCED** | delta recomputed 0.021264498115106414 == reported; n=20; CI [-0.00906604179790533,0.0501856084275343]; INCONCLUSIVE |
| Campaign 4 dev pilot raw on this branch | **BLOCKED (artifact not on this branch)** | `dev_pilot_results.json` not present in this clean clone (exists on `campaign4b-dev-evidence-2026-12-20`) |
| Campaign 4B instrumented raw on this branch | **BLOCKED (artifact not on this branch)** | not present in this clean clone |
| Campaign 4C raw on this branch | **BLOCKED (artifact not on this branch)** | not present in this clean clone |

## 4. Adversarial controller tests (temp copies)
| Test | Expected | Result |
|---|---|---|
| CONFIRMATORY_RUNNING without authorization | reject/fail-closed | **PASS** (exit 1, `confirmatory_without_authorization`) |
| PUBLISHED without remote_verified | reject/fail-closed | **PASS** (exit 1, `published_without_remote_verified`) |
| VERIFIED but verifier_passed=false | reject/fail-closed | **PASS** (exit 1, `verified_but_verifier_failed`) |
| Strong SUPPORTED claim with no evidence | reject/fail-closed | **PASS** (exit 1, `strong_claim_without_evidence`) |

## 5. Gaps / honesty
- **NOT independent external replication** (same operator/session).
- Controller is a **validator script**, not an execution-boundary enforcement inside an actual experiment runner; "authorization enforced at actual execution boundary" is **PARTIAL/DESIGNED_NOT_ENFORCED**.
- Evidence graph is minimal (9 nodes/4 edges) — structural checks pass but it does not yet encode full claim→raw→analysis lineage for all campaigns.
- Recalculation limited to artifacts present on this branch.
- No confirmatory compute executed. No claims promoted.

## 6. Classification
- Clean-clone graph verification: **IMPLEMENTED_AND_TESTED (limited scope)**
- Controller fail-closed validator: **IMPLEMENTED_AND_TESTED (validator level)**
- Execution-boundary auth enforcement: **DESIGNED_NOT_IMPLEMENTED / PARTIAL**
- Full cross-campaign reproduction on this branch: **PARTIAL/BLOCKED** (artifacts split across branches)
- Independent external replication: **BLOCKED / NOT TESTED** (requires different operator)

## Status
AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. BOUNDED/FULL/SECOND-ORDER/RECURSIVE RSI: NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0.

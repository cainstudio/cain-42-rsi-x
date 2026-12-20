# CAIN-42 Public Evidence Index (claim → artifact)

This index maps major public claims to primary artifacts. Verify on the referenced branch/commit.

| Claim | Status | Primary artifact(s) | Branch/commit |
|---|---|---|---|
| RSI-X v2 G0→G5 +0.106428 CI [+0.029574,+0.183282] | Supported (synthetic scope) | `experiments/v2_evidence_driven_selfmod/reports/summary.json` | `campaign4b-dev-evidence-2026-12-20@9ae1ccd...` |
| RSI-X v2 second-order +0.035042 CI [-0.003952,+0.073828] | Inconclusive | same summary | same |
| C3 G9 vs G0 +0.021264 CI [-0.009066,+0.050186], within random range | Inconclusive | `experiments/campaign3/second_order_campaign3.json`, `random_policy_null.json`, `verification.json` | `campaign4c-instrumented-discovery-2026-12-20@505ebe3...` |
| C4 local dev no credible advantage vs random | Redesign required | `experiments/campaign4_dev/dev_pilot_results.json` | same |
| C4B frozen dev N=20 prereg hash 339304da... | Dev not confirmed/no promotion | `experiments/campaign4b/dev_trials.json`, `dev_summary.json`, `CAMPAIGN4B_PREREGISTRATION_FROZEN_DEV.json` | same |
| C4C dev no advantage vs random (N=5) | Insufficient evidence/redesign | `experiments/campaign4c/CAMPAIGN4C_RESULTS.json` | same |
| v2 bundle verifier 65/65 PASS | Integrity verified (v2 bundle) | `experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py` | `campaign4b-dev-evidence-2026-12-20@9ae1ccd...` |
| C3 verifier PASS (same-operator clean checkout) | Reproducibility test pass | `scripts/verify_campaign3.py` | `campaign4c-instrumented-discovery-2026-12-20@505ebe3...` |
| Execution boundary gate 10/10 adversarial tests | Gate-level only | `experiments/campaign4f3/execution_boundary.py`, `test_execution_boundary.py` | 4F.3 audit branch / published 4F3 branch |
| Universal enforcement | NOT established | `experiments/campaign4f4/CAMPAIGN4F4_REPORT.md` | `campaign4f4-universal-enforcement-2026-12-20@83ed563...` |
| LSD runtime integration | Not established (source missing) | N/A (missing source) | BLOCKED |
| Independent external replication | 0 | N/A | NOT TESTED |

All claims remain bounded by the mandatory status: AGI/FULL/BOUNDED/SECOND-ORDER/RECURSIVE RSI NOT ESTABLISHED.

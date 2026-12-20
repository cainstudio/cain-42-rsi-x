# CAIN-42 Claim-to-Evidence Index (public)

Status labels: SUPPORTED (scoped), INCONCLUSIVE, REDESIGN_REQUIRED, NOT ESTABLISHED, BLOCKED, PARTIAL.

| Claim | Status | Evidence (branch/path) | Notes |
|---|---|---|---|
| RSI-X v2 G0→G5 +0.1064 CI [+0.0296,+0.1833] | SUPPORTED (synthetic scope) | `campaign4b-dev-evidence-2026-12-20` / `experiments/v2_evidence_driven_selfmod/reports/summary.json`, verifier PASS | Not AGI/full RSI |
| Second-order +0.0350 CI [-0.0040,+0.0738] | INCONCLUSIVE | same v2 bundle `results/statistics/second_order.json` | CI crosses 0 |
| Transfer +0.2339 / cross-family +0.2443 | REPORTED (scope-qualified) | v2 bundle `experiments/transfer/transfer_results.json` | Synthetic families only |
| C3 G9−G0 +0.02126 CI [-0.00907,+0.05019] | INCONCLUSIVE / within random range | `campaign4b-dev-evidence-2026-12-20` / `experiments/campaign4/*` + local C3 audit notes | best random +0.02276 |
| C4 PDE−RPS +0.00278 CI [-0.01256,+0.02299] | REDESIGN_REQUIRED | `campaign4b-dev-evidence-2026-12-20` / `experiments/campaign4/dev_pilot_results.json` | matched budget |
| C4B PDE−RPS +0.00679 CI [-0.01374,+0.03150] | REDESIGN_REQUIRED | `campaign4b-dev-evidence-2026-12-20` / `experiments/campaign4b/dev_pilot_instrumented_results.json` | shrinkage diagnostic only |
| C4C PDE−RPS -0.01809 CI [-0.03063,+0.00198] | REDESIGN_REQUIRED | `campaign4b-dev-evidence-2026-12-20` / `experiments/campaign4c/dev_results.json` | RPS better fresh |
| HMAC auth gate tests 9/9 PASS | VERIFIED (component) | `campaign4f1-auth-gate-2026-12-20` / `experiments/campaign4f1/tests/test_authorization_gate.py` | not universal enforcement |
| Universal execution enforcement | PARTIAL/FAIL | `campaign4f3-universal-execution-boundary-2026-12-20` / `experiments/campaign4f4/CAMPAIGN4F4_REPORT.md` | 6/23 integrated, 0 disabled fail-closed |
| LSD runtime integration | NOT ESTABLISHED | N/A (source absent in audited workspace) | no executable integration |
| HEARTFORGE runtime integration with RSI-X | NOT ESTABLISHED | ecosystem packages exist separately | not verified in this repo |
| CRYPTON unified operational service | NOT ESTABLISHED | hash manifests/tamper tests exist | partial primitives only |
| Independent external replication | NOT ESTABLISHED (0) | N/A | none |

*Numbers verified against cited JSON artifacts during session; re-verify before external citation.*

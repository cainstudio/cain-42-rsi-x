# CAIN-42 Claim → Evidence Index

Every material quantitative/public claim must map to an artifact. Status labels: VERIFIED_REMOTE, VERIFIED_LOCAL_SAME_OPERATOR, PARTIAL, UNVERIFIED, NOT_TESTED, BLOCKED.

| Claim ID | Claim | Value / note | Supporting artifact | Branch / commit | Status | Limitations |
|---|---|---|---|---|---|---|
| C4B-MEAN | C4B 40-paired-trial means | Baseline 0.1626, Guided 0.1733, Random 0.1570, Reliability-first 0.1775 | experiments/campaign4b/dev_summary.json, dev_trials.json | campaign4c-instrumented-discovery-2026-12-20 @ 159c65a (artifacts) | VERIFIED_REMOTE (artifact present) | Dev-only; not confirmatory |
| C4B-CMP | C4B paired comparisons (N=40) | rel-base +0.01496 CI [-0.01342,+0.04347] p=0.154; rel-rand +0.02054 CI [-0.00260,+0.04390] p=0.046; etc. | experiments/campaign4b/dev_summary.json | same | VERIFIED_REMOTE | One-sided p / CI crossing zero; see audit |
| C4B-AUDIT | C4G recompute of frozen C4B N=20 | rel-rand +0.02054 CI [-0.00344,+0.04327] one-sided p=0.0484 two-sided≈0.097 | experiments/campaign4g/CAMPAIGN4B_STAT_AUDIT.json | campaign4c-instrumented-discovery-2026-12-20 @ 159c65a | VERIFIED_REMOTE | Bootstrap MC variance small; means match |
| C4B-PREREG | C4B frozen prereg hash | 339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095 | experiments/campaign4b/CAMPAIGN4B_PREREGISTRATION_FROZEN_DEV.json | same | VERIFIED_REMOTE |  |
| C4D-FRESH-PREREG | C4D-FRESH frozen dev prereg (no execution) | SHA256 e1222f779eeda2935a25b6c16bd74faf8ca507370807e5322d12aca9f4e1e793 | experiments/campaign4d_fresh/C4D_FRESH_DEV_PREREGISTRATION.json | campaign4d-fresh-dev-freeze-2026-12-20 @ cf4c734... | VERIFIED_REMOTE | NOT EXECUTED; no holdout access |
| V2-G0G5 | RSI-X v2 G0→G5 | +0.106428 CI [+0.029574,+0.183282] (synthetic scope) | experiments/v2_evidence_driven_selfmod/reports/summary.json | campaign4b-dev-evidence-2026-12-20 @ 9ae1ccd... | VERIFIED_REMOTE | Synthetic scope only |
| V2-SO | RSI-X v2 second-order | +0.035042 CI [-0.003952,+0.073828] p=0.04 | same | same | INCONCLUSIVE | Not supported |
| SEC-4F3 | 4F3 boundary gate tests | 10/10 adversarial gate tests pass (gate-level) | experiments/campaign4f3/test_execution_boundary.py | campaign4f3-universal-execution-boundary-audit-2026-12-20 @ (see branch) | VERIFIED_REMOTE | Gate-level only; not universal enforcement |
| SEC-UNIVERSAL | Universal execution enforcement | NOT established | experiments/campaign4f4/CAMPAIGN4F4_REPORT.md | campaign4f4-universal-enforcement-2026-12-20 @ 83ed563... | FAIL/PARTIAL | 8 known unprotected runners |
| REP-EXT | Independent external replication | 0 | N/A | N/A | NOT_TESTED | Same-operator repro only |

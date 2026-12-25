> **Not current.** This page describes the state of 24 December 2026 or earlier. The current state is in [README.md](README.md), and everything else in the [complete evidence catalogue](RSIX_COMPLETE_EVIDENCE.md).

# Evidence Index

This index links major claims to concrete evidence artifacts in this repository. Status labels must be read with [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md) and [LIMITATIONS.md](LIMITATIONS.md).

## Status labels
- **Locally verified**: passed included verifier/tamper checks in the original local run (not independent replication).
- **Published**: contained in this repository.
- **Independently reproduced**: none documented (count = 0).
- **Experimental/inconclusive**: result exists but does not support a strong claim.

## Core claims and evidence

| Claim / question | Status | Evidence |
|---|---|---|
| G0–G10 generation lineage exists | REPRODUCED LOCALLY / PUBLISHED | [generations/](generations/), [TIMELINE.md](TIMELINE.md), [inheritance](experiments/inheritance/inheritance.json) |
| Solver improved over G0 in synthetic sealed suite | PARTIAL | [G0-G10 stats](results/statistics/generational_comparison_g0_g10.json), [G5 vs G0](results/statistics/g5_vs_g0.json), [Campaign 2 report](reports/CAMPAIGN2_REPORT.md) |
| Second-order RSI (improver improves itself measurably) | INCONCLUSIVE / NOT SUPPORTED | [30-episode confirmatory](experiments/campaign2/second_order_campaign2.json), [baseline 2nd-order](experiments/second_order/g0_vs_g5_policy_yield.json) |
| Second-order RSI, preregistered governed tests (Stages 12–13; Stage 14 diagnostics) | NOT ESTABLISHED | [Stage 12 report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage12-2026-12-21/experiments/stage_12/evidence/main_0a04043/REPORT.md), [Stage 13 report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/evidence/main_1fe732d/REPORT.md) (inheritance gives no cycle-rate gain; verifier PASS 18/18), [Stage 13 interruption disclosure](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/recovery/DEVIATION_D1_INTERRUPTION_RECOVERY.md) |
| Why recursion collapses after one cycle (Stage 14, exploratory diagnostics) | DIAGNOSED, NOT RESOLVED | [Stage 14 report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md) (genuine retention 0.47 → 0.003 per generation; exhaustion and gate power both contribute, neither established as the majority cause), [verification](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/VERIFICATION.md) (fresh anonymous clone PASS 19/19) |
| Functional inheritance of a validated library (Stage 14 counterfactual) | NOT ESTABLISHED | [Stage 14 report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md) section C2: validated vs scrambled vs empty, 32 paired replicates each, no detectable difference (L1–L3 UNRESOLVED) |
| Stage 15 preregistration (rev3, 2026-12-22) | REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED; no experiment run | [status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/00_STATUS.md), [proposal rev3](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md), [blockers](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/13_UNRESOLVED_BLOCKERS.md) (sealed domains, independent operator, external review and verdict rule all OPEN). Earlier versions preserved: [v1](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_15_proposal/STAGE_15_PREREG_PROPOSAL.md), [rev2 and its audit](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev2) |
| Second-order RSI testability in Stage 15 | INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET | [power analysis](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/09_POWER_ANALYSIS_rev3.md) §2: two-hop test power 0.32 at 131 donors (362 needed for 0.8), so no second-order claim can come from Stage 15 |
| Stage 15 rev4 review and rev5 external-review handoff (2026-12-22) | REVIEW-ONLY — NOT FROZEN — NOT AUTHORIZED; not reviewed by any independent scientist; D1–D9 unsigned; X1–X7, X9–X16 OPEN; X8 NOT TESTABLE; no pilot, calibration, experiment, oracle call, sealed-domain access, grant or freeze | [handoff](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_HANDOFF.md) at `e96baed`, [reviewer questions](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_QUESTIONS.md), [operator docket](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md), [roadmap](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_CORRECTIVE_ACTION_ROADMAP.md), [rev4 blocker register](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_BLOCKER_REGISTER.md), [rev4 audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md) |
| Stage 16 review preparation (2026-12-22) | REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED; documents only; no reviewer or operator; D1–D9 empty; X1–X7, X9–X16 OPEN; X8 NOT TESTABLE | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/STAGE16_REPORT.md) at `a7e0d06`, [blocker traceability](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/BLOCKER_TRACEABILITY_MATRIX.md), [reviewer materials](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/reviewer_recruitment), [operator procedure](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md), [research architecture](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/STAGE16_RESEARCH_ARCHITECTURE_PROPOSAL.md) |
| Independent audit of the published RSI evidence (Stage 17 audit kit, 2026-12-22) | INTEGRITY AND RECOMPUTATION CHECKS PASS: 68 verified, 0 failed, 5 flagged; 15/15 forgery attacks caught; about 30 s. **Verification, not replication**: 7 of 17 claims recalculated from raw data (L2), 10 integrity-only (L1), none L3–L5. Written by the same AI system that produced the evidence; independent in code (standard library only, no CAIN-42 code imported or run), not in organisation. Scope: 2 of 1,030 public cainstudio repositories | [auditor guide](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/AUDITOR_README.md) at `dd2822c`, [latest report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/LATEST_AUDIT_REPORT.md), [claim registry](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/CLAIM_REGISTRY.md), [live run](https://github.com/cainstudio/cain-42-rsi-x/actions/workflows/independent-audit.yml), [replication guide](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/REPLICATE.md), [not reproducible yet](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md), [repositories not audited](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/registry/not_audited_repositories.json) |
| Stage 17 governance package (2026-12-22) | REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED; nobody contacted; candidate register and contact log empty; D1–D9 EMPTY; X1–X7, X9–X16 OPEN; X8 NOT TESTABLE; gates unchanged; no experiment run | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17/STAGE17_REPORT.md), [readiness X1–X16](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17/STAGE17_READINESS_REPORT.md), [D1–D9 dashboard](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17/operator/D1_D9_DECISION_DASHBOARD.md), [scientific challenge protocol](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17/STAGE17_SCIENTIFIC_CHALLENGE_PROTOCOL.md), [reviewer recruitment](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17/reviewer_recruitment/REVIEWER_RECRUITMENT_EXECUTION.md), [D1–D9 reconciliation](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17/STAGE17_D1_D9_RECONCILIATION.md) |
| Autonomous invention (scoped) | PARTIAL | [invention engine](improver/invention_engine/invent.py), [provenance JSON](inventions/INVENTION_PROVENANCE.json), [provenance MD](inventions/INVENTION_PROVENANCE.md), [candidates](inventions/candidates/), [validated](inventions/validated/) |
| Sustained compounding | NOT ESTABLISHED | [compounding G0-G10](experiments/campaign2/compounding_g0_g10.json), [compounding baseline](experiments/compounding/compounding.json) |
| Transfer (synthetic) | PARTIAL, SYNTHETIC | [original transfer](experiments/transfer/transfer_results.json), [cross-domain SCHED/ROUTE](experiments/campaign2/cross_domain_transfer.json) |
| PS1 objective-repair (gate tradeoff; separate from campaign) | EXPLORATORY / NOT VALIDATED | [PS1 results](experiments/ps1_objective_repair/ps1_results.json), [PS1 report](reports/PS1_OBJECTIVE_REPAIR_REPORT.md) |
| Offline verification passes locally | LOCALLY VERIFIED | [verifier](verification/offline_verifier.py), [SHA256SUMS](verification/SHA256SUMS.txt), [REPRODUCIBILITY](REPRODUCIBILITY.md) |
| Tamper detection passes locally | LOCALLY VERIFIED | [tamper test](verification/tamper_tests/tamper_test.py) |
| Independent external replication | NOT ESTABLISHED (0) | [CURRENT_STATUS.md](CURRENT_STATUS.md), [status.json](status.json) |

## Generations (G0–G10)

| Generation | Config | Mechanism | Policy before/after | Candidates | Evaluation | Lineage | Invented code |
|---|---|---|---|---|---|---|---|
| G0 | [config](generations/G0/config.json) | [mechanism](generations/G0/mechanism.json) | [before](generations/G0/policy_before.json) / [after](generations/G0/policy_after.json) | n/a | [evaluation](generations/G0/evaluation.json) | [lineage](generations/G0/lineage.json) | n/a |
| G1 | [config](generations/G1/config.json) | [mechanism](generations/G1/mechanism.json) | [before](generations/G1/policy_before.json) / [after](generations/G1/policy_after.json) | [candidates](generations/G1/candidates.json) | [evaluation](generations/G1/evaluation.json) | [lineage](generations/G1/lineage.json) | [invented](generations/G1/invented/) |
| G2 | [config](generations/G2/config.json) | [mechanism](generations/G2/mechanism.json) | [before](generations/G2/policy_before.json) / [after](generations/G2/policy_after.json) | [candidates](generations/G2/candidates.json) | [evaluation](generations/G2/evaluation.json) | [lineage](generations/G2/lineage.json) | [invented](generations/G2/invented/) |
| G3 | [config](generations/G3/config.json) | [mechanism](generations/G3/mechanism.json) | [before](generations/G3/policy_before.json) / [after](generations/G3/policy_after.json) | [candidates](generations/G3/candidates.json) | [evaluation](generations/G3/evaluation.json) | [lineage](generations/G3/lineage.json) | [invented](generations/G3/invented/) |
| G4 | [config](generations/G4/config.json) | [mechanism](generations/G4/mechanism.json) | [before](generations/G4/policy_before.json) / [after](generations/G4/policy_after.json) | [candidates](generations/G4/candidates.json) | [evaluation](generations/G4/evaluation.json) | [lineage](generations/G4/lineage.json) | [invented](generations/G4/invented/) |
| G5 | [config](generations/G5/config.json) | [mechanism](generations/G5/mechanism.json) | [before](generations/G5/policy_before.json) / [after](generations/G5/policy_after.json) | [candidates](generations/G5/candidates.json) | [evaluation](generations/G5/evaluation.json) | [lineage](generations/G5/lineage.json) | [invented](generations/G5/invented/) |
| G6 | [config](generations/G6/config.json) | [mechanism](generations/G6/mechanism.json) | [before](generations/G6/policy_before.json) / [after](generations/G6/policy_after.json) | [candidates](generations/G6/candidates.json) | [evaluation](generations/G6/evaluation.json) | [lineage](generations/G6/lineage.json) | [invented](generations/G6/invented/) |
| G7 | [config](generations/G7/config.json) | [mechanism](generations/G7/mechanism.json) | [before](generations/G7/policy_before.json) / [after](generations/G7/policy_after.json) | [candidates](generations/G7/candidates.json) | [evaluation](generations/G7/evaluation.json) | [lineage](generations/G7/lineage.json) | [invented](generations/G7/invented/) |
| G8 | [config](generations/G8/config.json) | [mechanism](generations/G8/mechanism.json) | [before](generations/G8/policy_before.json) / [after](generations/G8/policy_after.json) | [candidates](generations/G8/candidates.json) | [evaluation](generations/G8/evaluation.json) | [lineage](generations/G8/lineage.json) | [invented](generations/G8/invented/) |
| G9 | [config](generations/G9/config.json) | [mechanism](generations/G9/mechanism.json) | [before](generations/G9/policy_before.json) / [after](generations/G9/policy_after.json) | [candidates](generations/G9/candidates.json) | [evaluation](generations/G9/evaluation.json) | [lineage](generations/G9/lineage.json) | [invented](generations/G9/invented/) |
| G10 | [config](generations/G10/config.json) | [mechanism](generations/G10/mechanism.json) | [before](generations/G10/policy_before.json) / [after](generations/G10/policy_after.json) | [candidates](generations/G10/candidates.json) | [evaluation](generations/G10/evaluation.json) | [lineage](generations/G10/lineage.json) | [invented](generations/G10/invented/) |

## Experiments / preregistrations

| Item | Evidence |
|---|---|
| Baseline preregistration | [experiments/preregistrations/preregistration.json](experiments/preregistrations/preregistration.json) |
| Campaign 2 preregistration | [experiments/campaign2/preregistration_campaign2.json](experiments/campaign2/preregistration_campaign2.json) |
| Second-order (baseline) | [experiments/second_order/g0_vs_g5_policy_yield.json](experiments/second_order/g0_vs_g5_policy_yield.json) |
| Second-order (campaign 2, 30 confirmatory episodes) | [experiments/campaign2/second_order_campaign2.json](experiments/campaign2/second_order_campaign2.json) |
| Equal-compute random control | [experiments/equal_compute/random_search_control.json](experiments/equal_compute/random_search_control.json) |
| Compounding (baseline) | [experiments/compounding/compounding.json](experiments/compounding/compounding.json) |
| Compounding (G0-G10) | [experiments/campaign2/compounding_g0_g10.json](experiments/campaign2/compounding_g0_g10.json) |
| Inheritance | [experiments/inheritance/inheritance.json](experiments/inheritance/inheritance.json) |
| Transfer (original synthetic) | [experiments/transfer/transfer_results.json](experiments/transfer/transfer_results.json) |
| Cross-domain transfer (SCHED/ROUTE) | [experiments/campaign2/cross_domain_transfer.json](experiments/campaign2/cross_domain_transfer.json) |
| PS1 objective-repair (exploratory) | [experiments/ps1_objective_repair/ps1_results.json](experiments/ps1_objective_repair/ps1_results.json) |
| Baseline snapshot (frozen G0-G5) | [experiments/baseline_snapshot/](experiments/baseline_snapshot/) |
| Stage 15 preregistration review, rev3 (not frozen, not authorized, not run) | [proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md), [hypothesis-to-test matrix](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/03_HYPOTHESIS_TEST_MATRIX.md), [statistical analysis plan](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/04_STATISTICAL_ANALYSIS_PLAN.md), [budget](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/05_RESOURCE_BUDGET.md) (Part I 21.45 M runs; full programme 56.80 M), [donor threshold](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/10_DONOR_THRESHOLD.md), [sealed domains and operator plan](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md), [external review package](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/12_EXTERNAL_REVIEW_PACKAGE.md) |

## Results / statistics / ablations / failures

| Item | Evidence |
|---|---|
| Generational comparison (G0-G5) | [JSON](results/statistics/generational_comparison.json), [CSV](results/statistics/generational_comparison.csv) |
| Generational comparison (G0-G10) | [JSON](results/statistics/generational_comparison_g0_g10.json) |
| G5 vs G0 | [results/statistics/g5_vs_g0.json](results/statistics/g5_vs_g0.json) |
| Second-order stats | [results/statistics/second_order.json](results/statistics/second_order.json) |
| Plateau diagnosis | [JSON](results/statistics/plateau_diagnosis.json), [report](reports/PLATEAU_DIAGNOSIS.md) |
| Frozen policy ablation | [results/ablations/frozen_policy_ablation.json](results/ablations/frozen_policy_ablation.json) |
| No-inheritance ablation | [results/ablations/no_inheritance_ablation.json](results/ablations/no_inheritance_ablation.json) |
| Known failures | [results/failures/known_failures.json](results/failures/known_failures.json) |
| Audit-kit flagged findings (Stage 17): RSI-SO-1 'partially supported' label not derivable from its preregistered rule; HDA `reproduce.sh` unusable by outsiders; HDA README 'external verification' unverifiable; stale Stage 13 freeze-manifest entry; 10 claims integrity-only | [latest audit report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/LATEST_AUDIT_REPORT.md), [replication guide (corrected script locations)](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/REPLICATE.md) |
| rev5 verifier 39/40 (stale main pin) | [diagnosis](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-rev5-verifier-diagnosis-2026-12-22/experiments/stage_17_rev5_verifier_diagnosis/REV5_VERIFIER_DIAGNOSIS.md) at `a014527`: the original 39/40 stands; a corrected protected-refs check is proposed separately (13/13 scenarios); not a 40/40 claim |

## Reports / status

| Item | Evidence |
|---|---|
| Main status page | [README.md](README.md) |
| Current status | [CURRENT_STATUS.md](CURRENT_STATUS.md) |
| Research overview | [RESEARCH_OVERVIEW.md](RESEARCH_OVERVIEW.md) |
| Acceptance matrix | [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md) |
| Limitations | [LIMITATIONS.md](LIMITATIONS.md) |
| Reproducibility | [REPRODUCIBILITY.md](REPRODUCIBILITY.md) |
| Timeline | [TIMELINE.md](TIMELINE.md) |
| Campaign 2 report | [reports/CAMPAIGN2_REPORT.md](reports/CAMPAIGN2_REPORT.md) |
| RSI progress report | [reports/RSI_PROGRESS.md](reports/RSI_PROGRESS.md) |
| Generational comparison report | [reports/GENERATIONAL_COMPARISON.md](reports/GENERATIONAL_COMPARISON.md) |
| PS1 objective-repair report | [reports/PS1_OBJECTIVE_REPAIR_REPORT.md](reports/PS1_OBJECTIVE_REPAIR_REPORT.md) |
| Machine-readable status | [status.json](status.json) |

## Verification / integrity

| Item | Evidence |
|---|---|
| Offline verifier | [verification/offline_verifier.py](verification/offline_verifier.py) |
| Tamper tests | [verification/tamper_tests/tamper_test.py](verification/tamper_tests/tamper_test.py) |
| SHA-256 manifest | [verification/SHA256SUMS.txt](verification/SHA256SUMS.txt) |
| Status generation script | [scripts/generate_status.py](scripts/generate_status.py) |
| CI workflow | [.github/workflows/verify.yml](.github/workflows/verify.yml) |
| Independent audit workflow (README badge; runs the Stage 17 kit on GitHub after every change to main and daily; started by the project's own repository, so a convenience, not independent) | [.github/workflows/independent-audit.yml](.github/workflows/independent-audit.yml), [runs](https://github.com/cainstudio/cain-42-rsi-x/actions/workflows/independent-audit.yml) |
| Stage 17 audit kit (one command: `sh independent_audit/run_audit.sh`) and Stage 17 verifier | [kit](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit), [negative controls](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/NEGATIVE_CONTROLS.md), [benchmark](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/BENCHMARK.md), [dependency map](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/DEPENDENCY_MAP.md), [verify17.py](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17/verify17.py), [run history](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/experiments/stage_17_history/README.md) |
| Stage 15 rev3 verifier and internal audit (documents and calculations only; not independent verification) | [verify15_rev3.py](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/verify15_rev3.py) (fresh anonymous clone PASS 27/27), [audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/14_AUDIT_rev3.md) (independent-method recalculation; 128/128 numerical reference tests), [audit history](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3_audit_history) (failed run preserved) |
| Stage 15 rev4 and rev5 verifiers (documents and calculations only; not independent verification) | [verify15_rev5.py](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/verify15_rev5.py), [verify15_rev4.py](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/verify15_rev4.py) |

## Source code

| Component | Path |
|---|---|
| Candidate generation | [improver/candidate_generation/generator.py](improver/candidate_generation/generator.py) |
| Invention engine | [improver/invention_engine/invent.py](improver/invention_engine/invent.py) |
| Adaptive selection | [improver/adaptive_selection/selector.py](improver/adaptive_selection/selector.py) |
| Self-modification | [improver/self_modification/self_modify.py](improver/self_modification/self_modify.py) |
| Evaluation engine | [improver/evaluation_engine/evaluator.py](improver/evaluation_engine/evaluator.py) |
| Baseline runner | [run_rsix.py](run_rsix.py) |
| Campaign 2 runner | [run_campaign2.py](run_campaign2.py) |

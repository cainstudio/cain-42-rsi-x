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

## Research branch additions
- C3 pilots: [experiments/c3_selection_power/](experiments/c3_selection_power/)
- Research update: [RSIX_RESEARCH_UPDATE_2026-12-18.md](RSIX_RESEARCH_UPDATE_2026-12-18.md) (written by another session)
- Non-author re-execution: [experiments/independent_reexecution_la90ab58/REPORT.md](experiments/independent_reexecution_la90ab58/REPORT.md)

## 11. Research-branch bottleneck audit + C3 pilot (inconclusive)

| Item | Evidence |
|---|---|
| Latest research update | [RSIX_RESEARCH_UPDATE_2026-12-18.md](RSIX_RESEARCH_UPDATE_2026-12-18.md) |
| Baseline audit | [RSIX_BASELINE_AUDIT.md](RSIX_BASELINE_AUDIT.md) |
| Architecture audit | [RSIX_ARCHITECTURE_AUDIT.md](RSIX_ARCHITECTURE_AUDIT.md) |
| Bottleneck map | [RSIX_BOTTLENECK_MAP.md](RSIX_BOTTLENECK_MAP.md) |
| Next research plan | [RSIX_NEXT_RESEARCH_PLAN.md](RSIX_NEXT_RESEARCH_PLAN.md) |
| C3 preregistration | [experiments/c3_selection_power/PREREGISTRATION.md](experiments/c3_selection_power/PREREGISTRATION.md) |
| C3 deviations | [experiments/c3_selection_power/DEVIATIONS.md](experiments/c3_selection_power/DEVIATIONS.md) |
| C3a calibration raw (INCONCLUSIVE) | [experiments/c3_selection_power/calibration_c3a.json](experiments/c3_selection_power/calibration_c3a.json) |
| C3b second-order pilot raw (NOT SUPPORTED/INCONCLUSIVE) | [experiments/c3_selection_power/pilot_c3b.json](experiments/c3_selection_power/pilot_c3b.json) |
| C3 runner | [experiments/c3_selection_power/run_c3.py](experiments/c3_selection_power/run_c3.py) |

C3a (4 episodes/mode, underpowered): dev +0.0070, two_stage -0.0942, holdout -0.1039; false-accept 0.50/0.50/0.75.  
C3b (8 episodes, pilot): selected-vs-frozen-G0 -0.0436 (95% CI [-0.1228,0.0355], p=0.413 normal approx); selected-vs-random +0.0184 (95% CI [-0.0998,0.1366]).

## 12. C4 confirmatory second-order test (INCONCLUSIVE / NOT SUPPORTED)

| Item | Evidence |
|---|---|
| C4 preregistration (committed before data) | [experiments/c4_second_order_confirmatory/PREREGISTRATION.md](experiments/c4_second_order_confirmatory/PREREGISTRATION.md) |
| C4 runner (executed from commit 13923fd) | [experiments/c4_second_order_confirmatory/run_c4.py](experiments/c4_second_order_confirmatory/run_c4.py) |
| C4 deviations log | [experiments/c4_second_order_confirmatory/DEVIATIONS.md](experiments/c4_second_order_confirmatory/DEVIATIONS.md) |
| C4 report | [experiments/c4_second_order_confirmatory/REPORT.md](experiments/c4_second_order_confirmatory/REPORT.md) |
| C4 raw per-episode data | [experiments/c4_second_order_confirmatory/results.json](experiments/c4_second_order_confirmatory/results.json) |
| C4 machine summary | [experiments/c4_second_order_confirmatory/summary.json](experiments/c4_second_order_confirmatory/summary.json) |

Selected vs frozen G0 +0.00138, 95% CI [-0.05011,0.05295], p=0.9588; selected vs random +0.05249, 95% CI [0.00633,0.10104]; selected vs no-change +0.02028, 95% CI [-0.02367,0.06264]. Independent validation gain selected 0.06553 vs frozen G0 0.08793. INCONCLUSIVE / NOT SUPPORTED.

## 13. SO2 validated-yield confirmatory study (INCONCLUSIVE / NOT SUPPORTED)

| Item | Evidence |
|---|---|
| SO2 preregistration (committed before data) | [experiments/so2_validated_confirmatory/PREREGISTRATION.md](experiments/so2_validated_confirmatory/PREREGISTRATION.md) |
| SO2 data-generation commit record | [experiments/so2_validated_confirmatory/DATA_GENERATION_COMMIT.md](experiments/so2_validated_confirmatory/DATA_GENERATION_COMMIT.md) |
| SO2 power analysis (N=72 from C4 variance) | [experiments/so2_validated_confirmatory/POWER_ANALYSIS.md](experiments/so2_validated_confirmatory/POWER_ANALYSIS.md) |
| SO2 power recomputation script | [experiments/so2_validated_confirmatory/power_analysis.py](experiments/so2_validated_confirmatory/power_analysis.py) |
| SO2 runner (executed from recorded commit) | [experiments/so2_validated_confirmatory/run_so2.py](experiments/so2_validated_confirmatory/run_so2.py) |
| SO2 raw per-episode data | [experiments/so2_validated_confirmatory/results.json](experiments/so2_validated_confirmatory/results.json) |
| SO2 machine summary | [experiments/so2_validated_confirmatory/summary.json](experiments/so2_validated_confirmatory/summary.json) |
| SO2 report | [experiments/so2_validated_confirmatory/REPORT.md](experiments/so2_validated_confirmatory/REPORT.md) |
| SO2 deviations log | [experiments/so2_validated_confirmatory/DEVIATIONS.md](experiments/so2_validated_confirmatory/DEVIATIONS.md) |
| SO2 external reproduction package | [experiments/so2_validated_confirmatory/external_repro/README.md](experiments/so2_validated_confirmatory/external_repro/README.md) |

Selected vs frozen G0 +0.01404, 95% CI [-0.01764,0.04465], Holm p=0.3902; selected vs random +0.02434, 95% CI [-0.00164,0.05200], Holm p=0.2712; selected vs no-change +0.01905, 95% CI [-0.00529,0.04389], Holm p=0.2754. All CIs include 0. INCONCLUSIVE / NOT SUPPORTED.

## 12. C4 confirmatory second-order test (preregistered, NO data yet)
| Item | Evidence |
|---|---|
| Preregistration | [experiments/c4_second_order_confirmatory/PREREGISTRATION.md](experiments/c4_second_order_confirmatory/PREREGISTRATION.md) |
| Runner | [experiments/c4_second_order_confirmatory/run_c4.py](experiments/c4_second_order_confirmatory/run_c4.py) |
| Deviations | [experiments/c4_second_order_confirmatory/DEVIATIONS.md](experiments/c4_second_order_confirmatory/DEVIATIONS.md) |

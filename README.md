# CAIN-42 RSI-X

## Recursive Self-Improvement Research

**AGI: NOT ESTABLISHED**  
**RSI: EXPERIMENTAL**  
**FULL RSI: NOT ESTABLISHED**

This repository is the public evidence headquarters for the CAIN-42 RSI-X research package (local evidence package published to GitHub). It contains source code, G0–G10 generation snapshots, invention provenance, preregistrations, raw/summary results, controls/ablations, failures, and verification tools.

**Current generation reached:** `G10` (experimental; generation number is not proof of compounding).  
**Independent external replications:** `0` (none documented).  
**Local verification (not independent replication):** offline verifier PASS (65 checks, 0 errors) and tamper tests PASS (3/3 detections) on the local package (2026-12-19). See [REPRODUCIBILITY.md](REPRODUCIBILITY.md).

## Research status summary (evidence-backed)

| Capability | Current evidence-backed status | Primary evidence |
|---|---|---|
| Solver improvement | **PARTIAL** | [G0-G10 comparison](results/statistics/generational_comparison_g0_g10.json), [Campaign 2 report](reports/CAMPAIGN2_REPORT.md) |
| Better improver | **IMPLEMENTED, NOT VALIDATED** | [improver source](improver/), [second-order 30-episode test](experiments/campaign2/second_order_campaign2.json) |
| Second-order RSI | **INCONCLUSIVE / NOT SUPPORTED** | [second-order 30-episode test](experiments/campaign2/second_order_campaign2.json) (CI crosses 0) |
| Autonomous invention | **PARTIAL** | [invention engine](improver/invention_engine/invent.py), [provenance](inventions/INVENTION_PROVENANCE.json), [candidates](inventions/candidates/) |
| Generational inheritance | **PARTIAL** (sealed scores re-execute; G2–G5 policy lineage does not re-execute from preserved code, see [re-execution](experiments/independent_reexecution_la90ab58/REPORT.md)) | [generations G0-G10](generations/), [lineage checks](verification/offline_verifier.py), [inheritance ablation](results/ablations/no_inheritance_ablation.json) |
| Sustained compounding | **NOT ESTABLISHED** | [compounding G0-G10](experiments/campaign2/compounding_g0_g10.json) (gain then plateau; small late gain) |
| Cross-domain transfer | **PARTIAL, SYNTHETIC** | [cross-domain transfer](experiments/campaign2/cross_domain_transfer.json), [original transfer](experiments/transfer/transfer_results.json) |
| Autonomous research | **PARTIAL** | [plateau diagnosis](reports/PLATEAU_DIAGNOSIS.md), [preregistration](experiments/campaign2/preregistration_campaign2.json), [PS1 objective repair](experiments/ps1_objective_repair/ps1_results.json) |
| Public reproducibility | **PARTIAL UNTIL EXTERNAL REPLICATION** | [offline verifier](verification/offline_verifier.py), [tamper tests](verification/tamper_tests/tamper_test.py), [checksums](verification/SHA256SUMS.txt) |

## Strongest measured results (synthetic, small-sample; read with uncertainty)

All results below are from the included synthetic harness (constructed REPAIR/MATH/CAUSAL and SCHED/ROUTE task families), not real-world benchmarks. Sample sizes are small (5 evaluation seeds for sealed metrics; 30 confirmatory meta-episodes for second-order).

| Result | Measurement | Notes / controls |
|---|---:|---|
| Sealed solver quality (G0) | 0.4584 | original sealed suite, 5 seeds [11,22,33,44,55] |
| Sealed solver quality (G5) | 0.5648 | +0.1064 vs G0 (bootstrap p=0.0000, small sample) |
| Sealed solver quality (G10) | 0.5723 | +0.00748 vs G5; +0.1139 vs G0; plateau dominates |
| Random-search control (same per-gen budget, no inheritance) | 0.4441 | [equal-compute control](experiments/equal_compute/random_search_control.json) |
| Second-order policy-yield delta (selected post-G5 vs G0, 30 episodes) | +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 | **INCONCLUSIVE / NOT SUPPORTED** (CI crosses 0) |
| Original transfer (unseen split/budget shift, synthetic) | G0 0.4853 → G5 0.7192 (random 0.4999) | same synthetic family, distribution shift |
| Cross-domain transfer (SCHED/ROUTE synthetic families) | G0 0.5815, G5 0.7530, G10 0.7396 (random 0.5138) | different synthetic families; no post-G5 gain |


## Research navigation (updated 19 Dec 2026)
- **[RSIX_RESEARCH_UPDATE_2026-12-18.md](RSIX_RESEARCH_UPDATE_2026-12-18.md):** what was tested after the G0–G10 publication, what failed, and what is still open.
- **C3 selection/power pilots (this branch; inconclusive):** [`experiments/c3_selection_power/`](experiments/c3_selection_power/).
- **Audits:** this branch, [`RSIX_BASELINE_AUDIT.md`](RSIX_BASELINE_AUDIT.md) and siblings. Independent audit, G0–G5 re-execution and the preregistered SO2 study are on branch `research/b731b1` (`research/b731b1/`).
- **C4 confirmatory second-order test: PREREGISTERED, no data yet.** [preregistration](experiments/c4_second_order_confirmatory/PREREGISTRATION.md), [runner](experiments/c4_second_order_confirmatory/run_c4.py), [deviations](experiments/c4_second_order_confirmatory/DEVIATIONS.md). These were committed before any confirmatory run.
- **Known corrections to the status table above:** the G0–G5 policy lineage did **not** reproduce on re-execution, and "autonomous invention" is template parameterisation. See §8 and §10 of the update.

- [Non-author re-execution (LA session 90ab58)](experiments/independent_reexecution_la90ab58/REPORT.md): C3a/C3b re-execute identically; G0–G5 from `baseline_snapshot/code` reproduces the sealed scores but not the policy lineage or the second-order test (43/88 artifacts differ).

## Central unresolved scientific question

**Can RSI-X independently improve its own improvement process, demonstrate that improvement under equal-compute controls, and repeatedly inherit further validated improvements?**

**Current answer: NOT ESTABLISHED.**

## Read this first

- [RSIX_RESEARCH_UPDATE_2026-12-18.md](RSIX_RESEARCH_UPDATE_2026-12-18.md) — **latest research update (audit + C3 pilot/calibration, includes negative/inconclusive results)**
- [CURRENT_STATUS.md](CURRENT_STATUS.md) — plain-language current status
- [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md) — direct links to every major claim/artifact
- [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md) — claim-by-claim status gates
- [REPRODUCIBILITY.md](REPRODUCIBILITY.md) — how to verify/reproduce locally
- [LIMITATIONS.md](LIMITATIONS.md) — what this does *not* show
- [TIMELINE.md](TIMELINE.md) — G0–G10 and campaign timeline
- [RESEARCH_OVERVIEW.md](RESEARCH_OVERVIEW.md) — architecture and experiment map
- [status.json](status.json) — machine-readable status

## Research navigation (for external audit)

- **Baseline / frozen evidence (G0–G10):** [generations/](generations/), [reports/summary.json](reports/summary.json), [reports/campaign2_summary.json](reports/campaign2_summary.json), [results/statistics/](results/statistics/)
- **Bottleneck audit (this branch):** [RSIX_BASELINE_AUDIT.md](RSIX_BASELINE_AUDIT.md), [RSIX_ARCHITECTURE_AUDIT.md](RSIX_ARCHITECTURE_AUDIT.md), [RSIX_BOTTLENECK_MAP.md](RSIX_BOTTLENECK_MAP.md), [RSIX_NEXT_RESEARCH_PLAN.md](RSIX_NEXT_RESEARCH_PLAN.md)
- **C3 selection/power pilot (preregistered, small, inconclusive):** [experiments/c3_selection_power/PREREGISTRATION.md](experiments/c3_selection_power/PREREGISTRATION.md), [experiments/c3_selection_power/calibration_c3a.json](experiments/c3_selection_power/calibration_c3a.json), [experiments/c3_selection_power/pilot_c3b.json](experiments/c3_selection_power/pilot_c3b.json), [experiments/c3_selection_power/DEVIATIONS.md](experiments/c3_selection_power/DEVIATIONS.md)
- **C4 confirmatory second-order test (INCONCLUSIVE/NOT SUPPORTED):** [experiments/c4_second_order_confirmatory/PREREGISTRATION.md](experiments/c4_second_order_confirmatory/PREREGISTRATION.md), [results](experiments/c4_second_order_confirmatory/results.json), [report](experiments/c4_second_order_confirmatory/REPORT.md)
- **SO2 validated-yield confirmatory study (PREREGISTERED before data; INCONCLUSIVE/NOT SUPPORTED):** [preregistration](experiments/so2_validated_confirmatory/PREREGISTRATION.md), [power analysis](experiments/so2_validated_confirmatory/POWER_ANALYSIS.md), [results](experiments/so2_validated_confirmatory/results.json), [report](experiments/so2_validated_confirmatory/REPORT.md), [external reproduction package](experiments/so2_validated_confirmatory/external_repro/README.md)
- **Invention/provenance boundary:** [improver/invention_engine/invent.py](improver/invention_engine/invent.py), [inventions/INVENTION_PROVENANCE.json](inventions/INVENTION_PROVENANCE.json) (human-authored templates/validator/operator vs machine-applied selection/mutation/instantiation)
- **Verification:** [verification/offline_verifier.py](verification/offline_verifier.py), [verification/tamper_tests/tamper_test.py](verification/tamper_tests/tamper_test.py), [verification/SHA256SUMS.txt](verification/SHA256SUMS.txt)


## What is in this repo

- `improver/` — candidate generation, invention engine, adaptive selection, self-modification, evaluation.
- `generations/G0..G10/` — immutable generation snapshots (config/mechanism/policy/candidates/evals/lineage/invented).
- `inventions/` — provenance + candidate/validated synthesized mechanism programs.
- `experiments/` — preregistrations, equal-compute controls, second-order, compounding, inheritance, transfer, PS1 objective repair, campaign 2.
- `results/` — statistics, ablations, failures, plateau diagnosis.
- `verification/` — offline verifier, tamper tests, SHA-256 manifest.
- `reports/` — human-readable reports.

## Reproduce / verify locally

```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

(Full rerun commands are in [REPRODUCIBILITY.md](REPRODUCIBILITY.md). `run_campaign2.py` mutates campaign artifacts and should not be rerun for publication verification.)

## Non-negotiable status

- **AGI: NOT ESTABLISHED.**
- **RSI: EXPERIMENTAL.**
- **FULL RSI: NOT ESTABLISHED.**
- Publication of evidence is not independent replication.
- Local verifier/tamper PASS is not proof of full RSI.
- A solver improvement is not proof of second-order RSI.
- A generation number is not proof of compounding.

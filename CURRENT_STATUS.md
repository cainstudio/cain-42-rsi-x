# Current Status (RSI-X)

**Date:** 2026-12-19 (last evidence package update committed locally; see git history for commit timestamp)  
**AGI: NOT ESTABLISHED | RSI: EXPERIMENTAL | FULL RSI: NOT ESTABLISHED**  
**Current generation reached:** G10  
**Independent external replications:** 0

## Plain-language summary
RSI-X is a small, local, synthetic-harness research system that tries to improve how it searches for solver mechanisms. It produced a real measured solver improvement from G0 to G1/G5/G10 on a sealed synthetic suite and preserved generation lineage/evidence. It did **not** demonstrate statistically supported second-order self-improvement (the improver becoming reliably better at improving), and it did **not** show sustained compounding across generations. Transfer gains were observed on synthetic task-family shifts, not real-world domains.

## What is supported by evidence in this repo
- Runnable source code and G0–G10 immutable generation snapshots exist. ([generations/](generations/), [improver/](improver/))
- G10 sealed mean quality (0.5723) > G0 (0.4584) on the original synthetic sealed suite (5 seeds). ([results/statistics/generational_comparison_g0_g10.json](results/statistics/generational_comparison_g0_g10.json))
- The holdout gate rejected some dev-positive candidates (plateau diagnosis). ([reports/PLATEAU_DIAGNOSIS.md](reports/PLATEAU_DIAGNOSIS.md))
- Invention candidates were grammar-synthesized, AST/sandbox-validated, and logged with provenance. ([inventions/INVENTION_PROVENANCE.json](inventions/INVENTION_PROVENANCE.json))
- Offline verifier and tamper tests pass locally. ([verification/offline_verifier.py](verification/offline_verifier.py), [verification/tamper_tests/tamper_test.py](verification/tamper_tests/tamper_test.py))

## What is NOT established
- No statistically supported second-order RSI: 30-episode confirmatory delta +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 (inconclusive). ([experiments/campaign2/second_order_campaign2.json](experiments/campaign2/second_order_campaign2.json))
- No sustained compounding: G1 jump then plateau; small late G10 gain; no repeated multi-generation compounding. ([experiments/campaign2/compounding_g0_g10.json](experiments/campaign2/compounding_g0_g10.json))
- No real-world/cross-domain transfer proof: transfer is within synthetic task families only. ([experiments/campaign2/cross_domain_transfer.json](experiments/campaign2/cross_domain_transfer.json))
- No independent external replication (0). Local PASS is not independent replication.
- No AGI, no full RSI.

## Research-branch update (audit + C3 pilot, no claim upgrade)

See [RSIX_RESEARCH_UPDATE_2026-12-18.md](RSIX_RESEARCH_UPDATE_2026-12-18.md). Added audit docs and a preregistered C3 selection/power pilot on `research/audit-and-c2plus`.
- C3a calibration (4 episodes/mode, underpowered): dev +0.0070 (CI [-0.1135,0.1275], false-accept 0.50), two_stage -0.0942 (CI [-0.2876,0.0992], false-accept 0.50), holdout -0.1039 (CI [-0.2149,0.0070], false-accept 0.75). **INCONCLUSIVE.**
- C3b second-order pilot (8 episodes): selected-vs-frozen-G0 -0.0436 (95% CI [-0.1228,0.0355], p=0.413 normal approx); selected-vs-random +0.0184 (95% CI [-0.0998,0.1366]). **NOT SUPPORTED / INCONCLUSIVE.**
- Status unchanged: AGI NOT ESTABLISHED / RSI EXPERIMENTAL / FULL RSI NOT ESTABLISHED.

## C4 confirmatory second-order test (run from commit 13923fd, INCONCLUSIVE/NOT SUPPORTED)

Preregistered runner committed before data. 30 paired episodes per group, equal-budget primary comparison plus random/no-change/2x-compute controls. Selected vs frozen G0: +0.00138, 95% CI [-0.05011,0.05295], p=0.9588; selected vs random +0.05249 (CI [0.00633,0.10104]); selected vs no-change +0.02028 (CI [-0.02367,0.06264]). Independent validation gain: selected 0.06553 vs frozen G0 0.08793. Preregistered gate failed. **No claim upgrade.** See [C4 report](experiments/c4_second_order_confirmatory/REPORT.md).

## SO2 validated-yield confirmatory study (executed from e8a12cd; INCONCLUSIVE/NOT SUPPORTED)

Preregistered before data. N=72 paired episodes/group, disjoint confirmation suite, equal-budget controls, 2x-compute control, and Holm correction over three co-primary comparisons. Selected vs frozen G0 +0.01404, 95% CI [-0.01764,0.04465], Holm p=0.3902; selected vs random +0.02434, 95% CI [-0.00164,0.05200], Holm p=0.2712; selected vs no-change +0.01905, 95% CI [-0.00529,0.04389], Holm p=0.2754. All CIs include 0; preregistered gate failed. **No claim upgrade.** See [SO2 report](experiments/so2_validated_confirmatory/REPORT.md).

## Evidence states used
- **Locally verified**: checked by included verifier/tamper tests in this environment.
- **Published**: present in this GitHub repository commit.
- **Independently reproduced**: reproduced by an independent operator/environment (none documented).
- **Unverified**: not checked/reproduced.

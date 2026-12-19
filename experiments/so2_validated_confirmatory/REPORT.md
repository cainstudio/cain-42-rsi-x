# SO2 Validated-Yield Confirmatory Study — Results (2026-12-19)

**Status:** PREREGISTERED before data; executed from `e8a12cdec57b3730598a11e636ebdbc69edb7ef9`.
**Decision:** **INCONCLUSIVE / NOT SUPPORTED.** No scientific claim upgrade.

## Design actually executed

Exactly the preregistered defaults:
- N=72 paired episodes per group (power analysis from C4 paired validation-gain variance; MDE +0.05, Holm m=3, power 0.80).
- Primary endpoint: validated discovery yield on disjoint confirmation suite `so2_val_*` / split `confirm`, 6 tasks per domain, seeds [0,1,2].
- Five groups: frozen G0, selected improver, random policy, no-change, extra-compute (2x discovery budget).
- Equal discovery/eval budget for primary groups: 24/16. Validation evaluation charged identically to every group.
- Policy selection was screened on dev-only tasks before confirmation; confirmation data were not used for selection.

## Group results (primary endpoint: validated yield)

| Group | n | Validated yield mean | SD | Bootstrap 95% CI | In-sample yield mean (secondary) | Mean total oracle calls |
|---|---:|---:|---:|---:|---:|---:|
| frozen_g0 | 72 | 0.06345 | 0.08631 | see summary.json | 0.19592 | 5,328 |
| selected_improver | 72 | 0.07750 | 0.09217 | see summary.json | 0.21025 | 5,328 |
| random_policy | 72 | 0.05315 | 0.08715 | see summary.json | 0.19889 | 5,328 |
| no_change | 72 | 0.05845 | 0.09243 | see summary.json | 0.19597 | 5,328 |
| extra_compute | 72 | 0.04139 | 0.09071 | see summary.json | 0.19716 | 8,784 |

Primary groups had identical discovery oracle calls (3,600 mean), validation oracle calls (1,728 mean), and total oracle calls (5,328 mean). Extra-compute used 7,056 discovery oracle calls but the same 1,728 validation calls; its higher total is explicit, not hidden.

## Co-primary comparisons (validated yield, Holm over m=3)

| Comparison | Mean delta | SD | Bootstrap 95% CI | Raw permutation p (two-sided) | Holm-adjusted p |
|---|---:|---:|---:|---:|---:|
| selected - frozen G0 | +0.01404 | 0.13692 | [-0.01764, +0.04465] | 0.3902 | 0.3902 |
| selected - random | +0.02434 | 0.11780 | [-0.00164, +0.05200] | 0.0904 | 0.2712 |
| selected - no-change | +0.01905 | 0.10823 | [-0.00529, +0.04389] | 0.1377 | 0.2754 |

Normal-approx paired p-values are also in `summary.json`.

**Secondary extra-compute (frozen G0 with 2x discovery) - frozen G0:** -0.02206, bootstrap 95% CI [-0.05075, +0.00748]. More discovery compute did not produce a validated gain in this harness.

## Interpretation

The preregistered gate required all three primary deltas > 0, all three bootstrap CIs excluding 0, and all three Holm-adjusted p-values < 0.05. All three point estimates are positive, but **every CI includes 0** and every Holm-adjusted p is far above 0.05. Therefore the study is **INCONCLUSIVE / NOT SUPPORTED**.

The in-sample discovery-yield means (selected 0.21025 vs frozen G0 0.19592) are larger than the validated-yield deltas, again illustrating that the in-sample objective can overstate improvement. This is a measurement diagnosis, not evidence of second-order RSI.

## Integrity

- Raw: `results.json`; machine summary: `summary.json`.
- External recomputation from raw: `python3 experiments/so2_validated_confirmatory/external_repro/verify_summary.py ...` → PASS (0 errors).
- Artifact hashes: `external_repro/ARTIFACT_SHA256.txt`.
- No deviations from preregistration (see `DEVIATIONS.md`).

## Status

**AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. FULL RSI: NOT ESTABLISHED.**
This study does not establish second-order RSI, compounding, autonomous invention, independent replication, or AGI.

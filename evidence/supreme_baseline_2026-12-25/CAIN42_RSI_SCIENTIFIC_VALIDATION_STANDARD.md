# CAIN-42 RSI Scientific Validation Standard

**Version:** 0.1-DRAFT (planning artifact)  
**Date:** 2026-12-25  
**Status:** Standard definition only. Does not upgrade existing RSI results.

## 1. Claim separation

The following claims must be proven separately:

1. **Ordinary optimization** - a candidate scores better on a fixed objective.
2. **Candidate improvement** - an adopted candidate outperforms its parent on preregistered evaluation.
3. **Improvement of improvement process** - the mechanism that finds candidates improves.
4. **Second-order improvement** - meta-improver yields better discovery outcomes under matched budgets.
5. **Generational transfer** - gain holds on held-out/fresh task families.
6. **Sustained compounding** - repeated generations produce nontrivial cumulative gains beyond noise/plateau.
7. **Independently replicated recursive improvement** - independent team reproduces the full claim.

No claim may be inferred from a lower-level claim.

## 2. Minimum experimental controls

- Frozen preregistration (question, metrics, seeds rule, budgets, stop/decision rule, analysis plan).
- Immutable experiment inputs/manifests.
- Matched compute budgets.
- Equal evaluation budgets.
- Independent evaluation data / sealed holdouts.
- Randomized seeds with preregistered selection.
- Random-search control.
- Frozen-policy control.
- Human-designed baseline/control where applicable.
- Multiple independent lineages.
- Held-out task families / fresh-task evaluation.
- Confidence intervals and effect sizes.
- Statistical power analysis (before confirmatory claim).
- Multiple-comparison correction when needed.
- Negative-result preservation.
- Reproducibility manifests.
- Independent reproduction.

## 3. Decision rules

- **SUPPORTED (scoped):** preregistered metric improves, CI excludes zero in declared direction (or preregistered equivalent), effect is material, controls matched, no integrity violations.
- **INCONCLUSIVE:** CI crosses zero / underpowered / mixed controls / protocol ambiguity.
- **NOT SUPPORTED:** no improvement or worse than controls.
- **INVALID:** integrity breach, leakage, unlogged deviation, missing evidence, or metric/protocol substitution.

## 4. Current CAIN-42 RSI evidence mapping (from inspected baseline)

| Claim | Current evidence | Status |
|---|---|---|
| Ordinary optimization / candidate improvement (scoped synthetic) | G0->G1/G5/G10 sealed mean quality improvement in synthetic harness (per CURRENT_STATUS) | PARTIALLY VERIFIED (local, synthetic, no independent replication) |
| Improvement of improvement process | Policy self-mod present; confirmatory second-order result inconclusive | NOT ESTABLISHED |
| Second-order improvement | Delta +0.00525, 95% CI [-0.02055,+0.03087], p=0.332; naming sensitivity warning | INCONCLUSIVE / NOT SUPPORTED for superiority claim |
| Generational transfer | Synthetic SCHED/ROUTE family shift only | PARTIAL (synthetic only) |
| Sustained compounding | G1 jump then plateau; small late G10 gain | NOT ESTABLISHED |
| Independently replicated recursive improvement | 0 documented | NOT ESTABLISHED |

## 5. Required next scientific package (not authorized/executed)

1. **Preregistered confirmatory second-order study**: predefine primary endpoint, sample size/power, seed policy, stopping rule, and analysis.
2. **Causal ablation**: isolate adopted mechanism/policy change; show gain disappears or changes when change removed.
3. **Holdout integrity proof**: cryptographically logged holdout access; evaluator separation.
4. **Multi-lineage replication**: >=3 independent lineages, same prereg protocol.
5. **Fresh-task transfer**: genuinely unseen task families, not budget/split variants only.
6. **Compounding test**: preregistered trend criterion over >=N generations with controls.
7. **Independent reproduction**: external operator runs published package and obtains compatible result.

## 6. Reporting obligations

Every report must include: prereg hash/commit, exact code commit, manifests, seeds, budgets, raw results, negative results, deviations, CI/effect sizes/p-values (as applicable), and claim status. Missing data => NOT VERIFIED.

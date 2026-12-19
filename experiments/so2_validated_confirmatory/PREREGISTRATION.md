# SO2 Preregistration — Validated-Yield Confirmatory Study (RSI-X)

**Status:** PREREGISTERED before data generation.  
**Date:** 2026-12-19  
**Branch:** `research/audit-and-c2plus`  
**Rule:** This preregistration, `POWER_ANALYSIS.md`, `power_analysis.py`, `run_so2.py`, and the external-reproduction package must be committed before any SO2 confirmatory data is generated. The exact data-generation commit is recorded in `COMMIT_BEFORE_DATA.md`. No hyperparameters, comparisons, or stopping rules may be changed after data generation.

## 1. Research question

Does a policy selected by RSI-X's improver produce a higher **validated** discovery yield than frozen G0 and control policies on disjoint confirmation tasks, under equal compute accounting?

This is a second-order improver-benefit test. It does **not** establish full RSI, compounding RSI, autonomous invention, independent replication, or AGI.

## 2. Primary endpoint (validated, not in-sample)

Per paired episode `e`, for each policy `p`:

`validated_yield(p,e) = mean_quality(best_mechanism_discovered_by_p on confirmation suite e, seeds [0,1,2]) - mean_quality(baseline_mechanism on the same confirmation suite and seeds)`.

- Confirmation suite: `make_task_suite(f"so2_val_{e}", "confirm", val_per_domain=6, budget=eval_budget)`.
- The in-sample discovery yield returned by `evaluate_policy` is recorded as secondary only.
- Primary metric is the paired difference `validated_yield(selected) - validated_yield(control)`.

## 3. Groups

All groups use `eval_budget=16`, `dev_per_domain=3`, and `invention_quota<=4`.

1. `frozen_g0` — default G0 policy, `discovery_budget=24`.
2. `selected_improver` — policy selected by the preregistered screen below, `discovery_budget=24`.
3. `random_policy` — one mutation from the same policy-mutation operator with fixed seed `20261220`, `discovery_budget=24`.
4. `no_change` — identity control (copy of G0, no mutation), `discovery_budget=24`.
5. `extra_compute` — frozen G0 with `discovery_budget=48` (2x). Reported as an additional-compute control, not part of the equal-budget primary comparisons.

## 4. Selection (fixed before confirmation)

- Generate K=8 policy mutations from `DEFAULT_POLICY` using `propose_policy_mutation` with fixed RNG seed `20261219`.
- Cap each to the preregistered budgets and `invention_quota<=4`.
- Screen each on S=3 dev-only episodes with salt `so2_screen_{policy_id}_{k}`, `dev_per_domain=3`, `seeds=[0]`.
- Select argmax mean in-screen `evaluate_policy.improvement`. Ties broken by candidate order.
- Freeze the selected policy before any confirmation data is generated.
- Random control is an independent single policy mutation with fixed seed `20261220`, not selected using confirmation data.

## 5. Design and separation

- **N = 72 paired confirmation episodes per group** (from power analysis in `POWER_ANALYSIS.md`; minimum 72; no early stopping).
- Same episode index uses the same confirmation suite across all groups.
- Screen salt (`so2_screen_*`), policy-discovery salt (`so2_confirm_{label}_{ep}`), and confirmation-validation salt (`so2_val_{ep}`) are disjoint. Split labels are `dev`, `dev`, and `confirm` respectively.
- No peeking: no confirmation data inspected or analyzed until all N episodes for all groups complete.
- Evaluation seeds fixed: discovery `[0]` (matching prior harness), validation `[0,1,2]`.

## 6. Equal-budget accounting

- Discovery and validation oracle calls are recorded per episode and per group.
- All primary groups receive identical discovery budget (24), eval budget (16), task counts, and validation cost.
- The validation evaluation cost (baseline + best mechanism on the same confirmation suite) is charged identically to every group.
- `extra_compute` receives 2x discovery budget (48) but identical validation cost; total oracle calls are reported so any gain can be attributed to compute, not evaluation asymmetry.

## 7. Statistics and decision rules

- Three co-primary paired comparisons (m=3): selected vs frozen G0, selected vs random, selected vs no-change.
- For each: report mean delta, SD, bootstrap 95% CI (5000 resamples, seed fixed), raw two-sided paired sign-flip permutation p (10000 permutations), normal-approx paired p, and Holm-adjusted p over the m=3 permutation p-values (family-wise alpha 0.05).
- Holm thresholds are computed from sorted raw p-values; adjusted p-values are clipped at 1.0.
- **Supported claim rule:** all three primary deltas > 0, all three bootstrap CI lower bounds > 0, and all three Holm-adjusted p-values < 0.05. If any condition fails: **INCONCLUSIVE / NOT SUPPORTED**.
- Extra-compute is secondary and does not affect the claim gate.
- No upgrade to “second-order RSI”, “compounding RSI”, or “AGI” from this experiment alone.

## 8. Integrity and outputs

- Runner records the exact `git_commit` at execution time.
- Raw per-episode data: `experiments/so2_validated_confirmatory/results.json`.
- Machine summary: `experiments/so2_validated_confirmatory/summary.json`.
- Human report: `experiments/so2_validated_confirmatory/REPORT.md` (added after run).
- Deviations: `experiments/so2_validated_confirmatory/DEVIATIONS.md`.
- External reproduction package: `experiments/so2_validated_confirmatory/external_repro/` (recomputes from raw without trusting CAIN conclusions).

## 9. Stopping / deviations

No early stopping. Any parameter change, episode removal, different seed, different comparison set, or post-hoc endpoint change is a deviation and invalidates the confirmatory claim; record it in `DEVIATIONS.md`.

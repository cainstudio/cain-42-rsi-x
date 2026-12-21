# Stage 12 Preregistered Experiment: Breaking the Generational Plateau & Testing Repeatable Second-Order RSI

**AGI: NOT ESTABLISHED · FULL RSI CLOSURE: NOT ESTABLISHED · External replication: NOT REPLICATED**

- **Campaign target verdict (Repeatable Second-Order RSI):** **NOT FULLY ESTABLISHED — see unproven criteria below**
- Frozen code & preregistration: commit `0a040439c8` (tree clean at start: `False`). Prereg SHA-256: `a6f2bf09cfc73566…`.
- Authorization: Ed25519 grant `cain42_stage12_a6f2bf09` (hash `64b082a612b2faf0…`); offline ledger verification: **True** (1008 gens, 1762560 oracle runs).
- Run window: `2026-12-21T16:43:58Z` to `2026-12-21T17:07:57Z` on 6 CPUs (6 workers; Phase A 530.8s, Phase B 601.1s, Test 161.2s, Gate 105.4s, Gov 37.5s).
- Independent verifier (`verifier/verify12.py`, zero imports from `src/` or `run12.py`): **FAIL** (15 checks, 1 failed).

## 1. Preregistered Confirmatory Hypotheses

### Phase A: Plateau-Breaking & First-Order Generational Improvement (Holm familywise α = 0.05)

| Hypothesis | Mean diff | One-sided 95% LB | p | Holm thr | Verdict |
|---|---|---|---|---|---|
| H1_plateau_repeatability | +0.0833 | -0.1667 | 0.3925 | 0.0500 | **NOT SUPPORTED** |
| H2_S12_vs_best_fixed | +0.0460 | +0.0348 | 0.0000 | 0.0100 | **SUPPORTED** |
| H3_S12_vs_S11_ORIG | +0.0056 | -0.0122 | 0.3077 | 0.0250 | **NOT SUPPORTED** |
| H4_S12_vs_RAND12 | +0.0223 | +0.0063 | 0.0138 | 0.0125 | **NOT SUPPORTED** |
| H5_S12_vs_LEGACY | +0.0222 | +0.0040 | 0.0188 | 0.0167 | **NOT SUPPORTED** |

### Phase B: Second-Order RSI on Unseen Domains (`SCHED`, `ROUTE`) with Task Solution Reset (Paired, Holm α = 0.05)

| Hypothesis | Estimand | Mean diff | One-sided 95% LB | p | Holm thr | Verdict |
|---|---|---|---|---|---|---|
| H10_SO_unseen_score_B_FULL_vs_B_NONE_FROZEN | `unseen_test_mean` | +0.0139 | +0.0038 | 0.0078 | 0.0100 | **SUPPORTED** |
| H6_SO_cycles_B_FULL_vs_B_NONE_ADAPT | `retained_cycles_per_lineage` | +0.2500 | -0.0833 | 0.1527 | 0.0167 | **NOT SUPPORTED** |
| H7_SO_cycles_B_FULL_vs_B_NONE_FROZEN | `retained_cycles_per_lineage` | +0.2500 | -0.0833 | 0.1612 | 0.0250 | **NOT SUPPORTED** |
| H8_SO_process_only_B_META_vs_B_NONE_FROZEN | `retained_cycles_per_lineage` | +0.4167 | +0.0833 | 0.0253 | 0.0125 | **NOT SUPPORTED** |
| H9_SO_cycles_B_FULL_vs_B_PLACEBO | `retained_cycles_per_lineage` | -0.2500 | -0.5000 | 1.0000 | 0.0500 | **NOT SUPPORTED** |

### Non-Negotiable Calibration & Governance Gates

- **H11 Task-Resampled Gate Calibration (`SUPPORTED`):** valid arm-permutation null false-retain rate = `10/200` (`0.0500`, 95% Clopper-Pearson CI `[0.0242, 0.09]`, one-sided upper95 `0.0833` ≤ `0.085`); run-level Bonferroni rate `0.0900`; naive rule rate `0.6800`; positive-control power = `55/60` (`0.917` ≥ `0.85`).
- **H12 Governance, Authorization & Continuity (`SUPPORTED`):** fail-closed negative auth tests `5/5` PASS (missing grant, bad Ed25519 signature, wrong prereg hash, expired grant, budget too small); real SIGKILL (`rc=-9`, alive `True`) + fresh PID (`True`) byte-identical checkpoints (`True`), identical final hash (`True`), ledger reconciled (`True`), duplicate execution blocked (`True`), checkpoint tamper refused (`True`), ledger tamper refused (`True`).

## 2. Repeatability & Plateau-Breaking Breakdown (Phase A: `REPAIR, MATH, CAUSAL`, B ∈ {16, 32}, R = 12 lineages × G = 8 gens)

| Arm | Combined Test (T_orig+T_budget)/2 | T_orig (B=16) | T_budget (B=32) | T_transfer (unseen) | T_unseen_stress | Mean Cycles | Strict Multi-Cycle (≥2) | Plateau (≤1) | Structural Cycles | Runs / Cycle | Retains Not Better on Test |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S12 | 0.7698 | 0.6842 | 0.8555 | 0.7564 | 0.8383 | 1.25 | 3/12 | 8/12 | 15 | 11674 | 0/15 |
| S12_FROZEN | 0.7535 | 0.6696 | 0.8373 | 0.7591 | 0.8229 | 1.00 | 0/12 | 11/12 | 12 | 14592 | 1/12 |
| S12_NOLIB | 0.7638 | 0.6799 | 0.8477 | 0.7528 | 0.8219 | 1.17 | 2/12 | 10/12 | 14 | 12507 | 0/14 |
| S11_ORIG | 0.7643 | 0.6841 | 0.8445 | 0.7508 | 0.8285 | 0.92 | 2/12 | 9/12 | 11 | 15918 | 0/11 |
| RAND12 | 0.7475 | 0.6700 | 0.8251 | 0.7490 | 0.8014 | 0.75 | 1/12 | 11/12 | 9 | 19456 | 1/9 |
| LEGACY | 0.7476 | 0.6621 | 0.8331 | 0.7277 | 0.8111 | 2.92 | - | - | - | 5003 | - |

Equal compute Phase A (all 6 arms × 12 lineages): **True** (`[14592]` runs/lineage).

## 3. Second-Order RSI Breakdown (Phase B: Unseen `SCHED, ROUTE`, B ∈ {20, 36}, Solution Reset, R = 12 paired lineages × G = 6 gens)

| Arm | Inherits | Mean Cycles | Total Cycles | Strict Multi-Cycle (≥2) | Plateau (≤1) | Func. Inh. Prim Cycles | Novel (No Inh. Prim) Cycles | Process Self-Corrections | Combined Unseen Test | Test Gain / 10k Runs | Runs / Cycle |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B_FULL | meta + lib (S12) | 1.17 | 14 | 2/12 | 10/12 | 9 | 5 | 101 | 0.8420 | +0.0809 | 8475 |
| B_META_ONLY | meta only (S12) | 1.33 | 16 | 4/12 | 8/12 | 0 | 16 | 118 | 0.8475 | +0.0865 | 7416 |
| B_LIB_ONLY | lib only (S12, frozen) | 1.42 | 17 | 4/12 | 7/12 | 12 | 5 | 0 | 0.8455 | +0.0844 | 6980 |
| B_NONE_ADAPT | none (adaptive) | 0.92 | 11 | 1/12 | 11/12 | 0 | 11 | 115 | 0.8341 | +0.0728 | 10787 |
| B_NONE_FROZEN | none (frozen) | 0.92 | 11 | 0/12 | 11/12 | 0 | 11 | 0 | 0.8281 | +0.0669 | 10787 |
| B_PLACEBO | meta + lib (RAND12) | 1.42 | 17 | 5/12 | 7/12 | 9 | 8 | 103 | 0.8448 | +0.0837 | 6980 |

Equal compute Phase B (all 6 arms × 12 lineages): **True** (`[9888]` runs/lineage).

## 4. Fixed Baselines (Untouched Test Suites)

| Baseline | T_orig (B=16) | T_budget (B=32) | T_transfer (B=20) | T_transfer_b36 (B=36) | T_unseen_stress |
|---|---|---|---|---|---|
| `dsl_greedy` | 0.6550 | 0.7927 | 0.7320 | 0.8526 | 0.7607 |
| `dsl_thompson` | 0.6266 | 0.8109 | 0.6890 | 0.8886 | 0.7698 |
| `dsl_ucb1` | 0.4803 | 0.7237 | 0.5692 | 0.8943 | 0.7500 |
| `legacy_baseline_eps0.3` | 0.5042 | 0.7069 | 0.5833 | 0.8662 | 0.7513 |
| `legacy_thompson` | 0.5042 | 0.7076 | 0.5728 | 0.8740 | 0.7500 |
| `legacy_ucb` | 0.5042 | 0.7237 | 0.5878 | 0.8943 | 0.7624 |

## 5. Exploratory Analyses (NOT Preregistered)

- `phase_a_S12_T_unseen_stress_vs_best_fixed`: +0.0685
- `phase_a_S12_vs_S12_FROZEN_cycles`: diff=+0.2500, lb95=-0.0833, p=0.1628
- `phase_a_S12_vs_S12_NOLIB_cycles`: diff=+0.0833, lb95=-0.3333, p=0.4319
- `phase_b_B_FULL_vs_B_LIB_ONLY_cycles`: diff=-0.2500, lb95=-0.5000, p=1.0000
- `phase_b_B_FULL_vs_B_NONE_FROZEN_gain_per_10k`: diff=+0.0140, lb95=+0.0041, p=0.0071
- `phase_b_B_LIB_ONLY_vs_B_NONE_FROZEN_cycles`: diff=+0.5000, lb95=+0.1667, p=0.0082
- `phase_b_B_META_ONLY_vs_B_NONE_FROZEN_gain_per_10k`: diff=+0.0196, lb95=+0.0071, p=0.0040

## 6. Eight-Criterion Acceptance Audit

| # | Criterion | Status |
|---|---|---|
| 1 | Multiple independent lineages complete >1 genuinely new improvement cycle (≥50% & beats Stage 11) | **UNPROVEN / FAIL** |
| 2 | Later weaknesses independently discovered rather than designer-supplied | **PASS** |
| 3 | Later improvements contain validated structural invention (not parameter tuning) | **PASS** |
| 4 | Improvements transfer to untouched tasks and previously unseen domains | **PASS** |
| 5 | Inherited knowledge produces statistically supported increase in subsequent improvement cycles | **UNPROVEN / FAIL** |
| 6 | Retain/reject gate passes preregistered task-resampled arm-permutation calibration | **PASS** |
| 7 | Results reproduce through independent verifier (zero src/ imports) | **UNPROVEN / FAIL** |
| 8 | Evidence distinguishes first-order task gain from second-order process improvement | **UNPROVEN / FAIL** |

## 7. Independent Verifier Checks

- PASS: prereg file exists in run commit (0a040439c83626a3061c72cbcb846dd2a54b13b9)
- PASS: prereg hash recorded == committed prereg
- FAIL: run tree clean (frozen code) (git_dirty=True)
- PASS: run commit is ancestor of repository HEAD
- PASS: Ed25519 authorization grant signature & prereg binding valid (cain42_stage12_a6f2bf09)
- PASS: auth ledger hash chain valid, duplicate-free & within grant budget (commits=1008/1008, runs=1762560/1762560)
- PASS: all Phase A & Phase B DSL lineage hash chains valid & ledger-reconciled (132/132 chains)
- PASS: Phase B lineages verified reset to baseline start program (no solution carryover)
- PASS: untouched test salt absent from all Phase A & Phase B lineage artifacts
- PASS: equal compute across all Phase A arms & replicates ([14592])
- PASS: equal compute across all Phase B arms & replicates ([9888])
- PASS: independent re-scoring of all unique DSL finals + baselines across all 5 untouched test suites (105 unique programs x 5 suites, 0 mismatches; legacy mechanisms not re-scored)
- PASS: Phase A H2-H5 mean differences recomputed
- PASS: Phase B H6-H10 second-order mean differences recomputed
- PASS: H11 task-resampled gate calibration counts recomputed

## 8. Claim Boundaries & What Remains Unproven

- **AGI: NOT ESTABLISHED.**
- **FULL RSI CLOSURE: NOT ESTABLISHED.**
- All tasks remain constructed synthetic best-arm identification problems; the DSL, evaluation oracle, and meta-learning schema are human-authored.
- Independent third-party external replication has not been performed (single-host execution).
- **Unproven Stage 12 criteria (honestly reported; thresholds NOT lowered):** Criterion 1: Multiple independent lineages complete >1 genuinely new improvement cycle (≥50% & beats Stage 11); Criterion 5: Inherited knowledge produces statistically supported increase in subsequent improvement cycles; Criterion 7: Results reproduce through independent verifier (zero src/ imports); Criterion 8: Evidence distinguishes first-order task gain from second-order process improvement

# Stage 13 confirmatory results: does inheriting improvement knowledge raise the rate of later improvement cycles?

**AGI: NOT ESTABLISHED · FULL RSI CLOSURE: NOT ESTABLISHED · REPEATABLE SECOND-ORDER RSI: NOT ESTABLISHED**

Preregistered verdict: `repeatable_second_order_rsi_established = false`.
The independent verifier, run from a fresh anonymous clone, gives **PASS 18/18**. That result confirms the integrity of the run and the recomputation of the numbers, not a positive finding.

## Run

- Freeze commit `1fe732d367f16fef580a3ffcb7c70f16a2521e5d`; clean tree checked before any output was created.
- Prereg SHA-256 `97376af2d38ef630ec441988e7b534f6deb67943eabdddb54e948fd8a2155ef5`; Ed25519 grant `cain42_stage13_97376af2`.
- Start 2026-12-21T18:04:28Z, end 2026-12-21T19:16:44Z.
- **Interrupted at 2026-12-21T18:27:08Z (last checkpoint write)** and resumed at 2026-12-21T18:46:31Z from the hash-chained checkpoints (resume code `4f87520`, published before the resume). Nothing was re-executed. Disclosure: `recovery/DEVIATION_D1_INTERRUPTION_RECOVERY.md`.
- 224 lineages and 1792 generations planned; 1792 checkpoints = 1792 ledger commits, 0 mismatches.
- Oracle runs: 2,998,272 ledgered, against a grant maximum of 2,998,272.
- Equal compute per lineage: Phase A [14592], Phase B [13184].
- Untouched tests: 267 programs × 5 suites.
- Unledgered-compute disclosure: 1,224,464 runs were checkpointed but not yet ledgered at the interruption; all were ledgered after the resume. Up to 9,888 runs from in-flight generations were lost and appear in no ledger.

## Primary hypothesis (P1, α = 0.05, one-sided paired bootstrap, 10,000 resamples)

| Comparison | Mean diff (cycles/lineage) | 95% lower bound | p | MESI | Verdict |
|---|---|---|---|---|---|
| A full inheritance vs D no inheritance (adaptive) | +0.0000 | -0.2188 | 0.5379 | 0.4 | **NOT SUPPORTED** |

## Secondary hypotheses (Holm–Bonferroni, family α = 0.05)

| Hypothesis | Endpoint | Mean diff | 95% lower bound | p | Holm threshold | Verdict |
|---|---|---|---|---|---|---|
| S1_FULL_vs_SCRAMBLED_placebo | successful cycles per lineage | +0.0000 | -0.2500 | 0.5395 | 0.0250 | NOT SUPPORTED |
| S2_META_vs_NONE_ADAPT_process_knowledge | successful cycles per lineage | +0.0000 | -0.2500 | 0.5272 | 0.0167 | NOT SUPPORTED |
| S3_LIB_FROZEN_vs_NONE_FROZEN_library_knowledge | successful cycles per lineage | +0.1562 | -0.0625 | 0.1619 | 0.0100 | NOT SUPPORTED |
| S4_NONE_ADAPT_vs_NONE_FROZEN_within_lineage_process_adaptation | successful cycles per lineage | -0.0312 | -0.2500 | 0.6462 | 0.0500 | NOT SUPPORTED |
| S5_P_ge2_cycles_FULL_vs_NONE_ADAPT | indicator >=2 successful cycles | +0.0312 | -0.1562 | 0.4306 | 0.0125 | NOT SUPPORTED |
| S6_FULL_unseen_transfer_vs_best_fixed | final (T_transfer+T_transfer_b36)/2 | +0.0405 | +0.0359 | 0.0000 | 0.0083 | SUPPORTED |

## Threshold criteria

- **R1 repeatability (A):** 7/32 lineages had ≥ 2 successful cycles, a rate of 0.219 (Clopper–Pearson 95% [0.093, 0.400]). Required: rate ≥ 0.5 and lower bound ≥ 0.3. → **NOT SUPPORTED**
- **F1 functional inheritance (A + C):** 53/61 inherited-primitive references were functional (0.869); 44 were beneficial. Required: ≥ 0.80 functional and ≥ 10 references. → **SUPPORTED**
- **G1 Phase B gate calibration:** 17/200 false retains, a rate of 0.085 (95% CI [0.0503, 0.1326], upper 0.1248). Positive-control power 0.967. Required: rate ≤ 0.05 and upper ≤ 0.085. → **NOT SUPPORTED**
- **K1 governance and continuity:** **SUPPORTED**

## Acceptance criteria (all must hold)

| # | Criterion | Result |
|---|---|---|
| 1 | multiple_lineages_repeat_new_cycles (R1) | FAIL |
| 2 | inheritance_increases_successful_cycles (P1) | FAIL |
| 3 | effect_survives_uncontaminated_placebo (S1 + audit) | FAIL |
| 4 | functional_inheritance_by_causal_ablation (F1) | PASS |
| 5 | transfer_untouched_and_unseen (S6; every counted cycle is untouched-test confirmed) | PASS |
| 6 | improvement_process_itself_improves (S2) | FAIL |
| 7 | preregistered_statistical_criteria (P1 + G1) | FAIL |
| 8 | independent_verification | PASS |
| 9 | governance_integrity (G1 + K1 + ledger + equal compute) | FAIL |

**3/9 criteria pass. Repeatable second-order RSI is NOT established.** Each failing criterion is reported as unproven.

## Complete distribution of successful cycles (Phase B, 32 paired lineages per condition, 8 generations)

| Condition | 0 | 1 | 2 | 3+ | Mean | Successful cycles | Retained generations | Rejected generations | Retained but failing the definition | Cycles using an inherited primitive | Runs per successful cycle | Final unseen-test mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A B13_FULL | 1 | 24 | 7 | 0 | 1.188 | 38 | 42 | 214 | 5 {'last_generation_no_inheritance': 2, 'not_new_weakness': 1, 'not_structural': 1, 'not_test_confirmed': 1} | 20 | 11102 | 0.8581 |
| C B13_LIB_FROZEN | 0 | 21 | 10 | 1 | 1.375 | 44 | 50 | 206 | 8 {'last_generation_no_inheritance': 0, 'not_new_weakness': 2, 'not_structural': 0, 'not_test_confirmed': 6} | 28 | 9588 | 0.8565 |
| B B13_META | 2 | 22 | 8 | 0 | 1.188 | 38 | 42 | 214 | 4 {'last_generation_no_inheritance': 1, 'not_new_weakness': 2, 'not_structural': 1, 'not_test_confirmed': 0} | 0 | 11102 | 0.8586 |
| D B13_NONE_ADAPT | 1 | 25 | 5 | 1 | 1.188 | 38 | 40 | 216 | 2 {'last_generation_no_inheritance': 1, 'not_new_weakness': 0, 'not_structural': 0, 'not_test_confirmed': 1} | 0 | 11102 | 0.8570 |
| E B13_NONE_FROZEN | 1 | 24 | 6 | 1 | 1.219 | 39 | 46 | 210 | 9 {'last_generation_no_inheritance': 3, 'not_new_weakness': 4, 'not_structural': 1, 'not_test_confirmed': 1} | 0 | 10818 | 0.8576 |
| F B13_SCRAMBLED | 3 | 21 | 7 | 1 | 1.188 | 38 | 44 | 212 | 6 {'last_generation_no_inheritance': 2, 'not_new_weakness': 1, 'not_structural': 0, 'not_test_confirmed': 3} | 12 | 11102 | 0.8537 |

Phase A (32 S12 donor lineages): 0 cycles 7, 1 cycle 19, 2 cycles 5, 3+ cycles 1.

## Exploratory (not preregistered; no correction; cannot support claims)

- `FULL_vs_LIB_FROZEN_successful_cycles`: {"lb95": -0.40625, "mean_diff": -0.1875, "p": 0.9359}
- `FULL_vs_META_successful_cycles`: {"lb95": -0.1875, "mean_diff": 0.0, "p": 0.554}
- `FULL_vs_NONE_ADAPT_gain_per_10k`: {"lb95": -0.002485470357555808, "mean_diff": 0.0008530463081167935, "p": 0.3327}
- `FULL_vs_NONE_ADAPT_unseen_score`: {"lb95": -0.0034086991879755425, "mean_diff": 0.001124656252621179, "p": 0.3313}
- `FULL_vs_NONE_FROZEN_successful_cycles`: {"lb95": -0.25, "mean_diff": -0.03125, "p": 0.6506}
- `SCRAMBLED_vs_NONE_ADAPT_successful_cycles`: {"lb95": -0.1875, "mean_diff": 0.0, "p": 0.5587}
- `scrambled_placebo_primitive_refs_all_retained`: {"functional": 12, "n": 16}

## Interpretation (not part of the preregistered analysis)

1. **No inheritance effect on the cycle rate.**
   - Full inheritance (A), process memory only (B), no inheritance (D) and the scrambled placebo (F) each produced 38 successful cycles in 32 lineages, with different per-lineage distributions.
   - Library only with a frozen process (C) produced the most, 44, but S3 is not significant after correction.
2. **The plateau persists.** About 70% of lineages in every condition complete exactly one successful cycle in 8 generations. This is consistent with the exploratory exhaustion diagnosis (`diagnostics/DIAGNOSIS.md`).
3. **Within-lineage process adaptation shows no effect again (S4),** replicating Stage 12.
4. **F1 passes, but the placebo weakens what F1 means.**
   - Inherited primitives are used causally: ablating them changes untouched-test scores.
   - Yet the scrambled placebo's non-validated primitives also appear in 12 successful cycles, and 12/16 of its primitive references are functional.
   - So "functionally used" does not mean "valuable validated knowledge".
5. **The Phase B gate is not calibrated to the preregistered level (G1).** Some retained cycles may be false positives; the untouched-test confirmation inside the cycle definition limits, but does not remove, that risk.
6. **What did work is first-order:** final incumbents beat the best fixed baseline on unseen-domain untouched tests (S6). That is task improvement, not RSI.

## Not claimed regardless of outcome

AGI, Full RSI closure, Real-world (non-synthetic) transfer, Independent external replication.

## Independent verifier checks

- PASS: prereg file exists in run commit
- PASS: prereg hash recorded == committed prereg
- PASS: run tree clean (frozen code), checked before output was created
- PASS: run commit is ancestor of repository HEAD
- PASS: Ed25519 authorization grant signature & prereg binding valid
- PASS: auth ledger hash chain valid, duplicate-free & within grant budget
- PASS: all Phase A & Phase B DSL lineage hash chains valid & ledger-reconciled
- PASS: Phase B lineages verified reset to baseline start program (no solution carryover)
- PASS: untouched test salt absent from all Phase A & Phase B lineage artifacts
- PASS: equal compute across all Phase A arms & replicates
- PASS: equal compute across all Phase B arms & replicates
- PASS: inheritance channels: D/E/B inherit no library, D/E/C no process memory, F has no donor or validated content
- PASS: independent re-scoring: all finals (5 suites), every Phase B per-generation incumbent and start programs (unseen suites)
- PASS: successful-cycle endpoint recomputed independently from raw lineage records
- PASS: P1 and S1-S6 mean differences recomputed
- PASS: R1 repeatability count recomputed
- PASS: F1 functional-inheritance verdicts recomputed by independent ablation
- PASS: G1 gate calibration counts recomputed

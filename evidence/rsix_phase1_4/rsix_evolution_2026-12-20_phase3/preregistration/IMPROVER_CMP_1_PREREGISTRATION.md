# IMPROVER-CMP-1 Preregistration (DRAFT — NOT FROZEN)

**Status:** DRAFT_NOT_FROZEN. Do not run or label any confirmatory result until freeze requirements are met and prereg hash is recorded.

## Hypothesis
- **H1:** Under identical candidate pools, evaluator rules, and computational budgets, `gate_improver_v2` produces more valid accepted improvements per unit of resource than frozen `gate_improver_v1`, without increasing false acceptance, regressions, or negative transfer.
- **H0:** No meaningful improvement under matched-resource conditions.

## Arms (matched info/budget)
- **A (v1_frozen):** `../rsix_evolution_2026-12-20/code/gate_improver.py`
- **B (v2_full):** `../rsix_evolution_2026-12-20_phase2/code/gate_improver_v2.py` (M1+M2+M3)
- **C (v2_no_memory):** v2 ablation without M1 FailureMemory
- **D (v2_no_transfer_first):** v2 ablation without M2 TransferFirstSelector
- **E (v2_no_uncertainty):** v2 ablation without M3 UncertaintyAwareDecision

## Inputs (frozen at confirmatory time)
- Evaluator: `promotion_gate_v2.py` (protected, fail-closed)
- Policy: pgate1 pilot/confirmatory policy (frozen)
- Known-failure controls: 4 pgate1 pilot decisions (DEV ONLY, not unseen confirmatory)
- Unseen candidate pool: TBD (must be generated/frozen before confirmatory; dev/confirmatory disjoint)

## Primary outcomes
1. Valid accepted improvements per fixed resource budget
2. Cost per valid accepted improvement
3. False-acceptance rate
4. Regression rate
5. Rejected valid improvements
6. Total compute consumed
7. Decision latency/evaluation overhead

## Secondary outcomes
Negative-transfer avoidance, held-out/OOD performance, candidate diversity, repeated-failure avoidance, uncertainty calibration, reproducibility across seeds.

## Budget / seeds
- Dev seeds: 1001-1010 (existing pilot). Confirmatory seeds: TBD drand-derived, frozen before run.
- Max world-runs / candidates per arm: TBD, fixed before freeze. Actual resource consumption recorded.

## Analysis
Effect sizes, CIs, raw observations, Holm correction where applicable. Missing/failed runs reported as inconclusive (no silent drop).

## Stopping / inconclusive
Stop on evaluator integrity compromise, unequal budget/info, or label leakage. Inconclusive if underpowered, no credible unseen pool, resource mismatch, or verification failure.

## Freeze requirements (before confirmatory)
Freeze source hashes (v1/v2/ablations), candidate pool+generation protocol, seed allocation, evaluator/policy, budgets, stopping rules; hash this prereg.

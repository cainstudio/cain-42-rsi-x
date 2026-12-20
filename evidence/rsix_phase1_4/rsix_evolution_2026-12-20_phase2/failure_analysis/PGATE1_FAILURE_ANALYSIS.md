# PGATE1 Failure Analysis (Phase 2)

All variants rejected: True (n=4)

## Root causes
- **RC1 (A)**: All tol variants fail P1 (beats_matched_compute): means -0.020 to -0.160, p_boot ~1.0. Cost-aware gate does not beat equal-compute plain search on motif tasks. Evidence: pgate1 pilot ANALYSIS.json contrasts P1_costgate_vs_matched_cost
- **RC2 (A)**: All tol variants fail P5 unseen transfer NI: means around -0.19 to -0.28, LCB far below -0.05. Strong negative transfer to unseen motifs. Evidence: P5_costgate_vs_matched_cost_unseen_NI
- **RC3 (A)**: All variants fail S1 cache/memorization superiority: means near 0, not significant (p_boot ~0.09-0.13). No evidence of abstraction over memorization. Evidence: S1_costgate_vs_cache_cost
- **RC4 (D)**: No verifier/tamper/rerun bundle attached to pilot runs; gate correctly rejects on missing evidence. Evidence: decision criteria independently_verified/byte_identical_reexecution
- **RC5 (C/G)**: Pilot n=10 (dev seeds 1001-1010) is underpowered for confirmatory claims; but observed effect direction is adverse (not borderline positive), so more power unlikely to rescue current candidate. Evidence: n_worlds=10 in analyses
- **RC6 (G)**: Current improver/gate mechanism (cost-aware probe gate + pruning) addresses branching-cost harm but does not create capability gain over matched compute; suggests need for mechanism that changes search allocation/representation, not only filtering. Evidence: LIB-1 + pgate1 pilot combined

## Classification counts

- A_genuine_candidate_performance_deficiency: 12
- D_missing_or_invalid_evidence: 8
- B_experimental_design_deficiency: 0
- C_insufficient_sample_size: 1
- E_implementation_defects: 0
- F_promotion_policy_calibration: 0
- G_fundamental_improver_limitation: 1

## Safety
No safety/transfer/matched-compute/evidence thresholds loosened. Original policy preserved.

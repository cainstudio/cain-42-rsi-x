# RSIX Next Research Plan (evidence-driven)

## Phase A (done)
- Audited published baseline (`main` @ 4d443f38), reran verifier/tamper locally, confirmed CI success.
- Froze/kept historical G0-G10 artifacts unchanged.

## Phase B (done)
- Bottleneck identified: noisy selection + underpowered second-order test + bounded invention/search.

## Phase C (preregister now, small dev then confirm)
Experiment C1 (selection reliability / PS1 extension):
- Compare judges: dev-only, two-stage dev+holdout, conservative-margin two-stage.
- Primary metric: mean true validation gain of accepted candidates; false-accept/false-reject; cost.
- Use independent validation suite; equal candidate pool.

Experiment C2 (second-order power):
- Power analysis from observed sd of deltas; choose N episodes.
- Preregistered primary: delta in discovery yield (selected policy vs frozen G0) under equal budget, 95% CI.
- Controls: frozen G0, random-policy mutation, no-change.

## Phase D (highest-value code change)
- Implement uncertainty-aware acceptance in policy search and mechanism adoption (configurable, disclosed).
- Add bounded compositional invention operator (AST-validated program transforms over existing validated mechanisms) to reduce template ceiling.
- Add holdout-aware inner-loop option for `evaluate_policy`.

## Phase E/F
- Run dev calibration (small N) then frozen confirmatory.
- No claim upgrade unless CI excludes 0 under preregistered rule.

## C4 (preregistered next confirmatory test)
- Preregistered in `experiments/c4_second_order_confirmatory/PREREGISTRATION.md` (commit before data).
- Runner: `experiments/c4_second_order_confirmatory/run_c4.py`.
- Design: >=25 paired episodes per group (default 30), groups = frozen_g0, selected_improver, random_policy, no_change, extra_compute (2x budget control; reported separately). Same discovery/eval budget for primary comparison. Separate confirmation task salts; one preregistered screen selects policy before confirmation.
- Claim rule: only "supported (this harness)" if selected-frozen delta > 0 and 95% CI excludes 0 and selected > random and no-change; else INCONCLUSIVE/NOT SUPPORTED.

## Phase G-I
- Ablations: remove conservative gate / remove composition / remove holdout-aware inner loop.
- Transfer: add structurally different synthetic families; document limits.
- Publish on research branch, verify remote commit/CI, keep main status unchanged unless criteria met.

## Stop/go criteria
- GO to "better improver" claim: confirmatory second-order delta > 0 and 95% CI lower bound > 0 with preregistered N and controls.
- Otherwise remain INCONCLUSIVE/NOT SUPPORTED; publish negative/neutral result.

## SO2 (preregistered validated-yield confirmatory study)
- `experiments/so2_validated_confirmatory/PREREGISTRATION.md` fixes validated yield as primary, N=72 from C4 paired variance, disjoint confirmation suite, five groups (frozen G0, selected, random, no-change, 2x compute), equal-budget accounting, and Holm correction over 3 co-primary comparisons.
- `experiments/so2_validated_confirmatory/run_so2.py` must be committed before data; exact data-generation commit recorded in `COMMIT_BEFORE_DATA.md`.
- External reproduction package: `experiments/so2_validated_confirmatory/external_repro/`.
- Claim gate: all three deltas > 0, all CIs exclude 0, all Holm-adjusted p < 0.05; otherwise INCONCLUSIVE/NOT SUPPORTED.
- Executed from `e8a12cd`: all three deltas positive but all CIs included 0 and all Holm p-values > 0.05. Result INCONCLUSIVE/NOT SUPPORTED. See `experiments/so2_validated_confirmatory/REPORT.md`.

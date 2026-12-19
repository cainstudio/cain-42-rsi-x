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

## Phase G-I
- Ablations: remove conservative gate / remove composition / remove holdout-aware inner loop.
- Transfer: add structurally different synthetic families; document limits.
- Publish on research branch, verify remote commit/CI, keep main status unchanged unless criteria met.

## Stop/go criteria
- GO to "better improver" claim: confirmatory second-order delta > 0 and 95% CI lower bound > 0 with preregistered N and controls.
- Otherwise remain INCONCLUSIVE/NOT SUPPORTED; publish negative/neutral result.

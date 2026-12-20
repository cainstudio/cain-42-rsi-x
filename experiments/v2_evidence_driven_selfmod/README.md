# RSI-X (CAIN-42 RSI-X proof-of-work)

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED. Scoped evidence only.**

This repository contains a runnable, stdlib-only recursive-self-improvement harness that produces
measurable evidence for the 7 demanded outcomes within a synthetic, auditable scope.

## What is real here
- Actual source code for an improver (candidate generation, invention engine, adaptive selection, self-modification, evaluation).
- G0-G5 frozen generation snapshots with lineage/config/mechanism/policy/candidates.
- Autonomous invention records: grammar-synthesized programs, AST+sandbox validated, with provenance.
- Second-order experiment: G0 vs G5 improver policy discovery yield under equal budget.
- Compounding/transfer/equal-compute/ablation measurements with bootstrap CIs.
- Raw JSON/CSV results, checksums, offline verifier, tamper test.

## Run
```bash
python3 run_rsix.py run --out .
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Key results (sealed suite, 5 seeds, bootstrap 95% CI)
- G0 mean quality: 0.4584 [0.3672, 0.5280]
- G5 mean quality: 0.5648 [0.5255, 0.6038]
- G5-G0 delta: +0.1064 [0.0296, 0.1833] (one-sided p=0.0000)
- Second-order policy-yield delta (G5-G0): +0.0098 [-0.0309, 0.0500]
- Transfer delta (G5-G0): +0.2339
- Random-search control (same budget): 0.4441

## Evidence map
- Outcome 1 (smarter improver): `improver/`, `generations/*/policy_after.json`, `experiments/second_order/`
- Outcome 2 (autonomous invention): `inventions/INVENTION_PROVENANCE.json`, `inventions/candidates/`, `inventions/validated/`
- Outcome 3 (self-improving architecture): `improver/self_modification/`, `experiments/second_order/`, `results/ablations/frozen_policy_ablation.json`
- Outcome 4 (generational inheritance): `generations/G0..G5/`, `experiments/inheritance/`
- Outcome 5 (compounding): `experiments/compounding/`, `results/statistics/generational_comparison.*`
- Outcome 6 (transfer): `experiments/transfer/`
- Outcome 7 (reproducible proof): `verification/`, `run_rsix.py`, `results/raw` (embedded in generation artifacts), checksums

## Limits
See `reports/LIMITATIONS.md`. This is scoped evidence, not AGI/full-RSI proof.

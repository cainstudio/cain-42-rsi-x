# Pilot: Policy-Yield Comparison G0 vs G10 (2026-12-20)

## Verdict
**INCONCLUSIVE** (second-order-style policy-yield pilot).

## What was done
- Compared G0 policy vs G10 policy on equal-budget candidate search (discovery_budget=12, 8 episodes, same seeds).
- Each episode: generate candidates from G0 incumbent under policy, select best on dev split, score selected mechanism on sealed holdout.
- Primary endpoint: selected mechanism holdout mean normalized quality.

## Results
- G0 policy mean holdout: 0.5090
- G10 policy mean holdout: 0.5049
- Delta G10-G0: -0.00411, 95% CI [-0.02127, +0.01230] (crosses 0)

## Interpretation
No evidence that G10 policy yields better selected mechanisms than G0 policy under this small equal-budget pilot. This is consistent with the repo's existing inconclusive second-order finding.

## Limitations / non-claims
- Small pilot (8 episodes), simplified (no invention engine/adaptive bandit state), synthetic family only.
- NOT proof of higher-order RSI. NOT proof of absence either; underpowered.
- NOT independent external replication.

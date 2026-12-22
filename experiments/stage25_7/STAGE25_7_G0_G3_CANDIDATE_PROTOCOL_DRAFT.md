# STAGE25_6 RSI-X Scientific Program (DRAFT — NOT FROZEN — NOT AUTHORIZED)

Purpose: define the preregistered experiment program to test bounded recursive self-improvement (improver improvement), not solver-only improvement.

## Central question
Does each generation produce a demonstrably better improver that can causally inherit and reproduce improvement in subsequent generations under matched resources and independent evaluation?

## Generations
- **G0 (frozen baseline improver):** immutable code/config hashes, frozen task distribution, frozen budget, independent evaluation.
- **G1:** produced by G0 improvement process under matched resources; evaluated on previously unseen tasks; complete lineage/decision records.
- **G2:** inherits documented G1 mechanism; must show causal contribution vs no-inheritance and frozen-improver controls; no hidden extra compute/feedback.
- **G3:** demonstrates another measurable recursive transition vs frozen earlier generations; multiple independent seeds, causal ablations, transfer to tasks outside development distribution.

## Primary endpoint (improver-level)
Qualifying future-improvement yield per fixed resource budget: number/rate of independently qualifying improvements produced on unseen tasks, adjusted for regressions.

## Secondary endpoints
Solver performance delta, proposal acceptance rate, harmful-change rejection rate, selection quality, invention quality, transfer score, compute efficiency, robustness across seeds.

## Mandatory controls
- Frozen G0 baseline; equal enforced compute/wall-clock/eval-opportunity budgets.
- Independent scoring (not candidate self-verdict).
- Preregistered metrics/SESOIs/uncertainty method/multiplicity correction.
- Untouched holdouts; multiple independent seeds.
- Ablations: no-inheritance, no-invention, no-selection-improvement, no-evaluation-improvement.
- Frozen-improver comparator; appropriate human-designed comparator where feasible.
- Independent raw-data reconstruction.

## Decision rules (to freeze before run)
- SUPPORTED: preregistered improver-level endpoint meets SESOI with uncertainty bounds excluding null/minimal effect under matched budget.
- NOT_SUPPORTED: effect absent or below SESOI.
- INCONCLUSIVE: underpowered/ambiguous.
- INVALID: protocol violation, leakage, budget/enforcement failure, missing evidence.

## Non-claims
Solver improvement != improver improvement. One transition != repeated recursion. Lineage != causal inheritance. Single synthetic benchmark != broad transfer. Local reproducibility != external replication.

## Execution gate
Do not execute until: governance exit gate passes, protocol frozen/hashed, fresh holdouts isolated, resource launcher enforced, independent verifier/reconstruction ready, clean-clone reproduction of campaign commit completed.

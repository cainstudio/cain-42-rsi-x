# Evolution Roadmap

## G0 (baseline)
Frozen epsilon-greedy solver mechanism; fixed improver policy. Establishes sealed baseline.

## G1 (invention)
Improver invents grammar-synthesized mechanisms and selects by holdout. Demonstrates autonomous candidate invention+validation.

## G2 (second-order)
Self-modification mutates improver policy (operator weights/invention quota/selection) and accepts only if meta-hold discovery yield improves.

## G3 (inheritance)
Starts from G2's adopted mechanism+policy; continues discovery. Tests retention.

## G4 (compounding test)
Same protocol; measures cumulative gain and regressions under fixed per-generation budget.

## G5 (transfer test)
Evaluates final inherited mechanism on unseen transfer split (different budget) vs G0 and random control.

## Next (not claimed done)
- External replication on independent host.
- Real code/task domains beyond synthetic bandits.
- Larger budgets / more seeds.
- Richer invention grammar learned from failures.

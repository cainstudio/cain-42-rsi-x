# Primary Endpoint Spec (draft)

## Primary endpoint (improver-quality)
`delta_successor_yield = mean(successor_improver_yield_under_G1_policy) - mean(successor_improver_yield_under_G0_policy)`

Where `successor_improver_yield` is measured on predeclared unseen evaluation tasks as the validated improvement yield produced by the successor improver per fixed discovery budget (not raw solver score alone).

## Experimental unit
One preregistered seed-paired episode (same task seed family, same budget) = one paired observation. Analysis uses paired deltas.

## SESOI
Proposed candidate: +0.02 mean paired delta (NOT JUSTIFIED). Must be justified/updated by calibration pilot variance + practical significance before freeze. Below SESOI => not practically meaningful. Current status: TBD/BLOCKED.

## Decision rule (draft)
SUPPORTED only if mean delta >= SESOI and 95% CI lower bound > 0 and beats random + no-inheritance controls per preregistered multiplicity rule. Otherwise NOT_SUPPORTED/INCONCLUSIVE per prereg.

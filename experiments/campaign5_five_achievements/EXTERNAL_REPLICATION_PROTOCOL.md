# External Replication Protocol (Draft)

## Goal
Enable an unaffiliated team to independently implement and evaluate a CAIN-42 claim without importing CAIN internal orchestration.

## Claim selected for replication (candidate)
RSI-X v2 G0->G5 improvement on the published synthetic sealed suite (bounded, synthetic scope only).

## Requirements
- Frozen protocol: task generator/spec, seeds, budgets, baseline, metric, acceptance criteria.
- Independent implementation: team writes their own solver/selector per spec.
- Controls: frozen baseline, random-search control, matched compute.
- Outputs: per-seed scores, paired deltas, CI, raw logs, environment manifest.
- Disclosure: deviations, compute, failures.
- Review: unaffiliated reviewer confirms criteria met.

## Current status
EXTERNAL_REPLICATION_PENDING (no unaffiliated team has run this).

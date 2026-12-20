# Preregistration: Higher-Order RSI Protocol (2026-12-20)

**Preregistered before runs.** This file defines criteria before collecting the results in this folder.

## Research question
Does the G5 improver policy (after self-modification) discover better mechanisms than the frozen G0 policy under equal compute, on sealed synthetic tasks, in a way that is stable across independent reruns?

## Scope (honest)
- Synthetic constructed tasks only (human-authored grammar/evaluator). Not real-world. Not AGI.
- "Independent evaluation" here means a separate evaluator script recomputing from raw saved records (independent implementation). **NOT independent external replication.**

## Primary metric (second-order)
`delta_mean = mean(G5_policy_yields) - mean(G0_policy_yields)` from `experiments/second_order/g0_vs_g5_policy_yield.json` per run.
Secondary: 95% bootstrap CI over paired meta-episode yield differences; per-run sign.

## Fixed protocol
- Harness: existing `run_rsix.py` (unchanged) executed as a full run per rerun.
- Equal compute as defined by harness: same `discovery_budget_equal` (24), same meta-episode count (10), same seeds/budgets declared by harness.
- Reruns: N=5 independent full runs, output to `raw/run_1..run_5/` (separate dirs).
- No modification of existing published evidence.

## Pre-registered acceptance criteria (all required for "SUPPORTED in this synthetic protocol")
1. `delta_mean > 0` in >= 4 of 5 reruns (80%).
2. Pooled/median delta_mean across reruns > 0.
3. For each rerun, independent recompute matches reported delta within 1e-9.
4. No first-order regression: G5 sealed_mean_quality >= G0 sealed_mean_quality in all reruns.
5. Bootstrap 95% CI lower bound > 0 in >= 3 of 5 reruns (reported as stability evidence, not sole proof).

## Outcomes (pre-declared)
- **SUPPORTED (synthetic protocol):** all criteria met.
- **PARTIALLY SUPPORTED:** criteria 1-4 met but 5 fails.
- **MIXED/UNSTABLE:** sign flips or <80% positive.
- **NOT SUPPORTED:** median delta <= 0 or criteria fail.
- **NOT PROVEN (higher-order RSI):** regardless of outcome, external replication and real-world transfer remain unestablished.

## Integrity
- Raw per-run outputs saved.
- Independent evaluator (`independent_eval.py`) recomputes from raw records only.
- Failures/mixed results preserved.

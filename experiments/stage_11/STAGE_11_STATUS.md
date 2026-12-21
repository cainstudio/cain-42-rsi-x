# Stage 11: status (work in progress, NOT a result)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E / BOUNDED RSI: NOT ESTABLISHED · Stage 10: PARTIAL · External replication: NOT REPLICATED**

## Most consequential limitation found: E0 (reproducible, `E0_legacy_degeneracy.py`)
On the original RSI-X domains (REPAIR/MATH/CAUSAL: 20-32 arms, budget 16), every legacy parameter mechanism
spends the whole oracle budget in its warm-up round. So the strategy and its parameters have **no effect**:
four different strategies with the same id score identically (3/3 task salts). The score is then a function of the
mechanism **id**, because the legacy evaluator seeds the observation noise with it: the same mechanism under 20 ids
ranges over 0.11-0.16 normalized quality. That is far larger than the reported second-order effects (e.g. +0.021).
Consequence: on these domains, differences *between legacy parameter mechanisms* (strategy or parameter changes) cannot be
distinguished from id noise, and are treated as **unsupported**. E0 does not cover the template-generated program
mechanisms (they warm up only a few arms, so they are not degenerate). But they were selected and adopted under the same
id-keyed noise, so legacy headline numbers (e.g. G0 0.4584 -> G5 0.5648) need re-measurement under common random numbers
before they can be relied on. That re-measurement has not been done yet. The transfer domains (SCHED/ROUTE) are not degenerate.
Result: `evidence/E0/E0_result.json`.

## Preregistered experiment: DONE (2026-12-21). Full report: `evidence/main_8638daf/REPORT.md`
Frozen and pushed before the run: commit `8638daf`. Independent verifier: PASS (11/11). 6 arms x 8 lineages x 8 generations, equal compute.

| Hypothesis | Result |
|---|---|
| H1 S11 beats the best fixed baseline on untouched tasks | **SUPPORTED**: +0.037, lower bound +0.026 |
| H2 S11 beats the legacy loop | NOT SUPPORTED (+0.004): re-scored fairly, legacy is about as good |
| H3 S11 beats random program search | **SUPPORTED**: +0.022, lower bound +0.007 |
| H4 library learning helps | NOT SUPPORTED (+0.009) |
| H5 weakness targeting helps | NOT SUPPORTED (+0.014) |
| H6 gate validity | NOT SUPPORTED as preregistered: the null was invalid. Post-hoc valid null: 4.5-8% run-level, 3.5% clustered |
| H7 (exploratory) budget-32 and untouched SCHED/ROUTE domains | positive: +0.025 / +0.032 |
| H8 crash-safe continuity (supervisor SIGKILL, fresh process, tamper refused) | **SUPPORTED** |

**Closure gap measured:** all 8 retained improvements held up on untouched tasks, but 7 of 8 lineages improved once and then
plateaued. Only one lineage chained two improvements, after it found a new weak domain and used inherited, machine-invented
primitives. Second-order improvement (of the improvement process) was **not tested**.

## What Stage 11 builds (code in `src/`, not yet run as a preregistered experiment)
- `core11.py`: common-random-number evaluation (observations depend on task, seed, arm and pull index only, never on
  the mechanism id), and an interpreted expression DSL for mechanisms (no `exec`).
- `search11.py`: a generational loop with weakness profiling (coverage vs identification failures), hypotheses derived
  from that profile and checked afterwards, mutation and crossover over programs, library learning (shared subprograms
  become named primitives inherited by later generations), a paired-bootstrap retain/reject gate on a fresh validation
  suite, and hash-chained, resumable checkpoints.
- `legacy11.py`: the legacy discovery loop at equal candidate budget, as a control.

## Pilot (NOT preregistered; tuning only; pilot salt, untouched test suites never used)
One S11 lineage, 6 generations: the gate **rejected all 6** dev-best candidates (paired lower bounds from -0.013 to 0.0).
The incumbent stayed the seed program `S=m`. Library learning added 7 primitives (for example `sub(m, sqrt(sd))`).
Hypothesis checks were negative: candidates built under the hypothesis did not improve the weak domain on average.
So far **no improvement has been retained**. Record: `evidence/pilot/`.

## Next (Stage 12)
- Break the plateau: the dominant closure gap.
- A task-clustered gate.
- Second-order measurement: does an inherited library or policy raise the rate of later improvements?
- External replication.

# Stage 11: status (work in progress, NOT a result)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E / BOUNDED RSI: NOT ESTABLISHED · Stage 10: PARTIAL · External replication: NOT REPLICATED**

## Most consequential limitation found: E0 (reproducible, `E0_legacy_degeneracy.py`)
On the original RSI-X domains (REPAIR/MATH/CAUSAL: 20-32 arms, budget 16), every legacy parameter mechanism
spends the whole oracle budget in its warm-up round. So the strategy and its parameters have **no effect**:
four different strategies with the same id score identically (3/3 task salts). The score is then a function of the
mechanism **id**, because the legacy evaluator seeds the observation noise with it: the same mechanism under 20 ids
ranges over 0.11-0.16 normalized quality. That is far larger than the reported second-order effects (e.g. +0.021).
Consequence: mechanism "improvements" from legacy discovery on these domains cannot be distinguished from id noise.
They are treated as **unsupported** until re-measured. The transfer domains (SCHED/ROUTE) are not degenerate.
Result: `evidence/E0/E0_result.json`.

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

## Not done yet
Preregistration freeze, the main experiment (arms S11 / NOLIB / NOTARGET / NOGATE / RAND / LEGACY, replicates,
untouched test), the gate-validity null test, the crash/resume continuity test, an independent verifier, ablations.

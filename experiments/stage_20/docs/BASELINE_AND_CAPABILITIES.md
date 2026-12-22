# Frozen baseline and capability inventory (before any Stage 19 training)

Baseline improver **G0** = `lib19.genome()`, a port of the Stage 12/13 S12 engine (K 24, screen 24, refine 6×64, validate 2×200, z gate 1.984, 8 elites, 2 seeds per task, tournament 3; 1,648 runs per generation; 13,184 runs per lineage). Branch point: Stage 18 commit `761fb8f6e60db3a5992d0d0900588c1524b45bb7`.

"Independently verified" below never means outside CAIN-42. No external party has verified anything here.

| ID | Capability | Location | Input → output | Measured performance (development data) | Limits | Evidence | Second implementation? | Runs without a human? |
|---|---|---|---|---|---|---|---|---|
| C1 | Score a solver on a task family | `src/rsi19.c` run_one | family, seed, expression pair → score | about 12 µs per run and core for whole lineages (development timing, one machine) | three problem classes only | `engineering/results/` | yes, `independent/indep19.py`: 43,200 runs, 0 mismatches | yes |
| C2 | Improve a solver (first order) | `src/rsi19.c` run_lineage | improver genome, family, budget → better solver | mean gain 0.0544, SD 0.0294 over 300 development lineages; 1.44 retained edits per lineage | most lineages stop after 1–2 retained edits | qualification hash `60146b1099223f99` | no: reproduced only by re-running the engine | yes |
| C3 | Improve the improver (second order) | `src/meta19.py` | improver genome, lineage budget → changed improver | not established; this campaign tests it | the module menu is fixed by its author | ledgers | no | yes, inside a signed grant |
| C4 | Extract reusable motifs from its own solvers | `src/rsi19.c` harvest | solvers → sub-expressions | observed in pilots | sub-expressions of the DSL only | ledgers | no | yes |
| C5 | Test and reject its own changes | gates in `run_lineage` and `meta19.py` | paired scores → adopt or reject | 7 of 82 retained first-order edits were not real improvements (development) | gate power is low for small effects | `docs/BOTTLENECKS.md` | contrasts only: `independent/recalc19.py` | yes |
| C6 | Write new source code or new operators | none | – | absent | the engine cannot extend its own language | – | – | – |
| C7 | Authorise its own experiments | none, by design | – | absent | a project-held key signs every grant | `run19.py` | – | no |

Inherited status, unchanged: AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED. SECOND-ORDER RSI: NOT SUPPORTED. INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED.

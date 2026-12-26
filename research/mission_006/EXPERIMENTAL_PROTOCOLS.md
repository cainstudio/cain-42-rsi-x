# Experimental protocols

Nothing here has been started. Each run needs a signed approval for its exact commit.

## A. Exploratory: search moves built by the improver

| | |
|---|---|
| Question | Do moves that the improver builds beat the 18 settings alone? |
| Fixed | `operators.py`, unchanged since commit `81997efbba362594f9afb9143348e669a058073a`, sha256 `1d675ac0ed7ada31327922de56e078e23777bed9471955e90cb53c458f2cd4f0` |
| Arms | settings; settings plus three built moves; blind search over the same space |
| Size | 10 lineages, 4 generations, 20 fresh variants in each of 9 groups |
| Read as | built minus settings on held-out families, 95% interval above 0; then built minus blind |
| Use | It can suggest. It cannot confirm |

## B. Confirmatory: second order (draft, not frozen)

| | |
|---|---|
| Hypothesis | A grown improver finds better improvers than the original **and** than blind search |
| Unit | one lineage with its own tasks and controls |
| Size | 60 lineages, no early look, no extension |
| Primary measure | quality on three held-out families, of solvers found by the found improver |
| Smallest worthwhile gain | 0.005, a quarter of what doubling the compute gives there. **The owner has to confirm it** |
| PASS | both lower 97.5% limits above 0 |
| FAIL | an upper limit below 0.005 |
| INCONCLUSIVE | anything else |
| INVALID | missing or damaged lineage, changed code, unequal compute |
| Exclusions | none, also for lineages that adopt nothing |
| Seeds | from a public random source named before and drawn after the freeze |
| Blinding | the analysis sees arm codes until the intervals are written |
| Deviations | listed in the report, whatever they are |

## Arms

| Arm | Isolates | Exists today |
|---|---|---|
| A. Recursive | treatment | yes |
| B. Original, frozen improver | first-order gain | yes |
| C. Fixed improver does all searching | recursion | yes |
| D. Blind search, equal compute | learning | yes |
| E. Original with 2x and 4x compute | buying instead of learning | yes |
| F. No inheritance | inheritance | yes |
| G. Frozen parent | progress of the start point | yes |
| H. Scrambled settings | content of what was learned | yes |
| I. Recursion stopped after generation 1 | later generations | derived only, compute not equal |
| J. Another search method, for example annealing | is our search good at all? | **missing** |
| K. Settings chosen by a person | is learning needed? | **missing** |

J and K should be built before the confirmatory run.

## Sealed material

"Sealed" means here: drawn after the candidate is fixed. It does not mean kept by someone else. A real custodian is a task for an outside party.

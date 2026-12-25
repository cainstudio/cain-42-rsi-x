# M3 exploration plan

**Written before any result of this stage was seen. Exploratory: nothing here can establish second-order improvement.**

## Question
With the same frozen start solver, the same new tasks and the same number of task runs: does an improver that carries learned search knowledge find better solvers than one that carries none, or the same knowledge scrambled?

## Tasks
Three new synthetic families of "pick the next item" problems, each with an exact optimum per task, so the room for improvement is measured and not guessed: packing with two limits (PACK), jobs with deadlines (JOBS), picking items that exclude each other (LINK). Each lineage works on its own *variant* of a family: other tightness, correlations and sizes. LINK never appears in the lineages that knowledge is learned from.

## Solver and improver are separate
A solver is a list of weights over 16 general features. Search knowledge holds **no weights and no signs**: only how often and how much changes of a feature mattered, how well each kind of change worked, and how sure that is. It cannot be turned back into the donor's solver.

## Arms, all with equal task runs
| Arm | Start solver | Search knowledge |
|---|---|---|
| frozen | start | does not learn, not even inside a run |
| empty | start | learns inside the run, starts from nothing |
| learned | start | the donor's |
| shuffled | start | the donor's, with features and kinds of change permuted |
| random | start | independent random solvers |
| solver-only | the donor's solver | nothing |

## Measure and decision
Mean true quality of the found solver on fresh tasks of the recipient's variant. One donor-recipient pair is one observation. **Main: learned minus empty, and learned minus shuffled.** A "credible direction" needs both 95% paired t intervals above 0, on the families seen by donors.

## Room for improvement, measured first (development names, share of the exact optimum)
| Family | First item that fits (start) | Most valuable item | Best of 60 random solvers | Long search |
|---|---|---|---|---|
| PACK | 0.606 | 0.916 | 0.954 | 0.970 |
| LINK | 0.696 | 0.919 | 0.955 | 0.967 |

JOBS: see DESIGNS.md. A first version of the tasks was easier (start 0.96 to 0.97 for PACK and LINK) and was replaced before any arm was compared. One pair was run once to measure time.

## Limits set in advance
- At most **three designs** may be tried on development names (`dev-*`). Every one is reported.
- The last design is then run **once** on fresh names (`fresh-*`), 60 pairs per family. That run is the exploratory result, whatever it says.
- If it shows no credible direction, M3 stays open and the result is published.
- Smallest worthwhile effect: NOT DECIDED. No confirmatory run in this stage.

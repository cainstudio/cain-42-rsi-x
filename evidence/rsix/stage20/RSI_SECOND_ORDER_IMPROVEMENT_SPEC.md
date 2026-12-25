# Second-order improvement: what it means here and how to measure it

**Status: PROPOSED. Nothing in this file has been run as a confirmatory experiment. Second-order improvement: NOT ESTABLISHED.**

## The question
Is a later version of the *improver* better at producing improvements than an earlier version, with the same starting solver, tasks and compute?

A better solver is not an answer. A later generation can score higher only because it starts from a better solver.

## What counts as what

| Term | Means | Does not show |
|---|---|---|
| First-order improvement | A found solver beats the frozen start and random search on unseen tasks | That the improver changed |
| Inherited solution | A later generation starts from an earlier generation's solver | That searching got better |
| **Second-order improvement** | The improver's changed state makes a fresh search from the *same* start better | That it will repeat |
| Generational transfer | This holds again for the next change of the improver | That it holds for other kinds of tasks |

## Evidence so far

| Kind | Result | Source |
|---|---|---|
| Historical, confirmatory | Selected improver minus frozen G0: +0.0014 [-0.050, +0.053]. Not supported | C4, branch `research/audit-and-c2plus` |
| Historical, confirmatory | Inheritance did not raise the number of successful cycles: 0.00, one-sided 95% lower bound -0.22. 3 of 9 criteria met | Stage 13 |
| Historical, corrected | Three earlier second-order numbers; none supports the claim | [`second_order_correction_2026-12-23`](../../../experiments/second_order_correction_2026-12-23/README.md) |
| New, **exploratory** | Learned search knowledge minus none: -0.0073 [-0.0233, +0.0088] | [calibration](stage20.32-measurable-improvement/second-order-calibration/) |
| New, **exploratory** | Learned knowledge minus the same knowledge shuffled: +0.0109 [-0.0082, +0.0300] | same |
| New, **exploratory** | Full memory minus only copying the donor's solver: -0.0008 [-0.0051, +0.0035] | same |
| New, **exploratory** | Copying the donor's solver minus none: +0.0176 [+0.0083, +0.0270] | same |

The calibration used 40 pairs of lineages; intervals are 95%, without correction for several comparisons. In it, the whole gain of a later generation is explained by the inherited solver.

## Proposed experiment

**Unit.** One pair of lineages: a donor runs six governed generations, then a fresh recipient runs one generation of discovery.

**Arms.** Same baseline solver, tasks, random stream and 600 task runs in every arm.

| Arm | Improver state of the recipient | Role |
|---|---|---|
| `empty` | none | the original improver |
| `process` | what the donor learned about where to search | treatment |
| `shuffled` | the same numbers attached to the wrong templates | placebo |
| `copy` | none, but starts from the donor's solver | shows how much is only an inherited solution |
| `random` | random programs, same compute | floor |

**Measure.** Quality of the solver found, on fresh tasks drawn after all searches are finished. Second measure: the same on two task families never used in any search.

**Hypotheses.** Both are needed for a SUPPORTED verdict:
1. `process` minus `empty` is above zero;
2. `process` minus `shuffled` is above zero, so the content of the knowledge matters and not its mere presence.

Generalization is claimed only if both also hold on the unseen families. Repetition is claimed only if a second donor-recipient step shows it again.

**Statistics.** One value per pair, paired t interval, Holm correction over the tests. Fixed sample, no interim look, no pair left out, every start logged. A verdict of "no effect" needs an interval that excludes the smallest worthwhile effect; anything else is INCONCLUSIVE.

**Sample size.** Pairs needed for 80% power per test, one-sided, alpha 0.05/3. In brackets: the range from the uncertainty of the measured standard deviation.

| True effect | `process` minus `empty` | `process` minus `shuffled` |
|---|---|---|
| 0.01 | 222 [149, 366] | 315 [211, 519] |
| 0.02 | 56 [38, 92] | 79 [53, 130] |
| 0.03 | 25 [17, 41] | 35 [24, 58] |

Power for *both* tests together is lower than 80%; the frozen protocol must size for that. Forty pairs took under four minutes on this machine, so compute is not the obstacle.

**Smallest worthwhile effect: NOT DECIDED.** It has to be fixed and justified by the owner before the freeze, not chosen to fit an affordable sample.

## Do not run it yet
The calibration gives no sign that the present search memory helps. Running a large confirmatory test on it would most likely produce a precise null. First needed:
1. an improver state that can change more than the shares of the templates;
2. an exploratory sign that it helps, on development names only;
3. a decided smallest worthwhile effect;
4. a frozen protocol, with task seeds from a public random source that does not exist at the freeze;
5. a person or group outside the project who agrees to rerun the scoring.

## Threats to validity
Same authors for tasks, improver and analysis. Synthetic tasks with a measured ceiling near 0.79, against 0.76 to 0.78 reached. Six donor generations may teach too little. The programs of the calibration ran without the sandbox and adopted nothing.

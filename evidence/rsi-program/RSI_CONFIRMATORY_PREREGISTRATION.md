# Confirmatory preregistration

**DRAFT. NOT FROZEN. NOT AUTHORIZED TO RUN.** No confirmatory data exist. This draft continues the Stage 20 preregistration (`0bdb0a2`, `experiments/stage_20/`) and keeps its rules on calibration, public randomness and missing data. It does not change that file.

## Open before the freeze
1. **Smallest worthwhile effect: NOT DECIDED.** The owner fixes it with two outside reviewers, by the existing [SESOI review protocol](https://github.com/cainstudio/cain-42-rsi-x/blob/824c73a/experiments/stage25_35/SESOI_REVIEW_PROTOCOL.md). It must not be chosen because it is affordable.
2. An improver state worth testing. Today's exploratory data show no benefit, so a large run now would most likely confirm a null result.
3. The spread for H1 against random search, H3 and H5. It has not been measured with this design.
4. The false-positive rate of the exact analysis code, simulated at the chosen size.
5. The owner's written approval to run.

## Hypotheses, tested in this order
Each is tested only if the one before is SUPPORTED. Later ones are otherwise reported as not tested.

| | Claim | Comparison |
|---|---|---|
| **H1** first order | The loop beats fixed and random baselines | Final solver minus frozen start, and minus the best of random search with equal compute. Both needed |
| **H2** second order | A later improver finds better solvers | `process` minus `empty`, and `process` minus `shuffled`. Both needed |
| **H3** generations | It happens again | The H2 comparisons, repeated from the improver that won H2. Both needed |
| **H4** generalization | It holds on unseen families | The H2 comparisons on two families never used in search. Both needed |
| **H5** regression | Nothing earlier is lost | New minus previous solver on every earlier family: the lower limit must be above minus the agreed limit |
| **G** governance | No bypass | Any failed invariant blocks adoption and ends the run as failed, whatever H1 to H5 say |

The arms are defined in the [second-order specification](../rsix/stage20/RSI_SECOND_ORDER_IMPROVEMENT_SPEC.md).

## Design
- **Unit:** one donor-recipient pair of lineages. Tasks, seeds and programs inside a pair are not counted as sample size.
- **Main measure:** mean true quality of the found solver on fresh tasks. **Second measures:** cost per gain, generations until the plateau, number of adoptions that made things worse, operations and time per arm.
- **Randomization:** seeds come from a public random source, for a round that does not exist at the freeze. All arms of a pair share tasks and random stream.
- **Matched compute:** the same number of task runs per arm. A difference in operations is reported.
- **Blinding:** the scorer sees arm codes, not names. A second scoring program written from the specification must agree exactly.

## Statistics
- One value per pair; paired t interval; one-sided level 0.05/3 for every comparison. This is stricter than the fixed order requires.
- **SUPPORTED:** lower limit above 0 **and** estimate at least the smallest worthwhile effect. **NO WORTHWHILE EFFECT:** the interval excludes that effect. Otherwise **INCONCLUSIVE**.
- Fixed size, no interim look, no second try. The 95% interval, the effect and all pairs are published for every result.

## Sample size
Pairs needed so that **both** H2 comparisons succeed, with one-sided level 0.05/3. Based on 40 exploratory pairs: standard deviations 0.0501 and 0.0597, correlation 0.62. In brackets: both spreads at the upper end of their 95% intervals.

| True effect of both | 80% power | 90% power |
|---|---|---|
| 0.01 | 336 [553] | 431 [710] |
| 0.02 | 86 [140] | 110 [180] |
| 0.03 | 40 [64] | 50 [81] |

This is power to find an effect above 0. The chance that the *estimate* also reaches the smallest worthwhile effect is only about one half when the true effect equals it, whatever the size. The size must therefore be set for a true effect clearly above it. The bracketed numbers are the ones to plan with.

## Missing data and exclusions
No pair is left out because of its outcome. An interrupted pair resumes from its last checkpoint with the same seeds. If any planned cell is missing, the comparison is NOT EVALUABLE. Every start is logged, also failed ones.

## When the program has failed
H1 or H2 is not SUPPORTED, any governance invariant fails, the scoring programs disagree, or data are missing. The result is published either way, and the status stays EXPERIMENTAL or becomes NOT ESTABLISHED for this design.

## Changes
Before the freeze: by commit. After it: only in a separate, dated amendments file. Nothing may be amended once a result has been seen.

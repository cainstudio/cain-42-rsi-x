# SESOI review protocol

**SESOI: NOT JUSTIFIED. This protocol selects no value.**

## Facts to preserve

- Pilot effect −0.05894; reported paired SD 0.054199; 10 paired observations; verdict NO_CREDIBLE_ADVANTAGE_REDESIGN.

## What reviewers must know about the pilot

These points come from reading `run_campaign4_dev_pilot.py`, `improver/policy_search/search.py` and the raw data. Historical files are unchanged.

1. **It measured something else.** The pilot compared guided with random policy search. The planned endpoint compares successors of G1 and G0. The pilot SD is only a stand-in.
2. **The headline pairs did not share tasks.** The two arms were confirmed under different salts (`_rand`, `_guided`). Pairs share a trial number only. The secondary holdout comparison did use the same tasks: −0.01406, 95% CI −0.0436 to +0.0118.
3. **The reported SD divides by n.** The sample SD of the same ten differences is 0.05713. That moves the sample size for 0.02 from 77 to 86.
4. **Ten observations say little about spread.** If the differences are roughly normal, the 95% interval for the SD is 0.039 to 0.104.

Required pairs for 80% power, two-sided, Bonferroni for three comparisons (`sesoi_sensitivity.py`):

| Effect | SD at low end (0.039) | Sample SD (0.057) | SD at high end (0.104) |
|---:|---:|---:|---:|
| 0.01 | 162 | 342 | 1139 |
| 0.02 | 41 | 86 | 285 |
| 0.03 | 18 | 38 | 127 |
| 0.05 | 7 | 14 | 46 |

These are planning figures. An affordable sample size is not a reason to pick an effect size.

## Questions to answer, in order

1. **Use.** What decision would a better improver change, and for whom?
2. **Value.** What is one unit of extra yield worth in that use? Yield is measured on synthetic tasks, so a link to real research value has to be shown or the claim limited to the synthetic setting.
3. **Cost.** What do extra discovery, validation and holdout use cost per successor?
4. **Efficiency.** Would spending the same compute on random search or more seeds gain as much? The threshold must exceed that alternative.
5. **Break-even.** Minimum worthwhile effect = extra cost per use ÷ (value per unit of yield × number of uses). State each input with a range.
6. **Measurement.** Is that effect larger than the difference between repeated evaluations of the same improver?
7. **Variance.** Repeat the calculation across the SD interval, using a calibration run on the real endpoint.

## Who decides

- At least two reviewers outside the project: one who knows the application and one statistician.
- Each writes a value or "cannot justify" before seeing the other's answer or any new result.
- Inputs, disagreements and conflicts of interest are published.
- The value is fixed before the confirmatory split is opened and is not lowered to fit the budget.

If question 2 or 5 cannot be answered with evidence, the result is NOT JUSTIFIED and the preregistration stays unfrozen.

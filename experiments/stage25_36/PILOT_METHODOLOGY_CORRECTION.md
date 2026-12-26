# Pilot methodology correction

Applies to `experiments/stage25_33/dev_pilot_results.json`. The raw data and historical reports are unchanged. This document corrects how they may be read.

**The pilot says nothing about whether a successor improver is better.**

## What was wrong

**1. It answered another question.** The pilot compared guided with random policy search, both starting from G0. It built no successor improvers and compared none. Its result is neither for nor against the RSI-X claim.

**2. The headline pairs were not matched.** In each trial, the two methods were confirmed on tasks generated from different salts, ending in `_rand` and `_guided` (`run_campaign4_dev_pilot.py:81-82`). The "pairs" share a trial number, not tasks. Differences in task difficulty were therefore not cancelled, and the result should not have been called paired.

**3. The spread was understated.** The reported 0.054199 divides by n. With ten differences standing for a larger population, the usual estimate divides by n − 1.

## Corrected figures

`python3 experiments/stage25_36/paired_analysis.py`

| Guided minus random | Headline comparison | Secondary holdout comparison |
|---|---:|---:|
| Mean difference | −0.05894 | −0.01406 |
| Spread as reported (÷ n) | 0.05420 | 0.04552 |
| Sample SD (÷ n − 1) | **0.05713** | **0.04798** |
| Same tasks for both methods | **No** | Yes |
| Reported 95% interval | −0.0887 to −0.0230 | −0.0436 to +0.0118 |

The holdout column is the only matched comparison. Its interval includes zero.

## What the mismatch does and does not mean

Both sets of tasks came from the same generator. The mismatch therefore adds noise and removes the benefit of pairing, but does not by itself push the mean in one direction. The −0.05894 can still be read as a rough development signal about guided search. It is not an estimate of successor-improver quality, whatever its sign.

## Kept and withdrawn

| Conclusion | Status |
|---|---|
| Guided search showed no credible advantage in this pilot; redesign it | **Kept** |
| Successor-improver improvement: NOT SUPPORTED | **Kept**, because no valid test exists, not because of the pilot's negative number |
| −0.05894 is a task-matched paired effect | **Withdrawn** |
| −0.05894 is evidence about successor improvers | **Withdrawn** |
| 0.054199 is the sample SD | **Withdrawn** |
| The pilot SD can size a successor-improver study | **Withdrawn** |

## Preventing a repeat

`paired_analysis.py` stops with an error if the arms used different tasks, unequal compute, missing scores or repeated evaluations. It divides by n − 1 and counts lineages, not episodes. Tests: `tests/stage25_36/test_paired_analysis.py`.

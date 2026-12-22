# Successor-improver endpoint and matched-task protocol

**DRAFT. Not frozen, not authorized, not run. Endpoint validity: NOT ESTABLISHED.**

## Question

Does improver policy P1 build better *improvers* than policy P0, given the same resources?

## Design

```
one lineage pair i: same parent state, same seed, same budgets
  P0 builds successor S0_i ──> S0_i searches discovery tasks D_i ──> mechanism M0_i ─┐
  P1 builds successor S1_i ──> S1_i searches discovery tasks D_i ──> mechanism M1_i ─┴─> both scored on the same sealed tasks H_i
```

| Element | Definition |
|---|---|
| **Outcome** | Normalized quality of the arm chosen by the mechanism, 0 to 1. Any failure or missing observation is 0 |
| **Endpoint** | `Y_i` = mean over the tasks in H_i of score(M1_i) − score(M0_i) |
| **Target** | The average of `Y_i` over new lineage pairs from the same starting distribution |
| **Experimental unit** | **One lineage pair.** Tasks, episodes and evaluation seeds inside a pair are repeated measurements and do not add to n |
| **Tasks** | Identical task IDs, families and evaluation seeds in both arms. D_i and H_i never overlap |
| **Compute** | Same build budget, search budget and number of attempts. Failed attempts count against the budget |
| **Scoring** | `independent_eval/`, with arm names hidden, on tasks held by an external custodian |
| **Analysis** | `paired_analysis.py`: mean difference, sample SD over pairs, interval |

## Controls

| Control | What it must show |
|---|---|
| P0 against P0 | No difference. Otherwise the procedure is biased |
| Known better improver, built on purpose | A difference is found. Otherwise the endpoint cannot see improvement |
| Random policy changes, same budget | P1 beats luck |
| P1 with its inherited change removed | The gain comes from what was inherited |

The first two test the endpoint itself. **If either fails, the study stops**, because its result would mean nothing.

## Before it can be frozen

1. Calibration on development tasks with the first two controls and the spread of `Y_i`. This needs its own authorization.
2. A smallest worthwhile effect, justified by two outside reviewers who have not seen the sample-size tables.
3. Sample size from the calibrated spread, allowing for its uncertainty and for several comparisons.
4. Tasks sealed by an external custodian, with a separate witness.
5. `python3 -m independent_eval.confirmatory_gate PREREG.json` with nothing left to refuse, then human review and a signed authorization.

## Known weaknesses

- Tasks are synthetic, so a positive result would apply to this task family only.
- P1 is a single policy. More lineage pairs show whether *this* P1 is better, not whether the process reliably produces better ones. That needs several independently produced P1s.
- One generation is not recursion.

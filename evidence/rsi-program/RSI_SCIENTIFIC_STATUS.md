# RSI scientific status

**RSI EXPERIMENTAL.** AGI: NOT ESTABLISHED. LEVEL E: NOT ESTABLISHED. Verified independent external replications: **0**.
Written 2026-12-25. This is an internal assessment, not a certification.

## What can be said

| Statement | Kind of evidence | State |
|---|---|---|
| The loop finds solvers that beat fixed baselines on fresh tasks of the same synthetic kind | Historical, preregistered: Stage 11 H1 +0.037 (lower bound +0.026); Stage 12 H2 +0.046 (lower bound +0.035) | Supported, internal, synthetic tasks only |
| It beats random search with the same compute | Stage 11 H3 +0.022 (lower bound +0.007), supported. Stage 12 H4 +0.022, not supported after correction | **Mixed** |
| The final solver does better than the best fixed baseline on task types not used in the search | Stage 13 S6 +0.0405 (lower bound +0.0359); Stage 12 H10 +0.014 against no inheritance | Supported, internal, synthetic. It is about solvers, not about the improver |
| Later generations keep improving | Stage 20.32: +0.0134 [-0.0007, +0.0274] over generation 1 | **Not shown.** Nearly all of the gain comes in generation 1 |
| The improver gets better at improving | Stage 13 main test +0.0000, p = 0.54; 3 of 9 criteria met | **Not supported** |
| An outside team has replicated the science | None | **Not established, count 0** |
| Someone outside has rerun a CAIN-42 engine | One person who declares no ties to the company reran the older engine KSR-81R and signed a [report](https://zenodo.org/records/25246277): REPRODUCED, 14 of 14 main claims, one secondary control outside its tolerance | A rerun of fixed code against its stored record. The report itself says it is **not a new scientific replication** and does not show general RSI. The run output is not public |

## Why ordinary improvement is not RSI
A program that changes its own code, a rising benchmark score or a passing test suite shows first-order change at most. RSI needs direct evidence that a later *improver*, given the same starting solver, tasks and compute, produces better improvements than an earlier one, and that this happens again.

## The negative pilot is kept
Campaign 4, 20 December 2026: random 0.19212245496724317, guided 0.13318022564307852, difference -0.05894222932416464, 95% interval [-0.0887, -0.0230], 10 trials. Verdict **NO_CREDIBLE_ADVANTAGE_REDESIGN**. The record is unchanged.

What was wrong with that experiment:
1. The guided arm was not guided. All candidates were proposed before the first score existed, so what it learned was never used.
2. It searched a smaller neighbourhood than random search.
3. A candidate tried only once got no penalty for uncertainty.
4. The headline comparison gave the two arms different tasks. On shared tasks the difference was -0.0141 [-0.0436, +0.0118].
5. The published spread, 0.0542, divides by n. The usual sample value is 0.0571.

Points 1 to 5 are facts about the code and data. That 1 to 3 *caused* the loss is likely but untested. **We found no later confirmatory experiment that tests a guided search which really uses its scores against random search**, so the original question is still open.

## Problems found in earlier results
- On the first task families, a solver's score depended on its name (Stage 11, finding E0), and a policy's score did too ([correction](../../experiments/second_order_correction_2026-12-23/README.md)). Early gains such as 0.458 to 0.565 should not be used until measured again.
- One published second-order figure, +0.0425, came before its "preregistration". It does not count.
- Stage 13's acceptance test kept 8.5% false improvements; the limit was 5%.
- Stage 14 found that after a lineage's first success, genuine improvements became about 140 times rarer.

## Classification
**RSI EXPERIMENTAL.** "Evidence qualified" would need a positive confirmatory second-order result. There is none.

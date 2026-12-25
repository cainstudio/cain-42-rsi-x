---
title: "Recursive Self-Improvement AI: Architecture, Evaluation and Evidence"
heading: "Recursive self-improvement in AI"
description: "What recursive self-improvement means, how first-order and second-order improvement differ, what evidence would show it, and how far the CAIN-42 RSI-X experiments got."
permalink: "/recursive-self-improvement/"
---
# Recursive self-improvement in AI

A system improves itself *recursively* when an improvement makes it better at finding the next one. A system that gets better at a task, but always learns at the same pace and by the same method, is improving without recursion.

That difference is easy to state and hard to measure.

## Six claims that are not the same

| Claim | What it needs | CAIN-42 RSI-X today |
|---|---|---|
| An improvement loop exists in code | Working software | Yes, on `main` |
| A result improved in one experiment | A better score than the start | Yes, on synthetic tasks |
| The advantage is real | Fresh tasks, equal budgets, fair controls, a rule fixed in advance | In part: single improvements have held up on unseen tasks |
| Later generations keep improving | Several successful cycles in most runs | No: most runs stop after one |
| The improver itself improved (second order) | A later improver finds more than an earlier one with equal resources | Not supported |
| Others found the same | Independent teams repeating it | 0 replications |

A system can satisfy the first row and fail every other one. Software that runs in a loop is not evidence of recursion.

## How apparent improvement fools people

These are not hypothetical. Each one was found in this project's own results.

- **The best of many noisy scores.** Try 24 candidates on a noisy test and the winner is partly the luckiest. A separate set of tasks must confirm it.
- **Names that change scores.** In the first evaluator, random noise was derived from a candidate's name. Renaming an identical policy moved the measured effect by up to about 0.04, more than the effect being claimed. See the [published correction](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/experiments/second_order_correction_2026-12-23/README.md).
- **Running out of easy gains.** One improvement followed by a flat line looks like success if you compare only the first and last generation.
- **Weak comparisons.** Random search with the same budget is a hard opponent. In one campaign, one of five random policies scored higher than the selected policy.

## What a fair second-order test looks like

1. Freeze the original improver and a later one, and identify both by hash.
2. Give both the same starting solver, computing budget and random streams.
3. Use problems that neither has seen.
4. Compare how much *improvement* each one finds, not how good its solver already is.
5. Add controls: random changes, a placebo inheritance and renamed copies of the baseline.
6. Publish the rule for success before running anything.

Stage 13 of this project followed this pattern with 192 lineages (six conditions, 32 each). It met 3 of its 9 criteria and did **not** establish second-order improvement. [Experiments and results](experiments.md) has the numbers.

## Why publish a negative result?

It narrows the question. A follow-up analysis found that after the first gain, the chance of keeping another genuine improvement fell from 0.47 to 0.003 per generation. Fewer real improvements were left to find, and the acceptance test could not reliably confirm the small ones that remained. A next design has to address both.

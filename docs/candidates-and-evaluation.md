---
title: "Candidate Generation, Evaluation and Selection | CAIN-42 RSI-X"
heading: "Candidates, evaluation and selection"
description: "How RSI-X creates candidate mechanisms, how its synthetic tasks score them, how selection learns, and which weaknesses the project found in its own evaluator."
permalink: "/candidates-and-evaluation/"
---
# Candidates, evaluation and selection

## The task

Each task hides the quality of a set of options. A mechanism may try options a fixed number of times, usually 16, and gets a noisy answer each time. It then names one option, and its score is that option's true quality.

| Family | Options | Noise | Used for |
|---|---|---|---|
| REPAIR | 24 | 0.25 | Development and confirmation |
| MATH | 32 | 0.35 | Development and confirmation |
| CAUSAL | 20 | 0.30 | Development and confirmation |
| SCHED | 18 | 0.45 | Transfer |
| ROUTE | 28 | 0.20 | Transfer |

The names suggest real fields, but these are all variations of one abstract choice problem. No code is repaired and no mathematics is done. Every task is defined in `make_task` in [`evaluator.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/evaluation_engine/evaluator.py).

## Where candidates come from

**Changed parameters.** [`generator.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/candidate_generation/generator.py) has six operators: `mutate_param`, `crossover`, `strategy_switch`, `novelty`, `local_refine` and `compose_hybrid`.

**Invented programs.** [`invent.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/invention_engine/invent.py) fills human-written templates with new values, and can mutate or combine earlier programs. "Invention" means that the system wrote and selected a program nobody chose by hand. People wrote the templates.

## How selection learns

[`AdaptiveSelector`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/adaptive_selection/selector.py) records how much each operator's candidates gained. Operators with a positive average gain are drawn more often. Statistics can be passed to the next generation at a reduced weight; that option is off by default so that earlier runs stay reproducible.

## When a change is adopted

A candidate must beat the best one so far on development tasks by more than `accept_margin`, and then beat the parent on separate confirmation tasks. A changed policy must win on its own set of confirmation episodes, with the same candidate and trial budgets as its parent.

Rejected candidates are kept in `candidates.json` for each generation, with their scores.

## Known weaknesses of this evaluator

- **Finding E0: parameters often have no effect.** Most task families have at least as many options as trials, so a parameter mechanism spends its budget on the first look at each option. Its settings never matter, and the score depends on noise derived from its name. Improvements between parameter mechanisms in the early results are therefore unsupported.
- **Bare comparison.** The default engine adopts any positive difference, without a significance test. The optional race engine uses a paired test.
- **Little room.** On these tasks a planner written by hand reaches 0.641 and the engines about 0.61, so [few real gains are left](experiments.md#why-the-loop-levels-off).
- **Small samples.** The sealed comparison uses 15 tasks and 5 seeds.

Later experiments (Stages 11 to 14) replaced this evaluator with paired tests and shared randomness. The original stays published so that its results can be checked. See [experiments](experiments.md).

---
title: "RSI-X Experiments and Results | Positive, Negative and Inconclusive"
heading: "Experiments and results"
description: "Measured results of the CAIN-42 RSI-X experiments from G0 to G10 and Stages 11 to 14, with confidence intervals, controls, corrections and negative findings."
permalink: "/experiments/"
---
# Experiments and results

**In short:** the system found real single improvements on synthetic tasks. It did not keep improving, and there is no support for the claim that it became better at improving. All experiments were run by the project itself.

## The original campaigns, G0 to G10

Average quality of the chosen option on sealed test tasks, where 1.0 would be perfect:

<figure><svg viewBox="0 0 700 195" role="img" aria-labelledby="d1t"><title id="d1t">Sealed quality: random search 0.4441, G0 0.4584, G1 to G9 0.5648, G10 0.5723</title><defs><marker id="d1a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><text x="130" y="33" text-anchor="end">Random search</text><rect class="ok" x="142" y="14" width="231" height="28" rx="3"/><text x="383" y="33">0.4441</text><text x="130" y="73" text-anchor="end">G0, the start</text><rect class="ok" x="142" y="54" width="238" height="28" rx="3"/><text x="390" y="73">0.4584</text><text x="130" y="113" text-anchor="end">G1 to G9</text><rect class="ok" x="142" y="94" width="294" height="28" rx="3"/><text x="446" y="113">0.5648</text><text x="130" y="153" text-anchor="end">G10</text><rect class="ok" x="142" y="134" width="298" height="28" rx="3"/><text x="450" y="153">0.5723</text><path d="M142 6V172M662 6V172"/><text class="s" x="142" y="188" text-anchor="middle">0</text><text class="s" x="662" y="188" text-anchor="middle">1.0</text></svg><figcaption>Average sealed quality on 15 tasks with 5 seeds each.</figcaption></figure>

| Comparison | Difference |
|---|---|
| G10 against the start, G0 | +0.1139 |
| G10 against G5 | +0.0075 |
| G10 against random search | +0.1282 |

Nearly all of the gain came in the first generation. The next eight generations added nothing, and the tenth added very little.

**Read these numbers with care.** The project later found that this evaluator derived random noise from a candidate's name, and that most parameter settings had no effect ([Finding E0](candidates-and-evaluation.md#known-weaknesses-of-this-evaluator)). The scores can be reproduced exactly, but should be treated as unverified evidence of improvement.

### On two unseen task families

| | Average quality |
|---|---|
| G0 | 0.5815 |
| G10 | 0.7396 |
| Random search | 0.5138 |

G10 was 0.0134 *worse* than G5 on these tasks.

## Did the improver itself improve?

Each row compares how much improvement a later policy finds with what an earlier one finds.

| Analysis | Difference | 95% interval | Reading |
|---|---|---|---|
| First publication, 19 December | +0.0098 | −0.0309 to 0.0500 | Inconclusive. The code published with it does not produce this figure |
| Rerun, 20 December | +0.0425 | 0.0040 to 0.0809 | Not accepted: its plan was written after the result was known |
| 30 episodes | +0.0052 | −0.0206 to 0.0309 | Inconclusive, p = 0.33 |
| Campaign 3 | +0.0213 | −0.0091 to 0.0502 | Inconclusive, p = 0.085; one of five random policies did better |

Renaming an identical policy moves this measure with a standard deviation of about 0.015, so effects of this size cannot be told apart from an artifact. [Full correction](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/experiments/second_order_correction_2026-12-23/README.md).

## Controlled experiments, Stages 11 to 14

These used a new evaluator with paired statistical tests.

| Stage | Question | Result |
|---|---|---|
| 11 | Does the loop beat simple baselines? | **Mixed.** Better than the best fixed baseline (+0.037) and random search (+0.022), not better than the older loop. Runs flatten after one improvement |
| 12 | Do gains repeat and carry over? | **Mixed.** Some transfer to unseen tasks (+0.014). Repeated cycles in only 3 of 12 runs. The placebo control was invalid |
| 13 | Does inheriting experience speed up later improvement? | **Not established.** 3 of 9 criteria met. Full inheritance against none: +0.000 cycles, p = 0.54. The false-acceptance check also failed (8.5%) |
| 14 | Why does improvement stop? | **Diagnostic.** The chance of keeping a genuine gain falls from 0.47 to 0.003 per generation after the first one |

The [README on `main`](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/README.md) links the report, raw data and verifier for each stage.

A later confirmatory campaign, prepared in Stage 20, has not produced a result.

## Why the loop levels off

In December 2026 the project compared its default engine with a newer one, the race engine: 24 separate runs each, six generations, with the decision rule written before the runs. Average quality on fresh tasks:

| Engine | Start | After 1 generation | After 6 generations |
|---|---|---|---|
| Default | 0.458 | 0.537 | 0.609 |
| Race | 0.458 | 0.609 | 0.618 |

**The race engine is not shown to end better.** The final difference is +0.0089, 95% interval −0.0017 to 0.0195. It is ahead after one generation (+0.0725, interval 0.0380 to 0.1070), a secondary result. The computing effort was not equal.

Two measurements explain the flat line:

- **Little is left to gain.** A planner written by hand for these tasks reaches 0.641. That is probably close to the best possible score, but not a proven limit.
- **The test for adoption cannot see it.** With 60 tasks it reliably notices only gains of about 0.12.

So on these tasks a flat line is evidence neither for nor against further improvement. [Data, scripts and limits](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/stage20.31-adoption-transaction/engine-comparison/README.md).

## What would change the conclusion

A plan published in advance, a valid placebo, several genuine cycles in most runs, an advantage over random search with an equal budget, and a repeat by people outside the project. Until then: scientific RSI, Level E and AGI are **not established**.

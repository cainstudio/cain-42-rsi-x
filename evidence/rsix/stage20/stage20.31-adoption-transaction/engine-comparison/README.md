# Why RSI-X stops improving: engine comparison, ceiling and detection power

25 December 2026. Run by the project itself. This is not an independent replication, and it does not show recursive self-improvement.

## Findings
1. **The race engine is not shown to end better than the legacy engine.** After six generations the difference is +0.0089, 95% interval [-0.0017, 0.0195]. The rule fixed before the run required the whole interval to be above 0.
2. **It gets there sooner.** After one generation the difference is +0.0725 [0.0380, 0.1070]; after three it is no longer clear. These are secondary results.
3. **The tasks are nearly exhausted.** A planner written by hand for these tasks reaches 0.641. The engines reach 0.609 and 0.618, from a start of 0.458.
4. **The adoption gate cannot see what is left.** With 60 tasks and independent noise it notices, 80% of the time, only gains of about 0.12 or more. About 0.03 is left.

So a flat line after the first gain is what these tasks and this gate would produce even with a good improver. It is not evidence for or against second-order improvement.

## Engine comparison
Commit 73ccf69d0753696e5a514690017b5a29cc460231, 24 lineages, six generations, real governed runs in the sandbox. Quality on 300 fresh tasks per lineage:

| Engine | G0 | G1 | G2 | G3 | G4 | G5 | G6 |
|---|---|---|---|---|---|---|---|
| Legacy | 0.4577 | 0.5368 | 0.5719 | 0.5902 | 0.5945 | 0.6068 | 0.6087 |
| Race | 0.4577 | 0.6093 | 0.6093 | 0.6137 | 0.6136 | 0.6174 | 0.6176 |

| Descriptive | Legacy | Race |
|---|---|---|
| Adoptions | 51 | 28 |
| Adoptions after which measured quality was lower | 15 | 2 |
| Lineages with two or more adoptions that raised measured quality | 10 of 24 | 2 of 24 |
| Mean time per lineage | 212 s | 111 s |

"Raised" and "lowered" are measured with noise, so small changes may have the wrong sign.

## Ceiling
The planner knows how task values are distributed and plans the 16 pulls by dynamic programming. When it may return to one, two or three earlier arms it scores 0.623, 0.639 and 0.641 (standard error 0.002). The value has almost stopped growing, so the best possible score is probably close to this. It is not a proven upper bound: the planner treats arms as independent, and they are not quite.

## Detection power
Two planners with a true difference of about 0.015, 18,000 paired tasks:

| Noise | Standard deviation for one task | 60-task gate notices it | Gain noticed 80% of the time | Tasks needed to notice this gain |
|---|---|---|---|---|
| Independent (as now) | 0.386 | 9% | 0.124 | about 4,260 |
| Shared by both solvers | 0.183 | 18% | 0.059 | about 800 |

## What follows
1. Give candidate and parent the same reward for the same arm and pull number. That cuts the tasks needed by about five times in this test, at no cost in compute.
2. Decide how many tasks the gate uses from the smallest gain worth keeping, not from a fixed 60.
3. Test repeated improvement on tasks with more room. On these, a second and third real gain are hardly possible.

## Limits
- PYTHONHASHSEED was not fixed. The legacy engine at this commit depended on it, so its lineages cannot be repeated exactly.
- Compute was not equal: the legacy engine also searches for policies. Other work ran on the same machine, so times are approximate.
- One trial lineage (900) was run first and is not counted. The plan was written after it and before the 24 lineages; it was stored locally, not published in advance.
- The ceiling and power tests came after the first trial and are exploratory.

AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0

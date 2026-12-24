# Where the three second-order results came from

**None of the three results supports second-order RSI.** They come from different code, different baselines or different tests, so they must not be averaged.

| Result | Effect | 95% interval | Improved policy | Episodes | Source |
|---|---|---|---|---|---|
| Published 19 Dec | +0.009782 | -0.0309 to +0.0500 | `pol_3f247f3d` | 10 | `experiments/second_order/` |
| 20 Dec rerun | +0.042479 | +0.0040 to +0.0809 | `pol_91ff9b2a` | 10 | `experiments/higher_order_rerun_2026-12-20/` |
| 30 episodes | +0.005247 | -0.0206 to +0.0309 | `pol_3f247f3d`, called G7 | 30 | `experiments/campaign2/` |

## What we found

1. **The first result did not come from the code published with it.** That code gives +0.042479 every time. If the `compose_hybrid` operator is removed, it gives exactly +0.009782302091828076 and the original policy. The snapshot's own checksum list confirms this. It lists `self_modify.py` as `342d9078...`, which is exactly the file without that operator, while the stored file is `bc9d52c3...`. So the operator was added after the first run, and the saved copy of the code was not the code used.
2. **The "frozen" G0 baseline changed.** Its operator set differs between the first two results.
3. **A policy's name changes its score.** The name seeds the random numbers. In 92 copies of G0 that differed only in name, the 10-episode effect had a standard deviation of 0.015 and ranged from -0.033 to +0.041. An effect of 0.0098 or larger, in either direction, appeared in 58% of them.
4. **The 30-episode test chose between identical policies.** G5, G6, G7 and G8 are all `pol_3f247f3d`, with selection scores from 0.200 to 0.302. G7 won by chance.
5. **The 20 December "preregistration" came after the result.** The rerun was committed at 01:14 UTC and the preregistration at 01:25. The five confirmation runs repeated the same deterministic calculation.

The 30-episode result reproduces exactly.

| Requirement | Met? |
|---|---|
| Equivalent policies | No |
| Frozen tasks | The task code did not change the first two results; the task sets differ in the third |
| Equal compute | Yes for candidate count: 24 each |
| Same discovery opportunities | No: different operators and random streams |
| Endpoint fixed before the result | Not shown for the first; no for the second; the third has a dated file but was published together with its result |

## What a sound test needs

Use the same random stream for both policies, a baseline fixed by hash, fresh tasks and a preregistration published before any run. Compare against renamed copies of the baseline.

The renaming check is exploratory and used development tasks. Its output is in `evidence/policy_rename_test.txt`.

## Timeline (all times UTC, from Git)

| Time | Commit | What happened |
|---|---|---|
| 19 Dec 00:08 | `4d443f3` | First publication: +0.009782, with code that does not produce it |
| 20 Dec 01:14 | `d041194` | Rerun published: +0.042479 |
| 20 Dec 01:25 | `089f270` | Protocol for that same test "preregistered" |
| 20 Dec 01:27 | `a0f346f` | "Preregistered" results published: +0.042479 again |

## Does the score depend on things that should not matter?

| Change to the same G0 policy, 10 episodes | Change in score |
|---|---|
| Exact copy | +0.0000 |
| Saved to JSON and loaded again | +0.0000 |
| Unused field added | +0.0000 |
| Operators listed in reverse order | -0.0079 |
| Keys sorted alphabetically | +0.0051 |
| New name (92 copies) | standard deviation 0.0150 |

With 30 episodes, 29 renamed copies had a standard deviation of 0.0093 and a mean of +0.0085. 72% moved by at least 0.0052, the size of the published 30-episode result.

**The evaluation is not neutral to names or ordering.** Any comparison made with it mixes the policy's effect with this noise.

## How each result may be used

| Result | Use |
|---|---|
| +0.009782 | Exploratory. The code that made it was not published |
| +0.042479 | Exploratory. The outcome was known before the preregistration |
| +0.005247 | Inconclusive. It reproduces, but the policy was picked from identical candidates and the test is name-sensitive |

GB-4, an outside automated audit, also got +0.042479 from a fresh run and called the second-order claim CONTRADICTED.

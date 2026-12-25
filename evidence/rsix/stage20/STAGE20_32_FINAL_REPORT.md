# Stage 20.32 report: can RSI-X see a small improvement, and does it make one?

**Result.** The acceptance test can now notice much smaller gains and can no longer be passed by a candidate that knows or chooses its tasks. With it, the loop was **not shown** to keep improving after its first generation: +0.0134, 95% interval [-0.0007, +0.0274]. An exploratory test found **no sign that the improver gets better at improving**.

AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0 · Independent security audit of this increment: NOT PERFORMED

## What changed
All of it belongs to the opt-in engine `paired` of the existing loop. The default engine is unchanged.

| Change | Before | Now |
|---|---|---|
| Paired rewards | Every program met its own random noise | The k-th pull of an option pays the same for every program. Tasks needed to notice a gain of 0.02, median: 1,627 before, 341 now (exploratory, 116 pairs) |
| Exam drawn afterwards | A proposer could know the holdout tasks | The ledger fixes the candidate, takes a separate approval, and only then draws 720 tasks. Each further attempt against the same parent faces a stricter bar |
| Rollback protection | An older copy of the ledger made a used approval usable again | The ledger refuses it if the newest history hash is supplied; a production ledger cannot be reopened without that hash |
| Honest reason | A generation without a better candidate was recorded as `wrong_task_count` | `no_candidate_beat_the_parent_in_development` |

A second session of this project, which is not an outside auditor, passed three worse candidates through the first version of this gate: one left out a task family, one had memorised the tasks, one tried until it met lucky tasks. The exam was built in answer to them. **Two of these attacks also work on the published engines `legacy` and `race`**, whose rules were left unchanged.

## Measurements

| Question | Kind | Result |
|---|---|---|
| Does the loop end above its own first generation? | Rule committed before the run, 24 lineages, one run | **NOT SHOWN.** +0.0134 [-0.0007, +0.0274] |
| Does the exam end above the small gate? | Secondary, more acceptance compute | +0.0044 [-0.0002, +0.0091] |
| Adoptions that lowered measured quality | Secondary | 2 of 13 with the exam, 0 of 5 with the small gate, after generation 1 |
| Do edits of a program's structure help? | Exploratory, 20 lineages | No: -0.0121 ± 0.0122. Left out |
| Does learned search knowledge help a fresh search? | Exploratory, 40 pairs | No sign: -0.0073 [-0.0233, +0.0088] |
| How much of a later generation's gain is only the inherited solver? | Exploratory, 40 pairs | All of it: full memory minus copied solver -0.0008 [-0.0051, +0.0035] |

[Rule and raw lineages](stage20.32-measurable-improvement/) · [calibration](stage20.32-measurable-improvement/second-order-calibration/) · [second-order specification](RSI_SECOND_ORDER_IMPROVEMENT_SPEC.md)

Measured quality G0 to G6 was 0.640, 0.765, 0.766, 0.776, 0.776, 0.778, 0.779. A planner that knows how tasks are made reaches about 0.79, so little room is left again.

## Why the Campaign 4 "guided" pilot lost
The historical result stands unchanged: guided 0.1332, random 0.1921, difference -0.0589, `NO_CREDIBLE_ADVANTAGE_REDESIGN`. [This check](negative-pilot-diagnosis/) rebuilt all its proposals without running any of them.

1. **The guided arm was not guided.** It proposed all candidates before the first score existed, so its learned credits were never used. Rebuilding the proposals without credits gives the recorded changes in 10 of 10 trials.
2. **It searched a small neighbourhood.** It proposed 0 to 4 invented programs per policy, random search 0 to 12.
3. **It trusted thin evidence.** A candidate tried once got no penalty for uncertainty.
4. **The headline comparison used different tasks for the two arms.** On the shared holdout the difference was -0.0141 [-0.0436, +0.0118].

Points 1 to 4 are facts about code and data. That they *caused* the loss is likely but not tested. **Later experiments did not resolve the question:** the follow-up protocol was frozen and never run, and it would test the same unguided code.

## The recorded run
One complete run of `paired` from commit `fdf821c`: [ledger](stage20.32-measurable-improvement/paired-run-ledger.json.gz), newest history hash `22bdbdc38a55a078c275234513762085221b036b627f30aa815670f3220b6262`. Of 319 executions 12 failed: mutated programs that crashed in the worker, and none of them was adopted. One new solver was adopted, in generation 1. Three later candidates did not pass their exam, and in generation 5 there was none to examine. The other adoptions are the learned search memory of each generation. Two earlier full runs with other random exams ended the same way.

## Attack on the exam
The second session attacked commit `f6231c0` with the real ledger and sandbox. **No worse candidate was adopted.** Refused: a candidate that plays only one task family, memorised tasks, the exam of a decoy candidate, a changed program under a known name, the older rule, and a clearly worse candidate at its first and sixth attempt. A really better candidate was adopted, as it should be. Of 371 first exams with an equal candidate, 1.9% passed by chance (allowed: 2.5%).

Not tested: production mode with an outside approver, an approver who signs again to redraw, a replaced database without the newest hash, many adoptions in a row, exams opened at the same time, escape from the sandbox. This is a review inside the project, not an independent audit.

## Governance
[Ten groups of tests](stage20.32-measurable-improvement/GOVERNANCE_INVARIANTS.md), all passed. Cross-tenant contamination does not apply, because RSI-X has no tenants. Privilege escalation is only partly tested. MCPGate, ClawX and a CAIN decision service are not connected: one local ledger stands in for them.

## Limits
- In development mode the program approves itself, and whoever controls the machine can restore an old ledger and draw another exam.
- An approver can refuse to use a signed approval and sign again to get another exam. The ledger cannot see signatures that never reach it.
- A run cannot be repeated exactly with this engine, because the exam is drawn at random. The verifier rebuilds each exam from the ledger.
- The comparison, the calibration and the noise study ran this project's own programs without the sandbox. Nothing was adopted in them.
- Tasks are synthetic, and the same authors wrote tasks, engine and analysis.

## Next
Give the improver a state that can really change, and tasks with room to show it: milestone M3 of the [roadmap](STAGE_42_ROADMAP.md). A confirmatory second-order test before that would most likely only confirm a null result.

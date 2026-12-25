---
title: "Limitations and Open Problems | CAIN-42 RSI-X"
heading: "Limitations and open problems"
description: "What CAIN-42 RSI-X has not shown, where its governance can be bypassed, known defects in the newest branch, and the open problems that matter most."
permalink: "/limitations/"
---
# Limitations and open problems

## What has not been established

| Statement | Status |
|---|---|
| Artificial general intelligence | NOT ESTABLISHED |
| Scientific recursive self-improvement | NOT ESTABLISHED |
| Level E, an internal milestone of the CAIN-42 program | NOT ESTABLISHED |
| Independent external scientific replications | 0 |
| Independent security audit of the Stage 20 code | NOT PERFORMED |
| Security of the project's libraries and overall release | NOT CERTIFIED by the external audit |

## Research limits

- All tasks are synthetic variations of one choice problem. Nothing here shows an ability to improve real software or a language model.
- People wrote the task families and the program templates. The search space is small.
- Most runs stop improving after one step.
- The original evaluator had flaws that make its headline gains unreliable as evidence.
- The authors designed, ran and analyzed every experiment.

## Defects in the newest branch

The ten defects listed here for Stage 20.26 and 20.27 are fixed in [Stage 20.31](https://github.com/cainstudio/cain-42-rsi-x/tree/f705ae6093588496b66907ed7602a4f9b06dc6b3) or no longer apply. The [script that demonstrates them](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/stage20.26-authorization-ledger/known_defect_probes.py) still runs against the old commit. One remains in a different form: **in development the runner still approves its own requests.**

Known weaknesses of the new version:

1. Whoever proposes a candidate also chooses its confirmation tasks, and can [get a worse candidate adopted](governed-ai-self-improvement.md#what-stays-open) that way.
2. The default engine adopts any higher average, without a statistical test.
3. A stopped run can be recovered but not continued.
4. Mechanism, policy and search memory are adopted in three separate transactions.
5. Changes to the policy are decided on only 3 episodes.
6. Four older campaign scripts and a set of security checks have no test of their own under the new rules.

The project keeps a [list of improvements, weaknesses and risks](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_IMPROVEMENT_LEDGER.md).

## Engineering limits

- After a crash between running a program and saving its receipt, the outcome is recorded as UNKNOWN. Exactly-once execution is not claimed.
- Whoever can write the ledger file can replace it.
- The system-call filter blocks a list instead of allowing one.
- Full isolation needs Linux and bubblewrap.
- CAIN, MCPGate and ClawX are not connected to the loop.
- There is no license file, so reuse rights are not granted yet.

## Most important open problems

1. **An approver outside the runner**, with keys it cannot reach.
2. **An evaluator that can detect small gains**, since the current test misses many of them.
3. **Harder and richer tasks**, where more than one real improvement is available.
4. **Outside review and replication.**

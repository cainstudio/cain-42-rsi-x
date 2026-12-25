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

These are present in the Stage 20.26 code and still in [`stage20.27-verified-evidence-release`](https://github.com/cainstudio/cain-42-rsi-x/tree/a512de9e8556d61c51aed69497db6e0cc108615b), which demonstrates them:

1. The default `run_rsix.py run` stops with `bad:scope.commit` at the first invented program unless `RSIX_COMMIT` is set.
2. The search for better policies scores every invented program as a failure, because it passes no authorization.
3. The ledger accepts an authorization that nobody registered.
4. An environment variable turns the execution gate off.
5. `solve_task` runs a program without authorization.
6. The runner approves its own requests.
7. Adoption approval is off by default.
8. The task hash covers IDs, not contents.
9. A changed receipt can be stored as verified.
10. Receipts of parameter candidates fail the verifier.

Use `main` to rerun experiments. The first two defects do not affect it.

## Engineering limits

- Adoption is not tied to a checked receipt.
- There is no tested recovery for a crash between running a program and saving its receipt.
- The system-call filter blocks a list instead of allowing one.
- Full isolation needs Linux and bubblewrap.
- CAIN, MCPGate and ClawX are not connected to the loop.
- There is no license file, so reuse rights are not granted yet.

## Most important open problems

1. **An approver outside the runner**, with keys it cannot reach.
2. **One recoverable path** from approval through execution and checking to adoption.
3. **An evaluator that can detect small gains**, since the current test rejects many of them.
4. **Harder and richer tasks**, where more than one real improvement is available.
5. **Outside review and replication.**

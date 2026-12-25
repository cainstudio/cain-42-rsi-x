---
title: "What Is CAIN-42 RSI-X? Governed Recursive-Improvement Research"
heading: "What is CAIN-42 RSI-X?"
description: "CAIN-42 is the research program, RSI-X its runnable recursive-improvement system. What the names mean, what problem they address, and where the implementation stops."
permalink: "/what-is-rsi-x/"
---
# What is CAIN-42 RSI-X?

**RSI-X** is a runnable research system, written in Python with no third-party runtime packages. It repeats one cycle: propose a change, test it, keep it only if it passes, and start the next cycle from the result. "RSI" stands for recursive self-improvement; the X marks it as an experiment.

**CAIN-42** is the program around it. It has a 42-stage plan that goes from basic governance to independent verification. Most of that plan is still ahead: see the [stage history](stage-history.md).

## The problem

Software that rewrites parts of itself raises two separate questions, and it is easy to blur them.

1. **Does it really get better?** A system that picks the best of many noisy scores always *appears* to improve. Showing real gains takes fresh tasks, equal computing budgets, controls and rules fixed in advance.
2. **Who allowed the change?** If the same process proposes, approves, runs and grades a change, its records prove little.

RSI-X exists to work on both at a scale small enough to inspect in full.

## What actually changes in each cycle

RSI-X does not train or modify a language model. Two things can change:

- **The solver mechanism.** A rule for spending a limited number of noisy trials to find the best of 20 to 32 options. It is either a set of parameters or a short generated program.
- **The improver policy.** The settings that steer the search: how strongly each way of making candidates is favored, how many programs to invent, and how large a gain must be to count.

Changing the second in order to get better at the first is what "recursive" means here. [Recursive self-improvement](recursive-self-improvement.md) explains why that is not yet proof of anything.

## What it is not

- Not an AGI, and not a claim to be close to one.
- Not a product, a hosted service or a general agent framework.
- Not a security product. Its isolation reduces risk but is not a proven boundary.
- Not independently replicated science.

## Related names

| Name | Role | Connected to this loop? |
|---|---|---|
| CAIN Studio | Planned decision and approval service | No |
| MCPGate | Separate enforcement component for tool calls | No |
| ClawX | Separate desktop interface and approval layer | No |
| FIRME AI | The organization behind the project | Not a software part |

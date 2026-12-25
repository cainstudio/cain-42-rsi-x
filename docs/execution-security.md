---
title: "Isolated Execution of Generated Code | CAIN-42 RSI-X Security"
heading: "Execution security"
description: "The layers RSI-X puts around machine-generated programs, including a syntax allow-list, bubblewrap, seccomp and resource limits, and the limits of each layer."
permalink: "/execution-security/"
---
# Execution security

RSI-X runs programs that it wrote itself. They are small, but they are still untrusted code. Several layers stand between a generated program and the host. **None of them, alone or together, is a proven security boundary.**

| Layer | What it does | Limit |
|---|---|---|
| Syntax allow-list | Rejects imports, classes, exceptions, unknown attributes and oversized programs | A filter around Python, not a separate language |
| Separate process | Clean environment, isolated Python mode, JSON input and output only. It gets sizes and a seed, not the true answers | Shares the kernel with the host |
| bubblewrap | No network, read-only system files and repository, private `/tmp`, own process and user namespaces, unprivileged user | Linux only, and must be installed |
| seccomp | Blocks a list of dangerous system calls | Blocks a list; it does not allow only a list |
| Resource limits | CPU time, memory, file size, open files, process count, wall-clock timeout | Limits damage; does not prevent it |

Source: [`sandbox.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/invention_engine/sandbox.py) and [`evaluator.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/evaluation_engine/evaluator.py).

## If isolation is missing

By default, a generated program needs the strongest profile, `OS_ISOLATED_UNPRIVILEGED_SECCOMP`. If bubblewrap is not available, the program does not run and the receipt gives the reason. The environment cannot select a weaker profile.

One thing to know when reading results: a program that fails in the worker is marked as a failure, but its row still contains a fallback score. Look at the failure reason, not only at the number. If a program is refused, the run stops.

## What an attacker would try

- Escape from the worker through Python, bubblewrap or the kernel.
- Learn something about the hidden answers from inside the worker.
- Call a lower-level function directly.
- Use a system call that the block list misses.
- Edit the local databases, which belong to the same user as the runner.

The [threat model](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/SECURITY_THREAT_MODEL.md) goes further. No independent party has audited the security of the Stage 20 code.

## Report a weakness

If publishing the details could put users at risk, use GitHub's private reporting under the repository's Security tab if it is offered, or open an issue that asks for a private contact and leaves the details out. Otherwise [open an issue](https://github.com/cainstudio/cain-42-rsi-x/issues) with the commit, the input and what happened.

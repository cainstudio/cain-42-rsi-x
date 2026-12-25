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
| Trial run | Runs the program once on a tiny problem before accepting it | Runs in the *main* process, outside the container |
| Separate process | Clean environment, isolated Python mode, JSON input and output only | Shares the kernel with the host |
| bubblewrap | No network, read-only system files and repository, private `/tmp`, own process and user namespaces, unprivileged user | Linux only, and must be installed |
| seccomp | Blocks a list of dangerous system calls | Blocks a list; it does not allow only a list |
| Resource limits | CPU time, memory, file size, open files, process count, wall-clock timeout | Limits damage; does not prevent it |

Source: [`sandbox.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/improver/invention_engine/sandbox.py) and [`evaluator.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/improver/evaluation_engine/evaluator.py).

## If isolation is missing

By default, a generated program needs the strongest profile, `OS_ISOLATED_UNPRIVILEGED_SECCOMP`. If bubblewrap is not available, the program does not run and the receipt gives the reason. A weaker profile must be requested through the environment variable `RSIX_REQUIRED_ISOLATION`.

One thing to know when reading results: a refused program is recorded as a failure, but it still receives a baseline score. Look at the failure reason, not only at the number.

## What an attacker would try

- Escape from restricted Python during the trial run, because that happens before the container starts.
- Set the environment variables that relax isolation or authorization.
- Call a lower-level function directly.
- Use a system call that the block list misses.
- Edit the local databases, which belong to the same user as the runner.

The [threat model](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/SECURITY_THREAT_MODEL.md) goes further. No independent party has audited the security of the Stage 20 code.

## Report a weakness

If publishing the details could put users at risk, use GitHub's private reporting under the repository's Security tab if it is offered, or open an issue that asks for a private contact and leaves the details out. Otherwise [open an issue](https://github.com/cainstudio/cain-42-rsi-x/issues) with the commit, the input and what happened.

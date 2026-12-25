---
title: "Independent Review Guide | Test CAIN-42 RSI-X Yourself"
heading: "Independent review guide"
description: "A guide for engineers, security researchers and scientists who want to check CAIN-42 RSI-X, with starting points by available time, good targets and how to report."
permalink: "/independent-review/"
---
# Independent review guide

The project gains more from a well-documented failure than from agreement. You need no permission to review the public code, and negative reports are welcome.

## Choose a starting point

| Time | Do this |
|---|---|
| 10 minutes | Run [`quick_verify.sh`](reproducibility.md#1-check-the-published-release), then change one evidence file in your copy and run it again. It must fail |
| 1 hour | Read [`authorization.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/improver/governance/authorization.py) and look for an eleventh gap beyond the [ten already listed](limitations.md#defects-in-the-newest-branch) |
| Half a day | Attack the [sandbox](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/improver/invention_engine/sandbox.py) from inside a generated program |
| Several days | Write your own evaluator and test whether the G1 mechanism really beats the baseline |

The repository has a more detailed [technical guide](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/evidence/rsix/stage20/INDEPENDENT_REVIEW_GUIDE.md).

## Questions for scientists

- Is the comparison in Stage 13 fair, and was the experiment large enough to find a useful effect?
- Does the Stage 14 explanation hold: too few real gains left, and a test that cannot confirm small ones?
- Which task family would allow repeated improvement without being designed to produce it?
- What result would convince you, and what would rule the idea out?

## Questions for security researchers

- Can a generated program affect the main process during its trial run?
- Can two processes use one authorization, or can an edited database restore a used one?
- Can a false receipt pass every check?

Work only on your own copy and machine.

## How to report

[Open an issue](https://github.com/cainstudio/cain-42-rsi-x/issues) with the commit, your environment, the exact command, and the expected and actual result. For a weakness that could harm users, follow [these steps](execution-security.md#report-a-weakness).

Say whether you have any relationship with the project. The word "independent" is used here only for people who did not build, fund or direct the work being checked.

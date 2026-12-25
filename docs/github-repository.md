---
title: "RSI-X GitHub Repository | CAIN-42 Recursive Improvement Research"
heading: "RSI-X GitHub repository guide"
description: "How to clone the CAIN-42 RSI-X repository, which branch to use, where the source, tests and evidence are, and what is safe to run."
permalink: "/github-repository/"
---
# RSI-X GitHub repository guide

The source of truth is [github.com/cainstudio/cain-42-rsi-x](https://github.com/cainstudio/cain-42-rsi-x).

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x
cd cain-42-rsi-x
bash quick_verify.sh
```

`quick_verify.sh` needs Python 3.12 or newer and Git. It first asks GitHub whether your files match the published commit, and stops if they do not. It changes nothing.

## Which version to use

The repository has many branches, one for almost every experiment. Three matter to most readers:

| Version | Use it for |
|---|---|
| [`main`](https://github.com/cainstudio/cain-42-rsi-x/tree/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54) at `e49e58d` | Checking and rerunning the published experiments. This is the audited version |
| [`stage20.33-adaptive-improver`](https://github.com/cainstudio/cain-42-rsi-x/tree/e09e37a9b740ae3b022be6a1ceb12c51021e6aed) at `e09e37a` | The newest governed loop, with a separate witness and a recorded run. Not audited |
| [`stage20.31-durable-adoption-transaction`](https://github.com/cainstudio/cain-42-rsi-x/tree/f705ae6093588496b66907ed7602a4f9b06dc6b3) at `f705ae6` | The version that the code links on this site describe. Not audited |

Links to code on this site point to one of these commits, so they do not change under you.

## Where things are

| Folder | Contents |
|---|---|
| [`improver/candidate_generation`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/candidate_generation/generator.py) | Six ways to derive a new candidate from the current one |
| [`improver/invention_engine`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/invention_engine/invent.py) | Program templates, the syntax filter and the isolated worker |
| [`improver/evaluation_engine`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/evaluation_engine/evaluator.py) | Tasks, scoring, the execution gate and receipts |
| [`improver/adaptive_selection`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/adaptive_selection/selector.py) | Learns which kind of candidate tends to help |
| [`improver/improvement_engine`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/improvement_engine/engine.py) | The optional race engine and its paired adoption test |
| [`improver/self_modification`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/self_modification/self_modify.py) | Proposes changes to the search policy |
| [`improver/governance`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/governance/authorization.py) | The ledger for approvals, executions, receipts and adoptions |
| `generations/` | Frozen records of every generation: settings, candidates, scores, parentage |
| `experiments/`, `results/`, `reports/` | Raw data, statistics and write-ups |
| `verification/` | Offline verifier, tamper tests and receipt verifier |
| [`evidence/rsix`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/README.md) | Evidence center for the Stage 20 work |
| `tests/` | Receipts, sandbox, isolation, governance and authorization tests |

[`run_rsix.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/run_rsix.py) ties the loop together. Start with its `run_generation` function.

## Before you run the experiments

- **Do not use `--out .`** It overwrites the frozen evidence in your copy. Write to a new folder.
- **Use `main` to reproduce the published numbers.** The newest branch also completes a full run, but its results are new ones. It needs Linux, root, bubblewrap and libseccomp. See [Reproducibility](reproducibility.md#3-test-the-newest-code).

## License and contributions

The repository has no license file yet, so public visibility does not by itself grant the right to reuse the code. Reports of errors are welcome as [issues](https://github.com/cainstudio/cain-42-rsi-x/issues). A failed check, a wrong number or a way around a control is the most useful thing you can send; the [review guide](independent-review.md) lists good targets.

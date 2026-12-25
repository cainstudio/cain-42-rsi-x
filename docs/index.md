---
title: "CAIN-42 RSI-X | Governed Recursive Self-Improvement Research"
description: "CAIN-42 RSI-X is an experimental, governed AI research system. It proposes changes to its own search process, tests them, and publishes the code, evidence and failures."
permalink: "/"
---
# CAIN-42 RSI-X

**Governed AI Research and Experimental Recursive Self-Improvement System.**

CAIN-42 RSI-X is a research program with public source code. A small Python system searches for better ways to solve a family of test problems, and also tries to improve *how it searches*. Around that loop it builds the parts that a self-changing system would need: permission before execution, isolation, receipts for what ran, and checks that anyone can repeat.

The research question is whether an AI system that improves its own improvement process can do so repeatedly, measurably and under control. **So far the answer for this system is no: sustained recursive improvement has not been shown.** This site explains what was built, what was measured and what failed.

<figure><svg viewBox="0 0 740 200" role="img" aria-labelledby="d1t"><title id="d1t">The improvement loop: a parent mechanism and policy, propose, authorize, run isolated, score, confirm on separate tasks, adopt or reject, record, and back to the parent</title><defs><marker id="d1a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><rect class="ok" x="10" y="20" width="150" height="54" rx="8"/><text x="85.0" y="43" text-anchor="middle">Parent</text><text class="s" x="85.0" y="61" text-anchor="middle">mechanism + policy</text><rect class="ok" x="200" y="20" width="150" height="54" rx="8"/><text x="275.0" y="43" text-anchor="middle">Propose</text><text class="s" x="275.0" y="61" text-anchor="middle">change or invent</text><rect class="part" x="390" y="20" width="150" height="54" rx="8"/><text x="465.0" y="43" text-anchor="middle">Authorize</text><text class="s" x="465.0" y="61" text-anchor="middle">one-time approval</text><rect class="ok" x="580" y="20" width="150" height="54" rx="8"/><text x="655.0" y="43" text-anchor="middle">Run isolated</text><text class="s" x="655.0" y="61" text-anchor="middle">separate process</text><rect class="ok" x="580" y="130" width="150" height="54" rx="8"/><text x="655.0" y="153" text-anchor="middle">Score</text><text class="s" x="655.0" y="171" text-anchor="middle">development tasks</text><rect class="ok" x="390" y="130" width="150" height="54" rx="8"/><text x="465.0" y="153" text-anchor="middle">Confirm</text><text class="s" x="465.0" y="171" text-anchor="middle">separate tasks</text><rect class="part" x="200" y="130" width="150" height="54" rx="8"/><text x="275.0" y="153" text-anchor="middle">Adopt or reject</text><text class="s" x="275.0" y="171" text-anchor="middle">needs own approval</text><rect class="ok" x="10" y="130" width="150" height="54" rx="8"/><text x="85.0" y="153" text-anchor="middle">Record</text><text class="s" x="85.0" y="171" text-anchor="middle">files and hashes</text><path marker-end="url(#d1a)" d="M160 47H197"/><path marker-end="url(#d1a)" d="M350 47H387"/><path marker-end="url(#d1a)" d="M540 47H577"/><path marker-end="url(#d1a)" d="M655 74V127"/><path marker-end="url(#d1a)" d="M580 157H543"/><path marker-end="url(#d1a)" d="M390 157H353"/><path marker-end="url(#d1a)" d="M200 157H163"/><path marker-end="url(#d1a)" d="M85 130V77"/></svg><figcaption>The loop in the published code. Solid green: implemented. Solid amber: partial. Dashed gray: not connected. Amber here means that the approvals exist and are required, but in development the program approves itself.</figcaption></figure>

## New on 25 December 2026: the improver improves its own search

The loop now also works on the improver: better search methods are proposed, approved, examined on 180 new tasks, adopted and passed on. First exploratory results: with equal compute, learned improvers beat the original on kinds of task they had never seen, by +0.0146 [+0.0104, +0.0187], in 5 of 5 separate lineages. The original with double the compute still scores higher, and learned improvers were not clearly better than blind search at finding new improvers. This does not establish recursive self-improvement. [Results and limits](https://github.com/cainstudio/cain-42-rsi-x/blob/0450e0e38e69eb717ae088bddd4885449f93ca81/evidence/rsix/stage20/stage20.33-meta-learning/README.md)

## New on 25 December 2026: the loop is closed

A complete governed run is public: five generations, 16 signed approvals, 3 better solvers adopted and 2 candidates refused. Each generation started from what the one before had adopted. The approver and the witness that keeps the history ran on the same machine, and nobody outside CAIN has checked this version. The improver itself was not shown to get better. [Report](https://github.com/cainstudio/cain-42-rsi-x/blob/e09e37a9b740ae3b022be6a1ceb12c51021e6aed/evidence/rsix/stage20/stage20.33-adaptive-improver/STAGE20_33_FINAL_REPORT.md) and [how to check it](https://github.com/cainstudio/cain-42-rsi-x/blob/e09e37a9b740ae3b022be6a1ceb12c51021e6aed/evidence/rsix/stage20/stage20.33-adaptive-improver/REPRODUCIBILITY.md).

## Where to go

| You want to | Read |
|---|---|
| Know what this is | [What is CAIN-42 RSI-X?](what-is-rsi-x.md) |
| Browse or run the code | [GitHub repository guide](github-repository.md) |
| Understand the design | [Architecture](architecture.md) |
| See the numbers, including the negative ones | [Experiments and results](experiments.md) |
| Check the evidence yourself | [Reproducibility](reproducibility.md) and the [public evidence center](evidence.md) |
| Attack it | [Independent review guide](independent-review.md) |

## What is implemented, and what is not

| Part | State | Where |
|---|---|---|
| Candidate generation, evaluation, selection | Implemented on synthetic tasks | [Candidates and evaluation](candidates-and-evaluation.md) |
| Search for a better search policy | Implemented; no evidence that later policies are better | [Experiments](experiments.md#did-the-improver-itself-improve) |
| Isolated execution of generated programs | Implemented, not a proven security boundary | [Execution security](execution-security.md) |
| Permission before execution and adoption | Required on the normal run path. In development the program approves itself | [Governance](governed-ai-self-improvement.md) |
| Receipts and offline checks | Implemented | [Receipts and verification](receipts-and-verification.md) |
| CAIN, MCPGate and ClawX enforcing this loop | Not integrated | [Architecture](architecture.md#intended-governance-chain) |
| Repeated or second-order improvement | Not established | [Experiments](experiments.md) |

## External checks so far

On December 24, 2026, Grokbot, an external AI auditor working at the project's request, certified the main release for reproducibility and for evidence integrity, for the seventh audit in a row. The security of the project's public libraries and the overall release are **not certified**. The audit covers `main` at commit [`e49e58d`](https://github.com/cainstudio/cain-42-rsi-x/tree/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54), not the newer Stage 20 branches. Rerunning published code is not scientific replication; there have been none.

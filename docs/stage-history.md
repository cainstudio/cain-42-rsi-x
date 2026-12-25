---
title: "CAIN-42 Stage History | From G0 to Stage 20"
heading: "Stage history"
description: "What each CAIN-42 RSI-X stage set out to do and how it ended, from the first campaigns to the Stage 20 receipts and authorization ledger, including failed stages."
permalink: "/stage-history/"
---
# Stage history

CAIN-42 plans 42 stages, from basic governance to independent verification. A stage number shows the order of the work, not a level of capability. Failed and partial stages stay in the record.

| Stage | Work | Outcome |
|---|---|---|
| G0–G10 | Original improvement campaigns | One large early gain, then a plateau |
| 1 | Threat model and governance requirements | Published |
| 2–9 | Authorization for files, generations and budgets | Partial |
| 10–10.12 | Accounting, contention and crash tests | Partial; the 10.12 restart test failed |
| 10.13 | Crash and restart repair | Passed within its scope: one machine, one user |
| 10.14 | Broker under a separate unprivileged user | Published on its own branch |
| 11–12 | First preregistered experiments | Mixed |
| 13 | Decisive test of second-order improvement | Not established: 3 of 9 criteria |
| 14 | Why improvement collapses | Diagnostic complete |
| 15 | Proposal for a stronger experiment | Waiting for outside scientific reviewers |
| 20.24 | Governance checkpoint | **PRESERVED HISTORICAL CHECKPOINT — NOT INTEGRATED** |
| [20.25](https://github.com/cainstudio/cain-42-rsi-x/commit/7cc90e49c95291f5cc4c564ccf2f785e3c3f3795) | Execution receipts and their verifier | Implemented and tested |
| [20.26](https://github.com/cainstudio/cain-42-rsi-x/commit/304c6e0bbe0bea6692cedfe88f7a54e5c2112a97) | Local authorization ledger | Implemented; ten gaps documented |
| [20.27](https://github.com/cainstudio/cain-42-rsi-x/commit/a512de9e8556d61c51aed69497db6e0cc108615b) | Evidence center, corrections and gap demonstrations | Published; CI passed |
| [20.28](https://github.com/cainstudio/cain-42-rsi-x/commit/63d315d6b147560d8fdb63be6c07845e7355793c) | Comparison with the 20.24 checkpoint, concurrency test | Published; part of 20.31 |
| [20.30](https://github.com/cainstudio/cain-42-rsi-x/commit/037232c090bf2be98be9b014568f098fc274aebb) | First attempt to tie authorization, receipt and adoption together | Partial: a normal run stopped at its first adoption |
| [20.31](https://github.com/cainstudio/cain-42-rsi-x/commit/f705ae6093588496b66907ed7602a4f9b06dc6b3) | One transaction from checked receipt to adoption, crash recovery, engine comparison | Published; CI passed. Runs approve themselves. The new engine is not shown to end better |
| [20.32](https://github.com/cainstudio/cain-42-rsi-x/commit/4d946848b0da71e9af4cc51260171397b06ca1cc) | Exam drawn after the candidate is fixed | Published; CI passed. Repeated improvement was not shown |
| [20.33](https://github.com/cainstudio/cain-42-rsi-x/commit/e09e37a9b740ae3b022be6a1ceb12c51021e6aed) | Separate witness, adaptive engine, 32 attack cases, one complete signed run | Published; CI passed. A better improver was not shown |

Stages not listed are described on their own branches or in the [timeline](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/TIMELINE.md) and [README](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/README.md) on `main`.

## Why there are so many branches

Published evidence is not rewritten. A new experiment gets a new branch, and corrections are added next to the original. The audited `main` branch stays at `e49e58d` while Stage 20 continues elsewhere.

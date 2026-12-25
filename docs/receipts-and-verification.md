---
title: "Execution Receipts and Tamper-Evident Verification | CAIN-42 RSI-X"
heading: "Receipts and verification"
description: "What an RSI-X execution receipt records, how its hashes are checked, which changes the verifier detects, and which questions a receipt cannot answer."
permalink: "/receipts-and-verification/"
---
# Receipts and verification

After scoring a candidate, RSI-X can write a receipt: a JSON record of what ran, on what, under which restrictions and with what result.

## What a receipt records

| Section | Contents |
|---|---|
| Candidate | ID, kind, SHA-256 of the mechanism and of its code |
| Task | Task list, seed and their hash |
| Policy | Hash of the search policy |
| Isolation | Profile required, profile used, and the controls behind it |
| Execution | Authorization used and process details |
| Result | Scores or the reason for rejection, with their hash |

The whole record is written in one fixed form and hashed. [`receipt_verifier.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/verification/receipt_verifier.py) recomputes every hash and compares the isolation that was required with what was used.

## What it detects

[Tests](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/tests/receipts) confirm that the verifier rejects a changed result, a swapped candidate, a false isolation claim, a missing signature field and a program without a code hash. The verifier also recomputes the task and policy hashes. A replay ledger refuses the same receipt twice.

## What it cannot tell you

- **That the receipt is true.** The program that ran the candidate also wrote the receipt. Someone who controls that program can write a consistent false one.
- **Who made it.** Receipts are unsigned by default. The optional local signature uses a shared secret, which does not identify anyone.
- **That a result may be adopted.** Running, checking and adopting are separate decisions. Since Stage 20.31 an adoption needs verified receipts *and* its own approval.

Receipts of parameter and policy changes are the program's own statements. Only generated programs have a record from the isolated worker.

## Checking a whole run

[`ledger_verifier.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/verification/ledger_verifier.py) reads the exported history of a run and checks that every adoption follows from approvals and receipts. It cannot see that a whole file was replaced unless you give it the last hash from another source, and it does not judge whether the scores mean anything.

## A stronger check: run it again

Hashes only show that files match each other. For the published G0 to G10 campaigns, `verification/reexecute.py` on `main` deletes the outputs from a working copy, runs both campaigns again and compares every file byte for byte. A forged record would have to come out of the published code. See [Reproducibility](reproducibility.md).

---
title: "Governed AI Self-Improvement: Authorization, Execution and Verification"
heading: "Governance and authorization"
description: "How CAIN-42 RSI-X binds permission to one candidate, one task set and one use, how an adoption is stored in one transaction, and the routes that stay open."
permalink: "/governed-ai-self-improvement/"
---
# Governance and authorization

The governing rule of RSI-X is short:

> **No authorization → no execution → no unauthorized adoption.**

Since Stage 20.31 the normal run follows this rule: every generated program needs an approval before it runs, and every change needs another one before it replaces its parent. **In development, the program gives itself these approvals.** The rule is enforced; an independent decision is not yet part of it.

## The lifecycle

<figure><svg viewBox="0 0 740 95" role="img" aria-labelledby="d1t"><title id="d1t">Lifecycle: candidate, authorization, execution, receipt, verification, adoption</title><defs><marker id="d1a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><rect class="ok" x="6" y="20" width="108" height="54" rx="8"/><text x="60.0" y="43" text-anchor="middle">Candidate</text><text class="s" x="60.0" y="61" text-anchor="middle">code is hashed</text><rect class="part" x="129" y="20" width="108" height="54" rx="8"/><text x="183.0" y="43" text-anchor="middle">Authorization</text><text class="s" x="183.0" y="61" text-anchor="middle">self-approved</text><rect class="ok" x="252" y="20" width="108" height="54" rx="8"/><text x="306.0" y="43" text-anchor="middle">Execution</text><text class="s" x="306.0" y="61" text-anchor="middle">isolated process</text><rect class="ok" x="375" y="20" width="108" height="54" rx="8"/><text x="429.0" y="43" text-anchor="middle">Receipt</text><text class="s" x="429.0" y="61" text-anchor="middle">hashed record</text><rect class="ok" x="498" y="20" width="108" height="54" rx="8"/><text x="552.0" y="43" text-anchor="middle">Verification</text><text class="s" x="552.0" y="61" text-anchor="middle">own process</text><rect class="ok" x="621" y="20" width="108" height="54" rx="8"/><text x="675.0" y="43" text-anchor="middle">Adoption</text><text class="s" x="675.0" y="61" text-anchor="middle">tied to receipts</text><path marker-end="url(#d1a)" d="M114 47H127"/><path marker-end="url(#d1a)" d="M237 47H250"/><path marker-end="url(#d1a)" d="M360 47H373"/><path marker-end="url(#d1a)" d="M483 47H496"/><path marker-end="url(#d1a)" d="M606 47H619"/></svg><figcaption>The steps from candidate to adoption. Solid green: implemented. Solid amber: partial. Dashed gray: not connected.</figcaption></figure>

Being allowed to *run* a candidate is not permission to *adopt* it. These are two approvals, and one is refused in place of the other.

## What an authorization contains

[`authorization.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/improver/governance/authorization.py) creates a record that covers:

- the action: execute or adopt;
- the candidate's ID and the SHA-256 of its code;
- hashes of the tasks, including their contents, and of the policy;
- the ledger it was made for;
- repository, commit, generation and parent generation;
- a unique ID, a one-time number, an issue time and an expiry time.

A hash over the whole record exposes later edits. It is not a signature. In production mode the approval must also carry an Ed25519 signature from a fixed key, which is checked when the approval is registered and again when it is used.

## What the ledger enforces

One SQLite database holds approvals, executions, receipts, adoptions and the history. The project's tests cover these cases:

| Attempt | Result |
|---|---|
| Score a program without an authorization | Refused |
| Use one for another candidate or task list | Refused |
| Use one twice | Second use refused |
| Use an expired or revoked one | Refused |
| Use one again after a restart | Refused |
| Use an execution approval for adoption | Refused |
| Use one in a second ledger | Refused |
| Use one that nobody registered | Refused |
| Adopt without a verified receipt, or with one of another candidate | Refused |

[Tests](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/tests/governance) · [Specification](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_TRANSACTION_SPEC.md)

## How an adoption is stored

1. **Propose.** The proposal names the candidate, the parent, the tasks, the policy, the acceptance rule and both receipts.
2. **Approve.** The approval is for the hash of that exact proposal.
3. **Commit.** One database transaction checks the approval, that the parent is still current, and that both receipts are verified, unused and show the required gain. Then it uses up the approval and the receipts, replaces the configuration and extends the history. Either all of this happens or none of it.

If two processes try to replace the same parent, the first one wins and the other is rejected as out of date.

## After a crash

`run_rsix.py recover` reads what is stored. It never repeats a program and never adopts anything.

| Found | Result |
|---|---|
| Program started, no receipt, process gone | Marked UNKNOWN; its approval stays used |
| Receipt stored but not checked | Can be checked |
| Adoption waiting, parent unchanged | Can still be committed with its approval |
| Adoption waiting, parent replaced | Rejected |
| Adoption committed | Nothing to do |

The tests kill processes at 14 points and let several compete in 8 cases. [All results](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_PROCESS_AND_CRASH_MATRIX.md).

**This is not exactly-once execution.** A program may have run just before a crash. The ledger then says UNKNOWN instead of guessing.

## What stays open

- **The proposer chooses the confirmation tasks.** In our own tests on this version, a candidate that is worse than its parent was adopted in two ways: by leaving out the task families it fails on, and by storing the answers to tasks that can be known in advance. The offline check accepted both. The normal run does neither, but the ledger does not prevent it. The planned fix is to draw the tasks only after the candidate is fixed.
- **Nobody independent approves.** Published runs approve themselves. Production mode needs an outside signature, but no complete run with an outside approver has been done.
- **Whoever can write the ledger file can replace it,** also with an older copy, in which a used approval works again. We tested this. Only the history's last hash, kept elsewhere, shows it.
- **Code in the same Python process** can call the sandbox launcher directly. The program still runs in the sandbox, and the ledger refuses its result.
- **The frozen first campaign** runs its own known programs without approval, so that its published results can be repeated.
- **CAIN, MCPGate and ClawX** are not connected.

[Every route and its state](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_ENTRYPOINT_INVENTORY.md). A second working session of the same project attacked this design, and the defects it found were fixed. That is an internal review, not an independent audit.

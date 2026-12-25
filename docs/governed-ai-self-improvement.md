---
title: "Governed AI Self-Improvement: Authorization, Execution and Verification"
heading: "Governance and authorization"
description: "How CAIN-42 RSI-X binds permission to one candidate, one task set and one use, what its local ledger enforces, and the documented ways around it."
permalink: "/governed-ai-self-improvement/"
---
# Governance and authorization

The governing rule of RSI-X is short:

> **No authorization → no execution → no unauthorized adoption.**

This is the principle the project is building toward. In the published Stage 20.26 code it holds on **one path**: when a generated program is scored through `evaluate_mechanism`. The gaps are listed below.

## The lifecycle

<figure><svg viewBox="0 0 740 95" role="img" aria-labelledby="d1t"><title id="d1t">Lifecycle: candidate, authorization, execution, receipt, verification, adoption</title><defs><marker id="d1a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z"/></marker></defs><rect class="ok" x="6" y="20" width="108" height="54" rx="8"/><text x="60.0" y="43" text-anchor="middle">Candidate</text><text class="s" x="60.0" y="61" text-anchor="middle">code is hashed</text><rect class="part" x="129" y="20" width="108" height="54" rx="8"/><text x="183.0" y="43" text-anchor="middle">Authorization</text><text class="s" x="183.0" y="61" text-anchor="middle">one path, local</text><rect class="ok" x="252" y="20" width="108" height="54" rx="8"/><text x="306.0" y="43" text-anchor="middle">Execution</text><text class="s" x="306.0" y="61" text-anchor="middle">isolated process</text><rect class="ok" x="375" y="20" width="108" height="54" rx="8"/><text x="429.0" y="43" text-anchor="middle">Receipt</text><text class="s" x="429.0" y="61" text-anchor="middle">hashed record</text><rect class="part" x="498" y="20" width="108" height="54" rx="8"/><text x="552.0" y="43" text-anchor="middle">Verification</text><text class="s" x="552.0" y="61" text-anchor="middle">separate command</text><rect class="part" x="621" y="20" width="108" height="54" rx="8"/><text x="675.0" y="43" text-anchor="middle">Adoption</text><text class="s" x="675.0" y="61" text-anchor="middle">not tied to receipt</text><path marker-end="url(#d1a)" d="M114 47H127"/><path marker-end="url(#d1a)" d="M237 47H250"/><path marker-end="url(#d1a)" d="M360 47H373"/><path marker-end="url(#d1a)" d="M483 47H496"/><path marker-end="url(#d1a)" d="M606 47H619"/></svg><figcaption>The steps from candidate to adoption. Solid green: implemented. Solid amber: partial. Dashed gray: not connected.</figcaption></figure>

Being allowed to *run* a candidate is not permission to *adopt* it. The code has two separate actions for this reason, and an execution approval is refused for adoption.

## What an authorization contains

[`authorization.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/improver/governance/authorization.py) creates a record that covers:

- the action: execute or adopt;
- the candidate's ID and the SHA-256 of its code;
- hashes of the task list and the policy;
- repository, commit, generation and parent generation;
- a unique ID, a one-time number, an issue time and an expiry time.

A hash over the whole record exposes later edits. It is not a signature: anyone who can run the code can create a record with a valid hash.

## What the ledger enforces

A SQLite database records each authorization and its state. The project's tests cover these cases:

| Attempt | Result |
|---|---|
| Score a program without an authorization | Refused |
| Use one for another candidate or task list | Refused |
| Use one twice | Second use refused |
| Use an expired or revoked one | Refused |
| Use one again after a restart | Refused |
| Use an execution approval for adoption | Refused |

[Tests](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/tests/authorization/test_authorization.py) · [Stage 20.26 evidence](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/evidence/rsix/stage20/stage20.26-authorization-ledger/README.md)

## Known ways around it

The repository includes a [script that demonstrates each gap](https://github.com/cainstudio/cain-42-rsi-x/blob/a512de9e8556d61c51aed69497db6e0cc108615b/evidence/rsix/stage20/stage20.26-authorization-ledger/known_defect_probes.py).

- The runner issues the approvals that it then uses. Nobody independent decides.
- `consume` accepts a well-formed authorization that no issuer registered.
- Setting `RSIX_ENFORCE_AUTHORIZATION=0` turns the gate off.
- Calling `solve_task` directly runs a program without asking.
- The task hash covers task IDs, not their contents.
- Adoption approval exists but is off by default.

The ledger therefore protects against mistakes and accidental reuse. It does not stop someone who controls the process.

## What single use does not mean

Using an authorization at most once is not the same as running a program *exactly* once. If the process dies after the authorization is used, the ledger cannot say whether the program ran. The published code has no recovery step for that case.

## What real separation needs

An approver outside the process, with keys the runner cannot read; adoption tied to a checked receipt; and no route to execution that skips the gate. Earlier stages built parts of this on other branches, including Ed25519-signed approvals and a broker running under a different user. They are not merged into the newest code. Closing the gap between receipt and adoption is the goal of Stage 20.30, which is in progress and not published.

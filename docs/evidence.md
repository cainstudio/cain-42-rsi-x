---
title: "CAIN-42 RSI-X Public Evidence Center"
heading: "Public evidence center"
description: "Every main CAIN-42 RSI-X claim with its evidence, who checked it and what it does not show. Includes the external audit result and the preserved Stage 20.24 checkpoint."
permalink: "/evidence/"
---
# Public evidence center

This page connects claims to files you can open. The [evidence index in the repository](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/README.md) goes down to individual files, hashes and commits.

## Levels of evidence

The words below are kept apart throughout the project.

| Level | Meaning |
|---|---|
| Implemented | The code exists |
| Tested | Relevant tests passed |
| Clean-checkout verified | The checks also passed in a fresh copy |
| CI confirmed | GitHub ran the checks on that exact commit |
| Externally audited | Someone outside the project examined it |
| Scientifically replicated | An independent team repeated the finding |

## Claims and evidence

| Claim | Highest level reached | Evidence |
|---|---|---|
| The published campaign files are intact and reproducible at `e49e58d` | Externally audited | [Audit record](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW/blob/9ba5bc71464530a14017d57a4903e2400ed245bc/AUDIT_SCAN_11.md) |
| Receipts expose changed content | CI confirmed | [Stage 20.25](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/stage20.25-receipt-provenance/README.md) |
| Approvals are single use within one ledger | CI confirmed | [Specification](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_TRANSACTION_SPEC.md) |
| An adoption is stored completely or not at all, also after a kill | CI confirmed for the tested points | [Crash tests](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_PROCESS_AND_CRASH_MATRIX.md) |
| A complete governed run reaches its end | CI confirmed, self-approved | [Report](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_FINAL_REPORT.md) |
| Every execution route is enforced | **Partly** | [Routes](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/STAGE20_31_ENTRYPOINT_INVENTORY.md) |
| The race engine ends better than the old one | **Not shown** | [Comparison](experiments.md#why-the-loop-levels-off) |
| Improvements continue over generations | **Not established** | [Experiments](experiments.md) |
| Second-order improvement | **Not supported** | [Correction](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/experiments/second_order_correction_2026-12-23/README.md) |
| Independent scientific replication | **None** | |

## External audit

Grokbot, an external AI auditor working at the project's request, examined the main release and the project's libraries. On December 24, 2026 it reported:

- **Certified:** reproducibility, and evidence and release integrity, for the seventh audit in a row.
- **Not certified:** the security of the libraries, and the overall release. The audit confirmed that all 125 cases found earlier in the project's prompt firewall are now blocked, and found 27 new ones in version 0.5.6.

The project's [published record of the audit](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW/blob/9ba5bc71464530a14017d57a4903e2400ed245bc/AUDIT_SCAN_11.md) lists the audited commits. CAIN has not yet checked the auditor's signature files itself. The Stage 20 branches were not part of the audit.

## Stage 20.24 checkpoint

**PRESERVED HISTORICAL CHECKPOINT — NOT INTEGRATED.** An earlier line of governance work was saved unchanged as a Git bundle so that it could be compared and not lost. It is not part of the current code. [Contents, hashes and checks](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/stage20.24-checkpoint/README.md).

## Corrections

Errors in earlier records are listed, not hidden: see the [errata](https://github.com/cainstudio/cain-42-rsi-x/blob/f705ae6093588496b66907ed7602a4f9b06dc6b3/evidence/rsix/stage20/ERRATA.md). They include citations of commits that do not exist and hashes that did not match.

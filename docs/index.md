---
title: "CAIN-42 RSI-X | Governed Recursive-Improvement Research"
description: "CAIN-42 RSI-X is an experimental, governed AI recursive-improvement research system focused on candidate discovery, evaluation, controlled execution, authorization, evidence integrity, and reproducible verification."
---

# CAIN-42 RSI-X

**Building the Governance Infrastructure for Recursive Self-Improvement.**

CAIN-42 RSI-X is an experimental, governed AI recursive-improvement research system focused on candidate discovery, evaluation, controlled execution, authorization, evidence integrity, and reproducible verification.

> AGI: **NOT ESTABLISHED**. Scientific RSI: **NOT ESTABLISHED**. Level E: **NOT ESTABLISHED**. Independent external scientific replications: **0**.

## What is RSI-X?
RSI-X is a research/engineering codebase for a bounded recursive-improvement loop: propose candidate mechanism changes, evaluate them on deterministic synthetic task suites, apply governance/adoption rules, and emit hash-bound evidence artifacts that can be verified offline.

It is **not** a claim of AGI, open-ended autonomous scientific RSI, or production CAIN/MCPGate/ClawX integration.

## What is implemented (evidence-backed)
- Candidate generation + invention + evaluation loop for synthetic bandit-style tasks (`run_rsix.py`, `improver/`).
- Sandboxed program-candidate execution path: AST validation, restricted builtins, subprocess worker, resource limits, bwrap namespace isolation, seccomp deny-list (defense-in-depth), fail-closed isolation gate.
- Hash-bound execution receipts (v1) with provenance fields and standalone receipt verifier.
- Local durable authorization object + SQLite single-use ledger (nonce/ID uniqueness, expiry/revocation, atomic consume, restart persistence) and fail-closed `NO AUTHORIZATION -> NO EXECUTION` gate for program-candidate execution path.
- Receipt replay/duplicate ledger (local) and process-level concurrent consume test.
- Receipt-bound local adoption with a separate approval, atomic SQLite commitment, and process-kill recovery tests.
- Offline verifier, tamper tests, claim registry, SHA256 manifests, CI workflows.

## What is not established
- No CAIN governance service integration, no MCPGate enforcement, no ClawX evidence-preservation integration.
- No independent approver identity / external trust anchor (local-dev HMAC/local issuer only).
- No strict seccomp allow-list; no host/kernel attestation; bwrap is not a formal host-proof boundary.
- No atomicity across external worker execution and the adoption database; no full production recovery guarantee.
- No independent security audit. No scientific replication.

## Read next
- [Architecture](architecture.md)
- [Governance & Authorization](governance-and-authorization.md)
- [Receipt-bound adoption and recovery](adoption-transaction.md)
- [Evidence & Reproducibility](evidence-and-reproducibility.md)
- [Limitations](limitations.md)
- [FAQ](faq.md)

## Canonical source
- GitHub: https://github.com/cainstudio/cain-42-rsi-x
- Evidence index: ../evidence/rsix/stage20/README.md
- Reproduction: ../reproduction/VERIFY_INCREMENT.md

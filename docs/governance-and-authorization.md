---
title: "Governance and Authorization | CAIN-42 RSI-X"
description: "How RSI-X enforces local authorization before program execution and records adoption/execution evidence."
---

# Governance and Authorization

## What exists (implemented, local)
- **Authorization object** (`improver/governance/authorization.py`): hash-bound scope (action, candidate id/code hash, task spec hash, policy hash, repo, commit, generation/parent), nonce, unique ID, expiry, revocation, status.
- **Durable SQLite ledger**: unique auth IDs/nonces, atomic single-use consumption, restart persistence.
- **Execution gate**: `evaluate_mechanism` fails closed for program candidates when authorization is missing/invalid/expired/revoked/reused/mismatched.
- **Adoption transaction**: program adoption requires a verified holdout receipt and a separate registered approval. [State machine and recovery](adoption-transaction.md).
- **Receipt replay ledger**: duplicate receipt-hash detection.

## What this is NOT
- Not a CAIN governance service.
- Not MCPGate enforcement.
- Not an independent human approval system.
- Not an external trust anchor.
- Local-dev HMAC/auto-issued local authorizations are explicit local-development controls only.

## Tests
See `tests/authorization/` and `tests/receipts/` (including process-level concurrent consume test).

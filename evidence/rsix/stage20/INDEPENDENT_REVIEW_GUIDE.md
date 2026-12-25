# Independent Review Guide (Stage 20)

## What changed / where
- Stage 20.25 (a7b7138, 10ec920, 7cc90e4): receipt provenance + verifier + tests/docs. See `PUBLIC_EVIDENCE_RELEASE.md`.
- Stage 20.26 (304c6e0): local durable authorization ledger + fail-closed program execution gate + adoption hook + receipt replay ledger + tests. See `PUBLIC_EVIDENCE_RELEASE.md`.
- Stage 20.24 checkpoint (d021ae5): **preserved only, not integrated**. See `stage20.24-checkpoint/`.

## How to verify
1. Clone and checkout the exact commit/branch.
2. Run pytest/offline verifier/tamper tests/registry validator (commands in `STAGE20_27_PUBLICATION_REPORT.md`).
3. Verify checkpoint bundle: `git bundle verify evidence/rsix/stage20/stage20.24-checkpoint/rsix-stage20-24-governance.bundle` and compare SHA256.
4. Inspect `evidence_manifest.json` hashes against files.
5. Confirm CI run IDs/URLs match the exact commit.

## What can be challenged
- Does `evaluate_mechanism` actually fail closed without valid auth for program candidates? (see `tests/authorization/test_authorization.py`, `tests/isolation/test_isolation_gate.py`)
- Can an auth be reused/replayed/substituted? (ledger tests)
- Are receipts hash-bound and tamper-detected? (receipt tests + `verification/receipt_verifier.py`)
- Is the checkpoint integrated? (No — check git ancestry; only bundle/patch published.)

## What is local-only / not established
- Local-dev issuer/SQLite ledger is not independent approval, not CAIN governance, not MCPGate, not external trust anchor.
- No receipt-to-adoption atomic binding; no process-level concurrency/crash recovery proof; no strict seccomp allow-list; no host attestation.
- No independent audit; no scientific replication. AGI/Scientific RSI/Level E NOT ESTABLISHED.

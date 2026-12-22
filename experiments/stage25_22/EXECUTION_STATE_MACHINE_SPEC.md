# Execution State Machine Spec (minimal, Stage 25.22)

## States
- CREATED
- AUTHORIZED (receipt issued, ledger ISSUED)
- CONSUMED (receipt atomically consumed)
- STARTED (execution process launched)
- RUNNING
- COMPLETED (operation finished, outputs produced)
- EVIDENCE_COMMITTED (evidence/ledger finalized)
- FAILED (execution failed with known error)
- INTERRUPTED (process terminated/crash/timeout)
- PARTIALLY_COMMITTED (some protected effects observed)
- RECOVERY_REQUIRED
- RECONCILED / ABORTED

## Forbidden transitions
- CONSUMED -> ISSUED (no resurrection)
- COMPLETED without CONSUMED
- Any execution without AUTHORIZED+valid receipt
- Automatic retry after CONSUMED without new authorization
- Silent overwrite of PARTIALLY_COMMITTED state

## Current implementation gap
Gateway/ledger enforce ISSUED/CONSUMED atomically. They do NOT yet record STARTED/RUNNING/COMPLETED/FAILED/INTERRUPTED as durable execution states. Crash between CONSUMED and COMPLETED is therefore ambiguous without external evidence (observed in campaign4c).

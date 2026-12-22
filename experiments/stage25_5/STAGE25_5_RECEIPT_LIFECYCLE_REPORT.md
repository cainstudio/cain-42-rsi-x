# Stage25_5 Receipt Lifecycle / Crash-Race Report (Partial)

## What was tested
- Cross-process consume vs revoke race (5 consumer subprocesses + parent revoke): 0 consumes succeeded, revoke succeeded, final status REVOKED.
- Expired-before-consume: blocked (`receipt_expired`), ledger status remained ISSUED.

## Not tested
- Precise crash injection at each lifecycle transition (SIGKILL at exact point before/after durable consume but before execution, during execution, during evidence recording).
- DB unavailable/corruption recovery.
- Expiry-during-authorization synchronized race.
- Linearizability proof beyond observed SQLite transaction behavior.

## Invariants observed (scoped)
- No successful consumption in revoke race; no state flip to CONSUMED.
- Expired receipt did not consume.

Status: PARTIAL.

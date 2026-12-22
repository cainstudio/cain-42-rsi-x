# Stage25_4 Receipt Atomicity Report

Status: PASS (scoped, same-host cross-process, SQLite WAL)

## Cross-process contention (real subprocesses)
Using canonical gateway+ledger (SQLite BEGIN IMMEDIATE/WAL) on same host filesystem:
- 2 processes: 1 success, 1 `receipt_not_issuable`, ledger CONSUMED.
- 5 processes: 1 success, 4 blocked, ledger CONSUMED.
- 10 processes: 1 success, 9 blocked, ledger CONSUMED.

Invariant observed: `SUCCESSFUL_CONSUMPTIONS <= 1` for single-use receipt.

## Not tested
- Crash during consumption/execution recovery, revocation-vs-consume race, expiry during wait, distributed/network filesystem locking.
- Cross-machine atomicity.

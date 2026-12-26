# Receipt replay: remediation

**Implemented and attacked locally. Not independently reviewed.**

## What changed

- **One receipt, one execution, one ledger.** The signed receipt names an `execution_id` and a `ledger_id`. A different execution or a different ledger is refused.
- **No mode without a ledger.** The gateway also refuses a ledger that has no outside checkpoint.
- **Missing state is an error.** Opening a ledger never creates one. A new ledger has a new random identity, so old receipts do not work with it.
- **Use is atomic.** One lock covers all processes. The log entry is written first, then the checkpoint, then the database. The database step also opens the execution record. An interruption leaves the receipt looking used or inconsistent, never unused.
- **Disagreement is refused.** If log and database differ, the receipt is `INCONSISTENT` and cannot be used.
- **Checking is not permission.** `consume=False` returns `authorized: false`.
- **The revocation list must exist.** Deleting it used to un-revoke receipts.

## After a crash

`governance/recovery.py` answers `UNUSED`, `COMPLETED`, `FAILED`, `REVOKED` or `INDETERMINATE`. Every answer except `UNUSED` needs a new authorization. `INDETERMINATE` also needs a person to look.

## Attacks tested

| Attack | Result |
|---|---|
| Same receipt again, also after a restart | Refused |
| 12 threads at once; 8 separate processes at once | Exactly one succeeds |
| Ledger database or log deleted | Refused, not recreated |
| Database corrupted, or edited to say "unused" | Refused |
| Fresh ledger put in place of the used one | Refused |
| Two copies of one ledger used side by side | The second is refused |
| Crash between log and database, or between log and checkpoint | Receipt stays unusable |

Tests: `ReceiptReplay`, `LedgerTruncation` and `SeparateProcesses` in `tests/governance/test_remediation.py`. Six defences were each removed in turn, and each time a test failed (`GOVERNANCE_CONTROL_RESULTS.json`, group A).

## Limits

- Protection depends on the checkpoint process. See `LEDGER_TRUNCATION_REMEDIATION.md`.
- Code running inside the gateway's own process can bypass it.
- "Used once" means authorized once. It does not show that the work was done or done correctly.

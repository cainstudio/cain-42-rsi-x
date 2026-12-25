# Single use and recovery

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `aacf91a1585aee2f42bc1750e243d4d96e952820` · 2026-12-25

Using up the approval and recording the start are one SQLite transaction (`BEGIN IMMEDIATE`, `synchronous=FULL`). `UNIQUE` rules on nonce, approval and campaign allow one start each, and a campaign name runs at most once ever. Triggers refuse changes, and events form a hash chain.

End states: COMPLETED, FAILED, INTERRUPTED, and UNKNOWN when the launcher disappeared. Only `recover` writes UNKNOWN. An interrupted approval stays used; there is no automatic second run.

| Attack | Expected | Observed |
|---|---|---|
| reused nonce in a new authorization | refused | refused: ledger_refused:forbidden:token_new |
| 2 processes use one token at the same time | one runs, the others are refused | 1 ran, 1 refused |
| 12 processes use one token at the same time | one runs, the others are refused | 1 ran, 11 refused |
| 40 simultaneous consumptions of one nonce | exactly one | 1 |
| database tampering: token unused again | refused | refused: ledger_tables_changed |
| database tampering: start deleted | refused | refused: ledger_tables_changed |
| database tampering: event deleted | refused | refused: ledger_tables_changed |
| database tampering: start open again | refused | refused: ledger_tables_changed |
| database tampering: ledger renamed | refused | refused: ledger_history_damaged |
| database tampering: receipt changed | refused | refused: ledger_tables_changed |
| database tampering: event changed | refused | refused: ledger_history_damaged |
| database tampering: failure made a success | refused | refused: ledger_tables_changed |
| database tampering: token replaced | refused | refused: payload_hash_mismatch |
| ledger truncation or corruption: cut in half | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: overwritten | refused | refused: ledger_refused:file is not a database |
| ledger truncation or corruption: empty file | refused | refused: ledger_missing |
| ledger truncation or corruption: page 0 zeroed | refused | refused: ledger_refused:file is not a database |
| ledger truncation or corruption: page 1 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 2 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 3 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 4 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 5 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 6 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 7 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 8 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 9 zeroed | refused | refused: ledger_refused:database disk image is malformed |
| ledger truncation or corruption: page 10 zeroed | refused | refused: ledger_refused:Expecting ',' delimiter: line 1 column 346 (char 345) |
| ledger truncation or corruption: page 11 zeroed | refused | refused: ledger_refused:Invalid control character at: line 1 column 374 (char 373) |
| ledger deleted | refused | refused: ledger_missing |
| ledger deleted, no head given, run folders still there | refused | refused: ledger_missing |
| ledger rollback, head kept elsewhere | refused | refused: ledger_is_not_in_the_expected_state |
| ledger rollback with the matching old head: only the witness knows better | refused by the witness | refused: witness_refused:history_does_not_continue |
| launcher killed before the token is used | token unused | unused, then ran once |
| launcher killed in the transaction, after the token is used | token unused | unused, then ran once |
| launcher killed in the transaction, before it is committed | token unused | unused, then ran once |
| launcher killed after the token is used, before the program | token used, end UNKNOWN, no second run | ['UNKNOWN'] |
| launcher killed after the program, before the end is written | token used, end UNKNOWN, no second run | ['UNKNOWN'] |
| launcher killed while the end is written | token used, end UNKNOWN, no second run | ['UNKNOWN'] |
| launcher killed after the end, before the receipt file | token used, end COMPLETED, no second run | ['COMPLETED'] |
| launcher killed at 12 different moments | unused, or used with a recorded end; never twice | ', 'unused', 'unused', 'unused', 'unused', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'COMPLETED'] |
| program end: fail 1 (limit 10) | FAILED | FAILED |
| program end: run 11 (limit 10) | FAILED | FAILED |
| program end: swallow 14 (limit 10) | FAILED | FAILED |
| program end: workers 14 (limit 10) | FAILED | FAILED |
| program end: die 1 (limit 10) | INTERRUPTED | INTERRUPTED |
| program end: hang 1 (limit 10) | INTERRUPTED | INTERRUPTED |
| duplicate recovery: 6 at the same time | one end recorded | one end recorded |
| interrupted execution | end UNKNOWN, verifier INDETERMINATE, no second run | INDETERMINATE |

## Guarantees and limits

- The tests kill processes. They do not cut the power. After a power failure the guarantee is that of SQLite and of a disk that really writes when told to.
- One machine and a local disk. Network file systems are not supported and were not tested.
- Someone who can replace the ledger file can put an old one back. For development and confirmatory runs the witness notices. A rehearsal has no witness, and a test shows that this rollback works.
- The count of task runs is a file that the campaign program itself can write to. A hostile program could shorten it.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

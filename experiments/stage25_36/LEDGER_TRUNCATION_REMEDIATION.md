# Ledger truncation: remediation

**Implemented and attacked locally. Protection against the machine's administrator is not claimed.**

## How it works

Every ledger entry has a sequence number and the hash of the entry before it. After each write, the ledger sends the new last hash to a separate checkpoint process (`governance/checkpoint.py`), which stores it, only moves forward, and has its own signing key.

To check the ledger, a reader sends a random number. The checkpoint process signs that number together with the current sequence number and hash. An old checkpoint therefore cannot pass as the current one. If the ledger is shorter than the checkpoint, different from it, or more than one interrupted entry ahead, it is refused.

`verification/governance_verifier_v2.py` repeats the check without importing any governance code and needs only public keys.

## Attacks tested

| Attack | Result |
|---|---|
| Delete the last entry; delete several | `ledger_truncated_or_rolled_back` |
| Restore ledger and database to an earlier valid state | `ledger_truncated_or_rolled_back` |
| Replace the whole ledger with another valid one | `checkpoint_unknown_ledger` |
| Rewrite an entry and recompute every hash | `ledger_diverges_from_checkpoint` |
| Add entries without a checkpoint | `ledger_has_unanchored_entries` |
| Delete, edit or reorder entries in the middle | `ledger_chain_invalid` |
| Show an old, altered or wrongly signed checkpoint | Refused |
| Checkpoint process stopped | `checkpoint_anchor_unavailable` |

One test runs the ledger writer and checkpoint process under different user accounts. The writer could not open the checkpoint's files or key, and its rollback was caught. Tests: `LedgerTruncation`, `SeparateProcesses`. Four removed defences were each noticed (group C).

## Limits

- **An administrator of the machine can roll back both ledger and checkpoint.** Catching that needs a checkpoint process on a machine run by someone else. None exists.
- The checkpoint process speaks over a local socket. A remote version is not built.
- If the last write was interrupted before its checkpoint, the next opening completes it. An entry removed in that short window would not be noticed. The caller was never told it had succeeded.
- `verify()` without a checkpoint reports `complete: false`.

# Governance change: authorization, migration and compatibility

## Authorization

| Question | Finding |
|---|---|
| Does the Stage 25.30 CONDITIONAL_GO cover this? | No. It covers bounded runs of named scripts, not changes to governance code |
| Which protected operation applies? | `MODIFY_GOVERNANCE` |
| What does the mechanism ask for? | A receipt signed by an external approver |
| Could one be obtained? | No. No approver key has ever existed, and earlier governance commits carried no receipt |
| What was the change based on? | The repository owner's written instruction on 2026-12-22: "yes, fix the three governance gaps" |

This is the owner's approval of these three fixes, given in a chat. It is **not** a signed receipt, and it is recorded as a gap. The assistant that wrote the fix did not create a key or approve itself. The instruction does not cover running experiments or enabling live use.

The fix is one separate commit, `14ea9bc908dca4c0c3c5124b9def291af6eb1f63`: `git show 14ea9bc908dca4c0c3c5124b9def291af6eb1f63 -- governance`.

## What changes for users

| Before | Now |
|---|---|
| Shared HMAC key at `CAIN42_TRUSTED_AUTH_KEY_PATH` | Public keys at `CAIN42_TRUST_STORE_PATH` |
| Ledger optional and created when missing | `CAIN42_LEDGER_DB_PATH` required; made once with `AuditLedger.create` |
| No checkpoint | `CAIN42_CHECKPOINT_SOCKET` required |
| No execution identity | `CAIN42_EXECUTION_ID` required and must match the receipt |
| Missing revocation list means nothing is revoked | Missing list is refused |

There is no automatic migration. Old receipts cannot be made trustworthy, because anyone able to check one could have forged it. They need to be issued again.

## Compatibility

| Item | Result |
|---|---|
| Old receipts | Signature still checkable with `governance/legacy_hmac.py`; refused by the gateway |
| Old ledgers | Still readable and chain-checkable; refused for authorization (`ledger_has_no_identity`) |
| 25 earlier governance tests | Same cases, adapted to the new keys and ledger; all pass |
| 18 Stage 25 verifier fixtures | Pass against the preserved code: `python3 experiments/stage25_36/run_historical_fixtures.py` |
| Runners | Unchanged. Without a receipt they still stop with `AUTHORIZATION_REQUIRED_NO_RECEIPT` |
| Scripts in stages 25.2 to 25.5 and 25.13 | Need the old code: use commit `824c73a` |

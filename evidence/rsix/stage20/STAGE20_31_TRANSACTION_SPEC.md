# Stage 20.31: states, transaction and recovery

Code: [`improver/governance/authorization.py`](../../../improver/governance/authorization.py). One SQLite file holds approvals, executions, receipts, adoptions, the adopted configurations and the history. There is no second ledger.

## States

| Record | States | Final |
|---|---|---|
| Approval | ISSUED → CONSUMED or REVOKED | CONSUMED, REVOKED |
| Execution | STARTED → COMPLETED, FAILED or UNKNOWN | all three |
| Receipt | RECORDED → VERIFIED or REJECTED | both; a VERIFIED receipt can be used by one adoption |
| Adoption | PENDING → COMMITTED or REJECTED | both |
| Adopted configuration | version 0, 1, 2, … | each version is replaced only by a committed adoption |

How the names in the directive map to these:

| Requested | Here |
|---|---|
| AUTHORIZED, AUTHORIZATION_CONSUMED | approval ISSUED, CONSUMED |
| EXECUTION_STARTED, EXECUTION_COMPLETED | execution STARTED, COMPLETED. Using the approval and starting are one step |
| RECEIPT_PERSISTED, RECEIPT_VERIFIED | receipt RECORDED, VERIFIED. Completing and storing the receipt are one step |
| ADOPTION_PENDING / PREPARED | adoption PENDING |
| ADOPTION_AUTHORIZED | adoption PENDING with a registered ISSUED approval for its hash. Stored once, not twice |
| ADOPTION_RECORDED, ADOPTION_COMMITTED | COMMITTED. There is no state between them, because it is one transaction |
| UNKNOWN_EXECUTION_OUTCOME | execution UNKNOWN |
| RECOVERY_REQUIRED | not stored. `unfinished()` derives it: STARTED executions, RECORDED receipts, PENDING adoptions |
| REJECTED | receipt or adoption REJECTED |

## What an adoption is bound to

The proposal's SHA-256 is its id. It covers the full candidate configuration, the parent's hash and version, both receipt hashes, the task specification, the policy hash, the generation, the parent generation and the acceptance rule. The approval names that hash, the repository, the commit, the ledger id and an expiry time. The receipts carry the candidate and code hashes, the task contents, the policy, the commit, the generation and every single result. The stored verification names the verifier and its SHA-256. The policy has no version number; its hash identifies it. The transaction id is the hash of its line in the history.

## The commit

`commit_adoption` does this in one `BEGIN IMMEDIATE` transaction with `synchronous=FULL`:

1. The proposal is PENDING and matches its hash.
2. The approval is the registered one, unused, unexpired, made for this ledger, proposal, repository and commit and, in production, signed by the pinned key.
3. The parent is still the adopted configuration, by hash and by version.
4. Both receipts are VERIFIED, unused, unchanged, about this candidate and this parent, on the same holdout tasks, and they show the gain that the ledger's rule requires. A program also needs a COMPLETED execution.
5. Then: approval CONSUMED, receipts used, adoption COMMITTED, configuration replaced, history extended.

If anything fails, step 5 does not happen. The refusal is written to the history in a transaction of its own.

**Enforced by the database itself**, also against plain SQL and `INSERT OR REPLACE`: one use per approval, one use per receipt, one adoption per version, allowed transitions only, no deletion, a configuration change only together with a committed adoption, and an append-only history. Tests: `test_database_refuses_forbidden_transitions`.

## Recovery

`run_rsix.py recover` (or `recover()`) can run at any time and any number of times. It repeats no execution and commits no adoption.

| Found after a restart | Result |
|---|---|
| Execution STARTED, its process is gone | UNKNOWN. Its approval stays used; the work needs a new approval |
| Execution STARTED, its process is alive | left alone |
| Receipt RECORDED | listed; `verify_receipt` can be called again |
| Adoption PENDING, parent unchanged | listed; it can still be committed with its approval |
| Adoption PENDING, parent replaced | REJECTED:stale_parent |
| Adoption COMMITTED | nothing to do; a second commit is refused |

## Guaranteed, and not guaranteed

| Guaranteed by the transaction, and tested | Not guaranteed |
|---|---|
| An approval is used at most once in its ledger | **Exactly-once execution.** A worker may have run before a crash; the ledger then says UNKNOWN |
| An adoption is committed completely or not at all | Protection from someone who can write the file: they can drop the triggers or replace the file |
| An approval is never lost to an adoption that did not happen | Detection of an **older copy put back**, unless the history head was kept elsewhere (`ledger_verifier.py --expected-head`) |
| Two processes cannot both replace the same parent | One transaction for mechanism, policy and search memory: they are three adoptions with three approvals |
| A crash leaves the state from before or after, never between | Protection from other code inside the same Python process |

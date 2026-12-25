---
title: "Stage 20.31: Receipt-bound adoption"
---

# Receipt-bound adoption and recovery

RSI-X evaluates a proposed program only after consuming registered authorization for its code, full task definitions, seeds, policy, repository, declared implementation commit, and generation. A successful holdout can produce a proposal, not an adoption. Adoption requires a separate registered authorization covering the entire proposal digest and the exact verified receipt. Policy changes and parameter-only adoptions are not supported by this transaction.

| Durable state | Meaning and recovery |
|---|---|
| `ISSUED` | Authorization registered, not consumed. Recheck scope, expiry and revocation when starting. |
| `OUTCOME_UNKNOWN` | Execution authorization consumed, but no successful receipt persisted. A worker may or may not have executed; don't retry with that authorization. |
| `RECEIPT_PERSISTED` | Receipt bytes stored, not yet verified. Run `verify_persisted_execution(receipt_id)` without executing a candidate. |
| `VERIFIED` | Stored bytes passed the v1 verifier and binding checks. This grants no adoption permission. |
| Proposal and issued approval | A proposal file and a separately registered approval permit one attempt. A missing, truncated, unsupported or mismatched proposal does not authorize anything. |
| Committed | The approval consumption and complete adopted configuration were written in the same SQLite transaction. Read the decision on restart, even if the caller never received success. |

For competing proposals, the first valid transaction to commit wins the `(run_id, generation)` slot; scheduling does not assign priority. A receipt or adoption approval cannot be committed twice within the ledger. A later commit in the same run must advance the generation and match the last committed configuration hash. The initial prior state is a declared input, not a chain root anchored outside the ledger. The proposal SHA256 is also the transaction identifier. An aborted adoption does not consume its approval.

SQLite atomicity does not cover OS processes or derived report files. The database, not `config.json`, is authoritative for a committed adoption. Execution states intentionally do not infer worker start or completion from authorization consumption. A persisted failing or tampered receipt cannot be promoted. `run_generation` will not re-execute a pending proposal; the recovery interface reads or commits against the existing database.

`RSIX_AUTHORITY=local-development` selects explicitly local trust. `RSIX_PRODUCTION_MODE=1` rejects this path even when local autoauthorization is requested. There is no independent approver, external authority, CAIN/MCPGate/ClawX integration, or external trust anchor. The threat model trusts the checkout/controller, local ledger file, and host; it does not prevent same-user arbitrary Python or a process with write access to the database. The raw worker and sandbox functions are not independent authorization services.

See the [Stage 20.31 evidence directory](https://github.com/cainstudio/cain-42-rsi-x/tree/stage20.31-atomic-adoption/evidence/rsix/stage20) for scope, tests, and reproduction.

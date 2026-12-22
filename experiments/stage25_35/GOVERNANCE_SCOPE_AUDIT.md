# Governance scope audit

**Finding: the Stage 25.30 CONDITIONAL_GO does not cover any operation added here.**

It permits the governed `generate_status.py` path and named campaign entry points. It says nothing about sealing data, evaluating a holdout, reading labels, releasing data or exporting backups. Stage 25.32 had already marked holdout access as not covered.

## Consequence

- Each new operation has its own grant type, denied by default.
- Only `TEST_FIXTURE` mode exists. A `LIVE` grant is refused even with a valid signature (A22).
- Test grants are signed by a throwaway key made for each run. No live authorization was requested or issued.
- `governance/` was not modified.

| Operation | Presented by | Bound to |
|---|---|---|
| SEAL_DATASET | custodian | dataset configuration |
| EVALUATE_HOLDOUT | executor | registry, evaluator code, rules, dataset root, seeds |
| READ_SCORING_INPUTS | one named scorer | session, rules |
| RELEASE_HOLDOUT | operator | session, dataset root, signed analysis |
| EXPORT_BACKUP | operator | manifest |

Revocation needs the authority's signature but no grant. Status is read-only.

| Property | Test |
|---|---|
| Default deny | A03, A16, `GrantTests` |
| Scope | A07, A22 |
| Expiry | A04 |
| Revocation | A05 |
| Atomic use and replay | A06 (8 concurrent attempts, and after restart) |
| Durable receipts | A06, A17, A18 |
| Independent completion check | A11, A15 (custodian decides, not the executor) |
| Conservative recovery | A13, A17 |

## Gaps found in the existing layer

These are pinned by `ExistingGovernanceGaps` in `tests/independent_eval/test_unprivileged.py`. They are reported here, not fixed, because changing protected code needs its own authorization.

1. `ExecutionGateway` with no ledger authorizes the same receipt repeatedly. `require_gateway_authorization` builds it that way when no ledger path is set. The runner and operation guards do require a ledger.
2. Receipts use HMAC, so anyone who can check a receipt can also forge one. An external custodian could not safely use them.
3. Cutting entries off the end of the audit ledger is not detected by `verify_chain`.

The new boundary avoids these with a mandatory log, Ed25519 signatures and a witness.

`operation_auth.py`, which earlier reports call "untouched", has never been committed to this repository. Outside readers cannot check that statement.

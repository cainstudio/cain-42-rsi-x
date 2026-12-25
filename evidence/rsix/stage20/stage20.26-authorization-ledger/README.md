# Stage 20.26: local authorization ledger

Commit `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97`.

This is a **local-development** mechanism. It is not independent approval, not a CAIN governance service and not MCPGate.

| Behavior | Code in [`authorization.py`](../../../../improver/governance/authorization.py) | Test in [`test_authorization.py`](../../../../tests/authorization/test_authorization.py) |
|---|---|---|
| Scope bound by hash | `issue_authorization`, `validate_authorization` | `test_candidate_substitution_rejected`, `test_task_substitution_rejected` |
| Unique ID and nonce | `AuthorizationLedger.register` | `test_nonce_uniqueness_enforced` |
| Expiry, revocation | `consume`, `mark_revoked` | `test_expired_authorization_rejected`, `test_revoked_authorization_rejected` |
| Single use | `consume` | `test_reused_authorization_rejected` |
| Survives a restart | SQLite file | `test_ledger_persists_across_restart` |
| Execution approval cannot adopt | `action` | `test_execution_auth_cannot_be_used_for_adoption` |
| No authorization, no program run | `evaluate_mechanism` | `test_missing_authorization_fails_closed` |
| Duplicate receipt refused | `ReceiptLedger.record` | [`test_receipt_replay.py`](../../../../tests/receipts/test_receipt_replay.py) |
| Adoption hook, off by default | `run_rsix.run_generation` | none |

## Known gaps, with proof

[`known_defect_probes.py`](known_defect_probes.py) demonstrates each gap on this commit; the output is in [`known_defect_probes.json`](known_defect_probes.json). All ten are **PRESENT**. The first two are regressions that stop the loop from working:

1. `default_run_crashes_on_invention`: unless `RSIX_COMMIT` is set, `run_rsix.py run` stops with `bad:scope.commit` at the first invented program. No test runs the whole loop, so CI stayed green. [Workaround](../INDEPENDENT_REVIEW_GUIDE.md#4-run-the-loop).
2. `policy_search_refuses_every_program`: `evaluate_policy` passes no authorization, so the search for better policies scores every invented program as a failure.
3. `unregistered_authorization`: anyone can build an authorization, and `consume` accepts it although no issuer registered it.
4. `environment_switch`: `RSIX_ENFORCE_AUTHORIZATION=0` turns the execution gate off.
5. `direct_solve_task`: `solve_task` runs a program without asking for authorization.
6. `runner_issues_its_own_authorization`: the campaign runner issues the approvals that it then uses.
7. `adoption_gate_off_by_default`: a better candidate is adopted without adoption approval.
8. `task_content_not_bound`: the task hash covers IDs, not contents.
9. `unverified_receipt_recorded_as_verified`: a changed receipt is stored with the status VERIFIED.
10. `parameter_receipts_fail_the_verifier`: the evaluator asks for sandbox isolation even for parameter candidates, which run no untrusted code. Their receipts then fail the project's own verifier. Receipts of invented programs pass.

So the checks in the table hold when a caller uses the ledger as intended. They are not yet a boundary against a caller who does not.

## CI

The three workflows passed on this commit, but `rsix-hardening-tests` does not run `tests/authorization`. Its 33 tests passed together only in local runs, until this release added a workflow that runs all of them.

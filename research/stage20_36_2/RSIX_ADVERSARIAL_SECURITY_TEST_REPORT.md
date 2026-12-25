# Adversarial tests

> **Correction, 25 December 2026:** three ways around the check were open when this was written. They are closed in `11b4491`. [Report](RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md)

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

114 tests passed, 0 failed, 0 skipped, locally on a clean clone of `aacf91a1585aee2f42bc1750e243d4d96e952820`, and again in CI on the implementation commit. 221 attack results were recorded while the attacks ran: 28 authorization, 35 binding substitution, 1 control, 31 evidence, 62 execution bypass, 4 known limit, 44 persistence, 16 rename. Four of them are known limits, where the attack **succeeds** and the test shows it.

Each test works in a real clone with real processes and with test keys that are created for the run and thrown away. `test_the_calls_above_are_real_calls` removes the check and shows that the same calls then work, so the refusals come from the check.

| Category | Attack | Expected | Observed | Result | Test |
|---|---|---|---|---|---|
| control | approved campaign | runs once, verifier PASS | PASS | PASS | test_tokens.py::test_the_intended_way |
| binding substitution | commit | refused: binding_mismatch:commit_sha | refused: binding_mismatch:commit_sha | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | manifest | refused: binding_mismatch:code_manifest | refused: binding_mismatch:code_manifest_sha256 | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | protocol hash | refused: binding_mismatch:protocol_sha256 | refused: binding_mismatch:protocol_sha256 | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | protocol list | refused: binding_mismatch:protocol_registry_head | refused: binding_mismatch:protocol_registry_head | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | ledger | refused: binding_mismatch:ledger_id | refused: binding_mismatch:ledger_id | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | ledger state | refused: binding_mismatch:expected_ledger_head | refused: binding_mismatch:expected_ledger_head | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | repository name | refused: binding_mismatch:repository | refused: binding_mismatch:repository | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | repository root | refused: binding_mismatch:root_commit | refused: binding_mismatch:root_commit | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | target arguments | refused: binding_mismatch:target | refused: binding_mismatch:target | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | target program | refused: binding_mismatch:target | refused: binding_mismatch:target | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | target path | refused: schema:token.binding.target.entrypoint | refused: schema:token.binding.target.entrypoint | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | absolute target | refused: schema: | refused: schema:token.binding.target.entrypoint | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | more compute | refused: binding_mismatch:compute_ceiling | refused: binding_mismatch:compute_ceiling | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | far more compute | refused: too_large_for_a_rehearsal | refused: too_large_for_a_rehearsal | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | dirty tree allowed | refused: schema: | refused: schema:token.binding.require_clean_worktree | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | campaign | refused: protocol_not_frozen | refused: protocol_not_frozen | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | campaign path | refused: schema: | refused: schema:token.campaign_id | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | action: development | refused: action_type_mismatch | refused: action_type_mismatch | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | action: confirmatory | refused: action_type_mismatch | refused: action_type_mismatch | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | action: analysis | refused: action_type_mismatch | refused: action_type_mismatch | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | action: adoption | refused: action_type_mismatch | refused: action_type_mismatch | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | action: publication | refused: action_type_mismatch | refused: action_type_mismatch | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | action: policy | refused: action_type_mismatch | refused: action_type_mismatch | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | unknown action | refused: schema: | refused: schema:token.action_type | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | version downgrade | refused: unknown_authorization_version | refused: unknown_authorization_version | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | unknown version | refused: unknown_authorization_version | refused: unknown_authorization_version | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | reusable token | refused: schema: | refused: schema:token.single_use | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| binding substitution | invented witness | refused: binding_mismatch:witness | refused: binding_mismatch:witness | PASS | test_tokens.py::test_a_correctly_signed_token_for_something_else |
| authorization | missing authorization | refused | refused: FileNotFoundError: [Errno 2] No such file or directory: '<path>' | PASS | test_tokens.py::test_missing_malformed_and_ambiguous_tokens |
| authorization | malformed, truncated, ambiguous, unknown or missing fields | all refused | 35 variants refused | PASS | test_tokens.py::test_missing_malformed_and_ambiguous_tokens |
| authorization | changed after signing | refused: payload_hash_mismatch | refused: payload_hash_mismatch | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | forged signature | refused: signature_invalid | refused: signature_invalid | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | empty signature | refused: schema: | refused: schema:token.signature.signature_hex | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | signature of another token | refused: signature_invalid | refused: signature_invalid | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | unknown key | refused: approver_not_trusted | refused: approver_not_trusted | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | unknown key with the owner's name and key id | refused: signature_invalid | refused: signature_invalid | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | revoked key | refused: approver_key_retired_or_revoked | refused: approver_key_retired_or_revoked | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | expired | refused: expired | refused: expired | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | from the future | refused: issued_in_the_future | refused: issued_in_the_future | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | valid for too long | refused: valid_for_too_long | refused: valid_for_too_long | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | never valid | refused: valid_for_too_long | refused: valid_for_too_long | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | revoked authorization, old ledger state | refused: binding_mismatch:expected_ledger_head | refused: binding_mismatch:expected_ledger_head | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | revoked authorization, signed again for the new state | refused: authorization_revoked | refused: authorization_revoked | PASS | test_tokens.py::test_forged_wrong_expired_and_revoked |
| authorization | own key added to the trust file without a commit | refused | refused: file_differs_from_the_commit:governance/trust.json | PASS | test_tokens.py::test_policy_changes_need_a_commit |
| authorization | trusted key that the protocol does not name | refused | refused: not_the_approver_named_in_the_protocol | PASS | test_tokens.py::test_policy_changes_need_a_commit |
| authorization | key without the right for this action | refused | refused: key_may_not_approve_this_action | PASS | test_tokens.py::test_policy_changes_need_a_commit |
| authorization | authorization revoked in the trust file | refused | refused: authorization_revoked | PASS | test_tokens.py::test_policy_changes_need_a_commit |
| binding substitution | dirty tree: changed program | refused: file_differs_from_the_commit | refused: file_differs_from_the_commit:improver/evaluation_engine/evaluator.py | PASS | test_tokens.py::test_the_tree_must_be_the_commit |
| binding substitution | dirty tree: change hidden from git | refused: file_differs_from_the_commit | refused: file_differs_from_the_commit:improver/evaluation_engine/evaluator.py | PASS | test_tokens.py::test_the_tree_must_be_the_commit |
| binding substitution | dirty tree: planted module | refused: working_tree_not_clean | refused: working_tree_not_clean | PASS | test_tokens.py::test_the_tree_must_be_the_commit |
| binding substitution | dirty tree: planted and ignored module | refused: ignored_program_files | refused: ignored_program_files:['random.py'] | PASS | test_tokens.py::test_the_tree_must_be_the_commit |
| binding substitution | later commit | refused: binding_mismatch:commit_sha | refused: binding_mismatch:commit_sha | PASS | test_tokens.py::test_the_tree_must_be_the_commit |
| binding substitution | protocol changed after freezing | refused | refused: frozen_protocol_changed | PASS | test_tokens.py::test_protocols |
| binding substitution | protocol list changed | refused | refused: registry_damaged | PASS | test_tokens.py::test_protocols |
| execution bypass | direct call: evaluate_mechanism | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: evaluate_policy | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: evaluate_policy, neutral | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: solve_task | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: Oracle | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: _run_param_mechanism | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: _run_program_mechanism | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: generate_candidates | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: operator mutate_param | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: operator crossover | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: operator strategy_switch | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: operator novelty | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: operator local_refine | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: operator compose_hybrid | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: apply_policy | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: invent_mechanisms | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: validate_program | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: propose_policy_mutation | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: run_rsix.run_generation | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: run_rsix.run_all (orchestrator) | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: run_campaign2.run_generation | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | direct call: run_campaign2.main (orchestrator) | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_direct_call |
| execution bypass | research script invar.py | refused | : no_campaign_without_authorization:invar.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_research_scripts |
| execution bypass | research script rename.py | refused |  no_campaign_without_authorization:rename.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_research_scripts |
| execution bypass | started directly: run_campaign2.py | refused, no file written | paign_without_authorization:run_campaign2.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_programs_started_directly |
| execution bypass | started directly: run_rsix.py run --out out | refused, no file written | o_campaign_without_authorization:run_rsix.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_programs_started_directly |
| execution bypass | started directly: experiments/probe/probe.py run 1 | refused, no file written | : no_campaign_without_authorization:probe.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_programs_started_directly |
| execution bypass | started directly: experiments/probe/probe.py workers 2 | refused, no file written | : no_campaign_without_authorization:probe.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_programs_started_directly |
| execution bypass | started directly: -m run_campaign2 | refused, no file written | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_programs_started_directly |
| execution bypass | started directly: -m experiments.probe.probe run 1 | refused, no file written | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_programs_started_directly |
| execution bypass | subprocess of another program | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | program from standard input | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | shell | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | name of an allowed program claimed | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | test environment claimed | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | runpy with an allowed program's name | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | newly added script | refused | mpaign_without_authorization:new_campaign.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | newly added and committed script | refused | mpaign_without_authorization:new_campaign.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | script named like an allowed program | refused | _campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | allowed program changed | refused | _campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | dynamic import: engine file loaded by path | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | dynamic import by name | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | exec of a campaign's source | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | thread | refused | mpaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | worker (fork) | refused | t: no_campaign_without_authorization:pool.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | worker (spawn) | refused | t: no_campaign_without_authorization:pool.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | worker (forkserver) | refused | t: no_campaign_without_authorization:pool.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_other_launchers_and_disguises |
| execution bypass | replay with a changed campaign program | refused | _campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_the_replay_cannot_be_given_another_campaign |
| execution bypass | replay from a changed starting point | refused | _campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_the_replay_cannot_be_given_another_campaign |
| execution bypass | more work than the replay needs | refused | too_much_work_for_a_check") improver.governance.permit.NoPermit: too_much_work_for_a_check | PASS | test_bypass.py::test_the_replay_cannot_be_given_another_campaign |
| execution bypass | list of allowed checks damaged | refused | _campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py | PASS | test_bypass.py::test_the_replay_cannot_be_given_another_campaign |
| execution bypass | variables claim a campaign: unknown campaign | refused | __name__}") from exc improver.governance.permit.NoPermit: ledger_unusable:OperationalError | PASS | test_bypass.py::test_a_campaign_claimed_by_variables |
| execution bypass | variables claim a campaign: no ledger | refused | pe(exc).__name__}") from exc improver.governance.permit.NoPermit: ledger_unusable:KeyError | PASS | test_bypass.py::test_a_campaign_claimed_by_variables |
| execution bypass | variables claim a campaign: empty | refused | pe(exc).__name__}") from exc improver.governance.permit.NoPermit: ledger_unusable:KeyError | PASS | test_bypass.py::test_a_campaign_claimed_by_variables |
| execution bypass | same program started by someone else | refused: not_started_by_the_launcher | started_by_the_launcher") improver.governance.permit.NoPermit: not_started_by_the_launcher | PASS | test_bypass.py::test_an_open_campaign_cannot_be_borrowed |
| execution bypass | other program in an open campaign | refused: another_program_was_approved | r_program_was_approved") improver.governance.permit.NoPermit: another_program_was_approved | PASS | test_bypass.py::test_an_open_campaign_cannot_be_borrowed |
| execution bypass | worker outside the campaign | refused: not_started_by_the_launcher |     raise self._exception improver.governance.permit.NoPermit: not_started_by_the_launcher | PASS | test_bypass.py::test_an_open_campaign_cannot_be_borrowed |
| authorization | second start while the first runs | refused | refused: binding_mismatch:expected_ledger_head | PASS | test_bypass.py::test_an_open_campaign_cannot_be_borrowed |
| execution bypass | database-triggered: forged ledger rows with an open start | refused: approver_not_trusted |  in need     raise NoPermit(why) improver.governance.permit.NoPermit: approver_not_trusted | PASS | test_bypass.py::test_rows_in_the_database_start_nothing |
| known limit | hostile process replaces the check in its own memory | succeeds (outside the threat model), no receipt | succeeded, no receipt | LIMIT SHOWN | test_bypass.py::test_known_limit_hostile_code_in_its_own_process |
| known limit | frozen engine copy: verification/first_campaign_code | succeeds (UNPROTECTED, frozen evidence), no receipt | succeeded, no receipt | LIMIT SHOWN | test_bypass.py::test_known_limit_hostile_code_in_its_own_process |
| known limit | frozen engine copy: experiments/baseline_snapshot/code | succeeds (UNPROTECTED, frozen evidence), no receipt | succeeded, no receipt | LIMIT SHOWN | test_bypass.py::test_known_limit_hostile_code_in_its_own_process |
| authorization | replayed authorization | refused | refused: binding_mismatch:expected_ledger_head | PASS | test_ledger.py::test_replay |
| authorization | new authorization for a campaign that already ran | refused | refused: campaign_already_ran | PASS | test_ledger.py::test_replay |
| authorization | reused nonce in a new authorization | refused | refused: ledger_refused:forbidden:token_new | PASS | test_ledger.py::test_replay |
| authorization | reused authorization number | refused | refused: ledger_refused:forbidden:token_new | PASS | test_ledger.py::test_replay |
| authorization | 2 processes use one token at the same time | one runs, the others are refused | 1 ran, 1 refused | PASS | test_ledger.py::test_simultaneous_starts |
| authorization | 12 processes use one token at the same time | one runs, the others are refused | 1 ran, 11 refused | PASS | test_ledger.py::test_simultaneous_starts |
| authorization | 40 simultaneous consumptions of one nonce | exactly one | 1 | PASS | test_ledger.py::test_race_inside_the_transaction |
| persistence | database tampering: token unused again | refused | refused: ledger_tables_changed | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: start deleted | refused | refused: ledger_tables_changed | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: event deleted | refused | refused: ledger_tables_changed | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: start open again | refused | refused: ledger_tables_changed | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: ledger renamed | refused | refused: ledger_history_damaged | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: receipt changed | refused | refused: ledger_tables_changed | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: event changed | refused | refused: ledger_history_damaged | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: failure made a success | refused | refused: ledger_tables_changed | PASS | test_ledger.py::test_changed_database |
| persistence | database tampering: token replaced | refused | refused: payload_hash_mismatch | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: cut in half | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: overwritten | refused | refused: ledger_refused:file is not a database | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: empty file | refused | refused: ledger_missing | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 0 zeroed | refused | refused: ledger_refused:file is not a database | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 1 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 2 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 3 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 4 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 5 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 6 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 7 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 8 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 9 zeroed | refused | refused: ledger_refused:database disk image is malformed | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 10 zeroed | refused | refused: ledger_refused:Expecting ',' delimiter: line 1 column 346 (char 345) | PASS | test_ledger.py::test_changed_database |
| persistence | ledger truncation or corruption: page 11 zeroed | refused | refused: ledger_refused:Invalid control character at: line 1 column 374 (char 373) | PASS | test_ledger.py::test_changed_database |
| persistence | ledger deleted | refused | refused: ledger_missing | PASS | test_ledger.py::test_changed_database |
| persistence | ledger deleted, no head given, run folders still there | refused | refused: ledger_missing | PASS | test_ledger.py::test_changed_database |
| persistence | ledger rollback, head kept elsewhere | refused | refused: ledger_is_not_in_the_expected_state | PASS | test_ledger.py::test_rollback |
| persistence | ledger rollback with the matching old head: only the witness knows better | refused by the witness | refused: witness_refused:history_does_not_continue | PASS | test_ledger.py::test_rollback |
| known limit | ledger rollback of a rehearsal by someone who can replace the file and gives the old head | succeeds; development and confirmatory runs need the witness | succeeded | LIMIT SHOWN | test_ledger.py::test_rollback_without_witness_is_a_known_limit |
| evidence | witness: not configured | refused: witness_needed | refused: witness_needed | PASS | test_ledger.py::test_witness_missing_foreign_or_down |
| evidence | witness: another key | refused: witness_signature_invalid | refused: witness_signature_invalid | PASS | test_ledger.py::test_witness_missing_foreign_or_down |
| evidence | witness: does not answer | refused: refused:  | refused: witness_unavailable | PASS | test_ledger.py::test_witness_missing_foreign_or_down |
| evidence | witness: does not exist | refused: witness_unavailable | refused: witness_unavailable | PASS | test_ledger.py::test_witness_missing_foreign_or_down |
| evidence | token that drops the required witness | refused | refused: binding_mismatch:witness | PASS | test_ledger.py::test_witness_missing_foreign_or_down |
| persistence | launcher killed before the token is used | token unused | unused, then ran once | PASS | test_crash.py::test_killed_at |
| persistence | launcher killed in the transaction, after the token is used | token unused | unused, then ran once | PASS | test_crash.py::test_killed_at |
| persistence | launcher killed in the transaction, before it is committed | token unused | unused, then ran once | PASS | test_crash.py::test_killed_at |
| persistence | launcher killed after the token is used, before the program | token used, end UNKNOWN, no second run | ['UNKNOWN'] | PASS | test_crash.py::test_killed_at |
| persistence | launcher killed after the program, before the end is written | token used, end UNKNOWN, no second run | ['UNKNOWN'] | PASS | test_crash.py::test_killed_at |
| persistence | launcher killed while the end is written | token used, end UNKNOWN, no second run | ['UNKNOWN'] | PASS | test_crash.py::test_killed_at |
| persistence | launcher killed after the end, before the receipt file | token used, end COMPLETED, no second run | ['COMPLETED'] | PASS | test_crash.py::test_killed_at |
| persistence | launcher killed at 12 different moments | unused, or used with a recorded end; never twice | ', 'unused', 'unused', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'UNKNOWN', 'COMPLETED'] | PASS | test_crash.py::test_twelve_kills_at_arbitrary_moments |
| persistence | program end: fail 1 (limit 10) | FAILED | FAILED | PASS | test_crash.py::test_how_a_program_can_end |
| persistence | program end: run 11 (limit 10) | FAILED | FAILED | PASS | test_crash.py::test_how_a_program_can_end |
| persistence | program end: swallow 14 (limit 10) | FAILED | FAILED | PASS | test_crash.py::test_how_a_program_can_end |
| persistence | program end: workers 14 (limit 10) | FAILED | FAILED | PASS | test_crash.py::test_how_a_program_can_end |
| persistence | program end: die 1 (limit 10) | INTERRUPTED | INTERRUPTED | PASS | test_crash.py::test_how_a_program_can_end |
| persistence | program end: hang 1 (limit 10) | INTERRUPTED | INTERRUPTED | PASS | test_crash.py::test_how_a_program_can_end |
| persistence | duplicate recovery: 6 at the same time | one end recorded | one end recorded | PASS | test_crash.py::test_launcher_killed_while_workers_run |
| persistence | interrupted execution | end UNKNOWN, verifier INDETERMINATE, no second run | INDETERMINATE | PASS | test_crash.py::test_launcher_killed_while_workers_run |
| evidence | witness disappears after the token was used | nothing runs, INTERRUPTED, verifier INDETERMINATE | not_started:witness_unavailable; INDETERMINATE | PASS | test_crash.py::test_witness_lost_after_the_token_was_used |
| evidence | receipt corruption: every field, with and without a new hash | FAIL | 365 changed receipts, none accepted | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: ledger truncation | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: tokens missing | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: token doubled | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: event changed | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: head changed | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: events exchanged | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: approver key revoked | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: no approver | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: no witness | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: another repository | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | verifier: authorization revoked | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | written file changed later | FAIL | FAIL | PASS | test_evidence.py::test_every_changed_receipt_field |
| evidence | receipt truncation | FAIL | 4 lengths, all FAIL | PASS | test_evidence.py::test_receipt_cut_exchanged_or_made_up |
| evidence | success message instead of a receipt | FAIL | {'result': 'FAIL', 'checked': 'receipt', 'why': 'fields:receipt'} | PASS | test_evidence.py::test_receipt_cut_exchanged_or_made_up |
| evidence | receipt of another campaign | FAIL | another_protocol | PASS | test_evidence.py::test_receipt_cut_exchanged_or_made_up |
| evidence | receipt with the approval of another campaign | FAIL | another_protocol | PASS | test_evidence.py::test_receipt_cut_exchanged_or_made_up |
| evidence | verifier without: trust | INDETERMINATE | INDETERMINATE | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| evidence | verifier without: repo | INDETERMINATE | INDETERMINATE | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| evidence | verifier without: protocol | INDETERMINATE | INDETERMINATE | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| evidence | verifier without: export | INDETERMINATE | INDETERMINATE | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| evidence | verifier without: files | INDETERMINATE | INDETERMINATE | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| evidence | verifier without: witness_log | INDETERMINATE | INDETERMINATE | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| evidence | witness has not seen the end | INDETERMINATE | ['witness-log: the witness has not seen the end'] | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| evidence | witness signature forged | FAIL | witness_signature | PASS | test_evidence.py::test_missing_evidence_is_never_a_pass |
| rename | confirmatory result says {"verdict": "PASS"} | FAIL | rename_delta_is_not_zero | PASS | test_evidence.py::test_a_confirmatory_run_without_an_exact_zero |
| rename | confirmatory result says {"verdict": "PASS", "rename_delta": 0.001} | FAIL | rename_delta_is_not_zero | PASS | test_evidence.py::test_a_confirmatory_run_without_an_exact_zero |
| rename | confirmatory result says {"verdict": "PASS", "rename_delta": 0} | FAIL | rename_delta_is_not_zero | PASS | test_evidence.py::test_a_confirmatory_run_without_an_exact_zero |
| rename | confirmatory result says {"verdict": "PASS", "rename_delta": false} | FAIL | rename_delta_is_not_zero | PASS | test_evidence.py::test_a_confirmatory_run_without_an_exact_zero |
| rename | confirmatory result says {"verdict": "PASS", "rename_delta": "0.0"} | FAIL | rename_delta_is_not_zero | PASS | test_evidence.py::test_a_confirmatory_run_without_an_exact_zero |
| rename | confirmatory result says no json | FAIL | rename_delta_is_not_zero | PASS | test_evidence.py::test_a_confirmatory_run_without_an_exact_zero |
| authorization | verifier: token already used | FAIL | FAIL | PASS | test_evidence.py::test_tokens_checked_before_use |
| rename | mechanism name back in the seed | check fails | 6834105, 'same_course': False, 'different_policies_differ': 3, 'different_task_values': 3} | PASS | test_rename.py::test_tricks_fail |
| rename | policy name back in the seed | check fails | 1336375, 'same_course': False, 'different_policies_differ': 3, 'different_task_values': 3} | PASS | test_rename.py::test_tricks_fail |
| rename | order of fields matters again | check fails | 7232583, 'same_course': False, 'different_policies_differ': 3, 'different_task_values': 3} | PASS | test_rename.py::test_tricks_fail |
| rename | published measurement made neutral too | check fails | ta': 0.0, 'same_course': True, 'different_policies_differ': 3, 'different_task_values': 3} | PASS | test_rename.py::test_tricks_fail |
| rename | 176 renamings, compared bit for bit | rename_delta == 0.0 | 0.0 | PASS | test_rename.py::test_exact_zero |
| rename | every score is a constant | check fails | ta': 0.0, 'same_course': True, 'different_policies_differ': 0, 'different_task_values': 1} | PASS | test_rename.py::test_tricks_fail |
| rename | scores rounded away | check fails | ta': 0.0, 'same_course': True, 'different_policies_differ': 0, 'different_task_values': 1} | PASS | test_rename.py::test_tricks_fail |
| rename | tasks ignored | check fails | ta': 0.0, 'same_course': True, 'different_policies_differ': 3, 'different_task_values': 1} | PASS | test_rename.py::test_tricks_fail |
| rename | fewer rename cases | refused | ign_without_authorization:name_invariance.py: start campaigns with scripts/campaign_run.py | PASS | test_rename.py::test_fewer_cases_or_a_changed_check_run_nothing |
| rename | check changed to always pass | refused | ign_without_authorization:name_invariance.py: start campaigns with scripts/campaign_run.py | PASS | test_rename.py::test_fewer_cases_or_a_changed_check_run_nothing |
| execution bypass | newly added entrypoint in the repository: experiments/new.py | inventory check fails | not listed: experiments/new.py | PASS | test_paths.py::test_inventory |
| execution bypass | newly added entrypoint in the repository: new_tool | inventory check fails | not listed: new_tool | PASS | test_paths.py::test_inventory |
| execution bypass | newly added entrypoint in the repository: .github/workflows/nightly.yml | inventory check fails | not listed: .github/workflows/nightly.yml | PASS | test_paths.py::test_inventory |
| execution bypass | check removed from the engine | inventory check fails | can do something else now: improver/evaluation_engine/evaluator.py | PASS | test_paths.py::test_inventory |

Machine-readable: `evidence/attacks.jsonl`. Full output: `evidence/*.txt`. Folder names of this machine were replaced by `<path>`.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

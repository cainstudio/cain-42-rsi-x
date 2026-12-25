# Execution paths

> **Correction, 25 December 2026:** three ways around the check were open when this was written. They are closed in `11b4491`. [Report](RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md)

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

All 139 program files are listed in `governance/execution_paths.json`: 98 NOT APPLICABLE, 17 PROTECTED AND VERIFIED, 24 UNPROTECTED, 0 UNKNOWN. `scripts/check_execution_paths.py` fails when a file is new, gone, or can do something else than before.

Required for every protected path: an approval with all fields of version 2, an open start in the ledger, a living launcher above the process, and the approved program. When any is missing: `NoPermit`, nothing is calculated.

| File and function | Mechanism | Where it is enforced | Test | Limit |
|---|---|---|---|---|
| `evaluator.py`: Oracle, solve_task, evaluate_mechanism, evaluate_policy, _run_param_mechanism, _run_program_mechanism | function call | first line of the function | test_direct_call | - |
| `generator.py`: generate_candidates and six operators | function call | first line | test_direct_call | - |
| `invent.py`: invent_mechanisms, validate_program | function call, exec of candidate text | first line | test_direct_call | private helper `_sample_params` only draws numbers |
| `self_modify.py`: propose_policy_mutation, apply_policy | function call | first line | test_direct_call | - |
| `run_rsix.py`, `run_campaign2.py` | started program, orchestrator | first line of run_generation, run_all, main | test_programs_started_directly | - |
| `scripts/campaign_run.py` | launcher | gate before the start, check again in the child | test_tokens, test_ledger, test_crash | the only way to start a campaign |
| worker processes, threads, dynamic import, subprocess, standard input, `-m`, runpy | new process or import | the engine function that is reached | test_other_launchers_and_disguises | - |
| research scripts `invar.py`, `rename.py` | started program | the engine they import | test_research_scripts | they look for the engine in a fixed folder; an older engine placed there has no check |
| rows in the ledger | database | signature is checked again in the child | test_rows_in_the_database_start_nothing | - |
| `verification/reexecute.py`, `name_invariance.py` | started program without approval | content hash of program and inputs, limit on work | test_the_replay_cannot_be_given_another_campaign, test_rename | allowed on purpose: they repeat known results |
| scheduled workflow `independent-audit.yml` | cron | starts no engine code | test_no_scheduled_or_automatic_start | read from the text of the workflows |
| **`verification/first_campaign_code/`, `experiments/baseline_snapshot/code/`** | import or start | **none** | test_known_limit... | **UNPROTECTED** |

## The unprotected files

The two folders are byte-for-byte copies of the first engine. The first campaign's replay needs one of them. A check would change frozen evidence, so none was added. Whoever starts them can calculate, and gets no receipt that the verifier accepts. A way to close it is in the readiness document and needs a decision by the owner.

## Attacks

| Attack | Expected | Observed |
|---|---|---|
| direct call: evaluate_mechanism | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: evaluate_policy | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: evaluate_policy, neutral | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: solve_task | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: Oracle | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: _run_param_mechanism | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: _run_program_mechanism | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: generate_candidates | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: operator mutate_param | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: operator crossover | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: operator strategy_switch | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: operator novelty | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: operator local_refine | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: operator compose_hybrid | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: apply_policy | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: invent_mechanisms | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: validate_program | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: propose_policy_mutation | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: run_rsix.run_generation | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: run_rsix.run_all (orchestrator) | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: run_campaign2.run_generation | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| direct call: run_campaign2.main (orchestrator) | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| research script invar.py | refused | ance.permit.NoPermit: no_campaign_without_authorization:invar.py: start campaigns with scripts/campaign_run.py |
| research script rename.py | refused | nce.permit.NoPermit: no_campaign_without_authorization:rename.py: start campaigns with scripts/campaign_run.py |
| started directly: run_campaign2.py | refused, no file written | mit.NoPermit: no_campaign_without_authorization:run_campaign2.py: start campaigns with scripts/campaign_run.py |
| started directly: run_rsix.py run --out out | refused, no file written | e.permit.NoPermit: no_campaign_without_authorization:run_rsix.py: start campaigns with scripts/campaign_run.py |
| started directly: experiments/probe/probe.py run 1 | refused, no file written | ance.permit.NoPermit: no_campaign_without_authorization:probe.py: start campaigns with scripts/campaign_run.py |
| started directly: experiments/probe/probe.py workers 2 | refused, no file written | ance.permit.NoPermit: no_campaign_without_authorization:probe.py: start campaigns with scripts/campaign_run.py |
| started directly: -m run_campaign2 | refused, no file written | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| started directly: -m experiments.probe.probe run 1 | refused, no file written | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| subprocess of another program | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| program from standard input | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| shell | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| name of an allowed program claimed | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| test environment claimed | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| runpy with an allowed program's name | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| newly added script | refused | rmit.NoPermit: no_campaign_without_authorization:new_campaign.py: start campaigns with scripts/campaign_run.py |
| newly added and committed script | refused | rmit.NoPermit: no_campaign_without_authorization:new_campaign.py: start campaigns with scripts/campaign_run.py |
| script named like an allowed program | refused | .permit.NoPermit: no_campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py |
| allowed program changed | refused | .permit.NoPermit: no_campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py |
| dynamic import: engine file loaded by path | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| dynamic import by name | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| exec of a campaign's source | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| thread | refused | rmit.NoPermit: no_campaign_without_authorization:no program file: start campaigns with scripts/campaign_run.py |
| worker (fork) | refused | nance.permit.NoPermit: no_campaign_without_authorization:pool.py: start campaigns with scripts/campaign_run.py |
| worker (spawn) | refused | nance.permit.NoPermit: no_campaign_without_authorization:pool.py: start campaigns with scripts/campaign_run.py |
| worker (forkserver) | refused | nance.permit.NoPermit: no_campaign_without_authorization:pool.py: start campaigns with scripts/campaign_run.py |
| replay with a changed campaign program | refused | .permit.NoPermit: no_campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py |
| replay from a changed starting point | refused | .permit.NoPermit: no_campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py |
| more work than the replay needs | refused |     raise NoPermit("too_much_work_for_a_check") improver.governance.permit.NoPermit: too_much_work_for_a_check |
| list of allowed checks damaged | refused | .permit.NoPermit: no_campaign_without_authorization:reexecute.py: start campaigns with scripts/campaign_run.py |
| variables claim a campaign: unknown campaign | refused | unusable:{type(exc).__name__}") from exc improver.governance.permit.NoPermit: ledger_unusable:OperationalError |
| variables claim a campaign: no ledger | refused | "ledger_unusable:{type(exc).__name__}") from exc improver.governance.permit.NoPermit: ledger_unusable:KeyError |
| variables claim a campaign: empty | refused | "ledger_unusable:{type(exc).__name__}") from exc improver.governance.permit.NoPermit: ledger_unusable:KeyError |
| same program started by someone else | refused: not_started_by_the_launcher | raise NoPermit("not_started_by_the_launcher") improver.governance.permit.NoPermit: not_started_by_the_launcher |
| other program in an open campaign | refused: another_program_was_approved | ise NoPermit("another_program_was_approved") improver.governance.permit.NoPermit: another_program_was_approved |
| worker outside the campaign | refused: not_started_by_the_launcher | 95, in __get_result     raise self._exception improver.governance.permit.NoPermit: not_started_by_the_launcher |
| database-triggered: forged ledger rows with an open start | refused: approver_not_trusted | tch<path>", line 29, in need     raise NoPermit(why) improver.governance.permit.NoPermit: approver_not_trusted |
| newly added entrypoint in the repository: experiments/new.py | inventory check fails | not listed: experiments/new.py |
| newly added entrypoint in the repository: new_tool | inventory check fails | not listed: new_tool |
| newly added entrypoint in the repository: .github/workflows/nightly.yml | inventory check fails | not listed: .github/workflows/nightly.yml |
| check removed from the engine | inventory check fails | can do something else now: improver/evaluation_engine/evaluator.py |

## Files that can start or calculate

| File | Class | Why |
|---|---|---|
| experiments/baseline_snapshot/code/improver/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/adaptive_selection/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/adaptive_selection/selector.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/candidate_generation/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/candidate_generation/generator.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/evaluation_engine/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/evaluation_engine/evaluator.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/invention_engine/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/invention_engine/invent.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/self_modification/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/improver/self_modification/self_modify.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/baseline_snapshot/code/run_rsix.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| experiments/second_order_correction_2026-12-23/evidence/invar.py | PROTECTED AND VERIFIED | published research scripts; they calculate only through the guarded engine |
| experiments/second_order_correction_2026-12-23/evidence/rename.py | PROTECTED AND VERIFIED | published research scripts; they calculate only through the guarded engine |
| improver/candidate_generation/generator.py | PROTECTED AND VERIFIED | generates or evaluates; the check is the first thing each such function does |
| improver/evaluation_engine/evaluator.py | PROTECTED AND VERIFIED | generates or evaluates; the check is the first thing each such function does |
| improver/governance/__init__.py | PROTECTED AND VERIFIED | the launcher's rules and the check itself |
| improver/governance/campaign_gate.py | PROTECTED AND VERIFIED | the launcher's rules and the check itself |
| improver/governance/permit.py | PROTECTED AND VERIFIED | the launcher's rules and the check itself |
| improver/invention_engine/invent.py | PROTECTED AND VERIFIED | generates or evaluates; the check is the first thing each such function does |
| improver/self_modification/self_modify.py | PROTECTED AND VERIFIED | generates or evaluates; the check is the first thing each such function does |
| quick_verify.sh | PROTECTED AND VERIFIED | start the replay above and nothing else that calculates |
| run_campaign2.py | PROTECTED AND VERIFIED | campaign programs; checked at the start and again in every engine function |
| run_rsix.py | PROTECTED AND VERIFIED | campaign programs; checked at the start and again in every engine function |
| scripts/campaign_run.py | PROTECTED AND VERIFIED | the only program that starts campaigns |
| verification/first_campaign_code/improver/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/adaptive_selection/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/adaptive_selection/selector.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/candidate_generation/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/candidate_generation/generator.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/evaluation_engine/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/evaluation_engine/evaluator.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/invention_engine/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/invention_engine/invent.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/self_modification/__init__.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/improver/self_modification/self_modify.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/first_campaign_code/run_rsix.py | UNPROTECTED | frozen copy of the first engine, kept byte for byte as evidence; it has no check, and adding one would change frozen evidence |
| verification/name_invariance.py | PROTECTED AND VERIFIED | allowed to calculate without an approval: fixed by content, by inputs and by amount of work |
| verification/offline_verifier.py | PROTECTED AND VERIFIED | start the replay above and nothing else that calculates |
| verification/reexecute.py | PROTECTED AND VERIFIED | allowed to calculate without an approval: fixed by content, by inputs and by amount of work |
| verification/tamper_tests/tamper_test.py | PROTECTED AND VERIFIED | start the replay above and nothing else that calculates |

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

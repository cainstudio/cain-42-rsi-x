# Stage 20.31 entry points

Every route found by searching this branch for program execution, adoption and configuration changes. It replaces [the Stage 20.30 inventory](STAGE20_30_ENTRYPOINT_INVENTORY.md), which stays as published. Tests are in `tests/governance/test_entry_points.py` unless another file is named.

| Route | Can execute a program | Can adopt | Disposition | Test |
|---|---|---|---|---|
| `run_rsix.py run` | through the evaluator | through `adopt()` | **ENFORCED.** No default approver; production needs a pinned public key | `test_command_line_fails_closed` |
| `run_rsix.run_all` | same | same | **ENFORCED** | `test_runner_needs_an_approver_and_the_committed_parent` |
| `run_rsix.run_generation` | same | same | **ENFORCED.** `governance` is a required argument; the parent must be the committed one | same, and `test_real_loop.py::test_small_loop_runs_to_the_end` |
| `run_rsix.adopt` | no | `propose_adoption`, then `commit_adoption` | **ENFORCED.** Without approval the parent stays | `test_denied_adoption_keeps_the_incumbent` |
| `run_rsix.py recover` | no | no | **ENFORCED.** Never repeats or commits | `test_real_loop.py::test_kill_the_whole_run_and_recover` |
| `evaluator.evaluate_mechanism` | yes | no | **ENFORCED.** No switch turns it off | `test_no_approval_no_execution`, `test_unregistered_approval_is_refused`, `test_task_content_is_bound` |
| `evaluator.solve_task`, `evaluate_policy` without approver | refused for programs | no | **ENFORCED** | `test_direct_solver_and_policy_search_refuse_programs` |
| Candidate generation and validation | never; syntax check only | no | **ENFORCED** | `test_candidate_never_runs_in_the_calling_process` |
| `ledger.initialize` (first configuration) | no | version 0 | **ENFORCED.** Needs its own approval | `test_adoption_rules.py::test_first_configuration_needs_its_own_approval` |
| Plain SQL on the ledger file | no | refused | **ENFORCED** while the triggers exist | `test_adoption_rules.py::test_database_refuses_forbidden_transitions` |
| `run_campaign2.py`, `run_campaign3.py` | refused | write only their own historical folders | **ENFORCED** for programs; they never touch the ledger | `test_historical_campaign_scripts_cannot_run_programs` |
| `run_campaign4_dev.py`, `run_campaign4b_dev.py`, `run_campaign4_dev_pilot.py`, `experiments/campaign4/…pilot.py` | same evaluator, so refused | same | **PARTIAL.** Same code path, no test of their own | none |
| `verification/security/run_adversarial_matrix.py` | same evaluator, so refused without approval | no | **PARTIAL.** Its published 56-case result is historical and was not rerun or changed | none |
| `verification/first_campaign_code/`, `experiments/baseline_snapshot/code/` | **yes, in the calling process** | write their own output only | **OPEN, by design.** Frozen code that reproduces the published first campaign. It runs only its own known programs and does not touch the ledger | none |
| `launch.execute` called directly from Python | **yes, in the sandbox** | no | **OPEN.** The caller supplies the approval check. Python cannot protect itself from code in its own process. The result has no approval, so the ledger refuses it | `test_adoption_rules.py::test_unverified_or_refused_receipt` |
| `improver/invention_engine/worker.py` started from a shell | only inside its own sandbox set-up | no | **OPEN.** Whoever has the shell can run Python anyway. No receipt reaches the ledger | none |
| GitHub workflows | the new job uses `--approver local-dev` | in a temporary folder | **ENFORCED,** self-approved | the job itself |

Not in this repository, so not covered: a CAIN decision service, MCPGate, ClawX, a network API.

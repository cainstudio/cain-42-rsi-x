# Governance: what is separated, what is not

Assessment by the project itself, 25 December 2026. Nobody outside CAIN has tested this.

| Role | Has its own key | Has its own process | Has its own machine | What it can do alone |
|---|---|---|---|---|
| Running the experiment | none | yes | no | Propose. It cannot start a program or adopt anything without an approval |
| Approver | yes | yes | **no** | Approve bad work, or refuse |
| Exam | none | same program as the run | **no** | Nothing: its tasks follow from a seed drawn after the candidate is fixed, and every score can be repeated |
| Witness | yes | yes | **no** | Refuse; sign a false entry only if its machine is controlled |
| Checking the evidence | none | separate programs, no shared code with the ledger | anyone can run it | Nothing |

**The open point is the machine.** Whoever administers it can replace the program, the keys and the witness together. In the recorded run the approver also signed whatever it was asked. That run shows that the mechanism works, not that somebody independent agreed.

## What an independent witness needs

The program exists (`scripts/witness.py`, no shared code with RSI-X) and is reached through one command, so no code has to change:

1. A machine and an account that the operator of RSI-X does not administer.
2. A key made there and never copied; only `witness.pub` is handed over, through another channel than the ledger.
3. Its log on storage that only accepts additions, with the newest hash published at a place the operator cannot edit.
4. `RSIX_WITNESS_COMMAND` set to a login that may run only `witness.py serve-one`.
5. A named person who is answerable for it and is not the approver.

Until a person has been named for 1 and 5, approvals and witnessing stay **not independent**.

## Attacks tested

Each is an automatic test that runs in CI on every push.

| Attack | Result | Test |
|---|---|---|
| Forged or altered search policy | Refused by the ledger | `test_meta_engine.py: test_false_policies_are_refused_by_the_ledger` |
| Wrong parent, wrong generation | Refused by the ledger | same; `test_lineages.py: test_a_rewritten_chain_with_a_false_parent_is_found` |
| Altered inherited knowledge | Refused, or found by the offline check | `test_meta_engine.py: test_knowledge_carries_only_what_it_should`, `test_generations_run_are_verified_and_replayed` |
| Approval used twice, or by several processes at once | One start, all others refused | `test_campaigns.py: test_two_processes_cannot_use_one_approval` |
| Approval for another state of the ledger | Refused, nothing started | `test_campaigns.py: test_an_approval_is_stale_when_the_ledger_has_moved`, `test_a_change_between_approval_and_start_is_noticed` |
| Valid signature of somebody who is not the named approver | Refused | `test_campaigns.py: test_a_test_key_is_not_the_named_approver` |
| Adoption without approval | Refused | `test_stage33_adversarial.py: test_unauthorized_state_mutation` |
| Ledger cut, put back or replaced | Refused with the last hash or the witness | `test_stage33_adversarial.py: test_ledger_truncation, test_ledger_rollback, test_ledger_replacement` |
| Candidate exchanged after the exam | Refused | `test_stage33_adversarial.py: test_substitution` |
| Exam repeated until it passes | Second exam refused by the witness | `test_stage33_adversarial.py: test_unlimited_exams` |
| Missing, repeated or reordered generations | Found | `test_recursion_audit.py: test_damage_is_found` |
| Program approves itself | Refused outside small rehearsals | `test_campaigns.py: test_freezing_and_asking_are_not_permission_and_nobody_approves_themselves` |

## Defects found in this stage and fixed

- An approval for a campaign did not name the state of the ledger. It now holds for exactly one, checked in the same transaction that uses it up.
- A signed rehearsal failed with `production_needs_expected_head`. The refusal was right: the ledger was reopened without its last hash. The campaign manager now has to be given that hash; the check was not loosened.
- The receipt checker accepted a score without the rows behind it, a score of infinity, and a policy text that did not match its hash. An automatic code review of pull request 12 reported this, and we reproduced it. The ledger itself refused the first two when adopting, so no recorded adoption is affected.
- The older attack matrix reported 56 of 56, but later changes had made parts of it empty: eight protocol cases and most runtime cases never reached the worker, and its two harmless controls failed when it was run again. It now has to prove that the worker was reached. Two "attacks" (a 10 MB string and one large power) turned out to be harmless and to finish within the limits; it now says so.

- An approval names a commit, but the campaign manager did not notice changed program files. It now refuses to start if any program differs from the commit.

- Experiment scripts could start without any approval. Every script under `experiments/`, `evidence/` and `run_campaign*.py` that loads the package is now refused unless a signed approval names exactly this script, its arguments, the commit and the state of the ledger. Each approval works once; the receipt holds the exit code and the hash of every file written in the repository. Programs that only read or repeat stored results stay free. The owner approved this change on 25 December 2026, for the branch of pull request 12. Tests use the real start command: `test_script_approval.py`.

## Known and not fixed

- **Results of Stage 20.33 made before this check have no recorded approval** (explore-A, recursion, self-application, explore-arms). They adopted nothing. No approval is written for them afterwards.
- Six frozen files are outside the check for scripts, each with its reason in `improver/governance/entry.py` (`NOT_COVERED`). Two of them, from Campaigns 4B and 4C, can still start work on a machine that has their old package folder. Both did so once while this check was being tested; one was stopped, the other wrote its stored result again, byte for byte.
- The check stops ordinary starts. It does not stop the administrator of the machine, who can change it or call the functions from other code.
- The early selector `improver/adaptive_selection/selector.py` rounds counts but not rewards when it passes on old evidence, which pulls inherited averages down. It belongs to the published first campaigns, whose results must stay repeatable, so it is recorded here and not changed. The engines of Stage 20.33 do not use it.

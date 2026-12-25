# Stage 20.31 engineering report

## Result

The existing RSI-X loop now separates a verified execution from permission to adopt. The local SQLite transaction binds a registered, consumed execution authorization to the exact persisted receipt, and consumes a distinct adoption approval in the same transaction that stores the adopted configuration. The previous hash-only writer has been retired, without deleting or upgrading legacy rows. If the process dies after consuming an execution authorization but before saving a receipt, the outcome remains unknown. **This is not exactly-once execution.**

Starting point: `stage20.30-authorization-adoption-closure` at `ef13f17f393451ff49a1d6808c930670494ffbdd`, a descendant of `ca33329`, `63d315d`, and the verified Stage 20.29 docs tip `7ee676c`. The older report's `96d2dab` was not resolved. GitHub confirmed the baseline with [verification 51721547087](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51721547087), [registry 51721547055](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51721547055), and [hardening 51721547172](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51721547172). These are not release CI results. Release branch: `stage20.31-atomic-adoption`. Identify the exact release with `git rev-parse HEAD`, compare it to GitHub, and select Actions by that SHA; the report does not self-pin its containing Git commit.

See the [state machine and recovery specification](../../../docs/adoption-transaction.md) and [checkpoint reconciliation](STAGE20_31_CHECKPOINT_RECONCILIATION.md). To list the exact changed files use `git diff --name-status ef13f17f393451ff49a1d6808c930670494ffbdd HEAD`; the release SHA256 manifest covers the new evidence and implementation.

## Enforcement inventory

| Entry point | Result |
|---|---|
| `run_rsix.py run`, `run_generation` discovery, incumbent, holdout and sealed reporting | Programs delegate to the same evaluator gate. The runner issues permissions only in explicit local development. Approving adoption uses the verified holdout receipt; no standalone consumption, old flags, alternate database, or synthesized hash authorizes adoption. |
| `evaluate_mechanism`, `evaluate_policy`, `solve_task` | Program evaluation requires a registered scope-valid authorization. `solve_task` rejects programs; `evaluate_policy` does not implicitly grant program authorization. Built-in parameter strategies can be evaluated as controls, but cannot commit parameter or policy changes through the program receipt transaction. |
| `commit-adoption`, `AdoptionLedger`, `AuthorizationLedger.commit_adoption` | Same ledger and receipt binding. Hash-only API retired. Recovery readers verify the binding without rerunning the candidate; reports/configuration files are derived. |
| Lower-level worker CLI, worker/launcher functions, sandbox helpers | Default direct worker command rejects before reading input. The evaluator launcher does not downgrade when Bubblewrap is absent. Low-level functions in the same trusted interpreter and standalone host invocation are not an independently enforced authorization domain. |
| Historical snapshots and experiments, direct file writes | Not governed runtime entry points. Never use as production launchers or authoritative adopted state. Untrusted filesystem writers are outside this threat model. |

## Process and corruption evidence

| Scenario | Expected and observed assertion | Reproduction / limit |
|---|---|---|
| Concurrent consume of one execution permission | One consumed and one rejected | `test_process_concurrency.py`; separate OS processes |
| Same approval, two approvals for one receipt, distinct receipts for one candidate, competing candidates for one generation | One commit and one rejection; both retries reject; durable winner unchanged | `test_adoption_transaction.py::test_adoption_race_and_retry`; process barrier; first valid commit wins |
| Receipt replay with a different run ID | Reject across processes; second approval not consumed | `test_replayed_receipt_is_rejected_in_another_run`; one database |
| Kill immediately after consumption, at worker entry, or just before receipt persistence | `OUTCOME_UNKNOWN`; old permission cannot launch again | `test_interrupted_execution_is_not_replayed`; process-kill with a worker fixture |
| Kill after persistence, before verification | `RECEIPT_PERSISTED`; verify on restart without re-executing | Same test, `before-verify` |
| Kill after verification, before any adoption approval | `VERIFIED` receipt and no adoption; no execution retry | Same test, `after-verify` |
| Kill after insert before transaction commit, or after commit before response | Before: no adoption and approval still issued; competing retry commits once. After: adoption readable and both retries rejected | `test_killed_adoption_recovers_without_double_commit`; actual SQLite transaction and OS process termination |
| Task, receipt, candidate, generation, config and stored-record substitution; expiry/revocation; invalid production authority | Reject with no committed adoption, or refuse to read corrupted state | Transaction suite and original authorization/receipt tests; no independently signed runtime evidence |
| Live benign candidate | Real Bubblewrap worker, reported UID/GID and seccomp; local verification and separate approval | Opt-in `test_live_benign_program_receipt_and_adoption`; not a live attack matrix or external isolation attestation |

## Reproduce from a separate clone

Local development run: `RSIX_TEST_LIVE_WORKER=1 python3 -m pytest -q tests` reported `62 passed`, including the benign real-worker transaction. The historical adversarial campaign was not rerun.

Use the full release SHA, fetch history (do not use a shallow clone), and detach at that SHA. Install `pytest` in a local environment if missing. The live test additionally needs Linux, Bubblewrap, usable namespaces, and the worker's seccomp support.

```sh
python3 -m pytest -q tests
RSIX_TEST_LIVE_WORKER=1 python3 -m pytest -q tests
python3 -m unittest discover -s verification -p 'test_*.py'
python3 evidence/validate_registry.py
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
python3 verification/verify_release.py --manifest-sha256 "$(sha256sum verification/SHA256SUMS.txt | cut -d' ' -f1)"
```

For the last command, compare the manifest digest to the separately supplied published digest first; a digest calculated from the same directory alone is not an external pin. The offline evidence verifier checks stored hashes, lineage, recorded results, and static candidate screening without running archived candidate code. Add `--adoption-ledger PATH --run-id ID --generation N` to check a local committed transaction read-only. Registry validation reads artifact bytes at their declared revisions. Neither check authenticates an approver or establishes that an unsigned receipt came from another host.

Local recovery: `RSIX_AUTHORITY=local-development python3 run_rsix.py commit-adoption --ledger PATH --proposal FILE --authorization FILE` consumes a **previously registered** separate approval whose `task_spec_sha256` is the canonical SHA256 of the entire proposal; use the approved candidate, task-derived proposal, policy, repo, commit and lineage. After ambiguous confirmation use `python3 run_rsix.py read-adoption --ledger PATH --run-id ID --generation N` with the same local-development setting. Do not regenerate the receipt to recover an adoption.

## Claims and next bottleneck

| Status | Scope |
|---|---|
| DONE, implemented and tested locally | Atomic local adoption, full receipt binding, approval separation, program path production denial, and the process-race/crash points above. |
| PARTIAL | CLI and generation enforcement cover the supported case; raw worker authority and a protected production boundary remain open. No automatic reconstruction of generation reports after a committed adoption. |
| OPEN | Trusted external authorization, worker-side authority verification, full checkpoint launch/interface migration, concrete crash tests for in-flight real workers and further recovery interruptions, stronger runtime attestation, publication/CI evidence for the final revision as separately verified. |
| Not established | AGI, scientific RSI, Level E, independent security audit of this increment, or external approval. Independent external scientific replications: **0**. GitHub Pages and Google statuses not evaluated. |

The research change is to exclude denied or failed evaluations from selection updates rather than treat fallback scores as scientific observations. The regression checks that denied candidates don't advance. No performance gain is claimed. Next, prioritize a preregistered failure-aware ranking experiment on fresh tasks: equal candidate and oracle budgets, matched random/frozen/human controls, count failures separately, and measure successful holdout yield and calibration before testing generational transfer. In parallel, move worker authorization into a boundary that does not trust caller-controlled host process state.

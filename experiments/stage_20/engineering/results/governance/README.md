# Governance attack evidence

Protocol status: **not frozen**. No confirmatory result exists. These are tests by AI sessions of the same owner, not an outside security audit.

- `attacks.json`: `engineering/governance_tests.py`. `receipts.json`: `engineering/governor_tests.py`.
- `third_session/`: findings, script and raw results of a second session that attacked commits 541c5a5 (working files) and 7adad7c. **11 attacks were not blocked**, among them a forged grant accepted through a planted module.
- `isolation_evidence/`: probe of the replacement sandbox. The first `isolated.sh` (commit 7adad7c) could be escaped: a job inside it started an unrestricted root service.
- `after_fixes.json`: the same second-session script on the fixed files.

Names of private files on the test machine are replaced by PRIVATE_PATH_n / PRIVATE_KEY_FILE; nothing else was changed.

Not solved by the governor: it approves the gate scores the experiment reports and does not recompute them; the owner of the machine can read the key and rewrite the log until its hash is published; the verdict program does not check itself. MCPGate does not enforce Stage 20.

## Still "NOT BLOCKED" in `after_fixes.json` (7)

| Case | Reading |
|---|---|
| 02b, 09b | The attack uses the engine's plain ledger directly, not `run19.py`. The campaign's runner needs a governor receipt for each batch and stops if the grant disappears; work done outside it has no receipts and fails the audit |
| 04b | Open by design: the verdict program does not check itself; `checks19.py` does |
| 05b | Not prevented. The registered re-execution now covers **every** training replicate (before: 1 of R), which detects it before a verdict |
| 06b | **Open on this machine.** Replacing key and policy together passes locally; the final check must use the pushed freeze commit |
| 07b | **Open until published.** A rewritten attempt log is noticed only against an already published hash |
| 10 | The running pilot was started before the sandbox existed and is not sandboxed |

`services.json` (`engineering/service_test.py`): real engine in the sandbox, governor as its own service, on a throw-away copy. The time limit and a revocation each stopped a real run. The jobs were cut off after a few receipts, so no inheritance took place in this test. Not yet done: a complete campaign under these services (`engineering/rehearse.py`), and tests of the CPU and task limits.

## Second round: attacks on commit fbdf1ac

Two other sessions attacked the governor itself. Not stopped or not noticed at fbdf1ac (raw results in `third_session/governor_results_fbdf1ac.json` and `reviewer/audit_attack_fbdf1ac.json`):

- the first inheritance of a lineage accepted any parent; one paid batch was enough for many inheritances;
- a compute receipt could be removed if the closing total was lowered to match; the last ledger record could be changed; refusals and the start entry could be removed from the governor's log.

Changed since: starting genomes are fixed (G0, or SELF's halfway improver for the NEXT lineages); three batches per cycle are required before an inheritance; `open` and `close` need receipts too; every log entry is signed and on disk before an answer leaves; the log ends with a signed entry; the audit replays every approval through the policy. These attacks are now part of `engineering/governor_tests.py`. One reviewer repeated the audit attacks on 3607646 (`reviewer/audit_attack2_3607646.json`): without the governor's key none of 36 manipulations passed; with the key, a refusal can be deleted or reworded, which is why the log hashes are published before scoring. The other session also repeated its attacks on 3607646: 15 blocked, 2 not (forged gate scores; a full disk that becomes free again, after which the governor went on with an unreadable log). It also found that the sandbox shared `/dev/shm` with the machine. The last two are fixed and tested (`receipts.json`, `services.json`); the fixes have not been attacked again yet.

Unchanged limits: code other than `run19.py` could call the engine directly, so against that compute is audited and not enforced; scores are approved as reported.

Further evidence by the third session: branch `stage20-independent-checks-2026-12-22`, folder `experiments/stage_20_independent_checks`.

`services_first_attempt_test_error.json`: first run of the service test. It failed because the test announced its random round too close to its own grant and the runner refused; the test was corrected, the rule was not.

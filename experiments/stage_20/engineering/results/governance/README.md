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
| 05b | **Open.** Forged gate scores with recomputed hashes are found only if that replicate is re-executed (chance 1/R) |
| 06b | **Open on this machine.** Replacing key and policy together passes locally; the final check must use the pushed freeze commit |
| 07b | **Open until published.** A rewritten attempt log is noticed only against an already published hash |
| 10 | The running pilot was started before the sandbox existed and is not sandboxed |

Not yet done: a run of the real engine with `governor20.py` inside its own service and the experiment inside `isolated.sh`; the CPU, task and time limits have not been tested.

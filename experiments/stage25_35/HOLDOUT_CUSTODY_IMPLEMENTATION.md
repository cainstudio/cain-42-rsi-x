# Holdout custody implementation

**Status: working prototype with fixture data. Not independent custody.**

| Part | File |
|---|---|
| Custodian service, sealing, recovery, release, backup | `independent_eval/custodian.py` |
| Witness service (log hashes only) | `independent_eval/witness.py` |
| Grants and revocations (Ed25519) | `independent_eval/grants.py` |
| Layout, uids and process start | `independent_eval/deployment.py` |
| Post-release checks | `independent_eval/verify_release.py`, `independent_eval/replay.py` |

## Data sets

| Split | Protection | Sessions |
|---|---|---|
| Development | None; public salts, use freely | unlimited |
| Calibration | Custodian only | 3 in the fixture |
| Confirmatory | Custodian only | 1 |
| Transfer | Custodian only, different task families | 1 |

Each split has its own salt and observation key.

## Life cycle

1. **Seal.** The custodian creates the tasks and publishes a Merkle root, per-task commitments, and commitments to the salt and observation key.
2. **Authorize.** The authority signs a grant naming the split, registry hash, evaluator code hash, rules hash, dataset root and seeds.
3. **Open.** The custodian recomputes each hash, writes the consumption to the log and the witness, then opens the session.
4. **Evaluate.** The executor asks for observations one at a time. Labels are never sent to it.
5. **Close.** The custodian compares outputs with its own expected list and records any gap.
6. **Score.** Each scorer needs its own grant to read labels, and only after the session is closed.
7. **Release.** Allowed once the split has no sessions left and a signed analysis exists. `verify_release` then recomputes commitments, tasks, observations and scores. `replay` re-runs the candidates.

## Failure behaviour

- The service stops if the witness is unreachable.
- It refuses to start on a corrupt, truncated or diverging log, or on edited data.
- A session open at a crash becomes INTERRUPTED with recovery class UNKNOWN. Its grant and its use of the split stay spent.
- Sessions use the Stage 25.23 execution-state table. Only the custodian marks one COMPLETED, after its own completeness check.

## Verify

```bash
sudo python3 -B -m independent_eval.demo
sudo python3 -B -m tests.independent_eval.run_suite --only A01,A02,A16,A17,A18,A23,A24
```

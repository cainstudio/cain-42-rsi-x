# Mission 007 and 008: every governed run gets a manifest, and no numbers come from copied engines

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · SECOND-ORDER RSI: NOT ESTABLISHED · INDEPENDENT SCIENTIFIC REPLICATIONS: 0**

26 December 2026. Builds on `research/mission_006`. The project's own tests, not checked by anyone outside. No new experiment was run.

## What is new

- **Manifest after each run.** `scripts/campaign_run.py` writes `experiment_manifest.json`: source, limits, counted evaluations, reported results, measured compute. A value nobody recorded is marked `unavailable`.
- **It can be checked.** `verification/experiment_manifest.py` works the manifest out again from the signed evidence and compares every field, except `measured`.
- **Each run gets a decision:** `REQUIRES_REVIEW`, `INVALID_EXPERIMENT` or `BLOCKED_AUTHORIZATION`. Never "accepted": this code has no signed adoption and cannot judge the controls.
- **The two frozen engine copies are out of reach in a governed run.** They cannot be the target and are missing from the folder in which the program runs. Before this, an approved program could take numbers from them and still get a clean receipt.
- **A run in which nothing was counted is no evidence.**

## Check it

```bash
python3 -B -m pytest -q tests/authorization_v2/test_experiment_manifest.py   # 20 passed
python3 -B scripts/check_execution_paths.py                                  # 144 program files, all listed
bash quick_verify.sh --commit "$(git rev-parse HEAD)"                        # 4 of 4
```

## Still open

- **Mixed numbers.** An approved program that has some work counted and invents the rest, or takes an old engine out of the Git history, gets `REQUIRES_REVIEW`. Only reading the program finds that.
- **Outside the launcher** the two copies still calculate. They get no receipt.
- **`reported` and `measured` can be wrong from the start.** Repeat the run to know.
- **A frozen analysis plan has no place in protocol v2,** so equal compute and controls are judged by people.
- **No campaign can start here:** nobody is listed as approver or witness.
- The engine of PR 12 is on another branch and does not use this gate.

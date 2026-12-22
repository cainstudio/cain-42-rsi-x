# For a later outside auditor

No outside audit has taken place or been arranged. This lists what is to be kept and published so that the work can be repeated without the machine it ran on. Items appear only once they exist; nothing below is evidence yet.

| Item | Where |
|---|---|
| Frozen protocol, grant, both public keys | freeze commit: `PREREGISTRATION.md`, `prereg.json`, `grant.json` |
| Announcements made before the values they fix | `FINAL_ROUND.json`, `FINAL_GOVERNOR.json`, with their push order |
| Both drand records (round, value, BLS signature) | `results/train/train_beacon.json`, `results/final/beacon.json` |
| All training and final ledgers, set-aside `failed_*` ledgers included | `results/train/`, `results/final/` |
| Attempt logs and governor logs with receipts and refusals | `attempts.jsonl`, `results/governor/` |
| Every scored row | `results/final/rows.jsonl.gz` |
| Compute records | `resources_*.json` |
| Compiler, Python and library versions | `ENVIRONMENT.json` |

An auditor should take the public keys from the pushed freeze commit, not from a later file, and should know that the signing key, the governor's key and the experiment were on one machine under one owner.

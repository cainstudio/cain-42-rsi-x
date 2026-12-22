# External replication package

**Status: 0 external replications received.** Running this on another machine by us, or by another Claude session, does not count.

## Who qualifies
A person or group with no employment, funding or ownership link to FIRME AI, who runs the work without our help beyond this public repository and publishes their own result, positive or negative.

## Three levels
| Level | What you do | What it shows |
|---|---|---|
| 1 Recalculation | re-score every published row and recompute every verdict from raw data | our arithmetic is right |
| 2 Re-execution | re-run training replicates and held-out families from the recorded seeds, compare byte for byte | our records come from this code |
| 3 Replication | choose **your own seed string and your own held-out key**, run the whole protocol, apply the frozen rules | the finding holds beyond our draw. **Only this level counts as external replication** |

For level 3 we recommend that you write your own analysis from `PREREGISTRATION.md`, `STATISTICS.md` and `SPEC.md` before opening ours, and register your plan publicly first.

## Requirements
x86-64 Linux, gcc, Python 3.12 or later. No GPU, no network during runs, no language model. Commands: `../REPRODUCE.md`. The measured compute is in `../results/` once the campaign has run.

## Report back
Open an issue in this repository with: who you are and your independence statement, commit used, machine and compiler, your seed and key and when you fixed them, raw rows or a link, your verdict for each criterion in `PREREGISTRATION.md` section H, and every deviation or problem. We will link your report unedited, also if it contradicts ours.

## Known weak points worth attacking
* One synthetic problem type with headroom, chosen from 11 by a screen. Its feedback fades with use while the scored quality does not.
* The test cannot see rare large losses (`STATISTICS.md`, Limits).
* The menu of what the engine may change was written by its author.
* All existing checks were made by sessions of the same AI model for the same owner.

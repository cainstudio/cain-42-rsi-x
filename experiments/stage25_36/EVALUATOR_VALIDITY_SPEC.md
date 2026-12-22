# What makes an evaluation valid

Applies to `independent_eval/`, scoring rules 1.1.0.

| Rule | How it is enforced |
|---|---|
| **No observation, no credit** | The custodian marks a run `NO_VALID_OBSERVATION`, worth 0, unless the chosen arm was observed in that run. Both scorers check this again from the raw observations |
| **Observations come from the custodian** | It generates and records them. Observations claimed by a candidate or executor are ignored or rejected |
| **Each observation counts once** | Exactly one record per run, matching the logged hash and count, within budget. Otherwise both scorers refuse |
| **Success means doing the task** | The score is the hidden quality of the chosen arm. Passing a validator earns nothing |
| **Failures count** | Crash, timeout, invalid output and missing evidence all score 0 and are reported |
| **Nothing is dropped** | A run that was never committed makes the whole session invalid |
| **Raw records are kept** | Every observation is stored and published on release |
| **Reproducible** | After release, scores are recomputed, observations regenerated and candidates run again |

## A choice that needs review

The arm must have been observed itself. A strategy that sees only bad arms and then picks an unseen one gets 0, although that guess can be sensible. The rule is strict so that every credited result has direct evidence behind it. Statistical reviewers should confirm it before any preregistration is frozen.

A candidate can still observe one arm and choose it. That earns the arm's real quality, which is low on average.

## What this does not show

The evaluator is valid for the attacks tested, on fixture data. One author wrote it, including both scorers. It has not been reviewed from outside, and it does not make the scientific endpoint valid.

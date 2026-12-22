# Evaluator implementation

| Part | File |
|---|---|
| Intake, blinding, duplicates, unblinding | `independent_eval/registrar.py` |
| Sandbox for one candidate run | `independent_eval/sandbox.py` |
| Relay between candidate and custodian | `independent_eval/executor.py` |
| Frozen rules | `independent_eval/SCORING_RULES.json` |
| Scorers | `independent_eval/scorer_a.py` (floats), `independent_eval/scorer_b.py` (exact fractions) |
| Adjudication | `independent_eval/adjudicator.py` |
| Analysis | `independent_eval/analyst.py` |

- **Raw records.** The custodian stores every observation. The executor, scorers, adjudicator and analyst each publish one signed file per session that cannot be overwritten through the normal write path.
- **Invalid, crashed or late output** scores zero and is reported by status.
- **A run that was never committed** makes the whole session INVALID with no summary statistics.
- **Rejected submissions** stay in the registry with a reason and file hash.
- **Same solver.** Parameter-style candidates run the repository's own solver code, sent into the sandbox as text.
- **Common random numbers.** Observations depend on task, seed, arm and pull number, not on the candidate, so comparisons between candidates are truly paired.

**Changed from the legacy evaluator:** a crashing program used to get a random arm; here it gets zero. A preregistration must state which rule its endpoint uses. Old and new scores are not comparable.

**Not built:** connecting the improver's own search loop to calibration sessions, the confirmatory statistics, and any live mode.

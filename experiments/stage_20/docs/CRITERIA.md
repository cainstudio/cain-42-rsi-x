# The owner's closure criteria, and the test that decides each one

Written before any arm had been scored on held-out-style families. Development gains of pilots 5 and 7 had been seen (`EXPOSURE.md`). `closure19.py` and `matrix20.py` compute the outcome; this table only explains it. The common rule for every contrast (0.0035 minimum effect, 99% interval, Holm, crossed random effects, missing data, fixed sample) is in `PREREGISTRATION.md` section H and `STATISTICS.md`.

| # | Criterion | Decided by | Not covered |
|---|---|---|---|
| 1 | Actual self-modification | SELF runs on its own last adopted genome, checked by controller and parent hashes in every cycle | it changes settings, formulas and program fragments, not its source code |
| 2 | Functional improvements discovered | `ABL library`, `ABL scrambled`, novelty rule in two implementations | mechanisms outside the author's menu |
| 3 | Gains under protected evaluation | P1 on families that do not exist until after training is pushed | |
| 4 | Generalisation | T2, T3, T4, T5 | real-world tasks: NOT TESTABLE here |
| 5 | Causal contribution of inherited parts | six `ABL` removals, scrambled library as sham control, `MECH` arms | ablations change the finished improver, they do not replay history; `MECH` arms do |
| 6 | The improver improves | P1, P2, C − H, C − H2, C − H3 | no human expert has designed a baseline |
| 7 | Earlier and later improvers, identical targets, equal budgets | level 1 and level 2 tables above | level 2 has two starting targets: G0 and the halfway improver |
| 8 | Midpoint beats G0 | `TM-T0`, `N4-N0`; `QUARTER 1`, `QUARTER 2` | |
| 9 | Final beats midpoint | `TS-TM`, `N8-N4`; `LATE` | |
| 10 | Later improvements enabled by the better improver | P3 (SELF − FROZEN), C − FD, 4% rule | |
| 11 | Loop repeated, variability reported | R complete independent reruns; replicate table, leave-one-out | same development families in every rerun |
| 12 | Resource accounting | `compute_ok` in `checks19.py`; rejected candidates and validation count inside T; process table in the lineage report | CPU time of pilots is logged, not matched |
| 12b | No hidden retries, seeds not chosen | `attempts.jsonl` checks, `training_salt_from_frozen_beacon_round` | a run made on another machine and never mentioned cannot be excluded by any log |
| 13 | Independent raw-data rescoring | blind scorer on every row, 0 mismatches | the search itself has no second implementation |
| 14 | Statistical criteria | `statistics_audit/run_all.py` on the frozen commit | rare large losses |
| 15 | Negative results public | ledgers hold every rejected candidate; superseded pilots and `engineering/FAILURES.md` are published | |

| 16 | Governed at every step | `engineering/governance_tests.py`, `isolated.sh`, `integrity` in `checks19.py` | key held by the project; MCPGate not involved; adoptions authorised as a class, not one by one |

External replication is a further condition for full closure and cannot be met inside the project.

## What was changed when
All design changes, including H2, H3, the next-improver test (level 2b), the training salt from a public random value and the definitions in section H, were made before any pilot 7 score existed. Partial development gains of pilot 5 had been seen by then: see `EXPOSURE.md` for the full record. Pilots 1 to 3 on the old families did inform the design, as described in `engineering/FAILURES.md`. Changes made after pilot 7 scores will be listed here with their reason.

## Considered and left out of Stage 20
An archive of several improver lineages, revision of earlier retained ideas, and an extensible vocabulary may make the search stronger. Adding them now would be a new treatment needing its own pilot. They are the first candidates for the next experiment, in particular if P3 or `TS-TM` fails.

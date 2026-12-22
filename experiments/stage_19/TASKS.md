# Stage 19 task ledger

| Step | State | Evidence or dependency |
|---|---|---|
| Engineering qualification | done, 42/42; analyzer warnings reviewed | `engineering/` |
| Statistics: unit, SciPy reference, contrast registry, missing data | done | `statistics_audit/` |
| Calibration of the decision rule | v1 failed, v2 passes at R = 10; rerun at the final R pending | `statistics_audit/results/` |
| Second validation by a peer session | done for statistics and scoring | `independent/second_validation/` |
| Verdict logic and its adversarial tests | done, 30/30 | `closure19.py`, `statistics_audit/closure_tests.py` |
| Pilot, 4 replicates | running | `development/` |
| Replicate count | waits for the pilot | `development/REPLICATE_RULE.md` |
| Freeze, grant, push | waits for the replicate count and calibration at that count | |
| Training, push | after the freeze | |
| Beacon round | value does not exist yet; announced after training | |
| Held-out evaluation, recalculation, verdicts | after the beacon | |
| Manifest, push, fresh anonymous clone | last technical step | |
| READMEs and investor portal | after the clone check; changes to main need the owner's go-ahead | |
| External replication | needs an unrelated party | |

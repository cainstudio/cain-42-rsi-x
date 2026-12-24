# Published files the two campaigns do not regenerate

`verification/reexecute.py` regenerates 200 of the 450 published output files. The other 250 are outside that claim. They are protected against changes after publication by `quick_verify.sh`, but **a rerun of the two campaigns does not confirm their contents**.

| Files | Where | What they are |
|---:|---|---|
| 135 | `experiments/baseline_snapshot` | Copy of the first campaign, with later-changed code (see `first_campaign_code/README.md`) |
| 84 | `experiments/higher_order_protocol_2026-12-20` | Five repeats of a later experiment. Its result was known before its preregistration |
| 20 | `experiments/higher_order_rerun_2026-12-20` | The later experiment itself, exploratory |
| 5 | `experiments/second_order_correction_2026-12-23` | CAIN's correction of the second-order results |
| 1 | `experiments/ps1_objective_repair` | Recorded result of an earlier repair |
| 1 | `results/statistics/plateau_diagnosis.json` | Recorded diagnosis |
| 4 | `inventions/INVENTION_PROVENANCE.md` and three files in `reports/` | Written by hand |

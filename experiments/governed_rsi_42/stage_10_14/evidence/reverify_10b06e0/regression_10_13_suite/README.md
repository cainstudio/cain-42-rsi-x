# Stage 10.13 suite re-run as regression on 10b06e0

- Command: `experiments/governed_rsi_42/stage_10_13/run_evidence_campaign.sh <out>` at commit 10b06e0. The tree was clean before and after.
- Result: every component exit code is 0 except `campaign4f6/test_real_runner_block.py` (6/8). Its log is identical (timings removed) to the Stage 10.13 evidence run `final_7abde09`, so the failure is pre-existing and unchanged.
- The large per-run directories (30 MB) are not included. They are reproducible with the command above.

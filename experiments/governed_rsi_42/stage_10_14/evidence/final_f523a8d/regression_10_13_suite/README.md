# Stage 10.13 suite re-run as regression on final Stage 10.14 code

- Command: `experiments/governed_rsi_42/stage_10_13/run_evidence_campaign.sh <out>` at commit 245ee2d (clean tree before and after; `tree_still_clean_after_campaign = 0`).
- Scope: deadlock before/after, authorization before/after, recovery-vs-replay, 3 in-process crash/restarts, tamper ×3, 28 negative tests, the 10.13 publisher self-test and the 10 legacy regression tests.
- Result: every component exit code is 0 except `campaign4f6/test_real_runner_block.py` (6/8). Its log is byte-identical (timings removed) to the Stage 10.13 evidence run `final_7abde09`, so the failure is pre-existing and not introduced here.
- Attempt 1 (at e1f81c3) is **invalid**: the agent edited `test_publish14.py` while it ran, which made `tree_still_clean_after_campaign = 1`. That file is not used by the 10.13 suite, but attempt 1 is not counted. Only its status file is kept (`attempt1_INVALID_CAMPAIGN_STATUS.json`).
- The large per-run directories of this suite are not included (30 MB). They are reproducible with the command above.

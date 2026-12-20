# Campaign 4C Instrumentation Spec

## Required per-candidate record
candidate_id, parent, lineage, generation, config hash, mutation/operator, operator-selection history, hypothesis, dev task exposure, screening observations/mean/uncertainty, eval budget consumed, finalist decision, rejection/promotion rationale, fresh-holdout observations, baseline-relative, random-relative, cross-domain, regressions, final disposition.

## Implemented in this dev run (partial)
- run_id/trial/method/candidate_id
- baseline_hold_mean, screen_mean, confirm_mean, fresh_holdout_mean
- delta_vs_baseline, winners_curse_gap (screen-holdout)
- promotion_decision, total_episode_evals, budget_matched, use_all_seeds, disposition

## Not yet fully instrumented (gaps)
- operator-selection history per mutation
- per-episode raw observations (stored in some runs, not all unified)
- cross-domain performance per candidate
- prediction calibration model
- automated leakage checks as executable gate
- immutable event log stream

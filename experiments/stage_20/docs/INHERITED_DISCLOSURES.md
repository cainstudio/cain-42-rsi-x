# Disclosures carried into Stage 19 (historical records are not edited)

**HDA-1 compute ratio.** The preregistration asked for the full-ledger ratio; the published `ops_ratio` uses `eval_ops_total`. Both, recalculated from the published rows by the Stage 18 audit (`experiments/stage_18/benchmark/audit_report_network_from_github_20686cc.json`):

| Salt | Published measure (`eval_ops_total`) | Preregistered measure (`full_ops`) | Limit | Verdict under both |
|---|---|---|---|---|
| A | 1.6767 | 1.8780 | ≤ 3.0 | pass |
| B | 1.6965 | 1.8647 | ≤ 3.0 | pass |

The verdict does not depend on the choice, but the published number was not the preregistered one.

**RSI-X campaign 2: NON-PROSPECTIVE.** `preregistration_campaign2.json` and its result files entered the repository in the same commit, `4d443f3` (2026-12-19). Git gives no evidence that the plan came before the results. Its status is not changed or upgraded here. Stage 19 commits and pushes its protocol before training, and its training records before the final families exist.

**Stage 18 branch.** On branch head `761fb8f` the offline verifier reports 1 error: checksum mismatches for README.md, evaluator.py, run_campaign2.py, run_rsix.py and status.json. It was there before Stage 19 and is not repaired here, because Stage 18 changes were not authorised.

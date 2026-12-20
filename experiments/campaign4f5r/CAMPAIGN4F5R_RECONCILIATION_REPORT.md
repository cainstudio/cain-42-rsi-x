# Campaign 4F.5R Reconciliation Report

## Commit graph (verified)
- 3ee8ee2a445841c860e370f312b120e53aeca7ca (remote campaign4f3-universal-execution-boundary-2026-12-20), parent 6ec5608ba7620892a76e4aff80ae13bc2b0f4cdc.
- d88d4acd9ad8105580f7b5473a0ec6ab16a43f17 (remote campaign4f5-real-runner-enforcement-2026-12-20), parent 83ed563ae72e94b9ab7c2cf9d447f34989bfa5cf.
- Common ancestor: 8b1a7c6f63adc9ddb6603291be18a5bc549e90c5. The two 4F.5 commits are on different lineages (not ancestor/descendant).

## What each commit actually contains
- **3ee8ee2**: modifies `run_campaign4_dev_pilot.py` and `experiments/campaign4b/run_campaign4b_dev.py` to call `experiments/campaign4f3/execution_boundary.guard()`; adds `experiments/campaign4f5/CAMPAIGN4F5_STATUS.json`. The guard allows `development` mode without authorization (returns ok) and only requires auth for protected modes (confirmatory/promotion/inheritance/state_mutation). This is a permissive default for dev compute.
- **d88d4acd**: audit-only report/matrix/inventory; no runner integrations.

## Scorecard reconciliation
- Different starting points and different branches explain conflicting numbers.
- Neither commit establishes universal enforcement.
- 3ee8ee2's 2 "integrated" runners are not protected for default development execution (permissive default). 
- Real-runner runtime bypass tests: 0 shown in either.
- Atomic durable replay protection: not implemented. Trusted key custody: BLOCKED.

## Canonical status
**PARTIAL/BLOCKED. Universal enforcement NOT ESTABLISHED.** No scientific computation run. No historical evidence modified.

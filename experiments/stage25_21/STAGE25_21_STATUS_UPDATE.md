# Stage 25.21 Status Update (partial)

Baseline: 3ae16a1 (verified).

## Authorized campaign executions (governed, disposable copies, dual guards)
- run_campaign2.py: PASS (DONE campaign2, receipt CONSUMED) — Stage 25.19
- run_campaign3.py: PASS (DONE campaign3 after v2 API fix + new receipt; first receipt fail-closed CONSUMED after crash) — Stage 25.20
- experiments/campaign4b/run_campaign4b_dev.py: PASS (completed; receipt CONSUMED) — this session
- experiments/campaign4c/run_campaign4c_dev.py: PARTIAL/INTERRUPTED (execution started earlier but interrupted; receipt CONSUMED, retry blocked fail-closed) — not completed
- run_rsix.py: NOT RUN

## Unauthorized blocking
All 5 blocked with 0 mutation (Stage 25.17).

## Notes
- campaign3 required invention_engine v2 + selector v2 API compatibility fix (committed 3ae16a1).
- Fail-closed receipt consumption observed on interrupted/crashed attempts (campaign3, campaign4c).
- Scientific claims unchanged.

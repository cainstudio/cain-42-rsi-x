# Independent Replication Request (RSI-X pilot evidence)

**Status:** Independent external replications = 0. This is a request, not a claim of replication.

## What to replicate
1. Fresh sealed-holdout mechanism re-eval (`run_pilot.py`) — verifies first-order/transfer-like signal.
2. Policy-yield pilot v1/v2 (`run_policy_yield_pilot.py`, `run_policy_yield_pilot_v2.py`) — second-order-style endpoint.

## Commands (stdlib only, Python 3.x)
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
git checkout research/pilot-sealed-holdout-2026-12-20
python3 verification/offline_verifier.py --root .          # existing RSI-X checks
python3 experiments/pilot_sealed_holdout_2026_12_20/recompute.py
python3 experiments/pilot_sealed_holdout_2026_12_20/run_pilot.py
python3 experiments/pilot_sealed_holdout_2026_12_20/run_policy_yield_pilot_v2.py
```

## Pass/fail criteria (as preregistered)
- Mechanism holdout: delta G10-G0 > 0 and 95% CI excludes 0 (pilot rule).
- Policy-yield (higher-order proxy): delta G10-policy minus G0-policy > 0 and 95% CI excludes 0 under equal budget.

## Report
If you replicate, publish: environment, commit SHA, raw outputs, and any deviations. Partial/failed replications are valuable.

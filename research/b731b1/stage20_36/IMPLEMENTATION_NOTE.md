# Stage 20.36 Metric Validity Implementation Note (M1, partial)

Date: 2026-12-25
Commit: (see git log)
Authorization: verbal user approval in session (not a signed CAIN-42 campaign receipt).

## Implemented
- `improver/evaluation_engine/evaluator.py`: added `evaluate_policy_validated()` (disjoint holdout suite/seeds; returns both in-sample and validated_yield; validated_yield primary for confirmatory claims).
- `tests_governance/test_metric_validity.py`: 6/6 PASS (required fields, holdout disjointness, consistency, budget respected, determinism, existing evaluate_policy unaffected).

## Not done
- Dev calibration run to estimate validated SD_diff / in-sample-vs-validated correlation (requires authorized dev run).
- Wiring validated metric into campaign scripts (requires separate authorized code-change/campaign decision).
- No campaigns run. No frozen evidence modified.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

# RSI Pilot Evidence (2026-12-20) — Firme AI / CAIN-42

**Status:** EXPERIMENTAL. AGI: NOT ESTABLISHED. Higher-order RSI: NOT ESTABLISHED. Independent external replications: 0.

This file indexes the preregistered pilot evidence published on branch `research/pilot-sealed-holdout-2026-12-20` (PR: https://github.com/cainstudio/cain-42-rsi-x/pull/3).

## Evidence
- Preregistration (holdout re-eval): `experiments/pilot_sealed_holdout_2026_12_20/preregistration.json`
- Result (raw per-seed): `experiments/pilot_sealed_holdout_2026_12_20/result.json`
- Recompute script: `experiments/pilot_sealed_holdout_2026_12_20/recompute.py`
- Policy-yield preregistration: `experiments/pilot_sealed_holdout_2026_12_20/policy_yield_preregistration.json`
- Policy-yield result: `experiments/pilot_sealed_holdout_2026_12_20/policy_yield_result.json`
- Manifest: `experiments/pilot_sealed_holdout_2026_12_20/manifest_sha256.json`
- Reports: `experiments/pilot_sealed_holdout_2026_12_20/REPORT.md`, `experiments/pilot_sealed_holdout_2026_12_20/POLICY_YIELD_REPORT.md`

## Results (honest)
| Test | Endpoint | Result | Verdict |
|---|---|---:|---|
| Fresh sealed-holdout mechanism re-eval | mean normalized quality (G10 vs G0) | +0.1661, 95% CI [+0.1137,+0.2203] | SUPPORTED_FOR_PILOT_HOLDOUT_ONLY (first-order/transfer-like, same synthetic family) |
| Policy-yield (G10 policy vs G0 policy) | selected-mechanism holdout quality | -0.00411, 95% CI [-0.02127,+0.01230] | INCONCLUSIVE (no second-order improvement shown) |

## What this is NOT
Not proof of higher-order/second-order RSI, not AGI, not autonomous open-ended invention, not real-world transfer, not independent external replication. Internal recomputation checks stats from saved records only.

## Company statement (evidence-backed)
Firme AI Corporation (CAIN-42) focuses on AI systems that improve AI systems. Public evidence and verifiers are published on GitHub; claims are limited to what the evidence supports.

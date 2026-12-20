# Pilot: Fresh Sealed-Holdout Re-evaluation (2026-12-20)

## Verdict
**SUPPORTED_FOR_PILOT_HOLDOUT_ONLY** (first-order/transfer-style check on fresh holdout).  
**Higher-order RSI: NOT ESTABLISHED. Second-order RSI: NOT ESTABLISHED. AGI: NOT ESTABLISHED. Independent external replication: 0.**

## What was done
- Preregistered pilot (`preregistration.json`) before reading results.
- Re-evaluated published adopted mechanisms from G0/G5/G10 on a **new sealed holdout** (salt=`pilot_2026_12_20_sealed_v2`, split=`holdout_sealed_v2`, 3 domains × 20 tasks = 60 tasks, budget=16) with **new seeds** [101,202,303,404,505].
- Equal task budget/count; same unchanged evaluator (`improver/evaluation_engine/evaluator.py`).
- Paired bootstrap 95% CI over seeds (5000 resamples, seed 999).

## Results (mean normalized quality)
- G0 (baseline_g0): 0.4741
- G5 (inv_e9aeaa4853): 0.6202
- G10 (inv_ebc9546d87): 0.6402

Paired deltas:
- G10 - G0: +0.1661, 95% CI [+0.1137, +0.2203] (CI excludes 0)
- G5  - G0: +0.1461, 95% CI [+0.1002, +0.1898] (CI excludes 0)
- G10 - G5: +0.0200, 95% CI [-0.0185, +0.0585] (CI crosses 0, inconclusive)

## What this means
- The published G5/G10 mechanisms outperform G0 on this fresh synthetic holdout (pilot support for first-order/generalization within same synthetic family).
- G10 is not meaningfully different from G5 on this pilot (consistent with plateau).

## What this does NOT mean (non-claims)
- **Not proof of higher-order RSI.** No improver-policy mechanism was measured as the primary endpoint across generations.
- **Not proof of second-order RSI.** The existing 30-episode second-order test remains inconclusive (see main repo evidence).
- **Not autonomous invention proof.** Mechanisms were pre-existing published artifacts.
- **Not cross-domain/real-world transfer.** Same synthetic task family.
- **Not independent external replication.** Run by same session/environment; recomputation script checks stats from saved per-seed means only.
- **Not AGI.**

## Recompute
```bash
python3 experiments/pilot_sealed_holdout_2026_12_20/recompute.py
```
(Recomputes CIs from saved per-seed means in `result.json`; does not re-execute tasks.)

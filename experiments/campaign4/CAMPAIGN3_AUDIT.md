# Campaign 3 Independent Audit (2026-12-20)

## What was audited
- Source change: `improver/evaluation_engine/evaluator.py` adds `use_all_seeds` (default False). Confirmed: default False, legacy([7,8],False) == ([7],False), explicit False == legacy, all_seeds uses both seeds and is deterministic.
- Preregistration: `experiments/campaign3/preregistration_campaign3.json`.
- Raw results: `experiments/campaign3/variance_comparison.json`, `second_order_campaign3.json`, `random_policy_null.json`.
- Verifier: `scripts/verify_campaign3.py` (consistency checks: diffs/means/decision rule/null ranks/artifact hashes). Result: ok=true.
- Manifest: `experiments/campaign3/manifest_sha256.json` (regenerated after path-fix to verifier; documented in manifest note).

## Reproduction
- Full script rerun to /tmp/c3_repro and compared to saved artifacts: `second_order_match True`, `null_match True`, `variance_match True`.

## Findings
- Measurement correction is real and preserves legacy behavior by default.
- Campaign 3 reported results reproduced exactly.
- Critical finding confirmed: selected G9 delta +0.02126 vs G0 (CI [-0.00907,0.05019], p=0.0853, INCONCLUSIVE/NOT SUPPORTED). Random-policy null: selected within random range (beat 4/5; one random +0.02276 > +0.02126).
- Interpretation: NOT second-order RSI success. Policy selection cannot reliably distinguish genuine improvement from random search/luck under this procedure.

## Bottleneck
- Noisy selection + small candidate set + no uncertainty-aware/diversity/generalization-aware policy discovery + selection bias (best-of-N evaluated on noisy screen) => selected policy not reliably better than random over same space.

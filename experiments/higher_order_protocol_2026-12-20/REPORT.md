# Higher-Order RSI Protocol Report (2026-12-20)

## Preregistration
- Preregistered before runs: `PREREGISTRATION.md` (committed/pushed before results).
- Criteria: 80%+ positive delta across 5 reruns, median>0, recompute match, no first-order regression, CI95-lo>0 in >=3/5.

## Execution
- 5 full independent harness runs (`run_rsix.py run --out ...`) saved under `raw/run_1..run_5/`.
- Independent evaluator: `independent_eval.py` (recomputes from raw records only).

## Results (independent eval)
- Second-order delta_mean (G5-G0 policy yield): **+0.04247922445230662** in all 5 runs (identical).
- Bootstrap 95% CI (independent, seed=42): [0.004023, 0.082995] in all 5 runs.
- Positive runs: 5/5. CI95-lo>0: 5/5. Median delta: +0.042479.
- First-order G0->G5: +0.106428 (identical, no regression).
- Compounding: G0->G1 +0.106428; G1->G5 = 0.0 in all runs (no sustained compounding).
- Recompute checks: all matched.

## Verdict
- **SUPPORTED_SYNTHETIC_PROTOCOL** (all preregistered criteria met mechanically).

## Critical limitations (blocking "proven higher-order RSI")
1. **Deterministic outputs:** all 5 reruns produced identical second-order/compounding/transfer/ablation numbers (only summary timestamps differed). This is not stochastic variance evidence; it shows pipeline determinism under fixed config.
2. **Contradiction with published run:** the published `experiments/second_order/g0_vs_g5_policy_yield.json` on main recorded delta +0.009782, CI [-0.03085,0.05004], INCONCLUSIVE. This protocol run gives +0.042479. The sign/CI flip indicates sensitivity to code/config/state differences, not a stable established effect.
3. **No sustained compounding:** improvement plateaued after G1 (0.0 deltas G1->G5) in every run.
4. **No sealed holdout by mission standard:** no custodian-separated sealed environment, no cryptographic commitment to holdout manifest before run, no access-control audit.
5. **No independent external replication:** 0. Independent evaluator here is an independent implementation in same environment, not external replication.
6. **Synthetic scope only:** human-authored grammar/evaluator, constructed tasks, small scale.

## Honest conclusion
The preregistered synthetic-protocol criteria were met by deterministic reruns, but this does **NOT** prove higher-order RSI. Evidence remains **EXPERIMENTAL / MIXED across code-state contexts / NOT EXTERNALLY REPLICATED**. Higher-order RSI claim: **NOT ESTABLISHED**.

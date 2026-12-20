# Higher-Order RSI Rerun (2026-12-20) — Honest Record

**Status:** EXPERIMENTAL. NOT a proof of RSI / not a proof of sustained higher-order RSI.
**AGI:** NOT ESTABLISHED. **Independent external replication:** NOT ESTABLISHED.

## Purpose (preregistered question, same harness)
"Does G5 improver policy discover better mechanisms than frozen G0 policy under equal compute?" (see `raw/preregistration.json` / original preregistration schema).

## Protocol (this run)
- Harness: `run_rsix.py` (same codebase; patched only to create missing output dirs in a temp copy; no algorithm/metric change).
- Command: `PYTHONPATH=. python3 /tmp/run_rsix_patched.py run --out /tmp/opencode/rsix_run_new`
- Fixed budgets/seeds per preregistration: seeds [11,22,33,44,55], discovery budget 24/gen, policy discovery 24, 6 meta-policy candidates, solver oracle 16/task.
- Controls included by harness: frozen G0 baseline, random-search same budget, no-inheritance ablation, frozen-policy ablation.
- Scope limits (unchanged): constructed synthetic tasks, small scale, human-authored grammar/evaluator, no external replication.

## Raw results (this rerun)
- First-order (sealed_mean_quality): G0=0.4583977367476354, G5=0.5648257647895928, delta=+0.10642802804195743, 95% CI [0.02957366707502893, 0.1832823890088859], n=5 seeds. (identical to published run)
- Compounding: G0->G1 +0.106428, G1->G2 0.0, G2->G3 0.0, G3->G4 0.0, G4->G5 0.0. No compounding after G1. (identical)
- Transfer (constructed): G5-G0 +0.233897, random control 0.499892. (identical)
- Second-order (G5 policy vs frozen G0 policy, equal compute): G0 yield 0.203098, G5 yield 0.245578, **delta +0.042479**, 95% CI [0.004029, 0.080910], p_one_sided 0.01675, n=10 meta-episodes. Harness conclusion: "SUPPORTED within synthetic scope".

## Comparison to published run (same metric)
- Published (`experiments/second_order/g0_vs_g5_policy_yield.json` on main before this rerun): delta +0.009782, 95% CI [-0.030851, 0.050044], p=0.314, conclusion INCONCLUSIVE/NOT SUPPORTED.
- This rerun: delta +0.042479, 95% CI [0.004029, 0.080910], p=0.01675, conclusion SUPPORTED within synthetic scope.

## Verdict (honest)
- **First-order:** SUPPORTED (narrow synthetic scope) — replicated.
- **Second-order:** **MIXED / UNSTABLE across runs.** One run inconclusive, one run positive CI>0 under same declared setup. This is NOT a stable proof of higher-order RSI; it indicates run-variance/sensitivity and insufficient evidence for a reliable claim.
- **Sustained recursive continuation:** NOT SUPPORTED (no compounding after G1 in both runs).
- **Higher-order RSI proven:** **NO.** A claim of "proven higher-order RSI" would be false on this evidence.

## What would be needed for a defensible higher-order RSI claim
1. Preregister primary second-order metric and stop rule before run.
2. Fixed deterministic RNG for the full pipeline including policy discovery/meta-evaluation (or report variance over many independent runs).
3. Sealed holdout and no reuse of selection set for claim.
4. Independent evaluator recomputing from raw per-instance records (separate implementation).
5. Multiple generations showing *sustained* improvement in improver yield (not one-off flip).
6. Controls/ablations showing effect attributable to policy improvement mechanism.
7. Independent external replication.

Raw artifacts for this rerun: `experiments/higher_order_rerun_2026-12-20/raw/`.

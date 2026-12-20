# RSI Evidence Brief (for technical/investor review)

**Project:** CAIN-42 / RSI-X (`cainstudio/cain-42-rsi-x`)  
**Date:** 2026-12-20  
**Status (strict):** AGI = **NOT ESTABLISHED**. RSI = **EXPERIMENTAL**. Higher-order/sustained RSI = **NOT PROVEN**. Independent external replication = **NOT ESTABLISHED (0 verified)**.

This brief is an evidence index, not a claim of proof. Every statement below links to raw artifacts in this repo.

## What is being claimed (narrow)

Within a small, constructed synthetic benchmark (human-authored grammar/evaluator, fixed budgets, 5 seeds), RSI-X shows a **first-order task-performance improvement** from G0 to G5. Evidence for **higher-order RSI** ("improver improves the improver") is **mixed/unstable** across runs. Sustained compounding after G1 is **not observed**.

## Evidence (raw, on GitHub)

| Question | Result | Verdict | Raw artifact |
|---|---|---|---|
| First-order improvement (G0→G5 sealed_mean_quality) | delta +0.106428, 95% CI [0.02957, 0.18328], n=5 seeds | **SUPPORTED (narrow synthetic scope only)** | `results/statistics/g5_vs_g0.json`, `experiments/compounding/compounding.json` |
| Compounding across generations | +0.106428 at G0→G1; 0.0 for G1→G2→G3→G4→G5 | **NOT SUPPORTED** (plateau after G1) | `experiments/compounding/compounding.json` |
| Second-order (G5 policy vs frozen G0 policy, equal compute) — published run | delta +0.009782, 95% CI [-0.03085, 0.05004], p=0.314, n=10 | **INCONCLUSIVE / NOT SUPPORTED** | `experiments/second_order/g0_vs_g5_policy_yield.json` |
| Second-order rerun (2026-12-20, same harness) | delta +0.042479, 95% CI [0.00403, 0.08091], p=0.01675, n=10 | **POSITIVE in this run; MIXED/UNSTABLE across runs** (not proof) | `experiments/higher_order_rerun_2026-12-20/REPORT.md`, `experiments/higher_order_rerun_2026-12-20/raw/second_order/g0_vs_g5_policy_yield.json` |
| Transfer (constructed, unseen split/budget) | G5-G0 +0.233897; random control 0.499892 | **PARTIAL (constructed only, not real-world)** | `experiments/transfer/transfer_results.json` |
| Inheritance lineage recorded | mechanism change at G1; policy changes G2-G4 | **RECORDED** (record ≠ causal proof) | `experiments/inheritance/inheritance.json` |
| Independent external replication | none verified | **NOT ESTABLISHED** | n/a |

## How to verify locally

```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
python3 experiments/higher_order_rerun_2026-12-20/independent_recompute.py
```

## What this does NOT prove

- No AGI.
- No proven sustained second-order RSI.
- No proven recursive continuation ("improver improves the improver" repeatedly under controlled conditions).
- No real-world transfer/generalization.
- No independent external replication.
- No production/commercial performance claim.

## What would be needed for a defensible higher-order RSI claim

1. Preregister primary second-order metric + stop rule before run.
2. Deterministic/full-RNG control or many independent reruns with reported variance.
3. Sealed holdout for meta-evaluation (no selection leakage).
4. Separate independent evaluator implementation (recompute from raw per-instance records).
5. Sustained improver-yield gains across multiple generations (not one flip).
6. Ablations isolating the policy-improvement mechanism.
7. Independent external replication.

## Key evidence links

- Evidence index: `EVIDENCE_INDEX.md`
- Current status: `CURRENT_STATUS.md`
- Limitations: `LIMITATIONS.md`
- Reproducibility: `REPRODUCIBILITY.md`
- Preregistration: `experiments/preregistrations/preregistration.json`
- Higher-order rerun report: `experiments/higher_order_rerun_2026-12-20/REPORT.md`
- Preregistered higher-order protocol (prereg before runs, 5-run raw + independent recompute): `experiments/higher_order_protocol_2026-12-20/REPORT.md`
- External replication package (PENDING, 0 verified): `EXTERNAL_REPLICATION_PACKAGE.md`
- Quick verify (measured, specific checks only): `QUICK_VERIFY.md` / `./quick_verify.sh`
- Unified CAIN-42 index: https://github.com/cainstudio/cain-42-heartforge/blob/main/CAIN42_RESEARCH_INDEX.md

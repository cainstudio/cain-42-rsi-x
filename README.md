# RSI-X (CAIN-42 RSI-X proof-of-work)
## About FIRME AI / CAIN-42

FIRME AI is developing CAIN-42, an experimental governed recursive self-improvement research platform.

CAIN-42 combines an evolving improvement lifecycle with authorization boundaries, execution controls, candidate evaluation, retention/rejection gates, generational provenance, and reproducible evidence.

Its architectural principle is: **NO AUTHORIZATION → NO EXECUTION.**

Its research objective is to evaluate whether increasingly autonomous AI improvement can operate within explicit governance boundaries while preserving independent evaluation and verifiable evidence.

The platform investigates five connected capabilities:
1. Governed modification and execution (scoped/prototype controls; not universal enforcement).
2. Evidence-based candidate evaluation and retention/rejection gates.
3. Recursive improvement of the improvement process.
4. Generational inheritance and reproducibility.
5. Independent verification and bounded autonomy.

**Current status:** experimental/prototype evidence only; no demonstrated autonomous closed RSI, no validated second-order/generational RSI, no universal enforcement, no independent external replication.

See: `experiments/governed_rsi_42/` (Stage 1 baseline/spec) and `EVIDENCE_INDEX_PUBLIC.md`.

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED. Scoped evidence only.**

This repository contains a runnable, stdlib-only recursive-self-improvement harness that produces
measurable evidence for the 7 demanded outcomes within a synthetic, auditable scope.

## What is real here
- Actual source code for an improver (candidate generation, invention engine, adaptive selection, self-modification, evaluation).
- G0-G5 frozen generation snapshots with lineage/config/mechanism/policy/candidates.
- Autonomous invention records: grammar-synthesized programs, AST+sandbox validated, with provenance.
- Second-order experiment: G0 vs G5 improver policy discovery yield under equal budget.
- Compounding/transfer/equal-compute/ablation measurements with bootstrap CIs.
- Raw JSON/CSV results, checksums, offline verifier, tamper test.

## Run
```bash
python3 run_rsix.py run --out .
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Key results (sealed suite, 5 seeds, bootstrap 95% CI)
- G0 mean quality: 0.4584 [0.3672, 0.5280]
- G5 mean quality: 0.5648 [0.5255, 0.6038]
- G5-G0 delta: +0.1064 [0.0296, 0.1833] (one-sided p=0.0000)
- Second-order policy-yield delta (G5-G0): +0.0098 [-0.0309, 0.0500]
- Transfer delta (G5-G0): +0.2339
- Random-search control (same budget): 0.4441

## Evidence map
- Outcome 1 (smarter improver): `improver/`, `generations/*/policy_after.json`, `experiments/second_order/`
- Outcome 2 (autonomous invention): `inventions/INVENTION_PROVENANCE.json`, `inventions/candidates/`, `inventions/validated/`
- Outcome 3 (self-improving architecture): `improver/self_modification/`, `experiments/second_order/`, `results/ablations/frozen_policy_ablation.json`
- Outcome 4 (generational inheritance): `generations/G0..G5/`, `experiments/inheritance/`
- Outcome 5 (compounding): `experiments/compounding/`, `results/statistics/generational_comparison.*`
- Outcome 6 (transfer): `experiments/transfer/`
- Outcome 7 (reproducible proof): `verification/`, `run_rsix.py`, `results/raw` (embedded in generation artifacts), checksums

## Limits
See `reports/LIMITATIONS.md`. This is scoped evidence, not AGI/full-RSI proof.


## Campaign 3 (2026-12-20) — measurement-fidelity fix + second-order retest

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**

**Diagnosed bottleneck (evidence-backed):** Campaign 2 second-order meta-evaluation used `evaluate_policy` with `sel_seeds = seeds[:1]` (1 discovery seed), producing noise-dominated policy-yield estimates (delta=+0.00525, 95% CI [-0.02055, 0.03087], p=0.332, INCONCLUSIVE/NOT SUPPORTED).

**Intervention (minimal, justified):** `improver/evaluation_engine/evaluator.py` adds `use_all_seeds` (default `False` preserves legacy behavior/reproducibility). Campaign 3 uses all provided discovery seeds with paired episode design. No promotion criteria weakened.

**Results (honest):**
- Variance comparison (20 paired episodes, G0 vs G5): legacy sd=0.07533 / CI width=0.06390; improved sd=0.06921 / CI width=0.05942 (sd ratio 0.919, CI width ratio 0.930) → **modest noise reduction**.
- Confirmatory second-order (improved protocol, 20 paired episodes, equal budget): selected=G9. delta=+0.02126, 95% CI [-0.00907, 0.05019], one-sided p=0.0853 → **INCONCLUSIVE/NOT SUPPORTED**.
- Random-policy null control (5 random policies, same episodes/budget): selected beats 4/5 random policies but one random policy scored higher (+0.02276 vs +0.02126) → **SELECTED_WITHIN_RANDOM_RANGE**.

**Meaning:** The measurement defect was real and the fix modestly reduced noise. The second-order claim remains unsupported. The selected policy does not reliably beat random policy mutations under equal budget in this synthetic task family. This is a negative but informative result.

**Artifacts:** `experiments/campaign3/preregistration_campaign3.json`, `experiments/campaign3/variance_comparison.json`, `experiments/campaign3/second_order_campaign3.json`, `experiments/campaign3/random_policy_null.json`, `experiments/campaign3/verification.json`, `experiments/campaign3/manifest_sha256.json`, `reports/CAMPAIGN3_REPORT.md`, `scripts/verify_campaign3.py`.

**Verify:** `python3 scripts/verify_campaign3.py`

## CAIN-42 EXECUTION AUTHORIZATION AND STATE-INTEGRITY EVIDENCE

**Status: PARTIAL (one protected operation demonstrated; NOT universal enforcement).**

- Protected real operation: `record_generation_decision()` (`experiments/campaign4f12/generation_promotion.py`) — mutates generation promotion/rejection ledger only after durable SQLite auth-ledger consumption.
- Integration report: `experiments/campaign4f12/INTEGRATION_REPORT.md`
- Runtime/state-integrity tests: `experiments/campaign4f12/RUNTIME_TEST_RESULTS.json`, `experiments/campaign4f12/STATE_INTEGRITY_RESULTS.json` (10/10 pass: missing/wrong/expired/revoked/replay/concurrent/restart blocked; rejected attempts leave state unchanged).
- Auth ledger prototype: `experiments/campaign4f10/auth_ledger.py` (6/6 tests).
- Offline verifier: `experiments/campaign4f12/OFFLINE_VERIFIER.py`
- Reproduction: `experiments/campaign4f12/REPRODUCTION.md`
- Remaining unprotected operations: `experiments/campaign4f12/UNRESOLVED_PATHS.json` (many; universal enforcement NOT ESTABLISHED).

**4F.13 hardening (bounded):** `experiments/campaign4f13/` closes the caller-controlled-ledger bypass in tested scope (HMAC-signed record + trusted key/ledger paths; no caller-supplied ledger object). Tests 7/7 PASS including `caller_own_ledger_bypass_rejected`. Still PARTIAL: same-privilege env/key control, no external custody/approval, one operation only, universal enforcement NOT ESTABLISHED.

This is defensive security evidence only — not RSI/AGI evidence.

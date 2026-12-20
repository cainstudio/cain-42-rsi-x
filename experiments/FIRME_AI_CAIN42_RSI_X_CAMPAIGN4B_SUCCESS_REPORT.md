# FIRME AI CORPORATION — CAIN-42 RSI-X Campaign 4B / v2 Success Report

**Date:** 2026-12-20 (UTC session)  
**Repository:** https://github.com/cainstudio/cain-42-rsi-x  
**Branch:** `campaign4b-dev-evidence-2026-12-20`  
**Publication commit:** `ff761887d43517e39f6194f739d10fb856184ea6` (remote-verified)  
**Evidence index:** `experiments/CAMPAIGN4_EVIDENCE_INDEX.md`

## 1. Verified publication milestone (engineering/evidence delivery)

Independently checked against GitHub (remote branch + GitHub API content verification):
- Branch and commit exist on remote: **verified**.
- Evidence index published on branch: **verified** (`experiments/CAMPAIGN4_EVIDENCE_INDEX.md`).
- RSI-X v2 evidence bundle published: **verified** (`experiments/v2_evidence_driven_selfmod/`).
- Campaign 4 / 4B evidence artifacts published: **verified** (`experiments/campaign4/`, `experiments/campaign4b/`).
- SHA-256 manifests included per evidence directory (`SHA256SUMS.txt`).

Local verification executed in this session (reproducible from bundle):
- `python3 verification/offline_verifier.py --root experiments/v2_evidence_driven_selfmod` → **PASS (65 checks, 0 errors)**.
- `python3 verification/tamper_tests/tamper_test.py --root experiments/v2_evidence_driven_selfmod` → **PASS** (summary/lineage/missing-invention tamper detected).

**Recognized (evidence-supported):** successful publication of the development evidence package; successful v2 bundle verification/tamper checks; preservation of preregistrations/historical results; SHA-256 manifests; improved instrumentation and measurement; documented diagnosis of policy-discovery overfitting/winner's curse; reproducible foundation for next iteration.

## 2. Reconciled results (from raw artifacts)

### RSI-X v2 (`experiments/v2_evidence_driven_selfmod/reports/summary.json`)
- G0 mean: **0.4583977367476354**; G5 mean: **0.5648257647895928**.
- G5−G0 delta: **+0.10642802804195743**, 95% CI **[+0.029573667075028932, +0.1832823890088859]**, one-sided p **0.0** (n=5 seeds). **Supported within reported synthetic evaluation scope** (not AGI/full RSI).
- Second-order (G5 policy vs G0 policy, 20 meta-episodes, use_all_seeds=true): delta **+0.03504241740240908**, 95% CI **[-0.003952363503733708, +0.07382815297329334]**, p_one_sided **0.04**. **INCONCLUSIVE @95% CI** (lower bound below 0).
- Transfer (budget-shift): G5−G0 **+0.2338972412469833**. Cross-family SCHED/ROUTE transfer also recorded (G5 0.7401 vs random 0.5638, delta +0.2443) — synthetic task-family transfer, not real-world transfer.

### Campaign 4 dev pilot (`experiments/campaign4/dev_pilot_results.json`)
- PDE−RPS aggregate delta: **+0.002779830930077267**, 95% CI **[-0.012558384282167618, +0.02299277651038263]**, p_one_sided **0.4315**, win rate **0.4**. Decision: **REDESIGN** (no advantage over matched RPS).

### Campaign 4B instrumented dev pilot (`experiments/campaign4b/dev_pilot_instrumented_results.json`)
- PDE−RPS aggregate delta: **+0.0067896911197116785**, 95% CI **[-0.01374482796292551, +0.031498814698676485]**, p_one_sided **0.25875**, win rate **0.4**. Decision: **REDESIGN**.
- Winner’s-curse shrinkage (selection mean − confirm mean): PDE **0.028313542822908648** vs RPS **0.07347601580955519**. **Diagnostic calibration signal only** (lower over-optimism in this small dev sample); **not** proof of superiority / not a promotion claim.

### Campaign 3 (audited local artifacts; verifier PASS)
- Selected G9−G0: **+0.021264498115106414**, 95% CI **[-0.00906604179790533, +0.0501856084275343]**, p_one_sided **0.08525**. **INCONCLUSIVE / NOT SUPPORTED**.
- Selected policy within random-policy range (best random **+0.02275973978994001** > selected). Provenance-label inconsistency noted between local `experiments/campaign3/*` and `reports/CAMPAIGN3_REPORT.md`; reconcile before single-claim publication.

## 3. What FIRME AI has accomplished (evidence-scoped)

### A. Engineering success
- Implemented and ran v2 evidence-driven self-mod + all-seeds meta-eval + cross-family transfer instrumentation; produced verifiable bundle.
- Implemented Campaign 4/4B matched-budget PDE-vs-RPS dev pilots with per-trial traces and instrumented winner’s-curse measurement.
- Published reproducible artifacts, manifests, verifier, tamper tests.

### B. Evidence success
- Raw results, preregistrations, scripts, reports, SHA-256 manifests published on dedicated GitHub branch and API-verified.
- v2 offline verifier + tamper tests passed.

### C. Research progress
- Confirmed measurable solver improvement in synthetic scope (v2 main delta) and synthetic cross-family transfer signal.
- Identified/quantified key bottleneck: policy discovery overfits noisy selection (winner’s curse) and does not reliably beat matched random search.
- Obtained diagnostic signal that uncertainty-aware/LCB+halving selection may reduce selection over-optimism (small dev sample) — hypothesis for redesign, not established superiority.

### D. Scientific claims NOT yet established
- Second-order RSI: **INCONCLUSIVE** (CI crosses 0).
- Bounded/full/recursive RSI: **NOT ESTABLISHED**.
- Procedure-level superiority over matched random/baseline: **NOT DEMONSTRATED** (C4/C4B dev gates REDESIGN).
- Confirmatory readiness/promotion: **NO** (underpowered dev; no frozen confirmatory; no transfer gate passed).
- Independent external replication: **0**.

## 4. Next research objective (evidence-gated)
1. Instrument per-candidate screening→fresh-holdout traces + false-promotion rate.
2. Redesign objective to maximize P(beat frozen baseline on fresh holdout) with failure-history features and calibrated uncertainty.
3. Powered dev (≥~72 paired episodes for delta=0.02 @80%, SD~0.0678) vs frozen baseline + random + guided + PDE; preregister MDE/splits/seeds.
4. Only after dev gate passes: freeze/hash confirmatory package, untouched confirmatory, transfer on untouched families.
5. Reconcile/publish Campaign 3 provenance package; add clean-checkout CI verification.

## 5. Reproduction (clean checkout)
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
git checkout campaign4b-dev-evidence-2026-12-20
python3 experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py --root experiments/v2_evidence_driven_selfmod
python3 experiments/v2_evidence_driven_selfmod/verification/tamper_tests/tamper_test.py --root experiments/v2_evidence_driven_selfmod
# dev pilot artifacts are recorded in experiments/campaign4/ and experiments/campaign4b/
```

## 6. Official FIRME AI statement (evidence-bound)

FIRME AI CORPORATION recognizes the successful engineering, evidence-packaging, verification, and public GitHub publication of the CAIN-42 RSI-X Campaign 4B/v2 development evidence (branch/commit verified above). This is a real research-and-engineering milestone: executable experiments, preserved raw artifacts, cryptographic manifests, offline verification/tamper checks, and transparent reporting.

This is **not** a claim of AGI, bounded RSI, full RSI, second-order RSI, or recursive self-improvement. The scientific hypothesis for reliable procedure-level improver discovery remains unresolved and is carried forward under stricter evidence gates.

**Status (unchanged):** AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. BOUNDED RSI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED. SECOND-ORDER RSI: NOT ESTABLISHED. RECURSIVE IMPROVEMENT: NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0.

**Principle:** Successful engineering deserves recognition. Scientific breakthroughs must be earned. No evidence → no claim.

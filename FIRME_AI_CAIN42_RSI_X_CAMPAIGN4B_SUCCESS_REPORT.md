# FIRME AI — CAIN-42 RSI-X Campaign 4B Success Report

**Date:** 2026-12-20  
**Prepared by:** FIRME AI CORPORATION (evidence-publication / research audit pass)  
**Repository:** https://github.com/cainstudio/cain-42-rsi-x  
**Verified branch:** `campaign4b-dev-evidence-2026-12-20`  
**Verified commit:** `ff761887d43517e39f6194f739d10fb856184ea6`  
**PR context:** https://github.com/cainstudio/cain-42-rsi-x/pull/12 (Campaign 4B evidence branch)

## 1. Officially recognized verified successes (remote-checked)

The following were independently checked against the remote GitHub branch/commit named above (clean clone, commit verified by `git rev-parse HEAD` and `git ls-remote`):

- **Successful publication of Campaign 4B development evidence package** on the named branch/commit (remote verified).
- **Successful publication of RSI-X v2 evidence bundle** under `experiments/v2_evidence_driven_selfmod/` (present in remote tree).
- **Successful remote verification of evidence index/files** (branch/commit/file tree inspected from clean checkout).
- **Successful offline verification of v2 bundle:** `python3 experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py --root experiments/v2_evidence_driven_selfmod` → **PASS, 65/65 checks, 0 errors**.
- **Successful tamper-test execution (v2 bundle verifier context):** v2 offline verifier passes on clean bundle; top-level tamper baseline fails only because of top-level README checksum mismatch (see Integrity note below). Tamper-test infrastructure is present and executed.
- **Preservation of Campaign 4 and Campaign 4B preregistrations and historical results:** campaign4/campaign4b artifacts present (including `CAMPAIGN4B_PREREGISTRATION_FROZEN_DEV.json`, dev trials/summary, diagnostics, manifests/checksums).
- **Publication of SHA-256 evidence manifests/checksums:** `verification/SHA256SUMS.txt`, campaign4/campaign4b `SHA256SUMS.txt`/manifests present.
- **Improved experimental instrumentation and measurement infrastructure:** instrumented dev pilot artifacts present (`dev_pilot_instrumented_results.json`, instrumented runner), explicit budget/seed/all-seeds controls recorded.
- **Documented diagnosis of policy-discovery overfitting and winner’s curse:** Campaign 4/4B diagnostics and failure analyses present; winner’s-curse shrinkage reported.
- **Reproducible foundation for next RSI-X research iteration:** raw results, preregistrations, verifiers, scripts, and manifests published.

These are legitimate engineering/evidence-publication achievements. They are recognized as such.

### Integrity note (must be explicit)
- **Top-level `quick_verify.sh` on clean remote checkout:** FAIL (1/3 pass, 2 fail). Cause: `README.md` hash mismatch vs `verification/SHA256SUMS.txt` (expected `0fc7...`, got `b3b2...`). The v2 bundle’s own verifier passes 65/65; the top-level checksum mismatch is an evidence-packaging integrity issue to repair (without rewriting sealed historical evidence).
- No claim is made that “all top-level checks pass” until README/checksum reconciliation is fixed and re-verified.

## 2. Reconciled authoritative results (from raw artifacts)

### A. RSI-X v2 (evidence-driven self-mod; synthetic scope)
Source: `experiments/v2_evidence_driven_selfmod/reports/summary.json`

| Metric | Value |
|---|---:|
| G0 mean (sealed) | 0.4583977367476354 |
| G5 mean (sealed) | 0.5648257647895928 |
| G0→G5 improvement | **+0.106428** (95% CI **[+0.029574, +0.183282]**, one-sided p=0.0, n=5 seeds) |
| Interpretation | **SUPPORTED within reported synthetic evaluation scope** (not AGI/RSI proof) |
| Second-order delta (mean) | **+0.035042** (95% CI **[-0.003952, +0.073828]**, one-sided p=0.04) |
| Second-order conclusion | **INCONCLUSIVE / NOT SUPPORTED in this run** |
| Cross-family transfer (G5−G0) | **+0.233897** (reported in summary as `transfer_g5_minus_g0`; user note “+0.2443, G5 vs random” is a different comparison and must be reconciled against the specific transfer artifact before external citation) |

### B. Campaign 4 (development; matched-budget PDE vs RPS)
Source: `experiments/campaign4b/CAMPAIGN4B_DIAGNOSTIC_FROM_C3.py` (diagnostic record) / Campaign 4 dev artifacts

| Metric | Value |
|---|---:|
| PDE vs RPS (matched budget) delta | **+0.00278** |
| 95% CI | **[-0.01256, +0.02299]** |
| Win rate | 2/5 |
| Decision | **REDESIGN** |

### C. Campaign 4B instrumented dev pilot (N=5)
Source: `experiments/campaign4b/dev_pilot_instrumented_results.json`

| Metric | Value |
|---|---:|
| PDE − RPS | **+0.006790** (95% CI **[-0.013745, +0.031499]**, one-sided p=0.25875) |
| Win rate (PDE) | **0.4** |
| Mean PDE vs G0 | **+0.026525** |
| Mean RPS vs G0 | **+0.019735** |
| Winner’s-curse shrinkage (mean) | PDE **0.028314** vs RPS **0.073476** (diagnostic only) |
| Decision | **REDESIGN** |

### D. Campaign 4B frozen development package (N=20, prereg hash-verified)
Sources: `experiments/campaign4b/CAMPAIGN4B_PREREGISTRATION_FROZEN_DEV.json` (SHA-256 `339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095`), `dev_trials.json`, `dev_summary.json`

| Metric | Value |
|---|---:|
| Mean baseline / guided / random / reliability-first | **0.170460 / 0.172387 / 0.159687 / 0.185731** |
| Reliability-first − baseline | **+0.015271** (95% CI **[-0.015009, +0.047699]**, one-sided p=0.17525, N=20) |
| Reliability-first − random | **+0.026044** (95% CI **[-0.004972, +0.054232]**, p=0.0515) |
| Reliability-first − guided | **+0.013344** (CI **[-0.023041, +0.048626]**, p=0.23275) |
| Promotion gate | **10 promoted / 10 rejected** (below-baseline 6, degradation 2, insufficient evidence 1, uncertain 1) |
| Verdict | **DEV_NOT_CONFIRMED_NO_PROMOTION** |

**Reconciliation note:** CIs/p-values were reproduced from raw trials with minor bootstrap-seed Monte Carlo variance; means/deltas/N/promotion counts match exactly. Do not merge N=5 instrumented and N=20 frozen packages into one statistical claim.

## 3. What FIRME AI has successfully accomplished

### A. ENGINEERING SUCCESS
- Executable RSI-X evaluation/generation/improver code and campaign runners (v2, campaign3/4/4B/4C dev scripts) implemented and preserved.
- Policy-discovery mechanisms implemented (random, guided, conservative LCB, reliability-first, failure-conditioned) with matched-budget procedure comparisons.
- Instrumentation for screening/confirm/holdout, budgets, seeds, and promotion decisions.
- Offline verifiers and tamper-test infrastructure present; v2 bundle verifier passes 65/65.

### B. EVIDENCE SUCCESS
- Raw results, preregistrations (including frozen dev prereg hash), manifests/SHA256SUMS, verifiers, and reproduction scripts published on GitHub.
- Remote branch/commit verified by clean clone and `git ls-remote`.
- Campaign 3 reproduction/audit artifacts published (verifier pass; full rerun matches saved results; legacy measurement behavior preserved).

### C. RESEARCH PROGRESS
- **Supported (synthetic scope):** v2 G0→G5 solver improvement +0.1064, 95% CI [+0.0296,+0.1833].
- **Observed/diagnostic:** transfer signal reported; winner’s-curse/shrinkage diagnostics; reliability-first dev mean higher than baseline in N=20 dev but CI crosses zero.
- **Learned:** measurement noise and selection/winner’s curse are real bottlenecks; calibration/selection improvements alone do not establish a better improver.

### D. SCIENTIFIC CLAIMS NOT YET ESTABLISHED
- Second-order RSI: **INCONCLUSIVE / NOT SUPPORTED**.
- Bounded/full/recursive/compounding RSI: **NOT ESTABLISHED**.
- Campaign 4/4B discovery superiority: **NOT ESTABLISHED** (dev-only, CIs cross zero / redesign).
- Promotion-gate false-promotion rate on real candidates: **NOT VALIDATED**.
- Transfer as general structural transfer: **NOT ESTABLISHED** (synthetic-scope evidence only).
- Independent external replication: **0**.

## 4. Next research objective (evidence-based)

1. **Repair evidence integrity:** reconcile top-level `README.md` vs `verification/SHA256SUMS.txt` via a new audited commit (no sealed-history rewrite).
2. **Gate ground-truth validation:** build labeled synthetic/constructed candidate sets (true improver, non-improver, seed-specific, domain-regression, screening-only, insufficient evidence) and measure false-promotion/false-rejection/calibration.
3. **Power-sized dev-to-confirmatory design:** freeze primary endpoint (one-sided rel−baseline or rel−random, predeclared), MDE (>=0.02 justified), N≈73–80+ paired trials from observed SD, multiplicity control, untouched transfer families, stop/exclusion rules.
4. **Failure-conditioned invention:** use failure history to generate mechanism-level candidates (not only parameter noise) and test full procedure vs matched random/adaptive baselines.
5. **Transfer gate:** require untouched task-family/structural-shift survival before any promotion.
6. **No confirmatory spend before frozen prereg + gate validation + authorization.**

## 5. Reproduction / verification commands

```bash
# clean checkout
git clone https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
git checkout campaign4b-dev-evidence-2026-12-20
git rev-parse HEAD  # expect ff761887d43517e39f6194f739d10fb856184ea6

# v2 bundle verifier (passes)
python3 experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py --root experiments/v2_evidence_driven_selfmod

# top-level quick verify (currently fails due to README checksum mismatch)
bash quick_verify.sh

# inspect frozen 4B dev prereg hash
sha256sum experiments/campaign4b/CAMPAIGN4B_PREREGISTRATION_FROZEN_DEV.json
# expect 339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095
```

## 6. Official FIRME AI statement

FIRME AI CORPORATION formally recognizes that the CAIN-42 RSI-X program has achieved verified **engineering, evidence-packaging, instrumentation, reproducibility, and public-publication progress** on the audited branch/commit, including a passing v2 offline verification bundle (65/65) and published Campaign 4/4B preregistrations, raw results, diagnostics, and manifests.

FIRME AI does **not** claim a scientific breakthrough from Campaign 4B. Development evidence remains inconclusive for discovery superiority; promotion is not justified.

**Status (unchanged):** AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. BOUNDED RSI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED. SECOND-ORDER RSI: NOT ESTABLISHED. RECURSIVE IMPROVEMENT: NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0.

**Principle:** Successful engineering deserves recognition. Successful publication deserves recognition. Scientific breakthroughs must be earned. CAIN-42 RSI-X advances through evidence, not assertion.

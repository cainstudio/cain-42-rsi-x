# FIRME AI — CAIN-42 RSI-X / Campaign 4B Success Report (Evidence-Consolidated)

**Organization:** FIRME AI CORPORATION  
**Program:** CAIN-42 RSI-X (Recursive Self-Improvement Research)  
**Date:** 2026-12-20  
**Scope:** Verified publication milestone + reconciled evidence record (engineering/evidence/research progress vs. scientific claims not established)

## 1) Verified publication milestone (remote-checked)

**Repository (public):** https://github.com/cainstudio/cain-42-rsi-x  
**Branch:** `campaign4b-dev-evidence-2026-12-20`  
**Commit:** `ff761887d43517e39f6194f739d10fb856184ea6`  
**Remote verification (performed 2026-12-20):** branch and commit resolve on GitHub; commit message and file tree inspected remotely. Commit summary: “evidence: add v2 self-mod verification bundle + campaign4/4b dev evidence (2026-12-20)”, 434 files changed (+23326). Co-authored-by Claude. Parent `f988c64`.

**Published package contents (remote):**
- `experiments/v2_evidence_driven_selfmod/` — RSI-X v2 evidence-driven self-mod bundle (includes `SHA256SUMS.txt`, verifier/tamper tests, reports).
- `experiments/campaign4/` — Campaign 4 preregistration + dev pilot script + results.
- `experiments/campaign4b/` — Campaign 4B diagnostics/power/instrumented pilot + frozen-dev artifacts (prereg hash-verified per package note).
- `experiments/CAMPAIGN4_EVIDENCE_INDEX.md` — package index.

**Verification claims (as published, not independently rerun in this session):** v2 bundle reports offline verifier PASS (65/65) and tamper PASS; manifest SHA-256 present. This session independently verified the remote publication/commit/file presence and reconciled the published raw result files below; it did not re-execute the full v2 verifier from a clean remote checkout in this environment.

## 2) Reconciled results (from raw published artifacts)

### A. RSI-X v2 (evidence-driven self-mod; synthetic harness) — `experiments/v2_evidence_driven_selfmod/EVOLUTION_V2_REPORT.md`
- G0→G5 sealed improvement: **+0.1064**, 95% CI **[+0.0296, +0.1833]**, one-sided p=0.0. **SUPPORTED within reported synthetic scope** (small sample).
- Second-order policy-yield: G0 0.1492, G5 0.1842, delta **+0.0350**, 95% CI **[-0.0040, +0.0738]**, p_one_sided=0.04, n=20, use_all_seeds=true. **INCONCLUSIVE at 95% CI** (lower bound just below 0; borderline).
- Transfer (budget-shift): G5-G0 **+0.2339** (G5 beats random 0.4999).
- Cross-family transfer (SCHED/ROUTE): G5-G0 **+0.2443** (G5 beats random 0.5638). Synthetic-family transfer signal; not real-world/general transfer proof.
- Mechanism adoption plateaued after G1; policy self-mod adopted at G3/G4; no regressions reported.

### B. Campaign 4 dev pilot (matched-budget PDE vs RPS; dev only) — `experiments/campaign4/dev_pilot_results.json`
- Aggregate delta PDE−RPS: **+0.0027798**, 95% CI **[-0.012558, +0.022993]**, one-sided p=0.4315, win rate 0.4, n_trials=5, confirm_episodes=10, budget_total_eval_calls=24, use_all_seeds=true.
- mean_pde_vs_g0: 0.020451; mean_rps_vs_g0: 0.017672.
- Decision: **REDESIGN** (no credible advantage over matched random policy search).

### C. Campaign 4B instrumented dev pilot (dev only) — `experiments/campaign4b/dev_pilot_instrumented_results.json`
- Aggregate delta PDE−RPS: **+0.0067897**, 95% CI **[-0.013745, +0.031499]**, one-sided p=0.25875, win rate 0.4, n_trials=5.
- mean_pde_vs_g0: 0.026525; mean_rps_vs_g0: 0.019735.
- Winner’s-curse shrinkage diagnostic (selection mean minus confirm mean): PDE **0.028314** vs RPS **0.073476** (diagnostic calibration signal only; **not proof of superiority**).
- Decision: **REDESIGN**.

### D. Local Campaign 4B frozen-dev reliability-first study (this workspace; separate protocol) — `/root/RSI-X/experiments/campaign4b/`
- Frozen prereg SHA-256: `339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095` (verified).
- 20 paired budget-matched trials (reproduced from raw): rel-base +0.01527 CI [-0.01501,+0.04770] p=0.175; rel-random +0.02604 CI [-0.00497,+0.05423] p=0.0515 (borderline, CI crosses 0); guided/random not better than baseline. Promotion gate 10 promoted / 10 rejected. Verdict: **DEV_NOT_CONFIRMED_NO_PROMOTION**.
- Operational gate validation (proxy, N=12): FP 28.6%, FN 60% — gate not validated.
- Power: ~77–84 paired trials needed for MDE 0.02 (80% power, alpha 0.05 one-sided). N=20 underpowered.

**Reconciliation note:** The published campaign4/4b pilot files and the local 4B frozen-dev study use different procedures/configs/names (PDE/RPS instrumented pilots vs guided/random/reliability_first frozen-dev). They are **not pooled** into one statistical claim.

## 3) What FIRME AI has successfully accomplished

### A. ENGINEERING SUCCESS (verified)
- Executable RSI-X research harness and generation pipeline (G0–G10 lineage, invention engine, self-mod, adaptive selection, evaluation, campaign runners).
- Implemented measurement-correction (`use_all_seeds`) and evidence-driven self-mod v2 changes (published bundle).
- Implemented policy-discovery procedures (PDE/RPS instrumented pilots; local guided/random/reliability-first procedural comparison with LCB+degradation+INSUFFICIENT_EVIDENCE gate).
- Preregistration, manifests, verifiers, tamper tests, and reproduction scripts created/published.

### B. EVIDENCE SUCCESS (verified)
- Public GitHub publication of Campaign 4/4B/v2 evidence bundle on dedicated branch with exact commit hash.
- Raw results, prereg drafts/frozen dev prereg hash, diagnostics, power analysis, and evidence index published.
- Remote branch/commit/file presence verified; key published metrics reconciled against raw JSON/MD artifacts.

### C. RESEARCH PROGRESS (evidence-backed)
- Solver/mechanism improvement over G0 supported in synthetic scope (v2: +0.1064, CI above 0).
- Cross-family transfer signal observed in synthetic SCHED/ROUTE (+0.2443) — limited.
- Second-order improvement remains borderline/inconclusive (v2 +0.0350, CI crosses 0).
- Selection bias / winner’s curse diagnosed: screening/selection inflates candidates; RPS shrinkage 0.0735 vs PDE 0.0283 (diagnostic only). Local frozen-dev shows reliability_first borderline vs random but not baseline-confirmed.
- Campaign 3 random-null finding preserved: selected policy within random range (INCONCLUSIVE).

### D. SCIENTIFIC CLAIMS NOT YET ESTABLISHED
- AGI: **NOT ESTABLISHED**.
- RSI: **EXPERIMENTAL**.
- Bounded RSI: **NOT ESTABLISHED**.
- Full RSI: **NOT ESTABLISHED**.
- Second-order RSI: **NOT ESTABLISHED** (inconclusive).
- Recursive self-improvement / compounding: **NOT ESTABLISHED**.
- Independent external replication: **0**.
- Confirmatory superiority of PDE/reliability-first over random and over frozen baseline: **NOT ESTABLISHED**.
- Transfer as general/real-world capability: **NOT ESTABLISHED**.

## 4) Next research objective (evidence-based, no confirmatory spend yet)

Build a discovery process that (a) learns from failed selections, (b) estimates uncertainty/calibration, (c) predicts screening-to-holdout degradation, (d) reduces winner’s curse, (e) promotes only candidates surviving fresh independent evaluation, (f) beats frozen baseline and matched-compute random/adaptive baselines, (g) transfers to untouched task families, (h) produces measurably better successor improvement mechanisms. 

**Gate before confirmatory execution:** freeze confirmatory prereg (primary endpoint, MDE, multiplicity, splits/seeds/hashes), power-sized N (~77–84 paired for MDE 0.02 per observed SD), validated promotion/gate false-positive rate, untouched confirm+transfer partitions, adversarial leakage tests, clean-checkout reproduction. No confirmatory compute until dev evidence justifies and protocol is frozen.

## 5) Publication / reproducibility status

- Remote publication: **VERIFIED** (branch+commit exist publicly).
- Local reconciliation of key metrics: **COMPLETED** (matches raw published files cited above).
- Offline verifier/tamper rerun from clean remote checkout in this session: **NOT RUN HERE** (reported by package; rerun recommended in clean environment).
- GitHub README/evidence-index update push from this environment: **BLOCKED** (no authorized credentials/remote).

## 6) Official success statement (FIRME AI)

FIRME AI has successfully advanced the CAIN-42 RSI-X research program through executable research implementation, experimental diagnosis, evidence preservation, reproducibility engineering, cryptographic artifact manifests, public GitHub publication, and transparent scientific reporting. This is real engineering and evidence progress. It is **not** a claim of bounded/full/recursive/second-order RSI or AGI. Scientific breakthroughs remain earned only by preregistered, reproducible, independently replicated evidence.

**Status (unchanged):** AGI NOT ESTABLISHED. RSI EXPERIMENTAL. BOUNDED RSI NOT ESTABLISHED. FULL RSI NOT ESTABLISHED. SECOND-ORDER RSI NOT ESTABLISHED. RECURSIVE IMPROVEMENT NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0.

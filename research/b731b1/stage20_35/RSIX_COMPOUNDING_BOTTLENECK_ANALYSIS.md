# RSIX Compounding Bottleneck Analysis

Status: DRAFT RESEARCH ARTIFACT (read-only reanalysis of existing evidence; no new campaigns run)
Date: 2026-12-25
Author: session (automated analysis)
Scope commit (evidence source): db1ed59be0bcd354fc8a334caa2c382a80d37433 (research/b731b1)
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## 1. Evidence summary (frozen)
- Solver quality (sealed, 5 seeds): G0 0.4584 → G1 0.5648 (+0.1064) → G2–G9 flat (0.5648) → G10 0.5723 (+0.0075). Net G0→G10 +0.1139.
- Second-order (campaign2, n=30, in-sample yield): delta +0.00525, 95% CI [-0.02055, 0.03087], p=0.332. INCONCLUSIVE.
- Pilot (G0 vs G5, n=10): delta +0.00978, CI [-0.03085, 0.05004], p=0.314. INCONCLUSIVE.
- Transfer: synthetic task-family shifts only.
- Independent external replications: 0.

## 2. Bottleneck map (ranked by consequence)

### B1 — Metric validity (CRITICAL, blocks scientific interpretation)
- **Symptom:** Confirmatory uses in-sample `evaluate_policy().improvement` (dev-suite best score minus incumbent, same selection context). 
- **Evidence:** SO2 prereg dev findings: in-sample/validated correlation 0.15–0.21; in-sample mean ~0.19 vs validated ~0.06 (400 dev episodes). This means the measured "yield" is largely selection noise / optimistic bias, not validated discovery capability.
- **Root cause:** `evaluate_policy` selects best mechanism on dev tasks+selection seeds and reports that same score as improvement; no held-out measurement in the campaign2 metric.
- **Effect:** Even a statistically significant in-sample delta would not prove real second-order improvement. Current inconclusive result is uninterpretable as capability evidence.

### B2 — Statistical power / design (CRITICAL, blocks detection)
- **Symptom:** n=30, SD_diff=0.07403, MDE_80=0.0336 (17.9% relative) vs observed 0.00525.
- **Root cause:** Confirmatory sized too small for plausible effect sizes; no power justification in campaign2 prereg (prereg states decision rule but not MDE/power).
- **Effect:** Cannot distinguish null from small real effect.

### B3 — Search/policy representation ceiling (HIGH, blocks compounding)
- **Symptom:** G1-G9 exact plateau (0.5648 flat), only G10 tiny uptick (+0.0075).
- **Root cause:** Policy knobs are narrow (discovery_budget, invention_quota, accept_margin, selector parameters, etc.; see `improver/policy_improver.py` / `improver/self_modifier.py`). Mechanism generation is grammar/template-driven over human-authored primitives. Once easy knobs saturate on the fixed synthetic suite, mutation yields no validated gain.
- **Effect:** No compounding; "self-improvement" reduces to one-shot knob tuning.

### B4 — Evaluation objective / task sensitivity (HIGH)
- **Symptom:** Solver quality saturates near ~0.565-0.572 on synthetic bandit-like tasks; selected policies cluster (selection scores 0.163–0.302).
- **Root cause:** Fixed synthetic task family (best-arm identification REPAIR/MATH/CAUSAL/ROUTE/SCHED per code) with limited headroom and single-scalar quality; improver objective not aligned to generalizable discovery.
- **Effect:** Policy changes have little measurable effect; selection becomes noisy.

### B5 — Inheritance/compounding mechanism (MEDIUM)
- **Symptom:** Policy lineage exists, but improvement does not compound across generations.
- **Root cause:** Each generation selects by local dev improvement; no meta-objective rewarding transferable/validated yield, no credit assignment for downstream compounding, no archive/diversity pressure beyond narrow selection.
- **Effect:** Local greedy adoption can plateau or regress on held-out.

### B6 — Governance-to-execution binding gap (MEDIUM, blocks trusted execution)
- **Symptom:** Governance demo covers G0-G2 with receipts/ledger; real campaign scripts (`run_campaign*.py`) are not bound to the gateway in the same way.
- **Root cause:** Execution path and governance path are separable; no enforced receipt schema tying campaign run to commit+protocol hash+action type+approver+single-use expiry.
- **Effect:** A campaign could be run without gateway enforcement (governance is demonstrative, not yet mechanically unavoidable for all campaign entrypoints).

## 3. Deepest bottleneck (smallest set with highest leverage)
1. **B1 (metric validity)** — fix first. Without a validated metric, no power increase or architecture change can be scientifically interpreted.
2. **B2 (power/design)** — fix second, jointly with B1 via a preregistered validated-metric confirmatory design.
3. **B3 (representation ceiling)** — fix third. Needed for compounding, but only meaningful after B1/B2 provide a trustworthy signal.

B4/B5 follow from B3; B6 is parallel governance work.

## 4. What would NOT resolve the bottleneck
- Re-running the same n=30 in-sample campaign more times.
- Tuning knobs inside the existing policy space without a validated held-out metric.
- Claiming RSI from p-values near 0.05 on an invalid metric.
- Adding more generations over the same plateaued objective.

## 5. Minimal architectural changes (candidate set, not authorized for implementation)
- **M1 (metric):** Add `evaluate_policy_validated()` path: discovery on dev suite, final score on disjoint hold-out suite/seeds (as SO2 prereg specified). Report both; make validated yield primary.
- **M2 (design):** Preregister N>=400 paired episodes for 10% relative MDE (or N>=2000 per SO2 prereg) with drand-seeded randomness, frozen commit hash, bootstrap CI, Holm correction for multiple arms.
- **M3 (representation):** Expand improver action space beyond scalar knobs to structured search operators (e.g., mechanism-grammar mutations, candidate portfolio/diversity rules, schedule/allocation policies) with explicit budget accounting.
- **M4 (objective):** Optimize for validated hold-out yield + generalization gap penalty (not in-sample improvement alone).
- **M5 (governance):** Gateway wrapper required for any campaign entrypoint; receipt binds commit+protocol hash+action+approver+expiry+single-use.

All M1-M5 are proposals requiring explicit authorization, code review, and (for M2 execution) a signed campaign receipt.

# RSIX Next Confirmatory Preregistration (DRAFT — NOT AUTHORIZED FOR EXECUTION)

Status: DRAFT RESEARCH ARTIFACT (read-only reanalysis of existing evidence; no new campaigns run)
Date: 2026-12-25
Author: session (automated analysis)
Scope commit (evidence source): db1ed59be0bcd354fc8a334caa2c382a80d37433 (research/b731b1)
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## 0. Status
DRAFT ONLY. This document pre-specifies a confirmatory protocol. It does **not** authorize execution. Any run requires an explicit signed CAIN-42 authorization receipt binding the exact commit, frozen protocol hash, campaign identifier, action type, approver, expiration, and single-use nonce, plus independent verification plan.

## 1. Primary hypothesis and null hypothesis
- **H1 (primary, one-sided):** Under equal discovery compute, the selected RSI-X improver policy P* produces higher mean **validated discovery yield** than frozen baseline policy G0 on preregistered held-out tasks.
  - H1: E[Y_valid(P*) - Y_valid(G0)] > 0
- **H0:** E[Y_valid(P*) - Y_valid(G0)] <= 0

Secondary (Holm-adjusted if more than one primary is claimed):
- **H2:** P* beats RANDOM_EDIT baseline on validated yield (equal compute).
- **D1 (descriptive, non-confirmatory):** G0_2X (double compute) vs G0 — compute-sensitivity control, not a superiority claim.

## 2. Primary and secondary metrics
- **Primary:** `validated_yield = quality(best_mechanism_found_on_dev, heldout_suite, seeds_holdout) - quality(incumbent_baseline, heldout_suite, seeds_holdout)`. Dev suite used only for discovery/selection; holdout suite and holdout seeds disjoint and preregistered.
- **Secondary (diagnostic):** in-sample yield (to quantify in-sample/validated gap), acceptance rate, oracle-call count (must match budget), regret, per-domain quality, wall-clock/compute units.
- **Integrity metrics:** receipt verified, commit hash match, protocol hash match, determinism replay of N_replay episodes, ledger continuity.

## 3. Minimum scientifically meaningful effect
- Minimum meaningful effect: **+0.02 absolute validated-yield gain** over G0 (~10% relative to observed G0 in-sample baseline 0.188; to be re-expressed against validated baseline after authorized dev calibration). Below this, effect is unlikely to support compounding claims.
- Sensitivity floor reported for 0.01 and 0.03 absolute.

## 4. Power analysis and sample size
- Observed in-sample SD_diff = 0.07403 (n=30, campaign2). Validated SD may differ — dev calibration required before freezing N.
- For effect=0.02, SD=0.074, alpha=0.05 one-sided, power=0.80: n = ceil(((1.645+0.8416)*0.074/0.02)^2) = 85 paired episodes.
- Conservative target: **N=400** (>=80% power for effect>=0.0092 given SD=0.074; margin for SD inflation).
- High-confidence target (per SO2 prereg): **N=2000** (>=~99% power for effect 0.013 at SD~0.12; ~50% for 0.0065).
- **Draft chosen target:** N=400 primary confirmatory; N=2000 stretch if authorized. Final N frozen after dev calibration of validated SD_diff.

## 5. Frozen baselines and controls
- G0 frozen policy (exact config hash recorded).
- Selected candidate policy P* (frozen before confirmatory; selection rule preregistered).
- RANDOM_EDIT baseline (fresh mutation of G0 per episode, budgets reset to G0).
- G0_2X compute control (double discovery budget) — descriptive only.
- No-inheritance baseline (descriptive, if included).

## 6. Randomization and seed policy
- Seeds derived from a public drand beacon round committed before execution; `salt = "RSIX-SO2-CONF|<beacon_hex>|<episode_i>"`.
- Episode index i=0..N-1 fixed. Paired: all arms share same episode salt/suite.
- No reordering, no post-hoc exclusion except preregistered machine-failure criteria.

## 7. Compute-budget matching
- All primary arms: identical discovery_budget, eval_budget, dev_per_domain, selection seeds, model calls (if any), wall-clock cap per episode.
- G0_2X only differs in budget and is labeled non-comparable for superiority.
- Oracle-call counts logged and asserted equal for equal-budget arms.

## 8. Exclusion criteria (preregistered)
- Machine/infrastructure failure preventing episode completion (logged).
- Determinism violation (same inputs produce different outputs) — triggers investigation, not silent exclusion.
- No exclusion based on outcome, quality, or direction.

## 9. Statistical analysis
- Primary: paired mean difference, one-sided test, alpha=0.05 (0.025 per arm when Holm-corrected over H1/H2).
- 95% bootstrap CI (percentile, B>=20000, preregistered bootstrap seed derived from beacon).
- Report effect size, SD, SE, CI, p, and practical magnitude relative to baseline.
- Multiplicity: Holm correction over primary hypotheses {H1,H2}.
- Secondary analyses labeled secondary.

## 10. Independent verification requirements
- All inputs (code commit, protocol hash, beacon round, seeds, configs) published in evidence pack.
- Independent verifier recomputes metrics from raw episode logs and checks protocol hash / commit / receipts.
- At least one independent reproduction on different machine/operator required before any "supported" claim (still not "established RSI").

## 11. Explicit PASS / FAIL / INCONCLUSIVE criteria
- **PASS (supported, narrow):** H1 (and any claimed secondary primary) passes Holm-corrected one-sided alpha with 95% CI lower bound > 0 on validated yield; compute budgets matched; no integrity violations; reproducible from artifacts. Claim limited to "narrow second-order improvement supported in this synthetic harness under this protocol".
- **FAIL (not supported):** direction negative/null with adequate power (CI excludes minimum meaningful positive effect) OR integrity failure.
- **INCONCLUSIVE:** CI crosses 0 and does not exclude minimum meaningful effect; or power/sizing violated; or integrity anomaly. No RSI claim.

## 12. Governance / authorization (required before execution)
Execution is BLOCKED until a signed CAIN-42 authorization receipt exists with: exact repo+commit, frozen protocol hash (SHA-256 of this file + code manifest), campaign_id, action_type=`confirmatory_so2_run`, approver identity+signature, expiration, single-use nonce, resource limits. Gateway must verify receipt before first episode. Results logged to hash-chained ledger.

## 13. What a PASS would NOT mean
Not AGI. Not established RSI. Not full RSI-X closure. Not cross-domain transfer. Not independent replication. Not compounding by itself.

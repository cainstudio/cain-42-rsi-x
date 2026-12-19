# C4 Preregistration — Confirmatory Second-Order Test (RSI-X)

**Status:** PREREGISTERED (code + preregistration committed before any confirmatory data generation).  
**Date:** 2026-12-19  
**Branch:** `research/audit-and-c2plus`  
**Rule:** Commit this preregistration and `run_c4.py` first. Generate confirmatory data only from that committed revision. Do not tune hyperparameters after seeing confirmatory outcomes.

## 1. Research question

Does a selected improver policy produce higher mechanism-discovery yield than frozen G0 under equal discovery budget, when evaluated on separate confirmation tasks?

This tests **second-order improver benefit** (a component relevant to RSI claims). It does **not** by itself establish full RSI, AGI, compounding, or autonomous invention.

## 2. Primary hypothesis (one-sided, preregistered)

- H1: `mean(yield_selected - yield_frozen_g0) > 0` on paired confirmation episodes.
- H0: `mean(yield_selected - yield_frozen_g0) <= 0`.

Primary metric: per-episode discovery yield improvement reported by `evaluate_policy` (best discovered mechanism score minus baseline mechanism score) on the episode's dev suite, as used in prior RSI-X second-order experiments; plus independent confirmation-suite validation gain recorded as secondary.

## 3. Groups (all compared)

All groups use the **same discovery budget** and **same eval budget** unless explicitly labeled:

1. `frozen_g0` — `DEFAULT_POLICY` (G0), no mutation.
2. `selected_improver` — policy selected once by preregistered screen on dev-only screen tasks (no confirmation data used).
3. `random_policy` — one random policy mutation sampled from the same mutation operator (fixed seed).
4. `no_change` — explicit identity control (copy of G0, mutation applied = none).
5. `extra_compute` — frozen G0 with **2x discovery budget** (control for “more compute explains gains”). Reported separately; not used as the equal-budget primary comparison.

## 4. Design

- **Paired episodes:** `N >= 25` paired confirmation episodes per group (default 30).
- **Pairing:** same episode index uses the same confirmation task salt/seed family across all groups.
- **Separation:** screen/dev salts, holdout (if used), and confirmation salts are disjoint (`c4_screen_*`, `c4_confirm_*`).
- **Selection rule (fixed before confirmation):** generate `K=8` candidate policies from G0 using `propose_policy_mutation` with fixed RNG seed `20261219`; evaluate each on `S=3` screen episodes (dev-only, same budget as primary); select argmax mean screen yield. The selected policy is frozen before confirmation.
- **Budgets (equal-budget primary):** discovery_budget=24, eval_budget=16, dev_per_domain=3, invention_quota as policy specifies (<=4 for fairness; capped in runner). `extra_compute` uses discovery_budget=48.
- **Seeds:** evaluation seeds fixed `[0]` inside policy eval (matching prior harness) and confirmation episodes indexed 0..N-1; validation uses fixed seeds `[0,1]` on confirmation validation suite.
- **No peeking:** no confirmation metrics inspected until all N episodes complete.

## 5. Statistics / decision rules

- Report per-group mean, SD, 95% CI (bootstrap or t-interval; both logged).
- Primary test: paired mean delta (`selected - frozen_g0`) with 95% CI and two-sided p-value (randomization/permutation or paired t; report both).
- **Claim rule:** “second-order improver benefit supported (this harness)” only if primary delta > 0 and 95% CI excludes 0 and selected > random and selected > no_change on the primary metric. Otherwise **INCONCLUSIVE / NOT SUPPORTED**.
- **No claim upgrade** to full RSI/AGI/autonomous invention from this test alone.

## 6. Controls / integrity

- Equal compute for primary comparison (same discovery/eval budget).
- Random, no-change, and extra-compute controls included.
- Confirmation tasks disjoint from screening.
- Raw per-episode JSON saved.
- Deviations logged in `DEVIATIONS.md`; any deviation invalidates confirmatory claim.

## 7. Power note (honest)

Prior pilot observed high variance and near-zero/negative delta. N=30 paired episodes is a minimum pragmatic confirmatory size, not a guarantee of power for tiny effects. If CI is wide and crosses 0, result is INCONCLUSIVE.

## 8. Outputs

- `experiments/c4_second_order_confirmatory/results.json` (raw, per-episode)
- `experiments/c4_second_order_confirmatory/summary.json` (aggregates)
- `experiments/c4_second_order_confirmatory/DEVIATIONS.md`

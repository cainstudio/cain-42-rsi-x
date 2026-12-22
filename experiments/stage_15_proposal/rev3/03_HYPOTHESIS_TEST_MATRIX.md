# Stage 15 rev3: hypothesis-to-test matrix

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**UNFROZEN. UNAUTHORIZED.**

## Notation

- **CI:** two-sided 95% CI from the replicate-, library- or donor-clustered bootstrap (10,000 resamples; SAP §5), computed at the family-adjusted level where stated.
- **SESOI_g** = 0.01 truth gain. **SESOI_r** = 0.3 truth-confirmed retains per lineage.
- **α_fam** = 0.05/3. This is the Bonferroni split across the three confirmatory families, and it applies to public claims.

## Verdict rules (one set for every row; SAP §7)

| Verdict | Rule |
|---|---|
| **SUPPORTED** | The test passes at its α, the CI at the adjusted level excludes 0, **and** the point estimate is ≥ SESOI |
| **TRIVIAL** | The CI excludes 0 but the point estimate is below SESOI. This is not support |
| **NO EFFECT** | TOST equivalence: the (1 − 2α) CI lies entirely inside ±SESOI |
| **INCONCLUSIVE** | Anything else: the CI includes 0 and extends beyond ±SESOI |
| **NOT TESTABLE** | A precondition failed: manipulation check, generation-0 equality or sealed domains |
| **INCOMPLETE** | An integrity or budget stop, or missingness above 5% |

**Pre-data planning label (rev3), not a verdict on data:** **INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET.** The design cannot reach adequate power at the preregistered minimum effect within the authorised budget. Such a hypothesis receives a descriptive estimate only, and no claim can rest on it. It currently applies to H8, and through it to R6.

**Power caveat (rev3, `09` §4):** SUPPORTED requires significance **and** a point estimate ≥ SESOI. At a true effect exactly equal to the SESOI, P(SUPPORTED) is therefore only about 0.5 for a single comparison and about 0.25 for a 3-way conjunction, whatever n is. The design reliably supports (P ≥ 0.8) true effects of about 1.25× SESOI (H2, H3) to about 1.5× SESOI (R2, R5). A human decision on this is pending (`13` X4).

## Matrix

| ID | Hypothesis | Part / cells | Primary endpoint | Test and α | n | Falsified (→ NO EFFECT) when | INCONCLUSIVE when | Stage 14 finding addressed |
|---|---|---|---|---|---|---|---|---|
| H1 | The system improves itself (first order) on independent truth tasks | I, all cells | P1: generation-12 vs start, paired truth gain | One-sample, replicate-clustered, α_fam | 82 × 8 | Equivalence within ±0.01, or CI upper bound < 0 | CI includes 0 and extends beyond ±0.01 | Central question #1 (re-confirm with new salts) |
| H2a | Improvement is sustained after the early phase | I, A1B1C1 vs A0B0C0 | P2: truth gain from generation 4 to 12 | Paired, α_fam/2, also against the A/A 95% range | 82 | Equivalence within ±0.01 | Otherwise | I1, H3 (generation-0 dominance) |
| H2b | Second-or-later genuine retains increase | I, A1B1C1 vs A0B0C0 | Q2: truth-confirmed retains with index ≥ 2 | Paired, α_fam/2 | 82 | Equivalence within ±0.3 | Otherwise | C1 collapse (TR 0.003) |
| H3a | Exhaustion escape raises P1 | I, main effect of A | P1 | Factorial contrast, Holm (3) within α_fam | 82 | Equivalence within ±0.01 | Otherwise | E1 |
| H3b | Behavioural dedup raises P1 (low prior) | I, main effect of B | P1 | as H3a | 82 | as H3a | as H3a | E6, C4 |
| H3c | Gate recalibration raises P1 | I, main effect of C | P1 | as H3a | 82 | as H3a | as H3a | E2, G1 |
| M-A | A raises the post-first-retain f1 | I, A1 vs A0 | f1 after the first retain | Exploratory, no α claim | 82 | — | — | E1 mechanism |
| M-C | C raises the post-first-retain f3 | I, C1 vs C0 | f3 after the first retain | Exploratory | 82 | — | — | E2 mechanism |
| S3 | False-retain rate is at most 5% | I, per cell | Share of retains with truth gain ≤ 0 | One-sided Clopper–Pearson upper bound ≤ 0.05 | 82 | Upper bound > 0.10 → gate miscalibrated in practice | Upper bound in (0.05, 0.10] | E4 |
| D1 | Oracle gate unlocks sustained gains (optional) | I-diagnostic | Q2 | Descriptive upper bound | 82 | If D1's Q2 ≈ A1B1C1's, gate power is not binding | — | E2 |
| H4a | Validated content beats selection-matched content | II, V vs U | P1 | Paired, IUT component, α_fam | 88 | Equivalence V − U within ±0.01 | Otherwise | L1, B7 |
| H4b | Validated beats scrambled | II, V vs S | P1 | as H4a | 88 | as H4a | as H4a | L1, H4 |
| H4c | Validated beats empty | II, V vs E | P1 | as H4a | 88 | as H4a | as H4a | L1–L3 |
| H4d | The benefit is carried by inherited primitives | II, V incumbents knocked out vs U knocked out | Ablation drop in truth | Paired difference of drops, α_fam | 88 | Drop ≤ 0 or equivalent to U's drop | Otherwise | Stage 13 F1 vs Stage 14 L1 conflict |
| H5 | Inheritance transfers to unseen domains | II-T, V vs U, S, E on set A | Truth-confirmed retains; P1 on set A | IUT, α_fam | 88 | Equivalence within ±0.3 | Otherwise | Central question #3 |
| H6a | The learned process beats the naive process at improving | III, T-learned vs T-naive | IR on set B (co-primary IR_post) | Paired by donor, IUT component, α_fam | 131 | Equivalence within ±0.3 | Otherwise | I5 |
| H6b | …beats a scrambled process | III, vs T-scrambled | IR | as H6a | 131 | as H6a | as H6a | Selection and structure control |
| H6c | …beats an equal-exposure process with credit decoupled | III, vs T-yoked | IR | as H6a | 131 | as H6a | as H6a | "Running vs learning from improvement" |
| H6d | The donor process actually changed (precondition) | III donors | D(θ) (`10`) | median D ≥ τ = 0.147 **and** the lower 95% CP bound on the share of donors with D ≥ τ is ≥ 0.50 | 131 | Fails → Part III NOT TESTABLE | — | B13, C5 |
| H7 | Dose-response | III, α ∈ {0, 0.25, 0.5, 1} | IR | Mean per-donor OLS slope, donor-clustered, α_fam; slope ≥ 0.3 | 131 (power 0.95) | Slope CI within ±0.3 per unit α, or slope < 0 | Otherwise | C4 |
| H8 | The transplant benefit persists to a second hop (recipient's learned state helps fresh recipients) | III, Hop2-learned vs Hop2-naive (optional cells) | IR | **Estimation only.** Point estimate and 95% CI | 131 (power 0.32 at the 0.15 minimum; 0.80 needs 362) | — (no verdict) | — | **INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET** (C4) |
| H9 | Independent reproduction of H6a–c | R, new salts, new donors, different operator | IR | IUT at α = 0.05 | 103 | Any component fails, or direction reversed | Underpowered or incomplete | I6 |

## Claim dependencies

| Claim | Requires |
|---|---|
| R1 | H1 |
| R2 | H4a ∧ H4b ∧ H4c ∧ H4d |
| R2T | R2 ∧ H5 |
| RS | H3a, H3b, H3c, each separately (human-designed intervention effects; not self-improvement) |
| R4 | H2a ∧ H2b |
| R5 | H6d ∧ H6a ∧ H6b ∧ H6c |
| R5 (reproduced) | R5 ∧ H9 |
| R6 | R5 ∧ H7 ∧ H8 ∧ H9 (with two hop) — **INSUFFICIENTLY TESTABLE in rev3; no R6 claim can result from Stage 15** |

- No verdict for one claim can be borrowed from another claim's row.
- A failed precondition makes the rows below it NOT TESTABLE. It never makes them NO EFFECT.

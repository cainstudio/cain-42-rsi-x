# Stage 15 rev3: power analysis

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**Source.** Every number below comes from `python3 -I power15_rev3.py`, recorded byte for byte in `power15_rev3_output.json`. The script does arithmetic and Monte Carlo on synthetic normal data, with seed 15 and 3,000–4,000 simulations per scenario. It runs no oracle.

**Status.** This is an internal calculation by the authoring AI system. It is **not** external review.

## 0. Inputs and assumptions

| Input | Value | Evidence | Weakness |
|---|---|---|---|
| Paired SD of the truth gain, Part I | 0.0254 | Stage 14 `D14L_CF_ANALYSIS.json`: largest pairwise SD of cumulative confirmed gain, n = 32 per variant | Proxy: G = 8 (Stage 15 uses 12), library on, the confirm suite rather than the truth suite, no factors A, B or C |
| Paired SD of the truth gain, Part II | 0.0238 | same | same |
| Paired SD of truth-confirmed retains per lineage | 0.878 | same (confirmed ≥ 2nd-cycle retains) | Proxy for IR on **sealed** domains, whose variance is unknown |
| SESOI, truth gain | 0.01 | Committed in v1, ee7ca8a, before the variances were inspected | — |
| SESOI, retains | 0.3 per lineage | same | — |
| Type I error | α = 0.05 per family. Bonferroni over 3 families gives α_fam = 0.0167. H2a and H2b share α_fam/2 = 0.00833, two-sided. H3a–c use Holm at α_fam, planned at the worst case α_fam/3 | SAP §4 | Bonferroni is conservative when the families are correlated |
| Test model for planning | Paired t, normal outcomes, and a normal shift with a t critical value. The SAP analysis itself uses a cluster bootstrap plus a mixed model | — | Count outcomes are discrete; the bootstrap differs slightly |

The variance pilot (16 disjoint replicates, before freeze) recomputes n from the upper one-sided 80% confidence bound of each SD. **n may only go up.**

## 1. H2, the Part I sustained-improvement test: 48 vs 82 replicates

**Significance power** (two-sided, α = 0.00833) at true effects in truth gain. The SESOI is 0.01 and is unchanged.

| SD scale | n | 0.005 | 0.0075 | **0.01** | 0.0128 | 0.015 | 0.02 | MDE (power 0.8) | TOST power at true 0 (±0.01) |
|---|---|---|---|---|---|---|---|---|---|
| 1.0× | 48 | 0.08 | 0.24 | **0.49** | 0.77 | 0.91 | 1.00 | 0.0132 | 0.19 |
| 1.0× | **82** | 0.18 | 0.49 | **0.81** | 0.97 | 1.00 | 1.00 | 0.0099 | 0.74 |
| 1.25× | 48 | 0.05 | 0.13 | 0.28 | 0.52 | 0.70 | 0.95 | 0.0165 | ≈ 0 |
| 1.25× | 82 | 0.10 | 0.29 | 0.56 | 0.83 | 0.94 | 1.00 | 0.0124 | 0.32 |
| 1.5× | 48 | 0.03 | 0.08 | 0.18 | 0.34 | 0.49 | 0.81 | 0.0198 | ≈ 0 |
| 1.5× | 82 | 0.07 | 0.18 | 0.37 | 0.63 | 0.81 | 0.98 | 0.0149 | ≈ 0 |

The Monte Carlo check at 0.01 agrees with the formula: 0.495 at n = 48 and 0.806 at n = 82.

**Probability of each verdict** (Monte Carlo, SD 1.0×):

| Truth | n | SUPPORTED | TRIVIAL | NO EFFECT | INCONCLUSIVE |
|---|---|---|---|---|---|
| 0 (null) | 48 | 0.002 | 0.002 | 0.22 | **0.78** |
| 0 (null) | 82 | 0.001 | 0.004 | **0.73** | 0.27 |
| 0.005 | 48 | 0.07 | 0.02 | 0.09 | 0.82 |
| 0.005 | 82 | 0.04 | 0.15 | 0.25 | 0.56 |
| 0.01 | 48 | 0.44 | 0.04 | 0.01 | 0.52 |
| 0.01 | 82 | 0.50 | 0.30 | 0.01 | 0.18 |
| 0.015 | 48 | 0.89 | 0.01 | 0.00 | 0.10 |
| 0.015 | 82 | 0.96 | 0.04 | 0.00 | 0.01 |

**Compute difference.** Going from 48 to 82 replicates adds 8 × 34 × 12 × 1,648 = **5.38 M runs** (Part I goes from 7.59 M to 12.97 M). The A/A twins are unchanged.

**Does 82 materially improve the decision? Yes, mainly for the null case.**
- With 48 replicates, if the true sustained effect is zero, the experiment returns INCONCLUSIVE 78% of the time. It would almost never be able to say NO EFFECT, which is the outcome Stages 13 and 14 make most likely.
- With 82 replicates it says NO EFFECT 73% of the time.
- At a true effect of 0.01, significance power rises from 0.49 to 0.81.
- **Recommendation: n = 82.** It is now the rev3 design value; the reviewer can revert it.
- 88 replicates would give TOST power 0.80 rather than 0.74, for +0.95 M runs. That option is offered and not adopted.

**Variance risk.** If the true SD is 1.25× the proxy, even 82 replicates give only 0.56 power at the SESOI. The pilot rule then forces a larger n (about 128 at 1.25×). That is why the pilot exists. The SESOI is not changed.

## 2. Transplantation: H6, the H7 dose-response and the H8 two-hop test

| Item | Value |
|---|---|
| Minimum meaningful effects | H6: 0.3 retains (T-learned minus each control). H7: slope 0.3 retains per unit α, meaning the full dose gives the H6 minimum. H8: **0.15** retains, taken from rev2's preregistered rule "hop-2 effect ≥ 50% of the hop-1 effect" with hop-1 minimum 0.3 |
| Expected variance | Per-lineage SD 0.878/√2 = 0.621. Per-donor OLS slope over α ∈ {0, 0.25, 0.5, 1} (Sxx = 0.547): SD 0.840. Hop-2 and dose-arm SDs are **assumed** equal to hop-1, because no hop-2 data exist |
| Multiplicity | Each test at α_fam = 0.0167, two-sided. H6a–c are an intersection–union test |
| Donors and recipients | 131 donors. Each donor has 4 core recipient lineages plus 2 dose lineages (6 × 131 = 786 recipient lineages) and, optionally, 2 hop-2 lineages (262) |

**Power at n = 131 for true effects scaled from the minimum.** Smaller donor change is modelled as a proportionally smaller effect, for example scale 0.5 for half the effect.

| Effect scale | H6 per test | H6a–c joint (Monte Carlo) | H7 | H8 |
|---|---|---|---|---|
| 0.33 | 0.13 | ≈ 0.00 | 0.14 | 0.04 |
| 0.5 | 0.32 | ≈ 0.03 | 0.35 | 0.07 |
| 0.67 | 0.58 | 0.34 | 0.63 | 0.13 |
| **1.0** | 0.93 | **0.83** | **0.95** | **0.32** |
| 1.5 | 1.00 | ≈ 1.00 | 1.00 | 0.69 |

The H6a–c joint value at scale 0.33–0.5 uses the independence approximation; the 0.67 and 1.0 rows are Monte Carlo. The probability that H6a–c and H7 all pass at scale 1.0 is 0.83 (Monte Carlo).

**Required donors.**

| Requirement | Donors |
|---|---|
| H7 at power 0.8 | 85 (affordable within 131) |
| **H8 at power 0.8** | **362** |
| H8 at power 0.9 | 466 |

**Joint probability of all R6 requirements under the current design:** P(H6a–c ∧ H7) × P(H8) × P(reproduction of H6a–c at n = 103) ≈ 0.83 × 0.32 × 0.80 = **0.21**.

**An R6-testable design** gives each of 4 blocks (H6a–c, H7, H8, and a reproduction that includes its own two-hop test) power 0.946, for joint power 0.8. It needs **550 main donors and 595 reproduction donors**, or about **+96 M runs** on top of the full programme.

**Classification (rev3):**
- **H6a–c and H7** are adequately powered at the minimum effect: 0.83 joint and 0.95.
- **H8 is INSUFFICIENTLY TESTABLE UNDER THE CURRENT BUDGET.** Its cells are optional and estimation-only.
- **R6 cannot be established by Stage 15.**
- **Sensitivity.** If donor changes are only two-thirds as effective as assumed, the R5 joint power falls to 0.34. If they are half as effective, it falls to about 0.03. A real but smaller transplant effect would most likely come out INCONCLUSIVE, not NO EFFECT.

## 3. Updated sample sizes

| Part | rev2 | rev3 | Reason |
|---|---|---|---|
| I | 48 | **82** | H2 power [C1] |
| II | 86 | **88** | t-based n [C3]; the exact noncentral t in the rev3 audit gives 88, not 87 (`14` A3) |
| III | 130 | **131** | t-based n [C3] |
| Reproduction | 102 | **103** | t-based n [C3]; scope reduced to H6a–c |

## 4. Probability of a SUPPORTED verdict: a new finding (X4)

SUPPORTED requires significance **and** a point estimate ≥ SESOI. At a true effect exactly equal to the SESOI, the point estimate falls below the SESOI about half the time, whatever n is. The "power 0.8" figures above are significance power only.

| True effect | H2 (n = 82) | H3 main effect (n = 82) | R2: H4a–c all (n = 88) | R5: H6a–c all (n = 131) |
|---|---|---|---|---|
| 1.0 × SESOI | 0.50 | 0.50 | **0.25** | **0.25** |
| 1.25 × SESOI | 0.82 | 0.97 | 0.67 | 0.67 |
| 1.5 × SESOI | 0.96 | 1.00 | 0.94 | 0.95 |

**What this means.** As written, the design reliably supports true effects of about 1.25× SESOI (Part I) and about 1.5× SESOI (R2, R5).

**Options for the human reviewer.** I recommend A.
- **(A) Keep the rule and state this plainly.** The rule is conservative.
- **(B) Redefine TRIVIAL** as "significant, and the upper adjusted CI bound is below the SESOI". SUPPORTED would then mean significant and not shown to be trivial. This raises P(SUPPORTED) at the SESOI to about the significance power, but it is a weaker claim.
- **(C) Keep the rule and raise n.** This does not fix the cap at the SESOI. It only helps for effects above it.

This document does not choose.

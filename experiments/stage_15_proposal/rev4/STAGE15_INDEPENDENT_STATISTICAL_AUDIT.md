# Stage 15 rev4: independent statistical adversarial audit

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

**Who did this.** The same AI system that wrote rev1–rev3. The audit is independent in **method**, not in **person**: it is not external review (X3 stays OPEN).

**Method.** `stat_audit15_rev4.py` imports nothing from rev3's power or audit scripts.
- Variance inputs are re-derived from the raw Stage 14 rows (`experiments/stage_14/data/cf14/cf14_rows.jsonl`).
- t quantiles come from `numerics_rev4.py` (incomplete-beta route), validated 70/70 against closed forms and Monte Carlo (`test_numerics_rev4_output.json`).
- Power is computed twice: an exact simulation of the t statistic from its sufficient statistics (40,000 draws), and a normal-shift formula with the exact t critical value. Conjunctive claims are simulated with the shared treatment cell.
- Output: `stat_audit15_rev4_output.json`, reproduced byte for byte by the verifier.

Status of every number below: **VERIFIED** (recomputed and reproducible). The design choices they bear on stay **PROPOSED** or **OPEN**.

## 1. Inputs

| Input | rev3 | rev4 from raw rows | Note |
|---|---|---|---|
| Paired SD, gain, Part I | 0.0254 | 0.0254 | max over the three variant pairs |
| Paired SD, gain, Part II | 0.0238 | 0.0238 | C_REPRO − C_SCR |
| Paired SD, retains | 0.878 | 0.8776 | counts a retain as confirmed when confirm gain > 0 |
| Same, with Stage 15's δ = 0.02 rule | — | ≤ 0.568 | rev3's proxy is conservative for the SD; counts are sparser, so normal approximations are rougher |

## 2. Power at the SESOI

| Test | n | α (two-sided) | Power, SD ×1.0 (exact sim) | SD ×1.25 | n for 0.8 (×1.0 / ×1.25) |
|---|---|---|---|---|---|
| H2a gain, generation 4→12 | 82 | 0.00833 | 0.803 | 0.560 | 82 / 126 |
| **H2b second-or-later retains** | 82 | 0.00833 | **0.649** | 0.418 | **107** / 165 |
| H3 main effect (worst Holm step) | 82 | 0.00556 | 1.000 | 0.997 | 25 / 37 |
| H4 one component | 88 | 0.0167 | 0.930 | 0.762 | 62 / 96 |
| H5 one component | 88 | 0.0167 | 0.777 | 0.551 | 93 / 143 |
| H6 one component | 131 | 0.0167 | 0.929 | 0.760 | 93 / 143 |
| H7 dose slope | 131 | 0.0167 | 0.949 | 0.801 | 85 / 131 |
| H8 two hop | 131 | 0.0167 | 0.321 | 0.196 | 361 / 563 |
| H9 one component | 103 | 0.05 | 0.931 | 0.785 | 69 / 107 |

**Joint (intersection-union) power:**

| Claim | SD ×1.0 | SD ×1.25 |
|---|---|---|
| R2 = H4a ∧ H4b ∧ H4c (n 88) | 0.841 | 0.547 |
| **H5, three controls (n 88)** | **0.569** | 0.295 |
| R5 = H6a ∧ H6b ∧ H6c (n 131) | 0.835 | 0.546 |
| H9 reproduction (n 103) | 0.839 | 0.591 |
| R5 and H9 both | 0.701 | 0.322 |
| **R4 = H2a ∧ H2b** (bounds: independence / perfect dependence) | **0.525–0.652** | 0.229–0.410 |

**Agreement with rev3** on the figures rev3 reported: H2a 0.803 vs 0.805; R5 0.835 vs 0.83; H7 0.949 vs 0.951; H8 0.321 vs 0.323; H8 n 361 vs 362; R2 0.841 vs 0.84. All within 0.02 (or 2 donors).

**New finding F1 (X16).** rev3 reported power only for H2a. H2b, the other half of R4, has power 0.649, so R4 itself has power 0.53–0.65. H5 (and therefore R2T) has joint power 0.569. Either n rises (H2b needs 107 for 0.8 on its own; the n for H5's three-way joint power was not computed in rev4) or H2b and H5 are demoted to secondary before freeze.

## 3. Equivalence (TOST) power at a true zero

| Test | SD ×1.0 | SD ×1.25 |
|---|---|---|
| H2a (±0.01) | 0.736 | 0.318 |
| H2b (±0.3) | 0.480 | 0.075 |
| H3 main effect (±0.01) | 1.000 | 0.998 |
| H4 component (±0.01) | 0.923 | 0.679 |
| H6 component (±0.3) | 0.919 | 0.667 |

A true null in H2b ends as INCONCLUSIVE about half the time, not NO EFFECT.

## 4. Multiplicity (new finding F2, X14)

Eight claim families each spend α_fam = 0.0167: H1; the H2 pair; H3a–c (Holm); R2; H4d; H5; R5; H7.
- Under the global null, with independent statistics, P(at least one false directional claim) ≈ **0.041**. It stays below 0.05 only because intersection-union claims almost never pass when all their components are null.
- Under a least-favourable configuration (every IUT with all but one component truly positive) the directional bound is **0.067**; the two-sided union bound is 0.133.
- The SAP sentence "Any public claim must survive it" therefore promises programme-wide control that the allocation does not deliver. Options for the operator: declare per-family control and print the programme bound next to every claim; split α within each part; or a fixed gatekeeping order within each part.

## 5. Missing data (new finding F3, X15)

The SAP imputes a missing treatment value with the treatment cell's minimum and a missing control value with the control cell's maximum, and also requires complete-case analysis to pass. MCAR missingness in both cells:

| Missing per cell | H2a (n 82) worst-case and complete-case both | H6 component (n 131) |
|---|---|---|
| 0% | 0.800 | 0.932 |
| 1.25% | 0.650 | 0.773 |
| 2.5% | 0.471 | 0.645 |
| 5% (the INCONCLUSIVE limit) | 0.195 | 0.160 |

One unrecoverable lineage in 82 costs 15 points of power. The rule is conservative, but it makes ordinary attrition decisive. A prespecified tipping-point (δ-adjusted) analysis is the usual conservative alternative; the choice is the operator's.

## 6. Sample-size escalation (pilot rule)

Rule: an external pilot of m replicates on disjoint seeds; n recomputed from the upper one-sided 80% bound of the pilot SD; n may only increase. Planned n = 82; cap = 128 (the n needed at SD ×1.25).

| m (pilot replicates) | True SD | Median n | 90th pct n | P(n > cap) | Final-test type I (nominal 0.00833) |
|---|---|---|---|---|---|
| 10 | ×1.0 | 125 | 220 | 0.479 | 0.0085 |
| 20 | ×1.0 | 108 | 160 | 0.289 | 0.0100 |
| 40 | ×1.0 | 99 | 129 | 0.102 | 0.0053 |
| 40 | ×1.25 | 153 | 201 | 0.774 | 0.0095 |

(type I simulated with 4,000 draws; Monte Carlo SE ≈ 0.0014.)

**Answer to the question asked.** Yes, the pilot rule can raise n without outcome-dependent stopping and without changing the estimand, under three conditions that must be written into the prereg:
1. The pilot is external: its outcome data never enter the confirmatory analysis.
2. Only a variance estimate leaves the pilot, computed from A/A twin differences and within-cell spread, never a treatment contrast.
3. n may only increase, and the budget-cap decision depends only on that variance estimate.

What breaks error control is outcome-dependent stopping: an unadjusted second look at n = 41 and n = 82 gives type I **0.086** at nominal 0.05. A specific unblinded "promising zone" increase gave 0.052; it is prohibited anyway, because its inflation depends on its details.

**New finding F4 (X5).** With m = 20 the rule pushes n past the cap 29% of the time even when the proxy SD is right. The pilot needs m ≥ 40.

## 7. Donor eligibility (H6d) and attrition

- Clopper–Pearson rule: the lower 95% bound on the share of donors with D ≥ τ must be ≥ 0.5. Minimum count k: 78 of 131; 74 of 125; 71 of 118; 64 of 105.
- P(rule passes | true share changed): 0.58 at 60%; 0.918 at 65%; 0.996 at 70%.
- Intention to treat keeps every donor. If only a share π of donors transmit an effect, R5 joint power is 0.843 (π = 1), 0.544 (0.8), 0.293 (0.65), 0.113 (0.5).
- Attrition to 118 donors: H6 component 0.901, H7 0.927.

A NOT TESTABLE outcome for Part III is a realistic result, not an edge case.

## 8. H7 and H8

H7 is well powered (0.949). That shows only that a one-hop dose-response is detectable. It says nothing about a second hop. H8 stays **NOT TESTABLE** (INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET): power 0.321, 361 donors needed. No second-order claim can come from Stage 15.

## 9. Summary of audit findings

| ID | Finding | Blocker |
|---|---|---|
| F1 | H2b (0.649) and H5 (joint 0.569) underpowered; R4 0.53–0.65 | X16 (new) |
| F2 | Programme-wide error control not delivered by the allocation (least-favourable 0.067) | X14 (new) |
| F3 | Worst-case imputation plus complete-case: 2.5% missing halves H2a power | X15 (new) |
| F4 | Pilot of 20 replicates over-inflates n; needs ≥ 40 | X5 |
| F5 | rev3's gate acceptance rule invalid under lineage clustering (12.4% vs 5%) | X6 (`STAGE15_GATE_CALIBRATION_PROTOCOL.md`) |
| — | rev3's headline powers reproduce within 0.02 | — |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

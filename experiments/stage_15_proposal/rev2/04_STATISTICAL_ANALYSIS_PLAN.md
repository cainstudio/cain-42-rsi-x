# Stage 15 rev2: statistical analysis plan (SAP)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**UNFROZEN. UNAUTHORIZED.** This plan becomes binding only once a frozen copy has been hashed and granted. After freeze, any change is a documented deviation, never an edit.

## 1. Units, clustering and dependence

| Part | Independent unit | Nested or dependent structure | Bootstrap resampling unit |
|---|---|---|---|
| I | Replicate. Its suites and base proposal stream are shared by its 8 cells and its A/A twins | Generations within a lineage; the cells of a replicate | Replicate (keeps all of its cells and generations together) |
| II | Replicate = one pool lineage. Its V, U and S libraries come from that pool lineage | Library within replicate, which makes the library a random effect | Replicate |
| III | Donor. Its recipients, its dose arms and its hop-2 lineage all derive from it | Hop-2 recipients are nested in the T-learned recipient | Donor |
| R | Reproduction donor | as III | Donor |

**Lineage dependence across parts.**
- 48 of Part III's 130 donors are Part I's A1B1C1 lineages.
- Parts I and III are therefore not independent. The Bonferroni split across families (§4) does not assume independence.
- A sensitivity analysis repeats Part III using only the 82 top-up donors.

**Correlated replicates.** Per-replicate salts make replicates independent draws of tasks and seeds. Nothing is pooled across replicates before the clustered bootstrap is applied.

## 2. Endpoints, exactly

- **P1.** Paired mean truth-score difference, generation-G incumbent minus start program. Computed on the replicate's truth suite: 400 runs, common random numbers.
- **P2.** The same quantity between the generation-4 and generation-12 incumbents.
- **Truth-confirmed retain.**
  - A retain counts as truth-confirmed when its paired truth gain over the previous incumbent is > δ = 0.02.
  - **Q2** counts the truth-confirmed retains with index ≥ 2.
  - **IR** counts all truth-confirmed retains in a recipient lineage.
  - **IR_post** counts those after the first retain (any first retain, confirmed or not, defines the phase).
- **AUC.** Trapezoidal area under the truth-score curve over generations 0–G, divided by G. Secondary only.
- **Ablation drop.** Truth score of the incumbent minus the truth score of its knockout (inherited calls replaced by their matched S twins), on the same truth suite.
- **Manipulation distance.** ‖θ − θ_naive‖₂ after each component has been scaled by its pilot SD. τ is fixed from the pilot before freeze.

## 3. Sample size and power

All figures can be reproduced with `python3 -I power15.py`.

**Variance inputs** come from Stage 14 paired SDs: gain 0.0254 (Part I) and 0.0238 (Part II); retains 0.878 (Part III).

**Part I.**
- The main-effect contrast in a 2×2×2 design has SD = paired SD / 2 = 0.0127.
- Per-test α = 0.05/3/3. With power 0.8 the computed n is 22.
- **Chosen n = 48.** The t-based n is 25. 48 keeps 80% power up to about 1.45× the Stage 14 SD; 1.5× needs 51 (audit C2; Monte Carlo power at 1.5× and n = 48: 0.77).
- The simple contrast A1B1C1 vs A0B0C0 (H2) at n = 48 has lower power. This is disclosed: H2 is powered (0.8) for about 0.013 truth gain, not 0.01, at α_fam/2; power at 0.01 is about 0.51, and 0.01 needs n = 82 (audit C1; the earlier figure 0.015 was a calculation error). If the pilot shows that H2 needs more, n is raised.

**Parts II and III.**
- Each claim needs 3 conjunctive tests. Per-test power is set to 0.8^(1/3) = 0.928, so that joint power is ≥ 0.8 (an independence approximation; positively correlated tests do better).
- Per-test α = α_fam = 0.0167.
- Part II: computed n = 85, **chosen 86**.
- Part III: computed n = 128, **chosen 130**.

**Equivalence power** (TOST, true effect 0, power 0.8):
- Part I: 24;
- Part II: 66;
- Part III: 100.

All are below the chosen n.

**Reproduction.** Conjunctive test at α = 0.05: **n = 102**. The previously proposed n = 40 gives only 0.58 per-test power.

**Pilot rule.**
- The pilot uses 16 disjoint-seed replicates. Pilot data are never part of the confirmatory analysis.
- n is recomputed from the **upper one-sided 80% confidence bound** of each pilot SD.
- n may only increase. **The SESOIs are never changed to fit a budget.**
- If the recomputed n exceeds the authorized budget, the reviewer either drops a part or rejects the stage.

## 4. Multiplicity

- **Within a family:**
  - Part I main effects H3a–c: Holm across the 3 tests.
  - H2a and H2b: Bonferroni over the pair (α_fam/2 each).
  - H1: α_fam.
- **Conjunctive claims** (R2, R5 and the components of R6) use intersection-union tests. Every component is tested at α_fam, and **all** must pass. No further adjustment is needed, because an IUT controls type I error at α_fam.
- **Across families:** Bonferroni with α_fam = 0.05/3 for I, II and III. Any public claim must survive it.
  - Family-level (unadjusted) results are reported next to the adjusted ones, clearly labelled.
- **Exploratory analyses** carry no α claim and are labelled in every table. They are: mechanism endpoints, δ sensitivity, AUC, observational dose, per-domain results, and Part III restricted to top-up donors.

## 5. Estimation

1. **Primary estimate.** The mean paired difference across clusters, with a percentile bootstrap CI: 10,000 cluster resamples, fixed seed `stage15|boot|<test-id>`, exact-CDF quantile convention as validated in Stage 14. CIs are given at the adjusted level, plus a 95% CI for display.
2. **Separating proposal randomness** (Part I and the pilot).
   - Fit the linear mixed model `Y ~ A*B*C + (1 | replicate) + (1 | replicate:seed)` by REML. Seed levels exist only where twins exist; elsewhere the seed effect is confounded with the residual and absorbed into it.
   - Report σ²_seed / σ²_total.
   - **A main effect counts only if:**
     - the bootstrap test passes, **and**
     - the mixed-model Wald CI, which accounts for proposal-seed variance, excludes 0, **and**
     - its point estimate lies outside the 95% range of the A/A twin differences.
   - If the bootstrap and the mixed model disagree, the verdict is INCONCLUSIVE.
3. **Count endpoints** (Q2, IR) are analysed as paired differences of counts. A Poisson GLMM with a lineage random effect is a sensitivity analysis; if it disagrees, the verdict is INCONCLUSIVE.
4. **Dose-response (H7).**
   - Per donor, fit the OLS slope of IR on α over 4 points.
   - Test the mean slope across donors with a donor-cluster bootstrap.
   - A monotonicity check (an isotonic fit) is descriptive only.
5. **Two-hop ratio (H8).**
   - (Hop2-learned − Hop2-naive) / (T-learned − T-naive), with a donor bootstrap CI by Fieller-style percentile.
   - If the hop-1 effect is not SUPPORTED, H8 is NOT TESTABLE.

## 6. Stopping and interim rules

- **No interim efficacy or futility looks.** Outcome data stay sealed (§2.3 of the proposal) until every lineage of a part is complete and the analysis code has passed validation.
- **Integrity stop** (the whole part becomes INCOMPLETE):
  - ledger or hash divergence;
  - compute ≠ 1,648 runs, or opportunity counts ≠ (24, 6, 2) in any generation;
  - A/A identity failure;
  - generation-0 inequality in Part III;
  - a sealed-map hash mismatch.
- **Budget stop:** the part becomes INCOMPLETE, with descriptive output only. No confirmatory verdicts are issued.
- **Unblinding by mistake** (anyone viewing outcome data before completion): logged as a deviation. Any affected verdict is downgraded to exploratory.

## 7. Verdict rules

See the verdict table in `03_HYPOTHESIS_TEST_MATRIX.md`: SUPPORTED, TRIVIAL, NO EFFECT, INCONCLUSIVE, NOT TESTABLE, INCOMPLETE.

- An effect that is statistically significant but below the SESOI is TRIVIAL. It is never support.
- A null result is reported as NO EFFECT only when TOST equivalence holds. Otherwise it is INCONCLUSIVE.
- **Fail-closed denominators.**
  - A ratio with a zero denominator is reported as *undefined*, never imputed.
  - Malformed rows are quarantined and counted. If quarantined rows exceed 1% of a cell, the part is INCOMPLETE.

## 8. Exclusions and missing data

**Pre-outcome exclusions only.** These cover seed collisions, harness crashes before generation 1, and integrity failures detected before unsealing. The replacement seed is taken from a list frozen in the prereg. Every exclusion is published with its reason.

**No outcome-based exclusions.** That includes outliers, degenerate lineages and "bugs" found after unsealing. A bug found after unsealing is a deviation report; the affected part's verdicts become INCONCLUSIVE.

**Missing data** means lineages that are unrecoverable after the resume procedure.
- **Primary analysis:** worst-case-for-hypothesis imputation.
  - A missing treatment-cell value takes the cell's observed minimum.
  - A missing control-cell value takes the cell's observed maximum.
- **Secondary analysis:** complete cases.
- **A claim is SUPPORTED only if both analyses support it.**
- If more than 5% of any cell is missing, the part is INCONCLUSIVE.

## 9. Validation of the analysis code (before freeze)

On synthetic fixtures, the analysis code must:

- recover planted effects of exactly SESOI and 2×SESOI;
- return NO EFFECT on planted nulls in at least 80% of simulated datasets of the chosen n;
- return the correct verdict under planted 3% and 6% missingness;
- reproduce Stage 14's published verdicts when run on Stage 14 data in compatibility mode.

Every validation run, including failures, is preserved under `validation/`.

## 10. Reporting

For every hypothesis, report:

- the estimate;
- the adjusted CI and the 95% CI;
- the p-value;
- the TOST result;
- the verdict;
- n analysed and n missing;
- the A/A reference range;
- σ²_seed share.

All exploratory analyses are reported, including the unfavourable ones.

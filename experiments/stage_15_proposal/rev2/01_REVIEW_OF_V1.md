# Review of the Stage 15 v1 proposal against the Stage 14 findings

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**Reviewer:** the AI system that wrote v1. This is a critical self-review, not an independent one (see `00_STATUS.md`).
**Inputs:**
- `../STAGE_15_PREREG_PROPOSAL.md` (v1, commit ee7ca8a, power section added in 2c38334);
- `experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md`;
- the Stage 13 `RESULTS.json`.

Severity scale:
- **BLOCKER**: v1 cannot be frozen with this issue.
- **MAJOR**: the issue would make a claimed result uninterpretable or biased.
- **MINOR**: the issue needs a fix or disclosure.

## A. Coverage of unresolved Stage 14 findings

| Stage 14 finding | Status in Stage 14 | Handled in v1? | Gap | rev2 fix |
|---|---|---|---|---|
| E1 exhaustion (f1 0.79 → 0.14; share 0.36, CI reaches 0.54) | UNRESOLVED | Partly: factor A targets it | No endpoint tests the mechanism. P1 can rise without f1 rising | Mechanism endpoints M-A (f1 after the first retain, under A) and M-C (f3 under C); oracle-gate diagnostic D1 |
| E2 gate power (f3 0.66 → 0.05; share 0.53, CI [0.31, 0.62]) | UNRESOLVED | Partly: factor C | Same as E1. No upper bound on what a perfect gate would gain | D1 oracle-gate arm (diagnostic, outside the equal-compute claims) |
| E3 ranking (f2) | UNRESOLVED | No | Low prior (share 0.11), so acceptable. Must be disclosed | f2 reported descriptively; no confirmatory claim |
| E4 early false positives (null-like rate after the first retain: CI reaches 0.053) | UNRESOLVED | No | The truth-scored false-retain rate is only secondary S3, with no decision rule | S3 gets a decision rule and an equivalence bound |
| E5 distribution shift | SUPPORTED (descriptive) | n/a | — | Kept as descriptive |
| E6 clone rate as an exhaustion signal | PARTIAL | No | Factor B rests on the duplicate-waste hypothesis, which Stage 14 contradicted (C4, D) | B kept only as a low-prior factor. The reviewer may drop it (saves ≈ 3.8 M runs) |
| L1–L3 library effect | UNRESOLVED (n = 32 resolves only ±0.3 cycles) | Part II | No selection-matched control. Shared-library dependence. V is validated *on the truth suite* (leakage). No ablation. No transfer run | See B5–B9 |
| G1 gate calibration (Stage 13: per-generation false-retain rate 8.5%, upper bound 12.5%) | NOT SUPPORTED | Only for factor C | **The baseline gate (C off) is known to miss 5% calibration.** That stays unaddressed in 4 of the 8 cells | Report per-cell null rates. Retains in C-off cells are never counted as "confirmed" without the truth suite |
| A5/C3 randomness confounder (A/A SD 0.86 retains) | Repaired for identical arms only | Partly: shared tag | Shared tags do not lower variance between *different* operators (0.87 vs 0.83). v1 never separates seed variance from the intervention effect | Seed-crossed A/A twins; a mixed model with proposal seed as a random effect; the A/A distribution is the reference |
| H2 phase defined by the gate's own retains | Confounder | No | The f1/f2/f3 mechanism endpoints are conditioned on past gate decisions | Primary endpoints are unconditional. Phase-conditioned endpoints are labelled exploratory |
| H3 generation-0 dominance | Confounder | No | P1 is dominated by the first retain, so it can rise with no sustained recursion | Separate sustained endpoint: truth gain from generation 4 to generation 12, and truth-confirmed second-or-later retains |
| H4 scrambled library still functional (11/14 primitives functional) | Confounder | Partly (behavioural-distinctness filter) | Distinct from V is not the same as non-functional. S can still help, so "V − S > 0" may under-detect. A missing selection control lets selection masquerade as information | Add U, a selection-matched unvalidated library from the same pool. S becomes a syntax and size control only |
| G5 truth-suite noise | Limitation | No | "Truth-confirmed" (gain > 0.02 on 400 runs) misclassifies retains. A single fixed truth suite makes the inference conditional on its tasks | Per-replicate truth salt; δ sensitivity; a threshold-free continuous endpoint (AUC of the truth curve) |
| Stage 13 F1 "functional inheritance SUPPORTED (87%)" vs Stage 14 L1 UNRESOLVED | Conflict | Not discussed | Usage-based metrics produced a "SUPPORTED" that a controlled test did not reproduce | Usage counts are barred as evidence. Functional ablation is required |
| I6 no independent reproduction | Blocker for R6 | Section 10 | A "separately issued grant" under the same operator and the same AI is not independent | Requires a different human operator and a different machine, working only from the frozen artifacts |

## B. Design findings

**B1 (BLOCKER): there are no untouched domains.**
- The domain registry holds exactly five domains: REPAIR, MATH, CAUSAL (search) and SCHED, ROUTE (transfer). The last two were scored in Stage 13 (`T_transfer`) and in the Stage 14 exploratory transfer analysis.
- v1's "two untouched domains chosen from the registry" therefore cannot be satisfied.
- **Fix:** new domains must be implemented and sealed before freeze, by a process that never shows anyone CAIN-42 performance on them (see section 2.5 of rev2). Until then, every transfer claim is downgraded to "transfer to previously seen domains".

**B2 (MAJOR): the factor C reserve can break equal compute.**
- Under C, 125 runs per generation are reserved (screening is cut from (1+24)×24 to (1+24)×19). They are spent only on finalists whose lower bound falls in (−0.02, 0].
- In generations with no such finalist, compute falls below 1,648 and the equal-compute rule is violated.
- **Fix:** an unconditional spending rule, plus a sequential test whose error control holds under that rule. This must be verified by null calibration at the **generation** level (2 finalists), because Stage 13's G1 failure was at that level.

**B3 (MAJOR): the error-control unit is inconsistent.**
- v1 asks for "null false-retain ≤ 5%" but stops only above 7.5%. Neither number names its unit (finalist or generation).
- **Fix:** the unit is the generation (any retain from an identical-program null). Pass if the upper limit of the one-sided 95% Clopper–Pearson interval is ≤ 0.05, with n ≥ 400 null generations. The 7.5% stop band is removed.

**B4 (MAJOR): evaluation opportunities are not matched.**
- v1 fixes compute but not the *number of decisions*: proposals, refine slots and finalists per generation.
- Factor B can leave refine slots empty when there are fewer than 6 distinct candidates. What happens to those runs is not specified.
- **Fix:** every cell has 24 proposals, 6 refine slots and 2 finalists in every generation. If fewer than 6 distinct candidates exist, the leftover refine runs go to the top-ranked distinct candidates, in a fixed order. Opportunity counts are ledgered and checked.

**B5 (MAJOR): truth-suite leakage into the V library.**
- V's primitives are selected as "truth-confirmed retains" from a pool lineage. If that truth suite shares its generator salt or tasks with Part II's truth suite, V is selected on the outcome measure.
- **Fix:** library validation uses its own suite, keyed `stage15|libval|…`. That suite is disjoint by salt and seed from every truth, transfer and dev suite.

**B6 (MAJOR): a shared library collapses the effective n.**
- If all V replicates inherit one library, the "n = 55" generalises to that one library, so the effective n for the library effect is 1.
- **Fix:** each replicate inherits a library from its own independent pool lineage. U and S are built per replicate from the same pool lineage. The library enters the model as a random effect.

**B7 (MAJOR): no selection control.**
- V − S mixes validation information with selection from the generator's own distribution.
- **Fix:** U, a library of the same size whose primitives come from the same pool lineage's *non-retained* candidates (proposed, screened and not kept), matched for operator histogram and depth.
  - V − U isolates the information that validation adds.
  - U − E isolates exposure to on-distribution primitives.

**B8 (MAJOR): no functional ablation and no transfer run for inheritance.**
- Without these, "V > E" can be an artefact that no primitive actually carries.
- **Fix:** for each V final incumbent, a knockout replaces every inherited-primitive call with its size-matched S twin. Truth is then re-scored (zero search compute).
  - The ablation drop must be > 0, and larger than the same knockout applied to U incumbents.
  - Part II-T runs V, U, S and E recipients on a sealed untouched-domain set.

**B9 (MAJOR): extra compute is hidden in V.**
- The pool that produces V spends search compute that E never receives.
- **Fix:** the inheritance claim is stated at equal *recipient* compute and is labelled as such. A separate, optional E24 arm (an empty library run for 24 generations) tests whether inheritance is *more efficient* than repeating the search. Without E24, no efficiency claim is allowed.

**B10 (MAJOR): the Part III exposure control is a selected subgroup.**
- "Donors with zero truth-confirmed retains" are a self-selected, harder or unluckier subset. Their state differs from learned states in more than improvement history.
- **Fix:** T-yoked, a state computed offline by replaying the donor's own update sequence with **permuted credit**. It has the same number and size of updates, but credit is decoupled from improvement. It costs zero oracle runs, because the update rule uses only logged outcomes. This must be verified before freeze.

**B11 (MAJOR): the dose-response is only observational.**
- Regressing benefit on the donor's retain count confounds dose with donor seed luck and domain difficulty.
- **Fix:** an experimental dose, transplanting θ_α = θ_naive + α(θ_learned − θ_naive) with α ∈ {0, 0.25, 0.5, 1}. For library-valued state, α is the fraction of primitives kept, as a nested random subset. The observational slope becomes secondary.

**B12 (MAJOR): "improves the ability to improve" is not separated from task score.**
- Recipients already start from the start program on new domains, so generation-0 truth scores are equal by construction. v1 never checks this.
- v1 also does not test whether the improved improver produces improved improvers, which is what *recursive* requires.
- **Fix:**
  - an exact-equality check of generation-0 recipient scores;
  - the primary endpoint is improvement *rate*, plus a separate post-first-retain rate;
  - a **two-hop** transplant: recipients' generation-8 states go into fresh second-hop recipients. Two-hop is required for any "recursive improvement of the improver" or "second-order RSI" claim.

**B13 (MAJOR): Part III's donor process may not vary.**
- Stage 13's meta-learning arms showed no advantage, and A+B+C lineages may end with nearly default states.
- **Fix:** a manipulation check before outcome analysis. The donor-state distance from θ_naive must have a pre-specified minimum spread. If it fails, Part III is reported as NOT TESTABLE, not as a null.

**B14 (MAJOR): missing-data imputation is anti-conservative in one direction.**
- v1 scores a missing lineage as "zero improvement in the condition where missing". When a *control* lineage is missing, that inflates the treatment effect.
- **Fix:** impute worst case for the hypothesis (missing treatment → the cell minimum; missing control → the cell maximum). Complete-case results are also reported. A claim needs both to pass. Missingness above 5% in any cell makes the part INCONCLUSIVE.

**B15 (MAJOR): no rule for concluding NO EFFECT.**
- v1 defines "inconclusive" but has no equivalence rule.
- **Fix:** TOST equivalence within ±SESOI gives NO EFFECT, and n is checked for equivalence power too (`power15.py`).

**B16 (MAJOR): power assumptions.**
- Part I in v1 is over-powered for main effects but uses the wrong SD for the factorial contrast. The 2×2×2 main-effect contrast has SD ≈ paired SD / 2.
- Parts II and III need every one of 3 tests to pass but are powered per test at 0.8, so joint power is about 0.5–0.6.
- There is no correction across parts for public claims.
- The SDs are proxies from G = 8, a library-on condition and search domains.
- **Fix:**
  - per-test power 0.928, so that 3-way joint power is ≥ 0.8;
  - Bonferroni across the three claim families;
  - a variance pilot on disjoint seeds;
  - n revised upward only, from the pilot's upper 80% SD bound.

**B17 (MINOR):**
- **Blinding:** truth scoring is mechanical but is never described as label-blind. rev2 scores by content hash with a sealed condition map.
- **Exclusions:** v1 has no exclusion criteria. rev2 allows pre-outcome integrity exclusions only, with pre-listed replacement seeds.
- **Stopping:** v1 has no budget-exhaustion rule. rev2 reports an unfinished part as INCOMPLETE and descriptive.
- **Multiple truth thresholds:** v1 fixes δ = 0.02 only. rev2 adds a δ sensitivity analysis.

**B18 (MINOR): the Part III recipient configuration differs from the donor's.**
- v1 puts the state into the "base Stage 13 process". State slots for A or C may not exist there.
- rev2 uses the identical A+B+C configuration in every Part III cell, so only the state differs. Generalisation to other recipient configurations is listed as a risk.

## C. What v1 got right and rev2 keeps

- equal compute per generation;
- shared, condition-free RNG tags;
- an independent truth suite;
- no interim efficacy looks;
- n only revised upward;
- the SESOIs, committed in ee7ca8a before the variances were seen: 0.01 truth gain and 0.3 retains per lineage;
- "a smaller budget means fewer parts, not smaller n";
- the continuous ledger;
- reproduction is required for R6.

## D. Verdict of this review

v1 is **not freezable**: B1 is a blocker, and B2–B16 are major. rev2 addresses all of them in its design. Three items cannot be closed by writing a document and are carried into `06_UNRESOLVED_METHODOLOGICAL_RISKS.md`:

- sealed new domains (B1);
- an independent operator for the reproduction;
- verification of the factor C sequential test.

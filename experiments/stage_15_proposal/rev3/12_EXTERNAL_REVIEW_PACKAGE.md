# Stage 15: external review package

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

## Internal self-audit vs external review

| | Internal self-audit (done) | External review (NOT done) |
|---|---|---|
| By | The AI system (Claude) that wrote v1, rev2 and rev3 and ran the Stage 13–14 analyses, working with the project owner | A statistician or qualified researcher who wrote none of the proposal, revisions or audits |
| Documents | `../rev2/01_REVIEW_OF_V1.md`, `../rev2/08_AUDIT_2026-12-22.md`, and this directory | Your report, published unedited |
| Status | Cannot count as independent review | **Required before freeze.** No reviewer has been identified yet |

## What we ask of you

Please review the Stage 15 protocol before it is frozen. Answer the questions in §3, and add anything else you find. **You may recommend rejecting the stage outright.** Your report will be published unedited, along with your conflict-of-interest statement. No experiment has been run, so no results can bias you.

## 1. Contents (read in this order)

| # | Document | What it is |
|---|---|---|
| 1 | `00_STATUS.md` | Status, scope, what has and has not been done |
| 2 | `02_STAGE_15_PREREG_PROPOSAL_rev3.md` | **Complete protocol**: design, controls, harness, endpoints, stopping |
| 3 | `04_STATISTICAL_ANALYSIS_PLAN.md` | **Statistical analysis plan**: units, clustering, estimation, multiplicity, verdicts, missing data, exclusions |
| 4 | `03_HYPOTHESIS_TEST_MATRIX.md` | **Hypothesis-to-test matrix**: falsifiers and NO EFFECT / INCONCLUSIVE rules |
| 5 | `09_POWER_ANALYSIS_rev3.md` | **Power calculations** and assumptions |
| 6 | `power15_rev3.py`, `power15_rev3_output.json` | Power code and recorded output (**raw calculation inputs** in its docstring and in `09` §0) |
| 7 | `10_DONOR_THRESHOLD.md`, `donor_threshold15.py`, `stage13_D_feasibility*` | Donor-change measure and threshold |
| 8 | Proposal §4 (V, U, S, E libraries and the overlap rule); proposal §5 (T-naive, T-scrambled, T-yoked, dose arms) | **Control definitions** |
| 9 | `05_RESOURCE_BUDGET.md` | **Budget and runtime assumptions** |
| 10 | `06_UNRESOLVED_METHODOLOGICAL_RISKS.md`, `13_UNRESOLVED_BLOCKERS.md` | **Known limitations** |
| 11 | `07_CLAIM_EVIDENCE_REQUIREMENTS.md` | What each public claim would require |
| 12 | `11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md` | Custody and independence plan |
| 13 | `experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md` and `experiments/stage_14/diagnostics/D14L_CF_ANALYSIS.json` | The prior evidence behind the design and the variance inputs |

**Raw calculation inputs, in one place:**
- Paired SDs: 0.0254 and 0.0238 (truth gain), 0.878 (retains), all from `D14L_CF_ANALYSIS.json`.
- SESOIs: 0.01 and 0.3.
- α = 0.05 per family, Bonferroni over 3 families.
- 1,648 oracle runs per lineage-generation; G = 12 (donors and Parts I–II) or 8 (recipients).
- Stage 13 throughput: 2,998,272 runs in 52.9 active minutes.

**Reproduce everything:** `python3 -I power15_rev3.py`, `python3 -I donor_threshold15.py`, and `python3 -I verify15_rev3.py <clone-root>`.

## 2. Short design summary

- **Part I** (82 replicates, 2×2×2, library off) tests three human-designed search interventions against truth-scored outcomes. Factor A is exhaustion escape, B is behavioural dedup and C is gate recalibration.
- **Part II** (88 replicates) tests whether a validated inherited library beats an unvalidated library from the same lineage, a scrambled library and an empty one. It also requires a primitive knockout and transfer to sealed domains.
- **Part III** (131 donors) tests whether a learned process state raises the *improvement rate* of fresh recipients on sealed domains, against naive, scrambled and shuffled-credit (yoked) states. It includes an experimental dose and an estimation-only two-hop test.
- **The reproduction** (103 donors) is run by an independent operator.

## 3. Questions for the reviewer

1. Are the variance proxies (`09` §0) adequate? Is the pilot rule (upper 80% SD bound, n only increases) sufficient?
2. Is a Bonferroni split across the three parts appropriate, given that 82 of the 131 Part III donors are Part I lineages?
3. Is the intersection–union treatment of the conjunctive claims, and its joint power target, correct?
4. **The P(SUPPORTED) issue (`09` §4, `13` X4).** The verdict requires a point estimate ≥ SESOI, which caps P(SUPPORTED) near 0.5 at the SESOI. Which option (A, B or C) would you choose, and why?
5. Is the mixed model `Y ~ A*B*C + (1|replicate) + (1|replicate:seed)`, with seed twins in only 2 of 8 cells, identifiable and adequate to separate proposal randomness? (Rev2 audit C6.)
6. Is worst-case-for-hypothesis imputation, plus complete-case analysis, the right missing-data strategy? Is the 5% missingness limit right?
7. Are T-yoked (credit-permuted replay) and T-scrambled valid controls for "running vs learning from improvement"?
8. Is the τ derivation (`10` §3) a sound, non-circular testability criterion? Is the CP-bound rule appropriate?
9. Is the library-overlap metric (probe rank signatures, ≤ 5% Hamming distance, ≤ 10% overlap) a reasonable operationalisation of "behaviourally different"?
10. Does the classification of H8 and R6 as INSUFFICIENTLY TESTABLE follow correctly from the power analysis?
11. Do any confounders or failure modes remain that would make a positive result uninterpretable?
12. Is any claim wording in `07` stronger than the design can support?

## 4. Report template

- **Reviewer:** name or pseudonym, qualifications, conflict-of-interest statement.
- **Overall recommendation:** freeze as is / freeze after the listed changes / major revision / reject.
- **Answers to Q1–Q12.**
- **Other issues,** each with a severity: blocker, major or minor.
- **Signature and date.**

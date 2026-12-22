# CAIN-42 Stage 15: questions for the external reviewer

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (as defined in `STAGE15_EXTERNAL_REVIEW_HANDOFF.md` §9).

**Instructions.**
- Answer each question with written reasoning and the evidence you relied on (file, commit, table, or your own calculation). A recommendation without reasons will be recorded as such.
- You may reject the premise of any question, or the whole design. That is a legitimate outcome and will be published as written.
- Do not rely on the authors' summaries: each question lists the primary sources.
- Your report is published unedited, with the authors' responses beside it, and every unresolved disagreement stays visible.

Reviewer eligibility: you did not author or implement any part of Stage 15, and you disclose any conflict of interest.

| # | Question | Primary sources | Blockers |
|---|---|---|---|
| Q1 | Are the hypotheses (H1–H9) scientifically meaningful and falsifiable? Does each have an outcome that would count against it? | `rev3/03_HYPOTHESIS_TEST_MATRIX.md`, `rev3/07_CLAIM_EVIDENCE_REQUIREMENTS.md` | — |
| Q2 | Can the controls distinguish inheritance from exposure and from repeated search: U vs V (Part II); T-naive, T-scrambled and T-yoked vs T-learned (Part III)? Name any confound the controls leave open. | `rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md` §4–§5 | X13 |
| Q3 | Is the donor threshold τ = 0.147 defensible? Which detection convention should define it, and should Part III depend on a testability gate at all? | `rev3/10_DONOR_THRESHOLD.md`, `rev3/donor_threshold15.py`, `rev4/STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md` §1 | X11, X12 |
| Q4 | Which definition of SUPPORTED is scientifically appropriate (A, B, C-strict, C-lenient, or another), and how should the public wording describe it? | `rev4/STAGE15_DECISION_RULE_COMPARISON.md` | X4 |
| Q5 | Is the gate calibration statistically valid when null generations are clustered in lineages? Is the proposed design (one null generation per lineage, or ≤ 5 with a design-effect bound) adequate, and are N1/N2/P candidates the right nulls? | `rev4/STAGE15_GATE_CALIBRATION_PROTOCOL.md`, `rev4/gate_calibration15_rev4.py` | X6 |
| Q6 | Is a programme-wide type I bound of about 0.067 (least favourable) acceptable, or must error control be programme-wide at 0.05? Which correction do you recommend? | `rev4/STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md` §4, `rev3/04_STATISTICAL_ANALYSIS_PLAN.md` §4 | X14 |
| Q7 | Is the missing-data strategy (worst-case imputation and complete-case both required) defensible, given that 2.5% missingness cuts H2a power from 0.80 to 0.47? What should replace it, if anything? | Audit §5, SAP §8 | X15 |
| Q8 | Are the sample sizes sufficient for the claims actually made (note H2b 0.649, H5 joint 0.569, and the sensitivity to SD × 1.25)? Are Stage 14 SDs usable proxies at all? | Audit §1–§3, `rev3/09_POWER_ANALYSIS_rev3.md` | X5, X16 |
| Q9 | Is any probe-based library signature adequate to establish functional similarity for the U-vs-V overlap rule? Is the 32-probe rank signature with a 0.95 cut acceptable? | `rev4/STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md` §3, `rev4/signature15_rev4.py` | X13 |
| Q10 | Can the experiment distinguish first-order improvement (better programs) from genuine improvement of the search process (better improving)? Which result would show the latter? | `rev3/02_...` §1, §5 | — |
| Q11 | Can the two-hop experiment support any second-order claim? The authors say no under the current budget (power 0.321; 361 donors needed). Is even a larger two-hop design a valid test of second-order improvement? | Audit §8, `rev3/09_...` §2 | X8 |
| Q12 | Are there unrecognised opportunities for leakage (sealed-domain content, suite reuse), selection bias (donor eligibility, exclusions), or researcher degrees of freedom (choices still open, analysis forks)? | `rev4/STAGE15_SEALED_DOMAIN_CUSTODY.md`, SAP §5–§8, `rev4/STAGE15_BLOCKER_REGISTER.md` | X1, X2 |
| Q13 | What changes are required before preregistration? List them in priority order. | All | all |
| Q14 | Which claims should be removed or downgraded (for example R2T, R4, R5, or Part III as a whole)? | `rev3/02_...` §1 | — |

## Response form

For each question:

```
Q#:
Answer:
Reasoning:
Evidence used (file / commit / calculation):
Recommendation (if any):
Severity (blocks preregistration / should change / minor / none):
```

Overall:

```
Should Stage 15 be run as designed?        yes / with changes / no
Most serious problem found:
Problems the authors did not identify:
Conflicts of interest:
Reviewer name or published pseudonym, date:
```

## Review record (empty)

| Date | Reviewer | Questions answered | Report location | Authors' response |
|---|---|---|---|---|
| — | — | **No external review has taken place.** | — | — |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

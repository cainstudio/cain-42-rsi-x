# Stage 15 rev3: status

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**UNFROZEN. UNAUTHORIZED. AWAITING EXTERNAL REVIEW AND HUMAN DECISIONS. NOT EXECUTED.**

- No freeze, no authorization grant, no Stage 15 experiment.
- The only code executed: `power15_rev3.py` (arithmetic and Monte Carlo on synthetic data), `donor_threshold15.py` (quadrature and χ² simulation), `stage13_D_feasibility.py` (reads Stage 13 process states that had already been published and seen), `audit15_rev3.py`, `test_numerics15.py` and `verify15_rev3.py`. No oracle runs.
- **Earlier versions are preserved unedited:** v1 (`../STAGE_15_PREREG_PROPOSAL.md`) and rev2 (`../rev2/`, including its audit `../rev2/08_AUDIT_2026-12-22.md` and its manifest).
- **Stage 14 and `main` are unchanged.**
- **Who wrote this.** Everything here was written by the same AI system that wrote v1 and rev2 and ran the Stage 13–14 analyses. It is **internal self-audit, not external review**. `12_EXTERNAL_REVIEW_PACKAGE.md` is prepared for a genuine external reviewer, and none has reviewed it yet.

## Files

| File | Contents |
|---|---|
| `01_CHANGES_FROM_REV2.md` | Every change from rev2, mapped to the audit corrections C1–C10 |
| `02_STAGE_15_PREREG_PROPOSAL_rev3.md` | **Corrected proposal** |
| `03_HYPOTHESIS_TEST_MATRIX.md` | Hypothesis-to-test matrix (rev3) |
| `04_STATISTICAL_ANALYSIS_PLAN.md` | Statistical analysis plan (rev3) |
| `05_RESOURCE_BUDGET.md` | **Updated compute budget**: Part I separately, plus the full programme |
| `06_UNRESOLVED_METHODOLOGICAL_RISKS.md` | Risk register (rev3) |
| `07_CLAIM_EVIDENCE_REQUIREMENTS.md` | Evidence required for each claim (rev3) |
| `09_POWER_ANALYSIS_rev3.md` | **Updated power analysis** |
| `10_DONOR_THRESHOLD.md` | **Donor-threshold justification** |
| `11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md` | **Sealed-domain and independent-operator plan** |
| `12_EXTERNAL_REVIEW_PACKAGE.md` | **External review package** |
| `13_UNRESOLVED_BLOCKERS.md` | **Explicit unresolved-blocker list** |
| `power15_rev3.py`, `power15_rev3_output.json` | Power and budget code, with its recorded output |
| `donor_threshold15.py`, `donor_threshold15_output.json` | D and τ code (rule committed first, in 11ea7d6), with its recorded output |
| `stage13_D_feasibility.py`, `stage13_D_feasibility_output.json` | Feasibility descriptive on Stage 13 states, computed after the rule was committed and not used to set τ |
| `14_AUDIT_rev3.md` | Independent-method audit (internal, not external), numerical validation, runtime profile |
| `audit15_rev3.py`, `audit15_rev3_output.json` | Independent-method recalculation of τ, D and power |
| `test_numerics15.py`, `test_numerics15_output.json` | Reference tests of the audit's numerical primitives (128 tests) |
| `verify15_rev3.py` | Dedicated offline verifier for rev3 (re-runs every script; about 10 minutes) |

Audit history, including the failed numerical run 1, the v1 audit script and its profile, and every verifier run, is in `../rev3_audit_history/`. It is not covered by this manifest.
| `MANIFEST_SHA256.txt` | SHA-256 of every file in this directory except itself |

## Public status (unchanged)

- AGI: NOT ESTABLISHED
- RSI: EXPERIMENTAL
- LEVEL E: NOT ESTABLISHED
- SECOND-ORDER RSI: NOT SUPPORTED
- INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Publishing a proposal is not scientific validation. Passing software checks is not experimental evidence. A review branch is not authorization.

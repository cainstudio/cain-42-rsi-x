# Stage 15 rev2: status

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**UNFROZEN. UNAUTHORIZED. AWAITING HUMAN REVIEW. NOT EXECUTED.**

- No SHA-256 freeze has been committed for any file in this directory.
- No authorization grant has been requested, issued or bound.
- No Stage 15 compute has been spent. The only things executed were `power15.py` and `audit15_review.py` (arithmetic and Monte Carlo on synthetic normal data, no oracle runs) and `verify15_review.py`.
- Stage 14 results and files are unchanged. This work sits on a separate branch, `campaign-governed-rsi-stage15-review-2026-12-21`, forked from Stage 14 head `171aca5`. The v1 proposal (`../STAGE_15_PREREG_PROPOSAL.md`) is kept unedited so that the Stage 14 manifest stays valid.

## About the "independent" review

The review in `01_REVIEW_OF_V1.md` was written by the same AI system that drafted v1 and ran Stages 13 and 14. **It is a critical self-review. It is not an independent scientific review.** It must not be cited as independent review or verification. Before freeze, a human reviewer with no stake in the result should review these documents, preferably someone outside the project.

## Files

| File | Contents |
|---|---|
| `01_REVIEW_OF_V1.md` | Findings against v1, mapped to every unresolved Stage 14 finding |
| `02_STAGE_15_PREREG_PROPOSAL_rev2.md` | The revised proposal |
| `03_HYPOTHESIS_TEST_MATRIX.md` | Hypothesis → endpoint → test → falsifier → verdict rules |
| `04_STATISTICAL_ANALYSIS_PLAN.md` | The statistical analysis plan (SAP) |
| `05_RESOURCE_BUDGET.md` | Compute, wall-clock and tier options |
| `06_UNRESOLVED_METHODOLOGICAL_RISKS.md` | Risks this revision does not remove |
| `07_CLAIM_EVIDENCE_REQUIREMENTS.md` | The exact evidence each public claim needs |
| `power15.py` | Reproduces every sample size and budget figure |
| `08_AUDIT_2026-12-22.md` | Pre-publication self-audit: recalculated sample sizes, discrepancies, corrections applied and corrections still required before freeze |
| `audit15_review.py` | Independent-method recalculation (Monte Carlo, t quantiles) used by the audit |
| `power15_output.txt`, `audit15_output.json` | Recorded outputs of the two scripts, checked byte for byte by the verifier |
| `verify15_review.py` | Offline verifier for this directory (manifest, markings, references, script reproducibility) |
| `MANIFEST_SHA256.txt` | SHA-256 of every file in this directory except itself |

## Public status (unchanged)

- AGI: NOT ESTABLISHED
- RSI: EXPERIMENTAL
- LEVEL E: NOT ESTABLISHED
- SECOND-ORDER RSI: NOT SUPPORTED
- INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Experimental capability, architectural complexity, lineage records and passing software tests are not scientific evidence for any of these claims.

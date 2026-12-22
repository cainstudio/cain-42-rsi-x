# CAIN-42 Stage 16: independent review preparation and public accountability (report)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Status words:
- **VERIFIED:** re-computed or checked by the authoring AI system and reproducible from the repository. *Not* independent validation.
- **PROPOSED:** written for human decision.
- **OPEN:** unresolved.
- **NOT TESTABLE:** cannot be tested within the current budget.
- **NOT AUTHORIZED:** nothing is frozen, granted, piloted or run.

Stage 16 is documentation, review preparation and research design only. **No experiment, pilot, calibration, oracle call, sealed-domain access, grant or protocol freeze took place.** No reviewer, operator, signature or approval exists or was invented.

## 1. Baseline (VERIFIED from a fresh anonymous GitHub clone; `baseline/STAGE16_BASELINE_RECORD.json`)

| Ref | Commit | Parent |
|---|---|---|
| rev5 handoff | `e96baed1957b8867a09781d3c510ecd1bcb1f74b` | `1dfcb21` → `96721a0` → `884c80c` |
| rev4 | `884c80cf8c3eda6ea85860d928e393a90295d89d` | `ff62df4` |
| rev3 | `111107e78ef323bd7726e0e29b871917e8608242` | `56f836e` |
| Stage 14 | `171aca5dc2006e7901f456578753026236a63076` | `84866c6` |
| main | `8e4c908240ddc9f1b4d8894a62066d2b300d369b` | `7a138be` |

- 884c80c, 111107e and 171aca5 are ancestors of e96baed. The rev5, rev4, rev3, rev2 and Stage 14 manifests verify, and the clone was clean.
- **Defect found:** re-running the published rev5 verifier with `--remote` now gives **39/40**. Its check "main unchanged (7a138be)" fails because main moved to 8e4c908, the README/portal documentation commit made at the user's request after rev5 was published. That commit changed only README.md, investors/*.md and verification/SHA256SUMS.txt.
- The failing run is preserved (`baseline/rev5_verifier_rerun_e96baed_remote_39of40_FAIL_stale_main_pin.json`). The rev5 handoff is not modified. `verify16.py` checks main by content (no `experiments/` change since 7a138be) instead of by a pinned hash.
- **Contradiction resolved:** the Stage 16 instruction says main was not touched. That was true at the end of rev5. Main was updated afterwards (8e4c908) on the user's explicit request, and was still incomplete (next section).

## 2. Public documentation

- On main 8e4c908 the public-surface check passed **2/12** (`public_surfaces/`).
- A **docs-only branch**, `docs-stage15-rev5-public-status-2026-12-22` (commit `b662298`, parent `8e4c908`), adds:
  - the exact five-part status string;
  - "rev5 is an external-review handoff, not an approved experiment", published at e96baed;
  - no independent scientist has reviewed it;
  - D1–D9 unsigned and unanswered;
  - X1–X7 and X9–X16 OPEN, and X8 NOT TESTABLE;
  - no pilot, calibration, confirmatory experiment, oracle call, sealed-domain access, grant or freeze;
  - "publication and verifier passes are not independent validation";
  - rev4/rev5 rows in `EVIDENCE_INDEX.md`.
- Result: **12/12**. A tampered negative control fails 9/12, as expected.
- **Not merged into main.** That is the owner's decision.

## 3. Materials created (all PROPOSED)

| Path | Content |
|---|---|
| `reviewer_recruitment/REVIEWER_INVITATION.md` | Invitation template: question, why criticism is needed, branch and commit, known weaknesses X4, X6, X11–X16, X8 limit, what is asked, how the review is published; recruitment log empty |
| `reviewer_recruitment/REVIEWER_DISCLOSURE_FORM.md` | Conflicts, prior involvement, funding, expertise, AI-tool use; the operator assesses independence |
| `reviewer_recruitment/REVIEWER_RESPONSE_TEMPLATE.md` | Per-question reasoning, evidence, alternatives and rejection; a dissent register that the authors cannot close |
| `operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md` | Onboarding O1–O5; D1–D9 with question, alternatives, consequences, missing evidence, invalidity conditions; every field empty |
| `BLOCKER_TRACEABILITY_MATRIX.md` / `.json` (from `build_traceability16.py`) | X1–X16: status, evidence, responsible role, gate, inputs, acceptance test, consequence; gates unchanged from the rev5 roadmap |
| `STAGE16_RESEARCH_ARCHITECTURE_PROPOSAL.md` | Levels L1–L5 (first-order, search, inheritance, recursive, second-order), each with comparison, unit, controls, leakage, threshold, compute, failure criterion and verification; L5 NOT TESTABLE, with no compute to be spent on it |
| `verify16.py`, `STAGE16_SHA256SUMS.txt` | Dedicated verifier; manifest. Run history, including the first failed run (34/38), in `experiments/stage_16_review_history/` |

## 4. Blockers

| Gate | Blockers |
|---|---|
| Before pilot authorization | X2, X3, X7, X10, X15, X16 |
| Before preregistration | X4, X5, X6, X9, X11, X12, X13, X14 |
| Before confirmatory execution | X1 |
| Not resolvable within the current budget | X8 |

- **OPEN:** X1–X7 and X9–X16. **NOT TESTABLE:** X8. None closed.
- Only X7 can be resolved by code, and only after separate authorization to write it.

## 5. Waiting on real people

1. The project owner recruits and invites an external reviewer and sends the package.
2. The reviewer returns a disclosure and a written review.
3. The project owner recruits an independent operator. The operator publishes a key and makes D1–D7, then D8.
4. The project owner decides whether to merge the docs-only branch into main.
5. Budget authorization (X10). An independent sealed-domain author (X1).

## 6. Explicitly not established

- AGI, RSI beyond EXPERIMENTAL, Level E, second-order RSI and independent external replication: all NOT ESTABLISHED or NOT SUPPORTED, as in the status line.
- No hypothesis of Stage 15 or of the L1–L5 proposal has been tested.
- No clean clone, manifest match or verifier pass in this project is independent scientific validation.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

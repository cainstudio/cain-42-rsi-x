# Stage 15 rev4: executive review

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

**Bottom line.** Stage 15 is not ready for preregistration, and the pilot is not ready for authorization. rev4 closed no blocker. It did four useful things:
- re-established the published rev3 state from GitHub;
- built and tested a custody mechanism for sealed domains;
- ran an independent-method statistical audit, which found four problems rev3 missed;
- prepared the decision material that an independent operator and an external reviewer, neither of whom exists yet, would need.

Who did the work: the same AI system that wrote rev1–rev3. Nothing here is external review or independent replication.

## 1. What was independently verified (VERIFIED)

| Item | Result | Evidence |
|---|---|---|
| Remote state | Review head `111107e`; Stage 14 `171aca5` unchanged and an ancestor; main `7a138be` (documentation commits made earlier on 2026-12-22 at the user's request) | `phase1/PHASE1_STATE_RECORD.json` |
| rev3 verifier, fresh anonymous clone | 27/27 | `phase1/rev3_verifier_anonymous_clone_111107e.json` |
| rev3, rev2, Stage 14 manifests; raw GitHub downloads | all OK; 25/25 | same |
| Variance inputs re-derived from raw Stage 14 rows | 0.0254, 0.0238, 0.878 reproduced | `stat_audit15_rev4_output.json` |
| rev3 headline powers | all within 0.02 (H8 n 361 vs 362) | same |
| New numerical primitives | 70/70 against closed forms and Monte Carlo | `test_numerics_rev4_output.json` |

## 2. What was newly implemented and tested

| Component | Status |
|---|---|
| Sealed-domain custody mechanism (`custody15.py`): commitments, signed hash-chained ledger, operator-signed access with query budget, aggregate-only evaluation, leak scans, OS-level separation, unsealing check | 31/31 tests with a TEST-ONLY synthetic domain (VERIFIED). Not a sealed domain |
| Gate-calibration planning and acceptance-rule check | VERIFIED simulation |
| Decision-rule operating characteristics | VERIFIED simulation |
| τ sensitivity; library-signature adequacy on 762 real primitives | VERIFIED |
| X7 component contracts with tests written first | 12/12 fail safe; **0/12 implemented** |
| Dedicated rev4 verifier (`verify15_rev4.py`) | see the publication record |

## 3. What an external human reviewed

**Nothing.** No external reviewer, no independent operator, no domain author. The review log in `STAGE15_EXTERNAL_REVIEW_PACKAGE.md` is empty.

## 4. Audit findings that change the design (all need human decisions)

| Finding | Number | Blocker |
|---|---|---|
| H2b and H5 underpowered | H2b 0.649 (needs 107); R4 0.53–0.65; H5 joint 0.569 | X16 (new) |
| Error control is per claim family, not programme-wide as the SAP says | least-favourable directional bound 0.067 | X14 (new) |
| Worst-case imputation plus complete-case makes attrition decisive | H2a power 0.80 → 0.47 at 2.5% missing | X15 (new) |
| rev3's gate acceptance rule invalid under lineage clustering | accepts a 5%-rate gate up to 12.4% of the time | X6 |
| 20-replicate pilot over-inflates n | 29% exceed the cap; needs ≥ 40 | X5 |
| 12-position library signature not adequate | 32.9% false matches, 20.4% missed duplicates on real primitives | X13 |
| τ choice could decide testability if donors learn less | halved learning: passes at 0.147, fails at ~0.20 | X11 |

## 5. Blockers

- **Closed:** none.
- **OPEN:** X1, X2, X3, X4, X5, X6, X7, X9, X10, X11, X12, X13, X14, X15, X16.
- **NOT TESTABLE:** X8 (H8 two hop, therefore R6 and any second-order claim; power 0.321, 361 donors needed).
- Details: `STAGE15_BLOCKER_REGISTER.md`; machine-readable `STAGE15_REV4_RECORD.json`.

## 6. Readiness

| Question | Answer |
|---|---|
| Pilot ready for separate authorization? | **No** (X7 code absent; X2 no operator to receive outputs blind) |
| Confirmatory experiment ready for preregistration? | **No** (X1, X2, X3, X4, X6, X7 open; X14–X16 need decisions) |
| Anything run, frozen or granted? | **No.** No experiment, no pilot, no calibration run, no freeze, no grant. NOT AUTHORIZED |

## 7. Remaining scientific limitations

1. Even at its best, Stage 15 can show at most first-order improvement, intervention effects, functional inheritance and one-hop transfer of improvement capability in a bounded search system. It cannot show second-order RSI (X8).
2. All variance inputs are proxies from a different configuration (G = 8, library on, confirm suite).
3. P(SUPPORTED) depends heavily on the verdict rule (X4): at a true effect equal to the SESOI, R5 is SUPPORTED with probability 0.84 under rule A and 0.25 under rule B.
4. A Part III NOT TESTABLE outcome is realistic (the CP rule passes with probability 0.58 if 60% of donors changed).
5. Every check so far is self-administered on one host by the authoring system.

## 8. Next human decisions

1. Recruit an independent operator (X2) and an external reviewer (X3).
2. The operator decides X4, X11–X16 before preregistration, using the comparison documents.
3. Authorize implementation of the X7 components (code only; no experiment).
4. Only after that: decide whether to authorize the pilot.

Rev4 is a review package, not an authorization. Work stopped after publication, for human review.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

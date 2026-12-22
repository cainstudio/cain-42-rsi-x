# Key findings

## 1. A real first-order gain, then a plateau (RSI-X, 2026-12-18 to 20)
On a constructed synthetic benchmark, generation G5 beat G0 by **+0.106** sealed mean quality (95% CI [0.030, 0.183], 5 seeds).
All of the gain came at G0 to G1. G1 to G5 added **0.0**, and G10 reached 0.5723 versus 0.4584 at G0.
Raw: [`results/statistics/g5_vs_g0.json`](../results/statistics/g5_vs_g0.json), [`experiments/compounding/compounding.json`](../experiments/compounding/compounding.json).

## 2. Second-order improvement is not established
- Published run: +0.0098, CI [-0.031, 0.050], p=0.314: **inconclusive**.
- Campaign 2 (30 episodes): +0.0053, CI [-0.021, 0.031], p=0.332: **inconclusive**.
- Campaign 3: the selected policy fell **within the range of random policies**.
- The preregistered protocol rerun met its mechanical criteria (+0.042, CI [0.004, 0.083]). But its 5 reruns were bit-identical
  (determinism, not variance), and it contradicts the published run. The project's own verdict: **not established**.

Reports: [`experiments/higher_order_protocol_2026-12-20/REPORT.md`](../experiments/higher_order_protocol_2026-12-20/REPORT.md), [`CURRENT_STATUS.md`](../CURRENT_STATUS.md).

## 3. Finding E0: the legacy evaluator could not tell parameter mechanisms apart (2026-12-21)
On the three original task domains (20-32 options, budget 16), every legacy *parameter* mechanism spends its whole budget
in warm-up, so its strategy never runs. Four different strategies with the same id score **identically**. Meanwhile the same
mechanism under 20 ids varies by **0.11-0.16**, because the evaluator seeds its noise with the id. Consequences:
- differences between parameter mechanisms on those domains are noise;
- the headline numbers above were produced under that id-keyed noise and need re-measurement with common random numbers.
  They should be treated as **unverified** until then.

Reproduce: [`experiments/stage_11/E0_legacy_degeneracy.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage11-2026-12-21/experiments/stage_11/E0_legacy_degeneracy.py) (Stage 11 branch).

## 3b. Stage 12: the first direct test of second-order improvement (2026-12-21)

[Status and full numbers](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage12-2026-12-21/experiments/stage_12/STAGE_12_STATUS.md). Preregistered and frozen before the run (commit `0a04043`).
144 lineages at equal compute. In the second-order phase, fresh lineages on unseen domains start from scratch, and
only knowledge is transplanted (process policy and/or library), never solutions.

| Result | Verdict |
|---|---|
| Beats the best fixed baseline (+0.046, lower bound +0.035) | **Supported** |
| Unseen-domain transfer with inherited knowledge (+0.014) | **Supported** |
| Gate calibration on a valid null (5.0% false retains, power 0.92) | **Supported** |
| Ed25519 authorization, SIGKILL recovery, tamper refusal | **Supported** |
| Repeated improvement cycles (≥ 50% of lineages) | Not supported (3/12) |
| Inherited knowledge raises the rate of later improvement cycles | Not supported after Holm correction (best raw p = 0.025) |
| Placebo control | **Invalid:** the placebo inherited a validated library from another search arm |

Verification. The original verifier gave 14/15; the one failure was a defect in the clean-tree check, and that result
is preserved. A corrected procedure run from a fresh anonymous clone passes, and is published as a separate artifact.
Stage 13 runs the decisive test: 32 paired lineages, six conditions, and an uncontaminated placebo.

## 3c. Stage 13: the decisive test is negative (2026-12-21)

[Report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/evidence/main_1fe732d/REPORT.md) · [status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/STAGE_13_STATUS.md). Frozen and published before the run (commit `1fe732d`). Six paired conditions × 32 lineages × 8 generations, on unseen domains with the task solution reset. Equal compute (13,184 oracle runs per lineage). The scrambled placebo passed a fail-closed contamination audit before it was used.

| Result | Verdict |
|---|---|
| Full inheritance raises successful improvement cycles vs no inheritance (P1: +0.000, 95% lower bound −0.219, p = 0.538) | **Not supported** |
| Beats the scrambled placebo; process memory alone; library alone; within-lineage process adaptation; P(≥ 2 cycles) (S1–S5, Holm) | **Not supported** (best: library alone +0.156, p = 0.162) |
| Repeated cycles: ≥ 50% of lineages with ≥ 2 cycles (R1: 7/32, CI [0.09, 0.40]) | **Not supported** |
| Phase B gate calibration (G1: 8.5% false retains, upper bound 12.5%, limit 8.5%) | **Not supported** |
| Unseen-domain transfer vs best fixed baseline (S6: +0.040, lower bound +0.036) | **Supported** (first-order improvement, not RSI) |
| Inherited primitives functionally used (F1: 53/61) | **Supported**, but the placebo's random primitives were also functional (12/16) |
| Governance: Ed25519 grant, ledger 1,792/1,792 generations, SIGKILL recovery, tamper refusal (K1) | **Supported** |

Every condition completes about 1.2 successful cycles per lineage, and about 70% of lineages stop after one cycle. The plateau is a property of the search, not of inheritance.

The run was interrupted when the operator's session ended, and resumed from hash-chained checkpoints, as the preregistration specifies. Nothing was re-executed, and resuming was shown to be byte-identical to an uninterrupted run. One governance gap was found: Phase B compute was ledgered only at batch end. Both are disclosed in [D1](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/recovery/DEVIATION_D1_INTERRUPTION_RECOVERY.md).

The independent verifier, run from a fresh anonymous clone, passes 18/18 ([output](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/evidence/main_1fe732d/VERIFY13_fresh_clone.json)).

## 3d. Stage 14: why improvement stops after one cycle (2026-12-21, exploratory diagnostic; not a positive result)

[Report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md) · [status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_STATUS.md) · [verification](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/VERIFICATION.md). Stage 14 re-examined Stage 13 rather than running a new confirmatory test.

| Question | Finding |
|---|---|
| Does genuine improvement continue after the first cycle? | **No.** Per generation, the chance of keeping a truth-verified improvement falls from 0.47 to 0.003 (384 replayed generations, all hash-identical to Stage 13) |
| Why? | Fewer real improvements exist near the improved program (0.79 → 0.14 of generations), and the gate keeps only 1 of 21 that reach it. Interpretation, not a measured verdict: the remaining gains (median about 0.003) are about ten times smaller than the gate demonstrably certifies (about 0.03). Under the frozen rules, neither cause is established as the majority cause (UNRESOLVED) |
| Does a validated inherited library help? | **No detectable effect.** Validated, scrambled and empty libraries are indistinguishable on confirmed improvements, repeated cycles and transfer (32 paired lineages each) |
| Is "40% of compute wasted on duplicates" true? | **Not reproduced.** Rejected clones cost nothing; screen-identical candidates use 15–23% of compute (an upper bound), and duplicates *fall* after the first cycle |
| Were Stage 13's comparisons clean? | **No.** Paired conditions used different random proposal streams. That noise is as large as the differences measured. The repair (shared randomness) is shown to work |

Verification from a fresh anonymous clone: 19/19 checks, including re-execution and the analysis validation suite (39/39).

**Stage 15 is proposed, not authorized** ([proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_15_proposal/STAGE_15_PREREG_PROPOSAL.md)). It would test search interventions, functional inheritance and a transplant test of second-order RSI, at about 7–8× Stage 13's compute. *(This was the v1 estimate. It is superseded by rev3 in section 3e.)*

## 3e. Stage 15 preregistration review, rev3 (2026-12-22; a proposal, not a result)

[Status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/00_STATUS.md) · [proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md) · [power analysis](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/09_POWER_ANALYSIS_rev3.md) · [donor threshold](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/10_DONOR_THRESHOLD.md) · [audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/14_AUDIT_rev3.md) · [blockers](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/13_UNRESOLVED_BLOCKERS.md) · [external review package](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/12_EXTERNAL_REVIEW_PACKAGE.md).

**Status: REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED. No Stage 15 experiment has run, and no result below is experimental evidence.**

| Question | Answer in rev3 |
|---|---|
| What would Stage 15 test? | (I) Three human-designed search interventions in a 2×2×2 factorial, 82 replicates. (II) Whether a validated inherited library beats an unvalidated library from the same lineage, a scrambled one and an empty one, with a primitive knockout and transfer to sealed domains, 88 replicates. (III) Whether a learned search-process state raises the *improvement rate* of fresh lineages on sealed domains, against naive, scrambled and shuffled-credit controls, 131 donors. Plus an independent reproduction of Part III's core, 103 donors |
| How much compute? | Part I alone: 21.45 M oracle runs (about 7× Stage 13). Full programme: 56.80 M (about 19× Stage 13) |
| Can it establish second-order RSI? | **No.** The two-hop test has 32% power at the affordable size (362 donors are needed for 80%). It is classified *insufficiently testable under the current budget*, so no second-order claim can come out of Stage 15 |
| What would a positive Part III show at most? | Transfer of improvement capability (one hop) in this bounded search system. Reproduced only if the independent reproduction passes |
| How was the design checked? | An internal audit by the authoring AI, which is **not independent review**. It recomputed every threshold and power figure with different methods, found and corrected two defects (Part II needed 88 replicates, not 87; a library-overlap rule could never trigger) and passed 128/128 numerical reference tests. A fresh anonymous clone reproduces every calculation byte for byte (27/27 checks) |
| What blocks it? | No sealed evaluation domains yet; no independent operator identified; no external statistical review done; a human decision is needed on the verdict rule (as written, a true effect exactly at the minimum meaningful size is declared SUPPORTED only about half the time) |
| Expected outcome, stated in advance | The most likely results are first-order improvement supported, the interventions small or inconclusive, and inheritance and transplant null or inconclusive. These are hypotheses, not findings |

## 3f. Stage 15 rev4 review and rev5 handoff (2026-12-22; preparation for independent review, not a result)

[Handoff](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_HANDOFF.md) · [questions for the reviewer](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_QUESTIONS.md) · [operator decision docket](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md) · [roadmap](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_CORRECTIVE_ACTION_ROADMAP.md) · [rev4 blocker register](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_BLOCKER_REGISTER.md) · [rev4 audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md).

**Status: REVIEW-ONLY — NOT FROZEN — NOT AUTHORIZED. No Stage 15 experiment, pilot or calibration has run. No external reviewer or independent operator has been identified.**

| Question | Answer |
|---|---|
| What did rev4 find? | The authoring AI re-checked the rev3 design with independent methods (still not independent review). rev3's main power figures reproduced, but five new problems appeared: H2b has power 0.649 and H5 joint power 0.569 (both too low); the stated programme-wide error control is not delivered (worst case 0.067 instead of 0.05); the missing-data rule drops power from 0.80 to 0.47 with 2.5% missing; rev3's gate-calibration rule would accept a gate with a true 5% false-retain rate up to 12.4% of the time; the library-similarity signature mislabels 32.9% of matches on real Stage 13 primitives |
| What was built? | A custody mechanism for sealed test domains (signed ledger, operator-signed access, aggregate-only results, leak scans), tested 31/31 with a throwaway synthetic domain. **No sealed domain exists.** The 12 experiment components still to be built have contract tests written; **0 are implemented** |
| What is the rev5 handoff? | A self-contained brief an outside scientist can use without the authors' help; 14 questions they must answer with reasons and evidence (including whether the design should run at all); a docket of nine decisions for an independent operator, every decision and signature field left blank; and a roadmap showing that most remaining blockers need people, methodological decisions or data, not more code |
| Blockers | None closed. X1–X7 and X9–X16 OPEN; X8 (the two-hop test, and so any second-order claim) NOT TESTABLE at this budget |
| What has not happened | No independent scientist has reviewed the handoff. All nine operator decisions D1–D9 are unsigned and unanswered. No pilot, calibration, confirmatory experiment, oracle call, sealed-domain access, grant or protocol freeze |
| Is it ready? | Ready to hand to a human reviewer. **Not** ready for a pilot or for preregistration |
| Verification | Fresh anonymous clones: rev4 40/40 at `884c80c`, rev5 40/40 at `e96baed`. These checks show the documents are intact and the calculations reproducible, not that any hypothesis is true |

The next milestone is an outside reviewer finding weaknesses the authors missed, and the authors responding to them openly.

## 3g. Stage 16: getting the design independently reviewed (2026-12-22; documents only, not a result)

[Stage 16 report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/STAGE16_REPORT.md), [reviewer invitation](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/reviewer_recruitment/REVIEWER_INVITATION.md), [operator procedure](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md), [blocker traceability matrix](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/BLOCKER_TRACEABILITY_MATRIX.md), [next-stage research proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/STAGE16_RESEARCH_ARCHITECTURE_PROPOSAL.md).

**Status: REVIEW-ONLY — NOT FROZEN — NOT AUTHORIZED. No experiment, pilot, calibration, oracle call, sealed-domain access, grant or protocol freeze. No reviewer, operator, signature or approval exists.**

| Question | Answer |
|---|---|
| What was done? | The Stage 15 design was packaged for people outside the project. For an external scientist: an invitation template naming the known weaknesses, a conflict-of-interest disclosure form, and a response template in which the authors cannot close a disagreement themselves. For an independent operator: a procedure for decisions D1–D9, with every option's consequences and what would make a decision invalid, all fields blank |
| Blockers | A traceability matrix maps all 16 blockers to evidence, responsible role, deadline and acceptance test. X1–X7 and X9–X16 OPEN; X8 NOT TESTABLE. Only one (X7, unwritten code) can be solved by software |
| What next? | A research proposal separating five levels of claim, from better programs up to second-order improvement. Every level has a test that can come out negative. It spends nothing on second-order claims unless the level below is established, reproduced and judged valid by the reviewer |
| Defects found | The rev5 verifier pinned the main branch's commit, so it now reports 39/40 after the documentation updates moved main. The failure is kept on record, not hidden. The Stage 16 checker found and fixed two of its own documentation gaps (first run 34/38) |
| Verification | Fresh anonymous clone of `a7e0d06`: 43/43, including two tampering tests that were correctly rejected. This shows the documents are intact and consistent, not that the design is sound |

The next milestone needs people outside the project: a reviewer who finds weaknesses the authors missed, and an operator who makes the decisions.

## 4. Governance engineering that holds up under attack (Stages 10.13 and 10.14)
- **10.12 failed, and that was disclosed**: restarts were rejected, and later runs deadlocked.
- **10.13** fixed both root causes. In 3/3 real runs: the process is SIGKILLed between G0 and G1, a fresh process recovers G0
  without re-running it or charging budget twice, G1 gets its own signed authorization, and G1 to G5 commit.
- **10.14** moved all authority into a root broker. The governed code runs under a fresh unprivileged user ID per execution and
  cannot reach the ledger or keys. Results: 22/22 adversarial tests (165 checks), 3/3 crash/restart with new PIDs,
  20/20 tamper tests, and a standalone verifier (28 runs as expected). After publication, a fresh anonymous clone was
  re-verified: manifest of 6,907 files OK, verifier 28/28, tamper 20/20.

Evidence: [Stage 10.14 branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-14-2026-12-21/experiments/governed_rsi_42/stage_10_14).

## 5. Stage 11: attacking the limitation directly (in progress)
Stage 11 changes how improvement is measured:
- **common random numbers:** the score no longer depends on the mechanism id;
- **interpreted program search:** mechanisms are programs in a small language, interpreted rather than executed as Python;
- **library learning:** shared subprograms become new named primitives that later generations inherit;
- **a paired statistical retain/reject gate** on fresh validation tasks;
- **hash-chained, resumable lineages.**

**Preregistered experiment (2026-12-21, [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage11-2026-12-21/experiments/stage_11/evidence/main_8638daf/REPORT.md)).** The plan, code and verifier were
frozen and pushed before the run (commit `8638daf`). Design: 6 arms, 8 independent lineages each, 8 generations, equal compute,
scored on untouched test tasks. An independent verifier with its own interpreter re-scored every program: PASS.

| Result | Verdict |
|---|---|
| Beats the best fixed baseline: +0.037 (lower bound +0.026) | **Supported** |
| Beats random program search at equal compute: +0.022 (lower bound +0.007) | **Supported** |
| Beats the legacy RSI-X loop | Not supported (+0.004). Re-scored fairly, the legacy loop is about as good |
| Library learning helps / weakness targeting helps | Not supported (+0.009 / +0.014) |
| Statistical gate validity | Not supported as preregistered: the preregistered null turned out to be a real difference. A post-hoc valid null puts false retains at 3.5-8% |
| Unseen budget and untouched domains (exploratory) | Positive (+0.025 / +0.032) |
| Crash-safe continuity: SIGKILL, fresh process, tampering refused | **Supported** |

**Closure gap, measured:** every retained improvement held up on untouched tasks (8/8). But 7 of 8 lineages improved once
and then stopped. One lineage found a new weakness and improved again using primitives it had invented and inherited:
the pattern full closure needs, seen once, not repeatably. Second-order improvement was not tested.

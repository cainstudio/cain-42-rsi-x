# CAIN-42 / RSI-X: Investor evidence portal

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

(Independent external replications: 0.)

**Stage 15 status (2026-12-22).** Stage 15 rev5 is an **external-review handoff, not an approved experiment**, published at [`e96baed`](https://github.com/cainstudio/cain-42-rsi-x/tree/e96baed1957b8867a09781d3c510ecd1bcb1f74b). **No independent scientist has reviewed it yet.** All nine independent-operator decisions (D1–D9) are **unsigned and unanswered**; no independent operator has been identified. Blockers X1–X7 and X9–X16 are **OPEN**; X8 (the two-hop test, and so any second-order claim) is **NOT TESTABLE** within the current budget. No pilot, calibration, confirmatory experiment, oracle call, sealed-domain access, grant or protocol freeze has occurred. Publication, internal verification and clean-clone verifier passes are not independent scientific validation.

This portal collects everything CAIN-42 has measured about governed recursive self-improvement (RSI): what worked, what
failed, and what is still open. Each result links to raw artifacts in this repository and states how strong it is.
Nothing here is a proof of RSI. Local passes are the project's own checks, not independent replication.

**Contact the project lead:** [LinkedIn](https://www.linkedin.com/in/vicentenoriega)

| Page | Contents |
|---|---|
| [Evidence catalog](EVIDENCE_CATALOG.md) | Every stage and campaign, its verdict, commit and evidence branch |
| [Key findings](KEY_FINDINGS.md) | The results that matter most, positive and negative |
| [Verify it yourself](VERIFY.md) | Commands that anyone can run on a fresh clone, with the expected output |
| [Claims and limits](CLAIMS_AND_LIMITS.md) | What is and is not claimed, plus known open problems |

## Where the project stands (2026-12-22)

| Area | Best evidence | Verdict |
|---|---|---|
| First-order improvement (RSI-X G0 to G5, synthetic suite) | +0.106 sealed quality, 95% CI [0.030, 0.183], 5 seeds | Supported in a narrow synthetic scope, **but under re-examination** (finding E0) |
| Compounding across generations | G0 to G1 jump, then 0.0 from G1 to G5 | **Not supported** (plateau) |
| Second-order ("the improver improves the improver") | Published run inconclusive (p=0.314). Preregistered rerun positive (+0.042) but deterministic and contradicting the published run | **Not established** |
| Governance: crash-safe, budget-bounded generational execution | Stage 10.13: 3/3 real SIGKILL runs. Stage 10.14: privilege-separated broker, adversarial 22/22, crash/restart 3/3, tamper 20/20 | **Engineering PASS within scope; programme status PARTIAL** |
| Scientific validity of the legacy evaluator | Finding E0: legacy parameter-mechanism scores depend only on the mechanism id | **Problem found and disclosed.** Stage 11 replaces the evaluator |
| Stage 11 (statistically gated, library-learning search) | [Preregistered experiment](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage11-2026-12-21/experiments/stage_11/evidence/main_8638daf/REPORT.md): +0.037 vs best fixed baseline (lower bound +0.026), +0.022 vs random search; 8/8 retained improvements held on untouched tasks | **Mixed.** Not better than the legacy loop; ablations null; plateau after one improvement in 7/8 lineages; second-order not tested |
| Stage 12 (second-order test: does inherited knowledge raise the rate of later improvements?) | [Preregistered experiment](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage12-2026-12-21/experiments/stage_12/evidence/main_0a04043/REPORT.md): beats best fixed baseline +0.046; unseen-domain transfer +0.014; gate false-retain rate 5.0% | **Second-order NOT established.** Cycle-rate hypotheses not supported after Holm; placebo control invalid; multi-cycle repeatability 3/12 |
| Stage 13 (decisive second-order test: 6 paired conditions × 32 lineages, uncontaminated placebo) | [Preregistered experiment](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/evidence/main_1fe732d/REPORT.md): full inheritance vs no inheritance +0.000 successful cycles per lineage (p = 0.54); 7/32 lineages with ≥ 2 cycles; unseen-domain transfer +0.040 (first-order); verifier PASS 18/18 from a fresh clone | **Second-order NOT established (3/9 criteria).** Inheritance gives no cycle-rate gain; plateau after one cycle in about 70% of lineages; Phase B gate miscalibrated (8.5% false retains); interruption and resume disclosed |
| Stage 14 (diagnosis: why improvement stops after one cycle) | [Diagnostic report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md): after the first improvement, genuine improvements are retained in 0.3% of generations (vs 47% before); a validated inherited library performs no better than a scrambled or empty one; fresh-clone verification 19/19 | **Exploratory diagnosis, not a success.** Sustained recursion and second-order RSI not established. Stage 15 proposed, not authorized |
| Stage 15 (preregistration review, rev3: design of the next test) | [Revised proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md), [power analysis](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/09_POWER_ANALYSIS_rev3.md), [internal audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/14_AUDIT_rev3.md), [open blockers](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/13_UNRESOLVED_BLOCKERS.md). Three parts: search-process factorial (82 replicates), functional inheritance with four library controls (88), process transplant to sealed domains (131 donors), plus an independent reproduction (103). Part I alone: 21.45 M oracle runs; full programme: 56.80 M. Fresh-clone verifier 27/27 (documents and recalculations only) | **A proposal, not a result. NOT FROZEN, NOT AUTHORIZED; no Stage 15 experiment has run.** The two-hop test, and therefore second-order RSI, is insufficiently testable at this budget. Blocked on: sealed evaluation domains, an independent operator, an external statistical review, and a verdict-rule decision |
| Stage 15 rev4 review and rev5 handoff (getting the design independently reviewed) | [handoff](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_HANDOFF.md), [reviewer questions](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_QUESTIONS.md), [operator decision docket](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md), [corrective roadmap](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_CORRECTIVE_ACTION_ROADMAP.md), [rev4 blocker register](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_BLOCKER_REGISTER.md), [rev4 independent-method audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md). The authors' own audit found further design problems (underpowered H2b and H5, error control weaker than stated, missing-data rule too harsh, gate calibration rule invalid under clustering, library signature too coarse). The handoff packages everything for an outside scientist and an independent decision-maker. Verifiers 40/40 from fresh clones (documents and calculations only) | **Review-only. Not frozen, not authorized, nothing run.** No blocker closed. No external reviewer or independent operator has been found yet. Second-order RSI cannot be tested within this budget |
| Independent external replication | None | **Not established** |

## Fastest check (under a minute, read-only)

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
python3 verification/offline_verifier.py --root .      # expect "ok": true, 65 checks
git checkout campaign-governed-rsi-stage11-2026-12-21
python3 -I experiments/stage_11/E0_legacy_degeneracy.py /tmp/e0.json   # expect DEGENERATE_ON_ORIGINAL_DOMAINS
```

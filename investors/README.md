> **Not current.** This page describes the state of 24 December 2026 or earlier. The current results are in the [README](../README.md). The audit command below does not work at the moment, because one of the two evidence repositories it downloads is private since 25 December 2026.

# CAIN-42 / RSI-X: Investor evidence portal

## Audit result, 24 December 2026: three PASS, two certificates

**Grokbot's fifth audit gave CAIN-42 three PASS attestations, a separate PASS for nine of our security libraries, and two formal certificates.** It worked on its own Linux machine, from fresh anonymous copies of our public repositories, deleted our published RSI-X outputs and regenerated all 200 covered files identically.

| Area | Second | Third | Fourth | **Fifth** |
|---|---|---|---|---|
| Rerunning the RSI-X campaigns: 200 of 200 covered files identical | ADVERSE | QUALIFIED | PASS | **PASS** |
| Evidence integrity: every one of 64 forged copies rejected | ADVERSE | ADVERSE | QUALIFIED | **PASS** |
| Rerunning the RSE-3 study: every row matches the corrected table | not tested | QUALIFIED | PASS | **PASS** |
| Security fixes: 9 of 11 repositories PASS on their own | ADVERSE | QUALIFIED | QUALIFIED | **QUALIFIED** |
| Overall opinion | ADVERSE | ADVERSE | QUALIFIED | **QUALIFIED** |

| Certificate | Verdict |
|---|---|
| Reproducibility | **CERTIFIED** |
| Evidence and release integrity | **CERTIFIED** |
| Security of the public libraries | NOT CERTIFIED: 11 open test cases in two libraries |
| Overall public release | NOT CERTIFIED: needs all three above |

**What this means.** Our published numbers for these two studies come out the same when our code is run again, and altered copies are detected. It does not show recursive self-improvement or AGI, and Grokbot states that it is not independent scientific replication. The RSE-3 result itself is negative. Grokbot is an external AI auditor working at our request; it reports no payment and no control by us. [Full result, exact versions, signing key and open points](../FIFTH_SCAN_RESULT.md).

## Verify CAIN-42 yourself: about 30 seconds, no account needed

[![independent audit](https://github.com/cainstudio/cain-42-rsi-x/actions/workflows/independent-audit.yml/badge.svg?branch=main)](https://github.com/cainstudio/cain-42-rsi-x/actions/workflows/independent-audit.yml?query=branch%3Amain)

**One click, no install:** open the badge to see the latest audit, run by GitHub after every change and daily, with the full report on the run page.
- **Green** means 0 integrity failures and every recalculated number matches. It does **not** mean RSI is proven.
- This run is started by the project's own repository: convenient, not independent. To verify independently, run the two commands below yourself (about 30 seconds), or fork the repository and run the `independent-audit` workflow in your own account.

```bash
git clone --depth 1 -b stage17-kit-integrity-2026-12-23 https://github.com/cainstudio/cain-42-rsi-x.git cain42-audit
sh cain42-audit/independent_audit/run_audit.sh
```

- **Needs** Python 3.10+ and git. On Windows, run `python cain42-audit/independent_audit/independent_audit.py --all --fetch`. No account, token or installs.
- **Measured** 28.9 seconds end to end, straight from GitHub (1.3 s download + 26 s audit, including 15 deliberate forgery attacks), on a 6-vCPU Linux machine.
- **What it checks**, using its own code (it imports and runs no CAIN-42 code):
  - integrity: 4,692 git objects re-hashed and 4,623 files checked against 11 published SHA-256 manifests;
  - commit provenance;
  - the Ed25519-signed grant and the 1,795-event hash-chained ledger;
  - every published number of Stage 13, Stage 14, RSI-SO-1 and Stream V2 that it lists, recalculated from the raw data.
- **Latest result** (the authors' own run; rerun it to check it): **73 checks verified · 0 failed · 5 flagged · 18/18 forgeries caught** (83 verified when run with `--network`, as the badge run is, which adds 10 comparisons with GitHub's branch heads). Flags include:
  - the RSI-SO-1 "partially supported" label does not follow from its own preregistered rule;
  - the HDA repository's `reproduce.sh` does not work for outsiders.
- **Read without running:** [latest audit report](https://github.com/cainstudio/cain-42-rsi-x/blob/stage17-kit-integrity-2026-12-23/independent_audit/docs/LATEST_AUDIT_REPORT.md). Reading it is not verification.
- **What it does not do:**
  - **It verifies; it does not replicate.** It shows the published evidence is intact and that its numbers follow from the raw data. It does not show that recursive self-improvement works.
  - Rerunning the experiments takes hours of compute; independent replication takes another research group, typically months. See [how to replicate](https://github.com/cainstudio/cain-42-rsi-x/blob/stage17-kit-integrity-2026-12-23/independent_audit/docs/REPLICATE.md).
  - Of 17 registered claims, 7 are recalculated (level L2) and 10 are integrity-checked only (L1). **None is independently replicated.**
  - The kit covers the two evidence repositories behind the public RSI claims, not all 1,030 cainstudio repositories ([list of what is not audited](https://github.com/cainstudio/cain-42-rsi-x/blob/stage17-kit-integrity-2026-12-23/independent_audit/registry/not_audited_repositories.json)).
- [Auditor guide](https://github.com/cainstudio/cain-42-rsi-x/blob/stage17-kit-integrity-2026-12-23/independent_audit/AUDITOR_README.md) · [Claim registry](https://github.com/cainstudio/cain-42-rsi-x/blob/stage17-kit-integrity-2026-12-23/independent_audit/docs/CLAIM_REGISTRY.md) · [What cannot yet be reproduced](https://github.com/cainstudio/cain-42-rsi-x/blob/stage17-kit-integrity-2026-12-23/independent_audit/docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**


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
| [Verify in 30 seconds](#verify-cain-42-yourself-about-30-seconds-no-account-needed) | One command; independent audit kit; what it does and does not prove |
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
| Stage 16 (2026-12-22): preparing independent review; documents only | [Stage 16 report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/STAGE16_REPORT.md), [reviewer invitation](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/reviewer_recruitment/REVIEWER_INVITATION.md), [operator procedure](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md), [blocker traceability matrix](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/BLOCKER_TRACEABILITY_MATRIX.md), [next-stage research proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/STAGE16_RESEARCH_ARCHITECTURE_PROPOSAL.md). Materials ready to send to an outside scientist (invitation, conflict-of-interest disclosure, response template that keeps dissent on record) and to an independent operator (decisions D1–D9, every field blank). A matrix maps each blocker to its evidence, responsible role and acceptance test. A proposal for the next stage separates five levels of claim (better programs, better search, inheritance, recursive improvement, second-order improvement), each designed so it can come out negative. Verifier 43/43 from a fresh clone (documents only) | **Review-only. Nothing run, frozen or authorized.** No reviewer or operator has been recruited yet; that needs people, not code. No blocker closed; second-order improvement stays untestable at this budget |
| Independent external replication | None | **Not established** |

## Fastest check (under a minute, read-only)

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
python3 verification/offline_verifier.py --root .      # expect "ok": true, 65 checks
git checkout campaign-governed-rsi-stage11-2026-12-21
python3 -I experiments/stage_11/E0_legacy_degeneracy.py /tmp/e0.json   # expect DEGENERATE_ON_ORIGINAL_DOMAINS
```

# FIRME AI | CAIN-42: Governed Recursive Improvement

> **Audit result, 24 December 2026: three PASS, two certificates.** Fifth Grokbot audit: **PASS** for rerunning the two campaigns (200 files), evidence integrity and RSE-3, plus a separate **PASS** for nine security libraries. **CERTIFIED** for reproducibility and for evidence integrity. Security fixes and the overall opinion are **QUALIFIED**, and the security and overall certificates are not granted yet. A PASS here means the published numbers can be reproduced from our code. It is not support for RSI. [Full result](FIFTH_SCAN_RESULT.md).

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


## Now running: Stage 20, does the improver get better at improving?

**Status, 22 December 2026: in development, not frozen, no result.** The design pilot is running. The confirmatory experiment has not started, so there is nothing to claim yet.

- **Question:** given the same starting system and the same compute, does a later CAIN-42 improver produce a better next improver than an earlier one?
- **To pass, it must** beat the original improver (G0), three tuned fixed baselines (H, H2, H3) and a compute-matched control (B), show gains in every quarter of the search, and lose those gains when inherited parts are removed. The rules will be frozen before any test task exists.
- **Best possible internal result:** "INTERNAL CRITERIA MET, AWAITING EXTERNAL REPLICATION". Failures will be published as well.
- **Limits:** synthetic tasks only, and the main tests use a single, unusual problem type. Real-world transfer is not tested. All checks so far are by AI sessions working for this project.
- **Governance so far:** the authorization controls are still being attacked and repaired. MCPGate does not enforce Stage 20, and the experimenting account holds the signing keys, so authorization is not independent. [Attacks, including those that got through](https://github.com/cainstudio/cain-42-rsi-x/tree/stage20-review-and-action-receipts-2026-12-22/experiments/stage_20_review)
- **Checks by a second AI session of this project:** [attacks on the governance and the receipt service, code-blind verdict program](https://github.com/cainstudio/cain-42-rsi-x/tree/stage20-independent-checks-2026-12-22). [Unfinished pilot ledgers](https://github.com/cainstudio/cain-42-rsi-x/tree/stage20-review-and-action-receipts-2026-12-22/experiments/stage_20_review/pilot7_snapshot): development data, no result.
- **Separate development:** a [service that signs one receipt per action](https://github.com/cainstudio/cain-42-rsi-x/tree/stage20-review-and-action-receipts-2026-12-22/governance/action_receipts) and refuses everything else. No experiment runs under it yet.
- [Branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage20-2026-12-22) · [Draft protocol](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage20-2026-12-22/experiments/stage_20/PREREGISTRATION.md) · [Known failures](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage20-2026-12-22/experiments/stage_20/engineering/FAILURES.md) · [Peer review (internal, not blind)](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage20-2026-12-22/experiments/stage_20/independent/peer_review/PEER_REVIEW.md)

**FIRME AI CORPORATION** is building governance infrastructure for recursive AI improvement.

**CAIN-42 / RSI-X** is an experimental research platform investigating governed recursive improvement through explicit authorization, bounded execution, durable evidence, evaluation, and fail-closed controls.

**Core principle:** `NO AUTHORIZATION → NO EXECUTION.`

> This page is the public research front door. It distinguishes intended architecture from implemented, tested, published, partial, and unestablished capabilities. No evidence → no claim.

**Contact:** [LinkedIn](https://www.linkedin.com/in/vicentenoriega)

## Table of contents
- [Verify CAIN-42 yourself](#verify-cain-42-yourself-about-30-seconds-no-account-needed)
- [Now running: Stage 20](#now-running-stage-20-does-the-improver-get-better-at-improving)
- [Mission](#mission)
- [Current status](#current-status)
- [Architecture and ecosystem](#architecture-and-ecosystem)
- [Governed recursive improvement lifecycle](#governed-recursive-improvement-lifecycle)
- [42-stage program](#42-stage-program)
- [Stage 1–9 evidence](#stage-19-evidence)
- [Governance and security model](#governance-and-security-model)
- [RSI-X research evidence](#rsi-x-research-evidence)
- [Reproduce / verify](#reproduce--verify)
- [Evidence links](#evidence-links)
- [Claim boundaries](#claim-boundaries)

## Mission

FIRME AI's mission is to build governance infrastructure for recursive AI improvement — making AI improvement controllable, auditable, authorized, and independently verifiable.

CAIN-42 investigates five connected capabilities:
1. Governed modification and execution (scoped/prototype controls; not universal enforcement).
2. Evidence-based candidate evaluation and retention/rejection gates.
3. Recursive improvement of the improvement process.
4. Generational inheritance and reproducibility.
5. Independent verification and bounded autonomy.

**Current status:** experimental/prototype evidence only. No demonstrated autonomous closed RSI, no validated second-order/generational RSI, no universal enforcement, no independent external replication.

## Current status

| Claim | Status |
|---|---|
| AGI | **NOT ESTABLISHED** |
| Full RSI | **NOT ESTABLISHED** |
| Bounded RSI | **NOT ESTABLISHED** |
| Second-order RSI | **NOT ESTABLISHED** |
| Generational recursion | **NOT ESTABLISHED** |
| Universal governance enforcement | **NOT ESTABLISHED** |
| Independent external replications | **0** |

## Latest evidence (2026-12-22)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

**Stage 15 status (2026-12-22).** Stage 15 rev5 is an **external-review handoff, not an approved experiment**, published at [`e96baed`](https://github.com/cainstudio/cain-42-rsi-x/tree/e96baed1957b8867a09781d3c510ecd1bcb1f74b). **No independent scientist has reviewed it yet.** All nine independent-operator decisions (D1–D9) are **unsigned and unanswered**; no independent operator has been identified. Blockers X1–X7 and X9–X16 are **OPEN**; X8 (the two-hop test, and so any second-order claim) is **NOT TESTABLE** within the current budget. No pilot, calibration, confirmatory experiment, oracle call, sealed-domain access, grant or protocol freeze has occurred. Publication, internal verification and clean-clone verifier passes are not independent scientific validation.

**Investor evidence portal: [investors/README.md](investors/README.md)**. It covers every result, positive and negative, plus how to verify it.

| Branch | What it contains | Status |
|---|---|---|
| [`campaign-governed-rsi-stage10-14-2026-12-21`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-14-2026-12-21) | Privilege-separated governance broker (governed run under a fresh unprivileged UID), offline verifier, and evidence: adversarial 22/22, real SIGKILL crash/restart with a fresh process 3/3, tamper 20/20, verifier 28/28 as expected. An anonymous clone re-verified it after publication | **PARTIAL.** Self-run, NOT externally replicated. The credential incident is not fully contained |
| [`campaign-governed-rsi-stage11-2026-12-21`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage11-2026-12-21) | Finding E0, plus the **first preregistered Stage 11 experiment** ([report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage11-2026-12-21/experiments/stage_11/evidence/main_8638daf/REPORT.md)): 6 arms x 8 lineages x 8 generations, equal compute, untouched test tasks, independent verifier PASS | **Mixed.** S11 beats the best fixed baseline (+0.037) and random search (+0.022). It does not beat the legacy loop, and the ablations show no contribution from library learning or targeting. Lineages plateau after one improvement. Second-order not tested |
| [`campaign-governed-rsi-stage12-2026-12-21`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage12-2026-12-21) | Stage 12 preregistered second-order experiment ([status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage12-2026-12-21/experiments/stage_12/STAGE_12_STATUS.md), [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage12-2026-12-21/experiments/stage_12/evidence/main_0a04043/REPORT.md)): 144 lineages, equal compute, unseen domains with the task solution reset, Ed25519-authorized | **Mixed; second-order NOT established.** Supported: beats best fixed baseline (+0.046), unseen-domain transfer (+0.014), gate calibration (5.0% false retains), governance. Not supported: multi-cycle repeatability (3/12), every second-order cycle-rate hypothesis after Holm correction. The placebo control was invalid (it inherited a validated library). The original verifier gave 14/15 (one clean-tree defect, disclosed); a corrected procedure passes from a fresh clone |
| [`campaign-governed-rsi-stage13-2026-12-21`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage13-2026-12-21) | **Stage 13: decisive preregistered test of second-order RSI** ([status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/STAGE_13_STATUS.md), [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/evidence/main_1fe732d/REPORT.md)). Six paired conditions (full inheritance, process memory only, library only with a frozen process, no inheritance adaptive, no inheritance frozen, uncontaminated scrambled placebo) × 32 lineages × 8 generations, on unseen domains, at equal compute. Ed25519-authorized; 2,998,272 oracle runs, all ledgered | **Second-order RSI NOT established (3/9 acceptance criteria).** Inheritance did not raise the rate of successful improvement cycles: full vs none +0.000 cycles per lineage (p = 0.54), and all secondary comparisons null after Holm. Repeatability 7/32 lineages with ≥ 2 cycles (needs ≥ 50%). Phase B gate calibration failed (8.5% false retains). Supported: first-order unseen-domain transfer (+0.040), functional use of inherited primitives (53/61; the placebo's random primitives were also used), governance. The run was interrupted and resumed from checkpoints with nothing re-executed ([disclosure](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage13-2026-12-21/experiments/stage_13/recovery/DEVIATION_D1_INTERRUPTION_RECOVERY.md)). Independent verifier from a fresh clone: **PASS 18/18** |
| [`campaign-governed-rsi-stage14-2026-12-21`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage14-2026-12-21) | **Stage 14: why recursive improvement collapses (diagnostic)** ([report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md), [status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/STAGE_14_STATUS.md), [verification](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_14/VERIFICATION.md)). Truth-scored replay of 384 Stage 13 generations (0 hash mismatches) and a 96-lineage library counterfactual (validated / scrambled / empty). After the first improvement, the chance of a genuine retain falls from 0.47 to 0.003 per generation: fewer real improvements exist, and the gate cannot certify the small ones that remain. Validated, scrambled and empty libraries are indistinguishable. Stage 13 arms did not share proposal randomness (confounder found and repaired). Fresh anonymous clone verifier PASS 19/19. [Stage 15 proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage14-2026-12-21/experiments/stage_15_proposal/STAGE_15_PREREG_PROPOSAL.md) awaits human review | **COMPLETE as a diagnostic; exploratory.** E1–E4 UNRESOLVED, E5 supported (descriptive), E6 partial; L1–L3 UNRESOLVED. Sustained recursion and second-order RSI NOT established. Stage 15 NOT authorized |
| [`campaign-governed-rsi-stage15-review-2026-12-21`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage15-review-2026-12-21) | **Stage 15 preregistration review (rev3): a proposal, not an experiment** ([status](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/00_STATUS.md), [proposal](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md), [power analysis](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/09_POWER_ANALYSIS_rev3.md), [audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/14_AUDIT_rev3.md), [blockers](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/13_UNRESOLVED_BLOCKERS.md), [external review package](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/12_EXTERNAL_REVIEW_PACKAGE.md)). Three-part design: (I) search-process factorial, 82 replicates; (II) functional inheritance with validated, unvalidated, scrambled and empty libraries, 88 replicates; (III) process transplant to sealed domains, 131 donors; independent reproduction of Part III's core, 103 donors. Budget: Part I alone 21.45 M oracle runs; full programme 56.80 M (about 19× Stage 13). The two-hop test, and therefore second-order RSI, is classified INSUFFICIENTLY TESTABLE under this budget. The internal audit (by the authoring AI, not independent) recomputed the threshold and power figures with different methods and corrected Part II from 87 to 88 replicates and a vacuous library-overlap rule; 128/128 numerical reference tests. Fresh anonymous clone verifier PASS 27/27 (document and reproducibility checks only) | **REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED. No Stage 15 experiment has run.** Open blockers: no sealed evaluation domains, no independent operator identified, no external review completed, verdict-rule decision pending. Donor threshold τ = 0.147 proposed, convention-dependent |
| [`campaign-governed-rsi-stage15-rev5-handoff-2026-12-22`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22) (built on [`campaign-governed-rsi-stage15-rev4-review-2026-12-22`](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage15-rev4-review-2026-12-22)) | **Stage 15 rev4 review and rev5 external-review handoff: preparation for independent human review, not an experiment** ([handoff](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_HANDOFF.md), [reviewer questions](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_QUESTIONS.md), [operator decision docket](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md), [corrective roadmap](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_CORRECTIVE_ACTION_ROADMAP.md), [rev4 blocker register](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_BLOCKER_REGISTER.md), [rev4 independent-method audit](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md)). rev4: an audit of the rev3 design by the authoring AI using independent methods (not independent review). It reproduced rev3's headline powers and found new problems: H2b underpowered (0.649) and H5 joint power 0.569; programme-wide error control not delivered (least-favourable bound 0.067); worst-case missing-data rule halves power at 2.5% missing; gate acceptance rule invalid under lineage clustering (12.4% vs 5%); 12-position library signature inadequate (32.9% false matches). rev4 also built a sealed-domain custody mechanism, tested 31/31 with a throwaway synthetic domain (no sealed domain exists). rev5: a self-contained brief for an outside reviewer, 14 review questions, an operator decision docket (D1–D9, every decision and signature left blank) and a roadmap. Fresh anonymous-clone verifiers: rev4 40/40 at `884c80c`; rev5 40/40 at `e96baed` (document and reproducibility checks only) | **REVIEW-ONLY — NOT FROZEN — NOT AUTHORIZED. No Stage 15 experiment, pilot or calibration has run; nothing granted.** No blocker closed: 15 OPEN, X8 (two hop, so any second-order claim) NOT TESTABLE. No external reviewer and no independent operator yet; that is the next step. Ready to hand to a human reviewer |

**Finding E0 (reproducible: `experiments/stage_11/E0_legacy_degeneracy.py`).** On the original RSI-X domains, every legacy
*parameter* mechanism spends its whole oracle budget in warm-up, so strategy and parameters have no effect. The score depends
only on the mechanism id that seeds the evaluator's noise (a 0.11-0.16 spread across ids). Improvements between parameter
mechanisms are therefore unsupported. The RSI-X headline numbers below were produced under the same id-keyed noise and need
re-measurement with common random numbers; until then, treat them as unverified. Stage 11 replaces that evaluator and gates
every retain decision with a paired statistical test. In the preregistered run, every improvement it retained held up on untouched tasks (8/8), but 7 of 8 lineages stopped after one.

## Architecture and ecosystem

| Component | Role | Actual status |
|---|---|---|
| **CAIN Studio** | Hosted/managed governance + research environment | Product/positioning surface; not proof of universal runtime enforcement |
| **MCPGate** | Self-hosted, customer-controlled enforcement infrastructure | Separate component; integration not proven universal in this repo |
| **ClawX** | Local desktop assistant interface/approval layer | Separate component; not runtime-proven here |
| **CAIN-42 / RSI-X** | Experimental governed recursive-improvement research platform | This repo: executable dev harnesses, campaign evidence, bounded security prototypes |

**Flow (intended):** `AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS`

Architectural positioning is not proof of universal runtime enforcement.

## Governed recursive improvement lifecycle

Intended lifecycle (target, not fully demonstrated):
1. **Discover** — identify a measurable weakness.
2. **Hypothesize** — formulate a testable improvement hypothesis.
3. **Invent & implement** — create a candidate improvement.
4. **Evaluate** — test against frozen criteria, equal-compute controls, untouched tasks.
5. **Retain/reject** — evidence-based decision.
6. **Inherit** — preserve accepted improvement + provenance.
7. **Repeat** — next cycle under enforceable governance.
8. **Improve the improver** — test whether improvement process improves.

**Distinction:** a scripted generation pipeline is not a genuinely autonomous, self-directed recursive improvement loop. CAIN-42 currently has a scripted/partially connected dev loop — not a demonstrated autonomous closed RSI loop.

## 42-stage program

| Stages | Block | Status |
|---:|---|---|
| 1–6 | Foundation and governance specification | IN PROGRESS (1 published, 2–6 partial) |
| 7–12 | Enforceable governance | IN PROGRESS (7–9 partial) |
| 13–18 | Autonomous orchestration | FUTURE |
| 19–24 | Governed invention and evaluation | FUTURE |
| 25–30 | Recursive improvement | FUTURE |
| 31–36 | Repeated autonomous operation | FUTURE |
| 37–42 | Independent verification and final demonstration | FUTURE |

Stages 10–42: FUTURE / NOT ESTABLISHED (roadmap only).

## Stage 1–9 evidence

| Stage | Title | Verdict | Key result (verified) | Evidence |
|---:|---|---|---|---|
| 1 | Foundation and governance specification | **PUBLISHED** | Baseline inventory, threat model, auth requirements, guardrail matrix, 42-stage roadmap, scientific criteria. JSON validation PASS. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage1-2026-12-20/experiments/governed_rsi_42/STAGE_01_REPORT.md) · [`507a9ff`](https://github.com/cainstudio/cain-42-rsi-x/commit/507a9ff546aad04953e51874a78ad97b103367af) |
| 2 | Enforceable governance control plane | **PARTIAL** | 12-op lifecycle inventory; reproduced ledger 6/6, 4F.12 10/10, 4F.13 7/7. 4F.14 same-privilege env/key/ledger redirect bypass confirmed. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage2-2026-12-20/experiments/governed_rsi_42/stage_02/STAGE_02_REPORT.md) · [`3a6de2a`](https://github.com/cainstudio/cain-42-rsi-x/commit/3a6de2a3928c65c6f3504d772b8bad8b62397d99) |
| 3 | Real lifecycle authorization | **PARTIAL** | Guarded `run_generation()` lineage write when `RSIX_REQUIRE_GUARDED_MUTATION=1`. Tests 4/4 PASS (authorized, replay blocked, wrong binding blocked, bad signature blocked). | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage3-2026-12-20/experiments/governed_rsi_42/stage_03/STAGE_03_REPORT.md) · [`e928178`](https://github.com/cainstudio/cain-42-rsi-x/commit/e928178edf4899fb27c1c718371c87d0c634f9d8) |
| 4 | Generation mutation governance | **PARTIAL** | All `run_generation()` staged artifacts committed as one guarded operation. No-auth test: blocked, `files_written=[]`. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage3-2026-12-20/experiments/governed_rsi_42/stage_04/STAGE_04_REPORT.md) · [`13435bc`](https://github.com/cainstudio/cain-42-rsi-x/commit/13435bc46ee3290fcb2f9ab945aa1bd39a5d6a71) |
| 5 | Orchestration/preregistration governance | **PARTIAL** | `run_all()` prereg write guarded in guarded mode; runner-entry guard blocks without auth. Multi-step auth budget design not implemented. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage3-2026-12-20/experiments/governed_rsi_42/stage_05/STAGE_05_REPORT.md) · [`65ae422`](https://github.com/cainstudio/cain-42-rsi-x/commit/65ae422db8309d5e242d083e9c3baa3258b0f521) |
| 6 | Bounded authorization grant model | **PARTIAL** | Grant schema + durable ledger + 6/6 tests (budget exhaustion, generation limit, expiry, revoked, concurrent single-consume). Not wired into run_all. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage6-2026-12-20/experiments/governed_rsi_42/stage_06/STAGE_06_REPORT.md) · [`ef56ea3`](https://github.com/cainstudio/cain-42-rsi-x/commit/ef56ea3dac5da7e38d30704450671c4ba9fee9c2) |
| 7 | Grant-wired execution attempt | **PARTIAL/BLOCKED** | Grant mode wired; bounded 2-gen demo blocked by auth-layer conflict; fail-closed, no prereg/gen files written. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage7-2026-12-20/experiments/governed_rsi_42/stage_07/STAGE_07_REPORT.md) · [`d9dc9ae`](https://github.com/cainstudio/cain-42-rsi-x/commit/d9dc9aed1cc3b7b971b5b05265da5bac46735960) |
| 8 | Bounded governed run (budget enforcement) | **PARTIAL** | Temp governance-only run: prereg written, G1+G2 committed; G3 blocked `operation_budget_exhausted`. G0 accounting anomaly (unaccounted dir). | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage8-2026-12-20/experiments/governed_rsi_42/stage_08/STAGE_08_REPORT.md) · [`c79c081`](https://github.com/cainstudio/cain-42-rsi-x/commit/c79c081e83689e45badd8c4321b183fd6fa82fce) |
| 9 | G0 accounting fix + verified bounded run | **PARTIAL** | Root cause: G0 used unguarded direct `jdump()`. Fixed by routing G0 through guarded commit. Verified run (max_operations=4): prereg(-1), G0(0), G1(1), G2(2) recorded; G3 blocked fail-closed. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage9-2026-12-20/experiments/governed_rsi_42/stage_09/STAGE_09_REPORT.md) · [`79ce748`](https://github.com/cainstudio/cain-42-rsi-x/commit/79ce748f073b602064f51830e2702fcb8d2487ae) |
| 10 | Post-run per-artifact auth + reconciliation | **PARTIAL** | Per-artifact auth for `jdump`/`write_csv` in guarded mode; reconciliation script added. 4F.14 env/key/ledger redirection unresolved. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-2026-12-20/experiments/governed_rsi_42/stage_10/STAGE_10_REPORT.md) · [`e7f688f`](https://github.com/cainstudio/cain-42-rsi-x/commit/e7f688fef83ce9ceaef71f1ddf634655e16d0221) |
| 10.2 | Fresh governed run + reconciliation finding | **PARTIAL** | Fresh run: prereg+G0+G1+G2 committed; G3 blocked. 33 artifacts, 4 coarse consumptions → 32 unaccounted by per-file reconciliation (accounting granularity gap). | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-2-2026-12-20/experiments/governed_rsi_42/stage_10_2/STAGE_10_2_REPORT.md) · [`d68ecbd`](https://github.com/cainstudio/cain-42-rsi-x/commit/d68ecbd3f734a6804f143838de5eb703e5e95bb5) |
| 10.3 | Per-artifact manifest + commit marking | **PARTIAL** | Manifest records/marks G0=6,G1=13,G2=13 COMMITTED; G3 blocked. Budget enforcement held. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-3-2026-12-20/experiments/governed_rsi_42/stage_10_3/STAGE_10_3_REPORT.md) · [`d178606`](https://github.com/cainstudio/cain-42-rsi-x/commit/d178606a5ec59a1fc6ae4f2f33bc8efa5156dc84) |
| 10.4 | Manifest-aware reconciliation | **PARTIAL** | Reconciler upgraded for manifest-aware comparison. | [commit](https://github.com/cainstudio/cain-42-rsi-x/commit/d61028036ef5e9695713a2050316e9926569c82a) |
| 10.5 | Fresh-run execution evidence | **PARTIAL** | Real `run_all()` temp run: prereg+G0+G1+G2 committed, G3 blocked fail-closed. 33 artifacts, 32 manifest entries, 1 unaccounted (prereg path/accounting mismatch). | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-5-2026-12-20/experiments/governed_rsi_42/stage_10_5/STAGE_10_5_REPORT.md) · [`33f2313`](https://github.com/cainstudio/cain-42-rsi-x/commit/33f2313e49676db1af04a41fb56f1e70b6a721be) |
| 10.6 | Prereg manifest accounting fix | **PARTIAL** | Prereg manifest entry added; fresh run shows manifest includes prereg. | [commit](https://github.com/cainstudio/cain-42-rsi-x/commit/fd932e4337ebb56965c0c8459caa9209a250bf29) |
| 10.7 | Concurrency/budget ledger test | **PARTIAL** | 8-process grant contention: 1 success, 7 budget-exhausted (budget respected). | [commit](https://github.com/cainstudio/cain-42-rsi-x/commit/d9dc9aed1cc3b7b971b5b05265da5bac46735960) |
| 10.8 | Runner-entry guard harmony | **PARTIAL** | Entry guard harmonized with grant mode. | [commit](https://github.com/cainstudio/cain-42-rsi-x/commit/c79c081e83689e45badd8c4321b183fd6fa82fce) |
| 10.9 | Regressions re-run | **PARTIAL** | Ledger 6/6, promotion 10/10, hardened 7/7, grant 6/6, guarded lineage 4/4, guarded no-auth 1/1 PASS. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-9-2026-12-20/experiments/governed_rsi_42/stage_10_9/STAGE_10_9_REPORT.md) · [`e7f688f`](https://github.com/cainstudio/cain-42-rsi-x/commit/e7f688fef83ce9ceaef71f1ddf634655e16d0221) |
| 10.10 | Real SIGKILL crash observation | **PARTIAL** | Real `run_all()` SIGKILL after G0 commit: ledger/manifest unchanged, G0 hashes intact, no G1 at kill (timing coarse; G1 completed before kill in observed run). | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-10-2026-12-20/experiments/governed_rsi_42/stage_10_10/STAGE_10_10_REPORT.md) · [`b767850`](https://github.com/cainstudio/cain-42-rsi-x/commit/b76785018071b4f0c48585d733d6040b3dfbfdfc) |
| 10.11 | Precise crash boundary x3 | **PARTIAL** | 3/3 runs: post-G0/pre-G1 barrier, SIGKILL -9, no G1 present, G0 hashes intact, ledger/manifest unchanged. No fresh-process continuation proven. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-11-2026-12-21/experiments/governed_rsi_42/stage_10_11/STAGE_10_11_REPORT.md) · [`73f2edd`](https://github.com/cainstudio/cain-42-rsi-x/commit/73f2edd5ef2051205bfa8b4a5552c8808a69242c) |
| 10.12 | Crash+restart continuation attempt | **FAIL** | Did not pass. First run: `all_ok=false`; all 3 restarts rejected with `already_consumed_for_target` at `preregistration_write`. 10.12b/10.12c: deadlocked — child died before the FIFO barrier (SyntaxError in an uncommitted run_rsix.py edit), parent blocked indefinitely in `open(fifo)`. No success was ever published. Evidence preserved in Stage 10.13. | [failure archive](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-13-2026-12-21/experiments/governed_rsi_42/stage_10_13/evidence/stage10_12_failure_archive) |
| 10.13 | Recovery repair + fault-tolerant generational execution | **PASS (scoped)** | Both 10.12 root causes reproduced before/after and fixed. 3/3 real `run_all()` runs: SIGKILL at post-G0/pre-G1, fresh process recovers G0 without re-execution or budget recharge (8/8 ops), distinct Ed25519-signed G1 authorization, G1–G5 committed; standalone verifier PASS 11/11 per run, 18/18 tampers rejected per run. 28/28 negative tests fail closed without hanging. Scope: single host/same OS user (4F.14 open), no third-party replication; pre-existing 4f6 runner-block test still 6/8. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-13-2026-12-21/experiments/governed_rsi_42/stage_10_13/STAGE_10_13_REPORT.md) · [`6770e23`](https://github.com/cainstudio/cain-42-rsi-x/commit/6770e238afd96055a7235206547ada98114f2e0d) |
| 10 | Post-run per-artifact auth + reconciliation | **PARTIAL** | Per-artifact auth for `jdump`/`write_csv` in guarded mode; reconciliation script added. 4F.14 same-privilege env/key/ledger redirection unresolved; no full restart/concurrency suite. | [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage10-2026-12-20/experiments/governed_rsi_42/stage_10/STAGE_10_REPORT.md) · [`82852d3`](https://github.com/cainstudio/cain-42-rsi-x/commit/82852d30af37e289600c8755d99a6d379faeb9af) |

**Stage 9 remaining limitations (explicit):** post-run comparison/summary writes still unguarded; 4F.14 same-privilege env/key/ledger redirection risk remains; no self-expansion/restart/concurrency full suite; no scientific execution.

## Governance and security model

**Intended:** trusted authorization, operation-level binding, single-use auth, replay resistance, expiry/revocation, trusted ledger, fail-closed mutations, before/after state verification, evaluator/holdout protection, promotion/rollback protection, provenance, recovery safety, adversarial testing, reproducible evidence, independent verification.

**Implemented (bounded):** 8-runner entry guard (4F.6 line); guarded `run_generation()` staged commit + guarded `run_all()` prereg in guarded mode; grant ledger (6/6); hardened signed-record path (7/7); generation decision op (10/10).

**Limitations:** not every lifecycle operation protected; default unguarded compatibility mode remains; same-privilege env/key/ledger redirection risk remains (4F.14); no external key custody/OS isolation/independent approval; universal runtime enforcement NOT ESTABLISHED.

## RSI-X research evidence

Main existing result (synthetic/dev harness): G0 0.4584 → G5 0.5648 → G10 0.5723 (plateau). Second-order policy-yield delta +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 (**INCONCLUSIVE / NOT SUPPORTED**). Scores also change when a policy is only renamed: see the [correction](experiments/second_order_correction_2026-12-23/README.md). Random-search control 0.4441.

See [CURRENT_STATUS.md](CURRENT_STATUS.md), [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md), [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md), [LIMITATIONS.md](LIMITATIONS.md).

## Reproduce / verify

```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

Stage tests (see reports): `python3 experiments/campaign4f10/test_auth_ledger.py`, `python3 experiments/campaign4f12/test_generation_promotion.py`, `python3 experiments/campaign4f13/tests/test_hardened.py`, `python3 experiments/governed_rsi_42/stage_03/tests/test_guarded_lineage_write.py`, `python3 experiments/governed_rsi_42/stage_06/tests/test_grant_ledger.py`.

## Evidence links

- **Master evidence index (42-stage): [GOVERNED_RSI_42_EVIDENCE_INDEX.md](GOVERNED_RSI_42_EVIDENCE_INDEX.md)**
- Repo: https://github.com/cainstudio/cain-42-rsi-x
- Stage 1–2: `campaign-governed-rsi-stage1-2026-12-20`, `campaign-governed-rsi-stage2-2026-12-20`
- Stage 3–5: `campaign-governed-rsi-stage3-2026-12-20`
- Stage 6–9: `campaign-governed-rsi-stage6-2026-12-20`, `campaign-governed-rsi-stage7-2026-12-20`, `campaign-governed-rsi-stage8-2026-12-20`, `campaign-governed-rsi-stage9-2026-12-20`
- HEARTFORGE: https://github.com/cainstudio/cain-42-heartforge
- LSD: https://github.com/cainstudio/cain42-lsd-large-scale-discovery

## Claim boundaries

CAIN-42 demonstrates real research engineering and bounded prototype governance controls. It does **not** demonstrate AGI, full RSI, bounded RSI, second-order RSI, generational recursion, universal governance enforcement, or independent external replication. Hashes/verifiers establish artifact integrity, not scientific truth.

AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED. BOUNDED RSI: NOT ESTABLISHED. SECOND-ORDER RSI: NOT ESTABLISHED. GENERATIONAL RECURSION: NOT ESTABLISHED. UNIVERSAL GOVERNANCE ENFORCEMENT: NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

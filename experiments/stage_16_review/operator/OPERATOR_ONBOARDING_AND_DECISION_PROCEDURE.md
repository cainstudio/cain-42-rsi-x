# CAIN-42 Stage 15: independent operator onboarding and decision procedure (D1–D9)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Status words: **VERIFIED** (re-computed by the authoring system; not independent) · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED**.

**No operator has been identified. Every decision field in this document is empty, and the authors have not selected a default for any decision.** This procedure expands the rev5 docket (`experiments/stage_15_proposal/rev5_handoff/STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md`). Its numbers come from the rev4 outputs at commit `884c80c` (`experiments/stage_15_proposal/rev4/*_output.json`).

## Part 1: onboarding

**1.1 Who qualifies** (from `experiments/stage_15_proposal/rev4/STAGE15_OPERATOR_REQUIREMENTS.md`):
- A human with no authorship of, implementation of, or financial interest in CAIN-42.
- Not the external reviewer: the roles stay separate, so that decisions are taken *in light of* the criticism, not by the critic.
- Able to keep an Ed25519 private key that no development system can reach.

**1.2 Steps** (each one recorded in the decision log at the end):

| Step | Action | Evidence produced |
|---|---|---|
| O1 | Publish a conflict-of-interest statement (same fields as `../reviewer_recruitment/REVIEWER_DISCLOSURE_FORM.md` §2–§3) | signed statement |
| O2 | Generate an Ed25519 key on a machine the development system cannot access. Publish the public key and a signed statement of fingerprint | public key, fingerprint |
| O3 | Read the handoff, the external review and the authors' response | dated acknowledgement |
| O4 | Make D1–D7, each with written rationale, **before preregistration and before any Stage 15 donor state, pilot result or outcome exists** | signed decision records |
| O5 | Decide D8 (pilot) and later D9 (confirmatory) only when their conditions are met | signed authorization or refusal |

**1.3 Signing format.** Each decision is canonical JSON:
`{"decision":"D#","choice":...,"rationale":...,"operator_pubkey":...,"date":...,"handoff_commit":"e96baed1957b8867a09781d3c510ecd1bcb1f74b","review_ref":...}`
It is signed with the operator's key and committed by the operator, or on the operator's instruction, with the signature verifiable by anyone.

**1.4 A decision is invalid if** (this applies to all of D1–D9):
- it is taken or signed by anyone other than the published operator key;
- it is made after the decider has seen any Stage 15 donor state, pilot outcome, calibration outcome or experimental outcome that the decision could be tuned to (pilot *variance* used for an upward-only sample-size recomputation, as in D7, is allowed);
- it is made before the external review exists, unless the operator records why waiting is not needed;
- it is changed after preregistration without a published, dated amendment that gives reasons and keeps the original;
- it is prefilled, suggested as a default, or "confirmed" by the development system.

## Part 2: the decisions

Each decision gives:
- the exact question;
- every alternative recorded so far (the operator may add others);
- scientific and statistical consequences;
- compute consequences;
- what evidence is missing;
- what would make it invalid or premature;
- empty fields for the operator.

"Not computed" means nobody has calculated the figure yet.

### D1 (X4): what does SUPPORTED mean?

**Question.** For each confirmatory hypothesis, which rule turns a test result into the verdict SUPPORTED?

| Alternative | Scientific meaning | Statistical (VERIFIED, P(SUPPORTED) when the true effect equals the SESOI) | Compute |
|---|---|---|---|
| A: significant, direction prespecified | "a positive effect exists" | H2a 0.805; R5 0.839; at half SESOI up to 0.760 (H3) | none |
| B: significant and estimate ≥ SESOI (rev3 text) | "positive, and the estimate reached meaningful size" | H2a 0.503; R5 0.253 | none; cannot reach 0.8 at SESOI at any n |
| C-strict: CI lower bound ≥ SESOI | "shown to be at least meaningful size" | H2a 0.005; R5 0.000 | very large n increase, not computed |
| C-lenient: CI > 0 and SESOI not excluded | "positive; meaningful size not ruled out" | H2a 0.805; R5 0.839; at half SESOI 0.236 (H3) | none |

- **Missing evidence:** the reviewer's answer to Q4; which public wording goes with each rule.
- **Invalid or premature if:** made after any outcome; made without the review; the wording claims more than the rule establishes (for example, "meaningful effect" under rule A).

```
Decision:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D2 (X11): which convention defines the donor threshold τ, and should Part III have a testability gate?

**Question.** Which detection convention defines τ, and is "Part III testable" gated on donors exceeding it?

| Alternative | Scientific | Statistical (VERIFIED) | Compute |
|---|---|---|---|
| Keep τ = 0.147 (even shape, α 0.05, power 0.8, N 192) | a recipient's own decisions are distinguishable from naive over its lifetime | median D in Stage 13 states 0.283; under halved learning the gate passes | none |
| Stratified by mode (≈ 0.202) | requires change detectable within modes | under halved learning the gate fails | none |
| Power 0.5 convention (≈ 0.112) | weaker guarantee that a null is informative | gate passes more easily | none |
| No gate; report D descriptively | — | a null transplant result may just mean "nothing learned" | none |

- **Missing evidence:** reviewer Q3; the interaction with D3.
- **Invalid or premature if:** made after any Stage 15 donor process state has been measured; made separately from D3 without addressing their interaction.

```
Decision:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D3 (X12): how are multi-step mutations credited in the process state?

| Alternative | Scientific | Statistical | Compute |
|---|---|---|---|
| Zero credit (rev3 default) | clean attribution; bias toward "nothing learned" | loses up to half of post-retain credit events; lowers D | none |
| Fractional 1/k | credits hitch-hiking operators | event count unchanged | none |
| Verified causal credit (leave-one-out) | strongest causal reading | event count unchanged | extra evaluations, not computed; changes equal-compute accounting; new code (X7) |

- **Missing evidence:** reviewer Q3 and Q10; a cost estimate for causal credit.
- **Invalid or premature if:** made after donor states exist; causal credit chosen without its compute being authorized.

```
Decision:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D4 (X13): which signature decides that two library primitives are functionally the same?

| Alternative | Statistical (VERIFIED on 762 Stage 13 primitives) | Scientific | Compute |
|---|---|---|---|
| 12-position rule (≤ 1 of 12 differs) | 32.9% false matches; 20.4% of duplicates separated | the U control may contain V near-duplicates, weakening H4a | none |
| 32-probe rank signature, Spearman ≥ 0.95 | 18.1%; 3.1% | better, still imperfect; the cut is arbitrary | negligible |
| Another functional test (reviewer's proposal) | unknown | — | depends |

- **Missing evidence:** reviewer Q9.
- **Invalid or premature if:** chosen after any Part II library has been built.

```
Decision:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D5 (X14): what programme-wide error control applies?

| Alternative | Statistical (VERIFIED) | Scientific | Compute |
|---|---|---|---|
| Per-family control, programme bound printed next to every claim | least-favourable bound 0.067; global null 0.041 | honest, weaker guarantee | none |
| Split α within parts | ≤ 0.05 programme-wide | stronger guarantee | larger n, not computed |
| Fixed gatekeeping order within each part | ≤ α_fam per part | later claims tested only if earlier ones pass | none at fixed n |

- **Missing evidence:** reviewer Q6; recomputed sample sizes if α is split.
- **Invalid or premature if:** made after outcomes; the gatekeeping order chosen with knowledge of pilot results.

```
Decision:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D6 (X15): how are missing lineages handled?

| Alternative | Statistical (VERIFIED where stated) | Scientific | Compute |
|---|---|---|---|
| Worst-case imputation and complete-case, both required (rev3) | H2a power 0.80 / 0.65 / 0.47 / 0.20 at 0 / 1.25 / 2.5 / 5% missing | very conservative; attrition decides verdicts | none |
| Prespecified tipping-point analysis | not computed | reports how much missingness would change the verdict | none |
| Complete-case primary, worst-case as sensitivity | 0.80 / 0.78 / 0.77 / 0.75 | assumes missing at random | none |

- **Missing evidence:** reviewer Q7; the δ range for a tipping-point analysis; evidence about why runs go missing (crash causes in Stages 10–13).
- **Invalid or premature if:** made after any pilot attrition is observed. It must also be decided before D8, because it governs the pilot's integrity criteria.

```
Decision:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D7 (X16): sample sizes for underpowered hypotheses

| Alternative | Statistical (VERIFIED) | Scientific | Compute |
|---|---|---|---|
| Part I n 82 → 107 | H2b power 0.8 at the proxy SD | keeps R4 | +3.96 M runs |
| Demote H2b and H5 to secondary | removes two underpowered confirmatory tests | R4 and R2T not claimable | none |
| Part I n 82 → 126 | H2a 0.8 at SD × 1.25 | robust Part I | +6.96 M runs |
| Wait for the pilot SD; recompute n upward only | — | — | pilot 10.31 M |

H5 at 0.8 joint power: n not computed.

- **Missing evidence:** reviewer Q8 and Q14; a budget ceiling (X10).
- **Invalid or premature if:** n is reduced after the pilot; the budget is not authorized.

```
Decision:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D8: may the pilot be run?

**Question.** Are all pilot conditions met, and is the pilot (`experiments/stage_15_proposal/rev4/STAGE15_PILOT_PROTOCOL.md`, 10.31 M oracle runs, development domains only) authorized?

| Condition | State now |
|---|---|
| Operator onboarded, O1–O2 (X2) | not met |
| External review received and answered (X3) | not met |
| X7 components implemented and passing contract tests | not met (0 of 12) |
| Pilot analysis code validated on synthetic fixtures | not met |
| D6 and D7 decided | not met |
| Pilot budget authorized (X10) | not met |

- **Alternatives:** authorize; refuse; authorize a reduced pilot (say which); defer.
- **Scientific and statistical consequences:** a pilot gives variance estimates (X5) and gate calibration (X6); its outcomes may not be used to change any decision except an upward-only sample-size recomputation.
- **Compute:** 10.31 M oracle runs (about 3.4 × Stage 13), development domains only.
- **Missing evidence:** everything in the conditions table above.
- **Invalid or premature if:** any condition is unmet; the pilot touches sealed domains.

```
Decision (authorize / refuse / reduced: ... / defer):
Conditions verified by (name, how):
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

### D9: may the confirmatory experiment be run?

| Condition | State now |
|---|---|
| Sealed domains from an independent author, committed, leak scan clean (X1) | not met |
| D1–D7 decided and written into a frozen preregistration | not met |
| Gate calibration passed (X6); pilot complete with n recomputed upward only (X5) | not met |
| All X7 components validated; A/A identity; yoked-replay reproduction | not met |
| Budget tier authorized (X10) | not met |
| Preregistration hash and Ed25519 grant from the operator key | not met |

- **Alternatives:** authorize the full programme; authorize Part I only; authorize another reduced design; refuse.
- **Compute:** Part I 21.45 M runs; full 56.80 M; plus any D7 increase.
- **Note:** R6 and any second-order claim are excluded whatever is decided (X8 NOT TESTABLE).
- **Invalid or premature if:** any condition is unmet, or the preregistration changed after the grant.

```
Decision:
Conditions verified by:
Rationale:
Operator identity (published key fingerprint):
Date:
Signature:
```

## Decision log

| Decision | Choice | Operator (key fingerprint) | Date | Signature verifies? |
|---|---|---|---|---|
| D1–D9 | — | — (no operator identified) | — | — |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

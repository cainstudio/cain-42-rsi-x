# CAIN-42 Stage 15: independent operator decision docket

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (as defined in `STAGE15_EXTERNAL_REVIEW_HANDOFF.md` §9).

**Status: no independent operator has been identified (X2 OPEN). Every decision field below is empty.** The authoring system has not chosen any option on the operator's behalf. Where the rev4 documents say "PROPOSED", that is the authors' suggestion, nothing more. No person, signature or approval may be filled in by the development side.

**Who may decide.** A human who is separate from the proposal author and the implementation system and meets `rev4/STAGE15_OPERATOR_REQUIREMENTS.md` §1. Decisions should be made after reading the external reviewer's report (X3), and **before** preregistration and before any Stage 15 donor state or outcome exists. A decision taken after seeing outcomes is invalid.

**Signing.** Each decision is recorded as canonical JSON and signed with the operator's Ed25519 key (format: `rev4/STAGE15_OPERATOR_REQUIREMENTS.md` §4). Numbers marked VERIFIED come from rev4 outputs; "not computed" means nobody has calculated it yet.

---

## D1. X4: meaning of SUPPORTED

| | A: significance, direction prespecified | B: significance and estimate ≥ SESOI (rev3) | C-strict: CI lower bound ≥ SESOI | C-lenient: CI > 0 and SESOI not excluded |
|---|---|---|---|---|
| Statistical (VERIFIED) | P(SUPPORTED) at SESOI: H2a 0.805, R5 0.839; at half SESOI up to 0.760 (H3) | 0.503 and 0.253; at half SESOI ≤ 0.037 | 0.005 and 0.000 | 0.805 and 0.839; at half SESOI 0.236 (H3) |
| Scientific | SUPPORTED means "positive effect exists" | "positive, estimate reached SESOI" | "shown to be ≥ SESOI" | "positive, meaningful size not excluded" |
| Compute | none | none at fixed n; reaching 0.8 at SESOI is not possible at any n | very large n increase (not computed) | none |
| Risks | trivial effects SUPPORTED | real effects at SESOI missed half (single) or three-quarters (conjunctions) of the time | almost nothing SUPPORTED | wording must not imply size |
| Required evidence | reviewer's view on Q4 | same | same | same |

Source: `rev4/STAGE15_DECISION_RULE_COMPARISON.md`.

```
Operator decision (A / B / C-strict / C-lenient / other):
Rationale:
Signature, date:
```

## D2. X11: donor-threshold convention

| | Keep 0.147 (even shape, α 0.05, power 0.8, N 192) | Stratified by mode (≈ 0.202) | Lower power convention (power 0.5: ≈ 0.112) | Drop the testability gate; report D descriptively |
|---|---|---|---|---|
| Statistical (VERIFIED) | median D in Stage 13 states 0.283 ≫ τ; halved-learning states pass (p ≈ 1.00) | halved-learning states fail (p ≈ 0.00) | gate passes more easily | no gate |
| Scientific | below τ a recipient's own decisions are not reliably distinguishable from naive over its lifetime | stricter: requires detectable change within modes | weaker guarantee that a null is informative | a null transplant result could mean "nothing learned" |
| Compute | none | none | none | none |
| Risks | convention-dependent | Part III NOT TESTABLE if donors learn less | uninformative nulls | misinterpreted nulls |
| Required evidence | reviewer's view on Q3; decided before any Stage 15 donor state is measured | same | same | same |

Source: `rev4/STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md` §1.

```
Operator decision:
Rationale:
Signature, date:
```

## D3. X12: multi-step mutation credit

| | Zero credit (rev3 default; authors' PROPOSED) | Fractional 1/k credit | Verified causal credit (leave-one-out) |
|---|---|---|---|
| Statistical | fewer credit events (up to half after a retain); lowers D; interacts with D2 | unchanged event count | unchanged event count |
| Scientific | clean single-operator attribution; bias toward null | credits hitch-hiker operators; weak causal reading | strongest causal reading |
| Compute | none | none | extra screen evaluations per credited multi-step candidate (not computed); changes equal-compute accounting |
| Risks | "nothing learned" rather than "nothing transfers" | inflated D without useful θ | new, unvalidated code (X7) |
| Required evidence | reviewer's view on Q3 / Q10 | same | implementation and validation |

Source: same document §2.

```
Operator decision:
Rationale:
Signature, date:
```

## D4. X13: library signature

| | Keep 12-position rule (≤ 1 of 12 differs) | 32-probe rank signature, Spearman ≥ 0.95 (authors' PROPOSED) | Another functional test chosen by the reviewer |
|---|---|---|---|
| Statistical (VERIFIED, 762 Stage 13 primitives) | 32.9% of matches functionally different; 20.4% of duplicates separated | 18.1%; 3.1% | unknown |
| Scientific | U may contain V near-duplicates, weakening H4a | better separation; threshold arbitrary | — |
| Compute | none | negligible (probe evaluation only) | depends |
| Risks | H4a confounded | still imperfect | — |
| Required evidence | reviewer's view on Q9 | same | same |

```
Operator decision:
Rationale:
Signature, date:
```

## D5. X14: programme-wide error control

| | Declare per-family control; print programme bound next to claims | Split α within each part | Fixed gatekeeping order within each part (e.g. H1 → R4 → H3) |
|---|---|---|---|
| Statistical (VERIFIED) | least-favourable directional bound 0.067; global null 0.041 | programme-wide ≤ 0.05 | per part ≤ α_fam if the order is fixed |
| Scientific | honest but weaker guarantee | stronger guarantee | later hypotheses tested only if earlier ones pass |
| Compute | none | lower per-test α ⇒ larger n (not computed) | none at fixed n |
| Risks | readers may misread per-claim α | underpowered tests | a failure early in the order blocks later claims |
| Required evidence | reviewer's view on Q6 | recomputed sample sizes | agreed order |

```
Operator decision:
Rationale:
Signature, date:
```

## D6. X15: missing-data rule

| | Keep worst-case imputation and complete-case, both required | Prespecified tipping-point (δ-adjusted) analysis | Complete-case primary, worst-case as sensitivity only |
|---|---|---|---|
| Statistical (VERIFIED for the current rule) | H2a power 0.80 / 0.65 / 0.47 / 0.20 at 0 / 1.25 / 2.5 / 5% missing | not computed | close to complete-case: 0.80 / 0.78 / 0.77 / 0.75 |
| Scientific | very conservative; attrition decides verdicts | reports how bad missing data must be to change the verdict | assumes missing at random |
| Compute | none | none | none |
| Risks | true effects lost | δ range must be fixed in advance | bias if missingness is informative |
| Required evidence | reviewer's view on Q7 | δ range and justification | evidence missingness is unrelated to outcome |

```
Operator decision:
Rationale:
Signature, date:
```

## D7. X16: sample sizes and power

| | Raise H2b: Part I n 82 → 107 | Demote H2b and H5 to secondary (R4 and R2T then not claimable) | Raise Part I to 126 (power 0.8 at SD × 1.25 for H2a) | Wait for the pilot SD, then recompute (upward only) |
|---|---|---|---|---|
| Statistical (VERIFIED) | H2b 0.8 at SD × 1.0 | removes two underpowered confirmatory tests | covers the 1.25 × variance scenario for H2a | depends on pilot |
| Scientific | keeps R4 | narrower claims | robust Part I | — |
| Compute | +3.96 M runs (8 cells × 25 × 12 × 1,648) | none | +6.96 M runs | pilot 10.31 M |
| Risks | budget | fewer questions answered | budget | pilot cannot run until X7 code exists |
| Required evidence | budget authorization (X10) | reviewer's view on Q8, Q14 | budget authorization | pilot results |

H5 joint power at n 88 is 0.569; the n needed for H5 at 0.8 joint power was **not computed** in rev4.

```
Operator decision:
Rationale:
Signature, date:
```

## D8. Pilot authorization conditions

The pilot (`rev4/STAGE15_PILOT_PROTOCOL.md`, 10.31 M runs, development domains only) may be considered only when **all** of these hold:

| Condition | Current state |
|---|---|
| Independent operator identified and signed in (X2) | not met |
| External review completed and answered (X3) | not met |
| X7 components implemented and passing their contract tests | not met (0 of 12) |
| Pilot analysis code validated on synthetic fixtures | not met |
| D1–D7 decided where they affect the pilot (D6, D7 at least) | not met |
| Budget authorized separately from any confirmatory budget | not met |

```
Pilot authorized (yes / no):
Conditions verified by:
Rationale:
Signature, date:
```

## D9. Confirmatory experiment authorization conditions

| Condition | Current state |
|---|---|
| Sealed domains generated by an independent author, committed, leak scan clean (X1) | not met |
| Operator (X2) and external review (X3) | not met |
| D1–D7 decided and written into a frozen prereg | not met |
| Gate calibration passed under the protocol (X6) | not met (not run) |
| Pilot complete; n recomputed upward only (X5) | not met |
| All X7 components implemented and validated; A/A identity; yoked-replay reproduction | not met |
| Budget tier authorized (X10) | not met |
| Prereg hash and Ed25519 grant issued by the operator's key | not met |

R6 / second-order claims are excluded regardless (X8 NOT TESTABLE).

```
Confirmatory experiment authorized (yes / no):
Conditions verified by:
Rationale:
Signature, date:
```

## Decision log

| Decision | Choice | Operator | Date | Signature |
|---|---|---|---|---|
| D1–D9 | — | — (none identified) | — | — |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

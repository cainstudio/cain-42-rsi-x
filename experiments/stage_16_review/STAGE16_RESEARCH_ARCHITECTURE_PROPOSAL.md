# CAIN-42: research architecture for the next stage (proposal for review)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Status words: **VERIFIED** (re-computed by the authoring system; not independent) · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED**.

**Everything in this document is PROPOSED.**
- No mechanism described here is implemented.
- No threshold here replaces a Stage 15 value. Stage 15 has no frozen thresholds; its SESOIs (0.01 truth gain, 0.3 retains) and α are used here as stated in rev3, pending operator decisions D1 and D5.
- This proposal is meant to be revised, or discarded, after external review. It does not run before Stage 15's blockers are resolved, and it does not replace Stage 15.

## 1. Central objective

Determine whether CAIN can produce **reliable, transferable, independently measurable improvements to its own improvement process**.

It does **not** count as success to:
- produce more candidates;
- raise a benchmark score;
- pass CAIN's own gates.

Each claim below must be capable of coming out **negative**, and the design says in advance what a negative looks like. The prior expectation, from Stages 12–14, is that levels 3–5 will be negative or untestable at affordable scale.

## 2. Five levels of claim, kept distinct

| Level | Claim | What it is *not* |
|---|---|---|
| L1 First-order improvement | Programs get better at tasks | evidence that the *process* improved |
| L2 Improved search | The search finds useful candidates more efficiently per unit compute | evidence that the system improved *itself*: L2 may come from human-designed changes |
| L3 Functional inheritance | Something acquired (library, process state) survives transfer to a fresh lineage and is causally useful there | improvement of improvement: it may be one-off |
| L4 Recursive improvement | An acquired improvement to the improvement process produces *further* measurable improvement in the recipient's own later acquisitions | second order: it may be a fixed boost |
| L5 Second-order improvement | The recursive process itself gets better: improvements to improving are themselves improved across generations, under controlled comparison | — |

A claim at one level never counts as evidence at a higher one.

## 3. Common rules (apply to every level)

- **Units.** The unit of analysis is the independent lineage (or donor–recipient pair), never a generation or a candidate. Generations within a lineage are clustered.
- **Compute.** Every arm gets equal oracle runs per generation. All compute is counted, including screening, refinement, credit verification and calibration, and reported per claim. A gain that disappears when costs are counted fairly is not a gain.
- **Truth.** Outcomes are scored on label-blind truth suites with common random numbers, never on the gate's own confirm suite.
- **Leakage.** Sealed domains are under independent custody (`experiments/stage_15_proposal/rev4/STAGE15_SEALED_DOMAIN_CUSTODY.md`). Development code never sees sealed contents. No task-solution carryover. Leak scans run before unsealing.
- **Gate calibration first.** Retain-based endpoints are interpretable only after the gate passes clustered-null calibration (X6).
- **Thresholds.** The SESOI and α come from the operator's D1 and D5. Each test's verdict rule is fixed before data exist. "Not established" is reported as plainly as "supported".
- **Failure criteria.** Each claim has an equivalence (TOST) bound. A result inside it is reported as **evidence of absence at this scale**, not as "inconclusive".
- **Independent verification.** Every positive claim at L3 or above needs:
  1. a rerun of the analysis code by someone outside the project, from the published raw ledgers;
  2. a reproduction run by a different operator with new seeds before any public statement uses it (as Stage 15 part R proposes).

## 4. Claim-by-claim design

### L1: first-order improvement
- **Comparison:** final incumbent vs generation-0 program, paired.
- **Unit:** lineage.
- **Controls:** a "random retain" arm (the gate replaced by a coin with the same retain rate) shows whether selection matters.
- **Leakage:** independent truth suite, never used by the search.
- **Threshold:** paired truth gain > SESOI 0.01 under D1.
- **Compute:** search plus scoring; the truth suite is counted.
- **Failure:** TOST within ±0.01 means the system does not improve programs at this scale.
- **Independent verification:** recompute from ledgers.

### L2: improved search
- **Comparison:** truth-confirmed retains per million oracle runs, and time-to-first-useful-candidate, intervention arm vs baseline (Stage 15 Part I factorial).
- **Unit:** lineage.
- **Controls:** A/A seed twins in every cell (X9); equal compute.
- **Leakage:** as L1.
- **Threshold:** retains SESOI 0.3 per lineage, rate scaled to compute.
- **Compute:** per-arm totals reported; interventions that add compute are charged for it.
- **Failure:** TOST on retains per M runs.
- **Independent verification:** external recompute of retains per M runs from the ledgers, including the compute accounting.
- **Note:** L2 from *human-designed* interventions (A/B/C) is reported as human engineering, not self-improvement (rung RS).

### L3: functional inheritance
- **Comparison:** recipient lineages seeded with a donor's acquired artifact (library V or process state θ) vs matched controls.
- **Unit:** recipient lineage, with donor as a random effect.
- **Controls:**
  - same-lineage unvalidated artifact (U), which tests exposure;
  - scrambled (S, or deranged θ), which tests structure;
  - empty or naive, which tests anything at all;
  - yoked θ (same number and size of updates, credit decoupled), which tests learning vs running;
  - **knockout** of the artifact mid-run in the recipient, which tests whether it is causally used (performance must drop relative to an intact twin).
- **Leakage:** recipients evaluated on sealed domains the donor never saw. The signature rule for U-vs-V overlap (X13) must be functional, with published error rates.
- **Threshold:** joint (intersection-union) superiority over all controls at the SESOI.
- **Compute:** donor compute counted separately and reported; recipients equal.
- **Failure:** TOST of V vs U and V vs S. **Equivalence to U means exposure, not validated learning, explains any benefit.**
- **Independent verification:** external rerun plus reproduction with new donors.

### L4: recursive improvement
- **Comparison:** does the inherited process state change the recipient's *own subsequent learning*? Measured as the recipient's acquisition rate in later generations (IR_post, as defined in rev3: truth-confirmed retains after the recipient's first retain) vs controls. This is not just the recipient's early performance.
- **Unit:** recipient lineage.
- **Controls:**
  - T-naive, T-scrambled, T-yoked, as at L3;
  - a "frozen θ" recipient that inherits θ but cannot update it. This separates a fixed boost from the recipient learning better: L4 needs learned-θ-with-updating > frozen-θ.
- **Leakage:** recipients run only on sealed set B, which donors never saw; θ carries operator and feature statistics, never tasks or solutions (checked by a schema test and a leak scan of θ before transfer).
- **Dose:** an α-blend dose–response (θ_α) gives a gradient test; a non-monotone or flat dose curve counts against L4.
- **Threshold:** joint superiority on IR_post at SESOI, plus a monotone dose trend.
- **Compute:** equal across recipients; donor cost reported.
- **Failure:**
  - TOST on IR_post learned vs frozen. Equivalence means any benefit is a fixed boost, not recursion.
  - If D-statistics show donors barely changed (the τ question, X11, D2), the result is reported as **NOT TESTABLE**, not as negative.
- **Independent verification:** as L3, plus external audit of the credit rule (X12).

### L5: second-order improvement
- **Comparison:** a hop-2 recipient (seeded from a hop-1 recipient that itself learned) vs a hop-1 recipient, on the *improvement in improvement rate*. Equivalently, the interaction between hops in a hierarchical model.
- **Unit:** chain (donor → hop-1 → hop-2), with chains independent.
- **Controls:**
  - hop-2 seeded from a hop-1 recipient with frozen θ;
  - hop-2 seeded from a yoked hop-1;
  - hop-2 seeded from the original donor directly (skipping hop 1).
- **Threshold:** interaction ≥ SESOI with ≥ 0.8 power.
- **Status: NOT TESTABLE at current budget (X8).** Stage 15's H8 had power 0.321 at 131 donors, and about 361 donors (≈ +96 M runs) are needed even before any doubt about construct validity.
- **Decision rule for spending:** **no compute is to be spent on L5** unless all of the following hold:
  1. L4 is SUPPORTED and reproduced;
  2. the external reviewer judges the two-hop construct valid (Q11);
  3. the operator authorizes a budget sized for ≥ 0.8 power.
  Absent all three, L5 stays NOT TESTABLE and no public statement may imply otherwise.

## 5. Staging (each step needs separate authorization)

| Step | Purpose | Precondition | Can it fail informatively? |
|---|---|---|---|
| S0 | External review of Stage 15 and of this proposal | reviewer recruited | yes: may reject the design |
| S1 | Gate calibration plus variance pilot | D6, D7, D8; X7 code | yes: the gate may fail calibration and stop retain endpoints |
| S2 | L1 + L2 (Stage 15 Part I, possibly reduced) | preregistration (G2 met) | yes: TOST |
| S3 | L3 (Part II), sealed domains | X1 | yes: V ≡ U means exposure only |
| S4 | L4 (Part III + frozen-θ arm) | X1, D2, D3, adequate donor change | yes: learned ≡ frozen means no recursion |
| S5 | L5 | the three conditions in §4 L5 | currently NOT TESTABLE |

A negative result at any step is published and does not trigger a redesign aimed at reversing it. A redesign needs the reviewer's and operator's agreement and a new preregistration that keeps the negative result on record.

## 6. Open questions for the reviewer
1. Is the frozen-θ control sufficient to separate a fixed boost from recursion?
2. Is IR_post a valid measure of "improvement of the improvement process"?
3. Should L5 be dropped from the research programme entirely until L4 has been established?
4. Are there cheaper, more direct tests of L4 than transplantation?

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

# Stage 15 rev4: controlled pilot protocol

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

**Status.** The pilot is **PROPOSED** and **NOT AUTHORIZED**. It is **not ready** for separate authorization: it runs code that does not exist yet (X7), and its outputs must go to an independent operator who has not been identified (X2). **No pilot execution without explicit authorization.**

## 1. Purpose and separation from the confirmatory study

The pilot tests infrastructure, measurement reliability, variance assumptions, gate calibration and recovery. It is **not** an early look at the hypotheses.
- It runs only on **development domains** (the five registry domains already seen, or a public practice domain). It never touches sealed domains: no custodian authorization is issued for it.
- Its seeds and salts come from a namespace (`stage15|pilot|…`) disjoint from every confirmatory namespace.
- None of its outcome data enter any confirmatory analysis.
- No treatment contrast is computed during or after the pilot. The analysis code for the pilot has no function that compares cells.

## 2. Size (PROPOSED)

| Component | Units | Oracle runs |
|---|---|---|
| Part I variance: 40 replicates × cells A0B0C0 and A1B1C1 × 12 generations | 80 lineages | 1.58 M |
| Part I A/A seed twins: 16 replicates × 2 cells × 12 | 32 lineages | 0.63 M |
| Part III variance stand-in: 40 naive recipients × 8 generations | 40 lineages | 0.53 M |
| Gate false-retain arm: 400 null generations × C off/on × (1,648 gate + 4,000 independent truth runs) | 800 generations | 4.52 M |
| Gate false-reject arm: 2 bands × 200 × (1,648 + 4,000) | 400 generations | 2.26 M |
| Kill/resume recovery: 20 × 2 × 12 | 40 lineages | 0.79 M |
| **Total** | | **10.31 M** (3.4 × Stage 13) |

Why 40 replicates: with 20, the upper-80% SD rule pushes n past the 1.25×-SD cap in 29% of cases even when the proxy SD is right; with 40, in 10% (`STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md` §6). The gate arms draw their lineage contexts from the 152 pilot lineages, so about 3 null generations per lineage, analysed with the design-effect-adjusted bound (`STAGE15_GATE_CALIBRATION_PROTOCOL.md`).

## 3. Success criteria

| Area | Criterion |
|---|---|
| Infrastructure | Every generation uses exactly 1,648 runs; opportunity counts (24, 6, 2) in every generation; ledger chain verifies end to end |
| A/A identity | Identical cells under identical seeds produce byte-identical ledgers |
| Generation-0 identity | Part III stand-in recipients from the same donor have byte-identical generation-0 truth scores |
| Recovery | SIGKILL at a random point, then resume: continuation byte-identical to an uninterrupted control, no double charging |
| Data integrity | 0 hash mismatches; quarantined rows < 1% per cell; no missing lineage |
| Measurement reliability | 50 incumbents re-scored on an independent truth salt: test-retest correlation of truth scores reported, with a 95% CI |
| Variance | Pilot SDs (§4) and their upper 80% bounds reported to the operator |
| Gate calibration | Per `STAGE15_GATE_CALIBRATION_PROTOCOL.md` §4 |

## 4. Variance estimation (what may leave the pilot)

- **P2 gain and Q2 retain SDs:** from the A/A twin differences (same cell, different proposal seed) and from within-cell spread across replicates, pooled over the two cells **without** labelling which cell is which. Paired-difference SD = √2 × the pooled within-cell SD, with an upper one-sided 80% chi-square bound.
- **IR SD (Part III):** from the 40 naive recipients' within-cell spread.
- The operator receives these numbers only. The development team does not see cell-level summaries.

## 5. Stopping rules

| Event | Action |
|---|---|
| Integrity failure (hash, compute, identity) | Stop. Fix the code. Restart the pilot from scratch with new pilot seeds. Record the failure; never discard it |
| Recovery test fails | Stop; X7 stays open; no confirmatory run is possible |
| Cost exceeds 1.2 × the authorized pilot budget | Stop; report |
| Anyone computes or views a treatment contrast | Deviation; the pilot's variance estimates may still be used, but the event is published |

## 6. Permitted and prohibited changes

**Permitted (only these):**
- n for each part rises to the larger of the planned n and the n required at the pilot's upper-80% SD (never falls).
- If the required n exceeds the authorized budget, the operator drops a part or rejects the stage, based only on the variance estimates.
- If factor C fails calibration, the pre-written fallback (C off) applies.

**Prohibited:**
- changing SESOIs, endpoints, hypotheses, τ, the verdict rule, the multiplicity scheme or the missing-data rule because of anything seen in the pilot;
- computing effect estimates or treatment contrasts;
- any use of sealed domains;
- reusing pilot lineages as confirmatory lineages;
- running the pilot more than once without recording every run.

**Information allowed to influence the final sample size:** the variance estimates in §4 and the gate-calibration pass/fail. Nothing else.

## 7. Before the pilot can be authorized

1. X7 components implemented and passing their contract tests.
2. An independent operator identified (X2) to receive the variance estimates and calibration results.
3. The pilot's own analysis code validated on synthetic fixtures.
4. A human authorizes the pilot budget (10.31 M runs) separately from any confirmatory budget.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

# Stage 15 rev4: gate calibration protocol (blocker X6)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

**Status.** X6 stays **OPEN**: the gate's false-retain rate has not been demonstrated. This protocol is **PROPOSED**. Running it is **NOT AUTHORIZED**. Passing software tests does not show that the gate is reliable.

## 1. Why rev3's procedure is not enough

rev3 (`../rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md` §3) uses ≥ 400 "identical-program null generations" per factor-C setting, and accepts C if the one-sided 95% Clopper–Pearson upper bound on the null-retain rate is ≤ 0.05. Two problems:

1. **Identical-program nulls test only one null.** With common random numbers, an exact copy of the incumbent differs from it only through the gate's own sampling. They do not represent the realistic null: different programs whose true truth gain is ≤ 0.
2. **The bound assumes independent generations.** When null generations are nested in lineages, outcomes can correlate. Simulation (**VERIFIED**, `gate_calibration15_rev4_output.json`, 3,000 runs per cell) shows that the naive rule accepts a gate whose true rate is 0.05 up to **12.4%** of the time (40 lineages × 10 generations, intra-lineage correlation 0.15), against the 5% it promises. A design-effect-adjusted bound reduces this to at most **7.3%**. Only one null generation per independent lineage is valid in every simulated case.

## 2. Candidates

| Class | Construction | Ground truth |
|---|---|---|
| N1, known non-improving (copies) | Behaviour-identical rewrites of the incumbent (same `behavior_sig`, different AST) | Zero difference by construction |
| N2, independently generated nulls | Candidates from the normal proposal machinery whose truth gain, measured on a separate large truth suite (4,000 runs, independent salt, never shown to the gate), is ≤ 0 | Large independent truth suite |
| P, planted improvements | Candidates whose independent truth gain is in a band, ≥ 0.02 (truth-confirmed size) and ≥ 0.03 (the size the Stage 14 gate demonstrably certified) | Same suite |

N2 and P are drawn inside real lineage contexts (incumbent, library, weakness mode at a sampled generation) from **pilot lineages on development domains**, never sealed domains. That keeps the lineage and task dependence the gate meets in the study.

## 3. Design

- **False-retain arm:** at least 400 null generations (N2, with N1 reported separately), with factor C off and on, from at least 400 independent lineage contexts (one null generation per lineage). If lineages must be reused, at most 5 per lineage, with the design-effect-adjusted bound and the residual excess disclosed.
- **False-reject arm:** at least 200 planted-improvement generations per band. At a false-reject rate of 0.2 the 95% CI half-width is 0.058 (n 200) or 0.040 (n 400); at 0.5 it is 0.071 or 0.050.
- The gate sees exactly the evidence it sees in the study (same screen, refine, validate and reserve budgets). The independent truth suite never feeds back into the gate.

## 4. Analysis and acceptance limits (fixed before the main experiment)

| Quantity | Estimate | Acceptance limit (PROPOSED) |
|---|---|---|
| False-retain rate, N2, per C setting | Proportion; one-sided 95% upper bound (Clopper–Pearson if one per lineage, design-effect-adjusted otherwise); intra-lineage correlation reported | Upper bound ≤ 0.05 |
| False-retain rate, N1 | As above | Reported only |
| False-reject rate, band ≥ 0.02 and band ≥ 0.03 | Proportion with two-sided 95% CI | Reported; no acceptance limit at ≥ 0.02 (the Stage 14 gate demonstrably could not certify such gains); at ≥ 0.03, upper bound ≤ 0.5 |
| Retain decisions by generation index | Logistic trend | Reported |

False-retain and false-reject rates are reported separately, never combined into one accuracy figure.

**If C fails:** H3c is NOT TESTABLE, and factor C is removed from Parts II and III under a pre-written fallback (C off). This is decided before any confirmatory run.

## 5. What exists now

- Planning simulation and acceptance-rule check: `gate_calibration15_rev4.py` (VERIFIED output).
- Not built: the N2/P candidate generator, the independent truth-suite harness, the calibration runner (X7).
- Calibration runs: none (NOT AUTHORIZED).

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

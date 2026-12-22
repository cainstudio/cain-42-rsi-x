# Stage 15 rev3: the donor-change threshold τ

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**Implementation.** `donor_threshold15.py`. Its rule text was committed in **`11ea7d6`**, before D was computed for any learned process state. Afterwards, `stage13_D_feasibility.py` measured Stage 13 states for feasibility only; that output is in `stage13_D_feasibility_output.json`.

**Status.** This is an internal derivation, not external review.

## 1. Mathematical definition of the measured distribution

**The transplanted state.** A recipient receives θ = `search12.shrink_meta_for_inheritance(meta_donor)`. These are Beta(a, b) pseudo-count tables, shrunk toward 1 by 0.65 and capped at 18.

**The top-level proposal decision.** In `search12.propose` (meta_use on, library off), each of the 24 proposals in a generation chooses:
- an operator o from the 6 library-off operators {point, subtree, grow, hoist, cross, macro2}. With probability 0.7 the choice is a Thompson draw from `mode_op[m]`; otherwise it is a Thompson draw from `op`;
- a target t ∈ {S, F}, by a Thompson draw from `mode_target[m]`.

Here m is the current weakness mode.

**The Thompson choice distribution.** For a table with entries (a_k, b_k):

TS_k = P(X_k = max_j X_j), with X_j ~ Beta(max(0.5, a_j), max(0.5, b_j)) independent.

This is computed by numerical quadrature on a 4,000-point grid.

**The per-mode distribution over 12 cells:**

p_θ,m(o, t) = [0.7·TS(mode_op[m])_o + 0.3·TS(op)_o] · TS(mode_target[m])_t

**The donor change:**

D(θ) = (1/5) Σ_m TV(p_θ,m, u)

where u is uniform over the 12 cells (the naive state, all Beta(1, 1)) and TV(p, q) = ½ Σ |p − q|. D lies in [0, 11/12].

**What D deliberately does not measure.**
- The lower-level feature and binop tables, which act inside a mutation. They are reported separately and descriptively.
- Parent choice, which depends on the transient stagnation counter that inheritance resets.

Factors A and C have no learned parameters in rev3, so they contribute nothing to θ.

## 2. Measurement uncertainty

- **D is a deterministic function of the logged state.** It has no sampling error.
- **Numerical error.** Quadrature against 200,000 Monte Carlo draws differs by at most 0.0019 in any choice probability, which is consistent with the Monte Carlo standard error of about 0.001 (`donor_threshold15.py` self-check). The resulting error in D is below 0.002, far smaller than the gap between τ and any value it is compared with.
- **Sanity checks.** D(naive) = 0.000000. Stage 13 arms without meta learning give D = 0 in all 32 replicates.
- **The uncertainty that matters is between donors.** It is handled by a confidence bound on the share of donors with D ≥ τ (§5).

## 3. Independent calibration: the threshold from first principles

**Question.** How large must D be before a recipient's *own lifetime* of proposal decisions is reliably distinguishable from a naive recipient's?

If the state shifts the decision distribution by less than that, then a null transplant result says nothing: the recipient behaved, detectably, like a naive one.

**Procedure.**
- **Data.** A recipient's lifetime holds N = 8 generations × 24 proposals = 192 top-level decisions.
- **Test.** A Pearson χ² goodness-of-fit test against u (12 cells, df = 11, α = 0.05). The critical value is 19.688 by simulation; the tabulated value is 19.675.
- **Shape.** The least detectable departure of a given TV is one spread evenly: +2d/12 on 6 cells and −2d/12 on the other 6.
- **Threshold.** τ = the smallest d with detection power ≥ 0.80, where 0.80 is the power convention used throughout the proposal. It was found by bisection over 20,000-simulation power estimates.

**Detection power by d** (spread shape, N = 192):

| d | 0.050 | 0.075 | 0.100 | 0.125 | 0.150 | 0.175 | 0.200 |
|---|---|---|---|---|---|---|---|
| power | 0.11 | 0.22 | **0.40** | 0.62 | 0.82 | 0.94 | 0.99 |

**Result.** **τ = 0.147.** The script's "analytic check" printed 0.139, but it used a rounded noncentrality value (λ ≈ 14.8). The rev3 audit's exact asymptotic noncentral-χ² calculation gives **0.148**, which agrees with the simulation (`14` A1).

**Why this is not circular.**
- τ uses only the decision mechanism and the number of decisions.
- It uses no Stage 15 data, no donor states and no outcomes.
- The rule was committed (`11ea7d6`) before D was computed on any learned state.

## 4. Evaluation of the proposed 0.10, and sensitivity

**0.10 is rejected.** At D = 0.10 a recipient's lifetime decisions are distinguishable from naive only 40% of the time, so 0.10 is too lenient under the stated principle.

The **feasibility descriptive** below is Stage 13 data that had already been seen. It was computed *after* the rule was committed and was **not** used to choose τ.

**B13_NONE_ADAPT** (meta learning from naive over 8 generations, no inheritance; 32 replicates; transplanted state):

| | median D | min | max | share ≥ 0.05 | share ≥ 0.10 | share ≥ 0.147 | share ≥ 0.20 |
|---|---|---|---|---|---|---|---|
| Transplanted (shrunk) | 0.283 | 0.177 | 0.354 | 1.00 | 1.00 | 1.00 | 0.94 |
| Unshrunk | 0.342 | 0.216 | 0.422 | 1.00 | 1.00 | 1.00 | 1.00 |

**Interpretation.**
- If Stage 15 donors resemble Stage 13 meta-learning lineages, Part III will very likely be TESTABLE at any threshold in [0.05, 0.20].
- The proposal's main Part III risk is therefore **not** that states fail to change. It is that they change without helping. Stage 13's meta arms showed no advantage, so a valid NO EFFECT or INCONCLUSIVE result is plausible.
- **Caveat:** Stage 13 ran with the library on and without factors A, B and C, so Stage 15 donors may differ.

**Sensitivity reporting.** Testability is also reported at τ ∈ {0.05, 0.10, 0.20}. Only τ = 0.147 decides it.

## 5. Exact preregistered NOT TESTABLE rule

Evaluate after every donor has finished and **before any recipient outcome is unsealed**:

1. Compute D(θ_i) for every donor i = 1…131 with the frozen `donor_threshold15.D`.
2. Let k = #{i : D(θ_i) ≥ 0.147}, and let L = the lower bound of the two-sided 95% Clopper–Pearson interval for k/131.
3. **Part III is TESTABLE if and only if median_i D(θ_i) ≥ 0.147 and L ≥ 0.50.**
4. Otherwise, H6a–c, H7 and H8 are all **NOT TESTABLE**. They are never reported as NO EFFECT or as a null result. Recipient outcomes are still published, labelled descriptive.
5. If TESTABLE, **every donor stays in the primary analysis** (intention to treat). A D ≥ τ subgroup analysis is exploratory only.
6. The D values of all donors, k, L and the decision are published with the sealed-map hash, before unsealing.

## 6. Status of τ (rev3 audit)

- **Mathematically reproducible:** yes. Independently recomputed by two methods (0.148 asymptotic, 0.147 multinomial Monte Carlo). Lifetime detectability at d = 0.10 is confirmed at 0.39–0.40.
- **Empirically validated:** no. There is no evidence yet that D ≥ τ is necessary or sufficient for a transplant to change improvement rates.
- **Convention-dependent:** a mode-stratified test (df = 55) gives τ = 0.202. A 50%-detectability convention gives 0.112. Pooling across modes can also cancel shifts in opposite directions.
- **Decision:** τ = 0.147 is kept as **PROPOSED, not resolved**, pending external review (`12` Q8; blocker X11). It is not replaced.

**Frozen elements (once the protocol is frozen).** τ, N = 192, the 0.80 power convention, the spread shape and the 0.50 share are fixed by this document. None of them may be revised using pilot data, donor states or outcomes.

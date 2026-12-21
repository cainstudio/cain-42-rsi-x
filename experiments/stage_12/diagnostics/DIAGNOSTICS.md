# Stage 12 step 1: why Stage 11 lineages plateaued (EXPLORATORY, not preregistered)

All analyses read only the published Stage 11 lineage checkpoints. None touches the Stage 11 test salt.

- Script: `plateau_diag12.py`; raw output: `PLATEAU_DIAG12.json`.
- Dead-code test: `DEADCODE_INHERITANCE.txt`.
- These results were used to design the Stage 12 preregistration. They are not confirmatory evidence.

## D1: anatomy of 32 late generations (G4–G7 of all 8 S11 lineages)

Method:

- Each generation was re-run from its stored state. All 32 replays were byte-identical to the stored records.
- Every candidate was captured. 16 per generation were scored on a large fresh "truth" suite (300 tasks × 8 seeds), paired against the incumbent with a task-clustered 95% CI: the top 8 by dev score plus 8 chosen at random.

| Quantity | Value |
|---|---|
| Generations with **any** candidate truly better than the incumbent (CI > 0) | **8 / 32** |
| Mean of the best true effect available in a generation | **+0.012** |
| Median true effect of the dev-best candidate | 0.000 |
| Generations where the dev-best was truly better | 6 / 32 |
| ... and the gate rejected it anyway | **4 / 6** |
| Rank correlation, dev score vs true effect (Spearman) | 0.71 |
| Fraction of candidates with true effect > 0 | 0.24 |
| SD of a run-level paired difference | 0.293 |
| Effect the Stage 11 gate could detect with 80% power (180 validation runs, run-level) | **≈ 0.054** |

Reading. Competing explanations, and what the data say:

| Explanation | Verdict |
|---|---|
| Search exhaustion | **Largely yes.** Around the incumbent, real improvements are rare (8/32 generations) and small (about +0.01) |
| Underpowered decision | **Yes.** The gate can detect about +0.054; the improvements on offer are +0.01 to +0.03. It rejected 4 of the 6 truly better dev-best candidates |
| Poor selection | **No.** Dev score tracks the true effect well (rho 0.71) |
| Premature retention | **No.** All 8 Stage 11 retains held on the untouched test |
| Degenerate weakness discovery | **Yes** (D3) |
| Limited primitive composition | **Yes** (D2 / dead code) |

## D3: weakness discovery is nearly constant

Hypotheses across the 64 S11 generations:

| Weakness | Generations |
|---|---|
| MATH/coverage | 43 |
| REPAIR/coverage | 18 |
| CAUSAL/coverage | 3 |
| identification (any domain) | 0 |

The weakness detector is a fixed argmax supplied by the designer, and it mostly returns the same answer.

## D2 and dead code: did inherited primitives cause the one continued lineage (rep2)?

**No.**

- **rep2's inherited primitives are semantically dead.**
  - rep2's final program is `add(mul(ts, m), add(sqrt(m), ifpos(L2_0, t, L2_1)))`, with `L2_0 = max(0.0517, u)` and `L2_1 = mul(m, max(0.0517, u))`.
  - `L2_0` is always positive, so `ifpos` always returns `t`. Replacing the whole construct with `t` and removing the library gives **0.000000000000 maximum score difference across 720 runs** (5 domains × 48 fresh tasks × 3 seeds).
  - Replacing `L2_1` with any constant changes nothing. Replacing `L2_0` with 0.5 or 1 changes nothing; only 0 or −1, which flip the branch, change the output.
  - **These primitives do not count as functional inheritance.** The G4 improvement came from the newly added terms `mul(ts, m)`, `sqrt(m)` and `t`.
- **Re-running rep2 G4 under 12 independent seeds** (fresh dev and validation suites):
  - library available: 2/12 retained, and **neither retained candidate used the library**;
  - new library insertions blocked: 0/12.
  - The difference is not evidence of a library effect: the retained programs did not use it.
- **Across 8 inherited states × 12 seeds:** 9/96 retained with the library available, 4/96 with new insertions blocked.
  - This ablation is imperfect: parents can still carry library references.
  - Of the 9 retains with the library available, 6 used the library. Small, exploratory, inconclusive.
- **Of the 8 S11 final programs**, only rep4's `L1_0 = mul(sqrt(ts), m)` is a functional inherited primitive (changing it changes scores).

## Design consequences for Stage 12 (made before any Stage 12 experiment)

1. **Decision power.**
   - Racing allocation: a cheap screen of all candidates, refinement of the top 8, then a high-powered validation of the top 3. That is 996 runs a side instead of 180, under the same compute.
   - A task-clustered gate with Bonferroni correction over the 3 finalists.
2. **Behavioural duplicate filtering**, so that candidates identical to the incumbent cannot fill validation slots.
3. **Learned, inheritable improvement-process memory** (operator and edit-target credit). This is what the second-order test transplants into fresh lineages.
4. **Functional-inheritance accounting.**
   - An inherited primitive counts only if replacing it with constants changes scores.
   - The dead-code result above is why.

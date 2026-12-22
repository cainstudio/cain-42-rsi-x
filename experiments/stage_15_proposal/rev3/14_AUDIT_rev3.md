# Stage 15 rev3: independent-method audit and numerical validation

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**Who audited.** The same AI system that wrote rev3. The calculations use **different methods** from the originals, and `audit15_rev3.py` imports neither `donor_threshold15.py` nor `power15_rev3.py`. It is still **internal self-audit. It is not independent verification and not external review** (blocker X3).

**Files:**
- `audit15_rev3.py` and its output `audit15_rev3_output.json`;
- `test_numerics15.py` and its output `test_numerics15_output.json`;
- history in `../rev3_audit_history/`.

## A. Findings

| # | Item | Result |
|---|---|---|
| A1 | **τ = 0.147** | **Reproduced.** Exact asymptotic noncentral χ² (Poisson-mixture series) gives 0.1479; an independent multinomial Monte Carlo (`random.choices`, different seed) gives 0.147. The χ² critical value is 19.675, matching published tables. **Lifetime detectability at d = 0.10 is confirmed:** 0.400 asymptotic, 0.390 Monte Carlo. The original script's "analytic check" printed 0.139 because it used a rounded λ. That printed value is wrong; the document is corrected and the script, committed with the rule, is left unchanged |
| A1b | **Status of τ** | **Mathematically reproducible under its stated convention. Not empirically validated. Convention-dependent:** a mode-stratified test (df 55) gives 0.202; 50% detectability gives 0.112. It stays **PROPOSED**, not resolved (X11). It has not been replaced |
| A1c | **D(θ)** | Recomputed by Monte Carlo Thompson draws instead of quadrature on the 32 published Stage 13 B13_NONE_ADAPT states: median 0.284, min 0.175, max 0.355, against the recorded 0.283, 0.177 and 0.354 (agreement within 0.01). D is a deterministic function of the state, units are TV distance in [0, 11/12], and D(naive) = 0. No Beta parameter reached the cap of 18 after shrinkage |
| A1d | **Rule ordering** | `donor_threshold15.py` was first committed in 11ea7d6, before `stage13_D_feasibility*`. It is unchanged since; the verifier checks this from git history |
| A1e | **NOT TESTABLE reproducibility** | Deterministic given the donor states. With 131 donors, at least **78 (59.5%)** must have D ≥ τ for the Clopper–Pearson lower bound to reach 0.50 |
| A2 | **H2** | Exact noncentral t (integration over the χ² variate): power **0.802** at n = 82 (0.495 at 48). TOST **0.732** (0.215 at 48). n required = **82** |
| A3 | **Part II n** | **Discrepancy:** per-test power 0.928 requires **n = 88** under the exact noncentral t; the approximation gave 87. **Corrected to 88** (+0.15 M runs). Joint power at 87 was already 0.83, but the stated rule is per-test |
| A3b | **Part III, reproduction** | n = **131** and **103** confirmed |
| A3c | **Joint power** | Correlated test statistics (ρ = 0.5 through the shared treatment cell): Part II 0.831, Part III 0.838, reproduction 0.839 |
| A3d | **H7** | Per-donor slope SD 0.8395; power **0.951** at n = 131; 85 needed for 0.8 |
| A3e | **H8** | Power **0.323** at n = 131 and an effect of 0.15; **362** needed for 0.8. **It stays INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET.** The estimation-only result must not be described as a hypothesis test |
| A3f | **Multiplicity** | α_fam = 0.0167; H2 at 0.00833; H3 Holm worst case 0.00556. The numbers above use these values |
| A3g | **Variance misspecification** | At 1.25× SD: H2 0.56, Part II joint 0.54, Part III joint 0.55, H7 0.80, H8 0.20. At 1.5×: 0.38 / 0.32 / 0.31 / 0.62 / 0.14. At 0.75×: all ≥ 0.97 except H8 (0.57). The pilot rule (n only up) is the mitigation; X5 stays open |
| A4 | **Process-transfer artifact** | θ = `shrink_meta_for_inheritance(meta)`: shrink 0.65 and cap 18 on every Beta table; `stagnation` and `temp_boost` reset; adds `inherited_updates`. **Factors A and C:** fixed rules, no learned parameters. **Ambiguity found:** how multi-step candidates are credited. The proposed default is no meta credit, through the existing `MUT_OPS` guard (X12). **T-scrambled:** now an independent seeded **derangement** per table. Per-table TV from naive is preserved exactly; D changes by a median of only 0.01 on Stage 13 states (0.27 vs 0.284), while key identity is destroyed |
| A5 | **Library overlap** | **Defect found.** `expr_probe_vec` has 12 discrete positions, so the smallest nonzero normalised Hamming distance is 1/12 = 0.083. The rule "d ≤ 0.05" therefore admitted only d = 0, which construction already rejects, so the 10% overlap limit could never trigger. **Corrected openly:** near-duplicate means d ≤ 1/12 (at most 1 differing position). The 10% limit and the U-INFEASIBLE rule are unchanged. The report is produced before unsealing and the rule is fixed in the protocol before freeze. The coarseness of the signature is an open question (X13) |
| A6 | **Reproduction scope** | Only H6a–c (R5) is reproduced. This is checked in 02 §8, 03 H9, 05 and 07; no document implies reproduction of H7, H8 or R6 |
| A7 | **Budget** | Recomputed from unit counts. After A3: Part I alone is 19.50 M search runs (21.45 M with scoring); the full programme is **51.64 M (56.80 M)**, 18.9× Stage 13 |

## B. Numerical validation (`test_numerics15.py`)

The test extracts exactly the audited function definitions from `audit15_rev3.py` with `ast` and tests them in isolation. **Final run: 128/128 pass.**

| Group | References | Tolerance |
|---|---|---|
| Regularized incomplete gamma P and Q, series and continued-fraction branches, x from 1e-8 to 700 | P(1, x) = 1 − e^−x; P(½, x) = erf √x; Q(½, x) = erfc √x; integer-s finite sums; P(s, 0) = 0 | abs 1e-13 / rel 1e-12 (rel 1e-9 for integer s) |
| Central χ² CDF and quantiles by bisection | df 1 and 2 closed forms; published 95% quantiles for df 1, 2, 11, 55, 100 | abs 1e-6 |
| Noncentral χ² CDF | λ = 0 equals central; df = 1 closed form Φ(√x − √λ) − Φ(−√x − √λ) for λ up to 200; Monte Carlo (4×10⁵) at the τ operating point | abs 1e-10; 4 Monte Carlo SE |
| Poisson-mixture convergence | Residual Poisson weight for λ = 0, 16.6, 200, 1000 | ≤ 1e-12 |
| t CDF and quantiles (chi-grid integration), df 47–130 | Simpson integration of the closed-form t density; symmetry; t_cdf(0) = 0.5 | abs 2e-5 (quantiles), 1e-6 (CDF) |
| Noncentral t power and TOST | Exact-sampling Monte Carlo (4–6×10⁴); exact type I error = α | 4 Monte Carlo SE; abs 2e-5 |
| Boundary (informative) | t_cdf at df = 2 against its closed form. The method is designed for df ≥ 20 | abs 5e-3 |

**Run 1 failed, 122/123** (preserved in `../rev3_audit_history/test_numerics15_run1_FAIL_output.json`, with its script). The failing test compared the df = 130 t quantile against a table value I had typed from memory (1.978524). The code's value, 1.978380, is correct: it agrees with a Cornish–Fisher expansion and with Simpson integration of the t density. The memorised reference was replaced by an independently computed one (Simpson integration). **The audited code was not changed to pass the test.**

## C. Runtime and the reported "timeout"

- **The suspected continued-fraction bug is not present.** Line 23 of the audit script reads `d = an * d + b; d = 1e-300 if abs(d) < 1e-300 else d`. That is a plain assignment that only clamps |d| < 1e-300; it is not `d += …`. It matches the modified Lentz algorithm for Q(a, x) (Numerical Recipes `gcf`). The validation in §B confirms the result to 1e-13.
- **There is no record of a timeout in this session.** The audit run finished with rc = 0 in about 170 s. The tool call had been given a 600 s (10-minute) limit, which may be the source of the report. If a timeout occurred elsewhere, I have no record of it to preserve, and I have not fabricated one.
- **Profile** (cProfile, which slows the run about 2.7×, 458 s in total; top 25 entries in `../rev3_audit_history/audit15_rev3_v1_cprofile_top25.txt`):

| Section | Share of profiled time | Approximate seconds without the profiler |
|---|---|---|
| Monte Carlo Thompson draws for D (26.9 M Beta draws via `random.gammavariate`) | 67% | ~115 |
| Sample-size searches (`n_req`) through repeated t-quantile inversions | 21% | ~35 |
| Multinomial Monte Carlo for τ | 9% | ~15 |

  A machine roughly 3.5× slower, or a run under a profiler, would exceed 10 minutes.
- **Optimisation.** `t_crit` is memoised. It is a pure function, and the output is byte-identical to v1 (preserved as `../rev3_audit_history/audit15_rev3_v1.py` and `_v1_output.json`). Runtime went from 170 s to 164 s. Sample counts, grids and tolerances were **not** reduced. Beyond that, a real speed-up would need vectorised sampling, which the standard-library-only environment does not provide.
- **The verifier re-runs every script**, including this one, so allow about 10 minutes for it.

## D. Status

- AGI: NOT ESTABLISHED
- RSI: EXPERIMENTAL
- LEVEL E: NOT ESTABLISHED
- SECOND-ORDER RSI: NOT SUPPORTED
- INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

No Stage 15 experiment was executed, nothing was frozen and no grant was issued.

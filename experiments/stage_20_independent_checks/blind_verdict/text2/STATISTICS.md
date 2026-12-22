# Stage 20 statistics: method, derivation, validation, limits

## Data and model
Unit of analysis: the cell D[r][f], the mean over the fixed number of lineages of (gain of arm X − gain of arm Y) for meta-replicate r = 1..R and task family f = 1..F. Lineages are repeated measurements inside a cell and never count as sample size.

    D[r][f] = μ + a_r + b_f + e_rf,   a ~ (0, σ_r²), b ~ (0, σ_f²), e ~ (0, σ_e²), independent

* **Replicates** are independent meta-lineages (different search seeds), but all of them train on the **same** 24 development families. Inference is therefore *conditional on that development set*.
* **Families** are independent draws from the published generator within fixed strata. Strata are fixed, not sampled. Pooling them puts between-stratum differences into σ_f², which is conservative.
* All arms share task and lineage seeds within a family. That noise is common to all replicates, so it belongs to b_f.
* An arm that does not depend on the replicate (`shared_arms`) is run once per family. Its noise is also part of b_f. Sharing is declared in `prereg.json`; there is no fallback from a missing replicate value to a shared one.

## Variance of the grand mean
Var(D̄) = σ_r²/R + σ_f²/F + σ_e²/(RF). The ANOVA mean squares have expectations E[MS_r] = σ_e² + Fσ_r², E[MS_f] = σ_e² + Rσ_f², E[MS_e] = σ_e². So

    E[MS_r + MS_f − MS_e] = σ_e² + Fσ_r² + Rσ_f² = RF · Var(D̄)

and V = (MS_r + MS_f − MS_e)/(RF) is unbiased. `recalc19.py` writes the same thing as cluster sums: cr = R/(R−1) · Σ_r(Σ_f (D−D̄))²/(RF)² = MS_r/(RF); cf = MS_f/(RF) likewise; e = MS_e/(RF); V = cr + cf − e. The subtraction removes the cell noise that both cluster sums contain.

**Floor.** V can fall below either one-way variance, or even below zero, by chance. It is floored at max(cr, cf), which is never negative and never smaller than the one-factor analysis. Consequence: when both cluster components are near zero the test is conservative (3.0% at nominal 5%).

**Degrees of freedom.** Satterthwaite: V²/(cr²/(R−1) + cf²/(F−1) + e²/((R−1)(F−1))). If the floor is active, R−1 or F−1 of the factor that sets it.

**Zero variance:** p = 0.5 if the difference is exactly 0, otherwise 0 or 1. **Unbalanced or incomplete data:** refused. A contrast with any missing cell is NOT EVALUABLE and stays in its Holm family with p = 1.

## What each reported number means
| Field | Meaning |
|---|---|
| `diff` | estimated effect, in normalised solution quality (far stratum: SDs of G0 lineage gains in that problem class) |
| `ci95` | two-sided 95% t interval from V and df |
| `ci99` | two-sided 99% t interval; its lower end enters the decision |
| `p_null` | one-sided p-value for H0: μ ≤ 0 |
| `p_holm` | `p_null` adjusted within its preregistered family of tests |
| `original_percentile_p`, `original_percentile_ci95` | the historical method. Tail share of a percentile bootstrap, **not** a null p-value. Reported for comparison, decides nothing |
| `wins_ties_losses_families` | number of families (not lineages) whose replicate-averaged difference is > 0, = 0, < 0 |
| `verdict` | SUPPORTED needs p_holm < 0.05, the **99%** CI above 0 **and** diff ≥ the smallest effect of interest. (Version 1 used the 95% CI. It failed its calibration gate under strong left skew and was replaced before any held-out outcome existed.) A significant but smaller effect is labelled as such |

## Validation
| Check | Result |
|---|---|
| Known-answer tests (`unit_tests.py`): Holm textbook case, Holm = closed testing on 200 random vectors, hand ANOVA, t quantiles, refusal of incomplete data | 23/23 |
| SciPy reference (`reference_check.py`, tolerance fixed beforehand; first run failed, formulas fixed, see `engineering/FAILURES.md` S4) | tail error ≤ 1.4e-11; independent implementation ≤ 4.0e-7 |
| Variance estimator against known components, 4 designs including R = 3 and R = 5 | ratio to truth 0.98–1.02 |
| End-to-end design tests (`design_tests.py`): missing, duplicate, mislabelled rows; family filters; known effects; tampering | 19/19; family-wise error 4.8% |

Calibration (`calibrate.py`; one-sided 5% tests; 6,000 simulations for crossed_t, 400 for the resampling methods, so ±2 points for those):

| Scenario | **crossed_t** | original percentile | null-centred boot-t | sign-flip | coverage crossed_t / original |
|---|---|---|---|---|---|
| noise only | 0.030 | 0.003 | 0.020 | 0.015 | 0.971 / 0.995 |
| replicate effect dominant | 0.052 | **0.080** | 0.060 | 0.063 | 0.948 / 0.915 |
| family effect dominant | 0.051 | 0.025 | 0.050 | 0.063 | 0.954 / 0.975 |
| both | 0.046 | 0.060 | 0.070 | 0.090 | 0.953 / 0.948 |
| both, R = 8, F = 12 | 0.047 | 0.048 | 0.063 | 0.068 | 0.954 / 0.945 |
| right-skewed | 0.028 | 0.025 | 0.028 | 0.033 | 0.939 / 0.945 |
| **left-skewed** | **0.079** | 0.060 | 0.065 | 0.098 | 0.942 / 0.938 |
| heavy tails (t3) | 0.044 | 0.053 | 0.063 | 0.088 | 0.956 / 0.943 |
| unequal family variances | 0.052 | 0.028 | 0.058 | 0.053 | 0.953 / 0.983 |

**Why the methods disagree.** The percentile method treats the bootstrap spread as if R were large. With 10 replicates it is too narrow when replicate variance dominates, and too wide when cell noise dominates because that noise is resampled twice. `crossed_t` was chosen for calibration on synthetic data, before any final outcome existed, not for the answers it gives.

## Limits
* 10 replicates give few degrees of freedom for replicate-level effects (the second-order test P3 is the most exposed).
* **Validated shapes only.** The decision rule is calibrated for the shapes listed in `calibrate2.py`: normal, exponential skew both ways, t3 tails, uniform, asymmetric beta, zero-inflated (two kinds), lognormal; each with five variance patterns. It is not calibrated for every null shape.
* **Known failure: rare large losses.** A second validation by a separate session found false-positive rates up to 60% when an arm usually gains a little and, in 5% of replicates, loses a lot. The cause is not the formula: with 10 replicates there is a 60% chance that no replicate shows a 5% event at all, and no test can detect a loss that never appeared. The campaign therefore publishes a tail report for P1–P3 (per-replicate and per-family differences, worst value, number below zero, and the exact one-sided 95% limit on the share of harmful replicates).
* A null P3 is reported as *inconclusive* unless the 95% CI excludes the smallest effect of interest.
* Inference covers new seeds and new families **from this generator**, conditional on this development set. It says nothing about real-world tasks.
* Statistical significance is not practical significance; both are reported.

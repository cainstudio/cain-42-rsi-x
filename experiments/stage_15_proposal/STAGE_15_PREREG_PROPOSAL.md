# CAIN-42 Stage 15: preregistration PROPOSAL

**Status: PROPOSED, AWAITING HUMAN REVIEW. Not frozen, not granted, not authorized, not executed.**

No authorization grant exists for this document, and none has been requested or issued. No code from it has run beyond the Stage 14 smoke tests listed in section 12. Before any compute is spent, this proposal must be reviewed, possibly revised, frozen (SHA-256 committed), and bound to a human-issued Ed25519 grant under the existing AuthLedger rules. NO AUTHORIZATION → NO EXECUTION.

## 0. Why this experiment (from Stage 14, exploratory)

These Stage 14 diagnostics drive the design. All of them are exploratory and come from re-analysing Stage 13 data that had already been seen; see `experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md`.

1. **Genuine retention collapses after the first cycle.** The probability that a generation retains a candidate with a truth-suite gain above 0.02 falls from 0.47 to 0.003 (ratio 0.007; 8 replicates, 48 lineages, 384 generations).
2. **Two factors carry most of the decline**: fewer real improvements exist near the new incumbent (f1: 0.79 → 0.14), and the gate rarely keeps the ones that reach it (f3: 0.66 → 0.05). Ranking (f2) contributes least. Under the frozen rules neither factor is individually established as the majority cause (E1, E2: UNRESOLVED).
3. **After the first retain, the remaining real gains are small.** The median best truth gain is about 0.003. That is below the gate's demonstrated detectable effect: positive controls had a median lower bound of +0.032 at the median true effect of +0.061.
4. **Stage 13's paired conditions did not share proposal randomness**, because the arm name was in the RNG tag. Stage 14 shows that this tag is the *only* difference between identically configured arms (test T8e). Any between-arm difference in Stage 13 is therefore confounded with RNG noise.
5. **The library counterfactual (32 replicates × 3 variants) could not resolve any library effect.** Validated, scrambled and empty libraries gave statistically indistinguishable confirmed retains, second-or-later cycles, confirmed gain and transfer, and every L1–L3 verdict is UNRESOLVED: each CI includes 0 but is wider than ±0.3 cycles. Section 4 retests this with truth scoring at a powered n.
6. **The A/A comparison (C_EMPTY vs Stage 13 E, identical configurations, different RNG tags) differs in 17 of 32 replicates** (SD 0.86 retains). This tag-induced noise is as large as any between-condition difference seen. Sharing the tag removes the A/A difference entirely, but it did not lower the SD between conditions that use *different* operators (0.87 vs 0.83), because their proposal streams diverge after the first differing draw. Stage 15 therefore relies on powered n, not on shared randomness alone.

## 1. Research questions and claims ladder

| Level | Claim | What would establish it in Stage 15 |
|---|---|---|
| R1 | First-order self-improvement | Final incumbents beat the start program on the **independent truth suite** and on **untouched domains**, with a CI excluding 0 |
| R2 | Functional inheritance | A validated inherited library beats **both** a matched scrambled library and an empty library on truth-scored outcomes (section 4) |
| R3 | Transfer | R1 holds on domains never used for search, validation or selection |
| R4 | Sustained recursion | Truth-confirmed second-or-later improvements per lineage exceed the empty-process baseline, and the improvement rate does not fall to the null rate by generation 12 |
| R5 | Improved improvement ability | A process state learned by the system raises the *rate* of truth-confirmed improvement when transplanted into fresh lineages on untouched domains, beating naive, scrambled and matched-exposure controls (section 5) |
| R6 | Second-order RSI | R5 **plus** a dose-response (more self-made process modifications → larger transplant benefit) **plus** independent reproduction (section 10) |

R6 cannot be inferred from lineage records, code reuse, benchmark gains or retain decisions. Only section 5's transplant test, together with independent reproduction, can support it.

## 2. Common harness (all parts)

- **Equal compute.** Every lineage and generation spends exactly 1,648 oracle runs: screen (1+24)×24, refine (1+6)×64, validate (1+2)×200. Interventions reallocate within this budget and never add to it. Any deviation is a protocol failure.
- **Shared proposal randomness (the confounder repair).** RNG tag = `stage15|part|rep|gen`, with **no condition name**. Conditions of one replicate draw the same base proposal stream. Where an intervention needs extra draws, it uses a separate sub-stream (`...|intervention_name`), so the base stream stays aligned. Acceptance test before freeze: two conditions with identical configuration under different labels produce byte-identical checkpoints (A/A difference exactly 0, as in Stage 14 T8e).
- **Shared suites.** Dev and validation suites are keyed `stage15|rep`, identical across the conditions of a replicate.
- **Independent truth scoring.** Every retained incumbent and every final incumbent is scored on a truth suite: new salt, 25 tasks per stratum, seeds 0–3, 400 runs per program. The search never sees this suite. Truth-scoring compute is reported separately and is not part of the 1,648.
- **Untouched transfer.** Two domains are never used in any stage of search, validation, selection or development. They are chosen by the reviewer from the domain registry and recorded only in the frozen prereg. Each is scored once per final incumbent.
- **Continuous ledger.** See section 7.
- **Start state.** Even replicates start from greedy, odd from ucb1. There is no task-solution carryover.
- **Generations.** G = 12.

## 3. Part I: search-process factorial (2×2×2, empty library)

| Factor | Off (Stage 13 behaviour) | On |
|---|---|---|
| A: exhaustion escape | 1-step mutations | After a retain, half of the 24 proposals use multi-step mutations (2–4 operators) drawn from the sub-stream, to reach improvements farther from the incumbent |
| B: behavioural dedup | Screen-identical candidates are evaluated through refine | A candidate whose 24 screen outcomes are identical to the incumbent's or an earlier candidate's is dropped before refine, and its refine slot goes to the next-ranked distinct candidate |
| C: gate recalibration | Fixed 200 validation runs per finalist, Bonferroni lower bound | Two-stage validation. Finalists whose stage-1 lower bound falls in (−0.02, 0] receive stage-2 runs from a reserve funded by cutting screening (19 instead of 24 screen tasks per stratum). Error control by a group-sequential bound with α = 0.05 split O'Brien–Fleming-style across the two stages. **The null false-retain rate must stay ≤ 5%,** verified by an identical-program null calibration (as Stage 13 G1) **before** freeze. |

- **Cells:** 8, paired by replicate. **n = 90 replicates per cell** (section 8a; 90 rather than 68 so the A+B+C cell can supply the 90 Part III donors). Library off in all cells.
- **Primary endpoint P1:** truth-suite gain of the generation-12 incumbent over the start program (mean paired difference over 400 runs).
- **Primary tests:** the main effects of A, B and C on P1, estimated as paired contrasts across the factorial, with a replicate-level bootstrap (10,000 resamples) and Holm correction across the three.
- **Secondary endpoints:**
  - S1: truth-confirmed retains per lineage, counted when truth gain > 0.02 on that generation's truth suite;
  - S2: truth-confirmed second-or-later retains;
  - S3: false-retain rate, the share of retains with truth gain ≤ 0;
  - S4: untouched-domain transfer gain;
  - S5: the f1/f2/f3 decomposition per cell, descriptive.

## 4. Part II: functional inheritance (truth-scored)

- **Process.** All cells use the full A+B+C process, fixed now regardless of Part I's results. This avoids selecting a process after seeing the data.
- **Starting library**, three cells paired by replicate, n = 55 (section 8a):
  - V: a validated library. Each primitive comes from a truth-confirmed retain in an earlier, separately seeded lineage pool, generated under this prereg before Part II begins.
  - S: a scrambled library, matched in size, operator histogram and syntactic depth. Each primitive is rejected unless it is behaviourally distinct from every V primitive on the probe set. That stops it from silently duplicating validated knowledge.
  - E: an empty library.
- **Primary endpoint:** P1, as in Part I.
- **Decision rule, functional inheritance (R2).** Requires **V − S > 0 and V − E > 0**, both Holm-adjusted with p < 0.05, **and** V − S ≥ 0.01 truth gain (the smallest effect size of interest).
  - If S − E > 0 while V − S is not, the result is "embedding or operator-availability effect, **not** inheritance". The scrambled library never gets inheritance credit.
- **Secondary endpoints:**
  - the truth gain of retains that use an inherited primitive, against retains that use a scrambled primitive and against all E retains;
  - primitive-usage counts, descriptive only and never evidence of inheritance.

## 5. Part III: second-order transplant test (R5, R6)

- **Donors.** The 90 Part I A+B+C lineages, each with the **process state** it produced at generation 12. Process state means operator weights, adaptive search parameters and library; incumbent solutions are excluded.
- **Recipients.** Fresh lineages starting from the start program, run on the **two untouched domains** for G = 8, under the base Stage 13 process plus one of the following process states:

| Cell | Process state |
|---|---|
| T-learned | the donor's own learned state |
| T-naive | default initial state |
| T-scrambled | the donor's state with operator weights permuted and library scrambled as in Part II, matched in size |
| T-exposure | the state of a donor lineage with **zero** truth-confirmed retains, matched for generations run (the effect of running versus improving) |

- **n:** 90 recipients per cell, one per donor, paired by donor (section 8a).
- **Primary endpoint:** the rate of truth-confirmed improvement in recipients, as truth-confirmed retains per lineage on the untouched domains.
- **R5 holds** if T-learned exceeds each of T-naive, T-scrambled and T-exposure (three Holm-adjusted tests, all p < 0.05).
- **R6 additionally requires:**
  - (a) a dose-response: a positive regression slope of the recipient benefit (T-learned − T-naive) on the donor's number of truth-confirmed retained *process* modifications, with a 95% CI excluding 0;
  - (b) the independent reproduction in section 10.

## 6. Baselines

- The Stage 13 process with the library off (cell A0B0C0) is the baseline for Part I.
- The start programs (greedy, ucb1) are the zero-improvement reference for R1.
- The null calibration for C (identical-program pairs) sets the false-retain baseline.

## 7. Continuous ledger (engineering requirement; implemented and tested before freeze)

1. **Commit each generation as soon as it is written.**
   - Write the checkpoint to a temporary file, fsync it, then rename it (os.replace) and fsync the directory.
   - Append a `COMMIT_GEN` record to the ledger: prev_hash, checkpoint hash, compute runs, and grant id. Fsync the ledger.
   - The next generation may start only after that ledger append returns.
2. **The ledger is append-only and hash-chained.** A single writer is enforced with an exclusive lock (flock). A torn last line is detected by the hash check, and the run fails closed.
3. **Resume procedure.**
   - Verify the ledger chain.
   - Verify every ledgered checkpoint hash against disk.
   - A checkpoint on disk without a ledger record means a crash happened between rename and append. It is re-executed deterministically from its parent and must be byte-identical before it is ledgered.
   - Any divergence stops the run (fail closed). No generation is ever run twice into the ledger.
4. **Acceptance tests before freeze.**
   - Kill the run at random points in 20 smoke runs. Every resume must finish with zero divergence and zero duplicate commits.
   - Compute totals must reconcile exactly with the ledger.

## 8. Power and sample size

To be completed from the Stage 14 variance estimates (see section 8a, filled in from `D14L_CF_ANALYSIS.json` and `D14V_VERDICTS.json`). The effect sizes of interest are fixed here, before those variances were inspected:

- **Part I main effects:** SESOI 0.01 truth gain on P1.
- **Part II, V − S:** SESOI 0.01 truth gain.
- **Part III, T-learned − T-naive:** SESOI 0.3 truth-confirmed retains per lineage.
- **Target power:** 0.8 at the worst-case Holm-adjusted α (α/3 in Parts I and III, α/2 in Part II). The draft's provisional n = 40 was a planning minimum; it may only be revised *upward* by the power calculation. If the computed n exceeds what the compute budget allows, the proposal must say so, and the reviewer decides; the SESOI is not inflated to fit.

## 8a. Power calculation (filled in after the Stage 14 counterfactual finished; SESOIs above were committed earlier, in ee7ca8a)

Variance source: the paired lineage differences of the Stage 14 library counterfactual (`experiments/stage_14/diagnostics/D14L_CF_ANALYSIS.json`, n = 32 per variant). The confirm suite (400 runs) is the closest proxy for the truth-scored endpoints. The largest of the three pairwise SDs is used.

| Part | Endpoint | Paired SD (Stage 14) | SESOI | α per test | Power | n per cell |
|---|---|---|---|---|---|---|
| I | P1 truth gain (proxy: cumulative confirmed gain) | 0.0254 | 0.01 | 0.05/3 | 0.8 | 68 |
| II | V − S truth gain | 0.0238 | 0.01 | 0.05/2 | 0.8 | 55 |
| III | truth-confirmed retains per lineage | 0.878 | 0.3 | 0.05/3 | 0.8 | 90 |

Formula: n = ⌈((z₁₋α/2 + z₀.₈) · SD / SESOI)²⌉ for a paired mean difference (normal approximation; bootstrap analysis).

**Caveats:**
- Stage 15 uses G = 12 rather than 8, plus new interventions; the variance may differ.
- If the pre-run A/A and null calibration show a larger SD, n is recomputed upward before freeze.

**Estimated compute** (search runs only):

| Part | Calculation | Runs |
|---|---|---|
| I | 8 × 90 × 12 × 1,648 | 14.24 M |
| II | 3 × 55 × 12 × 1,648 | 3.26 M |
| III | 4 × 90 × 8 × 1,648 | 4.75 M |
| **Total** | | **≈ 22.3 M** |

- Truth and transfer scoring add about 1–2 M.
- The total is about **7–8× Stage 13** (3.0 M runs).
- The section 10 reproduction adds Part III at n ≥ 20 (≈ 1.1 M).

The reviewer decides whether this budget is acceptable. A smaller budget means fewer parts, not smaller n per part.

## 9. Frozen thresholds, stopping and failure rules

- **Thresholds.** α = 0.05 two-sided, Holm within each part. Bootstrap: 10,000 replicate-level resamples, percentile CIs with exact-CDF quantile convention, fixed seeds recorded in the prereg. Nothing changes after data are seen.
- **No interim efficacy analysis.** No look at outcome data before all lineages of a part finish.
- **Integrity stopping rules** (the run stops, and the part is reported as INCOMPLETE):
  - any hash or ledger divergence;
  - a compute deviation from 1,648 runs per generation;
  - an A/A check failing;
  - a null false-retain rate above 7.5% in the pre-run calibration of C. In that case C is redesigned and re-reviewed, never silently adjusted.
- **Missing data.** Replicates are never dropped. An unrecoverable lineage is reported, and the part's primary test is run with it counted as a failure (zero improvement) in the conditions where it is missing. A complete-case result is also reported.
- **Failure criteria.** Report **"not established"** for:
  - any claim whose decision rule fails;
  - R2 if S matches V;
  - R5 or R6 if T-learned fails to beat T-exposure or T-scrambled.
  An inconclusive result (CI includes 0 and extends beyond the SESOI) is reported as inconclusive, never as support.

## 10. Independent reproduction (required for any R5 or R6 claim)

1. A fresh anonymous clone on a different machine re-runs the offline verifier, including a re-execution spot check of at least 50 generations. Everything must match byte for byte.
2. A **reproduction run** with new salts for suites and the truth suite: at least 20 replicates of Part III. It must reproduce the direction and Holm-significance of R5.
3. The reproduction is executed by a different operator, or under a separately issued grant, so the system does not certify its own result.

## 11. Outputs and publication

Per part, publish the following:

- frozen prereg and grant;
- ledger and checkpoints;
- truth and transfer scores;
- analysis scripts with a validation suite (Stage 14 standard: exact CDF quantiles, fail-closed denominators, quarantine of malformed rows);
- the offline verifier and SHA-256 manifest;
- all failures and exclusions.

The headline status lines are preserved unless a decision rule establishes otherwise: AGI NOT ESTABLISHED; RSI EXPERIMENTAL; LEVEL E NOT ESTABLISHED.

## 12. What exists today

- Smoke-tested in Stage 14: the shared-tag A/A identity (test T8e), the truth-scoring harness, and the analysis validation framework.
- **Not yet implemented:** factors A, B and C; the transplant harness; the continuous ledger.
- The validated-library generation pool and the domain choice for untouched transfer are left to the reviewer.
- Estimated compute is in section 8a: about 22.3 M search runs, roughly 7–8× Stage 13.

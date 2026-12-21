# CAIN-42 Stage 14: diagnostic report

**Date:** 2026-12-21. **Branch:** `campaign-governed-rsi-stage14-2026-12-21`. Stage 13 evidence was used read-only and is unchanged.

**Nature of the evidence.** Everything in this report is **exploratory**. It re-analyses Stage 13 Phase B lineages, which had already been seen. It does so with:

- a truth-scored replay of every candidate;
- a library counterfactual that re-runs Stage 13 condition C with three library contents.

Decision rules were committed before the full data existed:

- `DIAGNOSTIC_ANALYSIS_PLAN.md`, in commit 1e982c8;
- the operationalisations in `verdicts14.py` (e6d56d9) and `lverdicts14.py` (b095271).

What had been seen at each step is disclosed in those files.

**No confirmatory experiment was run in Stage 14, and no Stage 15 compute was spent.**

## How to reproduce every number

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
git checkout campaign-governed-rsi-stage14-2026-12-21
python3 -I experiments/stage_14/verifier/verify14_diag.py . --reexec 6 --with-transfer --with-tests
```

The verifier recomputes every published JSON listed below from raw data and checks it for exact equality.

| File | Contents |
|---|---|
| `diagnostics/D14A_RECORDS.json` | statistics from the published Stage 13 records |
| `diagnostics/D14R_REPLAY_ANALYSIS.json` | the truth-scored replay (8 replicates × 6 conditions × 8 generations) |
| `diagnostics/D14V_VERDICTS.json` | E1–E6 statistics, lineage-bootstrap CIs and verdicts |
| `diagnostics/D14V_VERDICT_AUDIT.json` | independent audit of the verdict code: identity checks, replicate-clustered CIs, sensitivity analyses |
| `diagnostics/D14L_CF_ANALYSIS.json` | the library counterfactual (3 variants × 32 replicates) |
| `diagnostics/D14L_VERDICTS.json` | L1–L3 verdicts |
| `diagnostics/validation/` | every analysis-code validation run, failures included |

Raw data: `data/replay_*.jsonl` (384 generation rows, with every candidate) and `data/cf14/` (96 rows and 768 hash-chained checkpoints).

---

## A. Confirmed findings

These are facts about the data and the code, checked exactly.

| # | Finding | Evidence |
|---|---|---|
| A1 | The replay reproduced Stage 13 exactly: 384/384 generations hash-identical to the published checkpoints, with oracle runs equal to those recorded | `D14R.replay_hash_mismatches = []`; verifier check 2 |
| A2 | C_REPRO reproduced every published Stage 13 condition C checkpoint (32 lineages × 8 generations) | `D14L.c_repro_hash_reproduction` |
| A3 | All 96 counterfactual lineages are present: 0 missing, 0 quarantined, equal compute (13,184 runs per lineage) | `D14L.complete = true`, `data_problems = []` |
| A4 | Clone rejection costs **0** oracle runs, because it happens on synthetic probes before evaluation | code `core12.behavior_sig`; `D14A.compute_accounting_note` |
| A5 | **Stage 13's paired conditions did not share proposal randomness.** The arm name is part of the RNG tag. With E's tag, the C_EMPTY configuration is byte-identical to published E; with its own tag it is not. **The tag is the only difference.** | tests T8a–T8e (`validation/TEST_RUN4_rev2_rep0_full96.json`) |
| A6 | The analysis code is validated: 39/39 tests on synthetic fixtures, replicate 0 and all 96 lineages. Every earlier failure is preserved. | `validation/`, `diagnostics/ANALYZE14_CF_CHANGES.md` |

## B. Confirmatory experimental results

**None.** Stage 14 was diagnostic by design. The confirmatory test is the Stage 15 proposal, which awaits review.

## C. Exploratory observations (main results)

### C1. Collapse of genuine retention

Phase means before vs after the lineage's first retain. "Real gain" means a truth-suite gain greater than δ = 0.02. 95% CIs come from a lineage-clustered bootstrap with 10,000 resamples.

| Quantity | Before first retain (89 generations) | After first retain (295 generations) | Ratio after/before |
|---|---|---|---|
| f1 = P(a real-gain candidate exists among the 24) | 0.787 [0.660, 0.937] | 0.136 [0.081, 0.202] | 0.172 [0.101, 0.267] |
| f2 = P(one reaches the gate as finalist \| exists) | 0.914 [0.841, 0.982] | 0.525 [0.367, 0.674] | 0.574 [0.400, 0.740] |
| f3 = P(gate keeps a real-gain finalist \| one is a finalist) | 0.656 [0.500, 0.830] | 0.048 [0.000, 0.177] | 0.073 [0.000, 0.274] |
| TR = P(genuine retain) = f1·f2·f3 | 0.472 [0.333, 0.677] | 0.0034 [0.000, 0.011] | 0.0072 [0.000, 0.025] |
| Total retain rate | 0.517 | 0.031 | |
| Precision of retains (truth gain > 0) | 0.978 (45/46) | 0.667 (6/9) | |
| Median best candidate truth gain | 0.049 | 0.0027 | |

- **Count behind TR after the first retain:** only **1 generation in 295** retained a candidate with truth gain > 0.02. Each after-phase factor rests on few events: f3 is 1 in 21.
- **Decomposition.** The genuine-retention ratio falls by a factor of about 140. On a log scale, the shares are f1 0.36 [0.28, 0.54], f2 0.11 [0.06, 0.20] and f3 0.53 [0.31, 0.62]. The shares sum to exactly 1, and the audit verifies the identity exactly.
- **Interpretation (not a measured fact).** After one improvement, fewer real improvements are proposed, and the ones that are proposed are too small for the gate to certify.
  - The median best gain after the first retain (0.003) is about ten times smaller than the gate's demonstrated sensitivity: Stage 13 G1 positive controls had a median lower bound of +0.032 at the median true effect of +0.061.

### C2. Library counterfactual (C_REPRO validated / C_SCR scrambled / C_EMPTY empty)

All three use condition C's frozen process, RNG tag and suites, so the starting library is the only difference. n = 32 paired replicates each.

| Outcome (mean per lineage) | C_REPRO | C_SCR | C_EMPTY |
|---|---|---|---|
| Retains | 1.56 | 1.38 | 1.34 |
| Confirmed retains (independent confirm suite, gain > 0) | 1.44 | 1.38 | 1.25 |
| Confirmed second-or-later cycles | 0.47 | 0.38 | 0.28 |
| Lineages with ≥ 2 confirmed cycles | 0.375 | 0.344 | 0.25 |
| Cumulative confirmed gain | 0.0830 | 0.0839 | 0.0773 |
| Unconfirmed retains (noisy false-retain proxy) | 0.125 | 0.000 | 0.094 |
| Transfer to original Phase A domains (exploratory secondary) | 0.0949 | 0.1021 | 0.0968 |
| Compute per lineage | 13,184 | 13,184 | 13,184 |

Paired differences (95% bootstrap CI, two-sided p):

| Outcome | REPRO − SCR | REPRO − EMPTY | SCR − EMPTY |
|---|---|---|---|
| Confirmed retains | +0.06 [−0.22, +0.34], p 0.76 | +0.19 [−0.06, +0.47], p 0.20 | +0.13 [−0.13, +0.38], p 0.41 |
| Confirmed ≥2nd cycles | +0.09 [−0.22, +0.38], p 0.60 | +0.19 [−0.06, +0.47], p 0.20 | +0.09 [−0.16, +0.34], p 0.53 |
| Cumulative confirmed gain | −0.001 [−0.009, +0.007], p 0.81 | +0.006 [−0.003, +0.014], p 0.18 | +0.007 [−0.002, +0.016], p 0.13 |
| Transfer (exploratory) | −0.007 [−0.017, +0.003], p 0.17 | −0.002 [−0.016, +0.012], p 0.77 | +0.005 [−0.005, +0.016], p 0.31 |
| Unconfirmed retains | +0.13 [+0.03, +0.25], p 0.03 | +0.03 [−0.09, +0.16], p 0.81 | −0.09 [−0.22, 0.00], p 0.09 |

**Primitive utility against controls** (retain-level, descriptive). Mean confirm gain of retains whose incumbent functionally uses an inherited primitive:

- validated: 0.043 (n = 30);
- scrambled: 0.051 (n = 17);
- all C_EMPTY retains: 0.057 (n = 43).

Validated − empty: −0.014 [−0.033, +0.004]. **Retains built on validated primitives are not better than retains made without any library.**

**Reading.**
- No library effect is detectable on any truth-scored or confirmed outcome, or on transfer. Point estimates order REPRO ≥ SCR ≥ EMPTY on confirmed cycles, but every CI includes 0.
- The only nominally significant difference is that C_REPRO has *more* unconfirmed retains than C_SCR (p = 0.03, unadjusted, one of 15 tests). That is not evidence of benefit.

### C3. The randomness confounder, quantified

- **A/A noise.** C_EMPTY and published E have identical configurations and differ only in RNG tag. They differ in 17 of 32 replicates, by −0.09 [−0.38, +0.19] retains per lineage. The SD of the difference is 0.86, which is the size of every between-condition difference seen in Stage 13 and Stage 14.
- **Repair** (see also G3): a shared, condition-free tag. Proven to remove A/A differences entirely (T8e: byte-identical).
- **Limitation of the repair.** With a shared tag, the SD between C_REPRO and C_EMPTY was 0.87, against 0.83 for Stage 13's C − E. Conditions whose operators differ diverge after their first differing draw, so a shared tag removes the A/A confounder but does not by itself reduce variance between conditions. The required sample sizes in Stage 15 reflect this.

### C4. Duplicates and compute

- **The "~40% of compute on near-duplicates" claim is not reproduced.** Clone rejection costs 0 runs (A4). Candidates that are screen-identical to the incumbent or an earlier candidate consume 373 of 1,648 runs (22.7%) before the first retain and 254 (15.4%) after.
- **These shares are upper bounds.** Screen-identical means identical on 24 discrete-outcome runs. Truth-identical to the incumbent (400 runs) is 1.43 candidates per generation before and 0.23 after.
- **Duplicates *fall* after the first retain:** screen duplicates of earlier candidates drop from 6.4 to 3.4 per generation, and the clone rate from 0.58 to 0.30. Duplicate waste therefore cannot explain the collapse.

## D. Rejected hypotheses

- **"About 40% of compute is spent on near-duplicates":** not reproduced (C4).
- **"Duplicate waste causes the post-cycle collapse":** contradicted, because duplicates decrease after the first retain (C4, E5).
- **E1–E6:** none is REJECTED under the frozen rules (see the E table below).

## E. Supported hypotheses

- **E5 (the candidate distribution shifts after a retain):** SUPPORTED as a descriptive fact, not as a cause.
- **E6 (the clone rate signals exhaustion):** PARTIALLY SUPPORTED, before the first retain only.
- **L1–L3:** none supported.

### E1–E6 verdicts (frozen rules; δ = 0.02; lineage-clustered bootstrap)

The decision rules are quoted from `DIAGNOSTIC_ANALYSIS_PLAN.md`. "Accounts for most of the drop" was operationalised before the full data as log-share > 0.5, and a CI that straddles a threshold gives UNRESOLVED (`verdicts14.py`).

| # | Explanation | Rule | Statistic (point, 95% CI; replicate-cluster CI) | Verdict |
|---|---|---|---|---|
| E1 | Exhaustion: few real improvements remain | ratio f1 < 0.5 **and** share > 0.5 | ratio 0.172 [0.101, 0.267] (rep-cluster [0.108, 0.258]): condition met. Share 0.356 [0.279, 0.536] (rep-cluster [0.294, 0.504]): **straddles 0.5** | **UNRESOLVED** |
| E2 | Gate lacks power | f3 after < 0.5 **and** share > 0.5 | f3 after 0.048 [0.000, 0.177] (rep-cluster [0.000, 0.158]): condition met. Share 0.531 [0.313, 0.620] (rep-cluster [0.329, 0.612]): **straddles 0.5** | **UNRESOLVED** |
| E3 | Ranking fails to promote good candidates | f2 after < 0.5 **and** share > 0.5 | f2 after 0.525 [0.367, 0.674] (rep-cluster [0.361, 0.667]): **straddles 0.5**. Share 0.112 [0.064, 0.197] | **UNRESOLVED** |
| E4 | Early retains are false positives | precision before < 0.8 **or** null-like retain rate ≥ 0.05 | precision before 0.978 [0.932, 1.000]: not met. Null-like rate before 0/12 = 0.000; after 2/96 = 0.021 [0.000, 0.053]: **straddles 0.05** | **UNRESOLVED** |
| E5 | Candidate distribution shifts | any after − before difference with CI excluding 0 (descriptive) | library-operator share +0.099 [0.036, 0.164]; screen duplicates of incumbent −1.28 [−2.33, −0.41]; of earlier candidates −3.03 [−4.77, −1.31]; clone rate −0.284 [−0.352, −0.228] | **SUPPORTED** (descriptive, not causal) |
| E6 | Clone rejection signals exhaustion | within-generation correlation negative with CI excluding 0 in both phases | before −0.480 [−0.587, −0.316]; after −0.036 [−0.168, +0.106] | **PARTIALLY SUPPORTED** |

Per-explanation notes, as required:

- **E1.**
  - *For:* f1 falls to 0.17 of its level, a large effect with a CI far below 0.5, and the median best truth gain falls from 0.049 to 0.003.
  - *Against:* it explains only a third of the log-decline (0.36), and the CI reaches 0.54, so "most" is not established.
  - *Confounders:* selection, because phases are defined by the Stage 13 gate's own retains; the generation-0 effect.
  - *Sensitivity* (never replacing the verdict): δ = 0 → E1 REJECTED (ratio 0.78); δ = 0.01 → PARTIAL; δ = 0.03 → UNRESOLVED; excluding generation 0 → UNRESOLVED (share 0.37 [0.25, 0.62]). **E1's strength depends on δ:** at δ = 0, real-gain candidates exist almost as often after as before, but the gains are tiny.
- **E2.**
  - *For:* the gate kept 1 of 21 real-gain finalists after the first retain, against 42 of 64 before. At δ = 0, f3's share is 0.81 [0.73, 0.88], above 0.5.
  - *Against:* at δ = 0.02 the share CI includes 0.5; at δ = 0.03 the share is 0.37.
  - *Confounder:* small n (21 after-phase generations with a real-gain finalist).
  - *Interpretation:* the gate is not "broken". It is well calibrated for large effects (precision 0.98 before) and **under-powered for the small effects that remain**. This is power, not miscalibration: Stage 13 G1 put the null false-retain rate per finalist at about 3%.
- **E3.**
  - *For:* f2 falls from 0.91 to 0.53.
  - *Against:* its share is 0.11 with a CI entirely below 0.5. Even if its main condition were met, E3 could at most be partial. That last point is interpretation, not a verdict.
- **E4.**
  - *For:* G1 null calibration (Stage 13): 17/200 = 8.5% of identical-program pairs had at least one of two finalists retained.
  - *Against:* replay precision before the first retain is 0.98, and no null-like generation before it was retained.
  - The after-phase null-like retain rate (0.021) has a CI reaching 0.053, so the rule cannot decide.
- **E5.**
  - The generator does change after a retain, but *towards* fewer duplicates and clones.
  - By rule E5 cannot be a cause on its own, and it argues against the duplicate-waste explanation.
- **E6.**
  - Clone rate is strongly negatively correlated with available gain before the first retain: a high clone rate means the neighbourhood is "used up".
  - There is no relation after the first retain, so it is not a usable exhaustion signal in the phase that matters.

**Audit** (`D14V_VERDICT_AUDIT.json`, verdict PASS, 6/6 checks):

- An independent re-implementation reproduces every point estimate.
- TR = f1·f2·f3 holds exactly in both phases.
- The log-shares sum to 1.
- Total retains equal genuine retains plus false retains, exactly.
- **Zero-denominator and undefined components:**
  - none at the primary δ on the full data;
  - per condition, TR after the first retain is exactly 0 in 5 of 6 conditions, so per-condition log-shares are undefined (reported as such, never imputed);
  - in the replicate-0 smoke test the shares were undefined (TR after = 0). The first audit revision mishandled that case (NaN ≠ NaN); the failure is preserved in `validation/AUDIT_SMOKE_rev0_rep0_FAIL_nan_compare.json` and corrected in revision 1.

**Dependency structure.**
- Lineage resampling keeps each lineage's 8 dependent generations together.
- The 6 conditions of a replicate share suites. The replicate-clustered bootstrap (8 clusters) gives nearly identical CIs, and every verdict is unchanged under it.
- With 8 clusters, that sensitivity check is itself imprecise.

### L1–L3 verdicts (library question; `lverdicts14.py`, committed before aggregate results)

**Rule:** ">" means the CI lower bound is above 0; "≈" means the CI lies within ±0.3 cycles (the plan's stated resolution limit); anything else is undetermined.

| Hypothesis | Confirmed retains | Confirmed ≥2nd cycles |
|---|---|---|
| L1: validated content helps | UNRESOLVED | UNRESOLVED |
| L2: any library helps (embedding, not knowledge) | UNRESOLVED | UNRESOLVED |
| L3: no library effect | UNRESOLVED | UNRESOLVED |

All three pairwise CIs include 0 and extend beyond ±0.3 ("undetermined"). With n = 32 the experiment cannot distinguish a small library effect from none. **The scrambled placebo received no credit:** no outcome shows C_SCR > C_EMPTY.

## F. Unresolved questions

1. Is the post-cycle collapse mainly **exhaustion** (E1) or mainly **gate power** (E2)? Both contribute strongly, but neither is established as the majority cause.
2. Would a more powerful gate retain the small remaining gains, and would those gains compound or stay near noise?
3. Does a validated library help at all? This experiment could not resolve effects below about 0.3 cycles per lineage.
4. Do inherited improvements transfer? No difference was detected (exploratory, small n).

## G. Statistical limitations

1. Exploratory re-analysis of data already seen. Rules were fixed before the full results, but some partial results had been seen (disclosed).
2. **Few events after the first retain:** 1 genuine retain in 295 generations, and f3 rests on 21 generations.
3. The replay covers 8 of 32 replicates (48 lineages); nothing is extrapolated to replicates 8–31.
4. Bootstrap CIs with 48 lineage clusters, or 8 replicate clusters, are approximate.
5. The truth suite (400 runs) is itself noisy. The maximum of 24 noisy gains is biased upward, equally in both phases.
6. The counterfactual has n = 32, so differences below about 0.3 cycles per lineage are unresolvable.
7. 15 paired tests in the counterfactual are unadjusted and descriptive.

## H. Experimental confounders

1. **Proposal randomness differed between Stage 13 arms** (A5, C3). Any Stage 13 between-arm difference is confounded with RNG noise of SD 0.86 retains per lineage.
2. **Phase membership is defined by the gate's own retains**, so the "after" phase is conditioned on a past gate decision.
3. **Generation 0** dominates the "before" phase, because it starts from the start program. Excluding it leaves the verdicts unchanged.
4. The scrambled library is matched in size, but its primitives are often functional (Stage 14 records: 11 of 14 placebo primitives functional and beneficial). It is therefore not a pure null, which is why primitive usage is never counted as evidence.

## I. Remaining RSI blockers

1. **Genuine improvement does not compound.** After one cycle, the probability of a genuine retain is about 0.003 per generation.
2. **The gate cannot certify the small gains that remain** at 200 validation runs per finalist.
3. **No functional inheritance is demonstrated.** A validated library is indistinguishable from scrambled and empty libraries.
4. **No transfer advantage from inheritance** (exploratory).
5. **No process-level (second-order) improvement has been tested** by a transplant design. Stage 13's meta-learning arms showed no advantage.
6. **No independent reproduction** by a separate operator.

## Central RSI question

| # | Capability | Measured evidence | Status |
|---|---|---|---|
| 1 | Genuine first-order self-improvement | Truth-scored replay: before the first retain, 98% of retains have positive truth gain (mean +0.079). Counterfactual: 31–32 of 32 lineages per variant have at least one confirmed retain. Final incumbents beat the start program on an independent Phase A suite by about +0.10 (30–31 of 32 lineages positive) | **Demonstrated, single cycle** (exploratory re-analysis; Stage 13 F1 was confirmatory for single-cycle gains) |
| 2 | Functional inheritance of useful improvements | Validated library vs scrambled and empty: no detectable difference | **Not established** (UNRESOLVED) |
| 3 | Transfer to untouched tasks | Single-cycle gains transfer to Phase A domains. No inheritance-specific transfer advantage was detected | **Partial:** transfer of first-order gains; inheritance transfer not established |
| 4 | Sustained recursive improvement | Genuine retention falls from 0.47 to 0.003 per generation after the first cycle | **Not established**; actively contradicted for this system |
| 5 | Improved ability to produce further improvements | Not tested by a transplant design; Stage 13 meta arms showed no advantage | **Not established** |
| 6 | Second-order RSI | Requires 5, plus dose-response, plus independent reproduction | **Not established** |

**Measured evidence vs interpretation.** The table's "measured" column comes from the JSON files. "Exhaustion plus an under-powered gate" is the most consistent *interpretation* of C1. It is not an established verdict.

## Status

- AGI: NOT ESTABLISHED.
- RSI: EXPERIMENTAL.
- LEVEL E: NOT ESTABLISHED.
- Second-order RSI: NOT SUPPORTED. Not tested by a design capable of establishing it.
- Stage 15: PROPOSED, AWAITING HUMAN REVIEW (`experiments/stage_15_proposal/STAGE_15_PREREG_PROPOSAL.md`). NO AUTHORIZATION → NO EXECUTION.

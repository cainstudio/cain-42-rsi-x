# CAIN-42 Stage 15: preregistration proposal, revision 3

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**Status: UNFROZEN. UNAUTHORIZED. AWAITING HUMAN REVIEW. NOT EXECUTED.**

- No SHA-256 freeze exists and no Ed25519 grant has been requested or issued. NO AUTHORIZATION → NO EXECUTION.
- This revision supersedes rev2 (`../rev2/02_STAGE_15_PREREG_PROPOSAL_rev2.md`, kept unedited) and v1 (`../STAGE_15_PREREG_PROPOSAL.md`, kept unedited). [B#] cites `../rev2/01_REVIEW_OF_V1.md`; [C#] cites `../rev2/08_AUDIT_2026-12-22.md`; every rev3 change is listed in `01_CHANGES_FROM_REV2.md`.
- Power figures: `09_POWER_ANALYSIS_rev3.md`. Donor threshold: `10_DONOR_THRESHOLD.md`. Sealed domains and independent operator: `11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md`. Open blockers: `13_UNRESOLVED_BLOCKERS.md`.
- The statistical details live in `04_STATISTICAL_ANALYSIS_PLAN.md` (SAP, rev3). Where this document and the SAP disagree, the SAP governs, and the disagreement is a defect to fix before freeze.

## 0. Motivation (from Stage 14, exploratory)

- Genuine retention falls from 0.47 to 0.003 per generation after the first retain.
- f1 (real improvements exist) and f3 (the gate keeps them) carry most of that decline. E1, E2 and E3 are UNRESOLVED; E4 is UNRESOLVED.
- The library has no detectable effect: L1–L3 are UNRESOLVED at n = 32.
- Stage 13 arms did not share proposal randomness. A/A SD = 0.86 retains.
- The Stage 13 gate failed null calibration: 8.5% per null generation.
- Second-order improvement has never been tested by a design able to establish it.

Stage 15 is **confirmatory** for the hypotheses listed in `03_HYPOTHESIS_TEST_MATRIX.md`. Everything else is exploratory and is labelled so.

## 1. Claims ladder

| Level | Claim | Required evidence (full list in `07_CLAIM_EVIDENCE_REQUIREMENTS.md`) |
|---|---|---|
| R1 | First-order self-improvement | H1: final truth gain over the start program > 0 and ≥ SESOI, on truth tasks with new salts |
| R2 | Functional inheritance | H4a–c: V beats U, S and E at equal recipient compute, plus H4d functional ablation, plus blinded truth scoring |
| R2T | Transferable inheritance | R2, plus H5 on sealed untouched domains (set A) |
| RS | Improved search process (effect of a **human-designed** intervention, not self-improvement) | H3a–c: main effects of A, B, C on P1 |
| R4 | Sustained multi-cycle first-order improvement (not recursion of the improver) | H2: sustained truth gain from generation 4 to 12 and second-or-later truth-confirmed retains, both above the A0B0C0 baseline and the A/A reference |
| R5 | Transferable improvement capability (one hop) | H6a–c: the learned process state raises the recipient's *improvement rate* on sealed domain set B, against naive, scrambled and yoked states; the D ≥ τ testability rule passes (`10_DONOR_THRESHOLD.md`) |
| R6 | Second-order improvement of a bounded search process (the rung previously called "second-order RSI") | **INSUFFICIENTLY TESTABLE under the current budget** [C4]. It would need R5, H7, H8 (two hop) and H9 (reproduction including two hop) at the sizes in `09` §3: ≈ +96 M runs. In Stage 15 rev3, H8 is estimation-only and **no R6 claim can result from Stage 15**

Lineage records, primitive usage counts, retain counts without truth scoring, code complexity and passing software tests are **never** evidence for any rung.

## 2. Common harness

### 2.1 Equal compute and matched evaluation opportunities [B2, B4]

- Every lineage-generation uses **exactly 1,648 oracle runs**: screen (1+24)×24 = 600, refine (1+6)×64 = 448, validate (1+2)×200 = 600.
- Every cell has, in every generation:
  - **24 proposals;**
  - **6 refine slots;**
  - **2 gated finalists.**
- Interventions may reallocate runs within the 1,648. They may never change the count of proposals, refine slots or finalists.
- If factor B leaves fewer than 6 distinct candidates, the unused refine runs go to the top-ranked distinct candidates in rank order, cycling. The fill rule is frozen code.
- Every run and every opportunity count is ledgered per generation. A deviation is an integrity stop.
- Truth, transfer and ablation scoring are outside the 1,648, identical in procedure across cells, and never visible to the search.

### 2.2 Separating proposal randomness from intervention effects [A5/C3]

1. **Shared base stream.** Tag `stage15|part|rep|gen`, with no condition name. Extra draws needed by an intervention come from a sub-stream (`…|factor`), so the base stream stays aligned.
   - Pre-freeze test: identical configurations under different labels produce byte-identical checkpoints.
2. **Seed-crossed A/A twins.** In the pilot and in Part I, replicates 0–15 also run cells A0B0C0 and A1B1C1 under a second, independent proposal seed (`…|aa`). This estimates proposal-seed variance σ²_seed directly. The cost is 32 extra lineages in Part I.
3. **Mixed model.** The primary analysis treats the intervention as a fixed effect, with replicate (suite draw) and, where crossed, proposal seed within replicate as random effects. A claimed intervention effect must exceed the SESOI and be significant **after** proposal-seed variance is accounted for (SAP §5).
4. **The A/A reference distribution.** The A/A twin differences give a null distribution for "difference caused only by proposal randomness". Every reported between-cell effect is shown next to that distribution's 95% range.
5. **Matched task distributions.** Dev, validation, truth, oracle and library-validation suites are keyed by replicate and are identical across the cells of a replicate.
   - Truth suites use **per-replicate truth salts** (`stage15|truth|rep`), so the inference generalises over truth-task draws [G5].

### 2.3 Truth scoring, label-blind [B17]

- **Truth suite:** per-replicate salt; 25 tasks per stratum; seeds 0–3; 400 runs per program; common random numbers between the programs being compared.
- **Blinding.** The truth scorer receives only program bytes keyed by SHA-256. The mapping from program hash to (cell, replicate, generation) is written to a sealed file. Its hash is committed before scoring starts, and it is opened only after:
  1. all scoring of a part is complete;
  2. the analysis code has passed its synthetic-fixture validation suite.

  Unsealing is a ledger event.
- **Truth-confirmed retain:** paired truth gain of the new incumbent over the previous incumbent > δ = 0.02. δ is fixed; δ ∈ {0.01, 0.03} is reported only as sensitivity.
- **Threshold-free companion:** the truth-score AUC over generations 0–G.

### 2.4 Integrity, ledger and resume

- v1's §7 is retained unchanged: atomic checkpoint, hash-chained append-only ledger, single-writer lock, deterministic re-execution on resume, fail closed.
- Pre-freeze acceptance: 20 smoke runs with random kills must resume with zero divergence and zero duplicates.
- Added: the ledger records the opportunity counts from §2.1 and each unsealing event.

### 2.5 Sealed untouched domains [B1, BLOCKER]

- The registry's five domains (REPAIR, MATH, CAUSAL, SCHED, ROUTE) have all been seen. **None qualifies as untouched.**
- Before freeze, at least **four** new domain generators are needed: two for set A (Part II-T) and two for set B (Part III). Requirements:
  1. specified by their task semantics only;
  2. implemented and unit-tested for correctness (solvability, determinism) on **reference programs that are not CAIN-42 outputs**;
  3. never run with any CAIN-42 search output before the confirmatory runs;
  4. code hash committed in the freeze; the selection of A and B among them made by a recorded random draw at freeze time.
- Preferably someone other than the operator writes the generators. If that is impossible, the deviation is disclosed and the risk is noted in `06`.
- Until the sealed domains exist, **no transfer claim (R2T, R5, R6) is possible.** Stage 15 cannot be frozen with Part II-T or Part III included.
- **rev3:** construction, custody and access rules are specified in `11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md`. The development team (the project owner and the AI system) must not see sealed-domain code, seeds or outputs before the part's unsealing.

### 2.6 Start state and generations

- Even replicates start from greedy; odd replicates start from ucb1.
- There is no task-solution carryover.
- G = 12 in Parts I and II. G = 8 for transplant recipients.

## 3. Part I: search-process factorial, 2×2×2, library off

### Factors

**A: exhaustion escape (targets E1).** After a retain, 12 of the 24 proposals are multi-step mutations (2–4 operators) drawn from the A sub-stream.

**B: behavioural dedup (low prior; Stage 14 contradicted duplicate-waste as a cause).** A candidate whose 24 screen outcomes duplicate the incumbent's, or an earlier candidate's, is skipped at refine. Its slot goes to the next distinct candidate under the §2.1 fill rule.
- **Reviewer option:** drop B. That makes Part I a 2×2 and saves about 3.8 M runs.

**C: gate recalibration (targets E2).** Screening is cut to 19 tasks per stratum, freeing a reserve of 125 runs per generation.
- **The reserve is always spent [B2].** Stage-2 validation runs go to the finalists whose stage-1 lower bound lies in (−0.02, 0]. If there are none, the reserve is split equally between both finalists.
- The retain decision is a two-look group-sequential test, with O'Brien–Fleming α-spending at generation-level family-wise α = 0.05 across the 2 finalists.
- **Pre-freeze null calibration [B3]:** at least 400 identical-program null generations each, with C off and with C on. C passes if the upper limit of the one-sided 95% Clopper–Pearson interval on the per-generation null-retain rate is ≤ 0.05.
- If C fails, it is redesigned and re-reviewed. Nothing about it is tuned silently.
- The C-off result is reported as-is. Stage 13 showed 8.5%, which is why "retain" never stands in for "improvement" in any endpoint.

### Design

- 8 cells, paired by replicate. **n = 82 replicates** (rev3 [C1]; was 48). 82 is the n at which H2, the sustained-improvement test, reaches 0.80 significance power at the preregistered SESOI of 0.01; at 48 it was 0.49. Main effects at n = 82 have significance power > 0.99. See `09` §1.
- Plus the A/A twins from §2.2.

### Endpoints

- **Primary H1, H3a–c:** P1 = paired truth gain of the generation-12 incumbent over the start program.
  - H1 is the grand-mean P1 > 0 (R1).
  - H3a, H3b and H3c are the main effects of A, B and C on P1.
- **Primary H2 (R4, sustained):**
  - P2 = paired truth gain from the generation-4 incumbent to the generation-12 incumbent;
  - Q2 = truth-confirmed second-or-later retains per lineage.

  Both are compared between A1B1C1 and A0B0C0, and each against the A/A reference [H3 generation-0 dominance].
- **Mechanism endpoints (secondary, phase-conditioned, exploratory) [E1, E2, H2-confounder]:**
  - M-A: f1 after the first retain, A1 vs A0;
  - M-C: f3 after the first retain, C1 vs C0;
  - S3: truth false-retain rate per cell [E4];
  - f2 per cell, descriptive [E3];
  - the clone rate and its correlation with available gain [E6].
- **Optional diagnostic D1, oracle gate.** 82 lineages identical to A1B1C1, except that the retain decision uses a separate oracle suite of 1,200 runs per finalist.
  - It sits outside the equal-compute claims and is labelled as an upper bound.
  - If even D1 shows no sustained improvement, gate power is unlikely to be the *only* binding constraint at that oracle resolution (1,200 runs per finalist is not a perfect gate).

## 4. Part II: functional inheritance

### Pool

- 88 **independent** library-learning lineages: A+B+C with library learning on, 12 generations, separate seeds [B6].
- Each pool lineage produces the libraries for exactly one replicate.

### Library cells, per replicate, paired

| Cell | Library | Purpose |
|---|---|---|
| **V** (validated) | Primitives from the pool lineage's retains that pass the **library-validation suite** (`stage15|libval|rep`, disjoint by salt and seed from every truth, oracle, transfer and dev suite) [B5] | Candidate inherited information |
| **U** (selection-matched, unvalidated) | Same pool lineage, same size, operator histogram and depth, drawn from candidates that were proposed and screened but **not** retained [B7]. **rev3 [C7]:** every U primitive must also be behaviourally distinct from every V primitive (overlap rule below) | Separates validation information from on-distribution exposure |
| **S** (scrambled) | Size, histogram and depth matched; behaviourally distinct from every V primitive on the probe set | Syntax and size control. It is not a pure null [H4], so S never earns inheritance credit |
| **E** (empty) | None | Baseline |

- All cells use the A+B+C process, fixed now and independent of Part I's results.
- Recipients run for 12 generations at 1,648 runs per generation on new search-domain tasks (new salts).
- **n = 88 replicates** (SAP §3). The rev3 audit's exact noncentral-t calculation gives 88 for per-test power 0.928; the t-approximation had given 87 (`14_AUDIT_rev3.md` A3).

### Library-overlap rule (rev3 [C7]; fixed before any library is built)

- **Behavioural signature of a primitive:** `core12.expr_probe_vec`, the rank signature of the expression on the first 6 synthetic probe environments. Computing it costs no oracle runs, it never touches suite or truth data, and it is the same function the existing library code uses for deduplication.
- **Distance:** d(u, v) = the fraction of signature positions at which u and v differ (normalised Hamming distance, from 0 to 1).
- **Overlap of a replicate:** O = the fraction of U primitives with min over v ∈ V of d(u, v) ≤ 1/12, meaning at most one of the 12 signature positions differs. (The earlier draft said ≤ 0.05. Because the signature has 12 discrete positions, that admitted only d = 0, which construction already rejects, so the limit was vacuous. Corrected openly in the rev3 audit, `14` A5.)
- **Construction:** U is filled by rejection sampling from the pool lineage's non-retained candidates (rejecting d = 0, an exact behavioural duplicate of any V primitive, in the same way as for S), subject to the size, histogram and depth match.
- **Limits:** exact duplicates = 0 by construction. O ≤ 0.10 for each replicate. A replicate that cannot meet both limits from its pool is flagged **U-INFEASIBLE**. Its V, S and E cells still run, but it is excluded from H4a only (a pre-outcome integrity exclusion; SAP §8).
- **If more than 10% of replicates are U-INFEASIBLE, H4a, and therefore R2, is NOT TESTABLE.**
- **Reporting, before any outcome is unsealed:** a per-replicate table of |V|, |U|, |S|, O, the mean min-distance from U to V and from S to V, and the U-INFEASIBLE flags. It is published with the sealed-map hash.

### Endpoints

- **Primary:** P1, as in Part I.
- **H4a:** V − U > 0. **H4b:** V − S > 0. **H4c:** V − E > 0. All three are required (intersection-union), each at α/3, and the point estimates must be ≥ 0.01 truth gain.
- **H4d, functional ablation (required for R2) [B8]:**
  - For each V final incumbent, every inherited-primitive call is replaced by its matched S twin, and truth is re-scored (zero search compute).
  - The ablation drop must be > 0, with its CI excluding 0.
  - The drop must also exceed that of the identical knockout applied to U incumbents (each U primitive replaced by its S twin).
  - Usage counts are descriptive only [Stage 13 F1 vs Stage 14 L1].
- **H5, Part II-T, transferable inheritance (required for R2T).**
  - V, U, S and E recipients run 8 generations on **sealed domain set A**, with the same libraries.
  - The rules of H4a–c apply, with truth-confirmed retains per lineage and P1 on set A.
- **Compute disclosure [B9].**
  - R2 is a claim **at equal recipient compute**. The pool's 1.70 M runs are reported next to it.
  - Inheritance being *more efficient than repeating the search* may be claimed only if the optional E24 arm (E for 24 generations) runs and V's P1 at generation 12 ≥ E24's P1 at generation 24 − SESOI. Without E24, no efficiency claim is allowed.
- **Interpretation rules:**
  - V ≈ U > E means on-distribution exposure or selection. It is not validated inheritance.
  - U ≈ S > E means operator availability. It is not inheritance.
  - V > U, S, E with a failed ablation means an unexplained benefit. It is not functional inheritance.

## 5. Part III: transplantation (tests of transferable improvement capability)

### Systems and transfer artifact [B10–B13, B18]

- **Source system.**
  - Part I's 82 A1B1C1 lineages, plus 49 top-up A1B1C1 lineages run under identical rules on search domains: 131 donors in total (rev3 [C3]).
  - Top-up lineages are **not** part of the Part I analysis, which avoids changing Part I's n.
- **Process-transfer artifact (rev3: made exact).** θ = `search12.shrink_meta_for_inheritance(meta)` applied to the donor's generation-12 meta state: the Beta tables `op`, `mode_op`, `mode_target`, `mode_feat`, `mode_binop`, `global_feat`, `global_binop` and `prim_credit`, which is empty because Part I has the library off. Factors A and C are fixed rules with **no learned parameters**, so nothing from them is transferred. **Credit from multi-step proposals (proposed default; X12):** candidates produced by factor A's multi-step mutations carry `_op = "multi"`, which is not in `MUT_OPS`. By the existing guard in `search12.propose` (`if op_p not in MUT_OPS: continue`), they therefore add no meta credit. The meta state learns only from single-step proposals.
  - Incumbent programs, task solutions and suite data are excluded.
  - The artifact is serialised, hashed and ledgered.
  - A schema check rejects any field outside the whitelist.
- **Recipient system.** Fresh lineages with the same frozen A+B+C code. They start from the start program on **sealed domain set B** and run for 8 generations at 1,648 runs per generation.
  - The cells differ only in the injected state.
  - **Generation-0 truth scores must be byte-identical across cells for each donor.** This is checked first; failure is an integrity stop.

### Cells, paired by donor

| Cell | Injected state |
|---|---|
| T-learned | The donor's θ_learned |
| T-naive | Default θ_naive |
| T-scrambled | θ_learned with the Beta pairs permuted across keys within each table by an independent, uniformly random **derangement** (no key keeps its own pair), seeded `stage15|scramble|donor|table`. This keeps each table's multiset of pseudo-counts, so the per-table TV from naive is exactly preserved and D approximately (rev3 audit: median |ΔD| = 0.01 on Stage 13 states), while it destroys which operator, target or feature each count belongs to |
| T-yoked | θ_yoked: the donor's own logged update sequence replayed offline with **credit permuted** across generations. Same number and size of updates, credit decoupled from improvement. Zero oracle runs; pre-freeze test that the replay reproduces θ_learned exactly when credit is not permuted |
| T-dose-0.25, T-dose-0.5 | θ_α = θ_naive + α(θ_learned − θ_naive) |
| Hop2-learned, Hop2-naive (**optional, estimation only**) | Fresh recipients on set B under new salts, given the generation-8 state of the T-learned recipient (Hop2-learned) or θ_naive (Hop2-naive) |

- **n = 131 donors** (SAP §3; rev3 [C3]). θ_α for the dose arms interpolates the pseudo-counts: a_α = 1 + α(a − 1) and b_α = 1 + α(b − 1).

### Endpoints

- **Primary (ability to improve, not task score):** IR = truth-confirmed retains per recipient lineage over 8 generations, on set B.
- **Co-primary:** IR_post = truth-confirmed retains after the recipient's first retain, which targets the plateau directly.
- **H6a–c:** T-learned > T-naive, T-scrambled and T-yoked on IR. All three are required, each at α/3, with a point estimate ≥ 0.3.
- **H6d, testability rule (rev3 [C5]; replaces the circular pilot-based τ).** D(θ) = the mean, over the 5 weakness modes, of the total-variation distance between θ's top-level (operator × target) proposal-decision distribution and the naive one. **τ = 0.147**, derived from first principles before any learned state was measured (rule committed in `11ea7d6`). **Status:** mathematically reproducible under its stated convention (independently recomputed as 0.148 by exact asymptotic calculation and 0.147 by multinomial Monte Carlo). **Not empirically validated** and **convention-dependent**: it ranges from 0.11 to 0.20 under alternative detection conventions. Pending external review (X11).
  - Part III is TESTABLE if and only if (i) the median D over all donors is ≥ τ, **and** (ii) the lower 95% Clopper–Pearson bound on the fraction of donors with D ≥ τ is ≥ 0.50.
  - Otherwise Part III (H6a–c, H7, H8) is **NOT TESTABLE**, never a null result.
  - The rule is evaluated on donor states only, before any recipient outcome is unsealed.
  - All donors stay in the primary analysis whatever their D (intention to treat). A D ≥ τ subgroup analysis is exploratory only. Full definition: `10_DONOR_THRESHOLD.md`.
- **H7, dose-response (confirmatory; secondary to R5):** the mean per-donor OLS slope of IR on α ∈ {0, 0.25, 0.5, 1}. It is tested at α_fam, the slope must be ≥ 0.3 retains per unit α, and it is powered at 0.95 at n = 131 (`09` §2).
  - The observational slope on the donor's retain count is secondary only.
- **H8, two-hop (estimation only in rev3).** Hop2-learned − Hop2-naive on IR is reported with its CI. At the preregistered minimum (≥ 50% of the hop-1 minimum, which is 0.15 retains) and n = 131, power is 0.32; 0.80 needs about 362 donors (`09` §2). **H8 is classified INSUFFICIENTLY TESTABLE under the current budget.** No H8 verdict other than descriptive is issued, and the cells are optional (≈ 3.45 M runs).
- **Secondary:** P1 on set B. Recipients' task scores are reported but **cannot** support R5 or R6 on their own.

## 6. Baselines and references

- A0B0C0 (the Stage 13 process) is the baseline.
- The start programs are the zero-improvement reference.
- The A/A twin distribution is the proposal-randomness reference.
- The gate null calibration is the false-retain reference.
- T-naive and T-yoked are the transplant references.

## 7. Thresholds, stopping, exclusions, missing data

The full rules are in SAP §6–§8. In summary:

- α = 0.05 per claim family. Bonferroni across the three confirmatory families (I, II, III) for public claims.
- No interim efficacy or futility analysis. Unsealing happens only after a part is complete.
- **Integrity stops:**
  - hash or ledger divergence;
  - compute or opportunity deviation;
  - A/A identity failure;
  - generation-0 inequality in Part III;
  - gate calibration failure (before freeze).
- **Budget stop:** a part that cannot finish is INCOMPLETE and descriptive only.
- **Exclusions:** before outcomes only, for integrity reasons, with pre-listed replacement seeds. All exclusions are published. There are no outcome-based exclusions.
- **Missing data:** worst-case-for-hypothesis imputation plus complete-case analysis; both must pass. Missingness above 5% in a cell makes the part INCONCLUSIVE.

## 8. Independent reproduction (required for any reproduced claim; R5 in rev3) [I6]

1. A fresh anonymous clone on a different machine runs the offline verifier, including re-execution of at least 50 generations sampled at random by the verifier. All must match byte for byte.
2. **A reproduction run** with new salts for every suite: Part III's core 4 cells (H6a–c), at **n = 103** donors (t-based; conjunctive test at α = 0.05). The two-hop cells are not reproduced, because H8 is estimation-only in rev3.
   - Donors for the reproduction come from new A1B1C1 lineages, which adds ≈ 2.0 M runs under tier R if run.
   - The reproduction must give the same direction and pass the conjunctive rule.
3. **Executed by a different human operator, on a different machine, using only the frozen artifacts and public instructions.** The analysis is run label-blind by that operator. Role, responsibilities, eligibility and custody: `11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md`. **The operator is not yet identified** (blocker X2).
   - A second grant issued by the same operator to the same AI system **is not independent**.
   - If no independent operator is available, no claim can be described as independently reproduced, and INDEPENDENT EXTERNAL REPLICATION stays NOT ESTABLISHED.

## 9. Pre-freeze checklist (all must pass before a freeze commit is proposed)

1. Sealed domains for sets A and B exist (§2.5).
2. Factor A, B and C code, the transplant harness and the yoked replay exist, each with unit tests.
3. A/A identity holds byte for byte.
4. Gate null calibration passes for C (§3).
5. Ledger kill/resume: 20 smoke runs pass.
6. The variance pilot has run on disjoint seeds, and n has been recomputed (upward only). τ is already fixed at 0.147 and is **not** revisited using pilot data.
7. The analysis code has passed its synthetic-fixture validation, including planted effects, planted nulls and planted missingness.
8. The SAP and this document agree, and their hashes are listed.
9. **External review completed** by a reviewer who did not write any version of this proposal or audit, using `12_EXTERNAL_REVIEW_PACKAGE.md`. Their report is published unedited.
10. The independent operator is identified and has accepted the role (`11`).
11. The verdict-rule decision in `13_UNRESOLVED_BLOCKERS.md` X4 (P(SUPPORTED) at the SESOI) has been made by a human.

Failures at any step are preserved, never overwritten.

## 10. Publication

For each part, publish:

- the frozen prereg and grant;
- the ledger and checkpoints;
- the sealed maps and their unsealing records;
- truth, transfer and ablation scores;
- the analysis scripts and validation runs (failures included);
- the verifier and the SHA-256 manifest;
- every exclusion, deviation and incomplete lineage.

Null and inconclusive results are published with the same prominence as positive ones.

## 11. Status

- AGI: NOT ESTABLISHED
- RSI: EXPERIMENTAL
- LEVEL E: NOT ESTABLISHED
- SECOND-ORDER RSI: NOT SUPPORTED
- INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
- Stage 15: UNFROZEN, UNAUTHORIZED.

Open blockers are listed in `13_UNRESOLVED_BLOCKERS.md`.

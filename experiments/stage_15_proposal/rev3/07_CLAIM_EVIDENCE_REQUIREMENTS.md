# Stage 15 rev3: evidence required before any claim

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**UNFROZEN. UNAUTHORIZED.**

**Shared preconditions.** Every claim below also requires all of the following. If any one is missing, the claim is **not permitted**.

- **(P-a)** Frozen prereg plus a human-issued grant, both made before the data existed.
- **(P-b)** An intact ledger with equal compute and equal opportunity counts.
- **(P-c)** Blind truth scoring, with the unsealing logged after completion.
- **(P-d)** Analysis code validated on synthetic fixtures before unsealing.
- **(P-e)** The fresh-anonymous-clone verifier reproduces every number exactly.
- **(P-f)** All failures, exclusions, deviations and partial results are published.
- **(P-g)** Worst-case and complete-case analyses agree.
- **(P-h)** Any claim not independently reproduced (rev3: everything except an R5 reproduced under H9) must carry the words "single preregistered experiment, not independently reproduced".

## The six distinct claim types

| # | Claim type | Rung | Kept separate because |
|---|---|---|---|
| 1 | First-order improvement | R1 (and R4 for multi-cycle) | Improving task programs is not improving the improver |
| 2 | Improved search-process capability | RS (H3a–c) | Factors A, B and C are **human-designed**; a positive effect shows a better human-designed process, not self-improvement |
| 3 | Functional inheritance | R2 / R2T | Reuse of validated content, at equal recipient compute |
| 4 | Transfer of improvement capability | R5 | A learned *process state* raises improvement rate in fresh lineages on sealed domains |
| 5 | Two-hop recursive improvement of improvers | H8 within R6 | The improved improver's own learned state must help a further generation. **rev3: INSUFFICIENTLY TESTABLE under the current budget; no claim possible from Stage 15** |
| 6 | Independent reproduction | H9 | Different human operator, different machine; self-verification never counts |

## Functional inheritance (R2)

**Required:**
- H4a: V > U, the selection-matched unvalidated library.
- H4b: V > S, the scrambled library.
- H4c: V > E, the empty library.

  Each is SUPPORTED at α_fam with a point estimate ≥ 0.01 truth gain, at equal recipient compute, with independent per-replicate libraries.
- **H4d:** functional ablation of inherited primitives lowers truth score, by more than the matched knockout lowers it in U.

**Not sufficient:**
- primitive usage counts;
- "functional rate" metrics like Stage 13 F1;
- V > E alone;
- V > S alone;
- improved retain counts without truth scoring.

**Wording permitted if met:** "functional inheritance supported at equal recipient compute in CAIN-42 search domains (single preregistered experiment, not independently reproduced)". Efficiency over re-search needs E24 as well.

## Transferable inheritance (R2T)

Requires R2 plus H5 on sealed domain set A, where set A satisfies §2.5.

## Sustained multi-cycle first-order improvement (R4)

**Required:**
- H2a: P2, the generation-4 → 12 truth gain, A1B1C1 > A0B0C0, outside the A/A range.
- H2b: Q2, the second-or-later truth-confirmed retains, increase.

**Not sufficient:**
- lineage depth;
- number of retains;
- a cumulative P1 dominated by generation 0;
- self-reported cycles.

**Wording permitted if met:** "sustained multi-cycle first-order improvement". This is **not** RSI of the improver.

## Transferable improvement capability (R5)

rev3 additions: the H6d testability rule (`10` §5) must pass. A reproduced R5 (H9 at n = 103 by the independent operator) may be described as "independently reproduced". Otherwise the (P-h) wording applies.

**Required:**
- H6d, the manipulation check, passes.
- H6a–c: T-learned beats T-naive, T-scrambled and T-yoked on the improvement rate IR, on sealed domain set B.
- Generation-0 recipient scores are identical across cells.

**Not sufficient:**
- higher recipient task score (P1) without higher IR;
- transfer of incumbents or solutions;
- a donor-count correlation.

## Second-order improvement of a bounded search process (R6; the "second-order RSI" rung)

**rev3: INSUFFICIENTLY TESTABLE UNDER THE CURRENT BUDGET.** H8 has power 0.32 at n = 131, and the joint probability of meeting every R6 requirement is about 0.21 (`09` §2). **Stage 15 rev3 cannot produce an R6 claim under any outcome.** The requirements below apply only to a future, redesigned and separately authorised experiment of about +96 M runs.

**Required:**
- R5;
- **H7:** experimental dose-response, with the slope's CI excluding 0;
- **H8:** two-hop persistence, at ≥ 50% of the hop-1 effect;
- **H9:** independent reproduction (in a future R6 design including two hop; rev3's reproduction covers H6a–c only, at n = 103) with new salts and new donors, **run by a different human operator on a different machine**, passing the conjunctive rule.

**Not sufficient:**
- architecture ("improver of the improver" modules);
- lineage records;
- meta-parameter changes;
- passing tests;
- the system's own verification;
- a second grant from the same operator.

**Wording permitted if met:** "second-order improvement of a bounded search process, reproduced independently, on the tested task families".

## Status-line rules

| Line | Rule |
|---|---|
| AGI: NOT ESTABLISHED | **Unchanged by any Stage 15 outcome.** No result in this design bears on AGI |
| RSI: EXPERIMENTAL | Unchanged unless R6 is met. Even then, only the bounded R6 wording above is allowed, never an unqualified "RSI established" |
| LEVEL E: NOT ESTABLISHED | Unchanged by Stage 15. Changing it needs a criterion defined and reviewed separately |
| INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED | Changes only after H9 passes with a different human operator on a different machine |
| SECOND-ORDER RSI: NOT SUPPORTED | May change only if R6 is met in full. With R5 alone it becomes "NOT ESTABLISHED (one-hop transfer of improvement capability observed)" |

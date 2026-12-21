# Stage 15 rev2: evidence required before any claim

**UNFROZEN. UNAUTHORIZED.**

**Shared preconditions.** Every claim below also requires all of the following. If any one is missing, the claim is **not permitted**.

- **(P-a)** Frozen prereg plus a human-issued grant, both made before the data existed.
- **(P-b)** An intact ledger with equal compute and equal opportunity counts.
- **(P-c)** Blind truth scoring, with the unsealing logged after completion.
- **(P-d)** Analysis code validated on synthetic fixtures before unsealing.
- **(P-e)** The fresh-anonymous-clone verifier reproduces every number exactly.
- **(P-f)** All failures, exclusions, deviations and partial results are published.
- **(P-g)** Worst-case and complete-case analyses agree.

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

**Wording permitted if met:** "functional inheritance demonstrated at equal recipient compute in CAIN-42 search domains". Efficiency over re-search needs E24 as well.

## Transferable inheritance (R2T)

Requires R2 plus H5 on sealed domain set A, where set A satisfies §2.5.

## Recursive improvement, first order sustained (R4)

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

**Required:**
- H6d, the manipulation check, passes.
- H6a–c: T-learned beats T-naive, T-scrambled and T-yoked on the improvement rate IR, on sealed domain set B.
- Generation-0 recipient scores are identical across cells.

**Not sufficient:**
- higher recipient task score (P1) without higher IR;
- transfer of incumbents or solutions;
- a donor-count correlation.

## Second-order RSI (R6)

**Required:**
- R5;
- **H7:** experimental dose-response, with the slope's CI excluding 0;
- **H8:** two-hop persistence, at ≥ 50% of the hop-1 effect;
- **H9:** independent reproduction at n = 102 with new salts and new donors, **run by a different human operator on a different machine**, passing the conjunctive rule.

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
| SECOND-ORDER RSI: NOT SUPPORTED | May change only if R6 is met in full. With R5 alone it becomes "NOT ESTABLISHED (one-hop transfer of improvement capability observed)" |

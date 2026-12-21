# Stage 13 step 2: why Stage 12 lineages plateau (EXPLORATORY, not preregistered)

Sources:

- the Stage 12 lineage traces (`stage12_plateau_diag13.py`, which writes `STAGE12_PLATEAU_DIAG13.json`);
- the Stage 11 D1/D2/D3 diagnostics (`experiments/stage_12/diagnostics/`).

This analysis was run before the Stage 13 preregistration was written, and it informed that design.

| Explanation | Evidence | Verdict |
|---|---|---|
| Search exhaustion near a ceiling | Retains concentrate early: S12 Phase A first half 11 vs second half 4; B_LIB_ONLY 15 vs 2; B_FULL 11 vs 3. Stage 11 D1: truly better candidates existed in only 8/32 late generations, and the best available true effect averaged +0.012 | **Main factor** |
| Gate sensitivity / statistical power | Of 81 rejected S12 generations, 39 had a positive validation difference and 32 were near misses (lower bound > −0.01). The median retained effect is about +0.05; the median best rejected effect is 0.00. Stage 11 D1: the gate rejected 4/6 truly better dev-best candidates (MDE ≈ 0.054). Stage 12 H11: power 0.92 at +0.06 | **Contributing.** Small late improvements (≤ 0.02) are below what the gate can detect at this compute |
| Premature rejection of useful candidates | Same evidence as power. Most rejected candidates have a validation effect of about 0 | Minor |
| Excessive semantically similar candidates | About 40% of proposals are clone-rejected in every arm (0.35–0.51) | **Real cost:** compute spent on proposals that cannot win |
| Weakness discovery fails to find different weaknesses | 4.8 distinct diagnosed weaknesses per S12 lineage; consecutive repeats 0.21; 14/15 retains were on a new weakness | **Not the bottleneck any more** (it was in Stage 11: 64/64 coverage) |
| Insufficient compositional invention | 15/15 S12 retains are structural; 38/38 inherited primitive references in finals were functional | Not limiting what is retained; it may limit the reachable space |
| Insufficient transfer between domains | Inheritance arms had 0/48 zero-cycle lineages vs 4/24 without inheritance, so inherited knowledge helps the first cycle. Second cycles: B_FULL 2/12, META 4/12, LIB 5/12, PLACEBO 5/12, NONE 1/12 each | **Mixed.** Inheritance mainly speeds the first cycle |
| Inadequate mechanisms for improving the improvement process | The adaptive vs frozen process without inheritance (B_NONE_ADAPT vs B_NONE_FROZEN) differed by 0.00 cycles in Stage 12 | Within-lineage adaptation showed no effect over 6 generations |

## Design consequences (Stage 13, fixed before any confirmatory run)

1. **Uniform library-learning ability in every Phase B arm.** In Stage 12 only B_NONE_ADAPT could learn a library;
   B_META_ONLY and B_NONE_FROZEN could not. That confounded inheritance with capability.
2. **An uncontaminated scrambled placebo.** It replaces Stage 12's B_PLACEBO, which inherited RAND12's validated library.
3. **Longer Phase B lineages:** 8 generations instead of 6. Exhaustion means later cycles are rare, so more
   generations are needed to observe them.
4. **A strict successful-cycle endpoint with untouched-test confirmation of every cycle**, rather than raw retains.
5. **32 paired lineages** (power analysis in the preregistration).

The search engine is kept unchanged from Stage 12 (`src/search12.py`), so Stage 13 tests inheritance on the system
that exists. It does not introduce a new engine.

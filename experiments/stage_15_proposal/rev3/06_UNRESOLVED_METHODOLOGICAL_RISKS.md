# Stage 15 rev3: unresolved methodological risks

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**UNFROZEN. UNAUTHORIZED.**

The redesign does not remove the risks below. Each one has a severity rating, a mitigation (where one exists), and what happens to the claims if the risk materialises.

| # | Risk | Severity | Mitigation in rev2 | Residual effect on claims |
|---|---|---|---|---|
| U1 | **No untouched domains exist.** All five registry domains have been seen | BLOCKER for R2T, R5, R6 | Sealed new generators, written without CAIN-42 exposure (§2.5) | If the operator writes them, "untouched" rests on process discipline alone. Disclosed; a reviewer may judge it insufficient **rev3:** custody plan in `11` §3; still OPEN (X1). |
| U2 | **No independent operator is identified** for the reproduction | BLOCKER for R6 | §8 requires a different human and a different machine | Without one, R6 is impossible by design **rev3:** role defined in `11` §2; still OPEN (X2). R6 is out of scope anyway (H8 insufficiently testable). |
| U3 | **This review is a self-review** by the system that designed v1 and ran Stages 13 and 14 | MAJOR | Disclosed in `00_STATUS.md`. A human reviewer is required before freeze | Blind spots shared by author and reviewer may remain **rev3:** the external review package `12` is prepared; review still OPEN (X3). |
| U4 | **The factor C sequential test is not yet shown to control error** under the always-spend reserve rule | MAJOR | Pre-freeze generation-level null calibration with n ≥ 400 and a 5% upper bound | If C cannot be calibrated, H3c is untestable and C1 cells are dropped or redesigned (re-review) **rev3:** unchanged, OPEN (X6). |
| U5 | **The baseline gate (C off) is miscalibrated** (Stage 13: 8.5%) | MAJOR | No endpoint uses raw retains. Truth confirmation everywhere | Cell comparisons involving C0 measure "with a leaky gate". That is the realistic baseline, but it is not a clean one |
| U6 | **Variance proxies**: Stage 14 SDs come from G = 8, library-on condition C, search domains and the confirm suite | MAJOR | Pilot with an upper-80% SD bound; n may only go up | Sealed-domain variance is unknown until Part III runs, because the pilot cannot use the sealed domains without exposing them. Part III could be under-powered. Then the expected outcome is INCONCLUSIVE, not a false claim **rev3:** Part I raised to 82. If the SD is 1.25×, about 128 are needed (X5). |
| U7 | **The truth suite is noisy** (400 runs). Truth-confirmed retains misclassify | MODERATE | δ sensitivity, AUC companion, per-replicate salts | Misclassification is symmetric across cells and should bias effects toward 0. It reduces power |
| U8 | **Part III state may not be meaningful.** Stage 13's meta arms showed no learning advantage | MAJOR | H6d manipulation check → NOT TESTABLE | A likely outcome is that Part III cannot be tested. That outcome is informative and is reported as such **rev3:** τ = 0.147 testability rule (`10`). Stage 13 analogues all exceed τ (median D 0.28), so the dominant risk is a state that changes without helping, not one that does not change. |
| U9 | **The yoked replay assumes the process update is a function of logged outcomes only** | MODERATE | Pre-freeze exact-reproduction test of θ_learned without permutation | If the update has hidden inputs, T-yoked is not a valid control, and H6c and R5 are NOT TESTABLE |
| U10 | **Transplant compatibility.** Recipients use the same A+B+C code as donors | MODERATE | — | R5 and R6 would hold only for same-architecture recipients. No claim about other systems |
| U11 | **The scrambled controls are not pure nulls** (Stage 14 H4: placebo primitives are often functional) | MODERATE | U added. S is a size and syntax control only, and never earns credit | Under-detection of V − S is possible. The conjunctive rule makes R2 conservative |
| U12 | **Library validation leakage across suites** through shared task generators | MODERATE | Disjoint salts and seeds for libval and truth; a hash check of suite contents | The generators are shared by design. Leakage of generator-level regularities cannot be excluded, and H5 (transfer to set A) is the guard |
| U13 | **Lineage overlap between Parts I and III**: 48 donors are Part I lineages | MINOR | Bonferroni without assuming independence; sensitivity on top-up donors only | Small |
| U14 | **Clustered bootstrap with ≈ 48–130 clusters** is approximate; the mixed model may be misspecified | MINOR | Two methods must agree, otherwise INCONCLUSIVE | Conservative |
| U15 | **Budget size** (≈ 57 M runs, ~17–19× Stage 13) | MAJOR (practical) | Tiered options. Parts are dropped, never n | Partial programmes leave higher rungs NOT TESTED **rev3:** Part I alone is 21.45 M runs with scoring; the full programme is 56.64 M (`05`). |
| U16 | **Operator and AI-agent effects.** The same AI system implements, runs and analyses | MAJOR | Freeze before data, sealed maps, a fresh-clone verifier, an external reproduction | Self-certification is not independent verification. Only H9 addresses this |
| U17 | **Construct validity of "ability to improve".** IR counts truth-confirmed retains within one search architecture | MODERATE | Two-hop and dose requirements; IR_post | Even a full R6 pass would show second-order improvement *of this bounded search system on these task families*, not general RSI. No AGI implication |
| U18 | **Engineering defects** in the large amount of new code | MAJOR | Unit tests, smoke tests, A/A identity, analysis validation, the verifier | A bug found after unsealing makes the affected verdicts INCONCLUSIVE (SAP §8) |

## New risks in rev3

| # | Risk | Severity | Mitigation | Residual effect |
|---|---|---|---|---|
| U19 | **P(SUPPORTED) is capped near 0.5 at the SESOI** by the point-estimate rule (`09` §4) | MAJOR | Human decision X4 | Real effects near the SESOI will often be labelled TRIVIAL or INCONCLUSIVE |
| U20 | **D measures only the top-level decision.** Learned feature and binop tables can change behaviour that D misses | MODERATE | Lower-level tables reported descriptively | The NOT TESTABLE rule may pass states whose main change is elsewhere, or fail states whose change is only at the lower level |
| U21 | **U-INFEASIBLE replicates** (the pool has too few distinct non-retained candidates) shrink H4a's n | MODERATE | Pre-outcome flag; more than 10% flagged → H4a NOT TESTABLE | H4a power falls with each flagged replicate |
| U22 | **Custody relies on people** (DA, IO) recruited by the project owner | MODERATE | Encryption, hash commitments, public beacon, breach rule (`11`) | Independence from the project is weaker than independence from the code |
| U23 | **Hop-2 variance unknown.** H8 power assumes the same SD as hop 1 | MINOR (H8 is estimation-only) | — | The H8 CI may be wider than planned |

## Expected-outcome note (stated before any data)

These are **hypotheses, not findings**. They must not influence data collection, exclusion, analysis or verdict assignment, which are governed only by the frozen SAP. They are recorded so that hindsight cannot reframe the results.

Given Stage 13 and Stage 14, the most probable outcomes are:

- R1 SUPPORTED;
- H3a and H3c TRIVIAL or INCONCLUSIVE;
- R2 NO EFFECT or INCONCLUSIVE;
- Part III NOT TESTABLE or NO EFFECT.

This is written down so that a null result cannot later be presented as a surprise, and a positive result cannot be presented as expected.

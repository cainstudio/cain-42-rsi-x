# Stage 15 rev2: resource budget

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**UNFROZEN. UNAUTHORIZED.** All figures come from `python3 -I power15.py`, which does arithmetic only. Units are oracle runs: search compute at 1,648 runs per lineage-generation.

## Line items

| Tier | Item | Runs (M) |
|---|---|---|
| 0 (pre-freeze) | Variance pilot: 16 disjoint replicates × 8 cells + A/A twins of 000 and ABC (160 lineages × 12 generations) | 3.16 |
| 0 | Gate null calibration: 400 null generations × {C off, C on} | 1.32 |
| 0 | Ledger kill/resume: 20 smoke runs | 0.79 |
| **0 subtotal** | | **5.27** |
| A | Part I factorial: 8 × 48 × 12 | 7.59 |
| A | Part I seed-crossed A/A twins: replicates 0–15 × {000, ABC} | 0.63 |
| A | Part III donor top-up: 82 A1B1C1 lineages | 1.62 |
| A | Part III recipients: learned, naive, scrambled, yoked × 130 × 8 | 6.86 |
| A | Part III dose arms: α = 0.25, 0.5 × 130 × 8 | 3.43 |
| A | Part III two-hop: 2 cells × 130 × 8 | 3.43 |
| **A subtotal** (Parts I and III) | | **23.56** |
| B | Part II library pool: 86 independent lineages × 12 | 1.70 |
| B | Part II recipients: V, U, S, E × 86 × 12 | 6.80 |
| B | Part II-T transfer recipients: V, U, S, E × 86 × 8 (set A) | 4.54 |
| **B subtotal** (Part II) | | **13.04** |
| R | Reproduction donors: 102 new A1B1C1 lineages × 12 | 2.02 |
| R | Reproduction: Part III core + two-hop, 6 cells × 102 × 8 | 8.07 |
| **R subtotal** (independent operator) | | **10.09** |
| opt | D1 oracle-gate diagnostic | 2.33 |
| opt | E24 compute-amortisation arm | 1.90 |
| **Required total** (0 + A + B + R) | | **51.96** |
| With truth, transfer and ablation scoring (≈ +10%) | | **≈ 57** |

For scale: Stage 13 used 3.0 M runs (2,998,272). Recalculated in `audit15_review.py`: 51.96 M = 17.3× (search only), 57.15 M = 19.1× (with scoring). The required total is about **17–19× Stage 13**.

## Wall-clock estimate

- Stage 13 processed about 3.0 M runs in roughly 53 minutes of active runtime on 6 workers (two segments in the console logs). That is about 3.4 M runs per hour on this host.
- At that rate, 57 M runs take about 17 hours. Run costs vary by domain, and the sealed domains are untested, so plan with a **2× margin: about 1.4–1.5 days** (audit recomputation: 52.9 active minutes in Stage 13 → 3.40 M runs/h → 16.8 h, 1.40 days with 2× margin; order-of-magnitude only) on the current 6-core host, excluding the pre-freeze engineering work.
- The reproduction (tier R) runs on a **different machine under a different operator**. Its wall clock depends on that host.

## Engineering work before tier 0 (not compute)

1. At least four sealed domain generators, preferably written by someone other than the operator.
2. Code for factors A, B and C, including C's sequential test and the reserve spending rule.
3. The fill rule and the opportunity ledger.
4. The library pool together with the V, U and S builders, the libval suite and the knockout tool.
5. The transplant harness, the state whitelist schema, the yoked replay and the θ_α interpolation.
6. Blind truth scoring with a sealed map.
7. The analysis code, its synthetic-fixture validation, and the verifier extensions.

None of this exists yet, apart from the Stage 14 pieces listed in v1 §12.

## Options if the budget is smaller

These follow v1's rule: **drop parts, never shrink n or inflate the SESOI.**

| Option | Runs (M, incl. tier 0 + scoring) | Claims still reachable | Claims lost |
|---|---|---|---|
| Full (0 + A + B + R) | ≈ 57 | R1, R2, R2T, R4, R5, R6 | — |
| Without reproduction (0 + A + B) | ≈ 46 | R1, R2, R2T, R4, R5 | **R6** (never claimable without independent reproduction) |
| Parts I + III only (0 + A) | ≈ 32 | R1, R4, R5 | R2, R2T, R6 |
| Part I only (0 + Part I lines) | ≈ 15 | R1, R4; resolves E1 and E2 directionally | R2, R2T, R5, R6 |
| Drop factor B (any option above) | saves ≈ 3.8 | unchanged (B tests a low-prior hypothesis) | H3b |

**Recommendation for the reviewer:** start with **Part I only**.

- It needs no sealed domains, so blocker B1 does not apply.
- It resolves the gate and exhaustion question that limits everything downstream.
- It builds and tests the harness, the gate and the ledger at about a quarter of the cost.
- The Part III donor pool can be grown from its A1B1C1 cell later.

This is a recommendation. It is not a decision.

# Stage 15 rev3: resource budget

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

**Source.** `python3 -I power15_rev3.py`, recorded in `power15_rev3_output.json`. Units are oracle search runs at 1,648 per lineage-generation. Truth, transfer and ablation scoring are estimated at +10%.

## Line items

| Tier | Item | Runs (M) |
|---|---|---|
| 0 | Variance pilot: 160 lineages × 12 | 3.16 |
| 0 | Gate null calibration: 400 null generations × {C off, C on} | 1.32 |
| 0 | Ledger kill/resume smoke: 20 runs | 0.79 |
| 0 | Practice-domain integration runs: 32 × 12 (public practice domain, no sealed data) — **new in rev3** | 0.63 |
| **0 subtotal** | | **5.90** |
| I | Part I factorial: 8 × **82** × 12 (rev2: 48) | 12.97 |
| I | Part I A/A seed twins: 16 replicates × 2 cells × 12 | 0.63 |
| **I subtotal** | | **13.60** |
| III | Donor top-up: (131 − 82) × 12 | 0.97 |
| III | Recipients: learned, naive, scrambled, yoked × 131 × 8 | 6.91 |
| III | Dose arms: α = 0.25, 0.5 × 131 × 8 | 3.45 |
| **III subtotal** | | **11.33** |
| II | Library pool: 88 × 12 | 1.74 |
| II | Recipients: V, U, S, E × 88 × 12 | 6.96 |
| II | II-T transfer recipients: V, U, S, E × 88 × 8 | 4.64 |
| **II subtotal** | | **13.34** |
| R | Reproduction donors: 103 × 12 | 2.04 |
| R | Reproduction of R5 core: 4 × 103 × 8 | 5.43 |
| **R subtotal** | | **7.47** |
| opt | Two-hop, estimation only: 2 × 131 × 8 | 3.45 |
| opt | D1 oracle-gate diagnostic at n = 82 | 3.98 |
| opt | E24 compute-amortisation arm: 48 × 24 | 1.90 |

## Initial experiment vs full programme

| | Tiers | Search runs | With scoring | × Stage 13 (2,998,272) | Runtime, no margin / 2× margin (3.40 M runs/h) |
|---|---|---|---|---|---|
| **Initial experiment: Part I only** | 0 + I | **19.50 M** | **21.45 M** | 7.2× | 6.3 h / ≈ 0.5 day |
| **Full three-part programme** (required tiers) | 0 + I + III + II + R | **51.64 M** | **56.80 M** | 18.9× | 16.7 h / ≈ 1.4 days |
| Full programme + all optional items | + opt | 60.97 M | 67.07 M | 22.4× | 19.7 h / ≈ 1.6 days |
| An R6-testable programme (not proposed) | full + R6 redesign | ≈ +96 M on top of the full programme | | | |

## Changes from rev2

| Change | Search runs (M) |
|---|---|
| Part I 48 → 82 | +5.38 |
| Donor top-up smaller (Part I supplies 82 donors) | −0.65 |
| n: Part II 86 → 88, Part III 130 → 131 | ≈ +0.38 |
| Two-hop moved to optional (H8 insufficiently testable) | −3.43 |
| Reproduction: two-hop removed, n 102 → 103 | −2.62 |
| Practice-domain runs added | +0.63 |
| **Net, required tiers** | **51.96 → 51.64** |

**Runtime caveats.**
- The rate comes from Stage 13 on the current 6-core host and includes Stage 13's own scoring and overhead. The sealed domains are untimed.
- Parts II-T, III and the reproduction run on the **independent operator's machine** (`11`), so their wall-clock time depends on that host.
- Pre-freeze engineering (X7) and the human recruitment steps (X1–X3) are not included in these figures and will take far longer than the compute.

**Recommendation (unchanged from rev2):** authorise Part I first. It does not depend on sealed domains, an operator or the transplant harness. This is a recommendation, not a decision.

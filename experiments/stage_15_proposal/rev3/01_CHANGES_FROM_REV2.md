# Stage 15: changes from rev2 to rev3

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

rev2 (`../rev2/`) is preserved unedited. Its audit (`../rev2/08_AUDIT_2026-12-22.md`) listed corrections C1–C10 as required before freeze. The table below records what rev3 did with each one.

| Audit item | rev3 action | Where |
|---|---|---|
| C1: H2 power 0.51 at n = 48 | **Part I raised to n = 82** (significance power 0.81 at the SESOI; TOST power under the null 0.74). Cost +5.38 M runs. The SESOI is unchanged | `02` §3, `09` §1 |
| C2: the "1.5× SD" claim at n = 48 | Superseded by n = 82. The variance risk is restated in X5 | `09` §1 |
| C3: t-based n one higher | **n = 88 / 131 / 103** (Part II corrected from 87 to 88 by the rev3 audit, `14` A3) | `02` §4, §5, §8; `09` §3 |
| C4: H8 power 0.31; H7 not powered | **H7 powered** (0.95 at n = 131). **H8 recomputed** (0.32; 0.80 needs 362 donors) and **classified INSUFFICIENTLY TESTABLE under the current budget**: estimation-only, optional cells. **R6 is out of scope for Stage 15** (would need about +96 M runs) | `02` §1, §5; `03`; `07`; `09` §2 |
| C5: τ undefined and circular | **D(θ) defined exactly. τ = 0.147 derived from first principles. Rule committed (11ea7d6) before any learned state was measured.** The proposed 0.10 is rejected (40% lifetime detectability). The NOT TESTABLE rule is fixed | `10`; `02` §5 |
| C6: seed twins in 2 of 8 cells | Not changed. Disclosed. Question Q5 to the external reviewer | `13` X9 |
| C7: U not required to differ from V | **Overlap metric, ≤ 0.05 distance, ≤ 10% overlap limit, U-INFEASIBLE rule and pre-unsealing report** | `02` §4 |
| C8: sealed domains | **Custody plan written.** Still OPEN | `11`, `13` X1 |
| C9: independent operator | **Role, responsibilities and eligibility written.** No operator identified. Still OPEN | `11`, `13` X2 |
| C10: no independent review | **External review package prepared.** Still OPEN | `12`, `13` X3 |

**New in rev3:**
- **X4.** P(SUPPORTED) at the SESOI is capped near 0.5 by the point-estimate rule. It needs a human decision (`09` §4).
- **Process-transfer artifact made exact.** θ = `shrink_meta_for_inheritance(meta)`. Factors A and C have no learned parameters, and T-scrambled is redefined on the Beta tables.
- **Planning label added:** INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET.
- **Public practice domain** added for integration testing, so the development team never needs sealed data.
- **Reproduction scope** reduced to H6a–c (R5).

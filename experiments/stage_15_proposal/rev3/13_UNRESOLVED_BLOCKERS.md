# Stage 15 rev3: unresolved blockers

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Stage 15 cannot be frozen while any **BLOCKER** below is open.

| ID | Blocker | Type | Status | What closes it | Who |
|---|---|---|---|---|---|
| X1 | **Sealed domains do not exist** (all 5 registry domains have been seen) | BLOCKER for Part II-T, Part III and the reproduction | OPEN | An independent domain author builds at least 4 generators under the `11` §3 custody process; the hash is committed | Project owner recruits the DA |
| X2 | **No independent operator** | BLOCKER for the reproduction (H9) and for any "independently reproduced" wording | OPEN | A named or pseudonymous IO accepts the `11` §2 role in writing, publishes their public key and COI statement, and provisions a separate machine | Project owner recruits the IO |
| X3 | **No external review** | BLOCKER for any freeze | OPEN | A reviewer outside the authoring team completes the `12` package; the report is published unedited; the protocol is revised accordingly | Project owner recruits the ER |
| X4 | **P(SUPPORTED) at the SESOI is about 0.5** (about 0.25 for 3-way conjunctions), because SUPPORTED also requires a point estimate ≥ SESOI | BLOCKER (verdict-rule decision) | OPEN, new in rev3 | A human chooses option A, B or C in `09` §4 before freeze. The choice is recorded in the prereg | Project owner, informed by the ER |
| X5 | **Variance proxies** come from Stage 14 (G = 8, library on, confirm suite) | MAJOR | Mitigated by the pilot rule | The pilot runs on disjoint seeds before freeze; n is recomputed upward only. If the SD is about 1.25×, Part I needs about 128 replicates | DT, before freeze |
| X6 | **Factor C sequential test** not yet shown to control the per-generation false-retain rate under always-spend | BLOCKER for H3c | OPEN | Pre-freeze null calibration: ≥ 400 null generations, one-sided 95% CP upper bound ≤ 0.05 | DT |
| X7 | **New code not implemented**: factors A, B, C; fill rule; library builders and overlap; transplant harness and yoked replay; θ_α; blind scoring; analysis code | BLOCKER | OPEN | Implementation, unit tests, A/A identity, exact yoked-replay reproduction, analysis validation on synthetic fixtures | DT |
| X8 | **H8 (two hop) and therefore R6 are INSUFFICIENTLY TESTABLE** under the current budget | Scope limitation, not a blocker | ACCEPTED in rev3 | Only by a budget increase of about +96 M runs (`09` §2) and a redesign approved by a human | Project owner |
| X9 | **Seed twins in only 2 of 8 Part I cells** (rev2 C6) | MINOR | Disclosed | The ER answers Q5. Optionally twin all 8 cells (+1.9 M runs) | ER and owner |
| X10 | **Budget authorisation**: Part I alone is 21.45 M runs; the full programme is 56.80 M | Decision | OPEN | A human authorises a tier (`05`) | Project owner |
| X11 | **τ = 0.147 is convention-dependent and not empirically validated** (0.11–0.20 under alternative conventions; `10` §6) | MAJOR (Part III testability) | OPEN, PROPOSED value kept | The external reviewer answers Q8; a human confirms the convention before freeze | ER and owner |
| X12 | **Credit from multi-step proposals**: the proposed default gives them no meta credit (`02` §5) | MINOR (design decision) | OPEN | A human confirms or changes it before implementation | Owner |
| X13 | **Library-overlap signature is coarse** (12 discrete probe positions). Near-duplicates were redefined as ≤ 1 differing position after the vacuous ≤ 0.05 rule was found | MODERATE | Corrected openly (`14` A5); adequacy OPEN | The external reviewer answers Q9 | ER |

**Resolved in rev3** (details in `01_CHANGES_FROM_REV2.md`):
- C1: Part I raised to n = 82.
- C2: superseded by C1.
- C3: n raised to 88 (Part II), 131 (Part III) and 103 (reproduction).
- C4: H7 powered; H8 classified as insufficiently testable.
- C5: τ defined as 0.147, without circularity. Its convention-dependence is still open (X11).
- C7: library-overlap rule added.

**Not authorised by any of this:** freeze, grant, or experiment. No Stage 15 experiment may begin without explicit human approval.

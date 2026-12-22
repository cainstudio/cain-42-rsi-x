# Stage 15 rev4: blocker register

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words used in every rev4 document:

| Word | Meaning |
|---|---|
| **VERIFIED** | Re-computed or tested in rev4, with a recorded output that the rev4 verifier reproduces. Says nothing about whether any Stage 15 hypothesis is true |
| **PROPOSED** | A design choice or value written down for human decision. Not adopted |
| **OPEN** | Not resolved. Blocks freeze where marked BLOCKER |
| **NOT TESTABLE** | Cannot be tested under the current design and budget |
| **NOT AUTHORIZED** | No freeze, grant, pilot run or experiment run has been authorized |

Original IDs X1–X13 are kept from rev3 (`../rev3/13_UNRESOLVED_BLOCKERS.md`). X14–X16 are new in rev4 and come from the independent statistical audit. The machine-readable copy is `STAGE15_REV4_RECORD.json`; the rev4 verifier checks that the two agree.

**No blocker was closed in rev4.**

## Register

| ID | Blocker | Type | Status | rev4 work and evidence | What would close it | Who |
|---|---|---|---|---|---|---|
| X1 | Sealed evaluation domains do not exist | BLOCKER | OPEN | Custody mechanism built and tested with a TEST-ONLY synthetic domain: `custody15.py`, `test_custody15_output.json`, 31/31 tests (VERIFIED). Deployment procedure PROPOSED in `STAGE15_SEALED_DOMAIN_CUSTODY.md`. No real domain was generated, so the development system has seen no sealed content | An independent domain author generates at least 4 domains on a custodian host outside the development system's control; commitments are published; the operator signs the custody record | Independent operator (X2) and a domain author |
| X2 | No independent human operator | BLOCKER | OPEN | Requirements, authority and records written (`STAGE15_OPERATOR_REQUIREMENTS.md`, PROPOSED). **No independent operator has been identified.** No identity or signature was created | A person meeting §1 of the requirements accepts in writing, publishes a public key and conflict-of-interest statement, and signs the first review record | Project owner |
| X3 | No external scientific review | BLOCKER | OPEN | Review package assembled (`STAGE15_EXTERNAL_REVIEW_PACKAGE.md`). The review log is empty: **no external human has reviewed it** | A qualified reviewer who did not author the proposal completes the package; questions, objections, responses and disagreements are recorded unedited | Project owner recruits; reviewer |
| X4 | Meaning of SUPPORTED not decided | BLOCKER | OPEN | Rules A, B, C-strict and C-lenient compared at 0, 0.5, 1.0, 1.25 and 1.5 × SESOI (`decision_rules15_rev4_output.json`, VERIFIED numbers). No rule chosen | The independent operator records a choice before preregistration, informed by the external reviewer | Operator |
| X5 | Variance proxies from Stage 14 | MAJOR | OPEN | Inputs re-derived from raw Stage 14 rows (VERIFIED: 0.0254, 0.0238, 0.878). The retain SD under Stage 15's own δ = 0.02 rule is ≤ 0.568, so 0.878 is conservative. The pilot rule keeps type I error (VERIFIED by simulation), but with a 20-replicate pilot n exceeds the 1.25×-SD cap in 29% of cases even at the proxy SD; the pilot must have ≥ 40 replicates (PROPOSED, `STAGE15_PILOT_PROTOCOL.md`) | Pilot run (needs authorization), n recomputed upward only | Operator authorizes the pilot |
| X6 | Gate false-retain rate not demonstrated | BLOCKER | OPEN | Calibration protocol PROPOSED (`STAGE15_GATE_CALIBRATION_PROTOCOL.md`). rev3's acceptance rule (naive Clopper–Pearson over 400 generations) is invalid when generations cluster in lineages: it accepts a gate with a true 5% rate up to 12.4% of the time (VERIFIED, `gate_calibration15_rev4_output.json`). Calibration not run (NOT AUTHORIZED) | Calibration run under the protocol; design-effect-adjusted or one-per-lineage bound ≤ 0.05; false-reject rate reported | Operator authorizes; development team runs |
| X7 | New code not implemented | BLOCKER | OPEN | 12 component contracts with tests written first (`x7_contracts15.py`, `test_x7_contracts15_output.json`): 12/12 stop safely when called; **0/12 implemented** | Each component implemented in new files and passing its contract test, A/A identity, yoked-replay reproduction and synthetic-fixture validation | Development team, after authorization |
| X8 | H8 two-hop, and therefore R6 and any second-order claim | Scope limit | NOT TESTABLE | Independently recomputed: power 0.321 at 131 donors; 361 donors needed for 0.8 (VERIFIED). INSUFFICIENTLY TESTABLE UNDER CURRENT BUDGET | Only a budget increase and a redesign approved by a human | Project owner |
| X9 | Seed twins in only 2 of 8 Part I cells | MINOR | OPEN | Unchanged from rev3 | External reviewer answers the question in the package | Reviewer, owner |
| X10 | Budget tier not authorized | Decision | OPEN | Unchanged (Part I 21.45 M; full programme 56.80 M runs). rev4 adds a pilot estimate (`STAGE15_PILOT_PROTOCOL.md`) | A human authorizes a tier | Project owner |
| X11 | τ = 0.147 is convention-dependent | MAJOR | OPEN | τ kept PROPOSED. Sensitivity (VERIFIED, `threshold_sensitivity15_rev4_output.json`): 0.11–0.22 across non-concentrated conventions; if donors learn from half as many credit events, the rule passes at 0.147 but fails at a stratified 0.202. Prespecified NOT TESTABLE outcome written (`STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md` §1) | Operator confirms the convention before any Stage 15 donor state is measured | Operator, reviewer |
| X12 | Credit from multi-step mutations | MINOR | OPEN | Zero, fractional and verified-causal credit compared; zero credit recommended (PROPOSED) for its clean causal attribution, with its cost (up to half of post-retain credit events lost) stated | Independent approval before implementation | Operator |
| X13 | Library-overlap signature too coarse | MODERATE | OPEN | On the 762 real Stage 13 primitives the 12-position rule's matches are 32.9% functionally different and it separates 20.4% of functional duplicates (VERIFIED, `signature15_rev4_output.json`). A 32-probe rank signature lowers these to 18.1% and 3.1% (PROPOSED). rev3 and earlier results unchanged | Operator approves a signature; reviewer comments | Operator, reviewer |
| X14 | Multiplicity: stated scope of control does not match the allocation (new) | MAJOR | OPEN | Eight claim families each use α_fam = 0.0167. Under the global null, P(any false directional claim) ≈ 0.041; under a least-favourable configuration the bound is 0.067 (VERIFIED, `stat_audit15_rev4_output.json`) | Operator chooses: declare per-family control, split α within parts, or a gatekeeping order | Operator, reviewer |
| X15 | Worst-case missing-data rule removes power (new) | MAJOR | OPEN | With both worst-case imputation and complete-case required, H2a power falls from 0.80 to 0.65 / 0.47 / 0.20 at 1.25% / 2.5% / 5% missing (VERIFIED) | Operator chooses: keep, or a prespecified tipping-point (δ-adjusted) analysis | Operator, reviewer |
| X16 | H2b and H5 underpowered at the planned n (new) | MAJOR | OPEN | H2b power 0.649 at n = 82 (107 needed); R4 = H2a ∧ H2b 0.53–0.65; H5 joint 0.569 at n = 88 (VERIFIED) | Raise n, or demote H2b and H5 to secondary before freeze | Operator |

## Readiness

| Question | Answer |
|---|---|
| Is the pilot ready for separate authorization? | **No.** The pilot exercises code that does not exist yet (X7), and its variance and calibration outputs must be released to an independent operator (X2). |
| Is the confirmatory experiment ready for preregistration? | **No.** X1, X2, X3, X4, X6 and X7 are open BLOCKERS, and X14–X16 need decisions. |
| Has any experiment, pilot, freeze or grant happened? | **No.** NOT AUTHORIZED. |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

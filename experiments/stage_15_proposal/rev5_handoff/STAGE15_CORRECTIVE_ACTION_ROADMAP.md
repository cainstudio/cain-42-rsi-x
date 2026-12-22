# CAIN-42 Stage 15: corrective action roadmap

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (as defined in `STAGE15_EXTERNAL_REVIEW_HANDOFF.md` §9).

**Principle.** Most remaining blockers cannot be solved by writing more code or more internal audits. They need independent human judgment, new data, people who do not exist in the project yet, or compute that has not been authorized. The roadmap says which.

Kinds of action: **H** independent human judgment or a person; **M** methodological change to the protocol; **D** new data (pilot, calibration, sealed domains); **C** additional compute; **K** code.

## Gates

| Gate | Meaning |
|---|---|
| G0 | Must resolve before external review |
| G1 | Must resolve before pilot authorization |
| G2 | Must resolve before preregistration |
| G3 | Must resolve before confirmatory execution |
| G∞ | Cannot be resolved within the current budget |

**G0 is empty.** Nothing must be fixed before a human reviewer sees the package. The open problems are what the reviewer should examine, and fixing them first would mean the authors deciding alone what the reviewer is meant to judge.

## Classification (every blocker appears once, at the earliest gate it blocks)

| ID | Issue | Gate | Kind | What resolves it | Can more code alone resolve it? |
|---|---|---|---|---|---|
| X3 | No external scientific review | G1 | H | A qualified non-author reviews the handoff; report and responses published | No |
| X2 | No independent operator | G1 | H | A qualifying person accepts, publishes key and conflict statement | No |
| X7 | 0 of 12 components implemented | G1 | K | Implementation in new files passing the contract tests written in rev4; needs separate authorization to write code | Yes (this one only), after authorization |
| X15 | Missing-data rule | G1 | M, H | Operator decision D6, informed by the reviewer (Q7); also governs the pilot's integrity criteria | No |
| X16 | H2b and H5 underpowered | G1 | M, H, C | Operator decision D7: raise n (+3.96 M runs for H2b) or demote; the pilot SD can only raise n | No |
| X10 | Budget tier not authorized | G1 | H | A human authorizes the pilot budget (10.31 M), then a confirmatory tier | No |
| X4 | Meaning of SUPPORTED | G2 | H, M | Operator decision D1 after reviewer Q4 | No |
| X11 | τ convention | G2 | H, M | Operator decision D2 before any Stage 15 donor state is measured | No |
| X12 | Multi-step credit | G2 | H, M | Operator decision D3 (verified causal credit would also need K and C) | No |
| X13 | Library signature | G2 | H, M | Operator decision D4 after reviewer Q9 | No |
| X14 | Programme-wide error control | G2 | M, H | Operator decision D5; sample sizes recomputed if α is split | No |
| X9 | Seed twins in 2 of 8 cells | G2 | H, C | Reviewer Q8 answer; optional +1.9 M runs to twin all cells | No |
| X5 | Variance proxies | G2 | D | Authorized pilot (≥ 40 replicates); n recomputed upward only | No |
| X6 | Gate false-retain rate | G2 | D, K, C | Calibration under the protocol (part of the pilot budget), passing the clustered-null bound | No (needs data) |
| X1 | No sealed domains | G3 | H, D | Independent domain author on an operator-controlled host; commitments; clean leak scan | No |
| X8 | H8 two hop; R6; any second-order claim | **G∞** | C, M | ≈ +96 M runs and a human-approved redesign; even then the reviewer is asked (Q11) whether a two-hop design is a valid test at all | No |

**X8 stays NOT TESTABLE under the current Stage 15 budget. Stage 15 cannot establish second-order RSI, whatever the results.**

## Suggested order

1. **Now (G0 empty):** hand `STAGE15_EXTERNAL_REVIEW_HANDOFF.md` and `STAGE15_EXTERNAL_REVIEW_QUESTIONS.md` to an external reviewer the project owner recruits. In parallel, recruit the independent operator.
2. **After the review:** the authors respond in writing to every point. The operator makes D1–D7 with the review in hand. Expect the protocol to change; a rev that only re-labels findings is not a response.
3. **If the operator and reviewer agree the study is worth running:** authorize writing the X7 code (no runs). Validate it on synthetic fixtures.
4. **Pilot (G1 met):** a separate authorization. It yields variance estimates and gate calibration (X5, X6).
5. **Preregistration (G2 met):** frozen prereg, operator signature.
6. **Sealed domains (X1) and the confirmatory grant (G3).**

## What would make the study smaller rather than larger

The roadmap does not assume every part should survive. A legitimate outcome of steps 1–2 is to preregister only Part I (about 21.45 M runs), or a reduced design, and to drop Part III if the reviewer judges the transfer test too fragile (τ convention, credit rule, intention-to-treat dilution, possible NOT TESTABLE outcome).

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

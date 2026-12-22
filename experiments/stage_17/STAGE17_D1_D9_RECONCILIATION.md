# Stage 17 Phase 4: D1–D9 reconciliation

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

## Finding

| Source | What it says | Verified content |
|---|---|---|
| rev5 `STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md` @ e96baed | D1–D9 (D1–D7 design decisions for X4, X11, X12, X13, X14, X15, X16; D8 pilot authorization conditions; D9 confirmatory authorization conditions) | VERIFIED: 9 decisions, every field blank |
| Stage 16 `operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md` @ a7e0d06 | D1–D9 with the same meanings; the decision log row reads "D1–D9 — (no operator identified)" | VERIFIED: 9 decisions, every field blank |
| Stage 16 `STAGE16_REPORT.md` §2 | "D1–D9 unsigned and unanswered" | VERIFIED: consistent |
| Stage 16 `STAGE16_REPORT.md` §5, item 3 | "The operator publishes a key and makes D1–D7, then D8." | **Incomplete:** D9 is omitted from the sequence |

## Interpretation

- §5 lists the next actions that people could take. D9 (may the confirmatory experiment run?) requires D8 to be decided and a pilot to have been run and reviewed first, so it is not an immediate action.
- That explains the omission but does not excuse it. A reader of §5 alone could think only eight decisions exist.
- No decision was ever numbered differently, and no D9 content is missing anywhere.

## Correction

- **The Stage 16 report is not edited.** It is published history.
- Stage 17 documents always use the full sequence: **D1–D7 (design), then D8 (pilot authorization), then, only after a pilot has run and been reviewed, D9 (confirmatory authorization).**
- The Stage 17 decision dashboard (`operator/D1_D9_DECISION_DASHBOARD.json`) lists all nine. `verify17.py` checks that it has exactly D1–D9, each EMPTY.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

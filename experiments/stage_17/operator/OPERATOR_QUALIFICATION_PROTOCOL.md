# Stage 17 Phase 6: operator qualification and independence protocol (PROPOSED)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

The operator makes decisions D1–D9 (`experiments/stage_16_review/operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md`) and later holds custody of the sealed domains.
- **No operator exists.**
- This protocol does not create one, and no identity or signing key has been generated.
- A generated key would prove only that someone holds a file. It says nothing about who that someone is or whether they are independent.

## 1. Qualification

| # | Requirement | Evidence the operator provides |
|---|---|---|
| Q1 | A natural person (not an AI system, not a script, not CAIN-42) | identity verified by the project owner and by at least one reviewer, or by a third party, out of band |
| Q2 | Can read and judge statistical design trade-offs (D1, D5–D7) | short statement of relevant experience; the reviewer may comment |
| Q3 | Can operate a host the development system cannot access (sealed-domain custody, X1) | description of the host; OS-user separation test result |
| Q4 | Will publish reasons for each decision, including the alternatives rejected | commitment in the onboarding record |
| Q5 | Will refuse authorization when conditions are unmet, even under schedule or investor pressure | commitment in the onboarding record |

## 2. Independence (same conditions as reviewers, I1–I4 and I6, plus)

| # | Condition |
|---|---|
| O-I1 | Not the project owner, not a CAIN-42 author, not an investor or prospective investor |
| O-I2 | Not paid contingent on any outcome (pilot authorized, result SUPPORTED, funding raised) |
| O-I3 | Not the same person as the external reviewer whose advice they weigh (separation of review and decision) |
| O-I4 | The signing key is generated **by the operator, on the operator's own device**. CAIN-42 never sees the private key |

## 3. Key publication

1. The operator generates an Ed25519 key pair on their own device.
2. The operator publishes the public key through a channel the operator controls, for example a signed commit on their own GitHub account or an institutional page, **and** the project owner records it in a public commit.
3. Every decision is signed over its canonical JSON. The verifier checks the signature against the published key **and** checks that the key appears in both places.
4. A key that appears only in this repository is not accepted.

## 4. Decision states (dashboard: `D1_D9_DECISION_DASHBOARD.json`)

| State | Meaning | Who sets it |
|---|---|---|
| **EMPTY** | no operator activity | initial state (all nine now) |
| **PENDING** | the operator has opened the decision and published the evidence considered, but not decided | operator |
| **DECIDED** | decision, reasons, alternatives rejected, date and signature present; signature verifies against the published key | operator |
| **INVALIDATED** | a published invalidity condition occurred (e.g. new evidence, a reviewer dissent the decision relied on, a sequencing violation such as D9 before D8) | operator, or automatically by the verifier when the sequence rule is broken |

Rules:
- Only an operator who meets §1–§3 may move a decision out of EMPTY.
- The authors and CAIN-42 may not set any state.
- D8 cannot be DECIDED unless D6 and D7 are DECIDED.
- D9 cannot be DECIDED unless D1–D8 are DECIDED and a pilot report has been published and reviewed.
- A DECIDED entry without a verifiable signature is rejected (`verify17.py` negative control NC2).

## 5. Decision readiness today

Every decision is **EMPTY** and **NOT AUTHORIZED**: no operator, no published key, no reviewer advice yet. Missing inputs per decision are listed in the dashboard.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

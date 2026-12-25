# RSI experimental protocol

**PROPOSED.** It says how to run the [preregistration](RSI_CONFIRMATORY_PREREGISTRATION.md) and what already exists.

## Steps
| | Step | Gate to pass | State |
|---|---|---|---|
| 1 | Give the improver a state that can change how it searches | Beats `empty` and `shuffled` on development names | OPEN |
| 2 | Measure the ceiling of the tasks | Room of at least twice the smallest worthwhile effect | DONE for today's tasks: a strong planner reaches 0.79, the loop 0.78. **Too little room is left** |
| 3 | Measure spreads for all comparisons | At least 40 pairs | DONE for H2 and H4, OPEN for the rest |
| 4 | Decide the smallest worthwhile effect | Written decision | OPEN, owner |
| 5 | Simulate the analysis on data without an effect | At most 5% false claims over the whole program | OPEN |
| 6 | Freeze: tasks, scoring, analysis, size, seed rule | Signed commit, hashes published | OPEN, needs approval |
| 7 | Run | Execution approval for that commit | OPEN, needs approval |
| 8 | Score twice, analyse once | Both scorers agree exactly | OPEN |
| 9 | Publish everything | Raw data, failures, hashes | OPEN, needs approval |
| 10 | Outside replication | An unrelated team, its own seeds | OPEN |

## The chain for each improvement
Original system → proposed change → approval → execution → evaluation → verification → adoption decision. In RSI-X each step leaves a record in one ledger:

| Step | Record | Checked by |
|---|---|---|
| Proposal | Hash of the candidate and its parent | `run_rsix.py` |
| Approval | Single-use approval bound to action, candidate, tasks and commit | `improver/governance/authorization.py` |
| Execution | STARTED, then COMPLETED, FAILED or UNKNOWN, with receipt | Sandbox worker |
| Exam | Tasks drawn only after the candidate is fixed | `open_exam` |
| Verification | Receipt VERIFIED or REJECTED | `verification/ledger_verifier.py` |
| Adoption | A separate approval, never automatic | `commit_adoption` |

A good experiment does not authorize adoption, and adoption does not authorize deployment.

## Which parts of the wanted architecture are real here
Agent proposes → CAIN decides → MCPGate enforces → worker executes → independent verifier → ClawX preserves.
**Proposing, executing in a sandbox and checking offline are implemented. In RSI-X, one local ledger stands in for CAIN, MCPGate and ClawX.** In development mode the program approves itself and says so in every record. An approver outside the machine is supported by signature and tested, but no complete run has used one.

## Checks repeated for this document
- `f6231c0`, engine `paired`: a candidate that plays only one task family, one that memorised the tasks (0.908 on them, parent 0.567), one that memorised another candidate's exam, one with a borrowed name, and one that is simply worse were all refused. A really better one was adopted.
- An equally good candidate passed its first exam in 1.9% of 371 simulated exams. Trying up to 50 times under new names gave about 3%; without the correction it would be 94%. The 5% limit holds per adopted version and adds up over many versions.
- Not tested: production mode with an outside approver, a replaced database without the newest hash, exams opened at the same moment, escape from the sandbox.

## How to repeat
```
python3 evidence/rsi-program/check.py          # documents, hashes, sources and quoted numbers
python3 evidence/rsix/stage20/stage20.32-measurable-improvement/governance_invariants.py
python3 evidence/rsix/stage20/stage20.32-measurable-improvement/second-order-calibration/sample_size.py \
        evidence/rsix/stage20/stage20.32-measurable-improvement/second-order-calibration/calibration.json
```

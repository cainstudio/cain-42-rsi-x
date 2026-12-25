# Roadmap from Stage 20.32 to Stage 42

**Status: PROPOSED.** Only M1 has started. Numbers between 20.32 and 42 are not assigned, because a stage number is not evidence. **Stage 42 is reached when M1 to M9 are complete**, in whatever number of stages that takes.

Rules for every milestone: nothing runs, is adopted or is disclosed without approval; every governance test stays green; negative results are published with the same prominence; frozen protocols are not edited. A failed governance test stops adoption.

| | Objective | Entry | Tasks | Security | Accepted when | Evidence | Outside check | Fails if | Status |
|---|---|---|---|---|---|---|---|---|---|
| **M1** | Measurable improvement (Stage 20.32) | Stage 20.31 published | Paired rewards, exam drawn after the candidate is fixed, rollback protection | Known attacks on the gate are refused | All tests pass on the final commit; the peer review is answered | Run ledger, comparison, governance table | None yet | An attack lets a worse candidate through | **IN PROGRESS, local** |
| **M2** | Owner decisions | None | Fix the smallest worthwhile effect; confirm what is private and what happens to earlier public copies; name a reviewer | No disclosure | Written decisions exist | Signed decision record | Not needed | The protocol is written around an affordable sample | OPEN, owner |
| **M3** | An improver that can really change | M1 | Tasks with more room, ceiling measured first; guidance that uses scores while proposing (the Campaign 4 "guided" arm never did) | New search state cannot carry permissions | On development names, learned state beats none and shuffled | Exploratory report, marked so | Not needed | No sign after a fixed, stated number of designs. Report it and stop | OPEN |
| **M4** | First-order improvement, confirmatory | M2 | Freeze; frozen, random and best-of-equal-compute baselines; unseen families | Seeds from public randomness after the freeze | The frozen criteria are met | Preregistration, raw data, manifest | Scoring rerun by an outsider | Interval includes zero, or gain below the smallest worthwhile effect | OPEN |
| **M5** | Second-order improvement, confirmatory | M2, M3, M4 | [Specification](RSI_SECOND_ORDER_IMPROVEMENT_SPEC.md) | As M4 | Learned state beats none and shuffled, corrected for several tests | As M4 | As M4 | Gains are explained by the inherited solver | OPEN. Earlier attempts: not supported |
| **M6** | Repetition over generations, and transfer | M5 | Repeat the M5 step on improved improvers; test unseen families and regressions | Old capabilities retested at each step | The advantage appears again at each step without a loss above the frozen limit | As M4, per generation | As M4 | One jump, then a plateau | OPEN |
| **M7** | Real CAIN, MCPGate and ClawX in the loop | M1 | An approver outside this machine; enforcement and evidence storage outside the RSI-X process | Separate keys, no root, newest history hash kept elsewhere | A complete run in which RSI-X could not approve, execute or erase by itself | Ledger plus outside receipts | Security audit of the exact commit | RSI-X can still do any of the three alone | OPEN. Today a local ledger does all three |
| **M8** | Certification: C3 and Overall (public), S1 and S2 (private) | 27 firewall findings fixed; for S1 and S2, written authorization | Scan 12; controlled inspection | Private code never leaves the restricted room | The auditor says so, for the exact commits | Auditor's signed report | The auditor | Any open defect in scope | OPEN. C1 and C2 certified in Scan 11; S1 and S2 not submitted |
| **M9** | Independent scientific replication (S3) | M4 to M6 | An unrelated team repeats the frozen protocol with its own seeds, and preferably its own implementation | They receive only released material | At least one complete replication, whatever its result, is published | Their report and data | Is the check | The effect does not appear again | OPEN. Verified count today: **0** |

## If a milestone fails
M4, M5, M6 or M9 can fail for good scientific reasons. Then the result is published, the RSI status stays EXPERIMENTAL or becomes NOT ESTABLISHED for this design, and work goes back to M3. No later milestone may be started to make up for it.

## Changing the public RSI status
Only after M4, M5, M6 and M9 have passed, and then as a recommendation to outside reviewers, not as a decision by CAIN-42 itself. AGI: NOT ESTABLISHED, and no milestone here addresses it.

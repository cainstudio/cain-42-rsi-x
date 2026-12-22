# Stage 17 Phase 7: scientific challenge protocol (PROPOSED)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

A structured procedure for an external scientist to challenge the Stage 15 design (rev3 prereg proposal, as amended by the rev4 audit and the rev5 handoff).
- It adds to the Stage 15 rev5 questions Q1–Q14, the Stage 16 invitation and the Stage 16 response template. It does not replace them.
- **Every answer must give reasoning and evidence: a calculation, a citation, a counter-example or a pointer to a file and line.** A PASS/FAIL label alone is not accepted as an answer.
- **The authors and CAIN-42 cannot close any dissent** (see `reviewer_recruitment/REVIEWER_RECRUITMENT_EXECUTION.md` §6).

## Priorities

| # | Challenge | Read first | Authors' known weakness (disclosed, so the reviewer need not rediscover it) | What an answer must contain |
|---|---|---|---|---|
| C1 | Do the controls actually separate inheritance from exposure? | rev3 prereg §controls; Stage 14 A5 (paired arms did not share randomness); X9 (seed twins in 2 of 8 cells) | Stage 13 controls were confounded by unshared randomness; the redesign's twins cover only 2 of 8 Part I cells | a causal argument (what difference between arms can explain a positive result other than inheritance), and whether X9 is fatal |
| C2 | Is the SUPPORTED verdict rule scientifically defensible? | rev4 `STAGE15_DECISION_RULE_COMPARISON.md`; X4; D1 | the meaning of SUPPORTED is undecided; the RSI-SO-1 precedent used an undefined PARTIAL label (audit-kit finding C16) | a recommended rule, or a reason that none is defensible |
| C3 | Is the gate calibration valid when null generations cluster within lineages? | rev4 `STAGE15_GATE_CALIBRATION_PROTOCOL.md`; Stage 13 G1 (17/200 false retains, CP [0.050, 0.133]); X6 | Stage 13's gate already failed calibration; the redesign's clustered calibration has not been run | whether the protocol's unit of analysis and bound are right |
| C4 | Is the error-control bound acceptable? | rev4 audit §4; X14; D5 | multiplicity scope does not match the allocation | an acceptable family definition and bound |
| C5 | Is the missing-data strategy defensible? | rev4 audit §5; X15; D6 | the worst-case rule removes most power | an alternative rule and its assumptions |
| C6 | Does the design distinguish improved search from ordinary first-order improvement? | Stage 16 architecture L1/L2; rev3 hypotheses | not demonstrated; credit rules (X12) and the donor threshold (X11) are convention-dependent | the comparison that would separate them, or a reason it cannot |
| C7 | Can the design support any second-order claim? | X8 (NOT TESTABLE: H8 power in budget); Stage 16 architecture L5 | the authors already conclude it cannot within budget | agreement, or a cheaper design that could |
| C8 | Are there hidden leakage paths or researcher degrees of freedom? | rev4 custody §4/§6; X1; exploratory inputs disclosed in the Stage 13 prereg | sealed domains do not exist; the same system wrote the design and its checks | a list of paths and forks, each with a proposed lock |
| C9 | Are the hypotheses identifiable and adequately powered? | rev4 audit §1–§2 and §8; X5; X16 | variance proxies come from Stage 14; H2b and H5 underpowered | which hypotheses to keep, resize or drop |
| C10 | Which claims should be removed, demoted or redesigned? | `independent_audit/docs/CLAIM_REGISTRY.md`; main README and investor portal | public pages describe more than the evidence supports in places (e.g. HDA "external verification", audit-kit finding C16) | a list with reasons |

## Procedure

1. The reviewer receives the Stage 16 invitation package plus this protocol and the independent audit kit.
2. The reviewer may run the kit, rerun any computation, or ignore both.
3. Answers go into the Stage 16 response template: one section per C1–C10, plus Q1–Q14 where relevant.
4. Each objection receives a dissent identifier (D-REV-n).
5. The review is published unedited (recruitment procedure P7).
6. The authors may publish a response next to it.
7. For each D-REV item, only the reviewer can withdraw it.
8. If an item identifies a fatal flaw in a hypothesis, the authors' default is to redesign or drop that hypothesis (Phase 9). Defending it requires new evidence, not argument alone.
9. Gate changes (G1–G3, G∞) require explicit approval by both an independent reviewer and the operator, with reasons published (Phase 8).

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

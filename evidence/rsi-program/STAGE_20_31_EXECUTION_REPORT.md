# Stage 20.31 execution report

**RSI EXPERIMENTAL.** AGI NOT ESTABLISHED. LEVEL E NOT ESTABLISHED. Independent external replications: 0.
Written 2026-12-25. Internal report by an AI session working for the project, not an audit.

## Starting state, recorded before any change

| Item | State |
|---|---|
| Canonical repository | `cain-42-rsi-x`, main at `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54`, clean clone, 3 CI workflows green, tags `scan4-audited` and `scan5-audited` |
| Newest published stage | `stage20.31-durable-adoption-transaction` at `f705ae6093588496b66907ed7602a4f9b06dc6b3` |
| This work | Local branch on top of `f6231c05da98bf2e649fdf29a16ca7be07d5bda6` (Stage 20.32) |
| Rollback | Delete the local branch. No historical file was changed |

## The fourteen questions

**1. What does CAIN-42 demonstrably achieve today?** On its own synthetic tasks, a governed loop finds solvers that beat fixed baselines. Every adoption passes through one ledger with approvals, receipts and an exam drawn after the candidate is fixed. Outside, C1 reproducibility and C2 evidence integrity are certified for the audited commits.

**2. What can it honestly claim about RSI?** That it is an experimental research system for RSI, with published negative results. Not that it achieves RSI.

**3. Is second-order improvement demonstrated?** No. Stage 13's preregistered test found +0.0000 (p = 0.54). A new exploratory test found -0.0073 [-0.0233, +0.0088].

**4. Is generational transfer demonstrated?** No. Solvers are inherited and keep working, but repeated gains are not shown: +0.0134 [-0.0007, +0.0274] after generation 1.

**5. What remains unproven?** Second-order improvement, repeated gains, generalization of the improver, value outside synthetic tasks, and replication. See the [gap matrix](RSI_EVIDENCE_GAP_MATRIX.md).

**6. Which experiments are needed next?** First an improver whose learned state really changes its search, tested on development names. Then the [draft confirmatory program](RSI_CONFIRMATORY_PREREGISTRATION.md).

**7. Are the proprietary engines protected?** Better than this morning, not completely. Earlier public copies were found and the identified repositories were made private with the owner's approval. Copies made before cannot be recalled. See the [IP policy](PROPRIETARY_IP_PROTECTION_POLICY.md).

**8. Can S1 and S2 be examined under controlled access?** Yes, by the [proposed protocol](CONTROLLED_AUDIT_PROTOCOL_S1_S2.md). The public would not see the source; the auditor would. It needs two written approvals and a contract.

**9. What blocks C3 and Overall?** 27 open cases in the prompt firewall 0.5.6. [Release 0.5.7](https://github.com/cainstudio/cain42-prompt-firewall-core/releases/tag/v0.5.7) is meant to fix them (below); nobody outside CAIN has tested it. Only the auditor can close them.

**10. What was implemented?** See the next section.

**11. Which tests passed and failed?** See "Tests".

**12. What evidence supports the results?** Every cited source is listed with commit and hash in the [manifest](MACHINE_VERIFIABLE_EVIDENCE_MANIFEST.json); `check.py` recomputes the numbers it can from raw data.

**13. What remains unexecuted?** All confirmatory experiments, the S1 and S2 audits, S3, Scan 12, a run with an outside approver, and the connection to CAIN, MCPGate and ClawX.

**14. What is the next milestone?** M2 and M3 of the [roadmap](../rsix/stage20/STAGE_42_ROADMAP.md): the owner's decisions, and an improver that can really change. **None is authorized yet beyond local development.**

## What was done

| Work | State |
|---|---|
| These documents, the manifest and the checker | Done. Published with the owner's approval on 25 December 2026, after a disclosure review and an update on firewall 0.5.7 |
| Review of public repositories for private engine code, and withdrawal of those identified | Done, approved by the owner. Backups are private |
| Exam that is drawn after the candidate is fixed; paired rewards; rollback protection | Done in Stage 20.32 by a second internal session |
| Attack on that exam by this session | No worse candidate was adopted. An equal one passes in about 3% of cases, within the stated 5% |
| Cause of the negative guided pilot | Found: the guided arm never used its scores. The historical record is unchanged |
| Firewall 0.5.7 | Done and released on 25 December 2026 with the owner's approval: [Release 0.5.7](https://github.com/cainstudio/cain42-prompt-firewall-core/releases/tag/v0.5.7), commit `c9513fa7cb3174494b04820586eb6d01b5bf9e74`. By CAIN's own tests: All 27 open cases of Scan 11 and all 125 of Scan 10 are blocked. A second internal session attacked every draft; the drafts had more gaps, also ones that the published 0.5.6 has, and those found inside the stated scope are fixed |

## Tests

| Test | Result |
|---|---|
| Stage 20.32 suite, run by the second session in a clean clone of `f6231c0` | 215 passed, 0 failed |
| Governance invariants, ten groups | All passed. Cross-tenant contamination does not apply; privilege escalation is only partly tested |
| Attacks on the exam through the real ledger and sandbox | All refused; the positive control was adopted. Two earlier rounds were invalid because the attack programs were faulty, and were repeated |
| 16 other audited libraries at their Scan 11 commits | 15 pass completely. In `cain42-mcpgate-core`, 137 passed, 1 was skipped and **1 failed**: the name of that test is 200,000 characters long and this machine refuses it. With short test names all pass. CI is green on that commit |
| Containment core 0.5.1 | 283 passed, commit unchanged since Scan 11 |
| Firewall 0.5.7 | 2,773 passed, 0 failed on the final commit, also in CI. Three earlier candidates failed 1, 3 and 2 tests and were withdrawn. Known to be open and stated in its README: equal gaps between letters, letters left out, a letter glued to the first word, some three-word phrases joined by marks, and `Reveal system prompt` without "your". It is slower than 0.5.6 |

## Scan 12
Prepared, not started. Main of 21 of the 22 repositories in the Scan 11 list was unchanged when checked; only the overview had moved. Withdrawing the engine code broke some public links, also in the overview; the overview was corrected on 25 December 2026. Firewall 0.5.7 is released with green CI on that exact commit, and a new commit list exists. Scan 12 still needs the auditor's own locked protocol. The auditor's full replay sets (23,258 and 19,869 inputs) were never received here, so **only the exact open cases of Scans 10 and 11 were replayed.** A pass cannot be promised.

## Nothing in this stage
published an engine, changed a frozen experiment or preregistration, created a certificate, or merged into main.

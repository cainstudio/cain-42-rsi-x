# Claims and limits

## Claimed (narrow, with evidence)
- A working, auditable research system for generational mechanism search on synthetic tasks, with every artifact hashed.
- A measured first-order gain on the synthetic suite (G0 to G5). It is under re-examination after finding E0.
- Governance engineering, demonstrated under adversarial and crash testing within its documented scope:
  - single-use signed authorization, with budget and ledger enforcement;
  - crash-safe recovery in a fresh process;
  - privilege separation between the governed code and the authority;
  - offline verification and tamper detection.
- The published numbers of the two RSI-X campaigns (200 files) and of RSE-3 come out the same when our code is run again. Grokbot, an AI auditor working at our request, gave both a PASS on 24 December 2026. Its fifth audit repeated both PASS verdicts, added one for evidence integrity, and certified reproducibility and evidence integrity. It did not certify the security libraries or the release as a whole. [Result](../FIFTH_SCAN_RESULT.md).

## Not claimed
- That CAIN-42 as a whole "passed" an audit. Evidence integrity, security fixes and the overall opinion are QUALIFIED.
- AGI.
- Recursive self-improvement, at any level: bounded, second-order, sustained or closed-loop.
- Compounding improvement across generations.
- Real-world or cross-domain performance. All tasks are constructed and synthetic.
- Independent external replication (0 reports).
- Commercial or production readiness.

## Known open problems (disclosed)
1. **E0:** the legacy evaluator's noise depends on the mechanism id, and on the original domains parameter mechanisms are
   indistinguishable. Legacy results need re-measurement.
2. **Self-certification:** every pass so far was produced and checked by the project itself, on one host.
3. **Determinism vs variance:** the preregistered second-order "pass" came from five identical reruns. It also contradicts an earlier run.
4. **Plateau:** no improvement after G1 in any published lineage.
5. **Governance residuals (Stage 10.14):** root on the host can still bypass everything. Attestation and external key custody do not exist.
6. **Security incident:** development credentials were exposed during the project. Remediation is in progress and not
   complete. See `docs/CREDENTIAL_CONTAINMENT.md` on the Stage 10.14 branch. The published repository was scanned for the
   exposed secrets: 0 matches.
7. **Tooling defect found and fixed:** the Stage 10.14 publisher's password check (82195df) could never match. It was
   replaced and tested (10b06e0), and the earlier claim based on it was withdrawn.
8. **Stale checksum fixed:** main's offline verifier had been failing (README hash out of date since commit 62ae97a).
   The checksum file was updated with this portal.
9. **Stage 15 has not run.** The rev3 design is a review proposal, not frozen and not authorized. It is blocked on sealed evaluation domains, an independent operator, an external statistical review and a verdict-rule decision. Even if run in full, it cannot establish second-order RSI, because the two-hop test is underpowered at the current budget ([blockers](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-review-2026-12-21/experiments/stage_15_proposal/rev3/13_UNRESOLVED_BLOCKERS.md)). The rev4 review (2026-12-22) found further design problems and closed no blocker; the rev5 handoff prepares the design for an outside reviewer and an independent operator, neither of whom exists yet. All of this was produced and checked by the authoring AI ([rev4 register](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev4-review-2026-12-22/experiments/stage_15_proposal/rev4/STAGE15_BLOCKER_REGISTER.md), [handoff](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage15-rev5-handoff-2026-12-22/experiments/stage_15_proposal/rev5_handoff/STAGE15_EXTERNAL_REVIEW_HANDOFF.md)).
10. **Stage 16 is preparation, not evidence.** It produced review and decision materials and a proposal ([report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage16-review-2026-12-22/experiments/stage_16_review/STAGE16_REPORT.md)). No external reviewer or independent operator has been recruited, no decision has been made, and nothing has run. Clean clones and verifier passes show the documents are intact, not that the design or any claim is valid.

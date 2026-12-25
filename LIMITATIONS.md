# Limitations

1. **Constructed tasks.** REPAIR/MATH/CAUSAL are synthetic bandit/selection tasks with deterministic hidden structure. They test search-policy adaptation, not open-world intelligence.
2. **Human-authored substrate.** The grammar templates, evaluator, task generator, and acceptance rule were written by a human. "Autonomous invention" means the system composed/parameterized/validated/selected programs within that grammar without a human choosing the winner.
3. **Small statistical power.** 5 evaluation seeds and 15 sealed tasks (5/domain). Results are directional; confidence intervals are reported.
4. **No external replication.** Runs were executed in this environment, not by an independent lab.
5. **No claim of AGI or full RSI.** Evidence supports only a scoped claim: in this harness, G5 outperforms G0 on the preregistered sealed metric under equal per-generation discovery budget, and the improver policy was modified with measured effect.
6. **Transfer is narrow.** Transfer uses a different budget/split within the same synthetic family, not cross-domain real-world transfer.
7. **Compute honesty.** Discovery budget was fixed per generation (24 candidates). Policy self-mod used fixed 6 candidates and equal budget. Controls use same budgets.

8. **Governance is local-only.** This repo does not implement CAIN governance services, MCPGate enforcement, or CLAWX evidence preservation. Since Stage 20.31 execution and adoption need one-time approvals in one local ledger ([guarantees and limits](evidence/rsix/stage20/STAGE20_31_TRANSACTION_SPEC.md)). In development the program approves itself; production needs an Ed25519 signature, but no complete run with an outside approver has been done.
9. **Isolation is defense-in-depth, not a formal proof.** Candidate execution uses AST validation, restricted builtins, subprocess rlimits, bwrap namespaces, and a seccomp deny-list. It is not a strict allow-list, not kernel-attested, and not a claim of host-level compromise resistance.
10. **Receipt signatures are not external trust anchors.** HMAC signatures are only produced when `RSIX_RECEIPT_SIGNING_KEY` is explicitly provided and are marked NOT_INDEPENDENT/local-dev. No external key management or independent attestation is implemented.
11. **Verification is not independent third-party audit.** The receipt/offline verifiers are in-repo tools. Passing them shows internal consistency/tamper detection for covered artifacts, not independent scientific replication.
12. **No claim of AGI / scientific RSI / Level E.** This increment improves engineering evidence and hardening; it does not establish AGI, scientific RSI, or Level E.
13. **The ledger does not prove exactly-once execution.** Work interrupted before its receipt is recorded as UNKNOWN. A stopped run can be recovered but is not resumed.
14. **The ledger file can be replaced by whoever can write it,** also with an older copy in which used approvals are unused. Only a history head kept elsewhere shows that.
15. **Not every route is enforced.** Code in the same Python process can call the sandbox launcher directly, and the frozen first-campaign code runs its own known programs in process ([inventory](evidence/rsix/stage20/STAGE20_31_ENTRYPOINT_INVENTORY.md)).
16. **The tasks are nearly exhausted.** The engines reach 0.609 and 0.618, a hand-written planner 0.641, and the 60-task gate reliably notices only gains of about 0.12. A flat line is therefore no evidence for or against further improvement. The new race engine is not shown to end better than the old one.
17. **The engines `legacy` and `race` can adopt a worse candidate.** Their acceptance rules can be passed by a candidate that knows its test tasks or leaves out a task family. Only the opt-in engine `paired` fixes the candidate before its tasks are drawn ([report](evidence/rsix/stage20/STAGE20_32_FINAL_REPORT.md)).
18. **Repeated improvement is not shown** with that stricter engine either: +0.0134, 95% interval [-0.0007, +0.0274], over 24 lineages.
19. **An exam can be redrawn by the owner of the machine,** by restoring an older ledger without the newest history hash, or by withholding a signed approval and signing again.
20. **The exam's 5% error limit holds per adopted solver, not for a whole run.** Every adoption starts a new count, so over many adoptions the chance that some change was no real gain adds up. In a test of 371 first exams with candidates equal to their parent, 1.9% passed.

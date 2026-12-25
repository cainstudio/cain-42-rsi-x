# Stage 20.31 report

**Result.** The existing RSI-X loop now runs from approval to adoption through one durable ledger, survives being killed at every tested point, and finishes a normal run again. A candidate is not adopted because it ran or because it has a valid receipt: it needs its own adoption approval. In the published runs that approval came from the program itself (`local-dev`), so this shows the mechanism, not independent governance.

AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0 · Independent security audit of this increment: NOT PERFORMED

## 1. Baseline
The work was checked against `f932a057b2996fd5c84c2245ec55775ef04c9fc2` and then `037232c090bf2be98be9b014568f098fc274aebb`, both on `stage20.30-authorization-adoption-closure`, each with its three CI workflows green. No CI job there runs the loop. A default run with that commit's own code still stops with `adoption_denied:missing_adoption_authorization`. The Stage 20.30 report names `96d2dab` as Stage 20.29; no such commit exists, Stage 20.29 is `7ee676c`.

## 2. Branch and commits
Branch `stage20.31-durable-adoption-transaction`. The code was recorded and tested at `57a5494`, whose parents are Stage 20.27, Stage 20.30 and the public site. A file cannot contain its own commit id; `git rev-parse HEAD` gives the published one.

## 3. Changed files
Against `037232c`, code and tests: 36 files changed, 3377 insertions(+), 1620 deletions(-). Every file with its hash is in the [inventory](evidence_inventory.json).

## 4 and 5. States and guarantees
[Specification](STAGE20_31_TRANSACTION_SPEC.md). The two-database `AdoptionLedger` and its helpers from Stage 20.30 are replaced: they used the approval in an earlier transaction, and the receipt was built from the decision it should support.

## 6 and 7. Processes and crashes
[Matrix](STAGE20_31_PROCESS_AND_CRASH_MATRIX.md): 8 cases with competing processes and 14 with killed ones; all behaved as specified. **Not claimed: exactly-once execution.** Work interrupted before its receipt becomes UNKNOWN.

## 8. Entry points
[Inventory](STAGE20_31_ENTRYPOINT_INVENTORY.md). Every route has a disposition. Not every route is enforced: three are OPEN and two PARTIAL.

## 9. Checkpoint
[File by file](STAGE20_31_CHECKPOINT_RECONCILIATION.md): 31 files, 3 accepted, 7 adapted, 18 rejected, 3 deferred.

## 10. Production mode
Needs a pinned Ed25519 public key. It refuses `RSIX_LOCAL_DEV_AUTOAUTH`, a development ledger, a missing key, a wrong commit label and an approval signed for another ledger. `scripts/sign_approval.py` signs where the private key lives. No complete run with an outside approver has been done.

## 11 to 13. Tests, clean checkout, tampering
Commands are in the [review guide](INDEPENDENT_REVIEW_GUIDE.md#stage-2031). The complete suite, the offline verifiers and the tamper tests are run in a new clone before the push and again by CI. `ledger_verifier.py` is tested against 19 changed exports, among them substituted receipts, approvals and candidates, a wrong parent generation, invalid transitions, a duplicate adoption, a cut history and wrong configuration hashes.

## 14 and 15. CI and links
CI results belong to a commit and are listed at [Actions](https://github.com/cainstudio/cain-42-rsi-x/actions?query=branch%3Astage20.31-durable-adoption-transaction). The new job `governed-loop` runs the real sandbox and two complete runs; a missing sandbox fails it. CI is not an independent audit.

## Research result
The [engine comparison](stage20.31-adoption-transaction/engine-comparison/README.md) had 24 lineages and a rule fixed before the run. **The new race engine is not shown to end better:** +0.0089, 95% interval [-0.0017, 0.0195]. It is ahead after one generation, +0.0725 [0.0380, 0.1070], a secondary result. Both level off because the tasks are nearly exhausted and the gate cannot notice gains as small as those left. The default engine is therefore unchanged. The two recorded ledgers are single runs and do not compare the engines.

## 16. Limits
[Improvement ledger](STAGE20_31_IMPROVEMENT_LEDGER.md) and [LIMITATIONS.md](../../../LIMITATIONS.md).

## 17. Claims

| Claim | State |
|---|---|
| Adoption is one transaction, bound to verified receipts | DONE: implemented, tested, used by `run_generation` |
| Recovery after a crash | DONE for the tested points; a stopped run is not resumed |
| Process-level concurrency | DONE for the tested cases, on one Linux host |
| Every execution and adoption route enforced | PARTIAL |
| Checkpoint reconciled | DONE, 3 files deferred |
| Independent approval, CAIN, MCPGate, ClawX, external trust anchor | OPEN |
| Independent audit of this increment | NOT PERFORMED |
| Exactly-once execution | NOT CLAIMED |
| New engine better than the old one | NOT SHOWN |
| Second-order improvement, scientific RSI, LEVEL E, AGI | NOT ESTABLISHED |

The audit of December 24, 2026, in which Grokbot, an external AI auditor, certified CAIN-42 for reproducibility and evidence integrity, covers `e49e58dd` on `main`, not this branch. Library security and the overall release were not certified.

## 18. Next
Stage 20.32: make improvement measurable again. Reasons and steps are in the [improvement ledger](STAGE20_31_IMPROVEMENT_LEDGER.md#next-highest-value-action).

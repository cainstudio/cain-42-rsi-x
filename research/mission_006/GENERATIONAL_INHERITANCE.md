# Generational inheritance

**A generation inherits only what the ledger has adopted.** Passing the exam is not enough, and running is not enough.

## The lineage record

| Field | Where it is today | Complete? |
|---|---|---|
| Parent and child, by hash and version | adoption proposal, PR 12 ledger | yes |
| Source commit | approval and receipt | yes |
| Source tree | PR 13 token and receipt | **only on the PR 13 line** |
| Proposal | `propose_adoption` | yes |
| Authorization | signed, single use, stored with the adoption | yes |
| Execution receipts of candidate **and** parent | two hashes in the proposal | yes |
| Evaluation result | paired rows in the receipts | yes |
| Verification result | receipt state VERIFIED | yes |
| Adopted and rejected changes | COMMITTED, REJECTED with reason | yes; candidates that fail the exam are in the run record |
| Versions of Python and libraries | receipt of PR 13 | **recorded, not checked before inheriting** |
| Evidence manifest | per study | **not named in the proposal** |

**Three fields have to be added** when the two lines are merged: tree, environment check and manifest hash. The format is in [`lineage.schema.json`](lineage.schema.json). It is a proposal and no program uses it yet.

## Attacks on inheritance

Run in this mission on the PR 12 line, 437 tests, all passed.

| Attack | Result | Test |
|---|---|---|
| Not adopted, or wrong parent | refused | test_adoption_integrity, test_stage33_adversarial |
| Forged or changed receipt | refused | test_execution_receipts |
| Receipt used twice | refused | test_receipt_replay |
| Poisoned search memory | refused outside fixed types and limits | test_adaptive_engine |
| Exam tasks known before | not possible in signed mode; possible in local-dev mode | test_exam |
| Second exam for the same candidate | refused | test_exam |
| Adoption half written, then a crash | all or nothing | test_stage33_adversarial |
| Ledger rolled back | refused if the last head is known | test_stage33_adversarial |
| Incompatible library versions | **NOT PREVENTED** | none |
| Slow loss of an old ability | **not checked at adoption**; the [prototype rule](README.md#the-full-evidence) does | selftest |

The counts for receipts and replay were run on work package 2, which contains the PR 12 line.

## What inheritance has shown

- **Mechanism: works.** In the recorded run 2 better improvers and their knowledge were adopted and used by the next generation.
- **Benefit: exploratory.** +0.0050 [+0.0013, +0.0086] over starting again each time.
- **Learned content: not shown.** Scrambled settings do about as well.
- **Elsewhere:** in HEARTFORGE XV inheritance did worse than none, with 3 seeds.

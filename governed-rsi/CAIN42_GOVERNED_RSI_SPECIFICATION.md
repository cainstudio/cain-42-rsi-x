# FCGRI: Fail-Closed Cryptographic Governance of Recursive Improvement

Draft 0.1, 25 December 2026. Written by FIRME AI. Nobody outside has reviewed it, and it is not a recognised standard.

MUST and MAY have their usual meaning in standards.

## Terms
- **Protected operation:** generating a candidate, evaluating one, adopting one, or changing the improver, the exam or these rules.
- **Approver:** holds the key that signs approvals. **Witness:** signs what it saw of the ledger. **Verifier:** checks afterwards.
- **Ledger:** append-only record of approvals, starts and ends.
- **Receipt:** record of one run, bound by hashes to its approval and to the ledger. The approval and the witness entries are signed.

## The 15 properties
| # | Property | Requirement | Fails when |
|---|---|---|---|
| 1 | Default-deny execution | Every protected operation MUST refuse unless a valid approval is found. Exceptions MUST be listed, fixed by content and limited in work | any path runs without approval |
| 2 | Authenticated authorization | The approval MUST carry a signature by a key in a trust list that the requester cannot change | an unsigned, forged or untrusted approval is accepted |
| 3 | Repository and commit | It MUST name the repository and the full commit, and file contents MUST be compared | another commit or a changed file runs |
| 4 | Complete active code | A hash MUST cover all code that can affect the run, including interpreter and libraries | code outside the hash can change the run |
| 5 | Frozen protocol | It MUST name the hash of a protocol recorded beforehand | the protocol can change after approval |
| 6 | Action type | It MUST name one action; no action implies another | a run approval allows an adoption |
| 7 | Expiry and replay | It MUST expire and MUST be bound to a nonce and to the state of the ledger | an old approval works |
| 8 | Single use | Using it up and recording the start MUST be one transaction | two runs from one approval |
| 9 | Workers | Every process that does protected work MUST check for itself and share one work limit | a worker runs outside |
| 10 | Independent evaluation | The improver MUST NOT control or see the exam; someone else MUST be able to run it | the improver influences its own mark |
| 11 | Adoption | Adoption MUST need its own approval, bound to candidate, exam result and predecessor | a refused candidate becomes the parent |
| 12 | Receipts | Every start MUST end in exactly one receipt, bound to approval and ledger; any change MUST be detectable | a changed receipt passes |
| 13 | Independent verification | An outsider MUST be able to check a receipt without the engine or trust in the operator; missing evidence MUST NOT pass | checking needs our word |
| 14 | Causal lineage | Every generation MUST name its parent and the approved change; a claim that inheritance *causes* gains MUST rest on a controlled comparison | order in time is presented as cause |
| 15 | Recovery | After a crash the state MUST be recorded as unknown, the approval stays used, nothing resumes by itself | an uncertain run counts as a success or repeats |

## Compliance
- **Compliant:** all 15 are met, approver and witness are on machines controlled by different people, and an outsider has confirmed it.
- **Partially compliant:** properties 1, 2, 3, 5, 7, 8, 9, 12 and 15 are met, with no known way around them for someone without administrator rights. The rest may be partial and MUST be listed.
- **Not compliant:** anything else. One known path around property 1 is enough.

A passing test suite shows only that the tested attacks failed. It is not evidence of compliance by itself.

## CAIN-42 against this standard: NOT COMPLIANT
Baseline: Stage 20.36.2 at `c2414c1`; adoption and lineage from Stage 20.33 at `e09e37a`. "Met" means met in our own tests with test keys. No real approver key exists yet.

| # | Status | Why |
|---|---|---|
| 1 | **NOT MET** | 24 files of two frozen engine copies have no check. Three ways around the check in the current engine were found and closed on 25 December |
| 2 | MET | Ed25519, trust list in the approved commit |
| 3 | MET | File contents compared, not git's marks |
| 4 | PARTIAL | All repository files; not Python, git, openssl or system packages, and the receipt does not name their versions |
| 5 | MET | Append-only protocol list |
| 6 | PARTIAL | Three kinds of run are enforced; adoption, publication and rule changes are named but not connected |
| 7 | MET | At most 24 hours; the machine's clock is trusted |
| 8 | MET | One SQLite transaction; 40 simultaneous attempts gave one start |
| 9 | PARTIAL | Workers of an approved run check for themselves; the run's own program can write to the work counter |
| 10 | **NOT MET** | The exam is separate code, but same author and same machine |
| 11 | PARTIAL | Shown in the Stage 20.33 loop with an older approval system; not connected to this gate |
| 12 | MET | 365 changed receipts, none accepted |
| 13 | PARTIAL | Verifier and fixture are public; nobody outside has used them |
| 14 | PARTIAL | Parents and changes are recorded and can be replayed; a causal effect of inheritance is not shown |
| 15 | MET | Killed at many moments, never a second run; power loss not tested |

Threats: [threat model](CAIN42_THREAT_MODEL.md). Formats: [receipt specification](CAIN42_EXECUTION_RECEIPT_SPECIFICATION.md).

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · FULL RSI-X LOOP: NOT ESTABLISHED · INDEPENDENT EXTERNAL REPLICATIONS: 0**

# Stage 15 rev4: sealed-domain custody (blocker X1)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

**Status.** X1 stays **OPEN**. **No sealed evaluation domain exists.** What rev4 adds is the custody **mechanism**, implemented in `custody15.py` and tested in `test_custody15.py` with a TEST-ONLY synthetic domain created and deleted by the test: 31/31 tests (**VERIFIED**, `test_custody15_output.json`). The deployment procedure below is **PROPOSED**. A written plan and a tested mechanism are not sealed domains.

The development system (including the AI that wrote this) has generated and seen **no** sealed content.

## 1. Roles and control

| Role | Who | Controls | Must never |
|---|---|---|---|
| Domain author (DA) | A person independent of the authoring team, recruited by the operator. **Not identified** | Writes the domain generators and their parameters on the custodian host | Share generator code, parameters, salts or outputs with the development side before unsealing |
| Custodian host (C) | A machine under the operator's control that the development system cannot log in to, mount or reach except through the evaluation interface | The sealed store (mode 0700, files 0600), the custodian signing key, the custody ledger, evaluation runs, leak scans | Return item content, labels or per-item scores before unsealing |
| Independent operator (IO) | See `STAGE15_OPERATOR_REQUIREMENTS.md`. **Not identified** (X2) | Signs every access, evaluation and unsealing authorization; holds the operator key | Delegate signing to the development team |
| Development side (DEV) | Proposal author, implementation agent, CAIN-42 code | Submits frozen program artifacts (data, hashed in the prereg) for evaluation | Hold any custodian or operator key; run code on C |

## 2. Lifecycle

1. **Creation.** DA writes ≥ 4 domain generators on C. Each domain's files (generator source, parameters, task instances) stay on C.
2. **Sealing** (`Custodian.seal`). Files are stored with owner-only permissions. C publishes a salted SHA-256 commitment over the canonical file manifest, and embeds canary strings for leak scans. The ledger records the seal (domain id, commitment, file and canary counts).
3. **Access** (`Custodian.evaluate`). Every evaluation needs an IO-signed authorization naming the domain, the frozen program's SHA-256, the prereg SHA-256, a unique request id, an expiry and a query budget. C runs its own evaluator and returns only `{n, mean, sd}` to 4 decimals. Refusals (bad or missing signature, wrong domain, wrong action, wrong program, expired, replayed, budget exhausted) are logged as well as grants.
4. **Leak and contamination scans** (`Custodian.scan_for_leaks`). Before preregistration and before unsealing, C scans the development repository, logs and artifacts for canaries, exact copies of sealed files, and any sealed line of ≥ 24 characters.
5. **Unsealing** (`Custodian.unseal`). Only after the experiment is complete and outcomes are locked, under a separate IO authorization. C publishes the files and the salt; anyone can check them against the commitment (`verify_unsealed`).
6. **Independent verification.** Anyone with the custodian's public key can check the full custody ledger (`verify_ledger`): hash chain, sequence and Ed25519 signatures. Any edit, deletion, insertion or reordering fails.

## 3. Contamination rules (PROPOSED for the prereg)

- **Leak detected before preregistration:** the affected domain is retired and replaced by a new DA-generated domain; recorded as a deviation.
- **Leak detected after preregistration, before unsealing:** every verdict that uses the domain becomes exploratory; recorded as a deviation and published.
- **Query budget:** set in the prereg to the number of evaluations the design needs (no exploratory queries). Exceeding it is refused by C.
- **Any evaluation outside a signed authorization** (impossible through the mechanism; would require bypassing C) is an integrity stop.
- **Post-unsealing:** commitment mismatch means the part is INCOMPLETE.

## 4. What the tests verify (31/31, VERIFIED)

| Area | Tests |
|---|---|
| Sealing | commitment published; resealing a domain refused |
| Authorization | missing signature, non-operator key, expired, wrong domain, wrong action, wrong program hash, replayed request id: all refused; unknown domain refused; unseal without authorization refused |
| Information released | a valid evaluation returns only n, mean, sd; no sealed content in the result; query budget enforced |
| Leak scans | no flag on clean artifacts; planted canary detected; copied sealed line detected; exact file copy detected |
| Ledger | verifies; records refusals; edit, deletion and reordering detected; fails under another public key |
| OS separation (run as root, child dropped to an unprivileged UID) | cannot read a sealed file; cannot list the store; cannot append to the ledger; positive control: can read the public commitment |
| Unsealing | anyone can verify the commitment; a modified file fails; ledger still verifies |

## 5. Residual risks (stated, not solved)

1. **Root on the custodian host bypasses file permissions.** In this development environment the AI agent runs as root, so here the mechanism could **not** keep sealed content from the development system. Real separation needs a custodian host outside the development system's control, which needs X2.
2. **Evaluation results leak a little information.** Aggregate scores under a small, fixed query budget make label recovery impractical, but not impossible in principle.
3. **The domain author's independence is procedural.** It rests on the operator's vetting and the author's signed statement.
4. **Signatures use the published stdlib Ed25519** in `experiments/stage_13/src/auth12.py` (RFC 8032). It has not been audited by a third party.

## 6. What would close X1

An identified operator (X2) provisions the custodian host; an independent domain author generates ≥ 4 domains there; commitments are published; the first leak scan is clean; the operator signs the custody record. None of this has happened.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

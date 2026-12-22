# Stage 15 rev3: sealed domains and independent operator plan

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

## 0. Facts

- **No independent operator has been identified.** I cannot identify or recruit one; that decision belongs to the project owner. This document defines the role so that a person can be recruited against it. Until someone accepts the role in writing, blocker X2 stays open.
- **No sealed domains exist.** Blocker X1 stays open until they are built under the custody process below.

## 1. Parties

| Party | Who | Must never see before the stated point |
|---|---|---|
| **Development team (DT)** | The project owner, the AI system (Claude) and anyone who has edited CAIN-42 code or analyses | Sealed-domain source code, task generators, salts, seeds, or any output on sealed domains, until that part is unsealed |
| **Domain author (DA)** | An independent person who writes the sealed domain generators. Must not be a DT member | CAIN-42 search code or outputs, at any time before unsealing (it is not needed) |
| **Independent operator (IO)** | Runs the sealed parts (II-T, III and the reproduction) on a machine the DT cannot access, and runs the label-blind analysis | Nothing is withheld from the IO, but the IO must not tell the DT any sealed-domain results before unsealing |
| **External reviewer (ER)** | Reviews the protocol before freeze (`12_EXTERNAL_REVIEW_PACKAGE.md`). May be the same person as the DA, but not the IO | — |

**Eligibility for DA, IO and ER:**
- not an author of any CAIN-42 code, proposal, audit or analysis;
- no financial interest in a positive result;
- conflicts of interest declared in writing and published.

The IO needs enough Python and Linux skill to run the frozen harness, the verifier and the analysis scripts from the public instructions.

## 2. Responsibilities of the independent operator

1. Accept the role in writing. Publish their name, or a stable pseudonym with a public key, together with their conflict-of-interest statement.
2. Generate their own Ed25519 key pair. The public key is recorded in the frozen prereg.
3. Provision a machine that no DT member can access. Record its hardware, OS and Python version.
4. Receive the sealed domain archive from the DA (§3) and verify it against the hash commitment in the frozen prereg.
5. Generate all sealed-domain salts and seeds locally with a CSPRNG. Publish only their SHA-256 commitments until unsealing.
6. Run the frozen code at the frozen commit, unmodified, for Part II-T, Part III and later the reproduction. **Any deviation is reported, never fixed silently.**
7. Run the frozen analysis label-blind and produce the verdict files.
8. Publish raw outputs, ledgers, checkpoints, logs and failures. Sign the result bundle.
9. Report integrity stops and incomplete runs to the DT immediately. Report outcome values only at unsealing.
10. For the **reproduction**, use new salts and new donors, and run without consulting the DT about the results.

## 3. Sealed-domain construction and custody

1. **Specification (public, written by the DT, before freeze).** A domain interface spec covering the program interface, the task schema, budget semantics and determinism requirements, plus one **public practice domain** for integration testing. The spec contains no actual sealed tasks.
2. **Construction (by the DA, offline).** At least 4 domain generators that meet the spec. Each is unit-tested for determinism, solvability and score range using reference programs the DA writes, **not** CAIN-42 outputs. The DA never runs CAIN-42.
3. **Commitment.** The DA computes the SHA-256 of a deterministic archive (tar with a fixed mtime and sorted entries) and sends **only the hash** to the DT. The hash goes into the frozen prereg.
4. **Escrow.** The DA encrypts the archive to the IO's public key, and also to a second escrow key held by the DA, so the archive is recoverable if the IO withdraws. **The DT holds no decryption key.**
5. **Assignment.** At freeze time, sets A and B (2 domains each) are drawn from the 4 domains by a public random beacon value, fixed in the prereg before the beacon is published. Neither the DT nor the DA chooses.
6. **Integration test.** The DT tests the harness against the public practice domain only. The IO then runs a **smoke test on the sealed domains** that reports only pass or fail and run counts, never scores, to confirm the interface works.
7. **Evaluation.** The sealed domains are decrypted only on the IO's machine and only after the freeze and the grant. Part II-T and Part III run there.
8. **Unsealing order.** First the donor D values and the testability decision (`10`). Then the library-overlap table. Then the IO publishes the sealed map, the salts and the domain source. Only then does the IO release outcomes.
9. **Breach.** If a DT member sees sealed code or outputs early, the IO logs it as a deviation. Every affected verdict is downgraded to exploratory, and the remaining sealed domains are treated as exposed.

## 4. What this plan cannot guarantee

- It relies on people keeping custody. Cryptography protects the archive, not people's behaviour.
- The DA's domains may resemble existing ones by accident. A DA unfamiliar with REPAIR, MATH, CAUSAL, SCHED and ROUTE reduces this risk but does not remove it.
- If the IO and DA are recruited by the project owner, they are independent of the code but not of the project. This is disclosed. A university or community volunteer with no tie to the project would be stronger.

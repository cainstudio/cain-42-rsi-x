# Controlled audit of private assets (S1 and S2)

**PROPOSED. No private asset has been submitted, inspected or certified under this protocol.** S1 is the private engines, S2 the 439 withheld Superorganism bundles.

## What it can and cannot show
An outside auditor can check the code without the public seeing it. **The auditor does see it**, so confidentiality rests on a contract and controlled access, not on cryptography.

| | Shows | Does not show |
|---|---|---|
| Hash or commitment | The files are the same ones as before | That the code is correct, new or safe |
| Controlled run | These files gave this result there | That the result holds elsewhere |
| Source inspection | What this auditor saw, within the stated scope | Anything outside the scope |
| Signed report | Who said what, and that it was not changed | That the auditor is right |

A controlled audit is **not** a public replication and never counts as S3.

## Two separate approvals from FIRME AI
1. **Commitment:** publishing a commitment to the protected files.
2. **Access:** naming the auditor, exact commit, files, place, dates and purpose.

Neither follows from the other, and a request for certification is neither.

## Before the audit
- **Scope:** one private Git commit and a file list. For S1 the list must mark which files or versions were public earlier; those cannot be called undisclosed. Hashes of some `cain/ksr81r` files are already public.
- **Commitment:** SHA-256 over a random secret of 32 bytes followed by the sorted manifest of paths, sizes and hashes. Only this one value is published. Plain hashes of the files are not, because they would let others recognise a copy. The secret goes to the auditor, and to nobody else without approval.
- **Auditor:** a named person or company, with conflicts of interest declared. An AI auditor needs a responsible person or company who can sign the contract, and an approved place to run.
- **Contract:** confidentiality, purpose, no reuse, no training on the material, liability, destruction, and the right to publish a negative verdict.
- **Questions and pass criteria** are fixed in writing before access.

## The room
A separate computer, owned or approved by FIRME AI:
- no network, no external drives, no clipboard or file transfer out, disk encrypted;
- source mounted read-only; results go to one separate folder;
- one account per auditor, sign-in with two factors, session recorded, witness from each side;
- a clean image, with its hash and the versions of all tools recorded.

Read-only access does not stop someone photographing a screen. That risk is handled by the witness and the contract, not removed.

## The audit
| Step | S1 engines | S2 bundles |
|---|---|---|
| 1 | Open the commitment and recompute every hash | The same for all 439 |
| 2 | Inspect source against the written questions | Check each manifest and provenance record |
| 3 | Run the agreed tests with seeds chosen by the auditor | Replay all, or a random sample drawn by the auditor |
| 4 | Look for hard-coded answers, hidden inputs, network use | The same; list every failure |
| 5 | Compare public claims with what the code does | The same |

If a sample is used, the report gives its size and what it can say about the rest. A bundle that fails is reported as failed, not removed.

## Leaving the room
Only the report leaves, after both sides check that it contains no source, algorithm or secret. FIRME AI may object to a disclosure, **not to a verdict**; an unresolved objection is noted in the report.

The auditor signs with an Ed25519 key that FIRME AI never holds, and publishes the public key independently. The signed record contains: commitment, scope, protocol hash, auditor, dates, tool versions, steps done and **not** done, result per step, defects, conflicts of interest.

**Allowed wording:** "On [date], [auditor] inspected [scope] at commitment [value] under controlled access and reported [result]." Not allowed: "verified", "certified" or "independently replicated" without that scope.

## Afterwards
| Material | Kept by | Until |
|---|---|---|
| Signed report, access log, room image hash | Both | As the contract says |
| Session recording | FIRME AI | As the contract says |
| Source, working copies, notes with source | Nobody outside | Destroyed at the end, with a signed and witnessed statement |

A statement of destruction is a promise, not a proof.

## The audit stops if
The hashes differ from the commitment, the scope changes, the room gains a network connection, someone unnamed gets access, or either approval is withdrawn. The stop is recorded; no verdict is given.

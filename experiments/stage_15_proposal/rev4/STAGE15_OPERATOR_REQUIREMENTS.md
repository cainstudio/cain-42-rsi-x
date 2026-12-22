# Stage 15 rev4: independent operator requirements (blocker X2)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

**Status: OPEN. No independent operator has been identified.** No name, pseudonym, key or signature has been created for one, and none may be invented. Everything below is **PROPOSED**. A role description is not an operator.

## 1. Eligibility

The operator (IO) must:
1. be a human who is not the proposal author, not the implementation agent, and not under the project owner's direction for this work;
2. have no financial interest in a favourable Stage 15 result (signed conflict-of-interest statement, published);
3. have enough statistical and computational background to read the SAP and run the verifiers (or retain someone who does and remain accountable);
4. control a machine the development system cannot access, to act as or supervise the custodian host (`STAGE15_SEALED_DOMAIN_CUSTODY.md`);
5. agree in writing to the authority and duties below.

## 2. Authority

| Power | How it is exercised |
|---|---|
| Reject any protocol change | Any change after the operator's first signature needs the operator's signed approval; without it the change is a deviation and affected verdicts become exploratory |
| Control experiment authorization | The Ed25519 grant that unlocks any pilot or confirmatory run is issued by the operator's key, not by the development team's |
| Control sealed-data access | Every evaluation and unsealing authorization on the custodian is signed by the operator |
| Decide pre-registration choices | X4 verdict rule, X11 τ convention, X12 credit rule, X13 signature, X14 multiplicity scope, X15 missing-data rule, X16 sample sizes |
| Stop the study | At any integrity failure, or if adverse outcomes are being withheld |

## 3. Duties

1. **Witness preregistration:** check that the frozen files' hashes match the prereg and sign the freeze record.
2. **Witness deviations:** sign every deviation report, including ones that hurt the hypotheses.
3. **Preserve adverse outcomes:** publish every verdict, including NO EFFECT, INCONCLUSIVE, NOT TESTABLE and INCOMPLETE, with the same prominence as SUPPORTED.
4. **Receive pilot outputs blind:** receive only the variance estimate and the calibration results from the pilot, never treatment contrasts (`STAGE15_PILOT_PROTOCOL.md`).
5. **Produce a signed review record** at each milestone (template in §4).

## 4. Signed review record (template; unsigned)

```
cain42.stage15.operator_record.v1
milestone:            <protocol review | freeze | pilot authorization | confirmatory authorization | unsealing | final report>
operator public key:  <hex>                  (not yet created)
conflict statement:   <URL or file hash>     (not yet written)
files reviewed:       <path  sha256>  ...
decisions:            X4=<rule>  X11=<convention>  X12=<rule>  X13=<signature>  X14=<option>  X15=<option>  X16=<n or demotion>
objections raised:    ...
responses received:   ...
unresolved:           ...
adverse outcomes preserved: yes/no, list
signature:            <Ed25519 over the canonical JSON of the fields above>
```

**Records signed so far: none.**

## 5. Recruitment (for the project owner)

The project owner recruits the operator. The development system must not choose, contact or vet the candidate on its own. Suitable profiles: an academic statistician or research-methods specialist, or a staff member of an independent replication organisation. The candidate receives `STAGE15_EXTERNAL_REVIEW_PACKAGE.md` and this document.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

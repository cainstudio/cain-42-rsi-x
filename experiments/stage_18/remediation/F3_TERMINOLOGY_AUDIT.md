# F3 terminology audit

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

This audit, the audit kit and every Stage 18 tool were written by the same AI system that wrote the documents being audited. That is a conflict of interest; an independent reader should repeat it.

Scope: main README.md, EVIDENCE_INDEX.md, investors/*.md at 6c00de5; README.md of the HDA repository (192fc50) and the mission repository (a36493c). 158 lines classified: NEEDS_QUALIFIER 8, ACCURATE 147, UNVERIFIABLE 2, INACCURATE 1.

**No correction has been applied.** NONE. Corrections to main need the owner's authorization; corrections to the HDA and mission repositories need the owner's authorization for those repositories.

## Lines that need action

| Repository | File:line | Class | Why | Proposed wording |
|---|---|---|---|---|
| cain-42-rsi-x@6c00de5 | README.md:5 | NEEDS_QUALIFIER | 'independent audit' badge: the kit is independent of CAIN's implementation code, but it was written by the same AI system for the same project; it is not organisationally independent. | Label the badge 'audit kit (code-independent; written by the project)' or add that sentence beside it. |
| cain-42-rsi-x@6c00de5 | EVIDENCE_INDEX.md:15 | NEEDS_QUALIFIER | 'REPRODUCED LOCALLY' means the authors re-ran their own code on their own machine; under the Stage 18 scale this is not L3 (independent reproduction). | 'RE-RUN BY THE AUTHORS (not independent)' |
| cain-42-rsi-x@6c00de5 | investors/README.md:5 | NEEDS_QUALIFIER | same badge | same |
| cain-42-rsi-x@6c00de5 | investors/README.md:53 | NEEDS_QUALIFIER | 'independent audit kit' (same reason) | 'code-independent audit kit, written by the project' |
| cain-42-rsi-x@6c00de5 | investors/VERIFY.md:5 | NEEDS_QUALIFIER | same badge | same |
| cain-42-rsi-x@6c00de5 | investors/KEY_FINDINGS.md:65 | NEEDS_QUALIFIER | 'independent verifier' (Stage 13): independent of the search code, written by the same system. | 'a verifier that shares no code with the search engine (written by the same team)' |
| cain-42-rsi-x@6c00de5 | investors/KEY_FINDINGS.md:113 | NEEDS_QUALIFIER | 'rev5 40/40 at e96baed' was true at publication; rerun today gives 39/40 because its 'main unchanged (7a138be)' check went stale when main received documentation updates (Stage 16/17 records). | append '(40/40 at publication; 39/40 on rerun since main moved; see Stage 17 diagnosis)' |
| cain-42-rsi-x@6c00de5 | investors/KEY_FINDINGS.md:154 | NEEDS_QUALIFIER | 'independent verifier with its own interpreter': code-independent, same authors. | as above |
| cain42-hda1-stream-v2-rsi-evidence@192fc50 | README.md:46 | UNVERIFIABLE | Heading 'External verification of CAIN-42' presents reviews whose reviewers' identity, independence and scope are not verifiable; one is described as paid (a financial relationship, so not independent). Under the Stage 18 scale none of this is L3 or L4. | Rename to 'Third-party reviews reported by the project (not independently verified)'; state the payment; state that neither is an independent replication. |
| cain42-hda1-stream-v2-rsi-evidence@192fc50 | README.md:47 | UNVERIFIABLE | named reviewers credited with a signed review and a 'reproduction'; not verifiable by this audit; no reviewer contacted (prohibited without authorization) | as above; link evidence of what exactly was re-run, if any |
| cain-42-rsi-mission-2026-12-12@a36493c | README.md:14 | INACCURATE | 'complete, reproducible evidence bundle' while its own reproduction command is marked 'CAIN server only' (line 90). | 'complete evidence bundle; integrity verifiable offline (VERIFY.py); re-execution currently needs CAIN's server layout' |

All other lines are in the JSON with their classification and reason.

# Evaluator threat model

**Attackers considered:** a malicious candidate, a generator that wants better scores, one dishonest or faulty evaluator role.
**Out of scope:** local root, kernel exploits, timing side channels.

| Threat | Defence | Test | What remains |
|---|---|---|---|
| Candidate reads labels through Python objects | Labels are never in its process | A19 | none known |
| Candidate leaves its sandbox or persists | uid, namespaces, empty mounts, limits, uid-wide kill after each run | A20 | No syscall filter, no VM |
| Extra observations | Budget counted by the custodian | A21 | none known |
| Malformed or hostile output | Strict message shape, size and time limits | A12 | none known |
| Crash or hang to dodge a bad score | Zero credit, status reported | A11 | none known |
| Executor skips runs | Custodian's own expected list | A11, A15 | none known |
| Executor reports a false choice | Replay after release | A08 | Not visible before release; random candidates also mismatch |
| Score edited after signing | Signature check | A08 | none known |
| One scorer lies or has a bug | Second scorer; DISPUTED | A08, A14 | Shared misunderstanding; the second scorer to run can read the first one's file |
| Both scorers collude on values | `verify_release` recomputes scores | A24 covers the check on honest scores only | Collusion itself is not tested; not visible before release |
| Rows dropped | Coverage check by the analyst | A15 | none known |
| Rules or code changed | Hash bound into the grant; staged code is root-owned | A07 | Flaws present before authorization |
| Identity games, duplicates | Strict fields, blinding, normalized fingerprint | A09, A10 | Rewritten equivalents; recognisable code |
| Inbox tricks | Regular files owned by the generator only | A16 | none known |

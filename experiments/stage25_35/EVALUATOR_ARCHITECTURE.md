# Evaluator architecture

**Local separation: built and tested. Evaluator independence: NOT ESTABLISHED.**

| Step | Process (own uid) | Can see | Cannot do |
|---|---|---|---|
| 1. Generation | generator | its own inbox | read registry, labels, scores or mapping |
| 2. Identity | registrar | submissions, name mapping | run candidate code; read labels |
| 3. Execution | candidate, new process per run | n, budget, observations | reach files, network, other processes or earlier runs |
| 4. Task evaluation | executor and custodian | executor: observations; custodian: labels | executor: read labels or decide completeness |
| 5. Scoring | scorer A, scorer B | labels after close, blinded outputs | change the custodian's outputs |
| 6. Adjudication | adjudicator | both score files | settle a disagreement |
| 7. Statistics | analyst | blinded scores, custodian record | drop runs; see names |

Records passed between steps are signed by the role that made them. Names are opened only after the analysis is signed.

## Responsibilities and conflicts

| Responsibility | Who holds it now | Conflict | Review still needed |
|---|---|---|---|
| Candidate generator | Project | none by itself | none |
| Holdout custodian | Project | Same operator as the generator | External custodian |
| Evaluator | Project | Same author wrote both scorers | Outside code review or a second implementation |
| Statistical analyst | Project | Same author; the analysis is only descriptive | Outside statistician before any freeze |
| Scientific reviewer | **Nobody** | Role is empty | A named reviewer outside the project |

Because one party holds every filled role, CAIN-42 would still be judging CAIN-42 if this were used for a real experiment today. Separate processes stop a candidate from cheating. They do not make the judge independent, and they are not reproduction or replication.

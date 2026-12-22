# Holdout architecture comparison

**Decision: build option C, with the protocol an external custodian (option A) would need. Independent custody is NOT ESTABLISHED.**

Independent custody cannot be achieved with what this project has. There is one host, one root account and one GitHub owner. Whoever runs the candidate generator can also read every file and replace every process.

| | A. External custodian | B. Separate service, separately controlled | C. Local isolation (built) |
|---|---|---|---|
| Who can read labels | Custodian only | Service administrator | Local root |
| Must be trusted | Custodian's honesty and security | Administrator is not the project | Local operator does not use root to cheat |
| Generator process reads labels | Prevented | Prevented | Prevented (A01, A19, A20) |
| Project operator reads labels | Prevented | Prevented only if another party administers it | **Not prevented** |
| Rollback or log rewrite | Visible to the custodian's witness | Visible if the witness is separate | Visible unless root rewrites both logs |
| Implementation cost | Protocol exists; needs a remote transport | Same, plus hosting | Done |
| Operating cost | A willing outside party | Second account, administrator and credentials | One host |
| Remaining weakness | Collusion, custodian error | Shared ownership makes it C under another name | Root, kernel exploits, same author |
| Honest label | Independent custody, after human review | Independent only if the administrator is | Technical isolation |

B was rejected because the only accounts available belong to the project. A second server under the same owner would add cost and an appearance of separation, but no independence.

A hash commitment shows that data did not change. It does not keep data secret or stop anyone from reading it.

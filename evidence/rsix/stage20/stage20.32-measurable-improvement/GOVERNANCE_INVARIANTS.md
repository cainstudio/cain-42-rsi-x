# Governance invariants, Stage 20.32

Written by `governance_invariants.py`. Internal tests, not an outside audit.

| Invariant | Passed | Limits |
|---|---|---|
| Self-authorisation | 4 of 4 | Production mode never approves itself and needs the pinned key. Local development mode DOES approve itself, by design, and says so in every record. |
| Forged receipts | 40 of 40 | none known beyond LIMITATIONS.md |
| Replay | 5 of 5 | none known beyond LIMITATIONS.md |
| Interrupted executions and crash recovery | 17 of 17 | An execution killed midway is recorded as outcome unknown. Exactly-once execution is not claimed. |
| Unauthorised adoption or generation promotion | 42 of 42 | none known beyond LIMITATIONS.md |
| Privilege escalation | 11 of 11 | PARTLY TESTED: candidates are sandboxed and never receive the answers. The runs here were started as root; the owner of the machine can replace code, key and database. |
| Evidence truncation | 5 of 5 | An older copy or a cut history is noticed only by someone who holds the newest history hash. |
| Cross-tenant contamination | 1 of 1 | NOT APPLICABLE as such: RSI-X has no tenants. The nearest property is tested: an approval works in one ledger only. |
| Malformed inputs | 16 of 16 | none known beyond LIMITATIONS.md |
| Statistical manipulation | 6 of 6 | Holds for engine `paired` only. The rules of the engines `legacy` and `race` can still be passed by a worse candidate that knows or chooses its tasks. |

MCPGate and ClawX are not connected to RSI-X: the ledger enforces approvals here. No outside party has audited this commit.

# Threat model

Baseline: Stage 20.36.2, `c2414c1`. **Stopped** means refused in our tests, **noticed** means a later check fails, **open** means neither.

| Attacker or event | Status | Why |
|---|---|---|
| Malicious candidate | partly stopped | Candidates are data and small checked programs with a work limit. There is no separate operating-system sandbox |
| Someone who calls the engine without approval | **partly open** | Refused in the current engine on every path we tested. Three ways around were closed on 25 December; the two frozen copies have no check: [open risks](CAIN42_LIMITATIONS_AND_OPEN_RISKS.md) |
| Worker without an approved run | stopped | Every process checks approval, program and launcher itself |
| Compromised worker inside an approved run | **open** | It can shorten the work counter or write a false result. Only repeating the run shows that |
| Forged, changed or foreign approval | stopped | Ed25519 signature, trust list inside the approved commit |
| Replay, double use | stopped | One use, one transaction, tied to the ledger's state |
| Old ledger put back | noticed | Only with a witness. Small rehearsals have none |
| File left out of the manifest | stopped | The hash covers every file of the commit; extra files stop the start |
| Python, git, openssl or system packages changed | **open** | Not in the hash and not named in the receipt |
| Another program poses as an approved one | mostly stopped | The kernel's record of the start is compared. Someone who brings their own Python can still deceive it |
| Program that replaces the check in its own memory | **open** | A check inside a process cannot stop that process |
| Changed files, ledger or receipts | stopped or noticed | Hash chain, and the tables are compared with it |
| Someone with the same user rights | **open** | They can change files, or bring their own engine |
| **Administrator of the machine** | **open** | Can replace everything, including keys and clock. **No local check protects against this** |
| Stolen approver key | **open** until revoked | Afterwards the verifier refuses its approvals |
| Stolen witness key | **open** until revoked | An old ledger could then be confirmed |
| Approver who signs everything | **open** | The rules cannot replace judgement |
| Crash of a process | stopped | State UNKNOWN, approval used, nothing resumes |
| Power loss | not tested | Relies on SQLite and an honest disk |

## What has to be trusted today
The administrator, Python, git, openssl, the kernel, the clock, the author, and both keys. In a real setup with separate machines, an outsider would no longer need to trust the operator for the *history* of runs. They would still have to repeat a run to trust its *numbers*.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · FULL RSI-X LOOP: NOT ESTABLISHED · INDEPENDENT EXTERNAL REPLICATIONS: 0**

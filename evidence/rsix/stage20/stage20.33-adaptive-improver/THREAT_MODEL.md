# Threat model

| Who | Can do | Stopped by | Not stopped |
|---|---|---|---|
| Candidate program | Run code | Sandbox; no answers inside it; fails closed without the sandbox | An unknown hole in the kernel or Bubblewrap |
| Improver | Propose anything | Exam drawn afterwards, approval per step, receipts, strict knowledge format | Well-formed false knowledge, until the replay is run |
| Approver | Sign or refuse | Signature bound to candidate, tasks, policy, code, generation, ledger; single use; exams numbered by the witness | Approving bad work. Withholding an approval |
| Someone who can write the ledger file | Edit, cut, restore, replace, copy | Hash chain and database rules; **the witness's memory** | Nothing, if they also control the witness |
| Administrator of the machine | Replace code, keys and database | **Nothing on that machine.** Only a witness and an approver elsewhere can notice | Everything local, including a new ledger under a new name |
| Administrator of the witness | Sign false entries, stop | Its log is hash-chained and signed; adoptions still need the approver | Colluding with the ledger's owner |

A local SQLite file is not an independent trust anchor. In the recorded run, approver and witness had their own keys and processes **but ran on the same machine**, so that run is not independent.

RSI-X does not use CAIN, MCPGate or ClawX. No integration is claimed.

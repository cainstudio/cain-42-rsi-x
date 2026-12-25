# Separate machines

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `aacf91a1585aee2f42bc1750e243d4d96e952820` · 2026-12-25

**Status: NOT IMPLEMENTED.** No second machine is set up, and no production key was created.

| Part | Exists | Missing |
|---|---|---|
| Approver | `scripts/sign_campaign.py`, asks before signing | a person, a key on a machine or token of their own |
| Witness | `scripts/campaign_witness.py`, refuses a history that does not continue | another machine, another administrator, a key |
| Verification | `campaign_receipt_verifier.py`, runs anywhere | someone outside who runs it |
| Custody | trust file takes public keys only | written rules, a second person |
| Rotation and revocation | key states active, retired, revoked; list of revoked approvals | a rehearsal of it with real people |
| Recovery | `recover`, end state UNKNOWN | a rule for who may do it |
| Audit log | hash chain and signed witness entries | a copy kept elsewhere |

Order: approver key on its own device; witness on a machine under another administrator; public keys into `governance/trust.json` by a reviewed commit; one rehearsal; one planned revocation; verification by an outsider.

The tests run approver, witness and launcher on one machine. They show that the programs work together. They do not show separation.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

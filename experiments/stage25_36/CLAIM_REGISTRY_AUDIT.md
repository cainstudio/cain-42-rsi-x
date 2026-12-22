# Claim registry audit

Registry: `experiments/stage25_33/CLAIM_REGISTRY.json`, now version 3 with 19 claims. No claim is SUPPORTED.

## Added

| Claim | Status | Why not higher |
|---|---|---|
| Receipt replay protection | PARTIAL | No outside review; depends on a checkpoint process on the same host |
| Receipt authenticity | PARTIAL | No real approver key; control of the trust store decides everything |
| Ledger truncation detection | PARTIAL | The host administrator can roll back both sides |
| Evaluator validity | PARTIAL | Fixture data; one author |
| External witness independence | NOT ESTABLISHED | No outside operator |
| Scientific endpoint validity | NOT ESTABLISHED | Draft only; no calibration or justified threshold |

Holdout custody was already covered by two claims: local isolation (PARTIAL) and independent custody (NOT ESTABLISHED).

## Changed

- **Governance enforcement:** the three old gaps now point to their own claims. Status stays PARTIAL.
- **Successor-improver improvement:** the pilot's −0.05894 is no longer cited as evidence about it. Status stays NOT SUPPORTED.

## Remediation steps

Each of the three fixes records eight separate steps, from *vulnerability identified* to *fix independently reproduced*. *Fix authorized* is PARTIAL: the owner instructed it, but no signed receipt exists. The last two steps are NO, and the verifier refuses any other value.

## What the verifier now checks

`python3 scripts/verify_claim_registry.py`

- Every cited file exists **and matches its recorded hash**
- Adversarial results and governance control results come from the current source code
- Each fix has working defence-removal controls
- Required claims are present, locked statuses unchanged, and the README table agrees
- Documents alone support only "architecture specified"

Eleven tamper tests confirm that it notices these changes (`ClaimRegistryTamper`).

**Limit:** hashes show that evidence has not changed since it was recorded. Someone who changes the evidence can also record the new hash, so review of each change still matters.

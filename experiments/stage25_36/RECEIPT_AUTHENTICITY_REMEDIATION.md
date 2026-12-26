# Receipt authenticity: remediation

**Implemented and attacked locally. No real approver key exists yet, and nothing has been independently reviewed.**

## Scheme

| Item | Choice |
|---|---|
| Signature | Ed25519 (RFC 8032), through the OpenSSL command line |
| Signed message | Canonical JSON of `{"type": "cain42.execution_receipt.v2", "body": …}`. The type stops a signature made for one kind of record from being used for another |
| Private key | PKCS#8 PEM, file mode 0600, never inside the repository |
| Public key | SubjectPublicKeyInfo PEM, identified by the SHA-256 of its DER form |
| Trust | `trust_store.json`, outside the repository and not writable by group or others |

Each trusted key lists its role, owner, allowed operations, status and validity dates. A receipt is refused if its key is unknown, revoked, retired, expired, in the wrong role, not allowed that operation, or owned by someone other than the named approver. Unexpected fields are refused too.

## Keys

```bash
python3 -m governance.signing generate --private-key KEY.pem > KEY.pub     # on the approver's own machine
python3 -m governance.signing trust  --store trust_store.json --public-key KEY.pub --principal NAME --operation RUN_EXPERIMENT
python3 -m governance.signing retire --store trust_store.json --key-id ID
python3 -m governance.signing revoke --store trust_store.json --key-id ID
```

- **Rotation:** trust the new key, then retire the old one. Old receipts can still be read for audit but no longer authorize anything.
- **Compromise:** revoke the key. All its signatures stop counting, including old ones, because the thief can choose any date. Unused receipts must be issued again. Actions taken under that key need review.
- Neither step can be reversed.

## Attacks tested

Forged receipts using everything a verifier holds, a change to each signed field in turn, wrong and unknown keys, malformed signatures, retired, revoked and expired keys, a key used outside its role, operations or owner, a signature from another record type, a downgrade to HMAC, and an unsafe or altered trust store. All were refused. Tests: `ReceiptAuthenticity`. Five removed defences were each noticed (group B).

## Trust assumptions and limits

- **Whoever can choose or replace the trust store decides who is trusted.** The runner reads its location from an environment variable. In real use the store must be owned by root and the runner's environment controlled by someone other than the runner.
- A signature shows that a key was used. It does not show who used it or that they understood the request.
- Keys are ordinary files, with no hardware protection.
- `experiments/campaign4f6/fail_closed_guard.py` still uses HMAC. It is an extra check after the main guard and cannot authorize anything alone. It was left unchanged because earlier evidence records its hash.

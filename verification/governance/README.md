# Independent Governance Verifier

This verifier checks CAIN-42 RSI-X governance evidence **without importing the primary scoring/evaluation implementation** (`improver.evaluation_engine`, etc.).

It verifies:
- Audit ledger hash chain integrity (SHA-256 hash-chained entries)
- Merkle root computability over ledger entry hashes
- Ed25519 receipt signatures against trusted governor public keys
- Receipt schema / required fields
- Policy hash binding
- Receipt payload-hash binding (when payload is supplied)

## Run

```bash
python3 verification/governance/independent_governance_verifier.py \
  --ledger experiments/governed_campaign/audit_ledger.jsonl \
  --trust-roots experiments/governed_campaign/trust_roots.json \
  --policy experiments/governed_campaign/policy.json \
  --expected-policy-hash <policy_sha256_hex>
```

## Trust model

- Trust roots are public keys only (`trust_roots.json`).
- Governor private keys must **not** be committed or exposed to the improver.
- A valid signature means the trusted governor key signed that exact receipt body; it does **not** by itself prove the experiment outcome was scientifically correct.
- Scientific claims require independent evaluation/reproduction beyond governance verification.

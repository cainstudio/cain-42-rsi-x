# CAMPAIGN4C Interruption Forensics (Stage 25.22)

## Baseline
- Stage 25.21 reported campaign4c as PARTIAL/INTERRUPTED; receipt consumed, retry blocked fail-closed.
- Auth artifacts inspected: `/tmp/cain42_25_19_run_campaign4c_dev/` (local disposable environment).

## Receipt/ledger evidence
- receipt.json: rcpt-44da4a428651863f1425bd9f (ISSUED, not consumed)
- receipt2.json: rcpt-67da51fa4baee49b2b0a57d4 (ISSUED then CONSUMED)
- Ledger rows: rcpt-44da... ISSUED; rcpt-67da... CONSUMED
- Ledger log: RECEIPT_ISSUED rcpt-44da..., RECEIPT_ISSUED rcpt-67da..., RECEIPT_CONSUMED rcpt-67da...

## Protected-state comparison (disposable copy vs canonical repo copy)
Compared `experiments/campaign4c/` files:
- Changed: `CAMPAIGN4C_REPORT.md` (hash differs)
- Unchanged: CAMPAIGN4C_RESULTS.json, CAMPAIGN4C_STATUS.json, other listed artifacts (same hash)

## Classification
**PARTIALLY_COMMITTED / INTERRUPTED** (not provably complete).

Rationale: receipt rcpt-67da... was atomically CONSUMED (durable). Process was interrupted mid-run. At least one output file (REPORT) changed; key result/status files remained unchanged relative to original copy. Completion cannot be established without full output/evidence verification.

## Recovery decision
- Do NOT reuse consumed receipt (fail-closed; confirmed by retry attempt).
- Do NOT silently claim completion.
- Safe next step requires: new signed receipt + clean disposable rerun + post-run hash/evidence verification. Interrupted partial outputs in disposable copy are not canonical evidence.

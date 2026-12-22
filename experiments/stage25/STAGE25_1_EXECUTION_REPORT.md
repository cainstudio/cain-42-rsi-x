# STAGE25_1 Execution Report

Canonical starting HEAD: `456efaf`
Date: 2026-12-22
Status: **PARTIAL** (verifier semantic suite expanded/tested; not full governance security proof)

## Baseline preserved
- Local/remote HEAD verified at start: 456efaf.
- Stage 25 baseline audit + salt provenance clarification preserved.
- Frozen prereg `PREREG_DIAGNOSTIC_V2.json` unchanged.
- Untracked `experiments/campaign4f10/operation_auth.py` not modified.

## Verifier changes (actual)
`verification/independent_governance_verifier.py` extended with:
- expiry check (`--now-utc`)
- actor binding (`--expected-actor`)
- policy hash binding (`--expected-policy-hash`)
- required execution-record enforcement (`--require-execution-record`)
- execution-record receipt/payload binding
- altered execution result hash binding (`--result-file`)
- revocation detection from ledger events
- duplicate consumption / replay detection (`receipt_replayed_duplicate_consumption`)
- duplicate issuance detection
- required external checkpoint enforcement + anchor metadata/root checks
- merkle proof verification option (`--merkle-proof`, `--leaf-hash`)

## Fixture suite (independent subprocess harness)
Harness: `experiments/stage25/run_verifier_fixture_suite.py` (runs verifier as separate process, checks exit/structured errors).
Results: `experiments/stage25/verifier_fixture_suite_results.json` — **18/18 PASS**.

Covered cases (all rejected for intended reason / accepted when valid):
- valid positive (accepted)
- invalid signature
- payload hash mismatch / altered payload file
- wrong operation / target / actor / policy hash
- expired receipt
- missing execution record (required)
- altered execution result hash
- missing external checkpoint (required)
- checkpoint not externally anchored
- checkpoint merkle root mismatch
- replay/duplicate consumption (detected)
- revoked receipt
- broken hash chain
- receipt absent from ledger

## Gaps / limitations
- Not every rule in the mandate has a dedicated fixture yet (wrong receipt ID field alone, duplicate issuance, truncated-ledger semantic distinct from missing receipt, invalid merkle proof, invalid checkpoint signature/trust-anchor cryptographic verification beyond metadata, adversarial combinations matrix, mutation-per-field matrix).
- External checkpoint "authenticity" is metadata-level only (anchor_type/ref present) unless a real external anchor signature scheme is integrated.
- Verifier tests do not prove OS isolation, full gateway security, or RSI closure.
- Clean-environment rerun not executed in this turn.

## Verdict
PASS (for covered fixture suite) / PARTIAL (for full Stage 25.1 mandate).

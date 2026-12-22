# PREREG_DIAGNOSTIC_V2 Salt/Provenance Clarification

Subject: `experiments/campaign4f19/PREREG_DIAGNOSTIC_V2.json`
Historical file SHA256: `f9f7dbe4416e61e83c65a55112d5749cfb3368aaba0cae7e959dc4b91449e961` (unchanged)

## Observed discrepancy
- `created_utc`: `2026-12-22`
- `provenance.starting_commit`: `70a57b5`
- Git commit: `1724693b720b84f61d22bfa576aa1345d0308879` (2026-12-22 17:46:16 +0000)
- Evaluation salt: `RSIX-C4-DIAG-V2-2026-12-23` (contains 2026-12-23)

## Evidence inspected
- Prereg JSON content and SHA256 manifest.
- Git commit metadata for 1724693.

## Assessment
- **Confirmed:** the salt string date (2026-12-23) differs from prereg creation/commit date (2026-12-22).
- **Not confirmed:** intent (planned run date label vs typo) cannot be established from available repository evidence alone.
- **Integrity impact:** no hash mismatch; prereg was frozen before any new evaluation was run (no diagnostic eval executed). The discrepancy is a provenance naming inconsistency, not evidence of post-hoc result editing.

## Action
- Historical prereg NOT modified.
- Discrepancy disclosed publicly in this file.
- Before using this prereg for a confirmatory/diagnostic run, either (a) document an explicit operator rationale for the salt date with signed evidence, or (b) freeze a new preregistration with consistent provenance fields and a new hash. Any new run must cite which prereg hash governs it.

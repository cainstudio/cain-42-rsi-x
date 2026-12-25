# Verifier Specification

## Entry point
`python3 verification/offline_verifier.py --root .`

## Checks (high level)
- Required dirs/files exist.
- SHA256SUMS entries match actual files.
- Critical artifact coverage in SHA256SUMS (excludes SHA256SUMS self-hash).
- Generation lineage continuity (parent inherited == previous adopted for mechanism/policy).
- Per-generation config/mechanism/policy/manifest consistency.
- Summary metrics match stats and generation evaluation sealed means.
- Invention provenance counts match files; invention code hashes/sandbox validity checked.
- Preregistration presence and hash binding when summary includes it.
- Second-order/compounding/transfer artifacts present.

## Trust model
- Verifier does not execute candidate artifacts for scoring; it validates evidence/artifacts.
- Verifier fails on semantic inconsistency, not only checksum mismatch.
- Verifier is not an external trust anchor.

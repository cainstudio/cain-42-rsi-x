# STAGE25_17 Manifest Discrepancy Resolution

## Discrepancy
Stage 25.16 audit found 1 hash mismatch in 739-item inventory: `verification/SHA256SUMS.txt`.
- Inventory expected (from 25.15 inventory): `76f2305a76a64302728ee7ad0e69f4bac6be386fb6c6a3979008080e5bc00f22`
- Actual at commit 3f7065a: `37c8bcbed6b9922488eddd9bc77ab77ac268132f8bac02369c7e93b267b78b48`
- Hash at parent 196c351: `76f2305a76a64302728ee7ad0e69f4bac6be386fb6c6a3979008080e5bc00f22` (matches inventory)

## Explanation (evidence-backed)
The inventory was generated during commit 3f7065a creation, then `verification/SHA256SUMS.txt` was updated to include the new stage25_15 files before commit. This created a self-referential timing mismatch for SHA256SUMS only. All other 738 files matched.

## Resolution
- Historical mismatch preserved (not rewritten).
- New manifest procedure: hash evidence artifacts; exclude the manifest file itself from its own hash list; record generation commit/time; fail closed on unexplained mismatches.
- Versioned manifest: `STAGE25_17_VERSIONED_MANIFEST.json`.

# RSI-X Stage 20 Public Evidence (20.24 checkpoint / 20.25 / 20.26 / 20.27 publication)

This directory publishes the **inspectable evidence package** for the Stage 20.24 preserved checkpoint and the published Stage 20.25–20.26 engineering increments on `cainstudio/cain-42-rsi-x`.

**Canonical published implementation branch:** `rsix-max-evolution-2026-12-25`  
**Published HEAD (verified):** `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97`  
**Baseline:** `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1` (`audit/stage20.14-local-hardening` HEAD; supplied `f2698b8` is an ancestor)

## What is here
- [`PUBLIC_EVIDENCE_RELEASE.md`](./PUBLIC_EVIDENCE_RELEASE.md) — human-readable publication report.
- [`STAGE20_27_PUBLICATION_REPORT.md`](./STAGE20_27_PUBLICATION_REPORT.md) — this publication increment report.
- [`INDEPENDENT_REVIEW_GUIDE.md`](./INDEPENDENT_REVIEW_GUIDE.md) — how to challenge/reproduce.
- [`evidence_manifest.json`](./evidence_manifest.json) — machine-readable manifest (SHA256, provenance, claim, limitations).
- [`evidence_inventory.json`](./evidence_inventory.json) — machine-readable inventory.
- [`stage20.24-checkpoint/`](./stage20.24-checkpoint/) — preserved unpublished checkpoint (bundle + patch + raw results). **NOT INTEGRATED.**
- [`stage20.25-receipt-provenance/`](./stage20.25-receipt-provenance/) — stage index.
- [`stage20.26-authorization-ledger/`](./stage20.26-authorization-ledger/) — stage index.

## Status boundaries (do not overread)
- **Local-dev authorization/ledger is local enforcement only** (not CAIN governance, not MCPGate, not independent approval, not external trust anchor).
- **Stage 20.24 checkpoint is preserved but NOT integrated** into the published branch.
- **No independent external security audit. No independent scientific replication (0).**
- **AGI: NOT ESTABLISHED. Scientific RSI: NOT ESTABLISHED. LEVEL E: NOT ESTABLISHED.**

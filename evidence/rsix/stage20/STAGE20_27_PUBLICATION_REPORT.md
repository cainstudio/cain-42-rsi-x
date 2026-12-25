# STAGE 20.27 PUBLICATION REPORT

## A. Verified repository state
- Starting (verified published) commit: `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97` (`rsix-max-evolution-2026-12-25`, local=remote verified)
- Publication branch: `stage20.27-public-evidence-release` (created from 304c6e0)
- Final commit: see git log on this branch (publication commit)
- Baseline: `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1`; supplied ancestor `f2698b8097ef81dc9fcaf2b81dc0e85ee633414a`

## B. Evidence inventory
- Manifest: `evidence/rsix/stage20/evidence_manifest.json` (SHA256 per artifact)
- Inventory: `evidence/rsix/stage20/evidence_inventory.json`
- Published: Stage 20.25/20.26 source/test/doc/schema evidence references + Stage 20.24 checkpoint bundle/patch/raw results + publication docs.
- Withheld: no secret/private credential material published; raw session-state paths not presented as public repro paths. Original bundle/results were copied into repo as preserved artifacts after secret-pattern scan of live results (no matches).
- Redacted: none required.

## C. Historical checkpoint
- Commit: `d021ae5093d4d2aaa34885798abf5e8d5661ae46`
- Bundle SHA256: `e6f7f69eee318a74f8f86cb71fdd443f56c248836aa7eb1f3a9a718d00c43d83`
- Bundle verify: OK (`git bundle verify`); contains d021ae5; requires 4bdea26/6ad76a7/9393ea4.
- Published location: `evidence/rsix/stage20/stage20.24-checkpoint/`
- **NOT INTEGRATED** (diverges from 304c6e0; overlapping core files require 3-way reconciliation).

## D. Stage 20.25 and 20.26
See `PUBLIC_EVIDENCE_RELEASE.md` for implementation/test/CI details and exact run IDs/URLs.

## E. Reproduction
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x
cd cain-42-rsi-x
git checkout stage20.27-public-evidence-release  # or the published commit
python3 -m pip install pytest
python3 -m pytest -q tests/receipts tests/adversarial tests/isolation tests/governance tests/authorization
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
python3 evidence/validate_registry.py
# checkpoint provenance
git bundle verify evidence/rsix/stage20/stage20.24-checkpoint/rsix-stage20-24-governance.bundle
sha256sum -c <(echo "e6f7f69eee318a74f8f86cb71fdd443f56c248836aa7eb1f3a9a718d00c43d83  evidence/rsix/stage20/stage20.24-checkpoint/rsix-stage20-24-governance.bundle")
```

## F. Claim matrix
See `PUBLIC_EVIDENCE_RELEASE.md` (Implemented/Tested/Locally verified/Clean-checkout verified/Published/CI-confirmed/Independently audited/Scientifically replicated).

## G. Outstanding work
Checkpoint integration; mandatory-by-default adoption enforcement across all entry points; receipt-consumption-to-adoption atomic binding; process-level concurrency tests; crash-recovery verification; CAIN/MCPGate/ClawX integration; independent approval/external trust anchor; sandbox/host assurance; independent audit; scientific replication.

## H. CI results
To be recorded for the exact final publication commit after push (see GitHub Actions run URLs). Prior published commits already CI-confirmed (listed in PUBLIC_EVIDENCE_RELEASE.md).

## I. Next engineering increment
Stage 20.28 (highest value): integrate checkpoint d021ae5 onto 304c6e0 via file-by-file 3-way reconciliation (6 overlapping core files), add regression tests for every reconciliation decision, then implement receipt-consumption-to-adoption atomic binding + process-level concurrency test harness; publish with CI on exact commit.

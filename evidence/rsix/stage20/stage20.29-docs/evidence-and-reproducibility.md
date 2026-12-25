---
title: "Evidence and Reproducibility | CAIN-42 RSI-X"
description: "Public evidence, manifests, hashes, CI, and reproduction commands for CAIN-42 RSI-X."
---

# Evidence and Reproducibility

## Public evidence
- Stage 20 evidence index: [../evidence/rsix/stage20/README.md](../evidence/rsix/stage20/README.md)
- Manifest (SHA256/provenance): [../evidence/rsix/stage20/evidence_manifest.json](../evidence/rsix/stage20/evidence_manifest.json)
- Claim/limits report: [../evidence/rsix/stage20/PUBLIC_EVIDENCE_RELEASE.md](../evidence/rsix/stage20/PUBLIC_EVIDENCE_RELEASE.md)

## Reproduce (local)
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x
cd cain-42-rsi-x
python3 -m pip install pytest
python3 -m pytest -q tests/receipts tests/adversarial tests/isolation tests/governance tests/authorization
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
python3 evidence/validate_registry.py
```

## CI (published commits)
See the Stage 20 public evidence report for exact run IDs/URLs for Stage 20.25/20.26/20.27 publication commits.

## Historical checkpoint
Stage 20.24 checkpoint (`d021ae5`) is preserved as bundle+patch+raw results under `evidence/rsix/stage20/stage20.24-checkpoint/` and is **NOT INTEGRATED**.

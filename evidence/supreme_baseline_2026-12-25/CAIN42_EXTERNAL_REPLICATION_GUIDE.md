# CAIN-42 External Replication Guide (Planning / Baseline)

**Version:** 0.1-DRAFT  
**Date:** 2026-12-25  
**Status:** Guide for verification/replication planning. Not a claim of successful independent replication.

## 1. What an independent verifier can verify today (public baseline)

At commit `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` (canonical RSI-X baseline named in this audit):

1. Clone repo and checkout exact commit.
2. Verify file inventory and hashes/manifests.
3. Run offline verifier/tamper tests included in repo (local verification only).
4. Recompute published statistical artifacts from raw outputs where scripts/data permit.
5. Confirm negative/inconclusive second-order result remains present.

Suggested commands (example):

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
git checkout e49e58dd679c0f1297c8a4c00f3d167e4bae0f54
sha256sum README.md CURRENT_STATUS.md LIMITATIONS.md status.json
python3 verification/offline_verifier.py
python3 verification/tamper_tests/tamper_test.py
python3 -c "import json; d=json.load(open('experiments/campaign2/second_order_campaign2.json')); print(d['delta_mean'], d['ci95_lo'], d['ci95_hi'], d['p_one_sided'], d['conclusion'])"
```

**Interpretation:** passing local checks is local verification, not independent external replication.

## 2. What requires additional access/artifacts

- Stage 20.36 source/branch/commit object verification (cf4a0939 not locally readable in this workspace).
- Governance test execution on a clean pinned commit containing `governance/` and `tests/governance/`.
- MCPGate/ClawX implementation and deployment architecture (if external/private).
- Key-custody / witness / production deployment evidence.
- Any protected engine code (`cain/ksr81r`, `cain/meta_v3`, `cain/rsi42`, Superorganism bundles) - not public.

## 3. Independent replication protocol (required for replication claim)

1. Independent operator (not CAIN/Firme AI) obtains public package and records environment.
2. Pins exact commit/tag and verifies checksums.
3. Runs preregistered evaluation commands without modifying frozen evidence.
4. Publishes raw outputs, logs, hashes, and environment manifest.
5. Compares to published claim registry.
6. Reports pass/fail/inconclusive and deviations.
7. CAIN does not edit historical evidence; discrepancies become new evidence entries.

## 4. Challenge procedure (proposed)

External researchers may submit:
- forged receipt / invalid signature cases,
- replay/truncation attempts against ledger model,
- manifest mismatch cases,
- entrypoint bypass proofs,
- reproduction mismatches,
- statistical re-analysis.

Required submission package: exact commit, commands, environment, observed output, expected output, impact, and suggested claim-registry status change.

## 5. Claim status rule

A claim becomes `INDEPENDENTLY REPRODUCED` only when an independent operator reproduces it on a declared commit/package and publishes verifiable evidence. Until then: `INDEPENDENT EXTERNAL REPLICATIONS: 0`.

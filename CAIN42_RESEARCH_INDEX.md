# CAIN-42 Unified Research Index

**Status:** Public research index (evidence-navigation aid).  
**AGI:** NOT ESTABLISHED.  
**RSI:** EXPERIMENTAL.  
**Full RSI:** NOT ESTABLISHED.  
**Independent external replications:** 0 (none documented).  
**CRYPTON:** Experimental toy-cryptographic research only; **no real-world cryptographic break claimed**.

This index connects the three CAIN-42 research systems and points to the public evidence needed to inspect, reproduce, and challenge their claims. It is not a claim of scientific validation, product readiness, or AGI.

## Systems

| System | Role | Primary public entry point |
|---|---|---|
| **RSI-X** | Recursive self-improvement research (G0–G10 synthetic-harness evidence package) | https://github.com/cainstudio/cain-42-rsi-x |
| **HEARTFORGE** | Model-development / research infrastructure (small CPU-feasible baseline + experiment loop) | https://github.com/cainstudio/cain-42-heartforge |
| **CRYPTON** | Experimental mathematical/cryptanalytic research on authorized toy ciphers (lives inside HEARTFORGE research branches) | https://github.com/cainstudio/cain-42-heartforge/blob/research/crypton-genesis-vii/CRYPTON_README.md |

## 1) RSI-X (Recursive Self-Improvement)

- Repo: https://github.com/cainstudio/cain-42-rsi-x
- Default branch: `main` (published evidence package)
- Evidence index: https://github.com/cainstudio/cain-42-rsi-x/blob/main/EVIDENCE_INDEX.md
- Current status: https://github.com/cainstudio/cain-42-rsi-x/blob/main/CURRENT_STATUS.md
- Reproducibility: https://github.com/cainstudio/cain-42-rsi-x/blob/main/REPRODUCIBILITY.md
- Acceptance matrix: https://github.com/cainstudio/cain-42-rsi-x/blob/main/ACCEPTANCE_MATRIX.md
- Offline verifier: https://github.com/cainstudio/cain-42-rsi-x/blob/main/verification/offline_verifier.py

**What RSI-X currently shows (scoped):** local, synthetic-harness G0–G10 evidence with preserved lineage, controls/ablations, and a local offline verifier/tamper tests.  
**What RSI-X does NOT show:** AGI, full RSI, statistically supported second-order RSI, sustained compounding, real-world transfer, or independent external replication.

## 2) HEARTFORGE (Research & Evolution Infrastructure)

- Repo: https://github.com/cainstudio/cain-42-heartforge
- Default branch: `main` (small baseline + smoke tests + audit docs)
- Main README: https://github.com/cainstudio/cain-42-heartforge/blob/main/README.md
- Main status: https://github.com/cainstudio/cain-42-heartforge/blob/main/STATUS.json
- Main acceptance matrix: https://github.com/cainstudio/cain-42-heartforge/blob/main/ACCEPTANCE_MATRIX.md

**Research branches (contain substantial experiment evidence not fully merged into main):**
- `research/crypton-genesis-vii` (HEAD `178b4422998b228ec95d7f4f483decdf685b3a67`): CRYPTON genesis evidence, reports, verifiers.
- `research/integration-viii-evolution` (HEAD `e37afbe861955f70ec70ce1fb7e8f53c0cc425fa`): governed experiment framework, authorization gate, verifier, CI, reconciliation artifacts.
- `research/crypton-genesis-vi` (HEAD `8cdbdc2be56f557910f1d0ee2120d909f2a26b1d`): CRYPTON V2 recalculation verifier + benchmark_v2 baseline record.

**What HEARTFORGE main shows (scoped):** a tiny CPU-feasible transformer baseline, disjoint train/val/test split, controlled experiment loop, SHA256 evidence manifests, and smoke tests.  
**What HEARTFORGE does NOT show:** frontier-scale training, AGI, proven RSI, or independent external replication.

## 3) CRYPTON (Experimental Cryptographic Research)

CRYPTON is an experimental research track inside HEARTFORGE. It is **not** a separate repository and **not** a claim of real-world cryptographic capability.

- CRYPTON README (genesis-vii): https://github.com/cainstudio/cain-42-heartforge/blob/research/crypton-genesis-vii/CRYPTON_README.md
- Research evidence index (genesis-vii): https://github.com/cainstudio/cain-42-heartforge/blob/research/crypton-genesis-vii/RESEARCH_EVIDENCE_INDEX.md
- V2 preregistration (genesis-vi): https://github.com/cainstudio/cain-42-heartforge/blob/research/crypton-genesis-vi/crypton/reports/benchmark_v2/PREREGISTRATION.md
- V2 result (genesis-vi): https://github.com/cainstudio/cain-42-heartforge/blob/research/crypton-genesis-vi/crypton/reports/benchmark_v2/result.json
- V2 analysis (genesis-vi): https://github.com/cainstudio/cain-42-heartforge/blob/research/crypton-genesis-vi/crypton/reports/benchmark_v2/ANALYSIS.md
- V2 independent recalculation verifier (genesis-vi): https://github.com/cainstudio/cain-42-heartforge/blob/research/crypton-genesis-vi/crypton/verify_benchmark_v2.py

**Scope / limitations:** Toy SPN / synthetic targets only. Small samples. No real-world cryptographic break claim. Internal verifier/recalculation is not external replication.

## Shared Evidence & Verification

- Machine-verifiable publication status (this audit): `CAIN42_PUBLICATION_STATUS.json`
- Publication-status validator (queries live public GitHub API): `validate_publication_status.py`
- Audit report: `CAIN42_AUDIT_REPORT.md`

Verification categories (kept distinct):

| Evidence category | What it establishes |
|---|---|
| Published files | Public availability |
| Hash verification | File integrity |
| Reproduction | Ability to reproduce specified results |
| Internal verification | Checks within the project's verification framework |
| Independent replication | Results independently reproduced by an external party |
| Scientific validation | Evidence supporting a research claim |

One category does **not** automatically establish the next.

## Known Publication Discrepancy (reconciled here)

`GITHUB_PUBLICATION_STATUS.json` on HEARTFORGE research branches `research/crypton-genesis-vii` and `research/integration-viii-evolution` records `local_head/remote_head` as `3143a371a0e80496d24569aedfd26dd70638b293`, but the live remote heads observed during this audit were `178b4422998b228ec95d7f4f483decdf685b3a67` (crypton-genesis-vii) and `e37afbe861955f70ec70ce1fb7e8f53c0cc425fa` (integration-viii-evolution). The `3143a371` commit was not found in fetched remote refs. This index treats the live remote branch heads as current.

## How to Inspect (quick)

```bash
# RSI-X local verification (internal consistency)
git clone https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .

# HEARTFORGE main smoke tests
git clone https://github.com/cainstudio/cain-42-heartforge.git
cd cain-42-heartforge
python3 tests/test_smoke.py

# CRYPTON V2 verification (on research branch)
git fetch origin research/crypton-genesis-vi
git worktree add /tmp/hf-crypton-vi origin/research/crypton-genesis-vi
cd /tmp/hf-crypton-vi
python3 crypton/verify_benchmark_v2.py
```

## Limitations

- This index improves discoverability; it does not create new scientific results.
- No independent external replication is documented.
- HEARTFORGE research evidence is distributed across multiple research branches; default-branch integration remains a review/human-merge decision.
- All claims remain bounded by the evidence linked above.

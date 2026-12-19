# Reproducibility

## Status
- **Local verification:** PASS (offline verifier + tamper tests) on 2026-12-19.
- **Independent external replications:** 0.
- **Public reproducibility status:** PARTIAL UNTIL EXTERNAL REPLICATION.

Local verification is not independent replication.

## Quick verify (no mutation of historical results)

```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

Expected: JSON reports with `"ok": true`.

## What the verifier checks
- Required directories/files exist (generations G0-G5, experiments, reports, inventions, verification).
- `verification/SHA256SUMS.txt` hashes match current files.
- Generation lineage consistency (each generation inherits prior adopted mechanism/policy).
- Summary numbers match statistics artifacts.
- Invention provenance counts match candidate/validated files.
- Preregistration exists and has required fields.
- Second-order/compounding/transfer artifacts exist.

## Tamper test
`verification/tamper_tests/tamper_test.py` copies the package to a temp dir, tampers with summary/lineage/invention files, and confirms the verifier detects the tampering.

## Full rerun (will execute experiments; use with care)

Baseline pipeline (G0-G5 + reports/stats):
```bash
python3 run_rsix.py run --out .
```

Campaign 2 (G6-G10 + second-order/transfer/compounding campaign artifacts):
```bash
python3 run_campaign2.py
```

**Warning:** `run_campaign2.py` mutates campaign artifacts/reports. Do not rerun it merely to "confirm publication". For publication verification, use the offline verifier and tamper tests.

## Environment
- Python 3 (stdlib only; no external dependencies).
- Platform used for original local run: Linux (recorded in environment during run; see reports).
- Determinism: runs use fixed seeds/salts recorded in preregistrations/configs.

## Evidence boundaries
- G0-G5 baseline is frozen under `experiments/baseline_snapshot/`.
- G6-G10 are recorded as generation snapshots under `generations/G6..G10/`.
- Human-authored vs machine-authored components are disclosed in `inventions/INVENTION_PROVENANCE.md`.

## Reproduce the C3 pilot/calibration (research branch; small, underpowered)

These runs write only under `experiments/c3_selection_power/` (use a new `--out` filename to avoid overwriting published raw outputs):

```bash
python3 experiments/c3_selection_power/run_c3.py --mode c3a --episodes 4 --dev-per-domain 2 --val-per-domain 2 --val-seeds 1 --discovery-budget 12 --eval-budget 12 --out experiments/c3_selection_power/calibration_c3a_rerun.json
python3 experiments/c3_selection_power/run_c3.py --mode c3b --power-episodes 8 --screen-episodes 1 --policy-candidates 4 --dev-per-domain 2 --val-per-domain 2 --val-seeds 1 --discovery-budget 12 --eval-budget 12 --out experiments/c3_selection_power/pilot_c3b_rerun.json
```

Expected interpretation: pilot/calibration only; CIs are wide and results were inconclusive/not supported.

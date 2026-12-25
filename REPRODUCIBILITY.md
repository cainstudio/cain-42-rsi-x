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
python3 -B run_rsix.py run --approver local-dev --out /tmp/rsix-run   # a new folder; never the checkout
python3 -B verification/ledger_verifier.py /tmp/rsix-run/governance/ledger_export.json
```
Since Stage 20.31 this needs Linux, root, Bubblewrap, libseccomp and a clean commit, and there is no default approver. `local-dev` means that the program approves itself. The published G0 to G5 numbers come from the first campaign's code: use `verification/reexecute.py`.

Campaign 2 (G6-G10 + second-order/transfer/compounding campaign artifacts):
```bash
python3 -B run_campaign2.py      # refused without a signed approval, see improver/governance/entry.py
```
To repeat the published numbers no approval is needed: check out `main` and run `python3 -B verification/reexecute.py`. It works on a copy and compares every file. On this branch only G0 to G5 can be repeated that way, because programs need an approval since Stage 20.31.

**Warning:** `run_campaign2.py` mutates campaign artifacts/reports. Do not rerun it merely to "confirm publication". For publication verification, use the offline verifier and tamper tests.

## Environment
- Python 3 (stdlib only; no external dependencies).
- Platform used for original local run: Linux (recorded in environment during run; see reports).
- Determinism: runs use fixed seeds/salts recorded in preregistrations/configs.

## Evidence boundaries
- G0-G5 baseline is frozen under `experiments/baseline_snapshot/`.
- G6-G10 are recorded as generation snapshots under `generations/G6..G10/`.
- Human-authored vs machine-authored components are disclosed in `inventions/INVENTION_PROVENANCE.md`.

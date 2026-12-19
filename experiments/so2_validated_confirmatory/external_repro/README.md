# SO2 external reproduction package

This package is deliberately independent of CAIN-42's reports and status claims. Use the raw data and the code below to test the published summary yourself. Do **not** read `status.json`, `RSIX_RESEARCH_UPDATE_2026-12-18.md`, or any report to decide what result is expected.

## Contents

- `verify_summary.py` — stdlib-only; recomputes group means, paired deltas, bootstrap CIs, permutation p-values, Holm adjustment, and the decision gate directly from `results.json`.
- `reproduce_from_scratch.sh` — optional fresh-data run with a new output file. It does not overwrite published raw outputs.
- `ARTIFACT_SHA256.txt` — added after data publication; hashes of the raw artifacts.

## Verify the published raw evidence

From the repository checkout on `research/audit-and-c2plus`:

```bash
python3 experiments/so2_validated_confirmatory/external_repro/verify_summary.py \
  experiments/so2_validated_confirmatory/results.json \
  experiments/so2_validated_confirmatory/summary.json
```

The script exits 0 only if the recomputed values match the published summary within tolerance. A mismatch invalidates the publication; do not assume the summary is correct.

## Fresh-data reproduction (independent confirmation, not a rerun of the published result)

```bash
bash experiments/so2_validated_confirmatory/external_repro/reproduce_from_scratch.sh
```

This writes `experiments/so2_validated_confirmatory/results_external_repro.json` and `summary_external_repro.json`. These are new data, not replacements. A fresh run is an independent check only if performed by an independent operator/environment and reported as such.

## Required preregistration checks

Before trusting any SO2 result, verify:

```bash
git show <data-generation-commit>:experiments/so2_validated_confirmatory/PREREGISTRATION.md
git show <data-generation-commit>:experiments/so2_validated_confirmatory/COMMIT_BEFORE_DATA.md
git show <data-generation-commit>:experiments/so2_validated_confirmatory/run_so2.py | sha256sum
```

The preregistration and runner must predate `results.json` in Git history. If they do not, the result is exploratory, not confirmatory.

## Environment

Python 3.11+ standard library only. No network, credentials, or CAIN-internal services are required.

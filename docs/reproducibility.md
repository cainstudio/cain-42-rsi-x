---
title: "CAIN-42 RSI-X Reproducibility and Public Evidence"
heading: "Reproducibility"
description: "Commands to check and rerun the CAIN-42 RSI-X evidence from a clean clone, what each command proves, how long it takes, and what it leaves open."
permalink: "/reproducibility/"
---
# Reproducibility

You need Linux, Git and Python 3.12 or newer. The checks on `main` need no other packages.

## 1. Check the published release

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x
cd cain-42-rsi-x
bash quick_verify.sh
```

This compares your copy with GitHub, checks the evidence files, changes copies of them to confirm that the verifier notices, and recomputes the main statistics. On December 25, 2026 it finished in about 2 minutes on our machine:

```text
PASS  pinned_release
PASS  offline_verifier
PASS  tamper_test
PASS  independent_recompute_protocol
summary: PASS=4 FAIL=0 NOT_RUN=0
VERDICT=PASS (specific checks only; NOT scientific validation; NOT external replication)
```

If the tamper test fails with a disk error, point `TMPDIR` to a folder with more free space.

## 2. Run the campaigns again

```bash
python3 verification/reexecute.py
```

It runs both original campaigns with the published code in a working copy and compares every output byte for byte. It took 22 seconds on our machine.

## 3. Test the newest code

```bash
git checkout f705ae6093588496b66907ed7602a4f9b06dc6b3
python3 -m pip install pytest
RSIX_REQUIRE_SANDBOX=1 python3 -B -m pytest -q -p no:cacheprovider tests
python3 -B evidence/validate_registry.py
```

This needs root, bubblewrap (`bwrap`) and libseccomp. The registry check needs a full clone, not a shallow one.

A complete governed run, and an offline check of its ledger:

```bash
python3 -B run_rsix.py run --approver local-dev --out /tmp/rsix-run
python3 -B verification/ledger_verifier.py /tmp/rsix-run/governance/ledger_export.json
```

`local-dev` means that the program approves itself.

## What each check proves

| Check | Shows | Does not show |
|---|---|---|
| Hashes match | Files were not changed after publication | That they were right to begin with |
| Rerun matches | The published code produces the published numbers | That the experiment was well designed |
| Tests pass | The tested cases behave as described | That untested cases do |
| CI is green | GitHub's machines got the same result | Independent review: the project wrote the checks |

**Reproducing is not replicating.** A replication would be an independent implementation or fresh data that supports the same finding. There have been none. If you attempt one, please [tell us](https://github.com/cainstudio/cain-42-rsi-x/issues), whatever the outcome.

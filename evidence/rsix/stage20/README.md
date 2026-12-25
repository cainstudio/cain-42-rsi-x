# Stage 20 evidence index

| File | What it is for |
|---|---|
| [PUBLIC_EVIDENCE_RELEASE.md](PUBLIC_EVIDENCE_RELEASE.md) | What was built, what was checked, what is not established |
| [INDEPENDENT_REVIEW_GUIDE.md](INDEPENDENT_REVIEW_GUIDE.md) | Commands to repeat the checks, and where to attack |
| [evidence_inventory.json](evidence_inventory.json) | Every artifact with SHA-256, commit, check, result and limits |
| [ERRATA.md](ERRATA.md) | Errors in earlier published records, and their corrections |
| [STAGE20_27_PUBLICATION_REPORT.md](STAGE20_27_PUBLICATION_REPORT.md) | This publication: branch, commits, CI |
| [stage20.24-checkpoint/](stage20.24-checkpoint/README.md) | Preserved historical checkpoint, **NOT INTEGRATED** |
| [stage20.25-receipt-provenance/](stage20.25-receipt-provenance/README.md) | Receipt provenance |
| [stage20.26-authorization-ledger/](stage20.26-authorization-ledger/README.md) | Local authorization ledger and its known gaps |
| [stage20.27-publication/results/](stage20.27-publication/results) | Logs of the checks behind this release, failures included |

In log names, `pub` is the published commit `304c6e0` and `ck` is the checkpoint `d021ae5`. [`build_inventory.py`](build_inventory.py) writes the inventory; [`validate_registry.py`](../../validate_registry.py) checks it.

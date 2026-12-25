# Stage 20 evidence index

| File | What it is for |
|---|---|
| [PUBLIC_EVIDENCE_RELEASE.md](PUBLIC_EVIDENCE_RELEASE.md) | What was built, what was checked, what is not established |
| [INDEPENDENT_REVIEW_GUIDE.md](INDEPENDENT_REVIEW_GUIDE.md) | Commands to repeat the checks, and where to attack |
| [evidence_inventory.json](evidence_inventory.json) | Every artifact with SHA-256, commit, check, result and limits |
| **[Stage 20.33, second level](stage20.33-meta-learning/README.md)** | **Current increment: the improver's search policy is examined and adopted; five learned lineages, controls, governed run** |
| [STAGE20_33_FINAL_REPORT.md](stage20.33-adaptive-improver/STAGE20_33_FINAL_REPORT.md) | **Stage 20.33: outside witness, adaptive engine, 32 attack cases, and what the experiment showed** |
| [stage20.33-adaptive-improver/](stage20.33-adaptive-improver) | Its evidence: recorded run, raw data, attacks, threat model, policy |
| [STAGE20_32_FINAL_REPORT.md](STAGE20_32_FINAL_REPORT.md) | Stage 20.32: a stricter acceptance test, and what it showed |
| [RSI_SECOND_ORDER_IMPROVEMENT_SPEC.md](RSI_SECOND_ORDER_IMPROVEMENT_SPEC.md) | What second-order improvement means and how to test it. Proposed, not run |
| [STAGE_42_ROADMAP.md](STAGE_42_ROADMAP.md) | Milestones, each with acceptance and failure conditions |
| [stage20.32-measurable-improvement/](stage20.32-measurable-improvement) | Rule, raw lineages, calibration, governance table, run ledger |
| [negative-pilot-diagnosis/](negative-pilot-diagnosis) | Why the guided search of the Campaign 4 pilot lost |
| [STAGE20_31_FINAL_REPORT.md](STAGE20_31_FINAL_REPORT.md) | Stage 20.31: the adoption transaction |
| [STAGE20_31_TRANSACTION_SPEC.md](STAGE20_31_TRANSACTION_SPEC.md) | States, transaction, recovery |
| [STAGE20_31_PROCESS_AND_CRASH_MATRIX.md](STAGE20_31_PROCESS_AND_CRASH_MATRIX.md) | Measured results of competing and killed processes |
| [STAGE20_31_ENTRYPOINT_INVENTORY.md](STAGE20_31_ENTRYPOINT_INVENTORY.md) | Every way to execute or adopt |
| [STAGE20_31_CHECKPOINT_RECONCILIATION.md](STAGE20_31_CHECKPOINT_RECONCILIATION.md) | Decision for each checkpoint file |
| [STAGE20_31_IMPROVEMENT_LEDGER.md](STAGE20_31_IMPROVEMENT_LEDGER.md) | Done, weak, risky, next |
| [stage20.31-adoption-transaction/](stage20.31-adoption-transaction) | Two complete run ledgers, raw matrix, engine comparison |
| [Stage 20.28](STAGE20_28_CHECKPOINT_RECONCILIATION.md) and [Stage 20.30](STAGE20_30_FINAL_REPORT.md) records | As published; superseded by Stage 20.31 where they differ |
| [ERRATA.md](ERRATA.md) | Errors in earlier published records, and their corrections |
| [STAGE20_27_PUBLICATION_REPORT.md](STAGE20_27_PUBLICATION_REPORT.md) | Stage 20.27: branch, commit, CI |
| [stage20.24-checkpoint/](stage20.24-checkpoint/README.md) | Preserved historical checkpoint, **NOT MERGED**; parts were taken over in Stage 20.31 |
| [stage20.25-receipt-provenance/](stage20.25-receipt-provenance/README.md) | Receipt provenance |
| [stage20.26-authorization-ledger/](stage20.26-authorization-ledger/README.md) | Local authorization ledger and its known gaps |
| [stage20.27-publication/results/](stage20.27-publication/results) | Logs of the checks behind this release, failures included |

In log names, `pub` is the published commit `304c6e0` and `ck` is the checkpoint `d021ae5`. [`build_inventory.py`](build_inventory.py) writes the inventory; [`validate_registry.py`](../../validate_registry.py) checks it.

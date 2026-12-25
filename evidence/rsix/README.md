# CAIN-42 RSI-X Public Evidence Center

Every statement here leads to a file, a commit and a check. Current increment: [Stage 20.33, second level](stage20/stage20.33-meta-learning/README.md), branch [`stage20.33-meta-learning`](https://github.com/cainstudio/cain-42-rsi-x/tree/stage20.33-meta-learning). Before it: [Stage 20.33](stage20/stage20.33-adaptive-improver/STAGE20_33_FINAL_REPORT.md).

| I want to | Go to |
|---|---|
| **See what was built** (implementation evidence) | [Stage 20.31: verified adoption](stage20/STAGE20_31_TRANSACTION_SPEC.md) · [Stage 20.25: receipts](stage20/stage20.25-receipt-provenance/README.md) · [Stage 20.26: authorization](stage20/stage20.26-authorization-ledger/README.md) · [schemas](../schemas) |
| **Check it** (verification evidence) | [Process and crash matrix](stage20/STAGE20_31_PROCESS_AND_CRASH_MATRIX.md) · [Review guide](stage20/INDEPENDENT_REVIEW_GUIDE.md) · [raw test logs](stage20/stage20.27-publication/results) · [CI runs](https://github.com/cainstudio/cain-42-rsi-x/actions) |
| **Read the history** (preserved evidence) | [Stage 20.24 checkpoint, not merged](stage20/stage20.24-checkpoint/README.md) |
| **Know what is unproven** (limitations) | [Weaknesses and next step](stage20/STAGE20_31_IMPROVEMENT_LEDGER.md) · [ten gaps of Stage 20.26](stage20/stage20.26-authorization-ledger/README.md) · [claim matrix](stage20/PUBLIC_EVIDENCE_RELEASE.md#claim-matrix) · [limitations](../../LIMITATIONS.md) |
| **Look up one file** | [Inventory](stage20/evidence_inventory.json): path, SHA-256, commit, check, result, limits |
| **See what we got wrong** | [Corrections](stage20/ERRATA.md) |
| **Find research results** | [Main README](../../README.md#research-results) · [second-order correction](../../experiments/second_order_correction_2026-12-23/README.md) |

## Check everything with one command

```bash
python3 -B evidence/validate_registry.py
```

It needs a full clone and only Python and Git. It fails if a listed file is missing or changed, a commit does not exist or does not contain the file, a claim is broader than allowed, the checkpoint bundle does not hold its named commit, or the patch does not rebuild it exactly.

AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0

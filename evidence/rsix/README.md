# CAIN-42 RSI-X Public Evidence Center

Every statement here leads to a file, a commit and a check. Current code: [`304c6e0`](https://github.com/cainstudio/cain-42-rsi-x/tree/304c6e0bbe0bea6692cedfe88f7a54e5c2112a97).

| I want to | Go to |
|---|---|
| **See what was built** (implementation evidence) | [Stage 20.25: receipts](stage20/stage20.25-receipt-provenance/README.md) · [Stage 20.26: authorization](stage20/stage20.26-authorization-ledger/README.md) · [schemas](../schemas) |
| **Check it** (verification evidence) | [Review guide](stage20/INDEPENDENT_REVIEW_GUIDE.md) · [raw test logs](stage20/stage20.27-publication/results) · [CI runs](https://github.com/cainstudio/cain-42-rsi-x/actions) |
| **Read the history** (preserved evidence) | [Stage 20.24 checkpoint, NOT INTEGRATED](stage20/stage20.24-checkpoint/README.md) |
| **Know what is unproven** (limitations) | [Nine demonstrated gaps](stage20/stage20.26-authorization-ledger/README.md) · [claim matrix](stage20/PUBLIC_EVIDENCE_RELEASE.md#claim-matrix) · [limitations](../../LIMITATIONS.md) |
| **Look up one file** | [Inventory](stage20/evidence_inventory.json): path, SHA-256, commit, check, result, limits |
| **See what we got wrong** | [Corrections](stage20/ERRATA.md) |
| **Find research results** | [Main README](../../README.md#research-results) · [second-order correction](../../experiments/second_order_correction_2026-12-23/README.md) |

## Check everything with one command

```bash
python3 -B evidence/validate_registry.py
```

It needs a full clone and only Python and Git. It fails if a listed file is missing or changed, a commit does not exist or does not contain the file, a claim is broader than allowed, the checkpoint bundle does not hold its named commit, or the patch does not rebuild it exactly.

AGI: NOT ESTABLISHED · Scientific RSI: NOT ESTABLISHED · LEVEL E: NOT ESTABLISHED · Independent external scientific replications: 0

# Campaign 4F.12 Integration Report

## Protected operation (real, in-code)
- Function: `record_generation_decision()` in `experiments/campaign4f12/generation_promotion.py`
- Mutation: writes/updates persistent generation promotion/rejection ledger JSON (`rsix.generation_promotion_ledger.v1`) atomically.
- Guard: durable SQLite auth ledger consumption (`experiments/campaign4f10/auth_ledger.py`) before mutation; fail-closed.

## What is NOT claimed
- Not universal enforcement. Not all CAIN-42 state mutations protected.
- Not autonomous RSI evidence.
- Ledger prototype not wired into all existing runners/production promotion paths.

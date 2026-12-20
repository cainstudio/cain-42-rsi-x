# Campaign 4F.12 Integration Report

## Protected operation (real, in-code)
- Function: `record_generation_decision()` in `experiments/campaign4f12/generation_promotion.py`
- CLI entrypoint: `python3 experiments/campaign4f12/generation_promotion.py ...` (operation-level guard via ledger consumption before mutation)
- Mutation: atomically writes/updates persistent generation promotion/rejection ledger JSON (`rsix.generation_promotion_ledger.v1`).
- Guard: durable SQLite auth ledger consumption (`experiments/campaign4f10/auth_ledger.py`) before mutation; fail-closed.

## Runtime evidence
- Unit/integration tests: 10/10 PASS (`test_generation_promotion.py`) including concurrent and restart.
- CLI: authorized call mutates; replay rejected; state unchanged.

## What is NOT claimed
- Not universal enforcement. Not all legacy CAIN-42 state mutations protected.
- No external key custody/independent approval.
- Ledger not wired into all runners/promotion paths.
- Not RSI/AGI evidence.

# Stage 3 Report (Partial)

Baseline: 3a6de2a (Stage 2). Date: 2026-12-20.

## Protected real mutation
- `run_rsix.py` generation lineage write (`gdir/lineage.json`) now uses fail-closed guarded write when `RSIX_REQUIRE_GUARDED_MUTATION=1`.
- Guard: `experiments/governed_rsi_42/stage_03/src/guarded_mutation.py` (HMAC-signed record verification + trusted key/ledger path + durable single-use consumption + target_state binding).

## Tests (runtime)
- `experiments/governed_rsi_42/stage_03/tests/test_guarded_lineage_write.py`: 4/4 PASS (authorized, replay blocked, wrong binding blocked, bad signature blocked; state unchanged on rejects).

## Not complete
- Only lineage write protected (not all generation artifact writes / not all lifecycle ops).
- Alternate callers of other mutations not fully inventoried/closed.
- Same-privilege env/key/ledger redirect risk remains (4F.14).
- No external key custody/independent approval.
- No scientific execution.

Verdict: **PARTIAL**.

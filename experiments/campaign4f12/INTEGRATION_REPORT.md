# Campaign 4F.12 — Real State-Mutation Authorization Integration (Bounded)

## Protected operation (real, persistent state mutation)
- `promote_candidate()` in `experiments/campaign4f12/protected_state_mutation.py`
- Writes/replaces a promotion record JSON file (`os.replace`, persistent state change).
- Operation-level guard: durable ledger `consume()` called **before** mutation; fail-closed on missing/invalid/mismatch/expired/revoked/replayed.

## Auth binding
auth_id, experiment_id, operation (`promote_candidate`), config_hash, source_commit, expiry, revocation; single-use durable consumption (SQLite WAL ledger, atomic update).

## Tests (runtime, real function)
`test_protected_state_mutation.py` — 11/11 PASS:
authorized_succeeds, state_changed_hash_differs, wrong_operation_rejected, wrong_experiment_rejected, wrong_config_rejected, wrong_commit_rejected, expired_rejected, revoked_rejected, replay_rejected, single_use_second_rejected, restart_persists_consumption, missing_auth_rejected. Rejected requests leave state hash unchanged.

## Limits (honest)
- One operation protected (not universal). No CLI/runner wiring into all production callers.
- No external key custody/independent approval. No OS isolation.
- Atomicity relies on SQLite WAL single-file assumptions (documented in ledger).
- Not a scientific RSI result.

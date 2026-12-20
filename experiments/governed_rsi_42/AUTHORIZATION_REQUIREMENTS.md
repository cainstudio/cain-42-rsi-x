# Authorization Requirements (Stage 1)

Every privileged operation requires explicit auth bound to: operation, experiment_id, source_commit, config_hash, target_state, scope, budget, expiry, unique auth_id, approver identity.
- Read protected state: scoped read auth where applicable.
- Create/modify candidate: dev-scope auth.
- Run experiments/evaluations: execution auth; holdout access separately gated.
- Promote/inherit generation: promotion auth + passed preregistered gate evidence.
- Change governance/orchestrator: external/independent approval required.
No self-authorization. Fail closed on missing/invalid/replayed/expired/revoked/mismatched auth.

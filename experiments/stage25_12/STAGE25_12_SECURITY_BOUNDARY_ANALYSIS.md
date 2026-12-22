# STAGE25_12 Security Boundary Analysis

Representative operation: `scripts/generate_status.py::main` (writes `status.json`, classified PROTECTED).

## Boundaries (observed)

1. **Authorization boundary (enforced):** `governance/gateway.py` validates signed receipt (payload/op/target/actor/policy/expiry/revocation/single-use). `governance/runner_guard.py` validates+consumes at runner entrypoints and sets in-process auth context. `governance/operation_guard.py`/`auth_context.py` require verified context inside protected functions.
2. **Execution boundary (partial):** `governance/launcher.py` / `governance/governed_run.py` applies OS rlimits+timeout to a subprocess. It is NOT automatically invoked by runners; it is an external wrapper. Direct function calls bypass OS limits but are blocked by auth/context guard.
3. **Evidence boundary (enforced, scoped):** `governance/ledger.py` records ISSUED/CONSUMED/REVOKED with hash chain + Merkle; gateway consumes atomically.

## Finding
Authorization and evidence boundaries can block unauthorized mutation for this path. OS resource isolation is available but not mandatory/wired into all entrypoints. A CLI wrapper alone is insufficient for direct in-process calls; op-level guards are required. Both are needed.

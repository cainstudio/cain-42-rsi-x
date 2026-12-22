# Stage 25.23 Implementation Note (partial)

Implemented (real code): `governance/execution_state.py`
- Durable SQLite tables: `execution_state`, `execution_transitions`
- States: CREATED/AUTHORIZED/CONSUMED/STARTED/RUNNING/COMPLETED/FAILED/INTERRUPTED/PARTIALLY_COMMITTED/RECOVERY_REQUIRED/RECOVERED/REJECTED
- Strict transition table; invalid transitions fail closed; atomic transitions via BEGIN IMMEDIATE.
- Smoke test: CONSUMED->STARTED->COMPLETED ok; COMPLETED->STARTED rejected (`invalid_execution_transition`).

Not yet done: full integration into gateway/launcher for all paths, crash-injection matrix, rsix governed run, fresh-clone/CI for this head.

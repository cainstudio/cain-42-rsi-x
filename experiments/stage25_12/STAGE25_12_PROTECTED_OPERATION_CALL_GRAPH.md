# Protected Operation Call Graph (representative)

`scripts/generate_status.py::main`
- direct call -> op-level guard (`governance.auth_context.require_auth_context(WRITE_EVIDENCE)`) -> denies without context
- subprocess `python3 scripts/generate_status.py` -> module main() guard -> denies
- launcher `governance.governed_run` -> subprocess -> main() guard -> denies
- authorized: gateway.authorize(receipt, WRITE_EVIDENCE, status.json, payload_hash) -> ledger consume -> set_auth_context -> main() passes guard -> writes status.json

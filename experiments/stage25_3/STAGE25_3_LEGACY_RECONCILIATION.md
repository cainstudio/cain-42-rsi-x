# Stage25_3 Legacy Reconciliation

Status: PARTIAL

- Canonical: `governance/runner_guard.py` + `governance/auth_context.py` + `governance/gateway.py`.
- Legacy still present: campaign2/3 have 4F.6 import-time fail-closed guard; campaign4_dev_pilot has legacy 4F.6 guard call in addition to canonical runner guard.
- Effect: fail-closed (blocks without auth) but inconsistent/duplicated. Not fully reconciled to single canonical API.
- Recommendation: migrate legacy guards to canonical wrapper or quarantine with explicit justification; keep historical evidence.

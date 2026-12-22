# STAGE25_14 Execution Surface Inventory

Baseline: `a491098` (verified). Scope: static scan of Python files in repo (not complete runtime tracing).
Totals: 141 python files, 28 `__main__` entrypoints, 14 guard-marked, 27 write-state.

## Key protected/active paths (from matrix)
- Guarded runners: `run_rsix.py`, `run_campaign2.py`, `run_campaign3.py`, `run_campaign4_dev_pilot.py`, campaign4b/c runners (guard markers present).
- Op-level guarded functions: `run_rsix.write_csv/run_generation/run_all`, `run_campaign2/3.run_generation`, `scripts/generate_status.main`, `governance.ledger.revoke` (context/authorization required).
- Governed launcher: `governance/launcher.py`, `governance/governed_run.py` (exists; not mandatory for all entrypoints).
- Legacy fail-closed guards still present in campaign2/3/4_dev (duplicated).
- Untracked pre-existing: `experiments/campaign4f10/operation_auth.py` (not modified).

## Limitations
Static scan only; no dynamic import-hook/runtime trace. UNKNOWN/NOT_TESTED paths remain.
